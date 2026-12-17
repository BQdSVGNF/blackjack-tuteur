"""Outils réseau de X4LT — version multiplateforme, en Python pur.

Rien ici ne vise une personne : ce sont des diagnostics réseau classiques
(ping, DNS, scan de TES ports, réseau local, whois d'un domaine, géo-IP,
en-têtes, SSL) et une vérification DÉFENSIVE de fuite de mot de passe
(le mot de passe ne quitte jamais le PC : on n'envoie qu'un bout de son
empreinte SHA-1, méthode k-anonymat de Have I Been Pwned).

Chaque fonction renvoie une liste d'« éléments » neutres que l'affichage
(fsociety.py) colore selon le thème :
    ("sep", titre)        — sous-titre
    ("kv", clé, valeur)   — une ligne « clé : valeur »
    ("ok", texte)         — ligne verte
    ("bad", clé, valeur)  — ligne rouge (erreur)
    ("note", texte)       — remarque discrète
"""
import json
import re
import socket
import ssl
import subprocess
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

AGENT = "X4LT/1.0 (+outil-reseau)"            # neutre : jamais d'info perso de l'utilisateur
DELAI = 10                                     # secondes, pour les appels Web

# ----- petites fabriques d'éléments -----
def SEP(t):  return ("sep", t)
def KV(k, v): return ("kv", k, "" if v is None else str(v))
def OK(t):   return ("ok", t)
def BAD(k, v): return ("bad", k, str(v))
def NOTE(t): return ("note", t)


# ============================================================ utilitaires
def _est_ip(s):
    for fam in (socket.AF_INET, socket.AF_INET6):
        try:
            socket.inet_pton(fam, s)
            return True
        except OSError:
            pass
    return False


def _hote_propre(s):
    """Enlève http://, le chemin, le port : ne garde que l'hôte."""
    s = (s or "").strip()
    s = re.sub(r"^[a-zA-Z]+://", "", s)
    s = s.split("/")[0].split("\\")[0]
    if s.count(":") == 1:                       # host:port (pas IPv6)
        s = s.split(":")[0]
    return s.strip().strip(".")


def _resoudre(hote):
    """hôte → IP (la première). None si ça échoue."""
    try:
        return socket.gethostbyname(hote)
    except OSError:
        return None


def _http(url, methode="GET", timeout=DELAI):
    """Requête Web simple. Renvoie (code, en-têtes dict, corps str). Lève en cas d'échec."""
    req = urllib.request.Request(url, method=methode, headers={"User-Agent": AGENT,
                                                               "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        corps = r.read(200_000).decode("utf-8", "replace")
        return r.status, dict(r.headers), corps


def _json(url, timeout=DELAI):
    _c, _h, corps = _http(url, timeout=timeout)
    return json.loads(corps)


def _which(prog):
    import shutil
    return shutil.which(prog)


# ============================================================ 1. PING
def ping(cible, nb=4):
    cible = _hote_propre(cible)
    if not cible:
        return [BAD("Ping", "donne une adresse ou un domaine.")]
    import os
    args = (["ping", "-n", str(nb), cible] if os.name == "nt"
            else ["ping", "-c", str(nb), "-w", "8", cible])
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=25,
                           encoding="utf-8", errors="replace")
    except Exception as e:
        return [BAD("Ping", e)]
    out = [SEP("Ping · " + cible)]
    ip = _resoudre(cible)
    if ip and ip != cible:
        out.append(KV("Adresse IP", ip))
    texte = (r.stdout or "") + (r.stderr or "")
    # moyenne (Linux « rtt min/avg/max » ou Windows « Moyenne = »)
    m = re.search(r"=\s*[\d.]+/([\d.]+)/", texte) or re.search(r"[Mm]oy\w*\s*=\s*([\d]+)\s*ms", texte) \
        or re.search(r"Average\s*=\s*([\d]+)\s*ms", texte)
    perte = re.search(r"([\d.]+)%\s*(?:packet loss|perte|lost|perdus)", texte)
    if m:
        out.append(KV("Temps moyen", m.group(1) + " ms"))
    if perte:
        out.append(KV("Perte de paquets", perte.group(1) + " %"))
    tout_perdu = bool(perte) and float(perte.group(1)) >= 100
    if (not m and not perte) or tout_perdu:
        out.append(BAD("Réponse", "l'hôte ne répond pas au ping (ou bloque l'ICMP)."))
    else:
        out.append(OK("L'hôte répond."))
    return out


# ============================================================ 2. DNS
_DNS_TYPES = ["A", "AAAA", "MX", "NS", "TXT", "CNAME", "SOA", "CAA"]


def dns_lookup(domaine):
    domaine = _hote_propre(domaine)
    if not domaine:
        return [BAD("DNS", "donne un domaine (ex : exemple.com).")]
    out = [SEP("DNS · " + domaine)]
    dig = _which("dig")
    trouve = False
    if dig:
        for typ in _DNS_TYPES:
            try:
                r = subprocess.run([dig, "+short", domaine, typ], capture_output=True,
                                   text=True, timeout=8)
                vals = [l.strip() for l in r.stdout.splitlines() if l.strip()]
            except Exception:
                vals = []
            for v in vals:
                trouve = True
                out.append(KV(typ, v))
    else:
        # repli : au moins les adresses, via le résolveur du système
        try:
            infos = socket.getaddrinfo(domaine, None)
            for fam, *_r, sockaddr in {(i[0], i[4]) for i in infos}:
                trouve = True
                out.append(KV("AAAA" if fam == socket.AF_INET6 else "A", sockaddr[0]))
        except OSError:
            pass
        out.append(NOTE("Installe « dnsutils » (dig) pour MX, TXT, NS… : sudo apt install dnsutils"))
    if not trouve:
        out.append(BAD("DNS", "aucun enregistrement (domaine inconnu ?)."))
    return out


def reverse_dns(ip):
    ip = _hote_propre(ip)
    if not _est_ip(ip):
        ip2 = _resoudre(ip)
        if not ip2:
            return [BAD("Reverse DNS", "donne une adresse IP.")]
        ip = ip2
    out = [SEP("Reverse DNS · " + ip)]
    try:
        nom, alias, _ = socket.gethostbyaddr(ip)
        out.append(KV("Nom", nom))
        for a in alias:
            out.append(KV("Alias", a))
    except OSError:
        out.append(BAD("Reverse DNS", "aucun nom associé à cette IP."))
    return out


# ============================================================ 3. SCAN DE PORTS
PORTS_CONNUS = {
    20: "FTP-data", 21: "FTP", 22: "SSH", 23: "Telnet", 25: "SMTP", 53: "DNS",
    67: "DHCP", 80: "HTTP", 110: "POP3", 111: "RPC", 123: "NTP", 135: "MSRPC",
    139: "NetBIOS", 143: "IMAP", 161: "SNMP", 389: "LDAP", 443: "HTTPS",
    445: "SMB", 465: "SMTPS", 587: "SMTP", 631: "IPP", 993: "IMAPS",
    995: "POP3S", 1433: "MSSQL", 1521: "Oracle", 2049: "NFS", 3000: "Dev-HTTP",
    3306: "MySQL", 3389: "RDP", 5432: "PostgreSQL", 5900: "VNC", 6379: "Redis",
    8000: "HTTP-alt", 8080: "HTTP-proxy", 8443: "HTTPS-alt", 9200: "Elastic",
    11211: "Memcached", 27017: "MongoDB", 32400: "Plex",
}


def _test_port(ip, port, timeout=0.7):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(timeout)
    try:
        ouvert = s.connect_ex((ip, port)) == 0
    except OSError:
        ouvert = False
    finally:
        s.close()
    return port if ouvert else None


def scan_ports(cible, ports=None):
    """Scanne les ports TCP d'une machine. À n'utiliser que sur TA machine ou
    une machine pour laquelle tu as l'autorisation (la confirmation est demandée
    côté menu avant d'appeler ça)."""
    hote = _hote_propre(cible)
    ip = hote if _est_ip(hote) else _resoudre(hote)
    if not ip:
        return [BAD("Scan", "cible introuvable.")]
    ports = ports or sorted(PORTS_CONNUS)
    out = [SEP("Scan de ports · " + hote + (f" ({ip})" if ip != hote else ""))]
    ouverts = []
    with ThreadPoolExecutor(max_workers=100) as ex:
        for p in ex.map(lambda pp: _test_port(ip, pp), ports):
            if p:
                ouverts.append(p)
    for p in sorted(ouverts):
        out.append(KV(f"{p}/tcp", PORTS_CONNUS.get(p, "ouvert")))
    if not ouverts:
        out.append(OK("Aucun port ouvert parmi les " + str(len(ports)) + " testés (bon signe)."))
    else:
        out.append(NOTE(f"{len(ouverts)} port(s) ouvert(s) sur {len(ports)} testés."))
    return out


# ============================================================ 4. RÉSEAU LOCAL
def _mon_ip_local():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except OSError:
        return None
    finally:
        s.close()


def _table_arp():
    """IP → MAC depuis le cache ARP (ip neigh / /proc/net/arp)."""
    table = {}
    ipn = _which("ip")
    if ipn:
        try:
            r = subprocess.run([ipn, "neigh"], capture_output=True, text=True, timeout=5)
            for l in r.stdout.splitlines():
                m = re.match(r"(\S+).*?lladdr\s+([0-9a-f:]{17})", l, re.I)
                if m:
                    table[m.group(1)] = m.group(2)
        except Exception:
            pass
    try:
        with open("/proc/net/arp", encoding="utf-8") as f:
            next(f, None)
            for l in f:
                c = l.split()
                if len(c) >= 4 and c[3] != "00:00:00:00:00:00":
                    table[c[0]] = c[3]
    except OSError:
        pass
    return table


def scan_reseau_local():
    ip = _mon_ip_local()
    if not ip:
        return [BAD("Réseau local", "impossible de déterminer ton adresse IP.")]
    base = ip.rsplit(".", 1)[0]
    out = [SEP("Réseau local"), KV("Ton IP", ip), KV("Plage scannée", f"{base}.1 – {base}.254")]
    vivants = []
    with ThreadPoolExecutor(max_workers=120) as ex:
        hotes = [f"{base}.{i}" for i in range(1, 255)]
        for h, p in zip(hotes, ex.map(lambda hh: _test_port(hh, 80, 0.3) or _test_port(hh, 443, 0.3)
                                      or _ping_court(hh), hotes)):
            if p:
                vivants.append(h)
    arp = _table_arp()
    out.append(NOTE(""))
    for h in sorted(vivants, key=lambda x: int(x.split(".")[-1])):
        mac = arp.get(h, "")
        nom = ""
        try:
            nom = socket.gethostbyaddr(h)[0]
        except OSError:
            pass
        out.append(KV(h, (mac + ("  " + nom if nom else "")) if mac or nom else "actif"))
    if not vivants:
        out.append(NOTE("Aucun appareil n'a répondu (certains ignorent le ping / sont pare-feutés)."))
    else:
        out.append(OK(f"{len(vivants)} appareil(s) détecté(s) sur ton réseau."))
    return out


def _ping_court(ip):
    import os
    args = (["ping", "-n", "1", "-w", "400", ip] if os.name == "nt"
            else ["ping", "-c", "1", "-W", "1", ip])
    try:
        ok = subprocess.run(args, capture_output=True, timeout=3).returncode == 0
    except Exception:
        ok = False
    return ip if ok else None


# ============================================================ 5. WHOIS
def whois_domaine(domaine):
    domaine = _hote_propre(domaine)
    if not domaine or "." not in domaine:
        return [BAD("Whois", "donne un domaine (ex : exemple.com).")]
    out = [SEP("Whois · " + domaine)]
    # RDAP d'abord (JSON propre, HTTPS) ; repli sur la commande whois
    try:
        d = _json("https://rdap.org/domain/" + domaine)
        registrar = ""
        for e in d.get("entities", []):
            if "registrar" in e.get("roles", []):
                registrar = _vcard_nom(e) or registrar
        out.append(KV("Domaine", d.get("ldhName", domaine)))
        if registrar:
            out.append(KV("Registrar", registrar))
        for ev in d.get("events", []):
            a = {"registration": "Création", "expiration": "Expiration",
                 "last changed": "Modifié"}.get(ev.get("eventAction", ""), None)
            if a:
                out.append(KV(a, (ev.get("eventDate", "")[:10])))
        ns = [n.get("ldhName", "") for n in d.get("nameservers", [])]
        for n in ns:
            out.append(KV("Serveur DNS", n))
        statut = ", ".join(d.get("status", []))
        if statut:
            out.append(KV("Statut", statut))
        return out
    except Exception:
        pass
    wh = _which("whois")
    if wh:
        try:
            r = subprocess.run([wh, domaine], capture_output=True, text=True, timeout=15)
            for l in r.stdout.splitlines():
                if re.match(r"\s*(Registrar|Creation Date|Registry Expiry|Updated Date|"
                            r"Name Server|Domain Status)\s*:", l, re.I):
                    k, _, v = l.partition(":")
                    out.append(KV(k.strip(), v.strip()))
            if len(out) > 1:
                return out
        except Exception:
            pass
    out.append(BAD("Whois", "aucune donnée (TLD non couvert, ou pas d'accès réseau)."))
    return out


def _vcard_nom(entite):
    try:
        for champ in entite["vcardArray"][1]:
            if champ[0] == "fn":
                return champ[3]
    except (KeyError, IndexError, TypeError):
        pass
    return ""


# ============================================================ 6. GÉO-IP
def geo_ip(cible):
    hote = _hote_propre(cible)
    ip = hote if _est_ip(hote) else _resoudre(hote)
    if not ip:
        return [BAD("Géo-IP", "cible introuvable.")]
    out = [SEP("Géolocalisation IP · " + ip)]
    try:
        d = _json("https://ipwho.is/" + ip)
        if not d.get("success", True):
            return out + [BAD("Géo-IP", d.get("message", "pas de résultat."))]
        out += [KV("Pays", f"{d.get('country','')} ({d.get('country_code','')})"),
                KV("Région", d.get("region", "")),
                KV("Ville", d.get("city", "")),
                KV("Fournisseur", (d.get("connection") or {}).get("isp", "")),
                KV("ASN", (d.get("connection") or {}).get("asn", "")),
                KV("Organisation", (d.get("connection") or {}).get("org", ""))]
        if d.get("latitude") is not None:
            out.append(KV("Coordonnées", f"{d.get('latitude')}, {d.get('longitude')}  (approximatif)"))
        out.append(NOTE("La position est celle du fournisseur d'accès, pas une adresse exacte."))
    except Exception as e:
        out.append(BAD("Géo-IP", e))
    return out


# ============================================================ 7. EN-TÊTES HTTP
def entetes_http(url):
    url = (url or "").strip()
    if not url:
        return [BAD("HTTP", "donne une URL.")]
    if not re.match(r"^[a-zA-Z]+://", url):
        url = "https://" + url
    out = [SEP("En-têtes HTTP · " + url)]
    try:
        code, entetes, _ = _http(url)
        out.append(KV("Code", code))
        for k in ("Server", "Content-Type", "Location", "X-Powered-By",
                  "Strict-Transport-Security", "Content-Security-Policy",
                  "X-Frame-Options", "Set-Cookie", "Via", "CF-RAY"):
            if k in entetes:
                out.append(KV(k, entetes[k][:90]))
    except urllib.error.HTTPError as e:
        out.append(KV("Code", e.code))
        for k, v in list(e.headers.items())[:8]:
            out.append(KV(k, v[:90]))
    except Exception as e:
        out.append(BAD("HTTP", e))
    return out


# ============================================================ 8. VENDOR MAC
def vendor_mac(mac):
    mac = (mac or "").strip()
    if not re.match(r"^[0-9a-fA-F]{2}([:-]?[0-9a-fA-F]{2}){5}$", mac):
        return [BAD("MAC", "format attendu : AA:BB:CC:DD:EE:FF.")]
    out = [SEP("Fabricant (MAC) · " + mac)]
    try:
        _c, _h, corps = _http("https://api.macvendors.com/" + mac)
        out.append(KV("Fabricant", corps.strip()))
    except urllib.error.HTTPError:
        out.append(BAD("MAC", "fabricant inconnu pour ce préfixe."))
    except Exception as e:
        out.append(BAD("MAC", e))
    return out


# ============================================================ 9. SSL / TLS
def info_ssl(hote, port=443):
    hote = _hote_propre(hote)
    if not hote:
        return [BAD("SSL", "donne un domaine.")]
    out = [SEP("Certificat SSL · " + hote)]
    ctx = ssl.create_default_context()
    try:
        with socket.create_connection((hote, port), timeout=DELAI) as sock:
            with ctx.wrap_socket(sock, server_hostname=hote) as ss:
                cert = ss.getpeercert()
                out.append(KV("Protocole", ss.version()))
        sujet = dict(x[0] for x in cert.get("subject", []))
        emett = dict(x[0] for x in cert.get("issuer", []))
        out.append(KV("Délivré à", sujet.get("commonName", "")))
        out.append(KV("Émetteur", emett.get("organizationName", emett.get("commonName", ""))))
        out.append(KV("Valide jusqu'au", cert.get("notAfter", "")))
        alt = [v for t, v in cert.get("subjectAltName", []) if t == "DNS"]
        if alt:
            out.append(KV("Autres noms", ", ".join(alt[:6]) + ("…" if len(alt) > 6 else "")))
        out.append(OK("Certificat valide (vérifié par le système)."))
    except ssl.SSLCertVerificationError as e:
        out.append(BAD("Certificat", "non vérifié : " + str(e.verify_message or e)))
    except Exception as e:
        out.append(BAD("SSL", e))
    return out


# ============================================================ 10. FUITE DE MOT DE PASSE
def fuite_mot_de_passe(mdp):
    """k-anonymat HIBP : on calcule le SHA-1 du mot de passe, on n'envoie que ses
    5 premiers caractères, et on cherche la fin dans la réponse. Le mot de passe
    (et même son empreinte complète) ne quittent JAMAIS le PC."""
    if not mdp:
        return [BAD("Mot de passe", "entre un mot de passe à vérifier.")]
    import hashlib
    sha = hashlib.sha1(mdp.encode("utf-8")).hexdigest().upper()
    prefixe, suffixe = sha[:5], sha[5:]
    out = [SEP("Fuite de mot de passe (anonyme)")]
    try:
        _c, _h, corps = _http("https://api.pwnedpasswords.com/range/" + prefixe,
                              timeout=DELAI)
    except Exception as e:
        return out + [BAD("Vérification", e)]
    n = 0
    for ligne in corps.splitlines():
        suf, _, compte = ligne.partition(":")
        if suf.strip().upper() == suffixe:
            n = int(compte.strip() or 0)
            break
    if n:
        out.append(BAD("Trouvé", f"ce mot de passe apparaît {n:,} fois dans des fuites publiques."
                       .replace(",", " ")))
        out.append(NOTE("Ne l'utilise plus nulle part. Change-le partout où tu t'en sers."))
    else:
        out.append(OK("Ce mot de passe n'apparaît dans aucune fuite connue. Bon signe."))
        out.append(NOTE("Garde quand même un mot de passe différent par site."))
    return out
