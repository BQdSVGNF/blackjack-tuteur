"""X4LT · PANEL ADMIN — crée et gère les licences de fsociety / X4LT, en direct.

  · Créer une licence : produit (fsociety ou X4LT), durée (heures, jours, à vie), pour qui.
  · 1 clé = 1 PC : la clé se lie au premier PC qui l'active. Nouveau PC → nouvelle clé
    (ou « Libérer le PC » pour que la même clé marche ailleurs).
  · En direct : qui est connecté maintenant ; bloquer / débloquer / prolonger à chaud.
  · Le panel est un petit serveur sur TON PC (port 8765). Les outils sur le même Wi-Fi le
    trouvent tout seuls. Depuis Internet : ouvrir le port sur la box (voir LISEZMOI).
  · Si ce PC est éteint, les licences déjà activées marchent jusqu'à leur date de fin.

La clé privée (donnees/cle_privee.txt) SIGNE les licences : ne la donne JAMAIS.
"""
import json
import os
import socket
import subprocess
import sys
import threading
import time
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ICI = os.path.dirname(os.path.abspath(__file__))
for _d in (ICI, os.path.dirname(ICI)):                 # licence.py & co : à côté, ou dossier parent
    if os.path.exists(os.path.join(_d, "licence.py")) and _d not in sys.path:
        sys.path.insert(0, _d)
import ed25519_pur as ed                               # noqa: E402
import licence as L                                    # noqa: E402
import marque                                          # noqa: E402

DONNEES = os.environ.get("X4LT_PANEL_DONNEES") or os.path.join(ICI, "donnees")
PRODUITS = [("fsociety", "fsociety"), ("x4lt", "X4LT")]
EN_LIGNE_S = 200                                       # vu il y a moins de 200 s → « en ligne »


# =================================================================== la base de licences
class Base:
    def __init__(self, dossier=DONNEES):
        self.dossier = dossier
        os.makedirs(dossier, exist_ok=True)
        self.verrou = threading.RLock()
        self.f_lic = os.path.join(dossier, "licences.json")
        self.f_reg = os.path.join(dossier, "reglages.json")
        self.f_cle = os.path.join(dossier, "cle_privee.txt")
        self.licences = self._lire(self.f_lic, {})
        self.reglages = {"port": L.PORT_DEFAUT, "adresses_publiques": []}
        self.reglages.update(self._lire(self.f_reg, {}))
        if not os.path.exists(self.f_cle):              # premier lancement sans clé : on en crée une
            s, _ = ed.nouvelle_cle()
            self._ecrire(self.f_cle, s.hex())
        with open(self.f_cle, encoding="ascii") as f:
            self.secret = bytes.fromhex(f.read().strip())
        self.public = ed.cle_publique(self.secret)

    @staticmethod
    def _lire(chemin, defaut):
        try:
            with open(chemin, encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            return defaut

    @staticmethod
    def _ecrire(chemin, contenu):
        tmp = chemin + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            if isinstance(contenu, str):
                f.write(contenu)
            else:
                json.dump(contenu, f, ensure_ascii=False, indent=1)
        os.replace(tmp, chemin)

    def sauver(self):
        with self.verrou:
            self._ecrire(self.f_lic, self.licences)
            self._ecrire(self.f_reg, self.reglages)

    # ------------------------------------------------------------------ adresses
    def port(self):
        return int(self.reglages.get("port") or L.PORT_DEFAUT)

    def adresses(self):
        p = self.port()
        a = [f"{ip}:{p}" for ip in sorted(L._ips_locales())]
        for x in self.reglages.get("adresses_publiques", []):
            a.append(x if ":" in x else f"{x}:{p}")
        return a

    # ------------------------------------------------------------------ actions admin
    def creer(self, produit, duree_s, note=""):
        prefixe = marque.MARQUES[produit]["prefixe"]
        with self.verrou:
            cle = L.generer_cle(prefixe)
            while cle in self.licences:
                cle = L.generer_cle(prefixe)
            self.licences[cle] = {"marque": produit, "duree": int(duree_s), "note": note[:40],
                                  "cree": int(time.time()), "active_le": None, "fin": None,
                                  "pc": None, "bloquee": False, "vu": None, "version": None}
            self.sauver()
        return cle

    def statut(self, cle):
        r = self.licences[cle]
        t = time.time()
        if r["bloquee"]:
            return "bloquée"
        if r["fin"] and t > r["fin"]:
            return "expirée"
        if not r["pc"]:
            return "pas activée"
        if r["vu"] and t - r["vu"] < EN_LIGNE_S:
            return "en ligne"
        return "hors ligne"

    def bloquer(self, cle, oui=True):
        with self.verrou:
            self.licences[cle]["bloquee"] = bool(oui)
            self.sauver()

    def prolonger(self, cle, duree_s):
        """duree_s > 0 : ajoute ce temps ; 0 : passe la licence à vie."""
        with self.verrou:
            r = self.licences[cle]
            if duree_s == 0:
                r["duree"] = 0
                r["fin"] = 0 if r["active_le"] else None
            elif r["active_le"]:
                if r["fin"]:
                    r["fin"] = int(max(r["fin"], time.time()) + duree_s)
            else:
                if r["duree"]:
                    r["duree"] = int(r["duree"] + duree_s)
            self.sauver()

    def liberer(self, cle):
        with self.verrou:
            self.licences[cle]["pc"] = None
            self.sauver()

    def supprimer(self, cle):
        with self.verrou:
            self.licences.pop(cle, None)
            self.sauver()

    def jeton(self, cle):
        r = self.licences[cle]
        return L.jeton_signer({"v": 1, "cle": cle, "marque": r["marque"], "pc": r["pc"],
                               "fin": r["fin"] or 0, "emis": int(time.time()),
                               "panels": self.adresses()[:5]}, self.secret)

    # ------------------------------------------------------------------ demandes des outils
    def demande(self, action, d):
        cle = L.normaliser(str(d.get("cle", "")))
        pc = str(d.get("pc", ""))[:64]
        if not cle or not pc:
            return {"ok": False, "erreur": "format"}
        with self.verrou:
            r = self.licences.get(cle)
            if r is None:
                return {"ok": False, "erreur": "inconnue"}
            if str(d.get("marque", "")) != r["marque"]:
                return {"ok": False, "erreur": "mauvaise_marque"}
            r["vu"] = int(time.time()) if r["pc"] in (None, pc) else r["vu"]
            if r["bloquee"]:
                return {"ok": False, "erreur": "bloquee"}
            if r["pc"] is None:
                if action != "activer":
                    return {"ok": False, "erreur": "autre_pc"}
                r["pc"] = pc
                if not r["active_le"]:
                    r["active_le"] = int(time.time())
                    r["fin"] = r["active_le"] + r["duree"] if r["duree"] else 0
                r["vu"] = int(time.time())
            elif r["pc"] != pc:
                return {"ok": False, "erreur": "autre_pc"}
            if r["fin"] and time.time() > r["fin"]:
                return {"ok": False, "erreur": "expiree"}
            r["version"] = str(d.get("version", ""))[:16]
            self.sauver()
            return {"ok": True, "jeton": self.jeton(cle)}


# =================================================================== le serveur
class Serveur:
    def __init__(self, base):
        self.base = base
        self.http = None
        self.erreur = ""
        self.compteurs = {}

    def _trop(self, ip):
        t = time.time()
        l = [x for x in self.compteurs.get(ip, []) if t - x < 60]
        l.append(t)
        self.compteurs[ip] = l
        return len(l) > 40

    def demarrer(self):
        base, srv = self.base, self

        class H(BaseHTTPRequestHandler):
            server_version = "x4lt-panel"
            sys_version = ""

            def log_message(self, *a):                 # pas de journal (ni IP, ni rien)
                pass

            def _repondre(self, code, obj):
                b = json.dumps(obj).encode("utf-8")
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(b)))
                self.end_headers()
                self.wfile.write(b)

            def do_GET(self):
                self._repondre(200 if self.path == "/" else 404, {"panel": "x4lt"})

            def do_POST(self):
                if srv._trop(self.client_address[0]):
                    return self._repondre(429, {"ok": False, "erreur": "trop_de_requetes"})
                action = {"/api/activer": "activer", "/api/verifier": "verifier"}.get(self.path)
                n = int(self.headers.get("Content-Length") or 0)
                if not action or n <= 0 or n > 4096:
                    return self._repondre(400, {"ok": False, "erreur": "format"})
                try:
                    d = json.loads(self.rfile.read(n).decode("utf-8"))
                    if not isinstance(d, dict):
                        raise ValueError
                except (ValueError, UnicodeDecodeError):
                    return self._repondre(400, {"ok": False, "erreur": "format"})
                self._repondre(200, base.demande(action, d))

        try:
            self.http = ThreadingHTTPServer(("0.0.0.0", base.port()), H)
            self.http.daemon_threads = True
        except OSError as e:
            self.erreur = f"port {base.port()} occupé ou refusé ({e.strerror or e})"
            return False
        threading.Thread(target=self.http.serve_forever, daemon=True).start()
        threading.Thread(target=self._decouverte, daemon=True).start()
        return True

    def _decouverte(self):
        """Répond aux outils qui cherchent le panel sur le Wi-Fi."""
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            s.bind(("0.0.0.0", self.base.port() + 1))
        except OSError:
            return
        rep = json.dumps({"panel": "x4lt", "port": self.base.port()}).encode("utf-8")
        while self.http:
            try:
                data, a = s.recvfrom(256)
                if data.strip() == L.DECOUVERTE:
                    s.sendto(rep, a)
            except OSError:
                time.sleep(0.5)

    def arreter(self):
        if self.http:
            h, self.http = self.http, None
            h.shutdown()
            h.server_close()


# =================================================================== l'écran (terminal)
def _rgb(r, g, b):
    return f"\x1b[38;2;{r};{g};{b}m"


ROUGE, BLANC, GRIS, VERT, JAUNE = _rgb(235, 30, 55), _rgb(240, 240, 240), _rgb(120, 120, 128), \
    _rgb(80, 220, 120), _rgb(240, 200, 80)
G, B = "\x1b[1m", "\x1b[0m"
LOGO = [
    "██╗  ██╗██╗  ██╗██╗  ████████╗",
    "╚██╗██╔╝██║  ██║██║  ╚══██╔══╝",
    " ╚███╔╝ ███████║██║     ██║   ",
    " ██╔██╗ ╚════██║██║     ██║   ",
    "██╔╝ ██╗     ██║███████╗██║   ",
    "╚═╝  ╚═╝     ╚═╝╚══════╝╚═╝   ",
]


def _effacer():
    sys.stdout.write("\x1b[2J\x1b[H")
    sys.stdout.flush()


def _demander(q):
    try:
        return input(f"  {ROUGE}{G}›{B} {BLANC}{q} : {B}").strip()
    except (EOFError, KeyboardInterrupt):
        return "0"


def _pause():
    _demander("Entrée pour revenir")


def _duree_texte(s):
    if not s:
        return "à vie"
    if s % 86400 == 0:
        j = s // 86400
        return "1 an" if j == 365 else f"{j} j"
    return f"{s // 3600} h"


def _date(t):
    return time.strftime("%d/%m/%Y %H:%M", time.localtime(t)) if t else "—"


def _il_y_a(t):
    if not t:
        return "jamais"
    s = int(time.time() - t)
    if s < 60:
        return f"il y a {s} s"
    if s < 3600:
        return f"il y a {s // 60} min"
    if s < 86400:
        return f"il y a {s // 3600} h"
    return f"il y a {s // 86400} j"


def _lire_duree(txt):
    """« 7 », « 7j », « 12h », « 1an », « vie » → secondes (0 = à vie), None si illisible."""
    t = txt.lower().replace(" ", "")
    if t in ("vie", "avie", "àvie", "0", "illimite", "illimité"):
        return 0
    try:
        if t.endswith("h"):
            return int(float(t[:-1]) * 3600)
        if t.endswith("an") or t.endswith("ans"):
            return int(float(t.rstrip("ans") or 1) * 365 * 86400)
        if t.endswith("j"):
            t = t[:-1]
        return int(float(t) * 86400)
    except ValueError:
        return None


COUL_STATUT = {"en ligne": VERT, "hors ligne": GRIS, "pas activée": JAUNE, "bloquée": ROUGE,
               "expirée": ROUGE}


class Panel:
    def __init__(self):
        if os.name == "nt":
            os.system("")                              # active les couleurs ANSI de la console
            os.system("title X4LT - panel admin")
        self.base = Base()
        self.serveur = Serveur(self.base)
        self.serveur.demarrer()

    # ------------------------------------------------------------------ en-tête
    def entete(self, titre=""):
        _effacer()
        for l in LOGO:
            print("  " + ROUGE + G + l + B)
        print("  " + BLANC + G + "PANEL ADMIN" + B + GRIS + "  ·  licences fsociety / X4LT  ·  made by CLM" + B)
        n_en_ligne = sum(1 for c in self.base.licences if self.base.statut(c) == "en ligne")
        if self.serveur.http:
            adr = ", ".join(self.base.adresses()[:3]) or f"port {self.base.port()}"
            print(f"  {VERT}● serveur en marche{B} {GRIS}sur {adr}  ·  {B}{BLANC}{n_en_ligne} en ligne{B}")
        else:
            print(f"  {ROUGE}● serveur arrêté{B} {GRIS}{self.serveur.erreur}{B}")
        print("  " + GRIS + "─" * 70 + B)
        if titre:
            print("  " + BLANC + G + titre + B + "\n")

    # ------------------------------------------------------------------ choisir une licence
    def tableau(self, cles):
        print(f"  {GRIS}{'n°':>3}  {'clé':<29} {'produit':<9} {'pour':<14} {'statut':<12} {'durée/fin':<18} contact{B}")
        for i, c in enumerate(cles, 1):
            r = self.base.licences[c]
            st = self.base.statut(c)
            fin = _date(r["fin"])[:10] if r["fin"] else ("à vie" if r["active_le"] else _duree_texte(r["duree"]))
            print(f"  {BLANC}{i:>3}{B}  {BLANC}{c:<29}{B} {marque.MARQUES[r['marque']]['nom']:<9} "
                  f"{(r['note'] or '—')[:14]:<14} {COUL_STATUT.get(st, '')}{st:<12}{B} {fin:<18} "
                  f"{GRIS}{_il_y_a(r['vu']) if r['pc'] else '—'}{B}")

    def choisir(self, titre, filtre=None):
        cles = [c for c in sorted(self.base.licences, key=lambda k: -self.base.licences[k]["cree"])
                if not filtre or filtre(c)]
        self.entete(titre)
        if not cles:
            print(f"  {GRIS}Aucune licence ici.{B}\n")
            _pause()
            return None
        self.tableau(cles)
        print()
        rep = _demander("Numéro (ou début de la clé, 0 = retour)")
        if rep in ("", "0"):
            return None
        if rep.isdigit() and 1 <= int(rep) <= len(cles):
            return cles[int(rep) - 1]
        rep = rep.upper()
        trouve = [c for c in cles if c.replace("-", "").startswith(rep.replace("-", ""))]
        return trouve[0] if len(trouve) == 1 else None

    # ------------------------------------------------------------------ les écrans
    def creer(self):
        self.entete("CRÉER UNE LICENCE")
        for i, (pid, nom) in enumerate(PRODUITS, 1):
            print(f"  {BLANC}[{i}]{B} {nom}")
        p = _demander("Pour quel outil")
        if p not in ("1", "2"):
            return
        produit = PRODUITS[int(p) - 1][0]
        durees = [("1 jour", 86400), ("7 jours", 7 * 86400), ("30 jours", 30 * 86400),
                  ("90 jours", 90 * 86400), ("1 an", 365 * 86400), ("à vie", 0)]
        print()
        for i, (nom, _) in enumerate(durees, 1):
            print(f"  {BLANC}[{i}]{B} {nom}")
        print(f"  {BLANC}[7]{B} autre durée {GRIS}(ex : 12h, 3j, 45, 2an){B}")
        print(f"  {GRIS}La durée commence quand la personne ACTIVE la clé.{B}")
        d = _demander("Durée")
        if d.isdigit() and 1 <= int(d) <= 6:
            duree = durees[int(d) - 1][1]
        elif d == "7":
            duree = _lire_duree(_demander("Combien (12h, 3j, 45, 2an)"))
            if duree is None:
                return
        else:
            return
        note = _demander("Pour qui ? (pseudo, facultatif)")
        cle = self.base.creer(produit, duree, note)
        copie = False
        if os.name == "nt":
            try:
                subprocess.run(["clip"], input=cle.encode("ascii"), check=True)
                copie = True
            except Exception:
                pass
        print(f"\n  {VERT}{G}✔ Licence créée{B} {GRIS}({marque.MARQUES[produit]['nom']}, {_duree_texte(duree)}){B}\n")
        print(f"      {BLANC}{G}{cle}{B}\n")
        if copie:
            print(f"  {GRIS}(copiée dans le presse-papiers : tu n'as qu'à la coller){B}")
        print(f"  {GRIS}Envoie-la à la personne. Elle marchera sur UN seul PC.{B}\n")
        _pause()

    def liste(self):
        self.entete("LICENCES")
        cles = sorted(self.base.licences, key=lambda k: -self.base.licences[k]["cree"])
        if not cles:
            print(f"  {GRIS}Aucune licence pour l'instant (menu 1 pour en créer une).{B}\n")
        else:
            self.tableau(cles)
            print()
        _pause()

    def direct(self):
        """Rafraîchi chaque seconde : qui est connecté. B = bloquer/débloquer, Entrée = retour."""
        touches = _Touches()
        try:
            while True:
                self.entete("EN DIRECT  ·  rafraîchi chaque seconde")
                cles = sorted(self.base.licences, key=lambda k: (self.base.statut(k) != "en ligne",
                                                                 -(self.base.licences[k]["vu"] or 0)))
                cles = [c for c in cles if self.base.licences[c]["pc"]]
                if not cles:
                    print(f"  {GRIS}Aucun outil activé pour l'instant.{B}")
                else:
                    self.tableau(cles[:25])
                print(f"\n  {GRIS}[B] bloquer / débloquer   [Entrée] revenir{B}")
                k = touches.attendre(1.0)
                if k in ("\r", "\n", "\x1b", "0", "q"):
                    return
                if k in ("b", "B") and cles:
                    touches.fermer()
                    rep = _demander("Numéro à bloquer / débloquer")
                    if rep.isdigit() and 1 <= int(rep) <= len(cles[:25]):
                        c = cles[int(rep) - 1]
                        self.base.bloquer(c, not self.base.licences[c]["bloquee"])
                    touches = _Touches()
        finally:
            touches.fermer()

    def bloquer(self):
        c = self.choisir("BLOQUER / DÉBLOQUER")
        if c:
            b = not self.base.licences[c]["bloquee"]
            self.base.bloquer(c, b)
            print(f"\n  {ROUGE if b else VERT}{G}{c} : {'bloquée' if b else 'débloquée'}{B}")
            print(f"  {GRIS}(un outil en ligne le voit au prochain signalement, 90 s max){B}\n")
            _pause()

    def prolonger(self):
        c = self.choisir("PROLONGER / CHANGER LA DURÉE")
        if not c:
            return
        d = _lire_duree(_demander("Ajouter combien (12h, 7j, 30, 1an) — ou « vie » pour à vie"))
        if d is None:
            return
        self.base.prolonger(c, d)
        r = self.base.licences[c]
        fin = _date(r["fin"]) if r["fin"] else ("à vie" if (r["active_le"] or not r["duree"]) else _duree_texte(r["duree"]))
        print(f"\n  {VERT}{G}✔ {c} : {fin}{B}\n")
        _pause()

    def liberer(self):
        c = self.choisir("LIBÉRER LE PC D'UNE LICENCE", lambda k: bool(self.base.licences[k]["pc"]))
        if c and _demander(f"Libérer {c} ? L'ancien PC sera coupé à son prochain contact (o/n)").lower() == "o":
            self.base.liberer(c)
            print(f"\n  {VERT}{G}✔ La clé peut maintenant être activée sur un autre PC.{B}\n")
            _pause()

    def supprimer(self):
        c = self.choisir("SUPPRIMER UNE LICENCE")
        if c and _demander(f"Supprimer {c} définitivement ? (o/n)").lower() == "o":
            self.base.supprimer(c)

    def activer_ce_pc(self):
        self.entete("ACTIVER CE PC (pour toi)")
        print(f"  {GRIS}Crée une licence à vie liée à CE PC et l'installe directement.{B}\n")
        for i, (pid, nom) in enumerate(PRODUITS, 1):
            print(f"  {BLANC}[{i}]{B} {nom}")
        p = _demander("Quel outil")
        if p not in ("1", "2"):
            return
        produit = PRODUITS[int(p) - 1][0]
        cle = self.base.creer(produit, 0, "admin (ce PC)")
        rep = self.base.demande("activer", {"cle": cle, "pc": L.empreinte_pc(), "marque": produit,
                                            "version": L.VERSION})
        ok = rep.get("ok") and L.ecrire_fichier({"cle": cle, "jeton": rep["jeton"],
                                                 "panels": self.base.adresses()[:5]}, produit)
        if ok:
            print(f"\n  {VERT}{G}✔ {marque.MARQUES[produit]['nom']} est activé sur ce PC, à vie.{B}")
            print(f"  {GRIS}(à condition que l'outil soit construit avec la clé publique de ce panel){B}\n")
        else:
            print(f"\n  {ROUGE}Impossible d'écrire la licence sur ce PC.{B}\n")
        _pause()

    def zips(self):
        self.entete("PRÉPARER LES ZIPS À ENVOYER")
        src = os.path.join(ICI, "clients")
        dst = os.path.join(ICI, "a_envoyer")
        os.makedirs(dst, exist_ok=True)
        cfg = json.dumps({"cle_publique": self.base.public.hex(), "panels": self.base.adresses(),
                          "port": self.base.port()}, indent=1)
        faits = []
        for nom in sorted(os.listdir(src)) if os.path.isdir(src) else []:
            if not nom.lower().endswith(".zip"):
                continue
            with zipfile.ZipFile(os.path.join(src, nom)) as zi, \
                    zipfile.ZipFile(os.path.join(dst, nom), "w", zipfile.ZIP_DEFLATED) as zo:
                cible = None
                for it in zi.infolist():
                    if it.filename.endswith("config_licence.json"):
                        cible = it.filename
                        continue
                    zo.writestr(it, zi.read(it.filename))
                zo.writestr(cible or "config_licence.json", cfg)
            faits.append(nom)
        if faits:
            print(f"  {VERT}{G}✔ Prêts dans le dossier a_envoyer :{B} {BLANC}{', '.join(faits)}{B}")
            print(f"  {GRIS}Ils contiennent la clé PUBLIQUE de ce panel et ses adresses :{B}")
            for a in self.base.adresses():
                print(f"     {BLANC}{a}{B}")
            print(f"  {GRIS}Envoie ces zips (pas le panel !) aux personnes.{B}\n")
        else:
            print(f"  {ROUGE}Aucun zip dans le dossier « clients ».{B}\n")
        _pause()

    def reglages(self):
        while True:
            self.entete("RÉGLAGES")
            pub = self.base.reglages.get("adresses_publiques", [])
            print(f"  {BLANC}[1]{B} Port du serveur : {BLANC}{self.base.port()}{B} {GRIS}(découverte Wi-Fi : {self.base.port() + 1}){B}")
            print(f"  {BLANC}[2]{B} Adresse publique (Internet) : {BLANC}{', '.join(pub) or '—'}{B}")
            print(f"      {GRIS}ex : ton IP publique ou un nom DynDNS, + le port {self.base.port()} ouvert sur la box{B}")
            print(f"  {BLANC}[3]{B} Nouvelle paire de clés de signature {GRIS}(coupe TOUTES les licences !){B}")
            print(f"  {BLANC}[0]{B} Retour")
            c = _demander("Ton choix")
            if c == "1":
                p = _demander("Nouveau port (1024-65000)")
                if p.isdigit() and 1024 <= int(p) <= 65000:
                    self.base.reglages["port"] = int(p)
                    self.base.sauver()
                    self.serveur.arreter()
                    self.serveur = Serveur(self.base)
                    self.serveur.demarrer()
            elif c == "2":
                a = _demander("Adresse (vide = effacer)")
                self.base.reglages["adresses_publiques"] = [a] if a else []
                self.base.sauver()
            elif c == "3":
                if _demander("Tape NOUVELLES CLES pour confirmer") == "NOUVELLES CLES":
                    s, _ = ed.nouvelle_cle()
                    Base._ecrire(self.base.f_cle, s.hex())
                    self.base.secret, self.base.public = s, ed.cle_publique(s)
                    print(f"\n  {JAUNE}Fait. Refais « Préparer les zips » et renvoie-les à tout le monde.{B}\n")
                    _pause()
            else:
                return

    def boucle(self):
        menu = [("1", "Créer une licence", self.creer), ("2", "Licences (liste)", self.liste),
                ("3", "En direct (qui est connecté)", self.direct), ("4", "Bloquer / débloquer", self.bloquer),
                ("5", "Prolonger / changer la durée", self.prolonger), ("6", "Libérer le PC d'une licence", self.liberer),
                ("7", "Supprimer une licence", self.supprimer), ("8", "Activer CE PC (pour toi)", self.activer_ce_pc),
                ("9", "Préparer les zips à envoyer", self.zips), ("10", "Réglages", self.reglages)]
        try:
            while True:
                self.entete()
                for n, nom, _ in menu:
                    print(f"  {ROUGE}{G}[{n:>2}]{B} {BLANC}{nom}{B}")
                print(f"  {ROUGE}{G}[ 0]{B} {GRIS}Quitter (le serveur s'arrête){B}\n")
                c = _demander("Ton choix")
                if c in ("0", "q"):
                    break
                for n, _, f in menu:
                    if c == n:
                        f()
        finally:
            self.serveur.arreter()
            print(f"\n  {GRIS}goodbye, friend.{B}\n")


class _Touches:
    """Lecture d'une touche sans bloquer (pour l'écran « en direct »)."""
    def __init__(self):
        self.ancien = None
        if os.name != "nt":
            try:
                import termios
                import tty
                self.ancien = termios.tcgetattr(sys.stdin)
                tty.setcbreak(sys.stdin.fileno())
            except Exception:
                self.ancien = None

    def attendre(self, delai):
        if os.name == "nt":
            import msvcrt
            fin = time.time() + delai
            while time.time() < fin:
                if msvcrt.kbhit():
                    return msvcrt.getwch()
                time.sleep(0.03)
            return None
        import select
        r, _, _ = select.select([sys.stdin], [], [], delai)
        return sys.stdin.read(1) if r else None

    def fermer(self):
        if self.ancien is not None:
            import termios
            termios.tcsetattr(sys.stdin, termios.TCSADRAIN, self.ancien)
            self.ancien = None


if __name__ == "__main__":
    if "--serveur-seul" in sys.argv:                  # sans écran (tests, ou PC dédié)
        b = Base()
        s = Serveur(b)
        if not s.demarrer():
            sys.exit(s.erreur)
        print("panel en marche :", ", ".join(b.adresses()), flush=True)
        try:
            while True:
                time.sleep(3600)
        except KeyboardInterrupt:
            s.arreter()
    else:
        Panel().boucle()
