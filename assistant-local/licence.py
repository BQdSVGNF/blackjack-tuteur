"""Licences de l'outil (côté client) — HORS LIGNE.

La clé que l'admin te donne EST la licence : un petit jeton signé (Ed25519) qui
contient le pass et sa date de fin. L'outil la vérifie DIRECTEMENT sur ton PC,
avec la clé publique de l'admin embarquée dans l'outil. Aucun réseau, aucun
serveur : rien n'est envoyé nulle part, et ton PC marche même sans Internet.

  1. L'admin crée une clé dans son PANEL (durée au choix) et te la donne.
  2. Tu la colles au premier lancement. L'outil vérifie la signature, lie la
     licence à CE PC, et la garde.
  3. Tant que le pass n'est pas fini, l'outil marche. À la fin du pass, il
     s'arrête et demande une nouvelle clé.

La licence est gardée dans %LOCALAPPDATA%\\<marque>\\licence.json.
Impossible d'en fabriquer une fausse sans la clé PRIVÉE de l'admin (jamais livrée).
"""
import base64
import hashlib
import json
import os
import threading
import time

import chemins
import ed25519_pur as ed
import marque

VERSION = "2026.12"

VIE_PRIVEE = ("Ta clé est vérifiée directement sur ton PC, sans Internet : "
              "rien n'est envoyé nulle part.")

ERREURS = {
    "pass_fini": "Ton pass est terminé. Demande une nouvelle clé à l'admin.",
    "expiree": "Ta clé a expiré. Demande une nouvelle clé à l'admin.",
    "horloge": "L'heure du PC a été reculée. Remets l'heure à jour, puis relance.",
    "autre_pc": "Cette licence est installée sur un autre PC (1 clé = 1 PC).",
    "mauvaise_marque": "Cette clé est pour un autre outil.",
    "format": "Clé invalide : recopie-la en ENTIER, sans rien oublier.",
    "jeton": "Clé non reconnue (elle n'a pas été signée par ce panel).",
    "aucune": "",
}


# ------------------------------------------------------------------ jetons signés (Ed25519)
def _b64(b):
    return base64.urlsafe_b64encode(b).decode("ascii").rstrip("=")


def _deb64(s):
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def jeton_signer(contenu, secret):
    corps = json.dumps(contenu, separators=(",", ":"), sort_keys=True).encode("utf-8")
    return _b64(corps) + "." + _b64(ed.signer(secret, corps))


_LUS = {}


def jeton_lire(jeton, public):
    """Le contenu du jeton si la signature est bonne, sinon None. (Mémorisé : le menu
    affiche le temps qui reste à chaque image, sans revérifier la signature.)"""
    k = (jeton, bytes(public))
    if k in _LUS:
        return dict(_LUS[k])
    c = _jeton_lire(jeton, public)
    if c is not None:
        if len(_LUS) > 16:
            _LUS.clear()
        _LUS[k] = dict(c)
    return c


def _jeton_lire(jeton, public):
    try:
        a, b = jeton.split(".")
        corps = _deb64(a)
        if not ed.verifier(public, corps, _deb64(b)):
            return None
        c = json.loads(corps.decode("utf-8"))
        return c if isinstance(c, dict) else None
    except Exception:
        return None


# ------------------------------------------------------------------ la clé-licence
PREFIXES = sorted({m["prefixe"] for m in marque.MARQUES.values()})


def _jeton_de_cle(cle):
    """Extrait le jeton « corps.signature » d'une clé-licence (avec ou sans préfixe
    de marque, quels que soient les espaces / retours à la ligne), ou None."""
    s = "".join((cle or "").split())
    haut = s.upper()
    for pre in PREFIXES:
        coupe = False
        for sep in (".", "-", ":"):
            if haut.startswith(pre + sep):
                s, coupe = s[len(pre) + 1:], True
                break
        if coupe:
            break
    return s if (s.count(".") == 1 and all(s.split("."))) else None


def normaliser(cle):
    """La clé « propre » (préfixe.jeton) si elle a la bonne FORME, sinon None.
    (La signature, elle, est vérifiée au moment de l'activation.)"""
    j = _jeton_de_cle(cle)
    return (marque.M["prefixe"] + "." + j) if j else None


def prefixe_de(cle):
    return (cle or "").replace(".", "-").split("-")[0]


def fabriquer_cle(contenu, secret, prefixe=None):
    """Côté admin : une clé-licence = préfixe de marque + jeton signé."""
    return (prefixe or marque.M["prefixe"]) + "." + jeton_signer(contenu, secret)


# ------------------------------------------------------------------ ce PC, la config
def empreinte_pc():
    """Un hachage anonyme qui identifie CE PC (jamais son nom). Windows : MachineGuid."""
    brut = ""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Cryptography", 0,
                            winreg.KEY_READ | getattr(winreg, "KEY_WOW64_64KEY", 0)) as k:
            brut = str(winreg.QueryValueEx(k, "MachineGuid")[0])
    except Exception:
        for f in ("/etc/machine-id", "/var/lib/dbus/machine-id"):
            try:
                with open(f, encoding="ascii") as fh:
                    brut = fh.read().strip()
                break
            except OSError:
                pass
    if not brut:
        # Appareils sans machine-id (ex. Android/Termux) : uuid.getnode() n'est
        # pas stable (Android masque l'adresse MAC), donc on garde un identifiant
        # anonyme créé UNE SEULE fois dans le dossier perso. Même valeur à chaque
        # lancement -> la clé reste valable. (Windows/Linux de bureau n'arrivent
        # jamais ici : ils ont déjà un machine-id.)
        try:
            f = os.path.join(os.path.expanduser("~"), ".x4lt-machine-id")
            try:
                with open(f, encoding="ascii") as fh:
                    brut = fh.read().strip()
            except OSError:
                brut = ""
            if not brut:
                import uuid
                brut = uuid.uuid4().hex
                with open(f, "w", encoding="ascii") as fh:
                    fh.write(brut)
        except Exception:
            brut = ""
    if not brut:
        import uuid
        brut = "%012x" % uuid.getnode()
    return hashlib.sha256(("x4lt-pc-v1::" + brut).encode("utf-8")).hexdigest()[:32]


_ICI = os.path.dirname(os.path.abspath(__file__))


def config():
    """config_licence.json (à côté de l'outil) : la clé PUBLIQUE de l'admin, qui sert à
    vérifier les clés-licences. Elle n'est pas secrète."""
    try:
        with open(chemins.a_cote(_ICI, "config_licence.json"), encoding="utf-8") as f:
            c = json.load(f)
    except (OSError, ValueError):
        c = {}
    try:
        pub = bytes.fromhex(c.get("cle_publique", ""))
    except ValueError:
        pub = b""
    return {"public": pub if len(pub) == 32 else b""}


def _fichier(marque_id=None):
    return os.path.join(marque.dossier_donnees(marque_id), "licence.json")


def lire_fichier(marque_id=None):
    try:
        with open(_fichier(marque_id), encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


_VERROU = threading.Lock()


def ecrire_fichier(donnees, marque_id=None):
    with _VERROU:
        return _ecrire(donnees, marque_id)


def _ecrire(donnees, marque_id=None):
    try:
        os.makedirs(os.path.dirname(_fichier(marque_id)), exist_ok=True)
        tmp = _fichier(marque_id) + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(donnees, f, ensure_ascii=False, indent=1)
        os.replace(tmp, _fichier(marque_id))
        return True
    except OSError:
        return False


def effacer_fichier(marque_id=None):
    """Enlève la licence de CE PC (le fichier licence.json local). Rend True si, après,
    il n'y a plus de licence (effacée, ou déjà absente)."""
    with _VERROU:
        try:
            os.remove(_fichier(marque_id))
        except FileNotFoundError:
            return True
        except OSError:
            return False
        return True


# ------------------------------------------------------------------ état local
ETAT = {"bloquee": False, "message": "", "en_ligne": False}


def etat_local():
    """(True, contenu) si CE PC a une licence valide (signée par l'admin, pour CE PC,
    pas expirée), sinon (False, raison). Ne contacte jamais personne."""
    d = lire_fichier()
    jeton = d.get("jeton")
    if not jeton:
        return False, "aucune"
    pub = config()["public"]
    if not pub:
        return False, "jeton"
    c = jeton_lire(jeton, pub)
    if not c or c.get("marque") != marque.ID:
        return False, "jeton"
    if d.get("pc") != empreinte_pc():
        return False, "autre_pc"
    fin = c.get("fin") or 0
    if fin and time.time() > fin:
        return False, "expiree"
    if time.time() + 600 < (d.get("horloge") or 0):      # l'horloge du PC a été reculée
        return False, "horloge"
    return True, c


# ------------------------------------------------------------------ les « pass »
def nom_pass(duree):
    """0 → « Pass à vie » ; 86400 → « Pass 24 heures » ; 7 j → « Pass 7 jours » …"""
    d = int(duree or 0)
    if d <= 0:
        return "Pass à vie"
    if d % (365 * 86400) == 0:
        n = d // (365 * 86400)
        return "Pass 1 an" if n == 1 else f"Pass {n} ans"
    if d == 86400:
        return "Pass 24 heures"
    if d % 86400 == 0:
        return f"Pass {d // 86400} jours"
    if d % 3600 == 0:
        n = d // 3600
        return "Pass 1 heure" if n == 1 else f"Pass {n} heures"
    n = max(d // 60, 1)
    return f"Pass {n} min"


def compte(sec):
    """Temps restant lisible : « 6 j 23:59:12 », « 23:59:12 », « 0:05:00 »."""
    s = max(int(sec), 0)
    j, s = divmod(s, 86400)
    h, s = divmod(s, 3600)
    m, s = divmod(s, 60)
    if j:
        return f"{j} j {h:02d}:{m:02d}:{s:02d}"
    return f"{h}:{m:02d}:{s:02d}"


def texte_fin(c):
    """« Pass 7 jours · reste 6 j 23:59:12 » ou « Pass à vie »."""
    c = c or {}
    nom = nom_pass(c.get("duree", 0))
    fin = c.get("fin") or 0
    if not fin:
        return nom
    return f"{nom} · reste {compte(fin - time.time())}"


def statut_texte():
    """La ligne d'état EN DIRECT (menu) : le pass et le temps qui reste. Vide s'il n'y
    a pas de licence valable."""
    ok, c = etat_local()
    return texte_fin(c) if ok else ""


# ------------------------------------------------------------------ activation (locale)
def activer(cle, adresse=None):                 # adresse : ignorée (il n'y a plus de réseau)
    """Installe la clé-licence sur CE PC, après vérification LOCALE de la signature.
    → (True, contenu) ou (False, code d'erreur)."""
    jeton = _jeton_de_cle(cle)
    if not jeton:
        return False, "format"
    pub = config()["public"]
    if not pub:
        return False, "jeton"
    c = jeton_lire(jeton, pub)
    if not c:
        return False, "jeton"
    if c.get("marque") != marque.ID:
        return False, "mauvaise_marque"
    fin = c.get("fin") or 0
    if fin and time.time() > fin:
        return False, "expiree"
    ecrire_fichier({"jeton": jeton, "pc": empreinte_pc(), "horloge": int(time.time())})
    return True, c


def couper(code):
    """Arrête l'outil au prochain endroit sûr (menu) avec ce message."""
    ETAT["bloquee"] = True
    ETAT["message"] = ERREURS.get(code, code)


def surveiller_local():
    """Pass terminé (ou horloge reculée) pendant que l'outil tourne → coupure."""
    if ETAT["bloquee"]:
        return
    ok, info = etat_local()
    if not ok and info in ("expiree", "horloge"):
        couper("pass_fini" if info == "expiree" else info)


def noter_horloge():
    """Retient l'heure la plus récente vue sur ce PC (reculer l'horloge ne rallonge rien)."""
    with _VERROU:
        d = lire_fichier()
        if d.get("jeton") and time.time() > (d.get("horloge") or 0):
            d["horloge"] = int(time.time())
            _ecrire(d)


def demarrer_suivi():
    """En arrière-plan : surveille chaque seconde la fin du pass et l'heure du PC.
    Aucun réseau : tout est local."""
    def boucle():
        while True:
            noter_horloge()
            surveiller_local()
            time.sleep(1)
    threading.Thread(target=boucle, name="licence-suivi", daemon=True).start()
