@echo off
setlocal
title fsociety - optimiseur

net session >nul 2>&1
if errorlevel 1 (
    echo Lance ce script en administrateur ^(clic droit ^> Executer en tant qu'administrateur^).
    pause
    exit /b 1
)

rem ===== A adapter =====
set "SERVICES=DiagTrack SysMain Fax XblGameSave MapsBroker"
rem ========================

set "BACKUP=%USERPROFILE%\optimiseur_backup.txt"

rem Lancement direct depuis le menu fsociety : optimiseur.bat services / tout / restaurer
set "DIRECT=%~1"
if /i "%DIRECT%"=="services" goto services
if /i "%DIRECT%"=="tout" goto all
if /i "%DIRECT%"=="restaurer" goto restore
set "DIRECT="

:menu
cls
echo ==== OPTIMISEUR PC ====
echo 1 - Fermer toutes les applications ^(Windows reste ouvert^)
echo 2 - Desactiver les services optionnels
echo 3 - Tout faire ^(1 + 2^)
echo 4 - Restaurer les services
echo 5 - Voir les programmes ouverts et en arriere-plan ^(sans fermer^)
echo 0 - Quitter
echo.
set "CHOIX="
set /p "CHOIX=> "

if "%CHOIX%"=="1" goto apps
if "%CHOIX%"=="2" goto services
if "%CHOIX%"=="3" goto all
if "%CHOIX%"=="4" goto restore
if "%CHOIX%"=="5" goto liste
if "%CHOIX%"=="0" exit /b 0
goto menu

:all
call :apps_run
call :services_run
pause
if defined DIRECT exit /b 0
goto menu

:apps
call :apps_run
pause
goto menu

:services
call :services_run
pause
if defined DIRECT exit /b 0
goto menu

:apps_run
if not exist "%~dp0fermer.ps1" (
    echo fermer.ps1 introuvable : decompresse tout le zip dans le meme dossier.
    goto :eof
)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0fermer.ps1"
goto :eof

:liste
if not exist "%~dp0fermer.ps1" (
    echo fermer.ps1 introuvable : decompresse tout le zip dans le meme dossier.
) else (
    powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0fermer.ps1" -Mode liste
)
pause
goto menu

:services_run
for %%S in (%SERVICES%) do call :disable_svc %%S
echo Sauvegarde enregistree : %BACKUP%
goto :eof

:disable_svc
set "SVC=%~1"
set "ETAT="
for /f "delims=" %%E in ('powershell -NoProfile -Command "(Get-Service -Name %SVC% -ErrorAction SilentlyContinue).StartType"') do set "ETAT=%%E"
if not defined ETAT goto :eof
if /i "%ETAT%"=="Disabled" goto :eof
echo %SVC%=%ETAT%>>"%BACKUP%"
sc stop %SVC% >nul 2>&1
sc config %SVC% start= disabled >nul
echo %SVC% desactive ^(etait : %ETAT%^)
goto :eof

:restore
if not exist "%BACKUP%" (
    echo Aucune sauvegarde trouvee.
    pause
    if defined DIRECT exit /b 0
    goto menu
)
for /f "tokens=1,2 delims==" %%A in (%BACKUP%) do call :restore_svc %%A %%B
echo Services restaures.
pause
if defined DIRECT exit /b 0
goto menu

:restore_svc
set "SVC=%~1"
set "ET=%~2"
if /i "%ET%"=="Automatic" sc config %SVC% start= auto >nul
if /i "%ET%"=="Manual" sc config %SVC% start= demand >nul
if /i "%ET%"=="Disabled" sc config %SVC% start= disabled >nul
if /i not "%ET%"=="Disabled" sc start %SVC% >nul 2>&1
echo %SVC% restaure ^(%ET%^)
goto :eof
