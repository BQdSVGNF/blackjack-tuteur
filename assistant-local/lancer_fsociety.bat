@echo off
chcp 65001 >nul
title fsociety
cd /d "%~dp0"
where python >nul 2>nul || (
    echo Python introuvable. Installe-le depuis https://www.python.org et coche "Add to PATH".
    pause & exit /b 1
)

rem Deja relance en plein ecran par ce lanceur : on demarre directement
if /i "%~1"=="plein" goto lancer

rem --- Windows Terminal installe : on rouvre fsociety dedans, EN PLEIN ECRAN (-F) ---
rem     F11 pour revenir en fenetre. Meme methode que fsociety\lancer.bat.
where wt.exe >nul 2>nul
if %errorlevel%==0 (
    start "" wt.exe -F --title "fsociety" -d "%~dp0." cmd /c "%~nx0" plein
    exit /b
)

rem --- Sinon, console classique : fsociety l'agrandit puis la passe en plein ecran ---
:lancer
cls
python fsociety.py
if errorlevel 1 pause
