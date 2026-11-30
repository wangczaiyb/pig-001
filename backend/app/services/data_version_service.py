"""真实事务导入、数据版本与受控回滚。"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

from fastapi import HTTPException
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.db.auth_models import AuthUser
from app.db.data_management_models import DataDictionary, DataImportBackup, DataImportJob, DataVersion
from app.services.data_import_service import resolve_file_path, serialize_job, write_data_operation_log
from app.services.data_import_specs import english_example_value, english_field_description, english_field_label
from app.services.data_writer_service import import_job_rows, rollback_backup, write_change_summaries


def _serialize_version(db: Session, version: DataVersion) -> dict:
    creator = db.scalar(select(AuthUser.username).where(AuthUser.user_id == version.created_by))
    return {
        "version_id": version.version_id,
        "version_no": version.version_no,
        "data_type": version.data_type,
        "target_tables": version.target_tables,
        "update_mode": version.update_mode,
        "update_scope_type": version.update_scope_type,
        "update_scope_value": version.update_scope_value,
        "inserted_rows": version.inserted_rows,
        "updated_rows": version.updated_rows,
        "deleted_rows": version.deleted_rows,
        "is_current": bool(version.is_current),
        "job_id": version.job_id,
        "created_by": version.created_by,
        "created_by_name": creator,
        "description": version.description,
        "state": version.state,
        "rollback_of_version_id": version.rollback_of_version_id,
        "created_at": version.created_at,
    }


def _next_version_no(db: Session, data_type: str) -> str:
    existing_versions = db.scalars(
        select(DataVersion.version_no).where(DataVersion.data_type == data_type)
    ).all()
    patch_numbers = []
    for existing in existing_versions:
        try:
            patch_numbers.append(int(str(existing).split(".")[-1]))
        except (TypeError, ValueError):
            continue
    return f"v1.0.{max(patch_numbers, default=0) + 1}"


def _mark_failed(db: Session, job_id: int, message: str) -> None:
    try:
        failed_job = db.get(DataImportJob, job_id)
        if failed_job:
            failed_job.status = "failed"
            failed_job.finished_at = datetime.now()
            failed_job.message = message[:4000]
            db.commit()
    except Exception:
        db.rollback()


def confirm_job(
    db: Session,
    job_id: int,
    actor: AuthUser,
    ip_address: str | None,
    confirmation: str | None = None,
) -> tuple[dict, dict]:
    job = db.scalar(
        select(DataImportJob).where(DataImportJob.job_id == job_id).with_for_update()
    )
    if not job:
        raise HTTPException(status_code=404, detail="Import job not found.")
    if job.status != "pending_confirm":
        raise HTTPException(status_code=409, detail="Only a job awaiting approval can be imported.")
    if job.error_rows or job.valid_rows != job.total_rows:
        raise HTTPException(status_code=409, detail="The job still contains invalid data and cannot be approved.")
    if job.update_mode == "full_replace":
        if "super_admin" not in actor.role_codes:
            raise HTTPException(status_code=403, detail="Only a super administrator can perform a full replacement.")
        if confirmation != f"FULL_REPLACE:{job_id}":
            raise HTTPException(status_code=422, detail=f"Full replacement requires the confirmation phrase FULL_REPLACE:{job_id}.")
    if job.update_mode == "replace_scope" and confirmation != f"REPLACE:{job_id}":
        raise HTTPException(status_code=422, detail=f"Scoped replacement requires the confirmation phrase REPLACE:{job_id}.")

    backup_path: Path | None = None
    try:
        job.status = "importing"
        job.started_at = datetime.now()
        job.message = "Writing production tables transactionally and generating a rollback backup."
        db.flush()

        result = import_job_rows(db, job, actor, resolve_file_path(job.file))
        backup_path = result.backup_path
        version_no = _next_version_no(db, job.data_type)
        db.execute(
            update(DataVersion)
            .where(DataVersion.data_type == job.data_type, DataVersion.is_current == 1)
            .values(is_current=0)
        )
        version = DataVersion(
            version_no=version_no,
            data_type=job.data_type,
            target_tables=job.target_table,
            update_mode=job.update_mode,
            update_scope_type=job.update_scope_type,
            update_scope_value=job.update_scope_value,
            inserted_rows=result.inserted,
            updated_rows=result.updated,
            deleted_rows=result.deleted,
            is_current=1,
            job_id=job.job_id,
            created_by=actor.user_id,
            description=(
                f"Transactional import completed: {result.inserted} inserted, {result.updated} updated, "
                f"{result.deleted} deleted, and {result.skipped} skipped. A verified backup was generated."
            ),
            state="active",
        )
        db.add(version)
        db.flush()
        result.backup.version_id = version.version_id
        write_change_summaries(db, job, version.version_id, result)

        job.status = "completed"
        job.confirmed_by = actor.user_id
        job.finished_at = datetime.now()
        job.imported_rows = result.inserted + result.updated
        job.skipped_rows = result.skipped
        job.message = (
            f"Production import completed for release {version_no}: {result.inserted} inserted, {result.updated} updated, "
            f"{result.deleted} deleted, and {result.skipped} skipped."
        )
        write_data_operation_log(
            db,
            actor,
            "data.confirm",
            "data_import_job",
            job_id,
            f"Approved production import and created release {version_no}; backup ID {result.backup.backup_id}.",
            ip_address,
        )
        db.commit()
        db.refresh(job)
        db.refresh(version)
        return serialize_job(db, job), _serialize_version(db, version)
    except HTTPException as exc:
        db.rollback()
        if backup_path:
            backup_path.unlink(missing_ok=True)
        _mark_failed(db, job_id, f"Import failed: {exc.detail}")
        raise
    except Exception as exc:
        db.rollback()
        if backup_path:
            backup_path.unlink(missing_ok=True)
        _mark_failed(db, job_id, f"Import failed: {exc}")
        raise HTTPException(status_code=500, detail=f"Transactional import failed and the database was rolled back: {exc}") from exc


def rollback_version(
    db: Session,
    version_id: int,
    actor: AuthUser,
    ip_address: str | None,
    confirmation: str,
) -> tuple[dict, dict]:
    if "super_admin" not in actor.role_codes:
        raise HTTPException(status_code=403, detail="Only a super administrator can perform a release rollback.")
    if confirmation != f"ROLLBACK:{version_id}":
        raise HTTPException(status_code=422, detail=f"Enter the rollback confirmation phrase ROLLBACK:{version_id}.")
    version = db.scalar(select(DataVersion).where(DataVersion.version_id == version_id).with_for_update())
    if not version:
        raise HTTPException(status_code=404, detail="Data release not found.")
    if version.state != "active":
        raise HTTPException(status_code=409, detail="This release has already been rolled back or is not active.")
    latest_global = db.scalar(
        select(DataVersion).where(DataVersion.state == "active").order_by(DataVersion.version_id.desc()).limit(1)
    )
    if not latest_global or latest_global.version_id != version_id:
        raise HTTPException(status_code=409, detail="To protect later cross-table relationships, only the latest active site-wide release can be rolled back.")
    backup = db.scalar(
        select(DataImportBackup).where(
            DataImportBackup.version_id == version_id,
            DataImportBackup.status == "active",
        ).with_for_update()
    )
    if not backup:
        raise HTTPException(status_code=409, detail="No usable rollback backup is available for this release.")

    try:
        counts = rollback_backup(db, backup)
        db.execute(
            update(DataVersion)
            .where(DataVersion.data_type == version.data_type, DataVersion.is_current == 1)
            .values(is_current=0)
        )
        version.state = "rolled_back"
        version.is_current = 0
        backup.status = "rolled_back"
        backup.rolled_back_by = actor.user_id
        backup.rolled_back_at = datetime.now()
        rollback_record = DataVersion(
            version_no=_next_version_no(db, version.data_type),
            data_type=version.data_type,
            target_tables=version.target_tables,
            update_mode="rollback",
            update_scope_type=version.update_scope_type,
            update_scope_value=version.update_scope_value,
            inserted_rows=counts["restored_rows"],
            updated_rows=0,
            deleted_rows=counts["deleted_rows"],
            is_current=1,
            job_id=version.job_id,
            created_by=actor.user_id,
            description=f"Rolled back release {version.version_no}: restored {counts['restored_rows']} rows and removed {counts['deleted_rows']} rows.",
            state="rollback",
            rollback_of_version_id=version.version_id,
        )
        db.add(rollback_record)
        write_data_operation_log(
            db, actor, "data.rollback", "data_version", version_id,
            f"Performed controlled rollback; backup ID {backup.backup_id}.", ip_address,
        )
        db.commit()
        db.refresh(version)
        db.refresh(rollback_record)
        return _serialize_version(db, version), _serialize_version(db, rollback_record)
    except HTTPException:
        db.rollback()
        raise
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Rollback failed and the database transaction was reverted: {exc}") from exc


def list_versions(db: Session, data_type: str | None, page: int, page_size: int) -> dict:
    conditions = [DataVersion.data_type == data_type] if data_type else []
    total = db.scalar(select(func.count(DataVersion.version_id)).where(*conditions)) or 0
    rows = list(
        db.scalars(
            select(DataVersion)
            .where(*conditions)
            .order_by(DataVersion.version_id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).all()
    )
    return {"total": total, "page": page, "page_size": page_size, "items": [_serialize_version(db, row) for row in rows]}


def list_dictionary(
    db: Session,
    module_name: str | None,
    table_name: str | None,
    keyword: str | None,
) -> list[dict]:
    public_module_name = "Research Data"
    if module_name and module_name.strip().casefold() not in public_module_name.casefold():
        return []

    stmt = select(DataDictionary)
    if table_name:
        stmt = stmt.where(DataDictionary.table_name == table_name)
    rows = list(db.scalars(stmt.order_by(DataDictionary.table_name, DataDictionary.dict_id)).all())

    items: list[dict] = []
    keyword_normalized = keyword.strip().casefold() if keyword else ""
    for row in rows:
        item = {
            "dict_id": row.dict_id,
            "module_name": public_module_name,
            "table_name": row.table_name,
            "table_name_cn": english_field_label(row.table_name),
            "field_name": row.field_name,
            "field_name_cn": english_field_label(row.field_name),
            "data_type_sql": row.data_type_sql,
            "is_primary_key": bool(row.is_primary_key),
            "is_foreign_key": bool(row.is_foreign_key),
            "is_required": bool(row.is_required),
            "example_value": english_example_value(row.table_name, row.field_name, row.example_value),
            "description": english_field_description({
                "field_name": row.field_name,
                "is_primary_key": row.is_primary_key,
                "is_foreign_key": row.is_foreign_key,
                "is_required": row.is_required,
            }),
        }
        search_text = " ".join(
            str(value or "")
            for value in (
                item["module_name"],
                item["table_name"],
                item["table_name_cn"],
                item["field_name"],
                item["field_name_cn"],
                item["description"],
                row.module_name,
                row.field_name_cn,
                row.description,
            )
        ).casefold()
        if not keyword_normalized or keyword_normalized in search_text:
            items.append(item)
    return items
