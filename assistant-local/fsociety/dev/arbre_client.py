"""Écrit l'arbre d'un client (fsociety ou x4lt) dans un dossier, SANS la clé privée.

`config_licence.json` est pris tel quel dans le dépôt : il ne contient que la clé PUBLIQUE
et l'adresse du panel, donc rien de secret. Sert à fabriquer le .exe sur une machine Windows
(GitHub Actions) à partir du code du dépôt, sans jamais y mettre la clé privée.

    python arbre_client.py  fsociety|x4lt  DOSSIER_SORTIE
"""
import io
import json
import os
import shutil
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)
import construire_zips as cz                                     # noqa: E402  (transforme + liste)


def ecrire(marque_id, dest):
    autre = "x4lt" if marque_id == "fsociety" else "fsociety"
    os.makedirs(dest, exist_ok=True)
    for rel in cz.fichiers():
        if rel in cz.SEULEMENT[autre]:
            continue
        data = cz.lire(rel)
        nom = rel
        if marque_id == "x4lt":
            nom = cz.renommer_x4lt(rel)
            data = cz.texte_x4lt(rel, data)
        p = os.path.join(dest, nom)
        os.makedirs(os.path.dirname(p) or ".", exist_ok=True)
        with open(p, "wb") as f:
            f.write(data)
    if marque_id == "x4lt":                                      # le pirate pour le site
        from PIL import Image
        src = Image.open(os.path.join(ICI, "x4lt_source.jpg")).convert("RGB")
        b = io.BytesIO()
        src.crop((235, 15, 860, 640)).resize((480, 480), Image.LANCZOS).save(b, "PNG", optimize=True)
        with open(os.path.join(dest, "site", "x4lt.png"), "wb") as f:
            f.write(b.getvalue())
    os.makedirs(os.path.join(dest, "faire_un_exe"), exist_ok=True)   # le builder .exe (neutre)
    for f in ("construire_exe.py", "construire_exe.bat", "LISEZMOI_EXE.txt"):
        shutil.copy(os.path.join(ICI, f), os.path.join(dest, "faire_un_exe", f))
    with open(os.path.join(dest, "marque.json"), "w", encoding="utf-8") as f:
        json.dump({"id": marque_id}, f)
    shutil.copy(os.path.join(cz.RACINE, "config_licence.json"),      # clé PUBLIQUE, déjà au dépôt
                os.path.join(dest, "config_licence.json"))


if __name__ == "__main__":
    ecrire(sys.argv[1].lower(), sys.argv[2])
    print("Arbre", sys.argv[1], "écrit dans", sys.argv[2])
