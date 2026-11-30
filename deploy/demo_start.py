"""Run the complete application with a disposable, loopback-only demo database."""
from pathlib import Path
import os
import secrets
import signal
import subprocess
import sys
import tempfile
import time

import pymysql


def main() -> None:
    if os.name != "posix" or os.geteuid() != 0:
        raise SystemExit("This entrypoint is only for the Linux demo container.")
    import pwd

    backend = Path(__file__).resolve().parents[1] / "backend"
    mysql_user = pwd.getpwnam("mysql")
    app_user = pwd.getpwnam("perdb")
    runtime = Path(tempfile.mkdtemp(prefix="pig-demo-"))
    os.chown(runtime, mysql_user.pw_uid, mysql_user.pw_gid)
    data = runtime / "data"
    data.mkdir()
    os.chown(data, mysql_user.pw_uid, mysql_user.pw_gid)
    socket = str(runtime / "mysql.sock")
    children: list[subprocess.Popen] = []
    stopping = False

    def stop_requested(_signal, _frame):
        nonlocal stopping
        stopping = True

    signal.signal(signal.SIGTERM, stop_requested)
    signal.signal(signal.SIGINT, stop_requested)

    def launch(command, *, env=None, as_app=False):
        privileges = dict(user=app_user.pw_uid, group=app_user.pw_gid, extra_groups=[]) if as_app else {}
        process = subprocess.Popen(command, cwd=backend, env=env, **privileges)
        children.append(process)
        return process

    def wait_checked(process):
        while not stopping:
            try:
                status = process.wait(timeout=0.5)
                if status:
                    raise RuntimeError(f"Demo initialization exited with status {status}.")
                return
            except subprocess.TimeoutExpired:
                continue
        raise InterruptedError("Demo shutdown requested.")

    try:
        installer = launch([
            "mariadb-install-db", "--no-defaults", f"--datadir={data}", "--user=mysql",
            "--auth-root-authentication-method=socket", "--skip-test-db",
        ])
        wait_checked(installer)
        database = launch([
            "mariadbd", "--no-defaults", f"--datadir={data}", f"--socket={socket}",
            f"--pid-file={runtime / 'mysql.pid'}", "--user=mysql", "--port=3306",
            "--bind-address=127.0.0.1", "--skip-name-resolve",
            "--character-set-server=utf8mb4", "--collation-server=utf8mb4_unicode_ci",
            "--default-time-zone=+08:00", "--performance-schema=OFF",
            "--innodb-buffer-pool-size=32M", "--innodb-log-file-size=32M",
            "--innodb-log-buffer-size=4M", "--max-connections=25",
            "--aria-pagecache-buffer-size=8M", "--key-buffer-size=8M",
            "--query-cache-size=0", "--thread-cache-size=4",
            "--table-open-cache=128", "--table-definition-cache=400",
            "--tmp-table-size=8M", "--max-heap-table-size=8M",
        ])
        deadline = time.monotonic() + 180
        while True:
            if stopping:
                raise InterruptedError("Demo shutdown requested.")
            if database.poll() is not None:
                raise RuntimeError("The temporary demo database stopped during startup.")
            try:
                root_db = pymysql.connect(
                    unix_socket=socket, user="root", charset="utf8mb4", autocommit=True,
                    connect_timeout=2, read_timeout=5, write_timeout=5,
                )
                break
            except pymysql.MySQLError:
                if time.monotonic() > deadline:
                    raise RuntimeError("The temporary database did not become ready.") from None
                time.sleep(0.5)

        database_password = secrets.token_urlsafe(32)
        with root_db:
            with root_db.cursor() as cursor:
                cursor.execute("CREATE DATABASE pig_enhancer_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
                cursor.execute("CREATE USER 'perdb_demo'@'127.0.0.1' IDENTIFIED BY %s", (database_password,))
                cursor.execute("GRANT ALL PRIVILEGES ON pig_enhancer_db.* TO 'perdb_demo'@'127.0.0.1'")

        env = dict(os.environ)
        env.update(
            ENVIRONMENT="production", DEMO_MODE="true", SERVE_FRONTEND="true", DOCS_ENABLED="false",
            DATABASE_HOST="127.0.0.1", DATABASE_PORT="3306", DATABASE_USER="perdb_demo",
            DATABASE_PASSWORD=database_password, DATABASE_NAME="pig_enhancer_db",
            DATABASE_POOL_SIZE="3", DATABASE_MAX_OVERFLOW="2", DATA_IMPORT_MAX_MB="10",
            SECRET_KEY=secrets.token_urlsafe(48),
        )
        env.setdefault("ADMIN_PASSWORD", secrets.token_urlsafe(24))
        host = env.get("RENDER_EXTERNAL_HOSTNAME", "localhost")
        public_url = env.get("RENDER_EXTERNAL_URL", f"http://{host}:{env.get('PORT', '10000')}")
        env["TRUSTED_HOSTS"] = f"{host},localhost,127.0.0.1"
        env["CORS_ORIGINS"] = public_url
        env["PUBLIC_SITE_URL"] = public_url
        for directory in [backend / "uploads", backend / "uploads/imports", backend / "uploads/backups"]:
            directory.mkdir(parents=True, exist_ok=True)
            os.chown(directory, app_user.pw_uid, app_user.pw_gid)

        initializer = launch([sys.executable, "-B", "scripts/init_production.py"], env=env, as_app=True)
        wait_checked(initializer)
        with pymysql.connect(
            host="127.0.0.1", user="perdb_demo", password=database_password,
            database="pig_enhancer_db", charset="utf8mb4", autocommit=True,
        ) as db:
            with db.cursor() as cursor:
                seed = Path(__file__).with_name("demo_seed.sql").read_text(encoding="utf-8")
                for statement in seed.split(";"):
                    if statement.strip():
                        cursor.execute(statement)
        print("Temporary demo database initialized with synthetic example data.", flush=True)
        web = launch([
            sys.executable, "-m", "uvicorn", "main:app", "--host", "0.0.0.0",
            "--port", env.get("PORT", "10000"), "--proxy-headers", "--forwarded-allow-ips", "*",
            "--timeout-graceful-shutdown", "10",
        ], env=env, as_app=True)
        while not stopping:
            if web.poll() is not None or database.poll() is not None:
                raise RuntimeError("A demo service stopped unexpectedly.")
            time.sleep(0.5)
    except InterruptedError:
        pass
    finally:
        for child in reversed(children):
            if child.poll() is None:
                child.terminate()
                try:
                    child.wait(timeout=12)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait(timeout=3)


if __name__ == "__main__":
    main()
