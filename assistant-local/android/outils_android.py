# -*- coding: utf-8 -*-
"""Outils de l'appli X4LT Android : la LOGIQUE seulement (aucun Kivy), testable sur PC.

Chaque outil renvoie une liste d'« éléments », exactement comme reseau.py :
    ("sep", titre) · ("kv", clé, valeur) · ("ok", texte) · ("bad", clé, valeur) · ("note", texte)

On réutilise reseau.py et coffre.py (copiés dans l'appli au moment du build) et on ajoute
ce qu'Android n'a pas (pas de commande « dig ») ou ce qui est propre au téléphone
(batterie, sélecteur de fichiers…). Rien ici ne vise une personne : ce sont des
diagnostics de TON réseau, de TES appareils et de TES mots de passe."""
import hashlib
import json
import math
import os
import re
import secrets
import socket
import string
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import reseau as R
from reseau import SEP, KV, OK, BAD, NOTE


# ======================================================================= préparation
def preparer_https():
    """Le Python embarqué dans l'APK n'a pas de liste d'autorités de certification : sans
    elle, TOUTE connexion HTTPS échoue (« certificate verify failed »). certifi en apporte
    une. On ne touche à rien si le système en indique déjà une (PC de test)."""
    try:
        import certifi
        if not os.environ.get("SSL_CERT_FILE"):
            os.environ["SSL_CERT_FILE"] = certifi.where()
    except Exception:
        pass


def sur_android():
    return "ANDROID_ARGUMENT" in os.environ or "ANDROID_PRIVATE" in os.environ


def _octets(n):
    n = float(n)
    for u in ("o", "Ko", "Mo", "Go", "To"):
        if n < 1024 or u == "To":
            return (f"{n:.0f} {u}" if u == "o" else f"{n:.1f} {u}").replace(".", ",")
        n /= 1024


def _duree(s):
    s = int(s)
    j, s = divmod(s, 86400)
    h, s = divmod(s, 3600)
    m, _ = divmod(s, 60)
    if j:
        return f"{j} j {h} h"
    if h:
        return f"{h} h {m:02d} min"
    return f"{m} min"


# ======================================================================= RÉSEAU
def mon_ip():
    out = [SEP("Mon adresse IP")]
    local = R._mon_ip_local()
    out.append(KV("IP sur ton réseau", local or "aucune (pas de connexion ?)"))
    try:
        d = R._json("https://ipwho.is/")
        if not d.get("ip"):
            raise ValueError
        conn = d.get("connection") or {}
        out.append(KV("IP publique", d["ip"]))
        out.append(KV("Opérateur", conn.get("isp") or conn.get("org") or "?"))
        out.append(KV("Pays · ville", f"{d.get('country', '?')} · {d.get('city', '?')}"))
    except Exception:
        try:
            _c, _h, corps = R._http("https://api.ipify.org")
            out.append(KV("IP publique", corps.strip()))
        except Exception:
            out.append(BAD("IP publique", "introuvable (pas d'accès à Internet ?)."))
    out.append(NOTE("L'IP publique est celle que voient les sites. Avec un VPN, c'est celle du VPN."))
    return out


def ping_tcp(cible, nb=4):
    """« Ping » en ouvrant une connexion (ports 443 puis 80) et en chronométrant : marche
    même quand le vrai ping (ICMP) n'est pas permis ou est bloqué en route."""
    hote = R._hote_propre(cible)
    if not hote:
        return [BAD("Ping", "donne une adresse ou un domaine.")]
    ip = hote if R._est_ip(hote) else R._resoudre(hote)
    out = [SEP("Ping · " + hote)]
    if not ip:
        return out + [BAD("Ping", "adresse introuvable (faute de frappe, ou pas d'Internet ?).")]
    if ip != hote:
        out.append(KV("Adresse IP", ip))
    temps, port_ok = [], None
    for port in (443, 80):
        for _ in range(nb):
            t0 = time.perf_counter()
            try:
                with socket.create_connection((ip, port), timeout=3):
                    temps.append((time.perf_counter() - t0) * 1000)
            except OSError:
                pass
        if temps:
            port_ok = port
            break
    if not temps:
        return out + [BAD("Réponse", "aucune réponse (appareil éteint, ou il bloque les connexions).")]
    out.append(KV("Temps moyen", f"{sum(temps) / len(temps):.0f} ms"))
    out.append(KV("Min · max", f"{min(temps):.0f} ms · {max(temps):.0f} ms"))
    out.append(KV("Réponses", f"{len(temps)} sur {nb}"))
    out.append(OK("L'hôte répond."))
    out.append(NOTE(f"Mesuré en ouvrant une connexion (port {port_ok}) : le ping classique "
                    "n'a pas répondu ici."))
    return out


def ping(cible):
    """Vrai ping si le téléphone le permet, sinon ping par connexion."""
    try:
        res = R.ping(cible, nb=4)
        if any(e[0] == "ok" for e in res):
            return res
    except Exception:
        pass
    return ping_tcp(cible)


_TYPES_DNS = [("A", 1), ("AAAA", 28), ("CNAME", 5), ("MX", 15), ("NS", 2), ("TXT", 16),
              ("SOA", 6), ("CAA", 257)]
_SERVEURS_DOH = ("https://dns.google/resolve?name={}&type={}",
                 "https://cloudflare-dns.com/dns-query?name={}&type={}")


def _doh(nom, typ, num):
    """Une question DNS posée en HTTPS (Android n'a pas « dig »). Liste des réponses."""
    derniere = None
    for modele in _SERVEURS_DOH:
        url = modele.format(urllib.parse.quote(nom), typ)
        req = urllib.request.Request(url, headers={"Accept": "application/dns-json",
                                                   "User-Agent": R.AGENT})
        try:
            with urllib.request.urlopen(req, timeout=R.DELAI) as r:
                d = json.loads(r.read().decode("utf-8", "replace"))
            return [a.get("data", "") for a in d.get("Answer", []) if a.get("type") == num]
        except Exception as e:
            derniere = e
    raise OSError(derniere or "DNS par HTTPS injoignable")


def dns(cible):
    hote = R._hote_propre(cible)
    if not hote:
        return [BAD("DNS", "donne un domaine (ex : wikipedia.org) ou une IP.")]
    if R._est_ip(hote):
        return R.reverse_dns(hote)
    out = [SEP("DNS · " + hote)]
    with ThreadPoolExecutor(max_workers=len(_TYPES_DNS)) as ex:
        futurs = [(typ, ex.submit(_doh, hote, typ, num)) for typ, num in _TYPES_DNS]
        resultats = []
        echecs = 0
        for typ, f in futurs:
            try:
                resultats.append((typ, f.result()))
            except Exception:
                echecs += 1
    if echecs == len(_TYPES_DNS):              # pas de DNS par HTTPS : le résolveur du téléphone
        try:
            adresses = sorted({i[4][0] for i in socket.getaddrinfo(hote, None)})
        except OSError:
            adresses = []
        for a in adresses:
            out.append(KV("AAAA" if ":" in a else "A", a))
        if not adresses:
            out.append(BAD("DNS", "aucune réponse (domaine inconnu, ou pas d'Internet ?)."))
        return out
    trouve = False
    for typ, valeurs in resultats:
        for v in valeurs:
            trouve = True
            v = v.strip()
            if typ == "TXT":
                v = v.strip('"')
            out.append(KV(typ, v if len(v) <= 160 else v[:160] + "…"))
    if not trouve:
        out.append(BAD("DNS", "aucun enregistrement : ce domaine n'existe pas (ou plus)."))
    return out


def certificat_ssl(cible):
    import ssl
    res = R.info_ssl(cible)
    sortie = []
    for e in res:
        sortie.append(e)
        if e[0] == "kv" and e[1] == "Valide jusqu'au" and e[2]:
            try:
                jours = int((ssl.cert_time_to_seconds(e[2]) - time.time()) // 86400)
                if jours < 0:
                    sortie.append(BAD("Reste", "EXPIRÉ depuis %d jour(s)" % -jours))
                elif jours < 15:
                    sortie.append(BAD("Reste", "%d jour(s) seulement" % jours))
                else:
                    sortie.append(KV("Reste", "%d jours" % jours))
            except Exception:
                pass
    return sortie


def appareils_wifi():
    res = R.scan_reseau_local()
    res.append(NOTE("Android ne laisse pas une appli lire la liste complète du réseau : seuls "
                    "les appareils qui répondent apparaissent, sans leur marque."))
    return res


_CF = "https://speed.cloudflare.com/"


def _telecharger(octets_max, secondes_max):
    req = urllib.request.Request(_CF + "__down?bytes=%d" % octets_max,
                                 headers={"User-Agent": R.AGENT})
    with urllib.request.urlopen(req, timeout=15) as r:
        r.read(1)                              # on ne compte pas l'attente du 1er octet
        t0 = time.perf_counter()
        recu = 0
        while True:
            bloc = r.read(65536)
            if not bloc:
                break
            recu += len(bloc)
            if time.perf_counter() - t0 > secondes_max:
                break
    return recu, max(time.perf_counter() - t0, 1e-3)


def _envoyer(taille):
    donnees = os.urandom(taille)               # aléatoire : impossible à compresser
    req = urllib.request.Request(_CF + "__up", data=donnees, method="POST",
                                 headers={"User-Agent": R.AGENT,
                                          "Content-Type": "application/octet-stream"})
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=40) as r:
        r.read()
    return taille, max(time.perf_counter() - t0, 1e-3)


def test_vitesse():
    out = [SEP("Test de vitesse")]
    lat = []
    try:
        ip = socket.gethostbyname("speed.cloudflare.com")
        for _ in range(5):
            t0 = time.perf_counter()
            with socket.create_connection((ip, 443), timeout=4):
                lat.append((time.perf_counter() - t0) * 1000)
    except OSError:
        pass
    if lat:
        lat.sort()
        out.append(KV("Latence", f"{lat[len(lat) // 2]:.0f} ms"))
    try:
        n, s = _telecharger(40_000_000, 8)
        out.append(KV("Réception", f"{n * 8 / s / 1e6:.1f} Mbit/s".replace(".", ",")))
    except Exception as e:
        out.append(BAD("Réception", f"échec ({e})"))
    try:
        n, s = _envoyer(4_000_000)
        out.append(KV("Envoi", f"{n * 8 / s / 1e6:.1f} Mbit/s".replace(".", ",")))
    except Exception as e:
        out.append(BAD("Envoi", f"échec ({e})"))
    out.append(NOTE("Mesuré avec les serveurs de Cloudflare. Le résultat varie selon l'endroit, "
                    "l'heure et le réseau (Wi-Fi ou 4G/5G)."))
    return out


# ======================================================================= MOTS DE PASSE
MINUS, MAJUS, CHIFFRES = string.ascii_lowercase, string.ascii_uppercase, string.digits
SYMBOLES = "!@#$%&*-_=+?.:;/~"


def generer_mot_de_passe(longueur=16, symboles=True):
    """Aléatoire SÛR (module secrets) ; au moins un caractère de chaque famille."""
    longueur = max(8, min(64, int(longueur)))
    familles = [MINUS, MAJUS, CHIFFRES] + ([SYMBOLES] if symboles else [])
    alphabet = "".join(familles)
    while True:
        mdp = "".join(secrets.choice(alphabet) for _ in range(longueur))
        if all(any(c in f for c in mdp) for f in familles):
            return mdp


# Les plus utilisés (listes publiques), dont beaucoup de français : ils sont testés en premier
# par n'importe quel outil de cassage, donc leur « force » réelle est quasi nulle.
COMMUNS = set("""123456 123456789 12345678 1234567 12345 1234567890 123123 111111 000000 654321
password password1 motdepasse azerty azertyuiop qwerty qwertyuiop abc123 iloveyou jetaime
soleil marseille doudou loulou chouchou bonjour coucou nicolas camille julien thomas
football psg om admin administrateur welcome letmein dragon monkey master sunshine princess
azerty123 qwerty123 password123 motdepasse1 1q2w3e4r 1qaz2wsx aaaaaa 7777777 superman
batman doudou123 loulou123 chocolat bisous amour toto titi tata vivelavie""".split())

_SUITES = ("abcdefghijklmnopqrstuvwxyz", "azertyuiopqsdfghjklmwxcvbn",
           "qwertyuiopasdfghjklzxcvbnm", "01234567890")


def _contient_suite(bas):
    for s in _SUITES:
        for i in range(len(s) - 3):
            morceau = s[i:i + 4]
            if morceau in bas or morceau[::-1] in bas:
                return True
    return False


def _temps_humain(secondes):
    if secondes < 1:
        return "instantané"
    for limite, diviseur, unite in ((60, 1, "seconde"), (3600, 60, "minute"),
                                    (86400, 3600, "heure"), (31_557_600, 86400, "jour"),
                                    (3_155_760_000, 31_557_600, "an")):
        if secondes < limite:
            n = int(secondes // diviseur)
            return f"{n} {unite}{'s' if n > 1 else ''}"
    return "des siècles"


def force_mot_de_passe(mdp):
    """Estimation LOCALE (rien n'est envoyé) : taille de l'alphabet × longueur, puis on
    retire des points pour ce que les outils de cassage essaient en premier."""
    if not mdp:
        return [BAD("Mot de passe", "tape un mot de passe à tester.")]
    n = len(mdp)
    familles, pool = [], 0
    if any(c in MINUS for c in mdp):
        familles.append("minuscules"); pool += 26
    if any(c in MAJUS for c in mdp):
        familles.append("majuscules"); pool += 26
    if any(c in CHIFFRES for c in mdp):
        familles.append("chiffres"); pool += 10
    if any((not c.isalnum()) and c.isascii() for c in mdp):
        familles.append("symboles"); pool += 33
    if any(not c.isascii() for c in mdp):
        familles.append("accents/autres"); pool += 60
    bits = n * math.log2(max(pool, 2))
    conseils = []
    bas = mdp.lower()
    racine = re.sub(r"[\d\W_]+$", "", bas)          # « Soleil2024! » → « soleil »
    if bas in COMMUNS or racine in COMMUNS:
        bits = min(bits, 12)
        conseils.append("C'est un des mots de passe les plus utilisés : il est dans toutes "
                        "les listes des pirates.")
    if re.search(r"(.)\1\1", mdp):
        bits -= 8
        conseils.append("Évite les caractères répétés (aaa, 111).")
    if _contient_suite(bas):
        bits -= 10
        conseils.append("Évite les suites (1234, abcd, azerty).")
    if re.search(r"(19|20)\d\d", mdp):
        bits -= 6
        conseils.append("Une année (naissance ?) se devine vite.")
    if mdp.isdigit():
        conseils.append("Que des chiffres : c'est le plus rapide à tester.")
    if n < 12:
        conseils.append("Moins de 12 caractères : vise au moins 12, 16 c'est mieux.")
    bits = max(bits, 0)
    secondes = (2 ** bits) / 2 / 1e10              # moitié de l'espace, 10 milliards d'essais/s
    out = [SEP("Force du mot de passe"),
           KV("Longueur", f"{n} caractère{'s' if n > 1 else ''}"),
           KV("Familles", ", ".join(familles) or "—"),
           KV("Solidité", f"environ {bits:.0f} bits")]
    if bits < 28:
        out.append(BAD("Niveau", "TRÈS FAIBLE"))
    elif bits < 36:
        out.append(BAD("Niveau", "FAIBLE"))
    elif bits < 60:
        out.append(KV("Niveau", "MOYEN"))
    elif bits < 80:
        out.append(OK("Niveau : FORT"))
    else:
        out.append(OK("Niveau : TRÈS FORT"))
    out.append(KV("Temps pour le casser*", _temps_humain(secondes)))
    for c in conseils:
        out.append(NOTE("- " + c))
    out.append(NOTE("* par un ordinateur puissant qui teste 10 milliards d'essais par seconde. "
                    "Calcul fait sur le téléphone : rien n'est envoyé."))
    return out


def fuite_mot_de_passe(mdp):
    res = R.fuite_mot_de_passe(mdp)
    return [BAD("Vérification", "service injoignable (pas d'Internet ?). Réessaie plus tard.")
            if e[0] == "bad" and e[1] == "Vérification" else e for e in res]


# ======================================================================= CARNET SECRET
class Carnet:
    """Notes chiffrées avec TON mot de passe (même chiffrement que le coffre du PC).
    Mot de passe oublié = notes perdues : personne ne peut les récupérer, pas même nous."""
    NOM = "carnet.x4c"

    def __init__(self, dossier):
        self.fichier = os.path.join(dossier, self.NOM)

    def existe(self):
        return os.path.exists(self.fichier)

    def lire(self, mdp):
        """Texte des notes. Lève PermissionError si le mot de passe est faux."""
        import coffre
        with open(self.fichier, "rb") as f:
            brut = f.read()
        try:
            return coffre.dechiffrer_octets(brut, mdp).decode("utf-8")
        except ValueError:
            raise ValueError("Le carnet est abîmé : impossible de le lire.")

    def ecrire(self, texte, mdp):
        import coffre
        brut = coffre.chiffrer_octets(texte.encode("utf-8"), mdp)
        tmp = self.fichier + ".tmp"
        with open(tmp, "wb") as f:
            f.write(brut)
        os.replace(tmp, self.fichier)

    def supprimer(self):
        try:
            os.remove(self.fichier)
        except OSError:
            pass


# ======================================================================= EMPREINTE DE FICHIER
def hacher_chemin(chemin):
    """(nom, taille, sha256 hex) d'un fichier ordinaire (sert sur PC et pour les tests)."""
    h = hashlib.sha256()
    taille = 0
    with open(chemin, "rb") as f:
        for bloc in iter(lambda: f.read(1 << 20), b""):
            h.update(bloc)
            taille += len(bloc)
    return os.path.basename(chemin), taille, h.hexdigest()


_CODE_FICHIER = 4242


def choisir_et_hacher(rappel):
    """Ouvre le sélecteur de fichiers d'Android. Quand la personne a choisi, calcule le
    SHA-256 (dans un fil à part) et appelle rappel(nom, taille, sha256) ; en cas d'échec
    ou d'annulation : rappel(None, None, message). Le calcul se fait côté Java (le fichier
    n'est ni copié ni envoyé : on le lit, c'est tout)."""
    from jnius import autoclass
    from android import activity
    import threading

    Intent = autoclass("android.content.Intent")
    PythonActivity = autoclass("org.kivy.android.PythonActivity")

    def resultat(code, retour, donnees):
        if code != _CODE_FICHIER:
            return
        activity.unbind(on_activity_result=resultat)
        if retour != -1 or donnees is None:                 # -1 = RESULT_OK
            rappel(None, None, "Aucun fichier choisi.")
            return
        texte_uri = donnees.getData().toString()            # passé en texte d'un fil à l'autre
        threading.Thread(target=_hacher_uri, args=(texte_uri, rappel), daemon=True).start()

    activity.bind(on_activity_result=resultat)
    intent = Intent(Intent.ACTION_OPEN_DOCUMENT)
    intent.addCategory(Intent.CATEGORY_OPENABLE)
    intent.setType("*/*")
    PythonActivity.mActivity.startActivityForResult(intent, _CODE_FICHIER)


def _hacher_uri(texte_uri, rappel):
    try:
        from jnius import autoclass
        Uri = autoclass("android.net.Uri")
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Colonnes = autoclass("android.provider.OpenableColumns")
        MessageDigest = autoclass("java.security.MessageDigest")
        DigestInputStream = autoclass("java.security.DigestInputStream")
        FileOutputStream = autoclass("java.io.FileOutputStream")
        FileUtils = autoclass("android.os.FileUtils")
        uri = Uri.parse(texte_uri)
        res = PythonActivity.mActivity.getContentResolver()
        nom, taille = "fichier", -1
        cur = res.query(uri, None, None, None, None)
        if cur is not None:
            if cur.moveToFirst():
                i = cur.getColumnIndex(Colonnes.DISPLAY_NAME)
                if i >= 0:
                    nom = cur.getString(i) or nom
                i = cur.getColumnIndex(Colonnes.SIZE)
                if i >= 0 and not cur.isNull(i):
                    taille = cur.getLong(i)
            cur.close()
        md = MessageDigest.getInstance("SHA-256")
        flux = DigestInputStream(res.openInputStream(uri), md)
        poubelle = FileOutputStream("/dev/null")
        try:
            lu = FileUtils.copy(flux, poubelle)              # Android 10+ : tout lire d'un coup
        finally:
            flux.close()
            poubelle.close()
        if taille < 0:
            taille = lu
        empreinte = bytes(b & 0xFF for b in md.digest()).hex()
        rappel(nom, taille, empreinte)
    except Exception as e:
        rappel(None, None, f"Lecture impossible ({e}).")
    finally:
        try:
            from jnius import detach
            detach()
        except Exception:
            pass


# ======================================================================= TÉLÉPHONE
def _java():
    try:
        from jnius import autoclass
        return autoclass
    except Exception:
        return None


def _lire(chemin):
    try:
        with open(chemin, encoding="ascii", errors="ignore") as f:
            return f.read().strip()
    except OSError:
        return ""


def infos_telephone(dossier):
    out = []
    J = _java()
    ctx = None
    if J:
        try:
            ctx = J("org.kivy.android.PythonActivity").mActivity
        except Exception:
            ctx = None

    # --- appareil ---
    out.append(SEP("Appareil"))
    if J:
        try:
            Build = J("android.os.Build")
            V = J("android.os.Build$VERSION")
            out.append(KV("Modèle", f"{Build.MANUFACTURER.capitalize()} {Build.MODEL}"))
            out.append(KV("Android", f"{V.RELEASE}  (API {V.SDK_INT})"))
            puce = ""
            if V.SDK_INT >= 31:
                try:
                    puce = f"{Build.SOC_MANUFACTURER} {Build.SOC_MODEL}".strip()
                except Exception:
                    puce = ""
            out.append(KV("Puce", puce or Build.HARDWARE))
            patch = V.SECURITY_PATCH or ""
            if patch:
                try:
                    age = (time.time() - time.mktime(time.strptime(patch, "%Y-%m-%d"))) / 86400
                except ValueError:
                    age = 0
                if age > 180:
                    out.append(BAD("Mise à jour sécurité", f"{patch}  (plus de 6 mois : "
                                   "regarde s'il y a une mise à jour)"))
                else:
                    out.append(KV("Mise à jour sécurité", patch))
        except Exception as e:
            out.append(BAD("Appareil", e))
    else:
        import platform
        out.append(KV("Système", platform.platform()))

    # --- processeur ---
    out.append(SEP("Processeur"))
    coeurs = os.cpu_count() or 0
    out.append(KV("Cœurs", coeurs or "?"))
    freqs = []
    for i in range(coeurs):
        v = _lire(f"/sys/devices/system/cpu/cpu{i}/cpufreq/cpuinfo_max_freq")
        if v.isdigit():
            freqs.append(int(v))
    if freqs:
        out.append(KV("Fréquence max", f"{max(freqs) / 1e6:.2f} GHz".replace(".", ",")))

    # --- mémoire ---
    out.append(SEP("Mémoire et stockage"))
    mem = {}
    for ligne in _lire("/proc/meminfo").splitlines():
        k, _, v = ligne.partition(":")
        if v.strip().split() and v.strip().split()[0].isdigit():
            mem[k] = int(v.strip().split()[0]) * 1024
    if mem.get("MemTotal"):
        dispo = mem.get("MemAvailable", mem.get("MemFree", 0))
        out.append(KV("Mémoire vive", f"{_octets(dispo)} libres sur {_octets(mem['MemTotal'])}"))
    try:
        st = os.statvfs(dossier)
        total, libre = st.f_blocks * st.f_frsize, st.f_bavail * st.f_frsize
        out.append(KV("Stockage", f"{_octets(libre)} libres sur {_octets(total)}"))
        if total and libre / total < 0.1:
            out.append(BAD("Stockage", "presque plein (moins de 10 % libre)"))
    except OSError:
        pass

    # --- batterie ---
    out.append(SEP("Batterie"))
    batterie_vue = False
    if J and ctx is not None:
        try:
            IntentFilter = J("android.content.IntentFilter")
            it = ctx.registerReceiver(None, IntentFilter("android.intent.action.BATTERY_CHANGED"))
            if it is not None:
                niveau, echelle = it.getIntExtra("level", -1), it.getIntExtra("scale", 100)
                statut = it.getIntExtra("status", -1)
                branche = it.getIntExtra("plugged", 0)
                temp = it.getIntExtra("temperature", -1000)
                tension = it.getIntExtra("voltage", -1)
                sante = it.getIntExtra("health", 1)
                if niveau >= 0 and echelle > 0:
                    out.append(KV("Niveau", f"{round(niveau * 100 / echelle)} %"))
                etat = {2: "en charge", 3: "sur batterie", 4: "branché, ne charge pas",
                        5: "pleine"}.get(statut, "?")
                source = {1: "secteur", 2: "USB", 4: "sans fil"}.get(branche, "")
                out.append(KV("État", etat + (f" ({source})" if source else "")))
                if temp > -1000:
                    out.append(KV("Température", f"{temp / 10:.1f} °C".replace(".", ",")))
                if tension > 0:
                    out.append(KV("Tension", f"{tension / 1000:.2f} V".replace(".", ",")))
                txt_sante = {2: "bonne", 3: "surchauffe", 4: "morte", 5: "surtension",
                             6: "défaillante", 7: "trop froide"}.get(sante)
                if txt_sante:
                    (out.append(KV("Santé", txt_sante)) if sante == 2
                     else out.append(BAD("Santé", txt_sante)))
                batterie_vue = True
        except Exception as e:
            out.append(BAD("Batterie", e))
    if not batterie_vue and not J:
        for bat in ("BAT0", "BAT1", "battery"):
            cap = _lire(f"/sys/class/power_supply/{bat}/capacity")
            if cap:
                out.append(KV("Niveau", cap + " %"))
                batterie_vue = True
                break
    if not batterie_vue:
        out.append(NOTE("Batterie : information non disponible."))

    # --- écran et durée d'allumage ---
    out.append(SEP("Divers"))
    if J and ctx is not None:
        try:
            dm = ctx.getResources().getDisplayMetrics()
            out.append(KV("Écran", f"{dm.widthPixels} × {dm.heightPixels} px · {dm.densityDpi} dpi"))
        except Exception:
            pass
        try:
            ms = J("android.os.SystemClock").elapsedRealtime()
            out.append(KV("Allumé depuis", _duree(ms / 1000)))
        except Exception:
            pass
    else:
        up = _lire("/proc/uptime").split()
        if up:
            out.append(KV("Allumé depuis", _duree(float(up[0]))))
    ip = R._mon_ip_local()
    out.append(KV("IP sur ton réseau", ip or "pas de connexion"))
    return out
