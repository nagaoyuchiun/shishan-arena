@echo off
cd /d "%~dp0"
chcp 65001 >nul
set PYTHONUTF8=1
python -B gui.py
if errorlevel 1 pause
