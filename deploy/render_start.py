"""Prepare the mounted upload disk, initialize MySQL, and start the web app."""
from pathlib import Path
import os
import subprocess
import sys


def main() -> None:
    backend = Path(__file__).resolve().parent / "backend"
    uploads = backend / "uploads"
    directories = [uploads, uploads / "imports", uploads / "backups"]
    for directory in directories:
        directory.mkdir(parents=True, exist_ok=True)

    # A newly mounted disk may be root-owned. Drop privileges before running
    # database initialization or the server, leaving the process as PID 1.
    if os.name == "posix" and os.geteuid() == 0:
        import pwd

        user = pwd.getpwnam("perdb")
        for directory in directories:
            os.chown(directory, user.pw_uid, user.pw_gid)
        os.setgroups([])
        os.setgid(user.pw_gid)
        os.setuid(user.pw_uid)
    os.umask(0o077)
    os.chdir(backend)
    subprocess.run([sys.executable, "-B", "scripts/init_production.py"], check=True)
    os.execv(sys.executable, [
        sys.executable, "-m", "uvicorn", "main:app",
        "--host", "0.0.0.0", "--port", os.environ.get("PORT", "10000"),
        "--proxy-headers", "--forwarded-allow-ips", "*",
    ])


if __name__ == "__main__":
    main()
