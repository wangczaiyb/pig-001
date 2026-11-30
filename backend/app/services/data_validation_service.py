"""上传文件解析、字段映射与正式入库前校验。"""
from __future__ import annotations

import csv
import gzip
import json
import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Iterable

from fastapi import HTTPException
from sqlalchemy import MetaData, Table, bindparam, delete, inspect as sqlalchemy_inspect, select, text, tuple_
from sqlalchemy.orm import Session

from app.db.data_management_models import DataImportError, DataImportJob, DataTableTemplate
from app.services.data_import_specs import (
    IMPORT_SPECS,
    alias_map,
    data_types,
    english_field_description,
    english_field_label,
    field_by_name,
    get_spec,
)


DATA_TYPES = data_types()
DATA_TYPE_MAP = {item["key"]: item for item in DATA_TYPES}
MAX_STORED_ERRORS = 20_000
CHROMOSOME_RE = re.compile(r"^(?:chr)?(?:[0-9]{1,2}|x|y|m|mt)$", re.IGNORECASE)


@dataclass
class ParsedData:
    headers: list[str]
    rows: list[dict[str, Any]]
    row_numbers: list[int]
    malformed_rows: set[int]
    headerless: bool = False


def get_data_type(data_type: str) -> dict[str, Any]:
    item = DATA_TYPE_MAP.get(data_type)
    if not item:
        raise HTTPException(status_code=422, detail="Unsupported data type.")
    return item


def _normalize_rule(data_type: str, field: dict[str, Any], order: int) -> dict[str, Any]:
    return {
        "template_id": field.get("template_id"),
        "data_type": data_type,
        "target_table": ",".join(item["name"] for item in IMPORT_SPECS[data_type]["tables"]),
        "field_name": field["field_name"],
        "field_name_cn": english_field_label(field["field_name"]),
        "data_type_sql": field.get("data_type_sql", "VARCHAR(255)"),
        "is_required": bool(field.get("is_required", False)),
        "is_primary_key": bool(field.get("is_primary_key", False)),
        "is_foreign_key": bool(field.get("is_foreign_key", False)),
        "example_value": field.get("example_value"),
        "description": english_field_description(field),
        "sort_order": field.get("sort_order", order),
    }


def get_template_fields(db: Session, data_type: str) -> list[dict[str, Any]]:
    """返回代码白名单定义；数据库模板仅提供稳定 template_id。"""
    get_data_type(data_type)
    saved = {
        row.field_name: row.template_id
        for row in db.scalars(
            select(DataTableTemplate).where(DataTableTemplate.data_type == data_type)
        ).all()
    }
    result = []
    for order, item in enumerate(IMPORT_SPECS[data_type]["fields"], 1):
        copy = dict(item)
        copy["template_id"] = saved.get(item["field_name"])
        result.append(_normalize_rule(data_type, copy, order))
    return result


def get_template_fields_stub(data_type: str) -> list[dict[str, Any]]:
    get_data_type(data_type)
    return [
        _normalize_rule(data_type, item, order)
        for order, item in enumerate(IMPORT_SPECS[data_type]["fields"], 1)
    ]


def _open_text(path: Path):
    if path.suffix.lower() == ".gz":
        return gzip.open(path, "rt", encoding="utf-8-sig", newline="")
    return path.open("r", encoding="utf-8-sig", newline="")


def _looks_like_bed(first: list[str]) -> bool:
    if len(first) < 3 or not CHROMOSOME_RE.match(first[0].strip()):
        return False
    try:
        int(first[1])
        int(first[2])
        return True
    except ValueError:
        return False


def parse_data_file(path: Path, file_format: str, data_type: str) -> ParsedData:
    """读取上传文件。

    CSV/TSV 要求表头；BED 可无表头，并忽略 UCSC 的 track/browser/# 注释行。
    """
    spec = get_spec(data_type)
    if not spec:
        raise HTTPException(status_code=422, detail="Unsupported data type.")
    if not path.exists() or path.stat().st_size == 0:
        raise HTTPException(status_code=422, detail="The uploaded file is empty.")
    try:
        if file_format == "json":
            with _open_text(path) as handle:
                payload = json.load(handle)
            if isinstance(payload, dict):
                payload = payload.get("items", payload.get("data", []))
            if not isinstance(payload, list) or not all(isinstance(row, dict) for row in payload):
                raise ValueError("The top-level JSON value must be an object array or contain an items/data array.")
            headers = list(dict.fromkeys(str(key) for row in payload for key in row.keys()))
            rows = [{str(key): value for key, value in row.items()} for row in payload]
            return ParsedData(headers, rows, list(range(1, len(rows) + 1)), set())

        delimiter = "," if file_format == "csv" else "\t"
        indexed_rows: list[tuple[int, list[str]]] = []
        with _open_text(path) as handle:
            reader = csv.reader(handle, delimiter=delimiter)
            for line_no, raw in enumerate(reader, 1):
                if not raw or not any(cell.strip() for cell in raw):
                    continue
                first_cell = raw[0].strip()
                if file_format == "bed" and (
                    first_cell.startswith("#")
                    or first_cell.lower().startswith("track ")
                    or first_cell.lower().startswith("browser ")
                ):
                    continue
                indexed_rows.append((line_no, [cell.strip() for cell in raw]))
        if not indexed_rows:
            raise ValueError("The file does not contain any readable data rows.")

        first_line_no, first = indexed_rows[0]
        headerless = file_format == "bed" and _looks_like_bed(first)
        if headerless:
            bed_fields = list(spec.get("bed_fields") or [])
            if not bed_fields:
                raise ValueError("This data type does not support headerless BED input. Use a TSV or CSV file with headers.")
            headers = bed_fields[: len(first)]
            if len(first) > len(headers):
                headers.extend(f"extra_column_{i}" for i in range(len(headers) + 1, len(first) + 1))
            data_rows = indexed_rows
        else:
            headers = first
            if len(set(x.lower() for x in headers)) != len(headers):
                raise ValueError("The file header contains duplicate field names.")
            data_rows = indexed_rows[1:]

        malformed: set[int] = set()
        rows: list[dict[str, Any]] = []
        row_numbers: list[int] = []
        for line_no, raw in data_rows:
            if len(raw) != len(headers):
                malformed.add(line_no)
            padded = raw[: len(headers)] + [""] * max(0, len(headers) - len(raw))
            rows.append({headers[i]: padded[i] for i in range(len(headers))})
            row_numbers.append(line_no)
        return ParsedData(headers, rows, row_numbers, malformed, headerless=headerless)
    except UnicodeDecodeError as exc:
        raise HTTPException(status_code=422, detail="The file is not UTF-8 encoded. Save it as UTF-8 and upload it again.") from exc
    except (OSError, csv.Error, json.JSONDecodeError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=f"File parsing failed: {exc}") from exc


def field_mapping(headers: list[str], rules: list[dict[str, Any]], data_type: str) -> list[dict[str, Any]]:
    aliases = alias_map(data_type)
    rule_map = {rule["field_name"]: rule for rule in rules}
    result = []
    for source in headers:
        canonical = aliases.get(source.strip().lower())
        target = rule_map.get(canonical or "")
        result.append(
            {
                "source_field": source,
                "target_field": canonical,
                "is_required": bool(target and target["is_required"]),
                "description": target.get("description") if target else "Unmatched fields are ignored unless manually mapped before validation.",
            }
        )
    return result


def active_mapping(job: DataImportJob, parsed: ParsedData, rules: list[dict[str, Any]]) -> list[dict[str, Any]]:
    saved = job.field_mapping if isinstance(job.field_mapping, list) else None
    if saved:
        source_set = set(parsed.headers)
        return [item for item in saved if item.get("source_field") in source_set]
    return field_mapping(parsed.headers, rules, job.data_type)


def _clean(value: Any) -> Any:
    if value is None:
        return ""
    if isinstance(value, str):
        value = value.strip()
        return "" if value in {".", "NA", "N/A", "null", "NULL"} else value
    return value


def normalize_row(data_type: str, raw: dict[str, Any], mapping: Iterable[dict[str, Any]]) -> dict[str, Any]:
    row: dict[str, Any] = {}
    for item in mapping:
        source = item.get("source_field")
        target = item.get("target_field")
        if source and target and source in raw:
            value = _clean(raw[source])
            if value != "" or target not in row:
                row[target] = value

    # BED/常见文件的安全派生字段。
    if data_type.startswith("enhancer_") and not row.get("enh_id") and all(row.get(x) != "" for x in ("chr", "start_pos", "end_pos")):
        row["enh_id"] = f"ENH_{row['chr']}_{row['start_pos']}_{row['end_pos']}"
    if data_type == "enhancer_basic":
        if not row.get("enh_id") and all(row.get(x) != "" for x in ("chr", "start_pos", "end_pos")):
            row["enh_id"] = f"ENH_{row['chr']}_{row['start_pos']}_{row['end_pos']}"
        if not row.get("length") and row.get("start_pos") != "" and row.get("end_pos") != "":
            try:
                row["length"] = int(row["end_pos"]) - int(row["start_pos"])
            except (TypeError, ValueError):
                pass
        row.setdefault("genome_version", "Sus_scrofa_11.1")
    elif data_type == "enhancer_epigenomic" and row.get("start_pos") != "" and row.get("end_pos") != "":
        mark = str(row.get("signal_type") or "H3K27ac").lower().replace("-", "")
        prefix = {"h3k27ac": "h3k27ac", "h3k4me1": "h3k4me1", "h3k4me3": "h3k4me3", "atac": "atac"}.get(mark)
        if prefix:
            row.setdefault(f"{prefix}_start", row["start_pos"])
            row.setdefault(f"{prefix}_end", row["end_pos"])
    elif data_type == "enhancer_erna":
        row.setdefault("expression_type", "TPM")
    elif data_type == "enhancer_tissue" and not row.get("num_tissues_present") and row.get("active_tissues"):
        row["num_tissues_present"] = len([x for x in re.split(r"[,;|]", str(row["active_tissues"])) if x.strip()])
    elif data_type == "gene_transcript":
        if not row.get("gene_id") and all(row.get(x) != "" for x in ("gene_chr", "gene_start", "gene_end")):
            row["gene_id"] = f"GENE_{row['gene_chr']}_{row['gene_start']}_{row['gene_end']}"
        strand = str(row.get("gene_strand", "")).strip()
        row["gene_strand"] = -1 if strand in {"-", "-1"} else 1 if strand in {"", "+", "+1", "1"} else strand
        if not row.get("gene_length") and row.get("gene_start") != "" and row.get("gene_end") != "":
            try:
                row["gene_length"] = int(row["gene_end"]) - int(row["gene_start"])
            except (TypeError, ValueError):
                pass
        row.setdefault("genome_version", "Sus_scrofa_11.1")
    elif data_type == "multiomics_cpg" and not row.get("length_bp") and row.get("start_pos") != "" and row.get("end_pos") != "":
        try:
            row["length_bp"] = int(row["end_pos"]) - int(row["start_pos"])
        except (TypeError, ValueError):
            pass
    elif data_type == "multiomics_snp" and not row.get("end_pos") and row.get("pos") != "":
        try:
            row["end_pos"] = int(row["pos"]) + 1
        except (TypeError, ValueError):
            pass
    elif data_type == "eqtl":
        if not row.get("variant_chr") and row.get("enh_chr"):
            row["variant_chr"] = row["enh_chr"]
        if not row.get("variant_start") and row.get("enh_start") != "":
            row["variant_start"] = row["enh_start"]
        if not row.get("variant_end") and row.get("enh_end") != "":
            row["variant_end"] = row["enh_end"]
    elif data_type == "sample_expression":
        row.setdefault("expression_type", "TPM")
    return row


def normalize_parsed(job: DataImportJob, parsed: ParsedData, rules: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    mapping = active_mapping(job, parsed, rules)
    return [normalize_row(job.data_type, raw, mapping) for raw in parsed.rows], mapping


def _add_error(
    errors: list[DataImportError], job_id: int, row_number: int, field_name: str | None,
    error_type: str, message: str, raw_value: Any = None,
) -> None:
    if len(errors) >= MAX_STORED_ERRORS:
        return
    errors.append(
        DataImportError(
            job_id=job_id,
            row_number=row_number,
            field_name=field_name,
            error_type=error_type,
            error_message=message,
            raw_value=None if raw_value is None else str(raw_value)[:4000],
        )
    )


def _required_fields(spec: dict[str, Any]) -> set[str]:
    required: set[str] = set()
    for table_spec in spec["tables"]:
        # 多表文件的子表可以整段留空；字段级 required 只约束主数据与显式必填项。
        if table_spec is spec["tables"][0]:
            required.update(table_spec["required"])
    required.update(item["field_name"] for item in spec["fields"] if item.get("is_required"))
    return required


def _duplicate_fields(spec: dict[str, Any], row: dict[str, Any]) -> list[str]:
    for table_spec in reversed(spec["tables"]):
        fields = table_spec["match"]
        if fields and all(str(row.get(name, "")).strip() for name in fields):
            return fields
    return []


def _batched(values: list[str], size: int = 1000):
    for offset in range(0, len(values), size):
        yield values[offset : offset + size]


def validate_job_file(db: Session, job: DataImportJob, file_path: Path) -> dict[str, Any]:
    spec = IMPORT_SPECS[job.data_type]
    job.status = "validating"
    db.flush()
    db.execute(delete(DataImportError).where(DataImportError.job_id == job.job_id))
    parsed = parse_data_file(file_path, job.file.file_format, job.data_type)
    rules = get_template_fields(db, job.data_type)
    rows, mapping = normalize_parsed(job, parsed, rules)
    mapped_targets = [item.get("target_field") for item in mapping if item.get("target_field")]
    errors: list[DataImportError] = []
    error_rows: set[int] = set(parsed.malformed_rows)

    duplicate_targets = sorted({x for x in mapped_targets if mapped_targets.count(x) > 1})
    for target in duplicate_targets:
        _add_error(errors, job.job_id, 0, target, "duplicate_mapping", f"Multiple source fields map to the same target field: {target}.")
    for row_number in parsed.malformed_rows:
        _add_error(errors, job.job_id, row_number, None, "invalid_row_shape", "The number of columns in this row does not match the header.")

    required = _required_fields(spec)
    fields = field_by_name(job.data_type)
    seen_keys: set[tuple[str, ...]] = set()
    empty_errors = numeric_errors = coordinate_errors = enum_errors = duplicate_errors = length_errors = 0
    scope_errors = 0
    expected_tissue_id = (
        str(job.update_scope_value or "").strip()
        if job.update_scope_type == "tissue_id"
        else ""
    )
    for row, row_number in zip(rows, parsed.row_numbers):
        if expected_tissue_id:
            actual_tissue_id = str(row.get("tissue_id", "")).strip()
            if actual_tissue_id != expected_tissue_id:
                scope_errors += 1
                error_rows.add(row_number)
                _add_error(
                    errors,
                    job.job_id,
                    row_number,
                    "tissue_id",
                    "scope_mismatch",
                    f"The tissue_id in every row must exactly match the selected batch scope: {expected_tissue_id}.",
                    actual_tissue_id or "(empty)",
                )

        for name in required:
            if str(row.get(name, "")).strip() == "":
                empty_errors += 1
                error_rows.add(row_number)
                _add_error(errors, job.job_id, row_number, name, "empty_value", f"Required field {name} must not be empty.")

        for name, value in row.items():
            if value == "" or name not in fields:
                continue
            sql_type = fields[name]["data_type_sql"].upper()
            if "INT" in sql_type or "BIGINT" in sql_type:
                try:
                    int(value)
                except (TypeError, ValueError):
                    numeric_errors += 1
                    error_rows.add(row_number)
                    _add_error(errors, job.job_id, row_number, name, "invalid_type", f"{name} must be an integer.", value)
            elif any(kind in sql_type for kind in ("DECIMAL", "FLOAT", "DOUBLE")):
                try:
                    Decimal(str(value))
                except (InvalidOperation, ValueError):
                    numeric_errors += 1
                    error_rows.add(row_number)
                    _add_error(errors, job.job_id, row_number, name, "invalid_type", f"{name} must be numeric.", value)
            match = re.search(r"(?:VAR)?CHAR\((\d+)\)", sql_type)
            if match and len(str(value)) > int(match.group(1)):
                length_errors += 1
                error_rows.add(row_number)
                _add_error(errors, job.job_id, row_number, name, "value_too_long", f"{name} exceeds the maximum length of {match.group(1)} characters.", value)

        for start_field, end_field in spec.get("coordinates", []):
            if row.get(start_field, "") == "" and row.get(end_field, "") == "":
                continue
            try:
                start_value, end_value = int(row[start_field]), int(row[end_field])
                if start_value < 0 or start_value >= end_value:
                    raise ValueError
            except (KeyError, TypeError, ValueError):
                coordinate_errors += 1
                error_rows.add(row_number)
                _add_error(errors, job.job_id, row_number, start_field, "invalid_coordinate", f"Coordinates must satisfy 0 ≤ {start_field} < {end_field}.", f"{row.get(start_field)}-{row.get(end_field)}")

        for name, allowed in spec.get("enums", {}).items():
            value = str(row.get(name, "")).strip()
            if value and value not in allowed:
                enum_errors += 1
                error_rows.add(row_number)
                _add_error(errors, job.job_id, row_number, name, "invalid_enum", f"{name} must be one of: {', '.join(sorted(allowed))}.", value)

        key_fields = _duplicate_fields(spec, row)
        if key_fields:
            key = tuple(str(row.get(name, "")).strip() for name in key_fields)
            if key in seen_keys:
                duplicate_errors += 1
                error_rows.add(row_number)
                _add_error(errors, job.job_id, row_number, ",".join(key_fields), "duplicate_primary_key", "Duplicate unique key within the uploaded file.", " | ".join(key))
            seen_keys.add(key)

    # 外键批量预检。可空外键为空时不报错。
    foreign_errors = 0
    inspector = sqlalchemy_inspect(db.bind)
    for field, table_name, target_field, _required in spec.get("foreign_keys", []):
        values = sorted({str(row.get(field, "")).strip() for row in rows if str(row.get(field, "")).strip()})
        if not values:
            continue
        if not inspector.has_table(table_name):
            for row, row_number in zip(rows, parsed.row_numbers):
                if row.get(field):
                    foreign_errors += 1
                    error_rows.add(row_number)
                    _add_error(errors, job.job_id, row_number, field, "foreign_table_missing", f"Referenced table {table_name} does not exist.")
            continue
        existing: set[str] = set()
        statement = text(f"SELECT `{target_field}` FROM `{table_name}` WHERE `{target_field}` IN :values").bindparams(bindparam("values", expanding=True))
        for batch in _batched(values):
            existing.update(str(value) for value in db.scalars(statement, {"values": batch}).all())
        for row, row_number in zip(rows, parsed.row_numbers):
            value = str(row.get(field, "")).strip()
            if value and value not in existing:
                foreign_errors += 1
                error_rows.add(row_number)
                _add_error(errors, job.job_id, row_number, field, "foreign_key_not_found", f"{field} was not found in {table_name}.{target_field}.", value)

    # 追加模式在提交审核前预检数据库唯一键，避免管理员确认时才发现重复。
    database_duplicate_errors = 0
    if job.update_mode == "append":
        metadata = MetaData()
        for table_spec in spec["tables"]:
            if table_spec.get("shared_parent"):
                continue
            match_fields = table_spec["match"]
            keyed_rows: dict[tuple[Any, ...], list[int]] = {}
            for row, row_number in zip(rows, parsed.row_numbers):
                key = tuple(row.get(name, "") for name in match_fields)
                if match_fields and all(value not in ("", None) for value in key):
                    keyed_rows.setdefault(key, []).append(row_number)
            if not keyed_rows:
                continue
            table_obj = Table(table_spec["name"], metadata, autoload_with=db.bind)
            keys = list(keyed_rows)
            existing_keys: set[tuple[str, ...]] = set()
            for offset in range(0, len(keys), 500):
                batch = keys[offset : offset + 500]
                if len(match_fields) == 1:
                    statement = select(table_obj.c[match_fields[0]]).where(table_obj.c[match_fields[0]].in_([key[0] for key in batch]))
                    existing_keys.update((str(value),) for value in db.scalars(statement).all())
                else:
                    statement = select(*[table_obj.c[name] for name in match_fields]).where(
                        tuple_(*[table_obj.c[name] for name in match_fields]).in_(batch)
                    )
                    existing_keys.update(tuple(str(value) for value in db_row) for db_row in db.execute(statement).all())
            for key, row_numbers in keyed_rows.items():
                if tuple(str(value) for value in key) not in existing_keys:
                    continue
                for row_number in row_numbers:
                    database_duplicate_errors += 1
                    error_rows.add(row_number)
                    _add_error(
                        errors, job.job_id, row_number, ",".join(match_fields), "database_duplicate",
                        f"A unique key already exists in {table_obj.name}. Use upsert mode or correct the file.",
                        " | ".join(str(value) for value in key),
                    )

    if duplicate_targets:
        error_rows.update(parsed.row_numbers)
    db.add_all(errors)
    job.field_mapping = mapping
    job.validation_summary = {
        "stored_error_count": len(errors),
        "error_limit_reached": len(errors) >= MAX_STORED_ERRORS,
        "headerless_bed": parsed.headerless,
        "scope_error_count": scope_errors,
    }
    job.total_rows = len(rows)
    job.error_rows = len(error_rows)
    job.valid_rows = max(0, job.total_rows - job.error_rows)
    job.status = "validated" if not error_rows and not duplicate_targets else "validation_failed"
    job.message = "Validation passed; the job can be submitted for administrator approval." if job.status == "validated" else f"Issues were found in {len(error_rows)} rows; {len(errors)} validation errors were recorded."
    checks = [
        {"key": "file_format", "label": "File Parsing", "status": "passed", "message": f"{job.file.file_format.upper()} parsed successfully: {len(rows)} rows."},
        {"key": "mapping", "label": "Field Mapping", "status": "failed" if duplicate_targets else "passed", "message": f"Duplicate target fields: {', '.join(duplicate_targets)}." if duplicate_targets else f"{len(mapped_targets)} fields mapped."},
        {
            "key": "scope",
            "label": "Update Scope Consistency",
            "status": "failed" if scope_errors else "passed",
            "message": (
                f"{scope_errors} rows have a tissue_id that does not match the selected tissue {expected_tissue_id}."
                if scope_errors
                else f"All rows belong to the selected tissue {expected_tissue_id}."
                if expected_tissue_id
                else "Tissue-scoped validation is not enabled for this job."
            ),
        },
        {"key": "required", "label": "Required Fields", "status": "failed" if empty_errors else "passed", "message": f"{empty_errors} required values are missing." if empty_errors else "All required fields are complete."},
        {"key": "unique", "label": "In-file Unique Keys", "status": "failed" if duplicate_errors else "passed", "message": f"{duplicate_errors} duplicate records were found." if duplicate_errors else "No duplicate unique keys were found."},
        {"key": "database_unique", "label": "Database Unique Keys", "status": "failed" if database_duplicate_errors else "passed", "message": f"{database_duplicate_errors} records already exist." if database_duplicate_errors else "Appended records do not conflict with existing unique keys." if job.update_mode == "append" else "The selected update mode may match existing records."},
        {"key": "foreign_key", "label": "Database References", "status": "failed" if foreign_errors else "passed", "message": f"{foreign_errors} referenced values do not exist." if foreign_errors else "All referenced values were found in the database."},
        {"key": "coordinate", "label": "Genomic Coordinates", "status": "failed" if coordinate_errors else "passed", "message": f"{coordinate_errors} coordinate errors were found." if coordinate_errors else "All coordinate ranges are valid."},
        {"key": "numeric", "label": "Numeric Values and Lengths", "status": "failed" if numeric_errors or length_errors else "passed", "message": f"Numeric errors: {numeric_errors}; over-length values: {length_errors}." if numeric_errors or length_errors else "Field types and lengths are valid."},
        {"key": "enum", "label": "Enumerated Values", "status": "failed" if enum_errors else "passed", "message": f"{enum_errors} invalid enumerated values were found." if enum_errors else "All enumerated values are valid."},
        {"key": "row_shape", "label": "Row Structure", "status": "failed" if parsed.malformed_rows else "passed", "message": f"{len(parsed.malformed_rows)} rows have an invalid column count." if parsed.malformed_rows else "All data rows have a consistent structure."},
    ]
    db.commit()
    return {
        "job_id": job.job_id,
        "status": job.status,
        "total_rows": job.total_rows,
        "valid_rows": job.valid_rows,
        "error_rows": job.error_rows,
        "checks": checks,
    }
