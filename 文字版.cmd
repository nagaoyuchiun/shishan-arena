@echo off
cd /d "%~dp0"
chcp 65001 >nul
set PYTHONUTF8=1
python -B arena.py
if errorlevel 1 pause
