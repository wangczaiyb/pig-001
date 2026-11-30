"""幂等初始化数据管理中心表、字段模板和角色权限。"""
from pathlib import Path
import sys

import pymysql

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from app.core.config import settings  # noqa: E402
from app.services.data_import_specs import IMPORT_SPECS  # noqa: E402


def statements(sql: str):
    cleaned = "\n".join(
        line for line in sql.splitlines() if not line.lstrip().startswith("--")
    )
    for statement in cleaned.split(";"):
        if statement.strip():
            yield statement.strip()


def column_exists(cursor, table_name: str, column_name: str) -> bool:
    cursor.execute(
        """SELECT COUNT(*) FROM information_schema.COLUMNS
           WHERE TABLE_SCHEMA=%s AND TABLE_NAME=%s AND COLUMN_NAME=%s""",
        (settings.database_name, table_name, column_name),
    )
    return bool(cursor.fetchone()[0])


def index_exists(cursor, table_name: str, index_name: str) -> bool:
    cursor.execute(
        """SELECT COUNT(*) FROM information_schema.STATISTICS
           WHERE TABLE_SCHEMA=%s AND TABLE_NAME=%s AND INDEX_NAME=%s""",
        (settings.database_name, table_name, index_name),
    )
    return bool(cursor.fetchone()[0])


def apply_compatible_migrations(cursor) -> int:
    """为已经初始化过的项目补齐新增列；不删除任何科研业务数据。"""
    statements_to_run: list[str] = []
    job_columns = {
        "imported_rows": "INT UNSIGNED NOT NULL DEFAULT 0 COMMENT '实际写入记录数'",
        "skipped_rows": "INT UNSIGNED NOT NULL DEFAULT 0 COMMENT '跳过记录数'",
        "field_mapping": "JSON NULL COMMENT '字段映射'",
        "validation_summary": "JSON NULL COMMENT '校验摘要'",
    }
    version_columns = {
        "state": "VARCHAR(32) NOT NULL DEFAULT 'active' COMMENT '版本状态'",
        "rollback_of_version_id": "BIGINT UNSIGNED NULL COMMENT '被回滚版本ID'",
    }
    tfbs_columns = {
        "chr": "VARCHAR(16) NULL COMMENT '结合位点染色体'",
        "start_pos": "INT NULL COMMENT '结合位点起始坐标'",
        "end_pos": "INT NULL COMMENT '结合位点终止坐标'",
    }
    for name, definition in job_columns.items():
        if not column_exists(cursor, "data_import_jobs", name):
            statements_to_run.append(f"ALTER TABLE data_import_jobs ADD COLUMN `{name}` {definition}")
    for name, definition in version_columns.items():
        if not column_exists(cursor, "data_versions", name):
            statements_to_run.append(f"ALTER TABLE data_versions ADD COLUMN `{name}` {definition}")
    cursor.execute(
        """SELECT CHARACTER_MAXIMUM_LENGTH FROM information_schema.COLUMNS
           WHERE TABLE_SCHEMA=%s AND TABLE_NAME='data_dictionary' AND COLUMN_NAME='data_type_sql'""",
        (settings.database_name,),
    )
    row = cursor.fetchone()
    if row and (row[0] or 0) < 255:
        statements_to_run.append("ALTER TABLE data_dictionary MODIFY COLUMN data_type_sql VARCHAR(255) NOT NULL")
    cursor.execute(
        """SELECT CHARACTER_MAXIMUM_LENGTH FROM information_schema.COLUMNS
           WHERE TABLE_SCHEMA=%s AND TABLE_NAME='data_table_templates' AND COLUMN_NAME='data_type_sql'""",
        (settings.database_name,),
    )
    row = cursor.fetchone()
    if row and (row[0] or 0) < 255:
        statements_to_run.append("ALTER TABLE data_table_templates MODIFY COLUMN data_type_sql VARCHAR(255) NOT NULL")
    cursor.execute(
        "SELECT COUNT(*) FROM information_schema.TABLES WHERE TABLE_SCHEMA=%s AND TABLE_NAME='tfbs'",
        (settings.database_name,),
    )
    if cursor.fetchone()[0]:
        for name, definition in tfbs_columns.items():
            if not column_exists(cursor, "tfbs", name):
                statements_to_run.append(f"ALTER TABLE tfbs ADD COLUMN `{name}` {definition}")

    # 同一内容可以作为新版本再次导入，MD5 用普通索引审计而非全局唯一约束。
    if index_exists(cursor, "data_import_files", "uk_data_import_files_md5"):
        statements_to_run.append("ALTER TABLE data_import_files DROP INDEX uk_data_import_files_md5")
    if not index_exists(cursor, "data_import_files", "idx_data_import_files_md5"):
        statements_to_run.append("ALTER TABLE data_import_files ADD INDEX idx_data_import_files_md5 (file_md5)")
    for statement in statements_to_run:
        cursor.execute(statement)
    return len(statements_to_run)


def sync_templates(cursor) -> int:
    """将代码白名单同步到模板和字段字典，保证下载模板与真实写入完全一致。"""
    keys = list(IMPORT_SPECS)
    placeholders = ",".join(["%s"] * len(keys))
    cursor.execute(f"DELETE FROM data_table_templates WHERE data_type IN ({placeholders})", keys)
    count = 1
    insert_template = """
        INSERT INTO data_table_templates
        (data_type,target_table,field_name,field_name_cn,data_type_sql,is_required,
         is_primary_key,is_foreign_key,example_value,description,sort_order)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """
    target_tables: set[str] = set()
    field_labels: dict[tuple[str, str], tuple[str, str, str]] = {}
    for data_type, spec in IMPORT_SPECS.items():
        joined_tables = ",".join(item["name"] for item in spec["tables"])
        for order, field in enumerate(spec["fields"], 1):
            cursor.execute(
                insert_template,
                (
                    data_type, joined_tables, field["field_name"], field["field_name_cn"],
                    field["data_type_sql"], int(field.get("is_required", False)),
                    int(field.get("is_primary_key", False)), int(field.get("is_foreign_key", False)),
                    field.get("example_value"), field.get("description"), order,
                ),
            )
            count += 1
            for table_name, column_name in field.get("targets", []):
                target_tables.add(table_name)
                field_labels[(table_name, column_name)] = (
                    field["field_name_cn"], field.get("example_value") or "", field.get("description") or ""
                )

    if target_tables:
        table_placeholders = ",".join(["%s"] * len(target_tables))
        cursor.execute(f"DELETE FROM data_dictionary WHERE table_name IN ({table_placeholders})", sorted(target_tables))
        count += 1
    cursor.execute(
        """SELECT TABLE_NAME,COLUMN_NAME,COLUMN_TYPE,IS_NULLABLE,COLUMN_KEY,COLUMN_COMMENT
           FROM information_schema.COLUMNS
           WHERE TABLE_SCHEMA=%s ORDER BY TABLE_NAME,ORDINAL_POSITION""",
        (settings.database_name,),
    )
    columns = cursor.fetchall()
    cursor.execute(
        """SELECT TABLE_NAME,COLUMN_NAME,REFERENCED_TABLE_NAME
           FROM information_schema.KEY_COLUMN_USAGE
           WHERE TABLE_SCHEMA=%s AND REFERENCED_TABLE_NAME IS NOT NULL""",
        (settings.database_name,),
    )
    foreign = {(row[0], row[1]) for row in cursor.fetchall()}
    insert_dict = """
        INSERT INTO data_dictionary
        (module_name,table_name,table_name_cn,field_name,field_name_cn,data_type_sql,
         is_primary_key,is_foreign_key,is_required,example_value,description)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """
    for table_name, column_name, column_type, nullable, column_key, comment in columns:
        if table_name not in target_tables:
            continue
        label, example, description = field_labels.get(
            (table_name, column_name), (column_name, "", comment or "数据库自动维护字段")
        )
        cursor.execute(
            insert_dict,
            (
                "科研业务数据", table_name, table_name, column_name, label, column_type,
                int(column_key == "PRI"), int((table_name, column_name) in foreign),
                int(nullable == "NO"), example, description or comment,
            ),
        )
        count += 1
    return count


def main() -> None:
    sql_path = BACKEND / "sql" / "data_management_schema.sql"
    connection = pymysql.connect(
        host=settings.database_host,
        port=settings.database_port,
        user=settings.database_user,
        password=settings.database_password,
        database=settings.database_name,
        charset="utf8mb4",
        autocommit=False,
    )
    count = 0
    try:
        with connection.cursor() as cursor:
            for statement in statements(sql_path.read_text(encoding="utf-8")):
                cursor.execute(statement)
                count += 1
            count += apply_compatible_migrations(cursor)
            count += sync_templates(cursor)
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
    print(f"数据管理中心初始化完成：执行 {count} 条 SQL。")


if __name__ == "__main__":
    main()
