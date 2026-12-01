@echo off
chcp 65001 >nul
title Installation fsociety
set "DEST=%LOCALAPPDATA%\fsociety"
echo.
echo   Installation de fsociety dans %DEST% ...
if not exist "%DEST%" mkdir "%DEST%"
copy /y "%~dp0fsociety.ps1" "%DEST%\" >nul
copy /y "%~dp0lancer.bat"   "%DEST%\" >nul
copy /y "%~dp0fsociety.ico" "%DEST%\" >nul
powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "Get-ChildItem -LiteralPath '%DEST%' | Unblock-File; $sh = New-Object -ComObject WScript.Shell; $l = $sh.CreateShortcut([Environment]::GetFolderPath('Desktop') + '\fsociety.lnk'); $l.TargetPath = '%DEST%\lancer.bat'; $l.WorkingDirectory = '%DEST%'; $l.IconLocation = '%DEST%\fsociety.ico'; $l.WindowStyle = 7; $l.Save()"
echo.
echo   Termine ! Un raccourci "fsociety" a ete cree sur le bureau.
echo.
pause
