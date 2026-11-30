"""白名单业务表事务写入、备份与回滚。"""
from __future__ import annotations

import gzip
import hashlib
import json
from collections import defaultdict, deque
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import MetaData, Table, and_, delete, inspect, or_, select, update
from sqlalchemy.dialects.mysql import insert as mysql_insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.sql.sqltypes import Float, Integer, Numeric

from app.db.auth_models import AuthUser
from app.db.data_management_models import DataChangeLog, DataImportBackup, DataImportJob
from app.services.data_import_specs import IMPORT_SPECS
from app.services.data_validation_service import get_template_fields, normalize_parsed, parse_data_file


BACKEND_ROOT = Path(__file__).resolve().parents[2]
BACKUP_DIR = BACKEND_ROOT / "uploads" / "backups"


@dataclass
class WriteResult:
    inserted: int
    updated: int
    deleted: int
    skipped: int
    table_counts: dict[str, dict[str, int]]
    backup: DataImportBackup
    backup_path: Path


def _json_value(value: Any) -> Any:
    if isinstance(value, (datetime, date)):
        return value.isoformat(sep=" ")
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return value


def _row_dict(row: Any) -> dict[str, Any]:
    return {key: _json_value(value) for key, value in dict(row._mapping).items()}


class BusinessWriter:
    def __init__(self, db: Session, job: DataImportJob):
        self.db = db
        self.job = job
        self.spec = IMPORT_SPECS[job.data_type]
        self.metadata = MetaData()
        self.tables: dict[str, Table] = {}
        self.inspector = inspect(db.bind)
        self.snapshot: dict[str, dict[str, dict[str, Any]]] = defaultdict(dict)
        self.affected_keys: dict[str, dict[str, dict[str, Any]]] = defaultdict(dict)
        self.counts: dict[str, dict[str, int]] = defaultdict(lambda: {"inserted": 0, "updated": 0, "deleted": 0, "skipped": 0})
        self._child_fk_cache: dict[str, list[dict[str, Any]]] = {}
        for table_spec in self.spec["tables"]:
            self._table(table_spec["name"])

    def _table(self, name: str) -> Table:
        if name not in self.tables:
            if not self.inspector.has_table(name):
                raise HTTPException(status_code=500, detail=f"Target production table does not exist: {name}.")
            self.tables[name] = Table(name, self.metadata, autoload_with=self.db.bind)
        return self.tables[name]

    @staticmethod
    def _key_string(key: dict[str, Any]) -> str:
        return json.dumps(key, ensure_ascii=False, sort_keys=True, default=_json_value)

    def _pk(self, table_obj: Table, row: dict[str, Any]) -> dict[str, Any]:
        return {column.name: _json_value(row.get(column.name)) for column in table_obj.primary_key.columns}

    def _remember_before(self, table_obj: Table, row: dict[str, Any]) -> bool:
        key = self._pk(table_obj, row)
        if not key or any(value is None for value in key.values()):
            return False
        marker = self._key_string(key)
        if marker in self.snapshot[table_obj.name]:
            return False
        self.snapshot[table_obj.name][marker] = {key: _json_value(value) for key, value in row.items()}
        return True

    def _remember_affected(self, table_obj: Table, row: dict[str, Any]) -> None:
        key = self._pk(table_obj, row)
        if key and all(value is not None for value in key.values()):
            self.affected_keys[table_obj.name][self._key_string(key)] = key

    def _coerce(self, table_obj: Table, values: dict[str, Any]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for name, value in values.items():
            if name not in table_obj.c or value in ("", None) or table_obj.c[name].computed is not None:
                continue
            column_type = table_obj.c[name].type
            try:
                if isinstance(column_type, Integer):
                    value = int(value)
                elif isinstance(column_type, Numeric):
                    value = Decimal(str(value))
                elif isinstance(column_type, Float):
                    value = float(value)
            except (TypeError, ValueError, ArithmeticError) as exc:
                raise HTTPException(status_code=422, detail=f"Field {name} cannot be converted to the required database type: {value}.") from exc
            result[name] = value
        return result

    def _record_for_table(self, row: dict[str, Any], table_name: str, context: dict[str, Any]) -> dict[str, Any]:
        values: dict[str, Any] = {}
        for field in self.spec["fields"]:
            canonical = field["field_name"]
            value = row.get(canonical, "")
            if value in ("", None) and canonical in context:
                value = context[canonical]
            for target_table, target_column in field.get("targets", []):
                if target_table == table_name and value not in ("", None):
                    values[target_column] = value
        return self._coerce(self._table(table_name), values)

    @staticmethod
    def _condition(table_obj: Table, fields: list[str], values: dict[str, Any]):
        clauses = []
        for name in fields:
            value = values.get(name)
            clauses.append(table_obj.c[name].is_(None) if value is None else table_obj.c[name] == value)
        return and_(*clauses)

    def _find_existing(self, table_obj: Table, fields: list[str], values: dict[str, Any]) -> dict[str, Any] | None:
        if not fields or any(name not in values for name in fields):
            return None
        row = self.db.execute(select(table_obj).where(self._condition(table_obj, fields, values)).limit(1)).first()
        return _row_dict(row) if row else None

    def _scope_column(self, table_obj: Table, scope_type: str) -> str | None:
        candidates = {
            "chr": ["chr", "gene_chr", "super_chr", "enh_chr", "peaks_chr", "variant_chr"],
            "gene_id": ["gene_id", "target_gene_id"],
            "transcript_id": ["transcript_id", "target_transcript"],
            "enh_id": ["enh_id"],
            "tissue_id": ["tissue_id"],
            "srr_id": ["srr_id"],
            "node_id": ["node_id"],
            "edge_id": ["edge_id"],
            "node_type": ["node_type"],
            "edge_type": ["edge_type"],
            "genome_version": ["genome_version"],
            "mirna": ["mirna"],
        }.get(scope_type, [scope_type])
        return next((name for name in candidates if name in table_obj.c), None)

    def _children_with_cascade(self, parent_name: str) -> list[dict[str, Any]]:
        if parent_name in self._child_fk_cache:
            return self._child_fk_cache[parent_name]
        result = []
        for child_name in self.inspector.get_table_names():
            if child_name.startswith("data_") or child_name.startswith("auth_"):
                continue
            for fk in self.inspector.get_foreign_keys(child_name):
                if fk.get("referred_table") != parent_name:
                    continue
                ondelete = str((fk.get("options") or {}).get("ondelete") or "").upper()
                if ondelete in {"CASCADE", "SET NULL"}:
                    result.append({"table": child_name, "fk": fk, "ondelete": ondelete})
        self._child_fk_cache[parent_name] = result
        return result

    def _snapshot_cascade(self, parent_obj: Table, parent_rows: list[dict[str, Any]]) -> None:
        if not parent_rows:
            return
        for child_info in self._children_with_cascade(parent_obj.name):
            child_obj = self._table(child_info["table"])
            fk = child_info["fk"]
            local_cols = fk["constrained_columns"]
            remote_cols = fk["referred_columns"]
            new_children: list[dict[str, Any]] = []
            for offset in range(0, len(parent_rows), 200):
                clauses = []
                for parent in parent_rows[offset : offset + 200]:
                    clauses.append(and_(*[child_obj.c[local] == parent[remote] for local, remote in zip(local_cols, remote_cols)]))
                if not clauses:
                    continue
                for db_row in self.db.execute(select(child_obj).where(or_(*clauses))).all():
                    child = _row_dict(db_row)
                    if self._remember_before(child_obj, child):
                        new_children.append(child)
            if new_children and child_info["ondelete"] == "CASCADE":
                self._snapshot_cascade(child_obj, new_children)

    def _snapshot_rows(self, table_obj: Table, rows: list[dict[str, Any]], include_cascade: bool) -> None:
        new_rows = [row for row in rows if self._remember_before(table_obj, row)]
        if include_cascade and new_rows:
            self._snapshot_cascade(table_obj, new_rows)

    def _delete_for_replace(self) -> int:
        if self.job.update_mode not in {"replace_scope", "full_replace"}:
            return 0
        if self.job.update_mode == "replace_scope" and self.job.update_scope_type == "all":
            raise HTTPException(status_code=409, detail="Scoped replacement requires an explicit scope other than all records.")
        selected: list[tuple[Table, Any, list[dict[str, Any]]]] = []
        for table_spec in self.spec["tables"]:
            table_obj = self._table(table_spec["name"])
            if self.job.update_mode == "full_replace":
                condition = None
            else:
                column_name = self._scope_column(table_obj, self.job.update_scope_type or "")
                if not column_name:
                    continue
                condition = table_obj.c[column_name] == self.job.update_scope_value
            statement = select(table_obj)
            if condition is not None:
                statement = statement.where(condition)
            rows = [_row_dict(row) for row in self.db.execute(statement).all()]
            self._snapshot_rows(table_obj, rows, include_cascade=True)
            selected.append((table_obj, condition, rows))
        if self.job.update_mode == "replace_scope" and not selected:
            raise HTTPException(status_code=422, detail="The selected scope cannot be mapped to the target tables for this data type.")

        deleted_count = 0
        for table_obj, condition, rows in reversed(selected):
            if not rows:
                continue
            statement = delete(table_obj)
            if condition is not None:
                statement = statement.where(condition)
            self.db.execute(statement)
            count = len(rows)
            self.counts[table_obj.name]["deleted"] += count
            deleted_count += count
        self.db.flush()
        return deleted_count

    def _write_record(
        self,
        table_spec: dict[str, Any],
        record: dict[str, Any],
        context: dict[str, Any],
    ) -> None:
        table_obj = self._table(table_spec["name"])
        required = table_spec["required"]
        if not all(name in record and record[name] is not None for name in required):
            # 子表的一整组字段没有提供时允许跳过；主表缺失已由校验拦截。
            self.counts[table_obj.name]["skipped"] += 1
            return
        match_fields = table_spec["match"]
        existing = self._find_existing(table_obj, match_fields, record)
        if existing and self.job.update_mode == "append" and not table_spec.get("shared_parent"):
            key_text = ", ".join(f"{name}={record.get(name)}" for name in match_fields)
            raise HTTPException(status_code=409, detail=f"Append mode encountered an existing record: {table_obj.name}({key_text}).")

        changed = True
        if existing:
            if table_spec.get("shared_parent") and self.job.update_mode == "append":
                final = existing
                self.counts[table_obj.name]["skipped"] += 1
                changed = False
            else:
                self._snapshot_rows(table_obj, [existing], include_cascade=False)
                update_values = {
                    name: value for name, value in record.items()
                    if name not in {column.name for column in table_obj.primary_key.columns}
                }
                if update_values:
                    self.db.execute(update(table_obj).where(self._condition(table_obj, match_fields, record)).values(**update_values))
                final = {**existing, **record}
                self.counts[table_obj.name]["updated"] += 1
        else:
            try:
                result = self.db.execute(table_obj.insert().values(**record))
            except IntegrityError as exc:
                raise HTTPException(status_code=409, detail=f"A unique-key or foreign-key constraint was violated while writing {table_obj.name}: {exc.orig}") from exc
            final = dict(record)
            id_column = table_spec.get("id_column")
            if id_column and id_column not in final:
                inserted_pk = result.inserted_primary_key
                if inserted_pk:
                    final[id_column] = inserted_pk[0]
            self.counts[table_obj.name]["inserted"] += 1

        id_column = table_spec.get("id_column")
        if id_column and final.get(id_column) is not None:
            context[id_column] = final[id_column]
        if changed:
            self._remember_affected(table_obj, final)

    def write(self, rows: list[dict[str, Any]]) -> tuple[int, int, int, int]:
        deleted = self._delete_for_replace()
        for row in rows:
            context: dict[str, Any] = {}
            for table_spec in self.spec["tables"]:
                record = self._record_for_table(row, table_spec["name"], context)
                self._write_record(table_spec, record, context)
        self.db.flush()
        inserted = sum(item["inserted"] for item in self.counts.values())
        updated = sum(item["updated"] for item in self.counts.values())
        skipped = sum(item["skipped"] for item in self.counts.values())
        return inserted, updated, deleted, skipped

    def _restore_order(self) -> list[str]:
        names = set(self.snapshot) | set(self.affected_keys)
        if not names:
            return []
        incoming: dict[str, int] = {name: 0 for name in names}
        edges: dict[str, set[str]] = defaultdict(set)
        for child in names:
            for fk in self.inspector.get_foreign_keys(child):
                parent = fk.get("referred_table")
                if parent in names and child not in edges[parent]:
                    edges[parent].add(child)
                    incoming[child] += 1
        queue = deque(sorted(name for name, degree in incoming.items() if degree == 0))
        order: list[str] = []
        while queue:
            name = queue.popleft()
            order.append(name)
            for child in sorted(edges[name]):
                incoming[child] -= 1
                if incoming[child] == 0:
                    queue.append(child)
        return order + sorted(names - set(order))

    def save_backup(self, actor: AuthUser) -> tuple[DataImportBackup, Path]:
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        filename = f"job_{self.job.job_id}_{uuid4().hex}.json.gz"
        path = BACKUP_DIR / filename
        before_rows = {name: list(rows.values()) for name, rows in self.snapshot.items()}
        affected = {name: list(keys.values()) for name, keys in self.affected_keys.items()}
        manifest = {
            "format_version": 1,
            "job_id": self.job.job_id,
            "data_type": self.job.data_type,
            "update_mode": self.job.update_mode,
            "created_at": datetime.now().isoformat(),
            "restore_order": self._restore_order(),
            "before_rows": before_rows,
            "affected_keys": affected,
        }
        with gzip.open(path, "wt", encoding="utf-8") as handle:
            json.dump(manifest, handle, ensure_ascii=False, separators=(",", ":"), default=_json_value)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        row_count = sum(len(rows) for rows in before_rows.values())
        backup = DataImportBackup(
            job_id=self.job.job_id,
            file_path=str(Path("uploads") / "backups" / filename),
            file_sha256=digest,
            row_count=row_count,
            status="active",
            created_by=actor.user_id,
        )
        self.db.add(backup)
        self.db.flush()
        return backup, path


def import_job_rows(db: Session, job: DataImportJob, actor: AuthUser, file_path: Path) -> WriteResult:
    parsed = parse_data_file(file_path, job.file.file_format, job.data_type)
    rows, _mapping = normalize_parsed(job, parsed, get_template_fields(db, job.data_type))
    writer = BusinessWriter(db, job)
    inserted, updated, deleted, skipped = writer.write(rows)
    backup, backup_path = writer.save_backup(actor)
    return WriteResult(inserted, updated, deleted, skipped, dict(writer.counts), backup, backup_path)


def write_change_summaries(db: Session, job: DataImportJob, version_id: int, result: WriteResult) -> None:
    for table_name, counts in result.table_counts.items():
        for change_type, key in (("insert", "inserted"), ("update", "updated"), ("delete", "deleted")):
            if not counts[key]:
                continue
            db.add(
                DataChangeLog(
                    version_id=version_id,
                    job_id=job.job_id,
                    target_table=table_name,
                    primary_key_value=f"BATCH:{job.job_id}",
                    change_type=change_type,
                    old_value={"backup_id": result.backup.backup_id} if change_type in {"update", "delete"} else None,
                    new_value={"row_count": counts[key], "mode": job.update_mode},
                )
            )


def _load_backup(backup: DataImportBackup) -> tuple[Path, dict[str, Any]]:
    path = (BACKEND_ROOT / backup.file_path).resolve()
    if path.parent != BACKUP_DIR.resolve() or not path.exists():
        raise HTTPException(status_code=409, detail="The rollback backup file does not exist.")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != backup.file_sha256:
        raise HTTPException(status_code=409, detail="Rollback backup verification failed; the file may have been modified.")
    with gzip.open(path, "rt", encoding="utf-8") as handle:
        manifest = json.load(handle)
    if manifest.get("job_id") != backup.job_id or manifest.get("format_version") != 1:
        raise HTTPException(status_code=409, detail="The rollback backup format or job identifier does not match.")
    return path, manifest


def rollback_backup(db: Session, backup: DataImportBackup) -> dict[str, int]:
    _path, manifest = _load_backup(backup)
    metadata = MetaData()
    tables: dict[str, Table] = {}

    def get_table(name: str) -> Table:
        if name not in tables:
            tables[name] = Table(name, metadata, autoload_with=db.bind)
        return tables[name]

    deleted = restored = 0
    order = manifest.get("restore_order") or sorted(
        set(manifest.get("before_rows", {})) | set(manifest.get("affected_keys", {}))
    )
    for table_name in reversed(order):
        table_obj = get_table(table_name)
        primary_names = [column.name for column in table_obj.primary_key.columns]
        before_key_markers = {
            json.dumps({name: row.get(name) for name in primary_names}, ensure_ascii=False, sort_keys=True, default=_json_value)
            for row in manifest.get("before_rows", {}).get(table_name, [])
        }
        for key in manifest.get("affected_keys", {}).get(table_name, []):
            marker = json.dumps(key, ensure_ascii=False, sort_keys=True, default=_json_value)
            # 原本就存在的记录直接在下方 upsert 恢复，避免先删父记录触发无关级联。
            if marker in before_key_markers:
                continue
            clauses = [table_obj.c[name].is_(None) if value is None else table_obj.c[name] == value for name, value in key.items()]
            result = db.execute(delete(table_obj).where(and_(*clauses)))
            deleted += max(0, result.rowcount or 0)
    db.flush()

    for table_name in order:
        table_obj = get_table(table_name)
        for row in manifest.get("before_rows", {}).get(table_name, []):
            writable_row = {
                name: value for name, value in row.items()
                if name in table_obj.c and table_obj.c[name].computed is None
            }
            statement = mysql_insert(table_obj).values(**writable_row)
            update_values = {
                column.name: statement.inserted[column.name]
                for column in table_obj.columns
                if column.name not in {pk.name for pk in table_obj.primary_key.columns}
                and column.computed is None
            }
            if update_values:
                statement = statement.on_duplicate_key_update(**update_values)
            db.execute(statement)
            restored += 1
    db.flush()
    return {"deleted_rows": deleted, "restored_rows": restored}
