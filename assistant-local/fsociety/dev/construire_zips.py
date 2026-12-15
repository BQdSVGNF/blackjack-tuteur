"""Fabrique les 3 zips à partir de ce dossier :
  · fsociety.zip           — l'outil, marque fsociety
  · X4LT.zip               — le MÊME outil, marque X4LT (pirate, noms, dossiers, .ps1, site)
  · X4LT_panel_admin.zip   — le panel admin des licences (+ la clé PRIVÉE + les 2 zips clients)

La clé privée n'est JAMAIS dans le dépôt : on la passe en argument.
Usage : python3 construire_zips.py DOSSIER_SORTIE CHEMIN_CLE_PRIVEE"""
import io
import json
import os
import re
import sys
import zipfile

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.normpath(os.path.join(ICI, "..", ".."))
sys.path.insert(0, RACINE)
import ed25519_pur as ed                                        # noqa: E402

EXCLUS_DOSSIERS = {"__pycache__", "dev", "admin"}
EXCLUS_FICHIERS = {"CONTEXTE.md", "marque.json", "config_licence.json", ".gitattributes"}
TEXTE = (".py", ".ps1", ".bat", ".txt", ".html", ".md", ".json", ".js")
# Plus AUCUNE trace des anciens outils (jeu de Black Jack, IA) dans les zips livrés.
INTERDITS_TOUS = re.compile(r"black ?jack|clearjack|croupier|ollama", re.I)
# … et dans X4LT, plus aucune trace de fsociety.
INTERDITS_X4LT = re.compile(r"fsoc|f</span>society|mr\. ?robot", re.I)
SEULEMENT = {                                                    # fichiers propres à une marque
    "fsociety": {"logo_fsociety.bin", "fsociety/fsociety.ico"},
    "x4lt": {"logo_x4lt.bin", "pirate_x4lt.bin", "fsociety/x4lt.ico"},
}


def fichiers():
    for d, sous, fs in os.walk(RACINE):
        sous[:] = sorted(s for s in sous if s not in EXCLUS_DOSSIERS and not s.startswith("."))
        for f in sorted(fs):
            rel = os.path.relpath(os.path.join(d, f), RACINE).replace(os.sep, "/")
            if f in EXCLUS_FICHIERS or f.endswith(".pyc"):
                continue
            yield rel


def lire(rel):
    with open(os.path.join(RACINE, rel), "rb") as f:
        return f.read()


def renommer_x4lt(rel):
    """Chemins de la version X4LT."""
    if rel == "fsociety.py":
        return "X4LT.py"
    if rel == "lancer_fsociety.bat":
        return "lancer_X4LT.bat"
    if rel.startswith("fsociety/"):
        nom = rel[len("fsociety/"):]
        nom = {"fsociety.ps1": "X4LT.ps1", "x4lt.ico": "X4LT.ico"}.get(nom, nom)
        return "X4LT/" + nom
    return rel


def marque_x4lt(s):
    """marque.py de la version X4LT : seulement la marque X4LT."""
    a = s.index('    "fsociety": {')
    b = s.index('    "x4lt": {')
    s = s[:a] + s[b:]
    s = s.replace('MARQUES["fsociety"]', 'MARQUES["x4lt"]')
    d0, d1 = s.index('"""'), s.index('"""', 3) + 3
    return s[:d0] + '"""La marque de cette copie de l\'outil : X4LT (lue dans marque.json)."""' + s[d1:]


def texte_x4lt(rel, data):
    """Contenu de la version X4LT : tous les fichiers texte (code compris) passent à X4LT
    (noms, dossiers, préfixe des clés, signature et extension du chiffrement : .x4lt)."""
    if not rel.endswith(TEXTE) or rel == "site/three.min.js":
        return data
    bom = data.startswith(b"\xef\xbb\xbf")
    s = data.decode("utf-8-sig")
    if rel == "fsociety/fsociety.ps1":
        masque = open(os.path.join(ICI, "mask_x4lt.txt"), encoding="utf-8").read().split("\n")
        a = s.index("$MaskSrc = @(")
        b = s.index("\n)", a) + 2
        s = s[:a] + "$MaskSrc = @(\n" + ",\n".join("    '" + l + "'" for l in masque) + "\n)" + s[b:]
        s = s.replace('de "fsociety"', 'de "X4LT"').replace("f = lettre rouge", "f = lettre rouge (le X)")
    if rel == "marque.py":
        s = marque_x4lt(s)
    if rel == "site/index.html":
        s = s.replace('<span class="f">f</span>society', '<span class="f">X</span>4LT')
        s = s.replace('<div class="logo3d">',
                      '<img src="x4lt.png" alt="X4LT" style="display:block;width:min(240px,46vw);'
                      'margin:0 auto 1rem;filter:drop-shadow(0 0 18px rgba(235,20,45,.35))">\n'
                      '        <div class="logo3d">', 1)
    for a, b in ((" aux couleurs de MR. ROBOT", ""), (" · Mr. Robot", ""), (" / Mr. Robot", ""),
                 ("fsociety.ico", "X4LT.ico"), ("FSOCIETY", "X4LT"), ("Fsociety", "X4LT"),
                 ("fsociety", "X4LT"), ("FSOC", "X4LT"), ("Fsoc", "X4lt"), ("fsoc", "x4lt")):
        s = s.replace(a, b)
    return (b"\xef\xbb\xbf" if bom else b"") + s.encode("utf-8")


def verifier_zip(chemin, marque_id):
    """Refuse un zip qui contiendrait encore une trace des anciens outils (ou de fsociety
    dans X4LT), ou du code Python qui ne compile pas."""
    fautes = []
    with zipfile.ZipFile(chemin) as z:
        for nom in z.namelist():
            if INTERDITS_TOUS.search(nom) or (marque_id == "x4lt" and INTERDITS_X4LT.search(nom)):
                fautes.append(f"{nom} : nom interdit")
            if not nom.endswith(TEXTE) or nom.endswith("three.min.js"):
                continue
            txt = z.read(nom).decode("utf-8-sig")
            for motif in (INTERDITS_TOUS,) + ((INTERDITS_X4LT,) if marque_id == "x4lt" else ()):
                for m in motif.finditer(txt):
                    ligne = txt.count("\n", 0, m.start()) + 1
                    fautes.append(f"{nom}:{ligne} : « {m.group(0)} »")
            if nom.endswith(".py"):
                try:
                    compile(txt, nom, "exec")
                except SyntaxError as e:
                    fautes.append(f"{nom} : {e}")
    if fautes:
        sys.exit(os.path.basename(chemin) + " refusé :\n  " + "\n  ".join(fautes[:40]))


def config_licence(public_hex):
    return json.dumps({"cle_publique": public_hex, "panels": [], "port": 8765}, indent=1).encode("utf-8")


def zip_client(marque_id, chemin, public_hex):
    autre = "x4lt" if marque_id == "fsociety" else "fsociety"
    with zipfile.ZipFile(chemin, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for rel in fichiers():
            if rel in SEULEMENT[autre]:
                continue
            data = lire(rel)
            nom = rel
            if marque_id == "x4lt":
                nom = renommer_x4lt(rel)
                data = texte_x4lt(rel, data)
            z.writestr(nom, data)
        if marque_id == "x4lt":
            from PIL import Image                               # le pirate pour le site
            src = Image.open(os.path.join(ICI, "x4lt_source.jpg")).convert("RGB")
            b = io.BytesIO()
            src.crop((235, 15, 860, 640)).resize((480, 480), Image.LANCZOS).save(b, "PNG", optimize=True)
            z.writestr("site/x4lt.png", b.getvalue())
        for f in ("construire_exe.py", "construire_exe.bat", "LISEZMOI_EXE.txt"):   # pour faire un .exe
            z.writestr("faire_un_exe/" + f, open(os.path.join(ICI, f), "rb").read())   # neutres (sans marque)
        # lanceur Linux + notice (le même code tourne sous Windows ET Linux)
        main_py = "X4LT.py" if marque_id == "x4lt" else "fsociety.py"
        sh = open(os.path.join(ICI, "x4lt.sh"), encoding="utf-8").read().replace("__MAIN__", main_py)
        z.writestr(main_py[:-3] + ".sh", sh)
        liz = open(os.path.join(ICI, "LISEZMOI_LINUX.txt"), "rb").read()
        z.writestr("LISEZMOI_LINUX.txt", liz if marque_id == "x4lt" else texte_x4lt("z.txt", liz))
        z.writestr("marque.json", json.dumps({"id": marque_id}))
        z.writestr("config_licence.json", config_licence(public_hex))


def _est_windows(nom):
    """Fichier qui ne sert QUE sous Windows (jamais utilisé par la version Linux) :
    les .bat/.ps1/.ico, le dossier « faire_un_exe/ », « optimiseur/ » (fermer.ps1),
    et le dossier du multitool PowerShell (fsociety/ → X4LT/)."""
    n = nom.lower()
    return (n.endswith((".bat", ".ps1", ".ico"))
            or n.startswith(("faire_un_exe/", "optimiseur/", "x4lt/", "fsociety/")))


def zip_client_linux(chemin, public_hex):
    """X4LT pour Linux UNIQUEMENT : comme zip_client('x4lt'), mais sans aucun fichier
    propre à Windows (.bat, .ps1, .ico, dossiers faire_un_exe/ et optimiseur/)."""
    tmp = chemin + ".full.tmp"
    zip_client("x4lt", tmp, public_hex)
    with zipfile.ZipFile(tmp) as zi, \
            zipfile.ZipFile(chemin, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zo:
        for it in zi.infolist():
            if not _est_windows(it.filename):
                zo.writestr(it, zi.read(it.filename))
    os.remove(tmp)


def zip_admin(chemin, secret, clients):
    adm = os.path.join(RACINE, "admin")
    with zipfile.ZipFile(chemin, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for f in sorted(os.listdir(adm)):
            p = os.path.join(adm, f)
            if os.path.isfile(p) and not f.endswith(".pyc"):
                z.write(p, "X4LT_panel/" + f)
        for f in ("licence.py", "ed25519_pur.py", "marque.py", "chemins.py"):
            z.write(os.path.join(RACINE, f), "X4LT_panel/" + f)
        z.writestr("X4LT_panel/lancer_panel.sh",
                   open(os.path.join(ICI, "lancer_panel.sh"), encoding="utf-8").read())
        z.writestr("X4LT_panel/LISEZMOI_PANEL_LINUX.txt",
                   open(os.path.join(ICI, "LISEZMOI_PANEL_LINUX.txt"), "rb").read())
        z.writestr("X4LT_panel/donnees/cle_privee.txt", secret.hex())
        for c in clients:
            z.write(c, "X4LT_panel/clients/" + os.path.basename(c))


def main():
    sortie, f_cle = sys.argv[1], sys.argv[2]
    os.makedirs(sortie, exist_ok=True)
    secret = bytes.fromhex(open(f_cle, encoding="ascii").read().strip())
    public_hex = ed.cle_publique(secret).hex()
    with open(os.path.join(RACINE, "config_licence.json"), encoding="utf-8") as f:
        if json.load(f).get("cle_publique") != public_hex:
            sys.exit("config_licence.json ne correspond pas à cette clé privée")
    zf = os.path.join(sortie, "fsociety.zip")
    zx = os.path.join(sortie, "X4LT.zip")
    zip_client("fsociety", zf, public_hex)
    zip_client("x4lt", zx, public_hex)
    verifier_zip(zf, "fsociety")
    verifier_zip(zx, "x4lt")
    zip_admin(os.path.join(sortie, "X4LT_panel_admin.zip"), secret, [zf, zx])
    for f in ("fsociety.zip", "X4LT.zip", "X4LT_panel_admin.zip"):
        print(f, os.path.getsize(os.path.join(sortie, f)) // 1024, "Ko")


if __name__ == "__main__":
    main()
