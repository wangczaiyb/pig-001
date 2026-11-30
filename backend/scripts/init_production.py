"""生产环境幂等初始化：业务表 → 账户表 → 数据管理表/模板 → 管理员。"""
from pathlib import Path
import sys
import time

import pymysql

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from app.core.config import settings  # noqa: E402


def sql_statements(sql: str):
    cleaned = "\n".join(
        line for line in sql.splitlines() if not line.lstrip().startswith("--")
    )
    for statement in cleaned.split(";"):
        if statement.strip():
            yield statement.strip()


def connection():
    return pymysql.connect(
        host=settings.database_host,
        port=settings.database_port,
        user=settings.database_user,
        password=settings.database_password,
        database=settings.database_name,
        charset="utf8mb4",
        autocommit=False,
        connect_timeout=5,
        read_timeout=30,
        write_timeout=30,
    )


def wait_for_database(attempts: int = 60) -> None:
    for attempt in range(1, attempts + 1):
        try:
            with connection() as db:
                with db.cursor() as cursor:
                    cursor.execute("SELECT 1")
                return
        except pymysql.MySQLError:
            if attempt == attempts:
                raise
            time.sleep(2)


def apply_sql(path: Path) -> int:
    if not path.exists():
        raise FileNotFoundError(f"缺少数据库初始化文件：{path}")
    count = 0
    sql = path.read_text(encoding="utf-8")
    if settings.demo_mode:
        sql = sql.replace("utf8mb4_0900_ai_ci", "utf8mb4_unicode_ci")
        # MariaDB rejects stored unsigned subtraction whose result depends on
        # NO_UNSIGNED_SUBTRACTION. Explicit signed operands make it stable.
        for end, start in (("end_pos", "start_pos"), ("gene_end", "gene_start")):
            sql = sql.replace(
                f"`{end}` - `{start}`",
                f"CAST(`{end}` AS SIGNED) - CAST(`{start}` AS SIGNED)",
            )
    with connection() as db:
        try:
            with db.cursor() as cursor:
                for statement in sql_statements(sql):
                    cursor.execute(statement)
                    count += 1
            db.commit()
        except Exception:
            db.rollback()
            raise
    return count


def main() -> None:
    if settings.environment.lower() != "production":
        raise SystemExit("init_production.py 只允许在 ENVIRONMENT=production 时运行。")
    if (
        settings.secret_key == "please_change_this_secret_key_in_production"
        or "change_me" in settings.secret_key.lower()
        or len(settings.secret_key) < 32
    ):
        raise SystemExit("生产环境 SECRET_KEY 必须修改，且长度至少为 32 个字符。")
    if settings.database_name != "pig_enhancer_db":
        raise SystemExit("当前初始化 SQL 固定使用数据库 pig_enhancer_db，请保持 MYSQL_DATABASE 一致。")
    wait_for_database()
    business_count = apply_sql(BACKEND / "sql" / "business_schema.sql")
    auth_count = apply_sql(BACKEND / "sql" / "auth_schema.sql")

    from scripts.init_data_management import main as init_data_management
    from scripts.init_admin import main as init_admin

    init_data_management()
    init_admin()
    print(f"生产数据库初始化完成：业务 SQL {business_count} 条，账户 SQL {auth_count} 条。")


if __name__ == "__main__":
    main()
