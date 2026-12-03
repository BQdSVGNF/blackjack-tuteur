"""Licences de l'outil (côté client) — clés données par l'admin, signées, 1 clé = 1 PC.

Comment ça marche :
  1. L'admin crée une clé dans son PANEL (durée au choix) et te la donne.
  2. Au premier lancement, l'outil envoie la clé au panel (sur le même Wi-Fi, il le
     trouve tout seul ; sinon on tape son adresse). Le panel lie la clé à CE PC et
     renvoie un JETON SIGNÉ (Ed25519) : clé, PC, date de fin.
  3. L'outil garde ce jeton. Il le vérifie avec la clé publique : impossible d'en
     fabriquer un faux sans la clé privée de l'admin.
  4. Ensuite, si le panel est allumé, l'outil se signale toutes les 90 s (l'admin le
     voit « en ligne » et peut bloquer la clé en direct). Panel éteint : la licence
     marche quand même jusqu'à sa date de fin.

Ce qui est envoyé au panel : la clé, une EMPREINTE ANONYME du PC (un hachage, pas son
nom) et la version. Rien d'autre.

Le jeton et la clé sont gardés dans %LOCALAPPDATA%\\<marque>\\licence.json.
"""
import base64
import hashlib
import json
import os
import secrets
import socket
import threading
import time
import urllib.request

import ed25519_pur as ed
import marque

VERSION = "2026.12"
ALPHA = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"   # 32 caractères, sans I, O, 0, 1 (pas de confusion)
PORT_DEFAUT = 8765                            # le panel (HTTP) ; la découverte Wi-Fi = PORT + 1
DECOUVERTE = b"X4LT?PANEL"
INTERVALLE_SUIVI = 90                         # secondes entre deux signalements au panel

VIE_PRIVEE = ("La clé est vérifiée par le panel de l'admin : seules la clé, une empreinte "
              "anonyme du PC et la version sont envoyées.")

ERREURS = {
    "inconnue": "Cette clé n'existe pas sur le panel.",
    "bloquee": "Cette clé a été bloquée par l'admin.",
    "expiree": "Cette clé a expiré. Demande une nouvelle clé à l'admin.",
    "autre_pc": "Cette clé est déjà utilisée sur un autre PC (1 clé = 1 PC). "
                "Demande une nouvelle clé à l'admin, ou qu'il libère l'ancien PC.",
    "mauvaise_marque": "Cette clé est pour un autre outil.",
    "format": "Clé mal tapée (vérifie les lettres et les tirets).",
    "trop_de_requetes": "Trop d'essais : attends une minute.",
    "injoignable": "Le panel de l'admin ne répond pas (allumé ? même Wi-Fi ? bonne adresse ?).",
    "jeton": "Réponse du panel invalide (mauvaise clé publique ?).",
}


# ------------------------------------------------------------------ format des clés
def _checksum(prefixe, coeur):
    h = hashlib.sha256(("licence::" + prefixe + "::" + coeur).encode("ascii")).digest()
    return "".join(ALPHA[b % 32] for b in h[:4])


def generer_cle(prefixe=None):
    """PREFIXE-XXXXX-XXXXX-XXXXX-CCCC (75 bits d'aléa + 4 caractères de contrôle)."""
    prefixe = prefixe or marque.M["prefixe"]
    coeur = "".join(secrets.choice(ALPHA) for _ in range(15))
    return "-".join((prefixe, coeur[:5], coeur[5:10], coeur[10:], _checksum(prefixe, coeur)))


def normaliser(cle):
    """Forme propre PREFIXE-XXXXX-XXXXX-XXXXX-CCCC, ou None si ce n'est pas une clé."""
    c = "".join((cle or "").upper().split()).replace("-", "").replace("_", "")
    for prefixe in ("FSOC", "X4LT"):
        if c.startswith(prefixe) and len(c) == len(prefixe) + 19:
            coeur, chk = c[len(prefixe):len(prefixe) + 15], c[len(prefixe) + 15:]
            if all(ch in ALPHA for ch in coeur + chk) and chk == _checksum(prefixe, coeur):
                return "-".join((prefixe, coeur[:5], coeur[5:10], coeur[10:], chk))
    return None


def prefixe_de(cle):
    return (cle or "").split("-")[0]


# ------------------------------------------------------------------ jetons signés
def _b64(b):
    return base64.urlsafe_b64encode(b).decode("ascii").rstrip("=")


def _deb64(s):
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def jeton_signer(contenu, secret):
    corps = json.dumps(contenu, separators=(",", ":"), sort_keys=True).encode("utf-8")
    return _b64(corps) + "." + _b64(ed.signer(secret, corps))


def jeton_lire(jeton, public):
    """Le contenu du jeton si la signature est bonne, sinon None."""
    try:
        a, b = jeton.split(".")
        corps = _deb64(a)
        if not ed.verifier(public, corps, _deb64(b)):
            return None
        c = json.loads(corps.decode("utf-8"))
        return c if isinstance(c, dict) else None
    except Exception:
        return None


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
        import uuid
        brut = "%012x" % uuid.getnode()
    return hashlib.sha256(("x4lt-pc-v1::" + brut).encode("utf-8")).hexdigest()[:32]


def _ici(nom):
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), nom)


def config():
    """config_licence.json : la clé publique du panel et ses adresses connues."""
    try:
        with open(_ici("config_licence.json"), encoding="utf-8") as f:
            c = json.load(f)
    except (OSError, ValueError):
        c = {}
    try:
        pub = bytes.fromhex(c.get("cle_publique", ""))
    except ValueError:
        pub = b""
    panels = [str(a) for a in c.get("panels", []) if isinstance(a, str)]
    return {"public": pub if len(pub) == 32 else b"", "panels": panels,
            "port": int(c.get("port", PORT_DEFAUT) or PORT_DEFAUT)}


def _fichier(marque_id=None):
    return os.path.join(marque.dossier_donnees(marque_id), "licence.json")


def lire_fichier(marque_id=None):
    try:
        with open(_fichier(marque_id), encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def ecrire_fichier(donnees, marque_id=None):
    try:
        os.makedirs(os.path.dirname(_fichier(marque_id)), exist_ok=True)
        tmp = _fichier(marque_id) + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(donnees, f, ensure_ascii=False, indent=1)
        os.replace(tmp, _fichier(marque_id))
        return True
    except OSError:
        return False


# ------------------------------------------------------------------ état local
ETAT = {"bloquee": False, "message": "", "en_ligne": False}


def etat_local():
    """(True, contenu du jeton) si ce PC a une licence valide (signée, pour CE PC, pas
    expirée), sinon (False, raison). Ne contacte personne."""
    cfg = config()
    d = lire_fichier()
    if not d.get("jeton"):
        return False, "aucune"
    if not cfg["public"]:
        return False, "jeton"
    c = jeton_lire(d["jeton"], cfg["public"])
    if not c:
        return False, "jeton"
    if c.get("pc") != empreinte_pc() or c.get("marque") != marque.ID:
        return False, "autre_pc"
    fin = c.get("fin") or 0
    if fin and time.time() > fin:
        return False, "expiree"
    return True, c


def texte_fin(c):
    fin = (c or {}).get("fin") or 0
    if not fin:
        return "à vie"
    reste = fin - time.time()
    jours = int(round(reste / 86400))
    date = time.strftime("%d/%m/%Y", time.localtime(fin))
    if reste >= 86400:
        return f"jusqu'au {date} ({jours} j)"
    return f"jusqu'au {date} ({max(int(reste // 3600), 0)} h)"


# ------------------------------------------------------------------ réseau
def _poster(adresse, chemin, donnees, timeout=4.0):
    if ":" not in adresse:
        adresse = f"{adresse}:{config()['port']}"
    req = urllib.request.Request(f"http://{adresse}{chemin}",
                                 data=json.dumps(donnees).encode("utf-8"),
                                 headers={"Content-Type": "application/json"}, method="POST")
    ouvreur = urllib.request.build_opener(urllib.request.ProxyHandler({}))   # pas de proxy
    with ouvreur.open(req, timeout=timeout) as r:
        rep = json.loads(r.read(65536).decode("utf-8"))
    return rep if isinstance(rep, dict) else {}


def _ips_locales():
    ips = set()
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))           # aucun paquet envoyé : juste l'interface
        ips.add(s.getsockname()[0])
        s.close()
    except OSError:
        pass
    try:
        for i in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ips.add(i[4][0])
    except OSError:
        pass
    return [ip for ip in ips if not ip.startswith("127.")]


def decouvrir_panel(timeout=1.2):
    """Cherche le panel sur le réseau local (même Wi-Fi) : un petit message diffusé,
    le panel répond avec son port. → ["192.168.1.20:8765", ...]"""
    trouves = []
    port_d = config()["port"] + 1
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        s.settimeout(0.25)
        cibles = {"255.255.255.255"}
        for ip in _ips_locales():
            cibles.add(".".join(ip.split(".")[:3]) + ".255")
        for c in cibles:
            try:
                s.sendto(DECOUVERTE, (c, port_d))
            except OSError:
                pass
        fin = time.time() + timeout
        while time.time() < fin:
            try:
                data, (ip, _) = s.recvfrom(512)
            except socket.timeout:
                continue
            except OSError:
                break
            try:
                rep = json.loads(data.decode("utf-8"))
                a = f"{ip}:{int(rep['port'])}"
                if rep.get("panel") == "x4lt" and a not in trouves:
                    trouves.append(a)
            except Exception:
                pass
        s.close()
    except OSError:
        pass
    return trouves


def _adresses(adresse=None, chercher=True):
    vues = []
    for a in ([adresse] if adresse else []) + lire_fichier().get("panels", []) + config()["panels"]:
        if a and a not in vues:
            vues.append(a)
    if chercher:
        for a in decouvrir_panel():
            if a not in vues:
                vues.append(a)
    return vues


def _demande(chemin, donnees, adresse=None, chercher=True, timeout=4.0):
    """Essaie chaque adresse connue du panel → (adresse, réponse) ou (None, None)."""
    for a in _adresses(adresse, chercher):
        try:
            return a, _poster(a, chemin, donnees, timeout)
        except Exception:
            continue
    return None, None


def _accepter(adresse, rep, cle):
    """Vérifie le jeton reçu et l'enregistre. → (True, contenu) ou (False, code)."""
    cfg = config()
    c = jeton_lire(rep.get("jeton", ""), cfg["public"]) if cfg["public"] else None
    if not c or c.get("cle") != cle or c.get("pc") != empreinte_pc() or c.get("marque") != marque.ID:
        return False, "jeton"
    panels = [adresse] + [a for a in c.get("panels", []) if isinstance(a, str) and a != adresse]
    ecrire_fichier({"cle": cle, "jeton": rep["jeton"], "panels": panels[:6]})
    return True, c


def activer(cle, adresse=None):
    """Active la clé sur CE PC. → (True, contenu du jeton) ou (False, code d'erreur)."""
    propre = normaliser(cle)
    if not propre:
        return False, "format"
    if prefixe_de(propre) != marque.M["prefixe"]:
        return False, "mauvaise_marque"
    a, rep = _demande("/api/activer", {"cle": propre, "pc": empreinte_pc(), "version": VERSION,
                                       "marque": marque.ID}, adresse)
    if rep is None:
        return False, "injoignable"
    if not rep.get("ok"):
        return False, str(rep.get("erreur", "inconnue"))
    return _accepter(a, rep, propre)


def verifier_en_ligne(chercher=False, timeout=2.5):
    """Se signale au panel (s'il répond) et récupère un jeton frais.
    → "ok", "hors_ligne" ou un code d'erreur (bloquee, expiree, autre_pc, inconnue…)."""
    d = lire_fichier()
    cle = d.get("cle")
    if not cle:
        return "aucune"
    a, rep = _demande("/api/verifier", {"cle": cle, "pc": empreinte_pc(), "version": VERSION,
                                        "marque": marque.ID}, chercher=chercher, timeout=timeout)
    if rep is None:
        ETAT["en_ligne"] = False
        return "hors_ligne"
    ETAT["en_ligne"] = True
    if rep.get("ok"):
        ok, _ = _accepter(a, rep, cle)
        return "ok" if ok else "jeton"
    code = str(rep.get("erreur", "inconnue"))
    if code in ("bloquee", "expiree", "inconnue", "autre_pc"):
        ecrire_fichier({"cle": cle, "panels": d.get("panels", [])})   # le jeton n'est plus valable
        ETAT["bloquee"] = True
        ETAT["message"] = ERREURS.get(code, code)
    return code


def demarrer_suivi():
    """En arrière-plan : se signale au panel toutes les 90 s (rien si le panel est éteint)."""
    def boucle():
        while True:
            try:
                verifier_en_ligne()
            except Exception:
                pass
            time.sleep(INTERVALLE_SUIVI)
    threading.Thread(target=boucle, name="licence-suivi", daemon=True).start()
