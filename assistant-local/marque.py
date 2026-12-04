"""La marque de cette copie de l'outil : fsociety ou X4LT.

Lue dans marque.json (à côté de ce fichier) ; sans ce fichier → fsociety. Le script
qui fabrique les zips met le bon marque.json dans chaque zip : même code, deux marques.
"""
import json
import os

import chemins

_ICI = os.path.dirname(os.path.abspath(__file__))

MARQUES = {
    "fsociety": {
        "id": "fsociety",
        "nom": "fsociety",                  # le nom affiché (titres, textes)
        "dossier": "fsociety",              # %LOCALAPPDATA%\<dossier> : réglages, licence
        "prefixe": "FSOC",                  # début des clés de licence
        "titre_fenetre": "fsociety",
        "slogan_fin": "goodbye, friend.",
        "logo": "logo_fsociety.bin",
    },
    "x4lt": {
        "id": "x4lt",
        "nom": "X4LT",
        "dossier": "X4LT",
        "prefixe": "X4LT",
        "titre_fenetre": "X4LT",
        "slogan_fin": "goodbye, friend.",
        "logo": "logo_x4lt.bin",
    },
}


def _charger():
    m = dict(MARQUES["fsociety"])
    try:
        with open(chemins.ressource(_ICI, "marque.json"), encoding="utf-8") as f:
            lu = json.load(f)
        base = MARQUES.get(str(lu.get("id", "")).lower())
        if base:
            m = dict(base)
        for k, v in lu.items():
            if k in m and isinstance(v, str) and v:
                m[k] = v
    except (OSError, ValueError, AttributeError):
        pass
    return m


M = _charger()
ID = M["id"]
NOM = M["nom"]


def dossier_donnees(marque_id=None):
    """%LOCALAPPDATA%\\<dossier> (Windows) ou ~/.config/<dossier> (ailleurs)."""
    m = MARQUES.get(marque_id, M) if marque_id else M
    base = os.environ.get("LOCALAPPDATA") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(base, m["dossier"])
