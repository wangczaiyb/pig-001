"""数据管理中心 API 数据结构。"""
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class DataTypeInfo(BaseModel):
    key: str
    name: str
    target_table: str
    description: str
    scope_options: list[str]


class FieldTemplateOut(BaseModel):
    template_id: int | None = None
    data_type: str
    target_table: str
    field_name: str
    field_name_cn: str
    data_type_sql: str
    is_required: bool
    is_primary_key: bool
    is_foreign_key: bool
    example_value: str | None = None
    description: str | None = None
    sort_order: int = 0


class FieldMappingOut(BaseModel):
    source_field: str
    target_field: str | None
    is_required: bool = False
    description: str | None = None


class FieldMappingUpdate(BaseModel):
    mappings: list[FieldMappingOut]


class ConfirmImportRequest(BaseModel):
    confirmation: str | None = Field(default=None, max_length=128)


class RollbackRequest(BaseModel):
    confirmation: str = Field(min_length=1, max_length=128)


class UploadResult(BaseModel):
    file_id: int
    job_id: int
    filename: str
    file_size: int
    file_format: str
    headers: list[str]
    preview_rows: list[dict[str, Any]]
    total_rows: int
    field_mapping: list[FieldMappingOut]


class ValidationCheck(BaseModel):
    key: str
    label: str
    status: Literal["passed", "failed", "warning"]
    message: str


class ValidationResult(BaseModel):
    job_id: int
    status: str
    total_rows: int
    valid_rows: int
    error_rows: int
    imported_rows: int = 0
    skipped_rows: int = 0
    field_mapping: list[FieldMappingOut] = Field(default_factory=list)
    validation_summary: dict[str, Any] = Field(default_factory=dict)
    checks: list[ValidationCheck]


class JobOut(BaseModel):
    job_id: int
    job_name: str
    data_type: str
    target_table: str
    update_mode: str
    update_scope_type: str | None = None
    update_scope_value: str | None = None
    file_id: int | None = None
    filename: str | None = None
    file_size: int = 0
    total_rows: int
    valid_rows: int
    error_rows: int
    status: str
    created_by: int
    created_by_name: str | None = None
    confirmed_by: int | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None
    message: str | None = None
    created_at: datetime
    updated_at: datetime


class PaginatedJobs(BaseModel):
    total: int
    page: int
    page_size: int
    items: list[JobOut]


class PreviewResult(BaseModel):
    job_id: int
    headers: list[str]
    rows: list[dict[str, Any]]
    total_rows: int
    valid_rows: int
    error_rows: int
    error_row_numbers: list[int]


class ImportErrorOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    error_id: int
    job_id: int
    row_number: int
    field_name: str | None = None
    error_type: str
    error_message: str
    raw_value: str | None = None
    created_at: datetime


class VersionOut(BaseModel):
    version_id: int
    version_no: str
    data_type: str
    target_tables: str
    update_mode: str
    update_scope_type: str | None = None
    update_scope_value: str | None = None
    inserted_rows: int
    updated_rows: int
    deleted_rows: int
    is_current: bool
    job_id: int | None = None
    created_by: int
    created_by_name: str | None = None
    description: str | None = None
    state: str = "active"
    rollback_of_version_id: int | None = None
    created_at: datetime


class DictionaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    dict_id: int
    module_name: str
    table_name: str
    table_name_cn: str
    field_name: str
    field_name_cn: str
    data_type_sql: str
    is_primary_key: bool
    is_foreign_key: bool
    is_required: bool
    example_value: str | None = None
    description: str | None = None


class MessageWithJob(BaseModel):
    message: str
    job: JobOut | None = None
    version: VersionOut | None = None
