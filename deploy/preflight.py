"""部署前只读检查：环境变量、初始化 SQL 和生产安全配置。"""
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
ENV_FILE = ROOT / ".env.production"


def load_env(path: Path) -> dict[str, str]:
    result: dict[str, str] = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        result[key.strip()] = value.strip()
    return result


def main() -> None:
    errors: list[str] = []
    if not ENV_FILE.exists():
        errors.append("缺少 .env.production；请从 .env.production.example 复制并填写。")
        env: dict[str, str] = {}
    else:
        env = load_env(ENV_FILE)

    required = [
        "APP_DOMAIN", "MYSQL_DATABASE", "MYSQL_USER", "MYSQL_PASSWORD",
        "MYSQL_ROOT_PASSWORD", "APP_SECRET_KEY", "ADMIN_PASSWORD",
    ]
    for key in required:
        value = env.get(key, "")
        if not value:
            errors.append(f"{key} 未设置。")
        elif "CHANGE_ME" in value.upper():
            errors.append(f"{key} 仍是占位值。")

    if env.get("APP_SECRET_KEY") and len(env["APP_SECRET_KEY"]) < 32:
        errors.append("APP_SECRET_KEY 长度必须至少为 32 个字符。")
    if env.get("ADMIN_PASSWORD") and len(env["ADMIN_PASSWORD"]) < 12:
        errors.append("ADMIN_PASSWORD 长度必须至少为 12 位。")
    domain = env.get("APP_DOMAIN", "")
    if domain.startswith(("http://", "https://")):
        errors.append("APP_DOMAIN 只填写域名，不要包含 http:// 或 https://。")
    if env.get("MYSQL_DATABASE") and env["MYSQL_DATABASE"] != "pig_enhancer_db":
        errors.append("MYSQL_DATABASE 必须为 pig_enhancer_db，与初始化 SQL 保持一致。")

    business_sql = ROOT / "backend" / "sql" / "business_schema.sql"
    if not business_sql.exists():
        errors.append("缺少 backend/sql/business_schema.sql。")
    else:
        sql = business_sql.read_text(encoding="utf-8")
        table_count = len(re.findall(r"^CREATE TABLE IF NOT EXISTS", sql, re.MULTILINE))
        if table_count != 24:
            errors.append(f"业务表结构快照应包含 24 张表，当前检测到 {table_count} 张。")

    for relative in (
        "backend/sql/auth_schema.sql",
        "backend/sql/data_management_schema.sql",
        "backend/Dockerfile",
        "frontend/Dockerfile",
        "frontend/nginx.conf",
        "compose.prod.yml",
    ):
        if not (ROOT / relative).exists():
            errors.append(f"缺少部署文件：{relative}")

    if errors:
        print("部署前检查失败：")
        for item in errors:
            print(f"- {item}")
        raise SystemExit(1)
    print("DEPLOYMENT_PREFLIGHT_OK")


if __name__ == "__main__":
    main()
