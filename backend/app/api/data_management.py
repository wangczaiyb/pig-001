"""数据管理中心 API。所有接口均执行服务端角色与任务所有权校验。"""
from __future__ import annotations

import csv
from datetime import datetime
from io import StringIO

from fastapi import APIRouter, Depends, File, Form, Query, Request, UploadFile
from fastapi.responses import FileResponse, Response
from sqlalchemy.orm import Session

from app.api.auth import client_meta
from app.core.security import require_data_admin, require_data_manager
from app.db.database import get_db
from app.schemas.data_management import (
    DictionaryOut,
    ConfirmImportRequest,
    FieldTemplateOut,
    FieldMappingUpdate,
    ImportErrorOut,
    JobOut,
    PaginatedJobs,
    PreviewResult,
    UploadResult,
    ValidationResult,
    RollbackRequest,
)
from app.services import data_import_service, data_validation_service, data_version_service

router = APIRouter(prefix="/admin/data", tags=["data management"])


@router.get("/types")
def data_types(_actor=Depends(require_data_manager)):
    return data_validation_service.DATA_TYPES


@router.get("/templates", response_model=list[FieldTemplateOut])
def templates(
    data_type: str = Query(...),
    _actor=Depends(require_data_manager),
    db: Session = Depends(get_db),
):
    return data_validation_service.get_template_fields(db, data_type)


@router.get("/templates/download")
def download_template(
    data_type: str = Query(...),
    format: str = Query("csv", pattern="^(csv|tsv|bed)$"),
    _actor=Depends(require_data_manager),
    db: Session = Depends(get_db),
):
    fields = data_validation_service.get_template_fields(db, data_type)
    delimiter = "," if format == "csv" else "\t"
    buffer = StringIO(newline="")
    writer = csv.writer(buffer, delimiter=delimiter, lineterminator="\n")
    if format == "bed":
        spec = data_validation_service.IMPORT_SPECS[data_type]
        bed_fields = spec.get("bed_fields") or []
        if not bed_fields:
            from fastapi import HTTPException
            raise HTTPException(status_code=422, detail="A BED template is not available for this data type. Download the TSV template instead.")
        field_map = {field["field_name"]: field for field in fields}
        writer.writerow([f"# BED column order: {' | '.join(bed_fields)}"])
        writer.writerow([field_map.get(name, {}).get("example_value") or "." for name in bed_fields])
    else:
        writer.writerow([field["field_name"] for field in fields])
        writer.writerow([field.get("example_value") or "" for field in fields])
    content = "\ufeff" + buffer.getvalue()
    media_type = "text/csv" if format == "csv" else "text/tab-separated-values"
    return Response(
        content=content.encode("utf-8"),
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{data_type}_template.{format}"'},
    )


@router.post("/upload", response_model=UploadResult)
async def upload_data(
    request: Request,
    file: UploadFile = File(...),
    data_type: str = Form(...),
    update_mode: str = Form(...),
    update_scope_type: str | None = Form("all"),
    update_scope_value: str | None = Form(None),
    actor=Depends(require_data_manager),
    db: Session = Depends(get_db),
):
    ip_address, _ = client_meta(request)
    return await data_import_service.create_upload_job(
        db, file, data_type, update_mode, update_scope_type,
        update_scope_value, actor, ip_address,
    )


@router.post("/jobs/{job_id}/validate", response_model=ValidationResult)
def validate_job(
    job_id: int,
    request: Request,
    actor=Depends(require_data_manager),
    db: Session = Depends(get_db),
):
    job = data_import_service.get_job_for_user(db, job_id, actor)
    if job.status not in {"uploaded", "validation_failed", "validated"}:
        from fastapi import HTTPException
        raise HTTPException(status_code=409, detail="A job in the current state cannot be revalidated.")
    result = data_validation_service.validate_job_file(
        db, job, data_import_service.resolve_file_path(job.file)
    )
    ip_address, _ = client_meta(request)
    data_import_service.write_data_operation_log(
        db, actor, "data.validate", "data_import_job", job_id,
        f"Validation completed: {result['valid_rows']} valid rows and {result['error_rows']} invalid rows.", ip_address,
    )
    db.commit()
    return result


@router.put("/jobs/{job_id}/mapping", response_model=JobOut)
def update_job_mapping(
    job_id: int,
    payload: FieldMappingUpdate,
    request: Request,
    actor=Depends(require_data_manager),
    db: Session = Depends(get_db),
):
    ip_address, _ = client_meta(request)
    return data_import_service.update_mapping(
        db, job_id, actor, [item.model_dump() for item in payload.mappings], ip_address
    )


@router.get("/jobs", response_model=PaginatedJobs)
def jobs(
    data_type: str | None = None,
    status: str | None = None,
    created_by: int | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    actor=Depends(require_data_manager),
    db: Session = Depends(get_db),
):
    return data_import_service.list_jobs(
        db, actor, data_type, status, created_by,
        start_date, end_date, page, page_size,
    )


@router.get("/jobs/{job_id}", response_model=JobOut)
def job_detail(
    job_id: int,
    actor=Depends(require_data_manager),
    db: Session = Depends(get_db),
):
    return data_import_service.serialize_job(
        db, data_import_service.get_job_for_user(db, job_id, actor)
    )


@router.get("/jobs/{job_id}/preview", response_model=PreviewResult)
def job_preview(
    job_id: int,
    actor=Depends(require_data_manager),
    db: Session = Depends(get_db),
):
    return data_import_service.preview_job(db, job_id, actor)


@router.get("/jobs/{job_id}/errors", response_model=list[ImportErrorOut])
def job_errors(
    job_id: int,
    actor=Depends(require_data_manager),
    db: Session = Depends(get_db),
):
    return data_import_service.list_errors(db, job_id, actor)


@router.get("/jobs/{job_id}/errors/download")
def download_job_errors(
    job_id: int,
    actor=Depends(require_data_manager),
    db: Session = Depends(get_db),
):
    errors = data_import_service.list_errors(db, job_id, actor)
    buffer = StringIO(newline="")
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(["row_number", "field_name", "error_type", "error_message", "raw_value"])
    for item in errors:
        writer.writerow([item.row_number, item.field_name or "", item.error_type, item.error_message, item.raw_value or ""])
    return Response(
        content=("\ufeff" + buffer.getvalue()).encode("utf-8"),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="job_{job_id}_errors.csv"'},
    )


@router.get("/jobs/{job_id}/file")
def original_file(
    job_id: int,
    actor=Depends(require_data_manager),
    db: Session = Depends(get_db),
):
    job = data_import_service.get_job_for_user(db, job_id, actor)
    path = data_import_service.resolve_file_path(job.file)
    return FileResponse(path, filename=job.file.original_filename)


@router.post("/jobs/{job_id}/submit", response_model=JobOut)
def submit_job(
    job_id: int,
    request: Request,
    actor=Depends(require_data_manager),
    db: Session = Depends(get_db),
):
    ip_address, _ = client_meta(request)
    return data_import_service.submit_job(db, job_id, actor, ip_address)


@router.post("/jobs/{job_id}/confirm")
def confirm_job(
    job_id: int,
    request: Request,
    payload: ConfirmImportRequest | None = None,
    actor=Depends(require_data_admin),
    db: Session = Depends(get_db),
):
    ip_address, _ = client_meta(request)
    job, version = data_version_service.confirm_job(
        db, job_id, actor, ip_address, payload.confirmation if payload else None
    )
    return {"message": "Transactional production import completed; website queries have been synchronized.", "job": job, "version": version}


@router.post("/jobs/{job_id}/cancel", response_model=JobOut)
def cancel_job(
    job_id: int,
    request: Request,
    actor=Depends(require_data_manager),
    db: Session = Depends(get_db),
):
    ip_address, _ = client_meta(request)
    return data_import_service.cancel_job(db, job_id, actor, ip_address)


@router.get("/versions")
def versions(
    data_type: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    _actor=Depends(require_data_manager),
    db: Session = Depends(get_db),
):
    return data_version_service.list_versions(db, data_type, page, page_size)


@router.post("/versions/{version_id}/rollback")
def rollback_version(
    version_id: int,
    payload: RollbackRequest,
    request: Request,
    actor=Depends(require_data_admin),
    db: Session = Depends(get_db),
):
    ip_address, _ = client_meta(request)
    original, rollback_record = data_version_service.rollback_version(
        db, version_id, actor, ip_address, payload.confirmation
    )
    return {
        "message": "Release rollback completed; website queries have been restored to the pre-import state.",
        "original_version": original,
        "rollback_version": rollback_record,
    }


@router.get("/dictionary", response_model=list[DictionaryOut])
def dictionary(
    module_name: str | None = None,
    table_name: str | None = None,
    keyword: str | None = None,
    _actor=Depends(require_data_manager),
    db: Session = Depends(get_db),
):
    return data_version_service.list_dictionary(db, module_name, table_name, keyword)
