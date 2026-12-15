"""fsociety : nettoyer, optimiser et protéger son PC Windows + le multitool
Network & OSINT (fsociety.ps1). Made by CLM.

Lancement : double-clic sur lancer_fsociety.bat (ou « python fsociety.py »).

Principes :
  · rien n'est supprimé ni modifié sans confirmation explicite (o/n) ;
  · tout ce qui touche au système passe par les outils officiels de Windows
    (Nettoyage de disque, Assistant stockage, powercfg, PowerShell) ;
  · aucune action dangereuse : pas de « débridage » de carte graphique, pas de
    priorité « temps réel », pas de nettoyage du Registre.
"""
import csv
import io
import os
import random
import shutil
import socket
import subprocess
import sys
import time

import interface as ui
import logo
import licence
import marque
import pirate
import chemins
import optimisation as opt
import coffre
import reseau
import systeme

WINDOWS = os.name == "nt"
NOM = marque.NOM                                 # « fsociety » ou « X4LT » (marque.json)
X4LT = marque.ID == "x4lt"
_SCRIPT = os.path.basename(sys.executable) if chemins.gele() else os.path.basename(os.path.abspath(__file__))

# ---------- Palette « pro » : bleu nuit + cyan glacé ----------
C_TITRE = ui._txt(120, 220, 255)
C_TEXTE = ui._txt(205, 215, 230)
C_DISCRET = ui._txt(110, 125, 150)
C_OK = ui._txt(90, 230, 150)
C_ALERTE = ui._txt(255, 190, 90)
C_DANGER = ui._txt(255, 100, 100)
C_CADRE = ui._txt(70, 110, 160)
C_NUM = ui._txt(130, 200, 255)

# ---------- Thèmes : les MÊMES ici et dans le multitool PowerShell ----------
# Le choix est rangé dans %LOCALAPPDATA%\fsociety\theme.txt : fsociety.ps1 le lit
# aussi (et on le lui passe avec -Palette quand on le lance d'ici).
THEMES = {
    "rouge":  {"nom": "Rouge " + NOM, "desc": "noir, rouge, blanc · Mr. Robot",
               "titre": (255, 95, 110), "texte": (232, 232, 232), "discret": (130, 130, 130),
               "cadre": (170, 10, 30), "num": (235, 20, 45), "accent": (235, 20, 45),
               "ombre": (90, 6, 18), "fond": (0, 0, 0), "iris": ((255, 58, 70), (60, 0, 8)),
               # la pluie rouge et blanche de fsociety.ps1 (tête blanche → traînée sombre)
               "pluie": ((255, 255, 255), (255, 120, 130), (235, 20, 45), (150, 10, 28), (70, 5, 14)),
               # l'œil fsociety : blanc injecté de sang, iris rouge strié de blanc
               "encre": (250, 60, 76),     # rouge des rayons de l'œil « encre »
               "oeil": {"sclere": (236, 234, 234), "paup_haut": (16, 6, 8), "paup_bas": (26, 10, 12),
                        "ourlet": ((128, 34, 44), (116, 30, 40)), "sang": 1.0, "veine": (200, 14, 30),
                        "fibres": 0.75, "slogan": (245, 245, 245), "entree": (245, 245, 245),
                        "gris": (130, 130, 130)}},
    "glace":  {"nom": "Bleu glace", "desc": "bleu nuit et cyan glacé",
               "titre": (120, 220, 255), "texte": (205, 215, 230), "discret": (110, 125, 150),
               "cadre": (70, 110, 160), "num": (130, 200, 255), "accent": (80, 180, 250),
               "ombre": (40, 55, 85), "fond": (6, 8, 12), "iris": ((208, 218, 232), (38, 46, 60)),
               "encre": (70, 175, 250)},
    "matrix": {"nom": "Vert matrix", "desc": "vert phosphore sur noir",
               "titre": (120, 255, 160), "texte": (200, 245, 210), "discret": (70, 140, 90),
               "cadre": (20, 150, 60), "num": (60, 255, 120), "accent": (40, 220, 90),
               "ombre": (8, 60, 25), "fond": (0, 6, 2), "iris": ((170, 255, 190), (10, 60, 30)),
               "encre": (40, 220, 90)},
    "blanc":  {"nom": "Blanc", "desc": "blanc et gris · white hat",
               "titre": (255, 255, 255), "texte": (225, 228, 235), "discret": (125, 130, 142),
               "cadre": (150, 155, 168), "num": (255, 255, 255), "accent": (235, 238, 245),
               "ombre": (70, 74, 84), "fond": (8, 8, 10), "iris": ((208, 218, 232), (38, 46, 60)),
               "encre": (118, 122, 134)},
    "violet": {"nom": "Violet néon", "desc": "violet électrique",
               "titre": (215, 160, 255), "texte": (230, 220, 245), "discret": (125, 110, 150),
               "cadre": (120, 50, 200), "num": (190, 120, 255), "accent": (175, 90, 255),
               "ombre": (55, 20, 95), "fond": (8, 5, 14), "iris": ((220, 180, 255), (50, 20, 80)),
               "encre": (175, 90, 255)},
}
ORDRE_THEMES = ["rouge", "glace", "matrix", "blanc", "violet"]
THEME_DEFAUT = "rouge"
THEME = THEME_DEFAUT


def _fichier_theme():
    return os.path.join(marque.dossier_donnees(), "theme.txt")


def _lire_theme():
    try:
        with open(_fichier_theme(), encoding="utf-8") as f:
            nom = f.read().strip().lower()
    except OSError:
        return THEME_DEFAUT
    return nom if nom in THEMES else THEME_DEFAUT


# Style du logo : « dollar » (en $, comme fsociety.ps1), « sang » (police qui dégouline),
# « blocs » (demi-blocs en relief). Rangé dans logo.txt, à côté de theme.txt.
STYLES_LOGO = [("dollar", "$ " + NOM, "gros logo en caractères $"),
               ("sang", "Sanglant", "police qui dégouline de sang"),
               ("blocs", "Blocs", "logo plein, en relief")]
STYLE_LOGO = "dollar"


def _fichier_logo():
    return os.path.join(os.path.dirname(_fichier_theme()), "logo.txt")


def _lire_style_logo():
    try:
        with open(_fichier_logo(), encoding="utf-8") as f:
            nom = f.read().strip().lower()
    except OSError:
        return "dollar"
    return nom if nom in [s[0] for s in STYLES_LOGO] else "dollar"


def _sauver_style_logo(nom):
    try:
        os.makedirs(os.path.dirname(_fichier_logo()), exist_ok=True)
        with open(_fichier_logo(), "w", encoding="utf-8") as f:
            f.write(nom)
    except OSError:
        pass


# Style de l'œil d'accueil : « fenetre » (comme la vidéo : l'œil s'ouvre dans SA
# fenêtre plein écran, globe en 3D qui suit le curseur), « encre » (le même style
# dessiné dans le terminal) ou « realiste » (demi-blocs lissés).
STYLES_OEIL = [("fenetre", "fenêtre", "comme la vidéo, suit le curseur"),
               ("encre", "encre", "dans le terminal, en caractères"),
               ("realiste", "réaliste", "rendu lisse en demi-blocs")]
STYLE_OEIL = "fenetre"


def _rendu_terminal(style):
    """Le dessin de l'œil DANS le terminal (le style « fenêtre » s'y replie sur « encre »)."""
    return "encre" if style == "fenetre" else style


def _fichier_oeil():
    return os.path.join(os.path.dirname(_fichier_theme()), "oeil.txt")


def _lire_style_oeil():
    try:
        with open(_fichier_oeil(), encoding="utf-8") as f:
            nom = f.read().strip().lower()
    except OSError:
        return "fenetre"
    return nom if nom in [s[0] for s in STYLES_OEIL] else "fenetre"


def _sauver_style_oeil(nom):
    try:
        os.makedirs(os.path.dirname(_fichier_oeil()), exist_ok=True)
        with open(_fichier_oeil(), "w", encoding="utf-8") as f:
            f.write(nom)
    except OSError:
        pass


def _sauver_theme(nom):
    try:
        os.makedirs(os.path.dirname(_fichier_theme()), exist_ok=True)
        with open(_fichier_theme(), "w", encoding="utf-8") as f:
            f.write(nom)
    except OSError:
        pass


_OEIL_DEFAUT = dict(ui.OEIL)                      # l'œil d'origine (avant tout thème)


def appliquer_theme(nom):
    """Recolore tout à chaud, y compris les écrans communs (coffre, démarrage,
    saisie) et l'œil du démarrage."""
    global THEME, C_TITRE, C_TEXTE, C_DISCRET, C_CADRE, C_NUM, C_FSOC, C_OMBRE
    if nom not in THEMES:
        nom = THEME_DEFAUT
    th = THEMES[nom]
    THEME = nom
    C_TITRE, C_TEXTE, C_DISCRET = ui._txt(*th["titre"]), ui._txt(*th["texte"]), ui._txt(*th["discret"])
    C_CADRE, C_NUM, C_FSOC = ui._txt(*th["cadre"]), ui._txt(*th["num"]), ui._txt(*th["accent"])
    C_OMBRE = th["ombre"]
    ui.OR, ui.CYAN, ui.TEXTE, ui.DISCRET = C_FSOC, C_TITRE, C_TEXTE, C_DISCRET
    ui.FOND = ui._fond(*th["fond"])
    ui.BASE = ui.RESET + ui.FOND + ui.TEXTE
    ui._IRIS_IN, ui._IRIS_OUT = th["iris"]
    acc = th["accent"]
    noircir = lambda c, k: tuple(int(v * k) for v in c)
    pluie = th.get("pluie") or ((255, 255, 255), tuple(int(v + (255 - v) * 0.45) for v in acc), acc,
                                noircir(acc, 0.6), noircir(acc, 0.28))
    oeil = dict(_OEIL_DEFAUT, fond=th["fond"], echap=acc, fibres=0.35, glitch=True,
                glitch_coul=(acc, (245, 245, 245)), pluie=pluie, signature=acc,
                rendu=_rendu_terminal(STYLE_OEIL), encre=th.get("encre", acc))
    oeil.update(th.get("oeil", {}))
    ui.OEIL.clear()
    ui.OEIL.update(oeil)

C_OMBRE = (90, 6, 18)                              # ombre portée du logo (thème)


def _largeur():
    return max(min(ui.largeur() - 1, 200), 40)


def _centrer(texte, visible=None):
    n = ui._long_visible(texte) if visible is None else visible
    plein = max(ui.largeur() - 1, 40)              # vraie largeur → centrage exact, même sur un grand écran
    return " " * max((plein - n) // 2, 0) + texte


def _ecrire(texte=""):
    ui._ecrire(ui.BASE + texte + ui.BASE + "\n")


def _par(texte, couleur="", prefixe="  "):
    """Écrit un paragraphe en coupant AUX ESPACES selon la largeur réelle de la
    fenêtre : plus aucun mot coupé en deux quand la fenêtre est étroite."""
    larg = max(ui.largeur() - 1 - len(prefixe) - 1, 24)
    ligne = ""
    for mot in texte.split(" "):
        if ligne and len(ligne) + 1 + len(mot) > larg:
            _ecrire(prefixe + couleur + ligne)
            ligne = mot
        else:
            ligne = (ligne + " " + mot) if ligne else mot
    _ecrire(prefixe + couleur + ligne)


def _logo(lignes_max, largeur_pref):
    """Le petit logo des écrans : en caractères (police slant, comme « made by CLM »)
    ou en blocs selon le style choisi. [] si la fenêtre est trop petite."""
    th = THEMES[THEME]
    if STYLE_LOGO != "blocs":
        if _largeur() - 4 < len(logo.SLANT[0]) or lignes_max < len(logo.SLANT):
            return []
        return [_centrer(l, len(logo.SLANT[0]))
                for l in logo.lignes_figlet(logo.SLANT, th["accent"], th["fond"], col_f=logo.COL_F_SLANT)]
    tc = logo.taille(_largeur() - 4, lignes_max, largeur_pref)
    if not tc:
        return []
    return [_centrer(l, tc) for l in logo.lignes(tc, th["accent"], C_OMBRE, th["fond"], style="blocs")]


def _signature():
    texte = "nettoyer · optimiser · protéger · réseau  ─  made by CLM"
    return _centrer(C_DISCRET + "nettoyer · optimiser · protéger · réseau  " + C_CADRE + "─  "
                    + C_FSOC + ui.GRAS + "made by CLM", len(texte))


def _entete(sous_titre, grand=False):
    """Haut de chaque écran : le logo fsociety + la signature, puis le sous-titre.
    Grand logo sur le menu principal ; ailleurs il garde 6 lignes (comme avant)."""
    ui.ecran_defilant()
    W, H = _largeur(), ui._dim()[1]
    lignes = []
    if grand and _largeur() >= 50:                 # menu : le logo prend la place qui reste
        lignes = _logo(H - 20, 72)
    elif _largeur() >= 50 and H >= 26:             # autres écrans : 6 lignes (comme avant)
        lignes = _logo(6, 44)
    serre = H < 22                                 # toute petite fenêtre : pas de lignes vides
    if not serre:
        _ecrire()
    if lignes:
        for l in lignes:
            _ecrire(l)
        _ecrire(_signature())
    else:
        espace = " ".join(NOM)
        _ecrire(_centrer(C_FSOC + ui.GRAS + espace[0] + C_TEXTE + espace[1:], len(espace)))
    _ecrire()
    if sous_titre:
        trait = "─" * min(W - 8, 74)
        _ecrire(_centrer(C_CADRE + trait, len(trait)))
        _ecrire(_centrer(C_TITRE + ui.GRAS + sous_titre, len(sous_titre)))
        _ecrire(_centrer(C_CADRE + trait, len(trait)))
        if not serre:
            _ecrire()


def _demander(invite):
    try:
        return ui.demander_texte(invite).strip()
    except (EOFError, KeyboardInterrupt):
        return "0"


def _confirmer(question):
    rep = _demander(f"{question} (o/n)").lower()
    return rep in ("o", "oui", "y", "yes")


def _pause():
    _demander("Entrée pour revenir")


def _windows_seulement():
    if WINDOWS:
        return False
    _ecrire("  " + C_ALERTE + "Cette fonction utilise des outils de Windows : elle ne marche que sous Windows.")
    _pause()
    return True


def _cmd(args, timeout=30):
    """Lance une commande et renvoie sa sortie texte ('' si elle échoue)."""
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=timeout,
                           encoding="utf-8", errors="replace")
        return r.stdout or ""
    except Exception:
        return ""


def _powershell(script, timeout=30):
    return _cmd(["powershell", "-NoProfile", "-NonInteractive", "-Command", script], timeout)


def _jauge(pct, larg=30):
    if pct is None:
        return C_DISCRET + "  —"
    pct = max(0, min(100, pct))
    plein = int(round(larg * pct / 100))
    coul = C_OK if pct < 70 else (C_ALERTE if pct < 90 else C_DANGER)
    return coul + "█" * plein + C_DISCRET + "░" * (larg - plein) + ui.BASE + C_TEXTE + f" {pct:3.0f} %"


# =====================================================================
#  1. DIAGNOSTIC (lecture seule)
# =====================================================================

def _lecteurs():
    if WINDOWS:
        return [f"{l}:\\" for l in "CDEFGHIJ" if os.path.exists(f"{l}:\\")]
    return ["/"]


def diagnostic():
    _entete("DIAGNOSTIC · ce qui prend de la place (rien n'est supprimé)")
    _ecrire("  " + C_TITRE + ui.GRAS + "Disques")
    for lect in _lecteurs():
        try:
            u = shutil.disk_usage(lect)
        except OSError:
            continue
        pct = 100 * u.used / u.total if u.total else 0
        _ecrire(f"  {C_TEXTE}{lect:<4} {_jauge(pct)}   {C_DISCRET}libre {opt._fmt_octets(u.free)}"
                f" sur {opt._fmt_octets(u.total)}")
    _ecrire()
    _ecrire("  " + C_TITRE + ui.GRAS + "Tes dossiers les plus lourds " + C_DISCRET + "(calcul en cours…)")
    maison = os.path.expanduser("~")
    candidats = ["Downloads", "Téléchargements", "Desktop", "Bureau", "Documents",
                 "Videos", "Vidéos", "Pictures", "Images", "Music", "Musique"]
    vus, mesures = set(), []
    for nom in candidats:
        chemin = os.path.join(maison, nom)
        reel = os.path.realpath(chemin)
        if os.path.isdir(chemin) and reel not in vus:
            vus.add(reel)
            taille, n, tronque = opt._taille_dossier(chemin)
            mesures.append((taille, chemin, n, tronque))
    for chemin in opt._dossiers_temp():
        if os.path.isdir(chemin) and os.path.realpath(chemin) not in vus:
            vus.add(os.path.realpath(chemin))
            taille, n, tronque = opt._taille_dossier(chemin)
            mesures.append((taille, chemin + "   (temporaires : nettoyables)", n, tronque))
    for taille, chemin, n, tronque in sorted(mesures, reverse=True):
        plus = "+" if tronque else ""
        _ecrire(f"  {C_NUM}{opt._fmt_octets(taille):>10}{plus:<1}  {C_TEXTE}{chemin}  "
                f"{C_DISCRET}({n}{plus} fichiers)")
    if not mesures:
        _ecrire("  " + C_DISCRET + "Aucun dossier personnel trouvé.")
    _ecrire()
    _ecrire("  " + C_DISCRET + "Astuce : le plus gros gain vient souvent de Téléchargements et des jeux")
    _ecrire("  " + C_DISCRET + "que tu n'utilises plus. Pour les fichiers de Windows, va dans [2] Nettoyage.")
    _pause()


# =====================================================================
#  2. NETTOYAGE
# =====================================================================

def _ouvrir_cleanmgr():
    if _windows_seulement():
        return
    _entete("NETTOYAGE DE DISQUE DE WINDOWS")
    _ecrire("  " + C_TEXTE + "L'outil officiel de Windows va s'ouvrir. Choisis le disque C:, puis clique sur")
    _ecrire("  " + C_TEXTE + "« Nettoyer les fichiers système » pour inclure les anciennes mises à jour.")
    _ecrire("  " + C_DISCRET + "C'est lui qui décide de ce qui peut être supprimé sans risque.")
    try:
        subprocess.Popen(["cleanmgr"])
        _ecrire("\n  " + C_OK + "Ouvert ✓")
    except Exception as e:
        _ecrire("\n  " + C_DANGER + f"Impossible de l'ouvrir : {e}")
    _pause()


def _ouvrir_assistant_stockage():
    if _windows_seulement():
        return
    _entete("ASSISTANT STOCKAGE (nettoyage automatique)")
    _ecrire("  " + C_TEXTE + "La page des Paramètres va s'ouvrir. Active l'Assistant stockage : Windows videra")
    _ecrire("  " + C_TEXTE + "lui-même les fichiers temporaires et la corbeille, régulièrement.")
    try:
        os.startfile("ms-settings:storagesense")
        _ecrire("\n  " + C_OK + "Ouvert ✓")
    except Exception as e:
        _ecrire("\n  " + C_DANGER + f"Impossible de l'ouvrir : {e}")
    _pause()


def _analyser_winsxs():
    if _windows_seulement():
        return
    _entete("ANALYSE DU DOSSIER WINSXS (lecture seule)")
    _ecrire("  " + C_TEXTE + "WinSxS garde les composants et anciennes mises à jour de Windows.")
    _ecrire("  " + C_TEXTE + "Pour savoir ce qui est récupérable, ouvre un terminal EN ADMINISTRATEUR et tape :")
    _ecrire()
    _ecrire("     " + C_NUM + "Dism.exe /Online /Cleanup-Image /AnalyzeComponentStore")
    _ecrire()
    _ecrire("  " + C_TEXTE + "S'il recommande un nettoyage, cette commande-ci est sans danger :")
    _ecrire()
    _ecrire("     " + C_NUM + "Dism.exe /Online /Cleanup-Image /StartComponentCleanup")
    _ecrire()
    _ecrire("  " + C_DANGER + "À éviter : l'option /ResetBase. Elle empêche définitivement de désinstaller")
    _ecrire("  " + C_DANGER + "les mises à jour déjà installées.")
    _pause()


def menu_nettoyage():
    if not WINDOWS:
        return _nettoyage_linux()
    while True:
        _entete("NETTOYAGE")
        items = [("1", "Vider les fichiers temporaires", "avec confirmation"),
                 ("2", "Vider la corbeille", "avec confirmation"),
                 ("3", "Nettoyage de disque de Windows", "anciennes mises à jour, caches"),
                 ("4", "Activer l'Assistant stockage", "nettoyage automatique"),
                 ("5", "WinSxS : comment l'analyser", "explications"),
                 ("0", "Retour", "")]
        _menu_items(items)
        c = _demander("Ton choix")
        if c in ("0", "", "q"):
            return
        if c == "1":
            opt.nettoyer_temp()
        elif c == "2":
            opt.vider_corbeille()
        elif c == "3":
            _ouvrir_cleanmgr()
        elif c == "4":
            _ouvrir_assistant_stockage()
        elif c == "5":
            _analyser_winsxs()


# =====================================================================
#  3. BOOSTER UNE APPLICATION (priorité processeur)
# =====================================================================

def _processus():
    """Liste (nom, pid, mémoire Mo, temps CPU s) triée par mémoire. Windows."""
    sortie = _powershell(
        "Get-Process | Sort-Object WorkingSet64 -Descending | Select-Object -First 15 "
        "Name,Id,@{n='Mo';e={[int]($_.WorkingSet64/1MB)}},@{n='CPU';e={[int]$_.CPU}},PriorityClass "
        "| ConvertTo-Csv -NoTypeInformation")
    res = []
    for ligne in csv.DictReader(io.StringIO(sortie)):
        try:
            res.append((ligne["Name"], int(ligne["Id"]), int(ligne["Mo"] or 0),
                        int(ligne["CPU"] or 0), ligne.get("PriorityClass") or "?"))
        except (KeyError, ValueError):
            continue
    return res


def booster():
    if not WINDOWS:
        return _booster_linux()
    while True:
        _entete("BOOSTER UNE APPLICATION · priorité processeur")
        _ecrire("  " + C_TEXTE + "Lance ton jeu d'abord, puis choisis-le ici : Windows lui donnera la priorité")
        _ecrire("  " + C_TEXTE + "sur les programmes en arrière-plan. " + C_DISCRET
                + "(ça ne crée pas de puissance : ça la répartit mieux)")
        _ecrire()
        liste = _processus()
        if not liste:
            _ecrire("  " + C_DANGER + "Impossible de lire la liste des programmes (PowerShell indisponible ?).")
            _pause()
            return
        _ecrire("  " + C_DISCRET + f"{'#':>3}  {'Programme':<28}{'Mémoire':>10}{'CPU (s)':>10}   Priorité")
        for i, (nom, pid, mo, cpu, prio) in enumerate(liste, 1):
            _ecrire(f"  {C_NUM}{i:>3}  {C_TEXTE}{nom[:27]:<28}{mo:>7} Mo{cpu:>10}   {C_DISCRET}{prio}")
        _ecrire()
        c = _demander("Numéro à booster · N + numéro pour remettre en normal · 0 retour")
        if c in ("0", "", "q"):
            return
        normal = c.lower().startswith("n")
        num = c[1:].strip() if normal else c
        if not num.isdigit() or not 1 <= int(num) <= len(liste):
            continue
        nom, pid = liste[int(num) - 1][:2]
        classe = "Normal" if normal else "High"
        if not normal and not _confirmer(f"Donner la priorité HAUTE à « {nom} » (jusqu'à sa fermeture) ?"):
            continue
        _powershell(f"(Get-Process -Id {pid}).PriorityClass = '{classe}'")
        apres = _powershell(f"(Get-Process -Id {pid}).PriorityClass").strip()
        if apres == classe:
            _ecrire("  " + C_OK + f"« {nom} » est maintenant en priorité {'normale' if normal else 'haute'} ✓")
        else:
            _ecrire("  " + C_ALERTE + "Windows a refusé (il faut parfois lancer " + NOM + " en administrateur).")
        _pause()


# =====================================================================
#  4. ÉTAT DU MATÉRIEL (lecture seule)
# =====================================================================

def materiel():
    _entete("ÉTAT DU MATÉRIEL (lecture seule)")
    _ecrire("  " + C_TITRE + ui.GRAS + "Processeur et mémoire")
    _ecrire(f"  {C_TEXTE}Processeur  {_jauge(ui._stat_cpu())}")
    _ecrire(f"  {C_TEXTE}Mémoire     {_jauge(ui._stat_ram())}")
    _ecrire()
    _ecrire("  " + C_TITRE + ui.GRAS + "Carte graphique")
    sortie = _cmd(["nvidia-smi", "--query-gpu=name,driver_version,temperature.gpu,utilization.gpu,"
                   "memory.used,memory.total,clocks.gr,power.draw",
                   "--format=csv,noheader,nounits"], timeout=10).strip()
    if sortie:
        for ligne in sortie.splitlines():
            v = [x.strip() for x in ligne.split(",")]
            if len(v) < 8:
                continue
            nom, pilote, temp, util, mu, mt, horloge, watts = v[:8]
            try:
                pct_mem = 100 * float(mu) / float(mt)
            except ValueError:
                pct_mem = None
            try:
                t = float(temp)
                ct = C_OK if t < 70 else (C_ALERTE if t < 83 else C_DANGER)
            except ValueError:
                ct = C_TEXTE
            _ecrire(f"  {C_TEXTE}{nom}   {C_DISCRET}pilote {pilote}")
            _ecrire(f"  {C_TEXTE}Charge      {_jauge(float(util) if util.replace('.', '').isdigit() else None)}")
            _ecrire(f"  {C_TEXTE}Mémoire vid.{_jauge(pct_mem)}  {C_DISCRET}{mu} / {mt} Mo")
            _ecrire(f"  {C_TEXTE}Température {ct}{temp} °C   {C_DISCRET}fréquence {horloge} MHz · {watts} W")
    elif WINDOWS:
        noms = _powershell("Get-CimInstance Win32_VideoController | "
                           "ForEach-Object { $_.Name + ' — pilote ' + $_.DriverVersion }").strip()
        _ecrire("  " + C_TEXTE + (noms or "Carte graphique non détectée."))
        _ecrire("  " + C_DISCRET + "(détails en direct disponibles avec une carte NVIDIA et son pilote)")
    else:
        cartes = systeme.gpu_info()
        if cartes:
            for c in cartes:
                _ecrire("  " + C_TEXTE + c)
            _ecrire("  " + C_DISCRET + "(charge/température en direct : carte NVIDIA + pilote nvidia-smi)")
        else:
            _ecrire("  " + C_DISCRET + "Non détectée (installe « pciutils » pour lspci : sudo apt install pciutils).")
    _ecrire()
    _ecrire("  " + C_TITRE + ui.GRAS + "Conseils pour gagner en fluidité, sans risque")
    for t in ("Mets à jour le pilote graphique depuis le site officiel (NVIDIA ou AMD).",
              "Dans les jeux, baisse d'abord l'ombre, les reflets et l'anticrénelage.",
              "Passe en mode « Performances élevées » ([5]) quand tu joues sur secteur.",
              "Ferme les programmes lourds en arrière-plan (navigateur avec 40 onglets…).",
              "Surveille la température : au-delà de ~85 °C, nettoie la poussière du PC."):
        _ecrire("  " + C_OK + "› " + C_TEXTE + t)
    _ecrire()
    _ecrire("  " + C_ALERTE + "Débrider la carte (BIOS modifié, tension forcée) : déconseillé — risque de")
    _ecrire("  " + C_ALERTE + "la griller, perte de garantie, gain faible. " + NOM + " ne le fera pas.")
    _pause()


# =====================================================================
#  5. MODE PERFORMANCES (plan d'alimentation Windows)
# =====================================================================

_PLANS = {"1": ("SCHEME_MIN", "Performances élevées"),
          "2": ("SCHEME_BALANCED", "Utilisation normale recommandée"),
          "3": ("SCHEME_MAX", "Économie d'énergie")}


def performances():
    if not WINDOWS:
        return _performances_linux()
    while True:
        _entete("MODE PERFORMANCES · plan d'alimentation")
        actuel = _cmd(["powercfg", "/getactivescheme"]).strip()
        _ecrire("  " + C_DISCRET + "Plan actuel : " + C_TEXTE + (actuel.split("(")[-1].rstrip(")") if "(" in actuel
                                                                else actuel or "inconnu"))
        _ecrire()
        _menu_items([("1", "Performances élevées", "pour jouer, sur secteur"),
                     ("2", "Normal (recommandé)", "le réglage par défaut"),
                     ("3", "Économie d'énergie", "sur batterie"),
                     ("0", "Retour", "")])
        c = _demander("Ton choix")
        if c in ("0", "", "q"):
            return
        if c in _PLANS:
            alias, nom = _PLANS[c]
            if _confirmer(f"Passer en « {nom} » ?"):
                _cmd(["powercfg", "/setactive", alias])
                _ecrire("  " + C_OK + "Fait ✓ " + C_DISCRET + "(réversible à tout moment ici)")
                _pause()


# =====================================================================
#  MENU PRINCIPAL
# =====================================================================

# =====================================================================
#  8. OUTILS RECOMMANDÉS (logiciels gratuits et légaux, à installer soi-même)
# =====================================================================
# Chaque outil : nom, catégorie, description, site, identifiant winget (ou None),
# chemins possibles de l'exécutable (sous Program Files / AppData / WinGet).
# L'installation passe par winget, l'installeur officiel de Windows, et seulement
# après confirmation. Si l'identifiant winget est inconnu, on ouvre le site.

def _recherche(nom):
    import urllib.parse
    return "https://duckduckgo.com/?q=" + urllib.parse.quote(nom + " site officiel")


OUTILS = [
    # --- Nettoyage ---
    ("BleachBit", "Nettoyage", "nettoyeur libre, montre ce qu'il va supprimer avant",
     "https://www.bleachbit.org/", "BleachBit.BleachBit", [r"BleachBit\bleachbit.exe"]),
    ("Wise Disk Cleaner", "Nettoyage", "nettoyeur simple avec planification (non libre)",
     "https://www.wisecleaner.com/wise-disk-cleaner.html", None,
     [r"Wise\Wise Disk Cleaner\WiseDiskCleaner.exe"]),
    ("Glary Utilities", "Nettoyage", "boîte à outils complète ; refuse les options en plus à l'installation",
     "https://www.glarysoft.com/", None, [r"Glary Utilities 5\Integrator.exe"]),
    ("CleanSweep", "Nettoyage", "nettoyeur présenté comme open source", _recherche("CleanSweep nettoyage Windows"),
     None, []),
    ("FluentCleaner", "Nettoyage", "nettoyeur léger, axé vie privée", _recherche("FluentCleaner"), None, []),
    # --- Analyse de l'espace disque ---
    ("WinDirStat", "Espace disque", "carte colorée de ce qui prend la place (libre)",
     "https://windirstat.net/", "WinDirStat.WinDirStat", [r"WinDirStat\WinDirStat.exe"]),
    ("WizTree", "Espace disque", "le plus rapide sur les gros disques",
     "https://diskanalyzer.com/", "AntibodySoftware.WizTree", [r"WizTree\WizTree64.exe", r"WizTree\WizTree.exe"]),
    ("TreeSize Free", "Espace disque", "dossiers triés par taille, clic droit dans l'Explorateur",
     "https://www.jam-software.com/treesize_free", "JAMSoftware.TreeSize.Free",
     [r"JAM Software\TreeSize Free\TreeSizeFree.exe"]),
    ("SpaceSniffer", "Espace disque", "visualisation graphique, portable",
     "http://www.uderzo.it/main_products/space_sniffer/", None, []),
    ("JDiskReport", "Espace disque", "graphiques de l'occupation (nécessite Java)",
     "https://www.jgoodies.com/freeware/jdiskreport/", None, []),
    # --- Surveillance des composants ---
    ("HWiNFO", "Composants", "TOUTES les températures, fréquences, tensions (lecture seule)",
     "https://www.hwinfo.com/", "REALiX.HWiNFO", [r"HWiNFO64\HWiNFO64.exe", r"HWiNFO\HWiNFO64.exe"]),
    ("MSI Afterburner", "Composants", "suivi en jeu ; ses réglages d'overclocking = prudence",
     "https://www.msi.com/Landing/afterburner/graphics-cards", "Guru3D.Afterburner",
     [r"MSI Afterburner\MSIAfterburner.exe"]),
    ("AMD Ryzen Master", "Composants", "outil officiel AMD (processeurs Ryzen uniquement)",
     "https://www.amd.com/en/products/software/ryzen-master.html", None,
     [r"AMD\RyzenMaster\bin\AMD Ryzen Master.exe"]),
    ("Intel XTU", "Composants", "outil officiel Intel (processeurs Intel uniquement)",
     "https://www.intel.com/content/www/us/en/download/17881/intel-extreme-tuning-utility-intel-xtu.html",
     None, [r"Intel\Intel(R) Extreme Tuning Utility\Client\XtuUiLauncher.exe"]),
    # --- Santé du disque et de la mémoire ---
    ("CrystalDiskInfo", "Santé matériel", "état de santé du disque/SSD (bleu = OK, rouge = danger)",
     "https://crystalmark.info/en/software/crystaldiskinfo/", "CrystalDewWorld.CrystalDiskInfo",
     [r"CrystalDiskInfo\DiskInfo64.exe", r"CrystalDiskInfo\DiskInfo32.exe"]),
    ("Diagnostic mémoire Windows", "Santé matériel", "test de la RAM intégré à Windows (redémarre le PC)",
     "builtin:mdsched", None, []),
    ("MemTest86", "Santé matériel", "test de RAM approfondi sur clé USB",
     "https://www.memtest86.com/", None, []),
    ("MemTest64", "Santé matériel", "test de RAM sous Windows (TechPowerUp)",
     "https://www.techpowerup.com/download/memtest64/", None, []),
    # --- Système (Microsoft Sysinternals) ---
    ("Autoruns", "Système", "TOUT ce qui démarre avec Windows (Microsoft)",
     "https://learn.microsoft.com/sysinternals/downloads/autoruns", "Microsoft.Sysinternals.Autoruns",
     ["@autoruns64", "@autoruns"]),
    ("Process Explorer", "Système", "gestionnaire des tâches avancé (Microsoft)",
     "https://learn.microsoft.com/sysinternals/downloads/process-explorer",
     "Microsoft.Sysinternals.ProcessExplorer", ["@procexp64", "@procexp"]),
    ("Suite Sysinternals", "Système", "tous les outils Sysinternals d'un coup (Microsoft)",
     "https://learn.microsoft.com/sysinternals/downloads/sysinternals-suite", None, []),
    ("HiBit Startup Manager", "Système", "gestionnaire de démarrage simple", _recherche("HiBit Startup Manager"),
     None, []),
    ("Autorun Organizer", "Système", "gestionnaire de démarrage simple",
     "https://www.chemtable.com/autorun-organizer.htm", None, []),
    # --- Sécurité ---
    ("AdwCleaner", "Sécurité", "retire les logiciels indésirables (Malwarebytes)",
     "https://www.malwarebytes.com/adwcleaner", None, []),
]

A_EVITER = [
    ("CCleaner", "En 2017, une version piratée a infecté ~2,27 millions de PC. Les versions officielles "
                 "suivantes sont saines, mais Windows fait déjà l'essentiel. Si tu l'utilises : site officiel."),
    ("Nettoyeurs de registre", "Gain quasi nul, risque de casser Windows."),
    ("Optimiseurs « tout-en-un » miracles", "Promettent beaucoup, installent souvent des logiciels en plus."),
    ("Débridage de carte graphique", "Risque de griller la carte et perte de garantie."),
]


def _trouver_exe(chemins):
    """Chemin de l'exécutable s'il est installé, sinon None."""
    for c in chemins:
        if c.startswith("@"):
            p = shutil.which(c[1:])
            if p:
                return p
            continue
        for base in (os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)"),
                     os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs")):
            if base and os.path.isfile(os.path.join(base, c)):
                return os.path.join(base, c)
    return None


def _winget_ok():
    return bool(WINDOWS and shutil.which("winget"))


def _ouvrir_site(url):
    import webbrowser
    try:
        webbrowser.open(url)
        _ecrire("  " + C_OK + "Site ouvert dans ton navigateur ✓")
    except Exception as e:
        _ecrire("  " + C_DANGER + f"Impossible d'ouvrir le navigateur : {e}")
        _ecrire("  " + C_TEXTE + url)


def _fiche_outil(outil):
    nom, cat, desc, url, wid, chemins = outil
    while True:
        _entete(f"OUTIL · {nom}")
        _ecrire(f"  {C_DISCRET}Catégorie : {C_TEXTE}{cat}")
        _ecrire(f"  {C_DISCRET}À quoi ça sert : {C_TEXTE}{desc}")
        integre = url.startswith("builtin:")
        exe = None if integre else _trouver_exe(chemins)
        if integre:
            _ecrire(f"  {C_DISCRET}État : {C_OK}intégré à Windows")
        elif exe:
            _ecrire(f"  {C_DISCRET}État : {C_OK}installé ✓  {C_DISCRET}({exe})")
        else:
            _ecrire(f"  {C_DISCRET}État : {C_TEXTE}pas installé (ou installé ailleurs)")
        if not integre:
            _ecrire(f"  {C_DISCRET}Site : {C_TEXTE}{url}")
        _ecrire()
        choix = []
        if integre or exe:
            choix.append(("L", "Lancer"))
        if wid and not exe:
            choix.append(("I", "Installer avec winget (installeur officiel de Windows)"))
        if not integre:
            choix.append(("S", "Ouvrir le site officiel"))
        choix.append(("0", "Retour"))
        for k, lib in choix:
            _ecrire(f"   {C_NUM}{ui.GRAS}[{k}]{ui.BASE} {C_TEXTE}{lib}")
        c = _demander("Ton choix").lower()
        if c in ("0", "", "q"):
            return
        if c == "s" and not integre:
            _ouvrir_site(url)
            _pause()
        elif c == "l" and integre:
            if _windows_seulement():
                continue
            _ecrire("  " + C_ALERTE + "Windows va proposer de REDÉMARRER pour tester la mémoire.")
            if _confirmer("Ouvrir le diagnostic de mémoire Windows ?"):
                try:
                    subprocess.Popen(["mdsched.exe"])
                    _ecrire("  " + C_OK + "Ouvert ✓")
                except Exception as e:
                    _ecrire("  " + C_DANGER + f"Impossible : {e}")
                _pause()
        elif c == "l" and exe:
            try:
                os.startfile(exe)
                _ecrire("  " + C_OK + f"{nom} lancé ✓")
            except Exception as e:
                _ecrire("  " + C_DANGER + f"Impossible de le lancer : {e}")
            _pause()
        elif c == "i" and wid and not exe:
            if not _winget_ok():
                _ecrire("  " + C_ALERTE + "winget n'est pas disponible ici. Installe-le depuis le site officiel ([S]).")
                _pause()
                continue
            _ecrire("  " + C_TEXTE + f"Commande : {C_NUM}winget install --id {wid} --exact")
            if _confirmer(f"Installer {nom} ?"):
                _ecrire("  " + C_DISCRET + "Installation… (Windows peut demander une autorisation)")
                try:
                    r = subprocess.run(["winget", "install", "--id", wid, "--exact",
                                        "--accept-package-agreements", "--accept-source-agreements"])
                    _ecrire("  " + (C_OK + "Installé ✓" if r.returncode == 0
                                    else C_ALERTE + f"winget a renvoyé le code {r.returncode}."))
                except Exception as e:
                    _ecrire("  " + C_DANGER + f"Échec : {e}")
                _pause()


_CATEGORIES = [("Nettoyage", "fichiers inutiles"),
               ("Espace disque", "voir ce qui prend la place"),
               ("Composants", "températures, fréquences"),
               ("Santé matériel", "état du disque et de la mémoire"),
               ("Système", "démarrage, processus"),
               ("Sécurité", "logiciels indésirables")]


def _etat_outil(outil):
    url, chemins = outil[3], outil[5]
    if url.startswith("builtin:"):
        return C_OK + "intégré"
    if WINDOWS and _trouver_exe(chemins):
        return C_OK + "installé ✓"
    return ""


def _liste_categorie(cat):
    while True:
        _entete(f"OUTILS · {cat.upper()}")
        dans = [o for o in OUTILS if o[1] == cat]
        larg_desc = max(_largeur() - 46, 20)
        for i, o in enumerate(dans, 1):
            _ecrire(f"   {C_NUM}{ui.GRAS}{i:>2}{ui.BASE}  {C_TEXTE}{o[0]:<26}{C_DISCRET}{o[2][:larg_desc]}")
            etat = _etat_outil(o)
            if etat:
                _ecrire(f"       {etat}")
        _ecrire()
        c = _demander("Numéro de l'outil · 0 retour")
        if c in ("0", "", "q"):
            return
        if c.isdigit() and 1 <= int(c) <= len(dans):
            _fiche_outil(dans[int(c) - 1])


def _ecran_a_eviter():
    import textwrap
    _entete("À ÉVITER · et pourquoi")
    larg = max(_largeur() - 8, 30)
    for nom, pourquoi in A_EVITER:
        _ecrire(f"  {C_DANGER}{ui.GRAS}✗ {nom}")
        for l in textwrap.wrap(pourquoi, larg):
            _ecrire(f"    {C_TEXTE}{l}")
        _ecrire()
    _pause()


def outils_recommandes():
    if not WINDOWS:
        return _outils_linux()
    while True:
        _entete("OUTILS RECOMMANDÉS · gratuits et légaux")
        items = []
        for i, (cat, desc) in enumerate(_CATEGORIES, 1):
            n = sum(1 for o in OUTILS if o[1] == cat)
            items.append((str(i), f"{cat} ({n})", desc))
        items.append(("7", "À éviter", "et pourquoi"))
        items.append(("0", "Retour", ""))
        _menu_items(items)
        _ecrire(_centrer(C_DISCRET + "Rien n'est installé sans ta confirmation.", 40))
        c = _demander("Ton choix")
        if c in ("0", "", "q"):
            return
        if c.isdigit() and 1 <= int(c) <= len(_CATEGORIES):
            _liste_categorie(_CATEGORIES[int(c) - 1][0])
        elif c == "7":
            _ecran_a_eviter()


# =====================================================================
#  9. NETWORK & OSINT : le multitool PowerShell fsociety.ps1 (made by CLM)
# =====================================================================

_DOSSIER = chemins.ressource(os.path.dirname(os.path.abspath(__file__)))   # .ps1, optimiseur, site
C_FSOC = ui._txt(235, 20, 45)                    # le rouge de fsociety
_fsoc_intro_vue = False                          # l'intro (pluie + « made by CLM ») : 1re fois seulement


def _chemin_fsociety():
    """fsociety.ps1 : dans le dossier « fsociety » livré à côté (il ne se lance que
    depuis ce menu, donc avec la licence)."""
    d = marque.M["dossier"]
    candidats = [os.path.join(_DOSSIER, d, d + ".ps1"), os.path.join(_DOSSIER, "fsociety", "fsociety.ps1")]
    return next((c for c in candidats if os.path.isfile(c)), None)


def _apres_fsociety():
    """Remet la console dans l'état du menu : couleurs, curseur, titre de la
    fenêtre, et on jette les touches restées dans le tampon."""
    if WINDOWS:
        os.system("")                            # mode ANSI réactivé (au cas où)
    ui._ecrire(ui.RESET + "\x1b[?25h\x1b]0;" + marque.M["titre_fenetre"] + "\x07")
    try:
        import msvcrt
        while msvcrt.kbhit():
            msvcrt.getwch()
    except Exception:
        pass


def reseau_osint():
    """Lance le multitool PowerShell DANS la même fenêtre. « 00 » → retour ici."""
    global _fsoc_intro_vue
    if not WINDOWS:
        return _reseau_linux()
    _entete("NETWORK & OSINT · 34 outils · made by CLM")
    if _windows_seulement():
        return
    script = _chemin_fsociety()
    ps = shutil.which("pwsh") or shutil.which("powershell")
    if not script or not ps:
        if not script:
            _ecrire("  " + C_DANGER + marque.M["dossier"] + ".ps1 introuvable : le dossier « " + marque.M["dossier"]
                    + " » doit être à côté de " + _SCRIPT + ".")
        else:
            _ecrire("  " + C_DANGER + "PowerShell introuvable sur ce PC.")
        _pause()
        return
    # petite transition, puis fsociety prend la main sur la fenêtre
    ui._ecrire(ui.RESET + "\x1b[2J\x1b[H")
    msg = "hello, friend."
    ui._ecrire("\n" * (ui._dim()[1] // 2) + " " * max((ui.largeur() - len(msg)) // 2, 0) + C_FSOC)
    for ch in msg:
        ui._ecrire(ch)
        time.sleep(0.025)
    time.sleep(0.35)
    ui._ecrire(ui.RESET + "\x1b[2J\x1b[H")
    # -NoFullscreen : la fenêtre reste comme elle est (F11 marche toujours dans fsociety)
    args = [ps, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", script, "-NoFullscreen",
            "-Palette", THEME]
    if _fsoc_intro_vue:
        args.append("-SkipIntro")
    try:
        _executer_sous_licence(args)
    except KeyboardInterrupt:
        pass
    finally:
        _fsoc_intro_vue = True
        _apres_fsociety()


def _executer_sous_licence(args):
    """Comme subprocess.call, mais si la licence est coupée pendant que le programme tourne
    (supprimée / bloquée par l'admin, pass terminé, compteur hors ligne à zéro), on l'arrête.
    (Le multitool n'écrit que des fichiers NEUFS : l'arrêter ne casse rien.)"""
    p = subprocess.Popen(args)
    try:
        while True:
            try:
                return p.wait(timeout=1)
            except subprocess.TimeoutExpired:
                if licence.ETAT["bloquee"]:
                    p.terminate()
                    try:
                        p.wait(timeout=3)
                    except subprocess.TimeoutExpired:
                        p.kill()
                    return None
    except BaseException:
        p.kill()
        raise


def _menu_items(items):
    """Un cadre arrondi centré : numéro · titre · description (coupée si trop longue).
    Un 4e élément facultatif donne la couleur du titre."""
    larg = min(70, _largeur() - 4)
    dedans = larg - 2
    _ecrire(_centrer(C_CADRE + "╭" + "─" * dedans + "╮", larg))
    for num, titre, desc, *coul in items:
        tete = f"  {num:>2}  "
        titre = titre[:30].ljust(31)
        reste = max(dedans - len(tete) - len(titre), 0)
        desc = desc[:reste].ljust(reste)
        ligne = (C_CADRE + "│" + C_NUM + ui.GRAS + tete + ui.BASE + (coul[0] if coul else C_TEXTE)
                 + titre + ui.BASE + C_DISCRET + desc + C_CADRE + "│")
        _ecrire(_centrer(ligne, larg))
    _ecrire(_centrer(C_CADRE + "╰" + "─" * dedans + "╯", larg))


# =====================================================================
#  11. OPTIMISEUR (mode jeu) : optimiseur/optimiseur.bat + fermer.ps1
# =====================================================================

_DOSSIER_OPT = os.path.join(_DOSSIER, "optimiseur")


def _powershell_ici(script, *args):
    """Lance un script PowerShell DANS cette fenêtre (il peut poser ses questions)."""
    ps = shutil.which("pwsh") or shutil.which("powershell")
    if not ps:
        _ecrire("  " + C_DANGER + "PowerShell introuvable sur ce PC.")
        return
    _ecrire()
    try:
        subprocess.call([ps, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", script, *args])
    except KeyboardInterrupt:
        pass
    finally:
        _apres_fsociety()


def _admin(action):
    """Ouvre optimiseur.bat EN ADMINISTRATEUR (fenêtre à part) : Windows affiche sa
    demande d'autorisation habituelle, c'est toi qui acceptes ou non."""
    bat = os.path.join(_DOSSIER_OPT, "optimiseur.bat").replace("'", "''")
    ps = shutil.which("powershell") or shutil.which("pwsh")
    if not ps:
        _ecrire("  " + C_DANGER + "PowerShell introuvable sur ce PC.")
        return
    r = subprocess.run([ps, "-NoProfile", "-Command",
                        f"Start-Process -FilePath '{bat}' -ArgumentList '{action}' -Verb RunAs -ErrorAction Stop"],
                       capture_output=True, text=True)
    if r.returncode == 0:
        _ecrire("  " + C_OK + "La fenêtre administrateur s'est ouverte : suis les étapes dedans.")
    else:
        _ecrire("  " + C_ALERTE + "Annulé (autorisation refusée, ou fenêtre administrateur impossible).")


def optimiseur():
    """Le mode jeu : voir / fermer les applis (ici), services optionnels (en admin)."""
    if not WINDOWS:
        return _optimiseur_linux()
    while True:
        _entete("OPTIMISEUR · mode jeu")
        _menu_items([("1", "Voir ce qui tourne", "rien n'est fermé"),
                     ("2", "Fermer les applications", "avec confirmation"),
                     ("3", "Désactiver les services", "admin · sauvegarde avant"),
                     ("4", "Tout faire (2 + 3)", "admin"),
                     ("5", "Restaurer les services", "admin · comme avant"),
                     ("0", "Retour", "")])
        _ecrire(_centrer(C_DISCRET + "Services : DiagTrack (télémétrie) · SysMain (préchargement) · Fax · MapsBroker", 82))
        _ecrire(_centrer(C_ALERTE + "XblGameSave = sauvegardes cloud Xbox/Game Pass : garde-le si tu y joues.", 72))
        c = _demander("Ton choix")
        if c in ("0", "", "q"):
            return
        if c not in ("1", "2", "3", "4", "5"):
            continue
        if not WINDOWS:
            _windows_seulement()
            continue
        if not os.path.isfile(os.path.join(_DOSSIER_OPT, "fermer.ps1")):
            _ecrire("  " + C_DANGER + "Le dossier « optimiseur » doit être à côté de " + _SCRIPT + ".")
            _pause()
            continue
        if c == "1":
            _powershell_ici(os.path.join(_DOSSIER_OPT, "fermer.ps1"), "-Mode", "liste")
        elif c == "2":
            _ecrire("  " + C_ALERTE + "Enregistre ton travail avant : les fenêtres vont se fermer (après confirmation).")
            _powershell_ici(os.path.join(_DOSSIER_OPT, "fermer.ps1"))
        else:
            _admin({"3": "services", "4": "tout", "5": "restaurer"}[c])
        _pause()


# =====================================================================
#  12. SITE : la vitrine 3D, livrée dans le dossier site/ (marche hors ligne)
# =====================================================================

def ouvrir_site():
    """Ouvre site/index.html dans le navigateur par défaut (la 3D est incluse :
    three.min.js est dans le même dossier, pas besoin d'Internet)."""
    _entete("SITE " + NOM.upper() + " · la vitrine 3D")
    page = os.path.join(_DOSSIER, "site", "index.html")
    if not os.path.isfile(page):
        _ecrire("  " + C_DANGER + "Le dossier « site » doit être à côté de " + _SCRIPT + ".")
        _pause()
        return
    try:
        if WINDOWS:
            os.startfile(page)
        else:
            import webbrowser
            webbrowser.open("file://" + page)
        _ecrire("  " + C_OK + "Le site s'ouvre dans ton navigateur.")
        _ecrire("  " + C_DISCRET + "L'œil suit ta souris ; clique pour que sa pupille se contracte.")
    except Exception as e:
        _ecrire("  " + C_DANGER + f"Impossible d'ouvrir le navigateur : {e}")
        _ecrire("  " + C_DISCRET + "Ouvre ce fichier à la main : " + page)
    _pause()


def choisir_theme():
    """Les 5 thèmes, chacun écrit dans sa propre couleur. Le choix recolore tout de
    suite le menu, et le multitool Network & OSINT le prendra à son prochain lancement."""
    global STYLE_LOGO, STYLE_OEIL
    while True:
        _entete("THÈME")
        items = []
        for i, nom in enumerate(ORDRE_THEMES, 1):
            th = THEMES[nom]
            marque = "● " if nom == THEME else "  "
            items.append((str(i), marque + th["nom"], th["desc"], ui._txt(*th["accent"]) + ui.GRAS))
        base = len(ORDRE_THEMES)
        for j, (cle, nom_s, desc_s) in enumerate(STYLES_LOGO, 1):
            marque = "● " if cle == STYLE_LOGO else "  "
            items.append((str(base + j), marque + "Logo : " + nom_s, desc_s, C_TEXTE))
        base_o = base + len(STYLES_LOGO)
        for j, (cle, nom_s, desc_s) in enumerate(STYLES_OEIL, 1):
            marque = "● " if cle == STYLE_OEIL else "  "
            items.append((str(base_o + j), marque + "Œil : " + nom_s, desc_s, C_TEXTE))
        items.append(("0", "Retour", ""))
        _menu_items(items)
        if ui._dim()[1] >= 24:
            _ecrire(_centrer(C_DISCRET + "Le même thème s'applique à Network & OSINT (menu 9).", 52))
        c = _demander("Ton choix")
        if c in ("0", "", "q"):
            return
        if c.isdigit() and 1 <= int(c) <= len(ORDRE_THEMES):
            nom = ORDRE_THEMES[int(c) - 1]
            appliquer_theme(nom)
            _sauver_theme(nom)
        elif c.isdigit() and base < int(c) <= base + len(STYLES_LOGO):
            STYLE_LOGO = STYLES_LOGO[int(c) - base - 1][0]
            _sauver_style_logo(STYLE_LOGO)
        elif c.isdigit() and base_o < int(c) <= base_o + len(STYLES_OEIL):
            STYLE_OEIL = STYLES_OEIL[int(c) - base_o - 1][0]
            _sauver_style_oeil(STYLE_OEIL)
            ui.OEIL["rendu"] = _rendu_terminal(STYLE_OEIL)   # (visible au prochain lancement)


# Le menu : (numéro, titre, description, description courte pour 2 colonnes)
_ENTREES = [
    ("1", "Diagnostic", "ce qui prend de la place", "ce qui prend la place"),
    ("2", "Nettoyage", "temporaires, corbeille, Windows" if WINDOWS else "cache, corbeille, apt, journaux",
     "temporaires, corbeille" if WINDOWS else "cache, corbeille, apt"),
    ("3", "Booster une application", "priorité pour un jeu", "priorité pour un jeu"),
    ("4", "État du matériel", "processeur, mémoire, GPU", "CPU, mémoire, GPU"),
    ("5", "Mode performances", "plan d'alimentation" if WINDOWS else "gouverneur du CPU",
     "plan d'alimentation" if WINDOWS else "gouverneur CPU"),
    ("6", "Programmes au démarrage", "démarrer Windows plus vite" if WINDOWS else "démarrer la session plus vite",
     "Windows plus rapide" if WINDOWS else "session plus rapide"),
    ("7", "Coffre", "chiffrer tes fichiers", "chiffrer tes fichiers"),
    ("8", "Outils recommandés", "meilleurs logiciels gratuits", "logiciels gratuits"),
    ("9", "Network & OSINT" if WINDOWS else "Network", "34 outils · made by CLM" if WINDOWS else "ping, DNS, scan, whois…",
     "34 outils · by CLM" if WINDOWS else "ping, DNS, scan…"),
    ("10", "Thème", "couleurs, logo et œil", "couleurs, logo, œil"),
    ("11", "Optimiseur (mode jeu)", "fermer les applis, services" if WINDOWS else "perfs CPU, fermer des applis",
     "applis + services" if WINDOWS else "perfs + applis"),
    ("12", "Site " + NOM, "la vitrine 3D dans ton navigateur", "vitrine 3D"),
    ("0", "Quitter", "", ""),
]


# =====================================================================
#  ACTIONS LINUX (Debian / Ubuntu / Kali) — équivalents des menus Windows
# =====================================================================

def _rendu_reseau(items):
    """Affiche, aux couleurs du thème, les éléments renvoyés par reseau.py."""
    for it in items:
        k = it[0]
        if k == "sep":
            _ecrire()
            _ecrire("  " + C_TITRE + ui.GRAS + it[1])
        elif k == "kv":
            _ecrire(f"  {C_DISCRET}{it[1][:18]:<18}{C_TEXTE}{it[2]}")
        elif k == "ok":
            _ecrire("  " + C_OK + "✔ " + it[1])
        elif k == "bad":
            _ecrire(f"  {C_DANGER}{it[1]} : {it[2]}")
        elif k == "note" and it[1]:
            _ecrire("  " + C_DISCRET + it[1])


def _mes_ips():
    ips = {"127.0.0.1", "localhost", "::1"}
    mine = reseau._mon_ip_local()
    if mine:
        ips.add(mine)
    try:
        ips.add(socket.gethostname())
    except OSError:
        pass
    return ips


def _reseau_linux():
    while True:
        _entete("NETWORK · outils réseau (sources publiques / ta machine)")
        _menu_items([("1", "Ping", "l'hôte répond-il ?"),
                     ("2", "DNS", "A, AAAA, MX, NS, TXT…"),
                     ("3", "Reverse DNS", "IP → nom"),
                     ("4", "Scan de ports", "ta machine ou autorisée"),
                     ("5", "Scan du réseau local", "appareils connectés"),
                     ("6", "Whois", "âge et registrar d'un domaine"),
                     ("7", "Géolocalisation IP", "pays, ville, FAI"),
                     ("8", "En-têtes HTTP", "serveur, techno d'un site"),
                     ("9", "Fabricant (MAC)", "marque d'une carte réseau"),
                     ("10", "Certificat SSL", "validité d'un site HTTPS"),
                     ("11", "Mot de passe fuité ?", "anonyme, ne quitte pas le PC"),
                     ("0", "Retour", "")])
        c = _demander("Ton choix").lower()
        if c in ("0", "", "q"):
            return
        items = None
        if c == "1":
            items = reseau.ping(_demander("Hôte à pinger (ex : 1.1.1.1)"))
        elif c == "2":
            items = reseau.dns_lookup(_demander("Domaine (ex : exemple.com)"))
        elif c == "3":
            items = reseau.reverse_dns(_demander("Adresse IP"))
        elif c == "4":
            cible = _demander("Machine à scanner (IP/nom)")
            if not cible:
                continue
            hp = reseau._hote_propre(cible)
            ip = hp if reseau._est_ip(hp) else reseau._resoudre(hp)
            propre = hp in _mes_ips() or ip in _mes_ips() or (ip and ip.startswith("127."))
            if not propre and not _confirmer("Scanner une machine qui n'est pas la tienne demande "
                                             "son AUTORISATION. Tu l'as ?"):
                continue
            _entete("NETWORK · scan en cours…")
            items = reseau.scan_ports(cible)
        elif c == "5":
            _entete("NETWORK · scan du réseau local…")
            items = reseau.scan_reseau_local()
        elif c == "6":
            items = reseau.whois_domaine(_demander("Domaine"))
        elif c == "7":
            items = reseau.geo_ip(_demander("IP ou domaine"))
        elif c == "8":
            items = reseau.entetes_http(_demander("URL / domaine"))
        elif c == "9":
            items = reseau.vendor_mac(_demander("Adresse MAC (AA:BB:CC:DD:EE:FF)"))
        elif c == "10":
            items = reseau.info_ssl(_demander("Domaine (ex : exemple.com)"))
        elif c == "11":
            _ecrire("  " + C_DISCRET + "Il n'est PAS envoyé : on ne transmet qu'un bout de son empreinte.")
            items = reseau.fuite_mot_de_passe(_demander("Mot de passe à tester"))
        else:
            continue
        if items is not None:
            _rendu_reseau(items)
            _ecrire()
            _pause()


def _nettoyage_linux():
    while True:
        _entete("NETTOYAGE · Linux")
        cibles = systeme.cibles_nettoyage()
        total = sum(c["taille"] for c in cibles)
        items = []
        for i, c in enumerate(cibles, 1):
            items.append((str(i), c["label"], f"{systeme.fmt(c['taille'])} · {c['aide']}"))
        items.append(("t", "Tout nettoyer", f"les {len(cibles)} ci-dessus"))
        items.append(("0", "Retour", ""))
        _menu_items(items)
        _ecrire("  " + C_DISCRET + f"Total nettoyable estimé : {C_TEXTE}{systeme.fmt(total)}")
        c = _demander("Numéro, « t » pour tout, 0 retour").lower()
        if c in ("0", "", "q"):
            return
        if c == "t":
            choix = cibles
        elif c.isdigit() and 1 <= int(c) <= len(cibles):
            choix = [cibles[int(c) - 1]]
        else:
            continue
        noms = ", ".join(x["label"] for x in choix)
        if not _confirmer(f"Nettoyer : {noms} ?"):
            continue
        for x in choix:
            ok, msg = systeme.nettoyer(x["cle"])
            coul = C_OK if ok else C_ALERTE
            _ecrire(f"  {coul}{'✔' if ok else '•'} {x['label']} : {msg}")
        _pause()


def _demarrage_linux():
    while True:
        entrees = systeme.demarrage_liste()
        _entete("PROGRAMMES AU DÉMARRAGE · Linux")
        if not entrees:
            _ecrire("  " + C_DISCRET + "Aucune appli au démarrage détectée (~/.config/autostart vide,")
            _ecrire("  " + C_DISCRET + "ou pas de session graphique sur cette machine).")
            _pause()
            return
        _ecrire(f"  {C_DISCRET}{'#':>3}  {'état':<7}{'nom':<34}où")
        for i, e in enumerate(entrees, 1):
            etat = (C_OK + "actif ") if e["actif"] else (C_DISCRET + "coupé ")
            verrou = "" if e["modifiable"] else C_DISCRET + " [système]"
            _ecrire(f"  {C_NUM}{i:>3}  {etat}{ui.BASE}{C_TEXTE}{e['nom'][:32]:<34}{C_DISCRET}{e['ou']}{verrou}")
        _ecrire()
        _ecrire("  " + C_DISCRET + "Les entrées « toi » se coupent/réactivent ici (réversible). Système = lecture seule.")
        c = _demander("Numéro à couper/réactiver, 0 retour")
        if c in ("0", "", "q"):
            return
        if not c.isdigit() or not 1 <= int(c) <= len(entrees):
            continue
        e = entrees[int(c) - 1]
        if not e["modifiable"]:
            _ecrire("  " + C_ALERTE + "Entrée système : non modifiable ici.")
            _pause()
            continue
        verbe = "couper" if e["actif"] else "réactiver"
        if _confirmer(f"{verbe.capitalize()} « {e['nom']} » au démarrage ?"):
            ok, msg = systeme.basculer_demarrage(e)
            _ecrire("  " + (C_OK + "✔ " + e["nom"] + " " + msg if ok else C_DANGER + "Échec : " + msg))
            _pause()


def demarrage():
    if WINDOWS:
        return opt.ecran_demarrage()
    return _demarrage_linux()


def _booster_linux():
    while True:
        _entete("BOOSTER UNE APPLICATION · priorité CPU / E-S")
        _ecrire("  " + C_TEXTE + "Donne plus de priorité à un programme (ton jeu) sur les autres.")
        _ecrire("  " + C_DISCRET + "Ça ne crée pas de puissance : ça la répartit. Réversible (remets en normal).")
        _ecrire()
        liste = systeme.processus(15)
        if not liste:
            _ecrire("  " + C_DANGER + "Impossible de lire la liste des processus.")
            _pause()
            return
        _ecrire(f"  {C_DISCRET}{'#':>3}  {'Programme':<28}{'Mémoire':>10}{'%CPU':>8}{'nice':>6}")
        for i, (nom, pid, mo, cpu, ni) in enumerate(liste, 1):
            _ecrire(f"  {C_NUM}{i:>3}  {C_TEXTE}{nom[:27]:<28}{mo:>7} Mo{cpu:>8}{C_DISCRET}{ni:>6}")
        _ecrire()
        c = _demander("Numéro à booster · N + numéro = remettre normal · 0 retour").lower()
        if c in ("0", "", "q"):
            return
        normal = c.startswith("n")
        num = c[1:].strip() if normal else c
        if not num.isdigit() or not 1 <= int(num) <= len(liste):
            continue
        nom, pid = liste[int(num) - 1][:2]
        if not normal and not _confirmer(f"Priorité HAUTE à « {nom} » ?"):
            continue
        ok, msg = systeme.booster(pid, not normal)
        _ecrire("  " + (C_OK + f"« {nom} » → {msg} ✔" if ok else C_ALERTE + msg))
        _pause()


def _performances_linux():
    while True:
        _entete("MODE PERFORMANCES · gouverneur du CPU")
        actuel = systeme.gouverneur_actuel()
        dispo = systeme.gouverneurs_dispo()
        if not actuel:
            _ecrire("  " + C_ALERTE + "Le réglage du gouverneur n'est pas disponible sur cette machine")
            _ecrire("  " + C_DISCRET + "(fréquent dans une machine virtuelle). Rien à régler ici.")
            _pause()
            return
        _ecrire("  " + C_DISCRET + "Gouverneur actuel : " + C_TEXTE + actuel)
        _ecrire("  " + C_DISCRET + "Disponibles : " + C_TEXTE + ", ".join(dispo))
        _ecrire()
        choix = [("performance", "Performances max", "pour jouer, sur secteur"),
                 ("ondemand", "Automatique", "monte en charge au besoin"),
                 ("schedutil", "Automatique (moderne)", "selon le planificateur"),
                 ("powersave", "Économie", "sur batterie")]
        items, mapping, n = [], {}, 0
        for gov, label, desc in choix:
            if gov in dispo:
                n += 1
                mapping[str(n)] = gov
                items.append((str(n), label, desc))
        items.append(("0", "Retour", ""))
        _menu_items(items)
        c = _demander("Ton choix")
        if c in ("0", "", "q"):
            return
        gov = mapping.get(c)
        if gov and _confirmer(f"Passer en « {gov} » ?"):
            ok, msg = systeme.set_gouverneur(gov)
            _ecrire("  " + (C_OK + "✔ " + msg if ok else C_ALERTE + msg))
            _pause()


def _optimiseur_linux():
    while True:
        _entete("OPTIMISEUR · mode jeu (Linux)")
        _menu_items([("1", "Voir ce qui tourne", "rien n'est fermé"),
                     ("2", "Performances CPU max", "gouverneur performance"),
                     ("3", "Fermer une application", "avec confirmation"),
                     ("0", "Retour", "")])
        c = _demander("Ton choix")
        if c in ("0", "", "q"):
            return
        if c == "1":
            _ecrire()
            for i, (nom, pid, mo, cpu, ni) in enumerate(systeme.processus(15), 1):
                _ecrire(f"  {C_NUM}{i:>3}  {C_TEXTE}{nom[:27]:<28}{C_DISCRET}{mo} Mo · {cpu}% CPU")
            _ecrire()
            _pause()
        elif c == "2":
            if "performance" in systeme.gouverneurs_dispo():
                if _confirmer("Passer le CPU en performances max ?"):
                    ok, msg = systeme.set_gouverneur("performance")
                    _ecrire("  " + (C_OK + "✔ " + msg if ok else C_ALERTE + msg))
                    _pause()
            else:
                _ecrire("  " + C_ALERTE + "Gouverneur « performance » indisponible sur cette machine.")
                _pause()
        elif c == "3":
            liste = systeme.processus(15)
            _ecrire()
            for i, (nom, pid, mo, cpu, ni) in enumerate(liste, 1):
                _ecrire(f"  {C_NUM}{i:>3}  {C_TEXTE}{nom[:27]:<28}{C_DISCRET}{mo} Mo")
            n = _demander("Numéro à fermer · 0 retour")
            if n.isdigit() and 1 <= int(n) <= len(liste):
                nom, pid = liste[int(n) - 1][:2]
                if _confirmer(f"Fermer « {nom} » (pid {pid}) ? Enregistre ton travail avant."):
                    try:
                        os.kill(pid, 15)
                        _ecrire("  " + C_OK + f"Signal de fermeture envoyé à « {nom} ».")
                    except OSError as e:
                        _ecrire("  " + C_DANGER + f"Impossible : {e}")
                    _pause()


OUTILS_LINUX = [
    ("BleachBit", "Nettoyage", "nettoyeur libre, montre ce qu'il va supprimer avant", "bleachbit"),
    ("ncdu", "Espace disque", "carte de ce qui prend la place, dans le terminal", "ncdu"),
    ("Baobab", "Espace disque", "analyseur d'utilisation du disque (graphique)", "baobab"),
    ("htop", "Système", "moniteur de processus interactif", "htop"),
    ("btop", "Système", "moniteur système moderne et coloré", "btop"),
    ("GParted", "Disque", "éditeur de partitions (graphique)", "gparted"),
    ("Timeshift", "Sauvegarde", "instantanés du système pour revenir en arrière", "timeshift"),
    ("GNOME Disks", "Disque", "gérer les disques et voir leur santé (SMART)", "gnome-disk-utility"),
    ("Stacer", "Optimisation", "nettoyage + monitoring tout-en-un", "stacer"),
    ("preload", "Optimisation", "précharge les applis souvent lancées", "preload"),
]


def _outils_linux():
    while True:
        _entete("OUTILS RECOMMANDÉS · Linux (libres / gratuits)")
        for i, (nom, cat, desc, pkg) in enumerate(OUTILS_LINUX, 1):
            installe = shutil.which(pkg) or shutil.which(pkg.split("-")[0])
            etat = (C_OK + "installé") if installe else (C_DISCRET + "à installer")
            _ecrire(f"  {C_NUM}{i:>3}  {C_TEXTE}{nom[:18]:<18}{C_DISCRET}{cat[:14]:<14}{etat}{ui.BASE}")
            _ecrire(f"       {C_DISCRET}{desc}")
        _ecrire()
        c = _demander("Numéro pour installer · 0 retour")
        if c in ("0", "", "q"):
            return
        if not c.isdigit() or not 1 <= int(c) <= len(OUTILS_LINUX):
            continue
        nom, cat, desc, pkg = OUTILS_LINUX[int(c) - 1]
        _ecrire()
        _ecrire(f"  {C_TITRE}{ui.GRAS}{nom}")
        _ecrire(f"  {C_TEXTE}{desc}")
        _ecrire(f"  {C_DISCRET}Commande : {C_TEXTE}sudo apt install {pkg}")
        if shutil.which(pkg):
            _ecrire("  " + C_OK + "Déjà installé ✔")
            _pause()
            continue
        if _confirmer(f"Installer {nom} maintenant ?"):
            if not systeme._sudo_dispo() and os.geteuid() != 0:
                _ecrire("  " + C_ALERTE + f"Lance toi-même :  sudo apt install {pkg}")
            else:
                _ecrire("  " + C_DISCRET + "Installation en cours… (ça peut prendre un moment)")
                code, _o, err = systeme._run(systeme._prefixe_root() + ["apt-get", "install", "-y", pkg],
                                             timeout=300)
                _ecrire("  " + (C_OK + f"✔ {nom} installé." if code == 0
                                else C_DANGER + "Échec : " + (err.strip()[:200] or "voir apt")))
            _pause()


def _actions():
    return {"1": diagnostic, "2": menu_nettoyage, "3": booster, "4": materiel,
            "5": performances, "6": demarrage, "7": lambda: coffre.menu({}),
            "8": outils_recommandes, "9": reseau_osint, "osint": reseau_osint,
            "10": choisir_theme, "theme": choisir_theme, "thème": choisir_theme,
            "11": optimiseur, "optimiseur": optimiseur,
            "12": ouvrir_site, "site": ouvrir_site}


def _lancer(c):
    """Exécute un choix du menu. Renvoie False pour quitter."""
    c = c.strip().lower()
    if c in ("0", "q", "exit", "quitter"):
        return False
    action = _actions().get(c)
    if action:
        try:
            action()
        except KeyboardInterrupt:
            pass
        except Exception as e:
            _ecrire("  " + C_DANGER + f"Erreur : {e}")
            _pause()
    return True


def _menu_statique():
    """Repli (pas de clavier « brut », sortie redirigée…) : le menu classique."""
    while True:
        _entete("", grand=True)
        _menu_items([(n, t, d) + ((C_FSOC + ui.GRAS,) if n == "9" else ()) for n, t, d, _ in _ENTREES])
        c = _demander("Ton choix")
        if licence_coupee():
            return
        if not _lancer(c):
            return


# ---------- Le menu ANIMÉ : gros logo vivant + menu, sur l'écran fixe ----------

_LOGOS = {}                                         # logos animés déjà préparés


def _logo_anime(tc):
    th = THEMES[THEME]
    cle = (tc, THEME, STYLE_LOGO)
    if cle not in _LOGOS:
        if STYLE_LOGO == "sang":
            _LOGOS[cle] = logo.FigletAnime(logo.SANG, th["accent"], th["fond"], col_f=logo.COL_F_SANG)
        else:
            _LOGOS[cle] = logo.LogoAnime(tc, th["accent"], C_OMBRE, th["fond"])
    return _LOGOS[cle]


def _cellules_logo(tc, t, entree, glitch):
    lg = _logo_anime(tc)
    if STYLE_LOGO == "sang":
        return lg.cellules(t, entree, glitch)
    if STYLE_LOGO == "dollar":
        return lg.cellules_car(t, entree, glitch)
    return lg.cellules(t, entree, glitch)


def _disposition(W, H):
    """Où tout se place : le logo le plus GROS possible, le menu sur 2 colonnes si
    la fenêtre est assez large (ça libère de la hauteur pour le logo)."""
    deux = W >= 72                                 # 2 colonnes (avec descriptions dès 112)
    boite = 2 + ((len(_ENTREES) + 1) // 2 if deux else len(_ENTREES))
    lignes_logo = H - 5 - boite                     # marge, signature, vide, boîte, vide, saisie
    pc = pr = 0
    if X4LT and pirate.disponible() and W >= 110 and lignes_logo >= 12:
        pc, pr = pirate.taille(min(W // 3, 90), lignes_logo)   # le pirate à gauche du logo
    place = W - 4 - (pc + 4 if pc else 0)
    if STYLE_LOGO == "sang":                       # police à taille fixe (62 × 10)
        ok = lignes_logo >= len(logo.SANG) and place >= len(logo.SANG[0])
        tc = len(logo.SANG[0]) if ok else 0
        h_logo = len(logo.SANG) if ok else 1
    else:
        cap = min(max(120, int(W * 0.72)), 210)    # le logo grandit avec l'écran (fini le « réduit » sur 27")
        tc = logo.taille(min(place, cap), lignes_logo, cap) if lignes_logo >= 4 else 0
        h_logo = logo._dims(tc)[2] if tc else 1
    haut_logo = max(h_logo, pr)
    total = 1 + haut_logo + 2 + boite + 2
    y0 = max((H - total) // 2, 0)                  # tout le bloc centré verticalement
    return {"deux": deux, "tc": tc, "y_logo": y0 + 1, "haut_logo": haut_logo, "h_logo": h_logo,
            "pirate": (pc, pr) if pc else None,
            "y_sig": y0 + 1 + haut_logo, "y_boite": y0 + 3 + haut_logo, "boite": boite,
            "y_saisie": min(y0 + 4 + haut_logo + boite, H - 1)}


def _poser(grille, y, x, texte, fg, bg=None):
    if not (0 <= y < len(grille)):
        return
    row = grille[y]
    for i, ch in enumerate(texte):
        if 0 <= x + i < len(row):
            row[x + i] = (ch, fg, bg)


def _boite_menu(grille, W, d, reveal=1.0):
    """Le cadre du menu (1 ou 2 colonnes). reveal < 1 : il se dessine ligne à ligne."""
    y0 = d["y_boite"]
    if d["deux"]:
        avec_desc = W >= 112
        colw = max(52, min((int(W * 0.60) - 7) // 2, 62)) if avec_desc else 29
        larg = 2 * colw + 7
        rangs = (len(_ENTREES) + 1) // 2
        gauche, droite = _ENTREES[:rangs], _ENTREES[rangs:]
        lignes = [(gauche[i] if i < len(gauche) else None, droite[i] if i < len(droite) else None)
                  for i in range(rangs)]
    else:
        larg = min(70, W - 4)
        lignes = [(e, None) for e in _ENTREES]
    x0 = max((W - larg) // 2, 0)
    n_vis = int(round((len(lignes) + 2) * reveal))
    if n_vis <= 0:
        return
    _poser(grille, y0, x0, "╭" + "─" * (larg - 2) + "╮", C_CADRE)

    def entree(x, e, w, courte):
        num, titre, desc, dcourte = e
        if courte is None:                           # 2 colonnes étroites : titres seuls
            desc = dcourte = ""
        tete = f"{num:>3}  "
        _poser(grille, y, x, tete, C_NUM + ui.GRAS)
        coul = (C_FSOC + ui.GRAS) if num == "9" else C_TEXTE
        _poser(grille, y, x + len(tete), titre[:23], coul)
        reste = w - len(tete) - 24
        _poser(grille, y, x + len(tete) + 24, (dcourte if courte else desc)[:max(reste, 0)], C_DISCRET)

    for i, (a, b) in enumerate(lignes):
        if i + 1 >= n_vis:
            break
        y = y0 + 1 + i
        _poser(grille, y, x0, "│", C_CADRE)
        _poser(grille, y, x0 + larg - 1, "│", C_CADRE)
        if d["deux"]:
            if a:
                entree(x0 + 2, a, colw, True if avec_desc else None)
            _poser(grille, y, x0 + 3 + colw, "│", C_CADRE)
            if b:
                entree(x0 + 5 + colw, b, colw, True if avec_desc else None)
        else:
            entree(x0 + 1, a, larg - 3, False)
    if n_vis >= len(lignes) + 2:
        bas = "╰" + "─" * (larg - 2) + "╯"
        if d["deux"]:
            bas = "╰" + "─" * (colw + 2) + "┴" + "─" * (larg - colw - 5) + "╯"
            _poser(grille, y0, x0 + 3 + colw, "┬", C_CADRE)
        _poser(grille, y0 + len(lignes) + 1, x0, bas, C_CADRE)


def _image_menu(W, H, d, t, entree, glitch, texte, message):
    grille = [[(" ", None, None) for _ in range(W)] for _ in range(H)]
    x0 = (W - d["tc"]) // 2
    y_l = d["y_logo"]
    if d.get("pirate"):                              # X4LT : le pirate à gauche, le logo à droite
        pc, pr = d["pirate"]
        xp = (W - (pc + 4 + d["tc"])) // 2
        x0 = xp + pc + 4
        y_l = d["y_logo"] + (d["haut_logo"] - d["h_logo"]) // 2
        th = THEMES[THEME]
        for i, row in enumerate(pirate.cellules(pc, pr, t, th["accent"], min(1.0, entree * 1.6), glitch)):
            y = d["y_logo"] + (d["haut_logo"] - pr) // 2 + i
            if 0 <= y < H:
                grille[y][xp:xp + len(row)] = row
                grille[y] = grille[y][:W]
    if d["tc"]:
        for i, row in enumerate(_cellules_logo(d["tc"], t, entree, glitch)):
            y = y_l + i
            if 0 <= y < H:
                grille[y][x0:x0 + len(row)] = row
                grille[y] = grille[y][:W]
    else:
        espace = " ".join(NOM)
        _poser(grille, d["y_logo"], (W - len(espace)) // 2, espace[0], C_FSOC + ui.GRAS)
        _poser(grille, d["y_logo"], (W - len(espace)) // 2 + 1, espace[1:], C_TEXTE)
    # signature (elle se tape pendant l'entrée)
    sig_a, sig_b = "nettoyer · optimiser · protéger · réseau  ─  ", "made by CLM"
    n = len(sig_a) + len(sig_b)
    k = n if entree >= 1.0 else int(n * max(0.0, (entree - 0.55) / 0.25))
    xs = (W - n) // 2
    _poser(grille, d["y_sig"], xs, sig_a[:k], C_DISCRET)
    if k > len(sig_a):
        _poser(grille, d["y_sig"], xs + len(sig_a), sig_b[:k - len(sig_a)], C_FSOC + ui.GRAS)
    # le menu se dessine à la fin de l'entrée
    _boite_menu(grille, W, d, 1.0 if entree >= 1.0 else max(0.0, (entree - 0.72) / 0.28))
    # la saisie (on dessine nous-mêmes ce qu'on tape : il reste toujours visible)
    if entree >= 0.9:
        y = d["y_saisie"]
        invite = "  " + NOM + " ▸ "
        _poser(grille, y, 0, invite, C_FSOC + ui.GRAS)
        place = max(W - len(invite) - 2, 1)
        vis = texte[-place:]
        _poser(grille, y, len(invite), vis, C_TEXTE)
        if int(t * 2) % 2 == 0:
            _poser(grille, y, len(invite) + len(vis), "█", C_TEXTE)
        xm = len(invite) + len(vis) + 3
        if message:                                  # à droite de la saisie
            _poser(grille, y, xm, message[:max(W - xm - 1, 0)], C_ALERTE)
            xm += len(message) + 3
        st = licence.statut_texte()                  # le pass + le temps qui reste, en direct
        if st and W - len(st) - 2 >= xm:
            hors = st.find(" · hors ligne")
            nom, _, reste = (st if hors < 0 else st[:hors]).partition(" · ")
            xs = W - len(st) - 2
            _poser(grille, y, xs, nom, C_FSOC + ui.GRAS)             # « Pass 7 jours »
            if reste:
                _poser(grille, y, xs + len(nom), " · " + reste, C_TEXTE)
            if hors >= 0:
                _poser(grille, y, xs + hors, st[hors:], C_ALERTE)
    return grille


def _choix_anime(premiere):
    """Affiche le menu animé et lit le choix (non bloquant). Renvoie le texte validé,
    ou None si l'animation est impossible ici (→ menu classique)."""
    if not (sys.stdout.isatty() and ui.ANIMATIONS):
        return None
    with ui._Clavier() as kb:
        if not kb.ok:
            return None
        crt = ui.CRT
        ui.CRT = False                               # pas de lignes de balayage sur le menu
        ui._ecran_alternatif(True)
        ui._cacher_curseur()
        try:
            taille = None
            t0 = time.time()
            duree = logo.DUREE_ENTREE if premiere else 0.9
            texte, message, t_msg = "", "", 0.0
            prochain_gl, fin_gl = 9.0 + random.random() * 4, 0.0
            while True:
                if licence.ETAT["bloquee"]:           # coupée en direct → menu_principal prévient
                    return ""
                if ui._dim() != taille:              # 1re image, ou fenêtre redimensionnée
                    taille = ui._dim()
                    W, H = max(taille[0] - 1, 20), max(taille[1] - 1, 8)
                    d = _disposition(W, H)
                    ui._ecrire(ui.BASE + "\x1b[2J\x1b[H")
                    ui._reinit_cadre()
                t = time.time() - t0
                entree = 1.0 if premiere is None else min(t / duree, 1.0)
                if not premiere and entree < 1.0:
                    entree = 0.72 + 0.28 * entree     # retour au menu : juste le cadre qui se dessine
                if t >= prochain_gl:
                    fin_gl, prochain_gl = t + 0.16, t + 8.0 + random.random() * 6
                if message and t - t_msg > 2.5:
                    message = ""
                grille = _image_menu(W, H, d, t, entree, t < fin_gl, texte, message)
                ui._ecrire(ui._emettre(grille))
                for ev in kb.evenements():
                    quoi = ev[0]
                    if quoi == "enter":
                        choix = texte.strip()
                        if choix.lower() in _actions() or choix.lower() in ("0", "q", "exit", "quitter"):
                            return choix
                        if choix:
                            message, t_msg = f"« {choix} » : choix inconnu (tape un numéro du menu)", t
                        texte = ""
                    elif quoi == "ctrl-c":
                        raise KeyboardInterrupt
                    elif quoi == "back":
                        texte = texte[:-1]
                    elif quoi == "char" and ev[1].isprintable() and len(texte) < 30:
                        texte += ev[1]
                time.sleep(0.07)
        finally:
            ui.CRT = crt
            ui._montrer_curseur()


def menu_principal():
    premiere = True
    while True:
        c = _choix_anime(premiere)
        premiere = False
        if c is None:                                # animation impossible : menu classique
            return _menu_statique()
        if licence_coupee():                         # bloquée en direct par l'admin
            return
        if not _lancer(c):
            return


# « made by CLM » en police slant (le même que dans fsociety.ps1)
MADE_BY = [
    '                        __        __             ________    __  ___',
    '   ____ ___  ____ _____/ /__     / /_  __  __   / ____/ /   /  |/  /',
    '  / __ `__ \\/ __ `/ __  / _ \\   / __ \\/ / / /  / /   / /   / /|_/ / ',
    ' / / / / / / /_/ / /_/ /  __/  / /_/ / /_/ /  / /___/ /___/ /  / /  ',
    '/_/ /_/ /_/\\__,_/\\__,_/\\___/  /_.___/\\__, /   \\____/_____/_/  /_/   ',
    '                                    /____/                          ',
]

_SLOGANS = [
    "hello, friend.",
    "NOUS SOMMES " + NOM.upper() + ".",
    "TON PC N'A PLUS DE SECRETS.",
    "JE VOIS TOUT CE QUI ENCOMBRE TON PC.",
    "JE SURVEILLE CHAQUE OCTET.",
]


def _vider_clavier():
    """Vide le clavier (évite qu'une touche de l'œil « glisse » dans la saisie)."""
    try:
        import msvcrt
        while msvcrt.kbhit():
            msvcrt.getwch()
    except ImportError:
        try:
            import termios
            termios.tcflush(sys.stdin, termios.TCIFLUSH)
        except Exception:
            pass


def _ecran_activation_titre(sous_titre="ACTIVATION"):
    ui.ecran_defilant()
    W = _largeur()
    espace = " ".join(NOM)
    for l in (_logo(6, 50) or [_centrer(C_FSOC + ui.GRAS + espace[0] + C_TEXTE + espace[1:], len(espace))]):
        _ecrire(l)
    _ecrire()
    trait = "─" * min(W - 8, 70)
    _ecrire(_centrer(C_CADRE + trait, len(trait)))
    _ecrire(_centrer(C_TITRE + ui.GRAS + sous_titre, len(sous_titre)))
    _ecrire(_centrer(C_CADRE + trait, len(trait)))
    _ecrire()


def ecran_licence():
    """Licence HORS LIGNE : la clé donnée par l'admin EST la licence (un jeton signé).
    Déjà activé sur ce PC → on passe direct. Sinon on demande la clé, on la vérifie
    sur place (aucun réseau) et on la garde. 0 → on quitte. True si la licence est bonne."""
    ok, info = licence.etat_local()
    if ok:
        licence.demarrer_suivi()
        return True
    _vider_clavier()
    message = "" if info == "aucune" else licence.ERREURS.get(info, "")
    while True:
        _ecran_activation_titre()
        _par("Colle la clé de licence que l'admin t'a donnée, puis Entrée.", C_TEXTE)
        _par(licence.VIE_PRIVEE, C_DISCRET)
        _par("1 clé = 1 PC   ·   0 = quitter", C_DISCRET)
        if message:
            _ecrire()
            _par(message, C_DANGER)
        rep_ = _demander("Ta clé")
        bas = rep_.lower().strip()
        if bas in ("0", "q", "quitter", "exit"):
            return False
        if not licence.normaliser(rep_):
            message = licence.ERREURS["format"] if rep_.strip() else ""
            continue
        ok, r = licence.activer(rep_)
        if not ok:
            message = licence.ERREURS.get(r, r)
            continue
        _ecran_activation_titre("ACTIVÉ")
        _par("✔ " + licence.marque.NOM + " est activé sur ce PC. hello, friend.", C_OK + ui.GRAS)
        _par(licence.texte_fin(r), C_TEXTE + ui.GRAS)
        licence.demarrer_suivi()
        time.sleep(2.0)
        return True


def licence_coupee():
    """Licence coupée en direct (supprimée / bloquée / libérée par l'admin, pass terminé,
    compteur hors ligne à zéro) : on prévient et on quitte."""
    if not licence.ETAT["bloquee"]:
        return False
    _ecran_activation_titre("LICENCE")
    _par(licence.ETAT["message"], C_DANGER + ui.GRAS)
    _ecrire()
    _demander("Entrée pour quitter")
    return True


def _accueil():
    """Le lancement, dans le style de fsociety.ps1 : la pluie rouge et blanche,
    « made by CLM » qui se dessine dans la pluie puis fond en gouttes, et les gouttes
    qui PEIGNENT l'œil. ENTRÉE → plongée dans la pupille → « BIENVENUE SUR » → menu.
    ÉCHAP → quitter."""
    t = ui._Taille()
    if not (ui.ANIMATIONS and sys.stdout.isatty() and t.columns >= 60 and t.lines >= 20):
        return True                                  # pas d'animation possible : direct au menu
    ui.TEXTE_ENTREE = "entrer dans " + NOM
    r = None
    if STYLE_OEIL == "fenetre":                     # l'œil dans sa propre fenêtre (comme la vidéo)
        r = ui.accueil_fenetre(NOM, slogans=_SLOGANS, signature=MADE_BY)
        if r is False:
            return False
    if r is None:                                    # pas de fenêtre possible : l'œil du terminal
        if not ui._accueil_oeil(NOM, slogans=_SLOGANS, pluie=STYLE_OEIL != "fenetre",
                                signature=MADE_BY if STYLE_OEIL != "fenetre" else None):
            return False
    _bienvenue()
    return True


def _bienvenue():
    """« B I E N V E N U E   S U R » tapé au centre, comme dans fsociety.ps1."""
    mot = "B I E N V E N U E   S U R"
    W, H = ui._dim()
    ui._ecrire(ui.BASE + "\x1b[?25l\x1b[2J" + "\x1b[%d;%dH" % (max(H // 2, 1), max((W - len(mot)) // 2 + 1, 1))
               + C_DISCRET)
    for ch in mot:
        ui._ecrire(ch)
        time.sleep(0.045)
    time.sleep(0.6)
    ui._ecrire(ui.BASE + "\x1b[2J\x1b[H\x1b[?25h")


def main():
    global STYLE_LOGO, STYLE_OEIL
    STYLE_OEIL = _lire_style_oeil()
    appliquer_theme(_lire_theme())                # avant tout affichage
    STYLE_LOGO = _lire_style_logo()
    ui.PLEIN_ECRAN = True                         # console classique : plein écran dès le début
    ui.initialiser()
    ui._ecrire("\x1b]0;" + marque.M["titre_fenetre"] + "\x07")               # titre de la fenêtre
    try:
        if not _accueil():                           # ÉCHAP sur l'œil → on quitte
            return
        if not ecran_licence():                      # clé d'activation (une seule fois)
            return
        menu_principal()
    finally:
        ui.restaurer()


if __name__ == "__main__":
    main()
