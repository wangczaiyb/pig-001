"""数据管理中心 ORM。科研业务表由受限反射写入器按白名单操作。"""
from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, Integer, JSON, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class DataImportFile(Base):
    __tablename__ = "data_import_files"

    file_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    original_filename: Mapped[str] = mapped_column(String(255))
    stored_filename: Mapped[str] = mapped_column(String(255), unique=True)
    file_path: Mapped[str] = mapped_column(String(500))
    file_format: Mapped[str] = mapped_column(String(16))
    file_size: Mapped[int] = mapped_column(BigInteger, default=0)
    file_md5: Mapped[str] = mapped_column(String(64), unique=True)
    uploaded_by: Mapped[int] = mapped_column(BigInteger, ForeignKey("auth_users.user_id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=text("CURRENT_TIMESTAMP"))


class DataImportJob(Base):
    __tablename__ = "data_import_jobs"

    job_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    job_name: Mapped[str] = mapped_column(String(255))
    data_type: Mapped[str] = mapped_column(String(64), index=True)
    target_table: Mapped[str] = mapped_column(String(128))
    update_mode: Mapped[str] = mapped_column(String(32))
    update_scope_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    update_scope_value: Mapped[str | None] = mapped_column(String(255), nullable=True)
    file_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("data_import_files.file_id"), nullable=True)
    total_rows: Mapped[int] = mapped_column(Integer, default=0)
    valid_rows: Mapped[int] = mapped_column(Integer, default=0)
    error_rows: Mapped[int] = mapped_column(Integer, default=0)
    imported_rows: Mapped[int] = mapped_column(Integer, default=0)
    skipped_rows: Mapped[int] = mapped_column(Integer, default=0)
    field_mapping: Mapped[list | None] = mapped_column(JSON, nullable=True)
    validation_summary: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="uploaded", index=True)
    created_by: Mapped[int] = mapped_column(BigInteger, ForeignKey("auth_users.user_id"), index=True)
    confirmed_by: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("auth_users.user_id"), nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=text("CURRENT_TIMESTAMP"))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=text("CURRENT_TIMESTAMP"), onupdate=datetime.now
    )
    file: Mapped[DataImportFile | None] = relationship(lazy="joined")


class DataImportError(Base):
    __tablename__ = "data_import_errors"

    error_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    job_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("data_import_jobs.job_id", ondelete="CASCADE"), index=True
    )
    row_number: Mapped[int] = mapped_column("row_number", Integer, default=0, quote=True)
    field_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    error_type: Mapped[str] = mapped_column(String(128), index=True)
    error_message: Mapped[str] = mapped_column(Text)
    raw_value: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=text("CURRENT_TIMESTAMP"))


class DataVersion(Base):
    __tablename__ = "data_versions"

    version_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    version_no: Mapped[str] = mapped_column(String(64))
    data_type: Mapped[str] = mapped_column(String(64), index=True)
    target_tables: Mapped[str] = mapped_column(Text)
    update_mode: Mapped[str] = mapped_column(String(64))
    update_scope_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    update_scope_value: Mapped[str | None] = mapped_column(String(255), nullable=True)
    inserted_rows: Mapped[int] = mapped_column(Integer, default=0)
    updated_rows: Mapped[int] = mapped_column(Integer, default=0)
    deleted_rows: Mapped[int] = mapped_column(Integer, default=0)
    is_current: Mapped[int] = mapped_column(Integer, default=0)
    job_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("data_import_jobs.job_id"), nullable=True)
    created_by: Mapped[int] = mapped_column(BigInteger, ForeignKey("auth_users.user_id"))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    state: Mapped[str] = mapped_column(String(32), default="active")
    rollback_of_version_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=text("CURRENT_TIMESTAMP"))


class DataChangeLog(Base):
    __tablename__ = "data_change_logs"

    change_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    version_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("data_versions.version_id"), nullable=True)
    job_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("data_import_jobs.job_id"), nullable=True)
    target_table: Mapped[str] = mapped_column(String(128))
    primary_key_value: Mapped[str | None] = mapped_column(String(255), nullable=True)
    change_type: Mapped[str] = mapped_column(String(16))
    old_value: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    new_value: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=text("CURRENT_TIMESTAMP"))


class DataImportBackup(Base):
    __tablename__ = "data_import_backups"

    backup_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    job_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("data_import_jobs.job_id"), unique=True)
    version_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("data_versions.version_id"), nullable=True)
    file_path: Mapped[str] = mapped_column(String(500))
    file_sha256: Mapped[str] = mapped_column(String(64))
    row_count: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(32), default="active")
    created_by: Mapped[int] = mapped_column(BigInteger, ForeignKey("auth_users.user_id"))
    rolled_back_by: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("auth_users.user_id"), nullable=True)
    rolled_back_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=text("CURRENT_TIMESTAMP"))


class DataTableTemplate(Base):
    __tablename__ = "data_table_templates"

    template_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    data_type: Mapped[str] = mapped_column(String(64), index=True)
    target_table: Mapped[str] = mapped_column(String(128))
    field_name: Mapped[str] = mapped_column(String(128))
    field_name_cn: Mapped[str] = mapped_column(String(128))
    data_type_sql: Mapped[str] = mapped_column(String(255))
    is_required: Mapped[int] = mapped_column(Integer, default=0)
    is_primary_key: Mapped[int] = mapped_column(Integer, default=0)
    is_foreign_key: Mapped[int] = mapped_column(Integer, default=0)
    example_value: Mapped[str | None] = mapped_column(String(255), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=text("CURRENT_TIMESTAMP"))


class DataDictionary(Base):
    __tablename__ = "data_dictionary"

    dict_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    module_name: Mapped[str] = mapped_column(String(128), index=True)
    table_name: Mapped[str] = mapped_column(String(128), index=True)
    table_name_cn: Mapped[str] = mapped_column(String(128))
    field_name: Mapped[str] = mapped_column(String(128))
    field_name_cn: Mapped[str] = mapped_column(String(128))
    data_type_sql: Mapped[str] = mapped_column(String(255))
    is_primary_key: Mapped[int] = mapped_column(Integer, default=0)
    is_foreign_key: Mapped[int] = mapped_column(Integer, default=0)
    is_required: Mapped[int] = mapped_column(Integer, default=0)
    example_value: Mapped[str | None] = mapped_column(String(255), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=text("CURRENT_TIMESTAMP"))
