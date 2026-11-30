"""真实数据管理全链路测试；临时业务数据、版本、文件和账号会在结束时清理。"""
from pathlib import Path
import sys
from uuid import uuid4

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from fastapi.testclient import TestClient  # noqa: E402
from jose import jwt  # noqa: E402
from sqlalchemy import delete, select, text  # noqa: E402

from app.core.config import settings  # noqa: E402
from app.core.security import get_password_hash  # noqa: E402
from app.db.auth_models import (  # noqa: E402
    AuthLoginLog, AuthOperationLog, AuthRole, AuthUser, AuthUserSession, auth_user_roles,
)
from app.db.data_management_models import (  # noqa: E402
    DataChangeLog, DataImportBackup, DataImportError, DataImportFile, DataImportJob, DataVersion,
)
from app.db.database import SessionLocal  # noqa: E402
from main import app  # noqa: E402


def require(response, status=200):
    assert response.status_code == status, (response.status_code, response.text)
    return response


def main() -> None:
    suffix = uuid4().hex[:8]
    teacher_name = f"dm_teacher_{suffix}"
    student_name = f"dm_student_{suffix}"
    password = "Test@123456"
    db = SessionLocal()
    job_ids: list[int] = []
    file_ids: list[int] = []
    file_paths: list[Path] = []
    user_ids: list[int] = []
    token_jtis: list[str] = []
    version_ids: list[int] = []
    backup_paths: list[Path] = []
    try:
        # 清理上一次被强制中断的冒烟测试痕迹；只匹配专用 SMOKE_ 前缀和无数据库引用的备份。
        db.execute(text("DELETE FROM enhancer WHERE enh_id LIKE 'SMOKE\\_%'"))
        referenced_backups = {
            Path(value).name for value in db.scalars(select(DataImportBackup.file_path)).all()
        }
        backup_dir = BACKEND / "uploads" / "backups"
        for orphan in backup_dir.glob("job_*.json.gz"):
            if orphan.name not in referenced_backups:
                orphan.unlink(missing_ok=True)
        db.commit()
        roles = {role.role_code: role for role in db.scalars(select(AuthRole)).all()}
        for username, role_code in ((teacher_name, "teacher"), (student_name, "student")):
            user = AuthUser(
                username=username,
                password_hash=get_password_hash(password),
                real_name=username,
                user_type=role_code,
                status="active",
                roles=[roles[role_code]],
            )
            db.add(user)
            db.flush()
            user_ids.append(user.user_id)
        db.commit()

        client = TestClient(app)
        tokens = {}
        for username, login_password in (("admin", "Admin@123456"), (teacher_name, password), (student_name, password)):
            data = require(client.post("/api/auth/login", json={"username": username, "password": login_password})).json()
            tokens[username] = data["access_token"]
            token_jtis.append(jwt.decode(data["access_token"], settings.secret_key, algorithms=[settings.algorithm])["jti"])
        headers = {name: {"Authorization": f"Bearer {token}"} for name, token in tokens.items()}

        require(client.get("/api/admin/data/types", headers=headers[student_name]), 403)
        require(client.get("/api/admin/data/types", headers=headers[teacher_name]))
        require(client.get("/api/admin/data/templates/download", params={"data_type": "enhancer_basic", "format": "csv"}, headers=headers["admin"]))

        valid_content = (
            f"chr1\t100\t220\tSMOKE_{suffix}_1\t0.81\tintergenic\tSus_scrofa_11.1\n"
            f"chr2\t500\t760\tSMOKE_{suffix}_2\t0.73\tintergenic\tSus_scrofa_11.1\n"
        ).encode()
        upload = require(
            client.post(
                "/api/admin/data/upload",
                headers=headers["admin"],
                data={"data_type": "enhancer_basic", "update_mode": "append", "update_scope_type": "all", "update_scope_value": ""},
                files={"file": (f"valid_{suffix}.bed", valid_content, "text/tab-separated-values")},
            )
        ).json()
        job_ids.append(upload["job_id"])
        file_ids.append(upload["file_id"])
        db.expire_all()
        record = db.get(DataImportFile, upload["file_id"])
        file_paths.append(BACKEND / record.file_path)
        require(
            client.put(
                f"/api/admin/data/jobs/{upload['job_id']}/mapping",
                headers=headers["admin"],
                json={"mappings": upload["field_mapping"]},
            )
        )
        validation = require(client.post(f"/api/admin/data/jobs/{upload['job_id']}/validate", headers=headers["admin"])).json()
        assert validation["status"] == "validated" and validation["error_rows"] == 0
        preview = require(client.get(f"/api/admin/data/jobs/{upload['job_id']}/preview", headers=headers["admin"])).json()
        assert len(preview["rows"]) == 2
        require(client.post(f"/api/admin/data/jobs/{upload['job_id']}/submit", headers=headers["admin"]));
        require(client.post(f"/api/admin/data/jobs/{upload['job_id']}/confirm", headers=headers[teacher_name]), 403)
        confirmed = require(client.post(f"/api/admin/data/jobs/{upload['job_id']}/confirm", headers=headers["admin"])).json()
        assert confirmed["job"]["status"] == "completed"
        assert confirmed["message"].startswith("Transactional production import")
        version_id = confirmed["version"]["version_id"]
        version_ids.append(version_id)
        db.rollback()
        db.expire_all()
        backup = db.scalar(select(DataImportBackup).where(DataImportBackup.version_id == version_id))
        assert backup and (BACKEND / backup.file_path).exists()
        backup_paths.append(BACKEND / backup.file_path)
        assert db.scalar(text("SELECT COUNT(*) FROM enhancer WHERE enh_id LIKE :prefix"), {"prefix": f"SMOKE_{suffix}%"}) == 2
        live = require(client.get("/api/enhancers", params={"keyword": f"SMOKE_{suffix}", "page_size": 10})).json()
        assert live["total"] == 2 and live["data_status"] == "mysql-live"

        # Verify that an upsert can be rolled back without deleting dependent rows.
        db.rollback()
        db.execute(
            text(
                """
                INSERT INTO enhancer_tissue
                    (enh_id, active_tissues, tsi, num_tissues_present, category)
                VALUES
                    (:enh_id, 'Skeletal muscle', 0.8, 1, 'tissue-specific')
                """
            ),
            {"enh_id": f"SMOKE_{suffix}_1"},
        )
        db.commit()
        upsert_content = (
            f"chr1\t100\t240\tSMOKE_{suffix}_1\t0.95\tpromoter\tSus_scrofa_11.1\n"
            f"chr2\t500\t780\tSMOKE_{suffix}_2\t0.90\tpromoter\tSus_scrofa_11.1\n"
        ).encode()
        upsert_upload = require(
            client.post(
                "/api/admin/data/upload",
                headers=headers["admin"],
                data={"data_type": "enhancer_basic", "update_mode": "upsert", "update_scope_type": "all", "update_scope_value": ""},
                files={"file": (f"upsert_{suffix}.bed", upsert_content, "text/tab-separated-values")},
            )
        ).json()
        job_ids.append(upsert_upload["job_id"])
        file_ids.append(upsert_upload["file_id"])
        db.rollback()
        db.expire_all()
        file_paths.append(BACKEND / db.get(DataImportFile, upsert_upload["file_id"]).file_path)
        upsert_validation = require(
            client.post(f"/api/admin/data/jobs/{upsert_upload['job_id']}/validate", headers=headers["admin"])
        ).json()
        assert upsert_validation["status"] == "validated" and upsert_validation["error_rows"] == 0
        require(client.post(f"/api/admin/data/jobs/{upsert_upload['job_id']}/submit", headers=headers["admin"]))
        upsert_confirmed = require(
            client.post(f"/api/admin/data/jobs/{upsert_upload['job_id']}/confirm", headers=headers["admin"])
        ).json()
        upsert_version_id = upsert_confirmed["version"]["version_id"]
        version_ids.append(upsert_version_id)
        db.rollback()
        db.expire_all()
        upsert_backup = db.scalar(select(DataImportBackup).where(DataImportBackup.version_id == upsert_version_id))
        assert upsert_backup and (BACKEND / upsert_backup.file_path).exists()
        backup_paths.append(BACKEND / upsert_backup.file_path)
        updated = db.execute(
            text("SELECT genome_region, end_pos FROM enhancer WHERE enh_id = :enh_id"),
            {"enh_id": f"SMOKE_{suffix}_1"},
        ).one()
        assert updated.genome_region == "promoter" and updated.end_pos == 240
        assert db.scalar(
            text("SELECT COUNT(*) FROM enhancer_tissue WHERE enh_id = :enh_id"),
            {"enh_id": f"SMOKE_{suffix}_1"},
        ) == 1

        upsert_rollback = require(
            client.post(
                f"/api/admin/data/versions/{upsert_version_id}/rollback",
                headers=headers["admin"],
                json={"confirmation": f"ROLLBACK:{upsert_version_id}"},
            )
        ).json()
        version_ids.append(upsert_rollback["rollback_version"]["version_id"])
        db.rollback()
        db.expire_all()
        restored = db.execute(
            text("SELECT genome_region, end_pos FROM enhancer WHERE enh_id = :enh_id"),
            {"enh_id": f"SMOKE_{suffix}_1"},
        ).one()
        assert restored.genome_region == "intergenic" and restored.end_pos == 220
        assert db.scalar(
            text("SELECT COUNT(*) FROM enhancer_tissue WHERE enh_id = :enh_id"),
            {"enh_id": f"SMOKE_{suffix}_1"},
        ) == 1

        rollback = require(
            client.post(
                f"/api/admin/data/versions/{version_id}/rollback",
                headers=headers["admin"],
                json={"confirmation": f"ROLLBACK:{version_id}"},
            )
        ).json()
        version_ids.append(rollback["rollback_version"]["version_id"])
        db.rollback()
        db.expire_all()
        assert db.scalar(text("SELECT COUNT(*) FROM enhancer WHERE enh_id LIKE :prefix"), {"prefix": f"SMOKE_{suffix}%"}) == 0

        invalid_content = (
            "enh_id,chr,start_pos,end_pos\n"
            f"BAD_{suffix},chr1,900,100\n"
            f"BAD_{suffix},chr1,200,300\n"
        ).encode()
        teacher_upload = require(
            client.post(
                "/api/admin/data/upload",
                headers=headers[teacher_name],
                data={"data_type": "enhancer_basic", "update_mode": "append", "update_scope_type": "all", "update_scope_value": ""},
                files={"file": (f"invalid_{suffix}.csv", invalid_content, "text/csv")},
            )
        ).json()
        job_ids.append(teacher_upload["job_id"])
        file_ids.append(teacher_upload["file_id"])
        db.rollback()
        db.expire_all()
        file_paths.append(BACKEND / db.get(DataImportFile, teacher_upload["file_id"]).file_path)
        invalid_result = require(client.post(f"/api/admin/data/jobs/{teacher_upload['job_id']}/validate", headers=headers[teacher_name])).json()
        assert invalid_result["status"] == "validation_failed" and invalid_result["error_rows"] == 2
        error_rows = require(client.get(f"/api/admin/data/jobs/{teacher_upload['job_id']}/errors", headers=headers[teacher_name])).json()
        assert {row["error_type"] for row in error_rows} >= {"invalid_coordinate", "duplicate_primary_key"}
        require(
            client.post(
                "/api/admin/data/upload",
                headers=headers[teacher_name],
                data={"data_type": "enhancer_basic", "update_mode": "full_replace", "update_scope_type": "all", "update_scope_value": ""},
                files={"file": (f"blocked_{suffix}.bed", valid_content + b"#", "text/tab-separated-values")},
            ),
            403,
        )
        teacher_jobs = require(client.get("/api/admin/data/jobs", headers=headers[teacher_name])).json()
        assert teacher_jobs["total"] == 1 and teacher_jobs["items"][0]["created_by_name"] == teacher_name

        # A tissue-scoped batch must not contain rows from another tissue.
        tissue_scope_content = (
            "tissue_id,tissue_name_en,tissue_name_cn\n"
            f"TIS_ACTUAL_{suffix},Skeletal muscle,骨骼肌\n"
        ).encode()
        tissue_upload = require(
            client.post(
                "/api/admin/data/upload",
                headers=headers["admin"],
                data={
                    "data_type": "tissue_info",
                    "update_mode": "append",
                    "update_scope_type": "tissue_id",
                    "update_scope_value": f"TIS_EXPECTED_{suffix}",
                },
                files={"file": (f"tissue_scope_{suffix}.csv", tissue_scope_content, "text/csv")},
            )
        ).json()
        job_ids.append(tissue_upload["job_id"])
        file_ids.append(tissue_upload["file_id"])
        db.rollback()
        db.expire_all()
        file_paths.append(BACKEND / db.get(DataImportFile, tissue_upload["file_id"]).file_path)
        tissue_validation = require(
            client.post(f"/api/admin/data/jobs/{tissue_upload['job_id']}/validate", headers=headers["admin"])
        ).json()
        assert tissue_validation["status"] == "validation_failed" and tissue_validation["error_rows"] == 1
        tissue_errors = require(
            client.get(f"/api/admin/data/jobs/{tissue_upload['job_id']}/errors", headers=headers["admin"])
        ).json()
        assert {row["error_type"] for row in tissue_errors} == {"scope_mismatch"}

        assert require(client.get("/api/admin/data/versions", headers=headers["admin"])).json()["total"] >= 1
        assert require(client.get("/api/admin/data/dictionary", headers=headers["admin"])).json()
        print("DATA_MANAGEMENT_SMOKE_TEST_OK")
    finally:
        db.rollback()
        db.execute(text("DELETE FROM enhancer WHERE enh_id LIKE :prefix"), {"prefix": f"SMOKE_{suffix}%"})
        if job_ids:
            db.execute(delete(DataChangeLog).where(DataChangeLog.job_id.in_(job_ids)))
            db.execute(delete(DataImportBackup).where(DataImportBackup.job_id.in_(job_ids)))
            db.execute(delete(DataVersion).where(DataVersion.job_id.in_(job_ids)))
            db.execute(delete(DataImportError).where(DataImportError.job_id.in_(job_ids)))
            db.execute(delete(AuthOperationLog).where(AuthOperationLog.target_type == "data_import_job", AuthOperationLog.target_id.in_([str(x) for x in job_ids])))
            db.execute(delete(DataImportJob).where(DataImportJob.job_id.in_(job_ids)))
        if file_ids:
            db.execute(delete(DataImportFile).where(DataImportFile.file_id.in_(file_ids)))
        if token_jtis:
            db.execute(delete(AuthUserSession).where(AuthUserSession.token_jti.in_(token_jtis)))
        if user_ids:
            db.execute(delete(AuthLoginLog).where(AuthLoginLog.user_id.in_(user_ids)))
            db.execute(delete(auth_user_roles).where(auth_user_roles.c.user_id.in_(user_ids)))
            db.execute(delete(AuthUser).where(AuthUser.user_id.in_(user_ids)))
        db.commit()
        db.close()
        for path in file_paths:
            path.unlink(missing_ok=True)
        for path in backup_paths:
            path.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
