@echo off
chcp 65001 >nul
title Tunnel Cloudflare - adresse publique anonyme pour le panel
cd /d "%~dp0"
echo.
echo   ================================================================
echo     TUNNEL CLOUDFLARE (gratuit)
echo     Rend ton panel joignable depuis Internet SANS montrer ton IP.
echo   ================================================================
echo.
echo   AVANT : lance le panel (il doit ecouter sur le port 8765).
echo   Laisse CETTE fenetre OUVERTE tant que les gens doivent se connecter.
echo.
if not exist cloudflared.exe (
    echo   Telechargement de cloudflared (une seule fois, il faut Internet)...
    curl -L -o cloudflared.exe https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe
    if not exist cloudflared.exe (
        echo.
        echo   Echec du telechargement. Telecharge le fichier a la main ici :
        echo   https://github.com/cloudflare/cloudflared/releases/latest
        echo   ( cloudflared-windows-amd64.exe ), renomme-le cloudflared.exe,
        echo   mets-le dans CE dossier, puis relance ce fichier.
        echo.
        pause
        exit /b 1
    )
)
echo.
echo   Demarrage du tunnel vers le panel (port 8765)...
echo.
echo   >>> Une adresse  https://xxxxx.trycloudflare.com  va s'afficher plus bas.
echo       1) Copie-la.
echo       2) Dans le panel : Reglages  ^>  [2] Adresse publique  ^>  colle-la.
echo       3) Panel : [9] Preparer les zips, puis renvoie les zips aux gens.
echo.
echo   (Ferme cette fenetre = le tunnel s'arrete et plus personne ne peut se connecter.)
echo.
cloudflared.exe tunnel --url http://localhost:8765
echo.
pause
