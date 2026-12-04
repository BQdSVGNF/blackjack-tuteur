"""Où trouver les fichiers, que l'outil tourne en .py (développement) ou en .exe (PyInstaller).

Un .exe « onefile » se décompresse dans un dossier temporaire au lancement :
  · ressource()  → les fichiers EMBARQUÉS, en lecture seule (logo, pirate, .ps1, site,
                   optimiseur, marque.json). Dans l'exe : le dossier temporaire (_MEIPASS).
  · a_cote()     → les fichiers gardés À CÔTÉ de l'exe (config_licence.json), que l'admin
                   peut remplacer. Dans l'exe : le dossier qui contient le .exe.

Chaque module passe SON propre dossier (base_py) : en .py, c'est lui qui est utilisé, donc
le comportement est exactement le même qu'avant (chaque fichier lu à côté de son module)."""
import os
import sys


def gele():
    """True si on tourne en .exe (PyInstaller)."""
    return getattr(sys, "frozen", False)


def ressource(base_py, *parties):
    """Fichier embarqué (lecture seule) : dans l'exe (_MEIPASS), sinon à côté du module."""
    base = getattr(sys, "_MEIPASS", None) or base_py
    return os.path.join(base, *parties)


def a_cote(base_py, *parties):
    """Fichier à côté de l'exe (modifiable : config), sinon à côté du module."""
    base = os.path.dirname(os.path.abspath(sys.executable)) if gele() else base_py
    return os.path.join(base, *parties)
