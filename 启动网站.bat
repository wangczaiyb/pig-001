@echo off
chcp 65001 >nul
title 猪增强子调控数据库 - 启动器
echo 正在检查数据库并启动网站，请不要关闭随后出现的两个命令窗口……

start "PERDB Backend" cmd /k "cd /d "%~dp0backend" && set PYTHONDONTWRITEBYTECODE=1 && python scripts\init_data_management.py && python scripts\init_admin.py && python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000"
start "PERDB Frontend" cmd /k "cd /d "%~dp0frontend" && npm.cmd run dev -- --host 127.0.0.1"

echo 正在等待服务启动……
timeout /t 5 /nobreak >nul
start "" "http://localhost:5173"

echo 网站地址：http://localhost:5173
echo API 文档：http://localhost:8000/docs
timeout /t 3 /nobreak >nul
