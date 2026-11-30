"""从当前 MySQL 导出导入白名单涉及的业务表结构，不导出任何科研数据。"""
from pathlib import Path
import re
import sys

import pymysql

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from app.core.config import settings  # noqa: E402
from app.services.data_import_specs import IMPORT_SPECS  # noqa: E402


def main() -> None:
    target = BACKEND / "sql" / "business_schema.sql"
    tables = sorted({
        table["name"]
        for spec in IMPORT_SPECS.values()
        for table in spec["tables"]
    })
    connection = pymysql.connect(
        host=settings.database_host,
        port=settings.database_port,
        user=settings.database_user,
        password=settings.database_password,
        database=settings.database_name,
        charset="utf8mb4",
    )
    definitions: list[str] = []
    missing: list[str] = []
    try:
        with connection.cursor() as cursor:
            for table_name in tables:
                cursor.execute(
                    """SELECT COUNT(*) FROM information_schema.TABLES
                       WHERE TABLE_SCHEMA=%s AND TABLE_NAME=%s AND TABLE_TYPE='BASE TABLE'""",
                    (settings.database_name, table_name),
                )
                if not cursor.fetchone()[0]:
                    missing.append(table_name)
                    continue
                cursor.execute(f"SHOW CREATE TABLE `{table_name}`")
                create_sql = cursor.fetchone()[1]
                create_sql = create_sql.replace("CREATE TABLE `", "CREATE TABLE IF NOT EXISTS `", 1)
                create_sql = re.sub(r"\sAUTO_INCREMENT=\d+", "", create_sql)
                definitions.append(create_sql + ";")
    finally:
        connection.close()
    if missing:
        raise RuntimeError(f"以下业务表不存在，拒绝生成不完整快照：{', '.join(missing)}")

    header = (
        "-- 猪增强子调控数据库：科研业务表结构快照\n"
        "-- 由 scripts/export_business_schema.py 从当前数据库生成，只包含表结构，不含数据。\n"
        f"-- 目标数据库：{settings.database_name}；业务表数量：{len(tables)}。\n\n"
        f"USE `{settings.database_name}`;\n"
        "SET NAMES utf8mb4;\n"
        "SET FOREIGN_KEY_CHECKS=0;\n\n"
    )
    footer = "\n\nSET FOREIGN_KEY_CHECKS=1;\n"
    target.write_text(header + "\n\n".join(definitions) + footer, encoding="utf-8")
    print(f"已生成 {target}，共 {len(definitions)} 张业务表。")


if __name__ == "__main__":
    main()
