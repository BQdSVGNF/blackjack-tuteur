"""X4LT · PANEL ADMIN — crée les licences X4LT. HORS LIGNE, zéro serveur.

Comment ça marche :
  · Une clé-licence EST la licence : un petit jeton signé (Ed25519) qui contient le
    pass et sa date de fin. Tu la crées ici, tu l'envoies à la personne, elle la colle.
  · L'outil la vérifie TOUT SEUL sur le PC de la personne, avec ta clé PUBLIQUE
    (embarquée dans l'outil). Aucun serveur, aucune adresse, ton PC n'a pas besoin de
    rester allumé, et rien n'est envoyé nulle part : c'est anonyme.
  · 1 clé = 1 PC : la clé se lie au premier PC qui l'active.
  · Le temps du pass commence à la CRÉATION de la clé (crée-la au moment de la vente).

La clé PRIVÉE (donnees/cle_privee.txt) SIGNE les licences : ne la donne JAMAIS.
Comme tout se vérifie hors ligne, une clé ne peut pas être coupée avant sa date de fin
→ fais des pass courts (24 h, 7 j, 30 j) et recrée une clé à chaque renouvellement.
"""
import json
import os
import secrets
import subprocess
import sys
import time
import zipfile

ICI = os.path.dirname(os.path.abspath(__file__))
for _d in (ICI, os.path.dirname(ICI)):                 # licence.py & co : à côté, ou dossier parent
    if os.path.exists(os.path.join(_d, "licence.py")) and _d not in sys.path:
        sys.path.insert(0, _d)
import ed25519_pur as ed                               # noqa: E402
import licence as L                                    # noqa: E402
import marque                                          # noqa: E402

DONNEES = os.environ.get("X4LT_PANEL_DONNEES") or os.path.join(ICI, "donnees")
PRODUITS = [("x4lt", "X4LT")]          # marques que ce panel peut créer (fsociety retiré)


# =================================================================== la base de licences
class Base:
    def __init__(self, dossier=DONNEES):
        self.dossier = dossier
        os.makedirs(dossier, exist_ok=True)
        self.f_lic = os.path.join(dossier, "licences.json")
        self.f_cle = os.path.join(dossier, "cle_privee.txt")
        self.licences = self._lire(self.f_lic, {})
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
        self._ecrire(self.f_lic, self.licences)

    # ------------------------------------------------------------------ créer / gérer
    def creer(self, produit, duree_s, note=""):
        """Fabrique une clé-licence SIGNÉE (le pass + sa date de fin dedans) et la garde
        dans la liste (pour ta mémoire). Renvoie la clé complète à envoyer."""
        prefixe = marque.MARQUES[produit]["prefixe"]
        t = int(time.time())
        duree_s = int(duree_s)
        fin = (t + duree_s) if duree_s else 0           # 0 = à vie
        ident = secrets.token_hex(5)
        while ident in self.licences:
            ident = secrets.token_hex(5)
        contenu = {"v": 3, "id": ident, "marque": produit, "duree": duree_s, "fin": fin, "emis": t}
        cle = L.fabriquer_cle(contenu, self.secret, prefixe)
        self.licences[ident] = {"marque": produit, "duree": duree_s, "fin": fin,
                                "note": note[:40], "cree": t, "cle": cle}
        self.sauver()
        return cle

    def supprimer(self, ident):
        self.licences.pop(ident, None)
        self.sauver()

    def statut(self, ident):
        r = self.licences[ident]
        if not r["fin"]:
            return "à vie"
        return "expirée" if time.time() > r["fin"] else "valide"

    def reste(self, ident):
        r = self.licences[ident]
        if not r["fin"]:
            return None                                 # à vie
        return max(r["fin"] - time.time(), 0)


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


def _date(t):
    return time.strftime("%d/%m/%Y %H:%M", time.localtime(t)) if t else "—"


def _lire_duree(txt):
    """« 7 », « 7j », « 12h », « 30min », « 1an », « vie » → secondes (0 = à vie), None si illisible."""
    t = txt.lower().replace(" ", "")
    if t in ("vie", "avie", "àvie", "0", "illimite", "illimité"):
        return 0
    try:
        if t.endswith("min") or t.endswith("m"):
            return int(float(t.rstrip("min")) * 60)
        if t.endswith("h"):
            return int(float(t[:-1]) * 3600)
        if t.endswith("an") or t.endswith("ans"):
            return int(float(t.rstrip("ans") or 1) * 365 * 86400)
        if t.endswith("j"):
            t = t[:-1]
        return int(float(t) * 86400)
    except ValueError:
        return None


COUL_STATUT = {"valide": VERT, "à vie": VERT, "expirée": ROUGE}


class Panel:
    def __init__(self):
        if os.name == "nt":
            os.system("")                              # active les couleurs ANSI de la console
            os.system("title X4LT - panel admin")
        self.base = Base()

    # ------------------------------------------------------------------ en-tête
    def entete(self, titre=""):
        _effacer()
        for l in LOGO:
            print("  " + ROUGE + G + l + B)
        print("  " + BLANC + G + "PANEL ADMIN" + B + GRIS + "  ·  licences X4LT  ·  made by CLM" + B)
        n = len(self.base.licences)
        print(f"  {VERT}● hors ligne{B} {GRIS}· clés signées sur CE PC · "
              f"{B}{BLANC}{n} licence{'s' if n != 1 else ''}{B}{GRIS} créée{'s' if n != 1 else ''}{B}")
        print("  " + GRIS + "─" * 70 + B)
        if titre:
            print("  " + BLANC + G + titre + B + "\n")

    # ------------------------------------------------------------------ tableau / choisir
    def tableau(self, ids):
        print(f"  {GRIS}{'n°':>3}  {'pour':<14} {'pass':<15} {'reste':<16} {'statut':<9} "
              f"{'créée le':<16} aperçu de la clé{B}")
        for i, ident in enumerate(ids, 1):
            r = self.base.licences[ident]
            st = self.base.statut(ident)
            reste = self.base.reste(ident)
            if reste is None:
                t_reste, c_reste = "illimité", VERT
            elif reste <= 0:
                t_reste, c_reste = "terminé", ROUGE
            else:
                t_reste, c_reste = L.compte(reste), (JAUNE if reste < 86400 else BLANC)
            apercu = (r.get("cle", "")[:14] + "…") if r.get("cle") else "—"
            print(f"  {BLANC}{i:>3}{B}  {(r['note'] or '—')[:14]:<14} {L.nom_pass(r['duree'])[:15]:<15} "
                  f"{c_reste}{t_reste:<16}{B} {COUL_STATUT.get(st, '')}{st:<9}{B} "
                  f"{GRIS}{_date(r['cree'])[:16]:<16} {apercu}{B}")

    def choisir(self, titre):
        ids = sorted(self.base.licences, key=lambda k: -self.base.licences[k]["cree"])
        self.entete(titre)
        if not ids:
            print(f"  {GRIS}Aucune licence ici.{B}\n")
            _pause()
            return None
        self.tableau(ids)
        print()
        rep = _demander("Numéro (0 = retour)")
        if rep.isdigit() and 1 <= int(rep) <= len(ids):
            return ids[int(rep) - 1]
        return None

    def _choisir_produit(self, invite):
        """Le produit à créer ; s'il n'y a qu'une marque, aucune question posée."""
        if len(PRODUITS) == 1:
            return PRODUITS[0][0]
        for i, (pid, nom) in enumerate(PRODUITS, 1):
            print(f"  {BLANC}[{i}]{B} {nom}")
        p = _demander(invite)
        return PRODUITS[int(p) - 1][0] if (p.isdigit() and 1 <= int(p) <= len(PRODUITS)) else None

    # ------------------------------------------------------------------ créer
    def creer(self):
        self.entete("CRÉER UNE LICENCE")
        produit = self._choisir_produit("Pour quel outil")
        if produit is None:
            return
        durees = [86400, 7 * 86400, 30 * 86400, 90 * 86400, 365 * 86400, 0]
        print()
        for i, s in enumerate(durees, 1):
            print(f"  {BLANC}[{i}]{B} {L.nom_pass(s)}")
        print(f"  {BLANC}[7]{B} pass personnalisé {GRIS}(ex : 30min, 12h, 3j, 45, 2an){B}")
        print(f"  {GRIS}Le temps commence MAINTENANT (à la création). Crée la clé au moment de la vente.{B}")
        d = _demander("Quel pass")
        if d.isdigit() and 1 <= int(d) <= 6:
            duree = durees[int(d) - 1]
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
                subprocess.run(["clip"], input=cle.encode("utf-8"), check=True)
                copie = True
            except Exception:
                pass
        print(f"\n  {VERT}{G}✔ Licence créée{B} {GRIS}({marque.MARQUES[produit]['nom']}, {L.nom_pass(duree)}){B}\n")
        print(f"  {GRIS}La clé (recopie-la EN ENTIER, d'un bloc) :{B}\n")
        print(f"    {BLANC}{cle}{B}\n")
        if copie:
            print(f"  {VERT}(copiée dans le presse-papiers : tu n'as qu'à la coller à la personne){B}")
        print(f"  {GRIS}Elle se vérifie sur le PC de la personne, sans Internet. 1 clé = 1 PC.{B}\n")
        _pause()

    def liste(self):
        self.entete("MES LICENCES")
        ids = sorted(self.base.licences, key=lambda k: -self.base.licences[k]["cree"])
        if not ids:
            print(f"  {GRIS}Aucune licence pour l'instant (menu 1 pour en créer une).{B}\n")
        else:
            self.tableau(ids)
            print(f"\n  {GRIS}Hors ligne, une clé déjà envoyée ne peut pas être annulée : elle marche")
            print(f"  jusqu'à sa date de fin. « Supprimer » l'enlève juste de CETTE liste.{B}\n")
        _pause()

    def revoir(self):
        """Réafficher une clé en entier (pour la renvoyer à quelqu'un)."""
        c = self.choisir("REVOIR / RENVOYER UNE CLÉ")
        if not c:
            return
        r = self.base.licences[c]
        copie = False
        if os.name == "nt":
            try:
                subprocess.run(["clip"], input=r["cle"].encode("utf-8"), check=True)
                copie = True
            except Exception:
                pass
        print(f"\n  {GRIS}{r['note'] or '—'} · {L.nom_pass(r['duree'])} · créée le {_date(r['cree'])}{B}\n")
        print(f"    {BLANC}{r['cle']}{B}\n")
        if copie:
            print(f"  {VERT}(copiée dans le presse-papiers){B}\n")
        _pause()

    def supprimer(self):
        c = self.choisir("SUPPRIMER DE LA LISTE")
        if c and _demander(f"Enlever cette licence de la liste ? (o/n)").lower() == "o":
            self.base.supprimer(c)
            print(f"\n  {VERT}{G}✔ Enlevée de la liste.{B}")
            print(f"  {GRIS}(si la clé a déjà été envoyée, elle continue de marcher jusqu'à sa fin){B}\n")
            _pause()

    def activer_ce_pc(self):
        self.entete("ACTIVER CE PC (pour toi)")
        print(f"  {GRIS}Crée une licence à vie et l'installe directement sur CE PC.{B}\n")
        produit = self._choisir_produit("Quel outil")
        if produit is None:
            return
        cle = self.base.creer(produit, 0, "admin (ce PC)")
        jeton = cle.split(".", 1)[1]
        ok = L.ecrire_fichier({"jeton": jeton, "pc": L.empreinte_pc(),
                               "horloge": int(time.time())}, produit)
        if ok:
            print(f"\n  {VERT}{G}✔ {marque.MARQUES[produit]['nom']} est activé sur ce PC, à vie.{B}")
            print(f"  {GRIS}(marche si l'outil est construit avec la clé publique de ce panel — menu 5){B}\n")
        else:
            print(f"\n  {ROUGE}Impossible d'écrire la licence sur ce PC.{B}\n")
        _pause()

    def desactiver_ce_pc(self):
        self.entete("DÉSACTIVER CE PC (pour toi)")
        print(f"  {GRIS}Enlève la licence de CE PC (le tien) uniquement. Ça ne touche à")
        print(f"  rien d'autre : ni ta liste, ni les clés déjà envoyées aux autres.{B}\n")
        produit = self._choisir_produit("Quel outil")   # même outil que « Activer CE PC »
        if produit is None:
            return
        if not L.lire_fichier(produit).get("jeton"):     # présence du fichier (sans clé publique)
            print(f"  {GRIS}Il n'y a aucune licence sur ce PC pour "
                  f"{marque.MARQUES[produit]['nom']}.{B}\n")
            _pause()
            return
        if _demander("Désactiver la clé de CE PC ? (o/n)").lower() != "o":
            return
        if L.effacer_fichier(produit):
            print(f"\n  {VERT}{G}✔ Licence enlevée de ce PC.{B}")
            print(f"  {GRIS}(tu pourras le réactiver quand tu veux avec « Activer CE PC »){B}\n")
        else:
            print(f"\n  {ROUGE}Impossible d'enlever la licence de ce PC.{B}\n")
        _pause()

    def zips(self):
        self.entete("PRÉPARER LES ZIPS À ENVOYER")
        src = os.path.join(ICI, "clients")
        dst = os.path.join(ICI, "a_envoyer")
        os.makedirs(dst, exist_ok=True)
        cfg = json.dumps({"cle_publique": self.base.public.hex()}, indent=1)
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
            print(f"  {GRIS}Ils contiennent ta clé PUBLIQUE : l'outil s'en sert pour vérifier les clés.{B}")
            print(f"  {GRIS}À faire UNE fois (ou si tu changes de clés). Ensuite, tu n'envoies QUE les clés.{B}\n")
        else:
            print(f"  {ROUGE}Aucun zip dans le dossier « clients ».{B}")
            print(f"  {GRIS}(mets-y X4LT.zip et/ou X4LT_exe.zip, puis relance){B}\n")
        _pause()

    def cles(self):
        self.entete("NOUVELLE PAIRE DE CLÉS")
        print(f"  {GRIS}Clé publique actuelle (empreinte) : {self.base.public.hex()[:16]}…{B}\n")
        print(f"  {ROUGE}Attention : si tu changes de clés, TOUTES les licences déjà envoyées cessent")
        print(f"  de marcher. Il faut refaire « Préparer les zips » (menu 5) et renvoyer les outils.{B}\n")
        if _demander("Tape NOUVELLES CLES pour confirmer") == "NOUVELLES CLES":
            s, _ = ed.nouvelle_cle()
            Base._ecrire(self.base.f_cle, s.hex())
            self.base.secret, self.base.public = s, ed.cle_publique(s)
            print(f"\n  {JAUNE}Fait. Refais « Préparer les zips » (menu 5) et renvoie les outils.{B}\n")
            _pause()

    def boucle(self):
        menu = [("1", "Créer une licence", self.creer),
                ("2", "Mes licences (liste)", self.liste),
                ("3", "Revoir / renvoyer une clé", self.revoir),
                ("4", "Supprimer de la liste", self.supprimer),
                ("5", "Préparer les zips à envoyer", self.zips),
                ("6", "Activer CE PC (pour toi)", self.activer_ce_pc),
                ("7", "Désactiver la clé de CE PC", self.desactiver_ce_pc),
                ("8", "Nouvelle paire de clés", self.cles)]
        while True:
            self.entete()
            for n, nom, _ in menu:
                print(f"  {ROUGE}{G}[{n}]{B} {BLANC}{nom}{B}")
            print(f"  {ROUGE}{G}[0]{B} {GRIS}Quitter{B}\n")
            c = _demander("Ton choix")
            if c in ("0", "q"):
                print(f"\n  {GRIS}goodbye, friend.{B}\n")
                return
            for n, _, f in menu:
                if c == n:
                    f()


if __name__ == "__main__":
    Panel().boucle()
