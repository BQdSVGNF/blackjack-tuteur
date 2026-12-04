"""Licences de l'outil (côté client) — clés données par l'admin, signées, 1 clé = 1 PC.

Comment ça marche :
  1. L'admin crée une clé dans son PANEL (durée au choix) et te la donne.
  2. Au premier lancement, l'outil envoie la clé au panel (sur le même Wi-Fi, il le
     trouve tout seul ; sinon on tape son adresse). Le panel lie la clé à CE PC et
     renvoie un JETON SIGNÉ (Ed25519) : clé, PC, date de fin.
  3. L'outil garde ce jeton. Il le vérifie avec la clé publique : impossible d'en
     fabriquer un faux sans la clé privée de l'admin.
  4. Ensuite l'outil se signale au panel toutes les 15 s : l'admin le voit « en ligne »,
     et une clé bloquée / supprimée / libérée est coupée en quelques secondes.
  5. Sans contact avec le panel (hors réseau, panel éteint), un COMPTE À REBOURS tourne
     (délai réglé par l'admin, 24 h par défaut). À zéro, l'outil s'arrête et ne se
     relance plus tant qu'il n'a pas revu le panel. Chaque contact remet le compteur à neuf.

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

import chemins
import ed25519_pur as ed
import marque

VERSION = "2026.12"
ALPHA = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"   # 32 caractères, sans I, O, 0, 1 (pas de confusion)
PORT_DEFAUT = 8765                            # le panel (HTTP) ; la découverte Wi-Fi = PORT + 1
DECOUVERTE = b"X4LT?PANEL"
INTERVALLE_SUIVI = 15                         # secondes entre deux signalements au panel
HORS_LIGNE_DEFAUT = 24 * 3600                 # compteur hors ligne (réglable dans le panel)

VIE_PRIVEE = ("La clé est vérifiée par le panel de l'admin : seules la clé, une empreinte "
              "anonyme du PC et la version sont envoyées.")

ERREURS = {
    "inconnue": "Cette clé n'existe pas sur le panel.",
    "supprimee": "Cette licence a été supprimée par l'admin.",
    "hors_ligne": "Pas de contact avec le panel depuis trop longtemps : connecte-toi au même "
                  "réseau que l'admin (ou demande-lui d'allumer le panel), puis relance.",
    "pass_fini": "Ton pass est terminé. Demande une nouvelle clé à l'admin.",
    "horloge": "L'heure du PC a été reculée : reconnecte-toi au panel pour continuer.",
    "bloquee": "Cette clé a été bloquée par l'admin.",
    "expiree": "Cette clé a expiré. Demande une nouvelle clé à l'admin.",
    "autre_pc": "Cette clé est liée à un autre PC (1 clé = 1 PC). "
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
    for prefixe in sorted({m["prefixe"] for m in marque.MARQUES.values()}):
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


_ICI = os.path.dirname(os.path.abspath(__file__))


def config():
    """config_licence.json : la clé publique du panel et ses adresses connues."""
    try:
        with open(chemins.a_cote(_ICI, "config_licence.json"), encoding="utf-8") as f:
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


# ------------------------------------------------------------------ état local
ETAT = {"bloquee": False, "message": "", "en_ligne": False}


def etat_local():
    """(True, contenu du jeton) si ce PC a une licence valide (signée, pour CE PC, pas
    expirée), sinon (False, raison). Ne contacte personne."""
    cfg = config()
    d = lire_fichier()
    if not d.get("jeton"):
        return False, d.get("coupee") if d.get("coupee") in ERREURS else "aucune"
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
    if time.time() > (c.get("hl") or 0):              # compteur hors ligne arrivé à zéro
        return False, "hors_ligne"
    if time.time() + 600 < max(c.get("emis") or 0, d.get("horloge") or 0):
        return False, "horloge"                        # l'horloge du PC a été reculée
    return True, c


# ------------------------------------------------------------------ les « pass » et les comptes à rebours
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
    """La ligne d'état EN DIRECT (menu) : le pass, le temps qui reste, et hors ligne le
    compte à rebours avant coupure. Vide s'il n'y a pas de licence valable."""
    ok, c = etat_local()
    if not ok:
        return ""
    s = texte_fin(c)
    if not ETAT["en_ligne"]:
        s += f" · hors ligne : coupure dans {compte((c.get('hl') or 0) - time.time())}"
    return s


# ------------------------------------------------------------------ réseau
def _url(adresse, chemin):
    """URL de la requête. Accepte http(s)://domaine (tunnel Cloudflare / VPS),
    « ip:port » ou « ip » seule (réseau local → http sur le port du panel)."""
    a = adresse.strip().rstrip("/")
    if a.startswith("http://") or a.startswith("https://"):
        return a + chemin
    if ":" not in a:
        a = f"{a}:{config()['port']}"
    return f"http://{a}{chemin}"


def _poster(adresse, chemin, donnees, timeout=4.0):
    req = urllib.request.Request(_url(adresse, chemin),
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
    loc = f"127.0.0.1:{config()['port']}"            # dernier recours : le panel sur CE PC
    if loc not in vues:
        vues.append(loc)
    return vues


def _demande(chemin, donnees, adresse=None, chercher=True, timeout=4.0):
    """Essaie chaque adresse connue du panel → (adresse, réponse) ou (None, None)."""
    for a in _adresses(adresse, chercher):
        try:
            return a, _poster(a, chemin, donnees, timeout)
        except Exception:
            continue
    return None, None


def _refus_prouve(rep, cle):
    """Un refus qui COUPE la licence doit être signé par le panel (sinon n'importe quel
    appareil du réseau pourrait couper les autres) : preuve = jeton {cle, pc, erreur, t}."""
    cfg = config()
    p = jeton_lire(rep.get("preuve", ""), cfg["public"]) if cfg["public"] else None
    return bool(p and p.get("cle") == cle and p.get("pc") == empreinte_pc()
                and p.get("erreur") == rep.get("erreur") and abs(time.time() - (p.get("t") or 0)) < 900)


def _accepter(adresse, rep, cle):
    """Vérifie le jeton reçu et l'enregistre. → (True, contenu) ou (False, code)."""
    cfg = config()
    c = jeton_lire(rep.get("jeton", ""), cfg["public"]) if cfg["public"] else None
    if not c or c.get("cle") != cle or c.get("pc") != empreinte_pc() or c.get("marque") != marque.ID:
        return False, "jeton"
    panels = [adresse] + [a for a in c.get("panels", []) if isinstance(a, str) and a != adresse]
    ecrire_fichier({"cle": cle, "jeton": rep["jeton"], "panels": panels[:6], "horloge": int(time.time())})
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
    if rep.get("ok"):
        ok, _ = _accepter(a, rep, cle)
        ETAT["en_ligne"] = ok
        return "ok" if ok else "jeton"
    code = str(rep.get("erreur", "inconnue"))
    if code in ("bloquee", "expiree", "inconnue", "autre_pc"):
        if not _refus_prouve(rep, cle):              # refus non signé : on l'ignore
            ETAT["en_ligne"] = False
            return "hors_ligne"
        ETAT["en_ligne"] = True
        if code == "inconnue":
            code = "supprimee"                       # elle existait : l'admin l'a supprimée
        ecrire_fichier({"cle": cle, "panels": d.get("panels", []), "coupee": code})  # plus de jeton
        couper(code)
    return code


def couper(code):
    """Arrête l'outil au prochain endroit sûr (menu) avec ce message."""
    ETAT["bloquee"] = True
    ETAT["message"] = ERREURS.get(code, code)


def surveiller_local():
    """Pass terminé ou compteur hors ligne à zéro pendant que l'outil tourne → coupure."""
    if ETAT["bloquee"]:
        return
    ok, info = etat_local()
    if not ok and info in ("expiree", "hors_ligne", "horloge"):
        couper("pass_fini" if info == "expiree" else info)


def noter_horloge():
    """Retient l'heure la plus récente vue sur ce PC (reculer l'horloge ne rallonge rien)."""
    with _VERROU:
        d = lire_fichier()
        if d.get("jeton") and time.time() > (d.get("horloge") or 0):
            d["horloge"] = int(time.time())
            _ecrire(d)


def demarrer_suivi():
    """En arrière-plan : se signale au panel toutes les 15 s, et surveille chaque seconde
    la fin du pass et le compteur hors ligne."""
    def boucle():
        while True:
            try:
                verifier_en_ligne()
            except Exception:
                pass
            noter_horloge()
            for _ in range(INTERVALLE_SUIVI):
                surveiller_local()
                time.sleep(1)
    threading.Thread(target=boucle, name="licence-suivi", daemon=True).start()
