@echo off
chcp 65001 >nul
title Fabriquer le .exe
cd /d "%~dp0"
echo.
echo   Fabrique UN SEUL .exe a partir de cet outil (cache le code Python).
echo   A lancer sur le MEME systeme que celui ou l'exe tournera (donc : Windows).
echo.
where python >nul 2>nul || (
    echo   Python introuvable. Installe-le depuis https://www.python.org
    echo   et coche "Add python.exe to PATH" pendant l'installation.
    pause & exit /b 1
)
python -c "import PyInstaller" 2>nul || (
    echo   Installation de PyInstaller ^(une seule fois^)...
    python -m pip install pyinstaller || (echo   Echec de l'installation. & pause & exit /b 1)
)
python "%~dp0construire_exe.py" "%~dp0.."
echo.
echo   Le .exe est dans le dossier  exe\dist  (a cote de l'outil).
echo.
pause
