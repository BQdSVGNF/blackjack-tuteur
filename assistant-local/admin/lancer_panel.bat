@echo off
chcp 65001 >nul
title X4LT - panel admin
cd /d "%~dp0"
where python >nul 2>nul || (
    echo Python introuvable. Installe-le depuis https://www.python.org et coche "Add to PATH".
    pause & exit /b 1
)
where wt.exe >nul 2>nul
if %errorlevel%==0 if /i not "%~1"=="ici" (
    start "" wt.exe --title "X4LT - panel admin" -d "%~dp0." cmd /c "%~nx0" ici
    exit /b
)
python panel.py
if errorlevel 1 pause
