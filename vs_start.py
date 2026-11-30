"""Visual Studio 一键调试入口。

在同一个 VS 调试会话中启动 Vite 前端和 FastAPI 后端，并在服务就绪后打开浏览器。
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path


ROOT = Path(__file__).resolve().parent
FRONTEND = ROOT / "frontend"
BACKEND = ROOT / "backend"
SITE_URL = "http://127.0.0.1:5173"


def ensure_dependencies(npm: str) -> None:
    """首次运行时补齐缺失依赖，之后不会重复安装。"""
    if not (FRONTEND / "node_modules").exists():
        print("[VS] 首次运行：正在安装前端依赖……")
        subprocess.check_call([npm, "install"], cwd=FRONTEND)

    try:
        import fastapi  # noqa: F401
        import jose  # noqa: F401
        import passlib  # noqa: F401
        import multipart  # noqa: F401
        import uvicorn  # noqa: F401
    except ImportError:
        print("[VS] 首次运行：正在安装后端依赖……")
        subprocess.check_call(
            [sys.executable, "-m", "pip", "install", "-r", str(BACKEND / "requirements.txt")]
        )


def ensure_database_ready() -> None:
    """每次启动执行幂等迁移，保证上传、备份和管理员入口可以直接使用。"""
    print("[VS] 正在检查数据管理表、字段模板和默认管理员……")
    subprocess.check_call([sys.executable, str(BACKEND / "scripts" / "init_data_management.py")], cwd=BACKEND)
    subprocess.check_call([sys.executable, str(BACKEND / "scripts" / "init_admin.py")], cwd=BACKEND)


def open_browser_when_ready() -> None:
    """等待 Vite 可访问后再打开默认浏览器。"""
    if os.environ.get("PERDB_NO_BROWSER") == "1":
        return
    for _ in range(60):
        try:
            with urllib.request.urlopen(SITE_URL, timeout=1) as response:
                if response.status == 200:
                    webbrowser.open(SITE_URL)
                    return
        except Exception:
            time.sleep(0.5)
    print(f"[VS] 浏览器未自动打开，请手动访问 {SITE_URL}")


def stop_process(process: subprocess.Popen[bytes] | None) -> None:
    if process is None or process.poll() is not None:
        return
    process.terminate()
    try:
        process.wait(timeout=4)
    except subprocess.TimeoutExpired:
        process.kill()


def main() -> None:
    npm = shutil.which("npm.cmd") or shutil.which("npm")
    if not npm:
        raise RuntimeError("未找到 npm，请先安装 Node.js 并重新启动 Visual Studio。")

    ensure_dependencies(npm)
    ensure_database_ready()
    os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")

    print("=" * 62)
    print("猪增强子调控数据库 · Visual Studio 调试会话")
    print(f"前端：{SITE_URL}")
    print("后端：http://127.0.0.1:8000/docs")
    print("按 Ctrl+C 或点击 Visual Studio 的“停止调试”结束运行。")
    print("=" * 62)

    vite: subprocess.Popen[bytes] | None = None
    try:
        vite = subprocess.Popen(
            [npm, "run", "dev", "--", "--host", "127.0.0.1"],
            cwd=FRONTEND,
        )
        threading.Thread(target=open_browser_when_ready, daemon=True).start()

        # 后端运行在当前 Python 进程内，VS 可以命中 FastAPI 代码断点。
        sys.path.insert(0, str(BACKEND))
        from main import app
        import uvicorn

        uvicorn.run(app, host="127.0.0.1", port=8000, reload=False, log_level="info")
    except KeyboardInterrupt:
        print("\n[VS] 正在停止服务……")
    finally:
        stop_process(vite)


if __name__ == "__main__":
    main()
