@echo off
chcp 65001 >nul
title 猪增强子调控数据库 - 关闭器

taskkill /FI "WINDOWTITLE eq PERDB Backend*" /T /F >nul 2>&1
taskkill /FI "WINDOWTITLE eq PERDB Frontend*" /T /F >nul 2>&1

echo 网站服务已关闭。
timeout /t 2 /nobreak >nul
