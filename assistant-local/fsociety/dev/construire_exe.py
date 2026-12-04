"""Transforme le dossier du client (déjà extrait) en UN SEUL .exe, avec PyInstaller.

À lancer DANS le dossier d'un client extrait (celui qui contient le fichier principal .py),
ou en lui donnant ce dossier en argument. Le but : cacher le code Python et ne livrer qu'un
.exe (+ config_licence.json à côté, que le panel « Préparer les zips » peut remplacer).

    python construire_exe.py [dossier_du_client] [--dossier]   (--dossier = plusieurs fichiers au lieu d'un seul .exe)

Il faut PyInstaller :  python -m pip install pyinstaller
Le .exe se fabrique sur le MÊME système que celui où il tournera : lance-le sur Windows.
"""
import os
import subprocess
import sys

SEP = os.pathsep                                   # « ; » sous Windows, « : » ailleurs


IGNORER = {"optimiseur", "site", "admin", "__pycache__", "exe", "faire_un_exe"}
MODULES = {"chemins", "coffre", "ed25519_pur", "interface", "licence",
           "logo", "marque", "oeil_fenetre", "optimisation", "pirate"}


def trouver_source(dossier):
    """Nom de la marque + fichier principal, sans les écrire en dur : c'est le dossier
    (hors optimiseur/site/…) qui contient son propre .ps1, et le .py du même nom."""
    for d in sorted(os.listdir(dossier)):
        chemin = os.path.join(dossier, d)
        if os.path.isdir(chemin) and d not in IGNORER:
            for f in os.listdir(chemin):
                if f.lower().endswith(".ps1"):
                    nom = os.path.splitext(f)[0]
                    return nom, nom + ".py"
    for f in sorted(os.listdir(dossier)):           # secours : le seul .py qui n'est pas un module
        if f.endswith(".py") and os.path.splitext(f)[0] not in MODULES:
            return os.path.splitext(f)[0], f
    sys.exit("Fichier principal introuvable dans " + dossier)


def datas(dossier, nom):
    """Les fichiers à embarquer (chemin dans le dossier → sous-dossier dans l'exe)."""
    paires = [("marque.json", ".")]
    for f in sorted(os.listdir(dossier)):
        if f.endswith(".bin"):                      # les images (logo, pirate) embarquées
            paires.append((f, "."))
    for sous in (nom, "optimiseur", "site"):        # le .ps1 (+ .ico), l'optimiseur, le site
        if os.path.isdir(os.path.join(dossier, sous)):
            paires.append((sous, sous))
    return [(a, b) for a, b in paires if os.path.exists(os.path.join(dossier, a))]


def construire(dossier, un_seul=True):
    dossier = os.path.abspath(dossier)
    nom, source = trouver_source(dossier)
    if not os.path.isfile(os.path.join(dossier, source)):
        sys.exit("Fichier " + source + " introuvable dans " + dossier)
    sortie = os.path.join(dossier, "exe")
    args = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--console",
            "--onefile" if un_seul else "--onedir", "--name", nom,
            "--distpath", os.path.join(sortie, "dist"),
            "--workpath", os.path.join(sortie, "build"),
            "--specpath", sortie]
    for a, b in datas(dossier, nom):
        args += ["--add-data", os.path.join(dossier, a) + SEP + b]
    ico = os.path.join(dossier, nom, nom + ".ico")
    if os.path.isfile(ico):
        args += ["--icon", ico]
    args.append(os.path.join(dossier, source))
    print("PyInstaller :", nom + (".exe" if os.name == "nt" else "") + " …")
    r = subprocess.call(args)
    if r != 0:
        sys.exit("PyInstaller a échoué (code %d). As-tu fait : python -m pip install pyinstaller ?" % r)
    # config_licence.json va À CÔTÉ de l'exe (le panel « Préparer les zips » peut le remplacer)
    exe_dir = os.path.join(sortie, "dist") if un_seul else os.path.join(sortie, "dist", nom)
    import shutil
    cfg = os.path.join(dossier, "config_licence.json")
    if os.path.isfile(cfg):
        shutil.copy(cfg, exe_dir)
    # un lanceur plein écran (Windows Terminal si présent), à côté de l'exe
    lanceur = os.path.join(exe_dir, "lancer_%s.bat" % nom)
    with open(lanceur, "w", encoding="utf-8", newline="\r\n") as f:
        f.write('@echo off\r\ncd /d "%~dp0"\r\n'
                'where wt.exe >nul 2>nul && (start "" wt.exe -F --title "{n}" "%~dp0{n}.exe" & exit /b)\r\n'
                'start "{n}" /max "%~dp0{n}.exe"\r\n'.format(n=nom))
    print("\nFait :", os.path.join(exe_dir, nom + (".exe" if os.name == "nt" else "")))
    print("À envoyer (le MÊME dossier) :", nom + ".exe  +  config_licence.json  +  lancer_" + nom + ".bat")


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("-")]
    construire(a[0] if a else ".", un_seul="--dossier" not in sys.argv)
