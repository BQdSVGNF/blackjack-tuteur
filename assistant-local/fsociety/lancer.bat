@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "PSX=powershell.exe"
where pwsh.exe >nul 2>nul && set "PSX=pwsh.exe"

rem --- Windows Terminal installe : on l'ouvre directement en plein ecran ---
where wt.exe >nul 2>nul
if %errorlevel%==0 (
    start "" wt.exe -F --title "fsociety" %PSX% -NoProfile -ExecutionPolicy Bypass -File "%~dp0fsociety.ps1" -InWT
    exit /b
)

rem --- sinon console classique (le script passe lui-meme en plein ecran) ---
start "fsociety" /max %PSX% -NoProfile -ExecutionPolicy Bypass -File "%~dp0fsociety.ps1"
exit /b
