"""数据上传、任务流转和预览服务。"""
from __future__ import annotations

import hashlib
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException, UploadFile
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.auth_models import AuthOperationLog, AuthUser
from app.core.config import settings
from app.db.data_management_models import DataImportError, DataImportFile, DataImportJob
from app.services.data_validation_service import (
    field_mapping,
    get_data_type,
    get_template_fields,
    normalize_parsed,
    parse_data_file,
)

BACKEND_ROOT = Path(__file__).resolve().parents[2]
UPLOAD_DIR = BACKEND_ROOT / "uploads" / "imports"
MAX_FILE_SIZE = settings.data_import_max_mb * 1024 * 1024
ALLOWED_FORMATS = {"csv", "tsv", "bed", "json"}
ALLOWED_UPDATE_MODES = {"append", "upsert", "replace_scope", "full_replace"}
ADMIN_ROLES = {"admin", "super_admin"}


def is_data_admin(user: AuthUser) -> bool:
    return bool(ADMIN_ROLES & set(user.role_codes))


def write_data_operation_log(
    db: Session,
    actor: AuthUser,
    action: str,
    target_type: str,
    target_id: int | str | None,
    detail: str,
    ip_address: str | None,
) -> None:
    db.add(
        AuthOperationLog(
            user_id=actor.user_id,
            username=actor.username,
            action=action,
            module_code="data_management",
            target_type=target_type,
            target_id=str(target_id) if target_id is not None else None,
            detail=detail,
            ip_address=ip_address,
        )
    )


def resolve_file_path(file_record: DataImportFile) -> Path:
    path = (BACKEND_ROOT / file_record.file_path).resolve()
    upload_root = UPLOAD_DIR.resolve()
    if path.parent != upload_root:
        raise HTTPException(status_code=500, detail="The file storage path is invalid.")
    return path


def _creator_name(db: Session, user_id: int) -> str | None:
    return db.scalar(select(AuthUser.username).where(AuthUser.user_id == user_id))


def serialize_job(db: Session, job: DataImportJob) -> dict:
    return {
        "job_id": job.job_id,
        "job_name": job.job_name,
        "data_type": job.data_type,
        "target_table": job.target_table,
        "update_mode": job.update_mode,
        "update_scope_type": job.update_scope_type,
        "update_scope_value": job.update_scope_value,
        "file_id": job.file_id,
        "filename": job.file.original_filename if job.file else None,
        "file_size": job.file.file_size if job.file else 0,
        "total_rows": job.total_rows,
        "valid_rows": job.valid_rows,
        "error_rows": job.error_rows,
        "imported_rows": job.imported_rows,
        "skipped_rows": job.skipped_rows,
        "field_mapping": job.field_mapping or [],
        "validation_summary": job.validation_summary or {},
        "status": job.status,
        "created_by": job.created_by,
        "created_by_name": _creator_name(db, job.created_by),
        "confirmed_by": job.confirmed_by,
        "started_at": job.started_at,
        "finished_at": job.finished_at,
        "message": job.message,
        "created_at": job.created_at,
        "updated_at": job.updated_at,
    }


def get_job_for_user(db: Session, job_id: int, actor: AuthUser) -> DataImportJob:
    job = db.scalar(select(DataImportJob).where(DataImportJob.job_id == job_id))
    if not job:
        raise HTTPException(status_code=404, detail="Import job not found.")
    if not is_data_admin(actor) and job.created_by != actor.user_id:
        raise HTTPException(status_code=403, detail="Researchers may access only the import jobs they created.")
    return job


async def create_upload_job(
    db: Session,
    upload: UploadFile,
    data_type: str,
    update_mode: str,
    update_scope_type: str | None,
    update_scope_value: str | None,
    actor: AuthUser,
    ip_address: str | None,
) -> dict:
    type_info = get_data_type(data_type)
    if update_mode not in ALLOWED_UPDATE_MODES:
        raise HTTPException(status_code=422, detail="Unsupported update strategy.")
    if update_mode == "full_replace" and "super_admin" not in actor.role_codes:
        raise HTTPException(status_code=403, detail="Only a super administrator can create a full-replacement job.")
    scope_type = update_scope_type or "all"
    if scope_type not in type_info["scope_options"]:
        raise HTTPException(status_code=422, detail="The selected update scope is not supported for this data type.")
    if scope_type != "all" and not (update_scope_value or "").strip():
        raise HTTPException(status_code=422, detail="Enter a value for the selected update scope.")

    original_name = (upload.filename or "").strip()
    if not original_name or "/" in original_name or "\\" in original_name:
        raise HTTPException(status_code=422, detail="The filename is invalid.")
    lower_name = original_name.lower()
    compressed = lower_name.endswith(".gz")
    logical_name = lower_name[:-3] if compressed else lower_name
    file_format = Path(logical_name).suffix.lower().lstrip(".")
    if file_format not in ALLOWED_FORMATS:
        raise HTTPException(status_code=415, detail="Only CSV, TSV, BED, JSON, or supported .gz-compressed files may be uploaded.")
    if compressed and file_format == "json":
        raise HTTPException(status_code=415, detail="Gzip-compressed JSON is not supported. Upload an uncompressed .json file.")

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    stored_name = f"{uuid4().hex}.{file_format}{'.gz' if compressed else ''}"
    stored_path = UPLOAD_DIR / stored_name
    digest = hashlib.md5(usedforsecurity=False)
    size = 0
    try:
        with stored_path.open("wb") as destination:
            while chunk := await upload.read(1024 * 1024):
                size += len(chunk)
                if size > MAX_FILE_SIZE:
                    raise HTTPException(status_code=413, detail=f"The file must not exceed {settings.data_import_max_mb} MB.")
                digest.update(chunk)
                destination.write(chunk)
        if size == 0:
            raise HTTPException(status_code=422, detail="The uploaded file is empty.")
        md5_value = digest.hexdigest()
        parsed = parse_data_file(stored_path, file_format, data_type)
        rules = get_template_fields(db, data_type)
        mapping = field_mapping(parsed.headers, rules, data_type)
        file_record = DataImportFile(
            original_filename=original_name,
            stored_filename=stored_name,
            file_path=str(Path("uploads") / "imports" / stored_name),
            file_format=file_format,
            file_size=size,
            file_md5=md5_value,
            uploaded_by=actor.user_id,
        )
        db.add(file_record)
        db.flush()
        job = DataImportJob(
            job_name=f"{type_info['name']} · {original_name}",
            data_type=data_type,
            target_table=type_info["target_table"],
            update_mode=update_mode,
            update_scope_type=scope_type,
            update_scope_value=(update_scope_value or "").strip() or None,
            file_id=file_record.file_id,
            total_rows=len(parsed.rows),
            valid_rows=0,
            error_rows=0,
            imported_rows=0,
            skipped_rows=0,
            field_mapping=mapping,
            status="uploaded",
            created_by=actor.user_id,
            message="File stored securely; awaiting validation.",
        )
        db.add(job)
        db.flush()
        normalized_rows, _ = normalize_parsed(job, parsed, rules)
        write_data_operation_log(
            db, actor, "data.upload", "data_import_job", job.job_id,
            f"Uploaded {original_name}; data type {data_type}; update strategy {update_mode}.", ip_address,
        )
        db.commit()
        return {
            "file_id": file_record.file_id,
            "job_id": job.job_id,
            "filename": original_name,
            "file_size": size,
            "file_format": file_format,
            "headers": parsed.headers,
            "preview_rows": [
                {**row, "__row_number": parsed.row_numbers[index]}
                for index, row in enumerate(normalized_rows[:20])
            ],
            "total_rows": len(parsed.rows),
            "field_mapping": mapping,
        }
    except Exception:
        db.rollback()
        stored_path.unlink(missing_ok=True)
        raise
    finally:
        await upload.close()


def list_jobs(
    db: Session,
    actor: AuthUser,
    data_type: str | None,
    job_status: str | None,
    created_by: int | None,
    start_date: datetime | None,
    end_date: datetime | None,
    page: int,
    page_size: int,
) -> dict:
    conditions = []
    if not is_data_admin(actor):
        conditions.append(DataImportJob.created_by == actor.user_id)
    elif created_by:
        conditions.append(DataImportJob.created_by == created_by)
    if data_type:
        conditions.append(DataImportJob.data_type == data_type)
    if job_status:
        conditions.append(DataImportJob.status == job_status)
    if start_date:
        conditions.append(DataImportJob.created_at >= start_date)
    if end_date:
        conditions.append(DataImportJob.created_at <= end_date)
    total = db.scalar(select(func.count(DataImportJob.job_id)).where(*conditions)) or 0
    jobs = list(
        db.scalars(
            select(DataImportJob)
            .where(*conditions)
            .order_by(DataImportJob.job_id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).all()
    )
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": [serialize_job(db, job) for job in jobs],
    }


def preview_job(db: Session, job_id: int, actor: AuthUser) -> dict:
    job = get_job_for_user(db, job_id, actor)
    if not job.file:
        raise HTTPException(status_code=404, detail="The import job has no associated uploaded file.")
    parsed = parse_data_file(resolve_file_path(job.file), job.file.file_format, job.data_type)
    rules = get_template_fields(db, job.data_type)
    normalized, _mapping = normalize_parsed(job, parsed, rules)
    error_numbers = set(
        db.scalars(
            select(DataImportError.row_number).where(
                DataImportError.job_id == job_id, DataImportError.row_number > 0
            )
        ).all()
    )
    return {
        "job_id": job_id,
        "headers": parsed.headers,
        "rows": [
            {**row, "__row_number": parsed.row_numbers[index]}
            for index, row in enumerate(normalized[:20])
        ],
        "total_rows": job.total_rows or len(parsed.rows),
        "valid_rows": job.valid_rows,
        "error_rows": job.error_rows,
        "error_row_numbers": sorted(error_numbers),
    }


def submit_job(db: Session, job_id: int, actor: AuthUser, ip_address: str | None) -> dict:
    job = get_job_for_user(db, job_id, actor)
    if job.status != "validated":
        raise HTTPException(status_code=409, detail="Only a successfully validated job can be submitted.")
    job.status = "pending_confirm"
    job.message = "Job submitted; awaiting administrator approval."
    write_data_operation_log(db, actor, "data.submit", "data_import_job", job_id, "Submitted import job for approval.", ip_address)
    db.commit()
    db.refresh(job)
    return serialize_job(db, job)


def cancel_job(db: Session, job_id: int, actor: AuthUser, ip_address: str | None) -> dict:
    job = get_job_for_user(db, job_id, actor)
    if job.status in {"completed", "cancelled", "importing"}:
        raise HTTPException(status_code=409, detail="A job in the current state cannot be cancelled.")
    job.status = "cancelled"
    job.finished_at = datetime.now()
    job.message = "Job cancelled; the uploaded file is retained for audit purposes."
    write_data_operation_log(db, actor, "data.cancel", "data_import_job", job_id, "Cancelled import job.", ip_address)
    db.commit()
    db.refresh(job)
    return serialize_job(db, job)


def list_errors(db: Session, job_id: int, actor: AuthUser) -> list[DataImportError]:
    get_job_for_user(db, job_id, actor)
    return list(
        db.scalars(
            select(DataImportError)
            .where(DataImportError.job_id == job_id)
            .order_by(DataImportError.row_number, DataImportError.error_id)
        ).all()
    )


def update_mapping(
    db: Session,
    job_id: int,
    actor: AuthUser,
    mapping: list[dict],
    ip_address: str | None,
) -> dict:
    job = get_job_for_user(db, job_id, actor)
    if job.status not in {"uploaded", "validation_failed", "validated"}:
        raise HTTPException(status_code=409, detail="Field mappings cannot be changed while the job is in its current state.")
    parsed = parse_data_file(resolve_file_path(job.file), job.file.file_format, job.data_type)
    allowed_sources = set(parsed.headers)
    allowed_targets = {item["field_name"] for item in get_template_fields(db, job.data_type)}
    seen_sources: set[str] = set()
    seen_targets: set[str] = set()
    cleaned: list[dict] = []
    for item in mapping:
        source = str(item.get("source_field") or "").strip()
        target = item.get("target_field")
        target = str(target).strip() if target else None
        if source not in allowed_sources or source in seen_sources:
            raise HTTPException(status_code=422, detail=f"Invalid or duplicate source field: {source}.")
        if target and target not in allowed_targets:
            raise HTTPException(status_code=422, detail=f"Target field is not allowlisted: {target}.")
        if target and target in seen_targets:
            raise HTTPException(status_code=422, detail=f"A target field may be mapped only once: {target}.")
        seen_sources.add(source)
        if target:
            seen_targets.add(target)
        cleaned.append({"source_field": source, "target_field": target, "is_required": False, "description": "User-confirmed mapping."})
    for source in parsed.headers:
        if source not in seen_sources:
            cleaned.append({"source_field": source, "target_field": None, "is_required": False, "description": "Unmapped; this field will be ignored."})
    job.field_mapping = cleaned
    job.status = "uploaded"
    job.valid_rows = 0
    job.error_rows = 0
    job.validation_summary = None
    db.query(DataImportError).filter(DataImportError.job_id == job_id).delete(synchronize_session=False)
    write_data_operation_log(db, actor, "data.mapping", "data_import_job", job_id, "Updated uploaded field mapping.", ip_address)
    db.commit()
    db.refresh(job)
    return serialize_job(db, job)
