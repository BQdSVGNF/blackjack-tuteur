# -*- coding: utf-8 -*-
"""X4LT — appli Android (version tactile).

v1.2 : accueil avec le pirate X4LT (œil rouge qui pulse) et trois rayons d'outils :
  · RÉSEAU     — IP, ping, DNS, whois, localisation d'IP, certificat SSL, infos d'un site,
                 ports ouverts de TES appareils, appareils du Wi-Fi, test de vitesse ;
  · SÉCURITÉ   — générateur et test de mot de passe, vérif de fuite (anonyme), carnet
                 secret chiffré, empreinte d'un fichier ;
  · TÉLÉPHONE  — batterie, mémoire, stockage, processeur, version d'Android.

La licence (licence.py, ed25519_pur.py, marque.py, chemins.py) est partagée avec l'outil
PC : même vérification hors ligne. La logique des outils vit dans outils_android.py (sans
Kivy, testable sur PC) ; ici il n'y a que l'affichage."""
import math
import os
import threading

# --- Kivy ---
from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Rectangle
from kivy.graphics.texture import Texture
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget
from kivy.utils import escape_markup, get_color_from_hex as H

VERSION = "1.2"

# --- couleurs X4LT ---
NOIR   = H('#0a0a0cff')
PANEL  = H('#141418ff')
PANEL2 = H('#24242cff')
ROUGE  = H('#e81e37ff')
ROUGE3 = H('#a8142aff')
ROUGE2 = H('#ff5f6eff')
BLANC  = H('#f0f0f2ff')
GRIS   = H('#8a8a92ff')
VERT   = H('#50dc78ff')
POLICE_MONO = "data/fonts/RobotoMono-Regular.ttf"      # fournie avec Kivy

Window.clearcolor = NOIR
Window.softinput_mode = "below_target"                 # le clavier ne cache pas le champ

# --- Serrure Android (clé publique), GRAVÉE EN DUR ---
# Sur Android, les fichiers embarqués (config_licence.json) ne sont pas toujours
# trouvables au bon endroit : on ne dépend donc d'aucun fichier. On force aussi la
# marque x4lt. Comme ça l'appli a toujours sa serrure, même si un fichier manque.
_PUB_HEX = "b8220bcf202fb4ac89d61f4d6a68f41c9e75fcf69de2a1f39e33def86f12ec6e"
import marque as _marque          # noqa: E402
try:
    _marque.ID = "x4lt"
    _marque.M = dict(_marque.MARQUES["x4lt"])
except Exception:
    pass
import licence as _licence         # noqa: E402
_licence.config = lambda: {"public": bytes.fromhex(_PUB_HEX)}

import outils_android as O         # noqa: E402
import reseau as R                 # noqa: E402

O.preparer_https()


# ======================================================================= petites briques
def esc(t):
    return escape_markup(str(t))


def _bouton(texte, couleur=ROUGE, on_press=None, hauteur=54, taille=17, gras=True,
            halign='center'):
    b = Button(text=texte, size_hint_y=None, height=dp(hauteur), markup=True,
               background_normal='', background_down='', background_disabled_normal='',
               background_color=couleur, color=BLANC, disabled_color=GRIS, bold=gras,
               font_size=sp(taille), halign=halign, valign='middle')
    b.bind(size=lambda *a: setattr(b, 'text_size', (b.width - dp(28), None)))
    appuye = PANEL2 if couleur in (PANEL, PANEL2) else ROUGE3
    b.bind(state=lambda inst, v: setattr(inst, 'background_color',
                                         appuye if v == 'down' else couleur))
    if on_press:
        b.bind(on_release=on_press)
    return b


def _label(texte, couleur=BLANC, taille=15, gras=False, halign='left', police=None):
    lb = Label(text=texte, color=couleur, font_size=sp(taille), bold=gras,
               halign=halign, valign='top', markup=True, size_hint_y=None)
    if police:
        lb.font_name = police
    lb.bind(width=lambda *a: setattr(lb, 'text_size', (lb.width, None)),
            texture_size=lambda *a: setattr(lb, 'height', lb.texture_size[1]))
    return lb


def _champ(indice, texte="", mdp=False, hauteur=52, multiligne=False, police=None):
    t = TextInput(hint_text=indice, text=texte, multiline=multiligne, password=mdp,
                  size_hint_y=None, height=dp(hauteur), font_size=sp(15),
                  background_normal='', background_active='',
                  background_color=PANEL, foreground_color=BLANC, cursor_color=ROUGE2,
                  hint_text_color=GRIS, padding=(dp(12), dp(14)), write_tab=False)
    if police:
        t.font_name = police
    return t


def _espace(h):
    return Widget(size_hint_y=None, height=dp(h))


def _trait(couleur=ROUGE, epaisseur=2):
    w = Widget(size_hint_y=None, height=dp(epaisseur))
    with w.canvas:
        Color(*couleur)
        r = Rectangle(pos=w.pos, size=w.size)
    w.bind(pos=lambda *a: setattr(r, 'pos', w.pos), size=lambda *a: setattr(r, 'size', w.size))
    return w


def _ligne(*widgets, hauteur=54):
    b = BoxLayout(size_hint_y=None, height=dp(hauteur), spacing=dp(10))
    for w in widgets:
        b.add_widget(w)
    return b


def _en_fond(travail, fini):
    """Lance travail() dans un fil à part (l'écran ne gèle pas), puis fini(résultat) dans
    le fil de l'affichage. Une exception devient le résultat."""
    def corps():
        try:
            res = travail()
        except Exception as e:                         # noqa: BLE001
            res = e
        finally:
            try:
                from jnius import detach
                detach()
            except Exception:
                pass
        Clock.schedule_once(lambda dt: fini(res), 0)
    threading.Thread(target=corps, daemon=True).start()


def _copier(texte):
    try:
        from kivy.core.clipboard import Clipboard
        Clipboard.copy(texte)
        return True
    except Exception:
        return False


# ======================================================================= le pirate
_TEXTURES = None


def _textures_pirate():
    """Deux calques depuis pirate_data (l'image embarquée dans le code) : les traits blancs
    et l'œil rouge, chacun avec sa transparence. L'œil est animé à part."""
    global _TEXTURES
    if _TEXTURES is None:
        import base64
        import struct
        import zlib
        import pirate_data
        brut = base64.b64decode(pirate_data.DONNEES)
        w, h = struct.unpack("<HH", brut[4:8])
        px = zlib.decompress(brut[8:])
        n = w * h

        def calque(r, g, b, alpha):
            buf = bytearray(n * 4)
            buf[0::4] = bytes([r]) * n
            buf[1::4] = bytes([g]) * n
            buf[2::4] = bytes([b]) * n
            buf[3::4] = alpha
            donnees = bytes(buf)
            t = Texture.create(size=(w, h), colorfmt='rgba')
            t.blit_buffer(donnees, colorfmt='rgba', bufferfmt='ubyte')
            t.flip_vertical()
            t.add_reload_observer(lambda tx: tx.blit_buffer(donnees, colorfmt='rgba',
                                                             bufferfmt='ubyte'))
            return t
        _TEXTURES = (calque(255, 255, 255, px[:n]), calque(232, 30, 55, px[n:2 * n]))
    return _TEXTURES


def _image(texture):
    # pos_hint : dans un FloatLayout, sans lui l'image se place en bas de l'ÉCRAN (0, 0)
    # au lieu de se poser dans sa boîte.
    place = dict(size_hint=(1, 1), pos_hint={'x': 0, 'y': 0})
    try:
        return Image(texture=texture, fit_mode="contain", **place)
    except TypeError:                                  # Kivy < 2.2
        return Image(texture=texture, allow_stretch=True, keep_ratio=True, **place)


# ======================================================================= l'appli
class X4LTApp(App):

    def build(self):
        self.title = "X4LT"
        # Toutes les données (licence, empreinte, carnet) dans le stockage privé de l'appli.
        try:
            os.environ["HOME"] = self.user_data_dir
        except Exception:
            pass
        self.pile = []              # écrans précédents (pour RETOUR)
        self.courant = None
        self._en_quittant = None    # à faire quand on quitte l'écran (ex : fermer le carnet)
        self._anim = None
        self.saisies = {}           # dernière saisie de chaque outil (jamais les mots de passe)
        self._gen = {"long": 16, "sym": True}
        self._carnet_mdp = None
        self._carnet_editeur = None
        self.racine = BoxLayout(orientation='vertical')
        Window.bind(on_keyboard=self._touche)
        import licence
        actif, _c = licence.etat_local()
        self._depart(self._accueil if actif else self._page_activation)
        return self.racine

    def on_pause(self):
        # L'appli passe en arrière-plan (et Android peut la tuer) : on enregistre le carnet
        # s'il est ouvert, sans le fermer (on peut continuer à écrire en revenant).
        if self._carnet_mdp is not None and self._carnet_editeur is not None:
            try:
                self._carnet().ecrire(self._carnet_editeur.text, self._carnet_mdp)
            except Exception:
                pass
        return True

    # ------------------------------------------------------------------ navigation
    def _touche(self, _fenetre, touche, *a):
        if touche == 27:                               # bouton Retour d'Android
            return self._retour()                      # True = on reste dans l'appli
        return False

    def _quitter_ecran(self):
        cb, self._en_quittant = self._en_quittant, None
        if cb:
            cb()

    def _depart(self, fn, *args):
        self._quitter_ecran()
        self.pile = []
        self.courant = (fn, args)
        fn(*args)

    def _aller(self, fn, *args):
        self._quitter_ecran()
        if self.courant:
            self.pile.append(self.courant)
        self.courant = (fn, args)
        fn(*args)

    def _retour(self, *a):
        if not self.pile:
            return False
        self._quitter_ecran()
        self.courant = self.pile.pop()
        fn, args = self.courant
        fn(*args)
        return True

    # ------------------------------------------------------------------ squelettes de page
    def _vider(self):
        if self._anim is not None:
            self._anim.cancel()
            self._anim = None
        self.racine.clear_widgets()

    def _corps(self, haut=6):
        corps = BoxLayout(orientation='vertical', padding=(dp(18), dp(haut), dp(18), dp(28)),
                          spacing=dp(12), size_hint_y=None)
        corps.bind(minimum_height=corps.setter('height'))
        scroll = ScrollView(do_scroll_x=False, bar_width=dp(3), bar_color=ROUGE,
                            bar_inactive_color=PANEL2)
        scroll.add_widget(corps)
        self.racine.add_widget(scroll)
        return corps

    def _entete(self):
        bloc = BoxLayout(orientation='vertical', size_hint_y=None, height=dp(96),
                         padding=(dp(20), dp(14)))
        bloc.add_widget(Label(text="X4LT", color=ROUGE, bold=True, font_size=sp(44),
                              size_hint_y=None, height=dp(56)))
        bloc.add_widget(Label(text="[color=8a8a92]offline  ·  made by CLM[/color]", markup=True,
                              font_size=sp(12), size_hint_y=None, height=dp(20)))
        return bloc

    def _page(self):
        """Page avec le grand en-tête X4LT (écran d'activation)."""
        self._vider()
        self.racine.add_widget(self._entete())
        return self._corps()

    def _page_interne(self, titre):
        """Page d'outil : barre RETOUR + titre, puis zone qui défile."""
        self._vider()
        barre = BoxLayout(size_hint_y=None, height=dp(60), padding=(dp(10), dp(9)),
                          spacing=dp(12))
        b = _bouton("<  RETOUR", PANEL, self._retour, 42, 14)
        b.size_hint_x = None
        b.width = dp(116)
        barre.add_widget(b)
        marque = Label(text="[b]X4LT[/b]", markup=True, color=ROUGE, font_size=sp(20),
                       halign='right', valign='middle')
        marque.bind(size=lambda *a: setattr(marque, 'text_size', marque.size))
        barre.add_widget(marque)
        self.racine.add_widget(barre)
        self.racine.add_widget(_trait(ROUGE3, 1))
        corps = self._corps(14)
        corps.add_widget(_label(esc(titre), ROUGE2, 22, True))
        return corps

    def _pirate(self, hauteur):
        try:
            blanc, rouge = _textures_pirate()
        except Exception:
            return _espace(1)
        boite = FloatLayout(size_hint_y=None, height=hauteur)
        boite.add_widget(_image(blanc))
        oeil = _image(rouge)
        boite.add_widget(oeil)
        etat = {"t": 0.0}

        def pulser(dt):
            etat["t"] += dt
            t = etat["t"]
            battement = 0.5 + 0.5 * math.sin(t * 2 * math.pi / 1.7)
            eclat = 0.25 if (t % 6.0) < 0.12 else 0.0      # petit éclat toutes les 6 s
            oeil.opacity = min(1.0, 0.30 + 0.70 * battement + eclat)
        self._anim = Clock.schedule_interval(pulser, 1 / 30)
        return boite

    def _carte(self, titre, desc, action, hauteur=76, taille=19, halign='center'):
        texte = (f"[b][color=ff5f6e]{esc(titre)}[/color][/b]\n"
                 f"[size={int(sp(12.5))}][color=9a9aa2]{esc(desc)}[/color][/size]")
        return _bouton(texte, PANEL, action, hauteur, taille, gras=False, halign=halign)

    # ------------------------------------------------------------------ activation
    def _page_activation(self, message=None, erreur=False):
        corps = self._page()
        corps.add_widget(_label("ACTIVATION", ROUGE2, 22, True, 'center'))
        corps.add_widget(_label(
            "Colle la clé que l'admin t'a donnée, puis touche ACTIVER.", BLANC, 15))
        corps.add_widget(_label(
            "Ta clé est vérifiée directement sur le téléphone, sans Internet : "
            "rien n'est envoyé nulle part.  ·  1 clé = 1 appareil.", GRIS, 12))
        self.champ = _champ("Colle ta clé ici…")
        corps.add_widget(self.champ)
        corps.add_widget(_ligne(_bouton("COLLER", PANEL, self._coller),
                                _bouton("ACTIVER", ROUGE, self._activer)))
        self.statut = _label(esc(message or ""), ROUGE2 if erreur else VERT, 14, True)
        corps.add_widget(self.statut)
        corps.add_widget(_label(f"serrure {_PUB_HEX[:8]}…  ·  v{VERSION}", GRIS, 10, False,
                                'center'))

    def _coller(self, *a):
        try:
            from kivy.core.clipboard import Clipboard
            texte = (Clipboard.paste() or "").strip()
            if texte:
                self.champ.text = texte
                self.statut.text = ""
            else:
                self._dire("Le presse-papier est vide.", True)
        except Exception:
            self._dire("Impossible de coller — tape la clé à la main.", True)

    def _activer(self, *a):
        import licence
        cle = (self.champ.text or "").strip()
        if not cle:
            self._dire("Colle d'abord ta clé.", True)
            return
        ok, c = licence.activer(cle)
        if ok:
            self._depart(self._accueil, True)
            return
        raisons = {
            "format": "Cette clé n'a pas le bon format. Vérifie que tu l'as collée en entier.",
            "jeton": "Clé invalide (signature non reconnue). Vérifie que la clé a été faite "
                     "pour ANDROID dans le panel.",
            "mauvaise_marque": "Cette clé n'est pas une clé X4LT.",
            "expiree": "Cette clé est déjà expirée.",
        }
        self._dire(raisons.get(c, "Clé refusée.") + "  (code : " + str(c) + ")", True)

    def _dire(self, texte, erreur=False):
        self.statut.color = ROUGE2 if erreur else VERT
        self.statut.text = esc(texte)

    # ------------------------------------------------------------------ accueil
    def _accueil(self, bienvenue=False):
        import licence
        actif, c = licence.etat_local()
        if not actif:
            self._page_activation("Licence terminée ou absente : colle une nouvelle clé.", True)
            return
        if bienvenue:                                  # le « bienvenue » ne s'affiche qu'une fois
            self.courant = (self._accueil, ())
        self._vider()
        corps = self._corps(16)
        corps.add_widget(self._pirate(dp(200)))
        corps.add_widget(Label(text="X4LT", color=ROUGE, bold=True, font_size=sp(46),
                               size_hint_y=None, height=dp(54)))
        corps.add_widget(_label("[color=8a8a92]offline  ·  made by CLM[/color]", GRIS, 12,
                                False, 'center'))
        if bienvenue:
            corps.add_widget(_label("Activé. Bienvenue !", VERT, 15, True, 'center'))
        corps.add_widget(_label(esc(licence.texte_fin(c)), GRIS, 12, False, 'center'))
        corps.add_widget(_espace(2))
        corps.add_widget(self._carte(
            "RÉSEAU", "IP · ping · DNS · whois · SSL · ports · vitesse…",
            lambda *a: self._aller(self._section, "Réseau", "reseau")))
        corps.add_widget(self._carte(
            "SÉCURITÉ", "mots de passe · fuites · carnet secret · empreinte",
            lambda *a: self._aller(self._section, "Sécurité", "securite")))
        corps.add_widget(self._carte(
            "TÉLÉPHONE", "batterie · mémoire · stockage · processeur",
            lambda *a: self._aller(self._ecran_outil, self._outil_telephone())))
        corps.add_widget(_espace(12))
        self.b_desac = _bouton("Désactiver cet appareil", PANEL, self._desactiver, 44, 14)
        corps.add_widget(self.b_desac)
        corps.add_widget(_label(f"v{VERSION}  ·  serrure {_PUB_HEX[:8]}…", GRIS, 10, False,
                                'center'))

    def _desactiver(self, *a):
        if not getattr(self, "_confirme_desac", False):
            self._confirme_desac = True
            self.b_desac.text = "Touche encore pour confirmer (il faudra recoller ta clé)"
            self.b_desac.background_color = ROUGE3

            def annuler(dt):
                self._confirme_desac = False
                try:
                    self.b_desac.text = "Désactiver cet appareil"
                    self.b_desac.background_color = PANEL
                except Exception:
                    pass
            Clock.schedule_once(annuler, 4)
            return
        self._confirme_desac = False
        import licence
        licence.effacer_fichier()
        self._depart(self._page_activation, "Appareil désactivé.", False)

    # ------------------------------------------------------------------ catalogue des outils
    def _outils(self, rayon):
        if rayon == "reseau":
            return [
                dict(id="ip", carte="Ton IP sur le Wi-Fi, ton IP publique et ton opérateur.", titre="Mon adresse IP", fn=O.mon_ip,
                     desc="Ton IP sur le Wi-Fi, ton IP publique (celle que voient les sites) "
                          "et ton opérateur."),
                dict(id="ping", titre="Ping", fn=O.ping, saisie="ex : google.com ou 192.168.1.1",
                     desc="Est-ce qu'un site ou un appareil répond, et en combien de temps."),
                dict(id="dns", carte="Les enregistrements d'un domaine, ou le nom d'une IP.", titre="DNS", fn=O.dns, saisie="ex : wikipedia.org",
                     desc="Les enregistrements d'un domaine (adresses, mail, serveurs…). "
                          "Avec une IP : le nom qui lui correspond."),
                dict(id="whois", titre="Whois d'un domaine", fn=R.whois_domaine,
                     saisie="ex : exemple.fr",
                     desc="Qui gère le nom de domaine, date de création et d'expiration."),
                dict(id="geo", carte="Pays, ville et opérateur approximatifs d'une IP.", titre="Localiser une IP", fn=R.geo_ip, saisie="ex : 8.8.8.8",
                     desc="Pays, ville et opérateur approximatifs d'une IP ou d'un site "
                          "(la position de l'opérateur, jamais une adresse)."),
                dict(id="ssl", titre="Certificat SSL", fn=O.certificat_ssl,
                     saisie="ex : monsite.fr",
                     desc="Le cadenas d'un site : est-il valide, et jusqu'à quand ?"),
                dict(id="http", titre="Infos d'un site", fn=R.entetes_http,
                     saisie="ex : monsite.fr",
                     desc="Type de serveur et protections de sécurité qu'un site annonce."),
                dict(id="ports", carte="Les portes ouvertes sur TES appareils (box, PC…).", titre="Ports ouverts", fn=R.scan_ports,
                     saisie="ex : 192.168.1.1 (ta box)",
                     desc="Les « portes » ouvertes sur un de TES appareils (box, PC, caméra…). "
                          "À utiliser seulement sur tes appareils."),
                dict(id="wifi", carte="Les appareils qui répondent sur ton réseau.", titre="Appareils sur mon Wi-Fi", fn=O.appareils_wifi,
                     desc="Les appareils qui répondent sur ton réseau. Prend ~10 secondes ; "
                          "Android limite ce qu'une appli peut voir."),
                dict(id="vitesse", carte="Latence, réception, envoi (préfère le Wi-Fi).", titre="Test de vitesse", fn=O.test_vitesse,
                     desc="Latence, réception et envoi. Prend ~20 secondes et consomme jusqu'à "
                          "~45 Mo : préfère le Wi-Fi."),
            ]
        return [
            dict(id="gen", titre="Générer un mot de passe", ecran=self._ecran_generateur,
                 desc="Un mot de passe solide et aléatoire, créé sur le téléphone."),
            dict(id="force", titre="Tester un mot de passe", fn=O.force_mot_de_passe,
                 saisie="Tape le mot de passe à tester", mdp=True,
                 carte="Sa solidité et le temps pour le casser.",
                 desc="Estime sa solidité et le temps qu'il faudrait pour le casser. "
                      "C'est une estimation, calculée sur le téléphone : rien n'est envoyé."),
            dict(id="fuite", titre="Mot de passe fuité ?", fn=O.fuite_mot_de_passe,
                 saisie="Tape le mot de passe à vérifier", mdp=True,
                 carte="Est-il dans des fuites publiques ? (vérif anonyme)",
                 desc="Vérifie s'il apparaît dans des fuites publiques. Le mot de passe ne "
                      "quitte jamais le téléphone : seuls 5 caractères de son empreinte "
                      "sont envoyés (méthode anonyme de Have I Been Pwned)."),
            dict(id="carnet", titre="Carnet secret", ecran=self._ecran_carnet,
                 desc="Tes notes, chiffrées avec ton mot de passe."),
            dict(id="empreinte", titre="Empreinte d'un fichier", ecran=self._ecran_empreinte,
                 desc="Vérifie qu'un fichier téléchargé n'a pas été modifié."),
        ]

    def _outil_telephone(self):
        return dict(id="tel", titre="Infos du téléphone", auto=True, bouton="ACTUALISER",
                    fn=lambda: O.infos_telephone(self.user_data_dir),
                    desc="État de ton téléphone, lu directement dessus (rien n'est envoyé).")

    def _section(self, titre, rayon):
        corps = self._page_interne(titre)
        for o in self._outils(rayon):
            if "ecran" in o:
                action = (lambda f: lambda *a: self._aller(f))(o["ecran"])
            else:
                action = (lambda oo: lambda *a: self._aller(self._ecran_outil, oo))(o)
            corps.add_widget(self._carte(o["titre"], o.get("carte", o["desc"]), action, 84, 16,
                                         'left'))

    # ------------------------------------------------------------------ écran d'outil générique
    def _resultats(self, zone, res):
        """Affiche les éléments (sep/kv/ok/bad/note) ; renvoie le texte brut (pour COPIER)."""
        zone.clear_widgets()
        lignes = []
        if isinstance(res, Exception):
            res = [("bad", "Erreur", str(res) or type(res).__name__)]
        for e in res or []:
            sorte = e[0]
            if sorte == "sep":
                zone.add_widget(_espace(4))
                zone.add_widget(_label(esc(e[1]), ROUGE2, 16, True))
                lignes.append("== " + e[1])
            elif sorte == "kv":
                zone.add_widget(_label(f"[color=8a8a92]{esc(e[1])}[/color]   {esc(e[2])}",
                                       BLANC, 14))
                lignes.append(f"{e[1]} : {e[2]}")
            elif sorte == "ok":
                zone.add_widget(_label(esc(e[1]), VERT, 14, True))
                lignes.append(e[1])
            elif sorte == "bad":
                zone.add_widget(_label(f"{esc(e[1])} : {esc(e[2])}", ROUGE2, 14, True))
                lignes.append(f"{e[1]} : {e[2]}")
            elif sorte == "note":
                if e[1]:
                    zone.add_widget(_label(esc(e[1]), GRIS, 12))
                    lignes.append(e[1])
        return "\n".join(lignes)

    def _ecran_outil(self, o):
        corps = self._page_interne(o["titre"])
        corps.add_widget(_label(esc(o["desc"]), GRIS, 13))
        champ = None
        if o.get("saisie"):
            champ = _champ(o["saisie"], "" if o.get("mdp") else self.saisies.get(o["id"], ""),
                           mdp=o.get("mdp", False))
            corps.add_widget(champ)
        b = _bouton(o.get("bouton", "LANCER"), ROUGE)
        if o.get("mdp"):
            def voir(btn):
                champ.password = not champ.password
                btn.text = "CACHER" if not champ.password else "VOIR"
            bv = _bouton("VOIR", PANEL, voir)
            bv.size_hint_x = 0.45
            corps.add_widget(_ligne(b, bv))
        else:
            corps.add_widget(b)
        zone = BoxLayout(orientation='vertical', size_hint_y=None, spacing=dp(7))
        zone.bind(minimum_height=zone.setter('height'))
        corps.add_widget(zone)
        etat = {"texte": ""}
        b_copier = _bouton("COPIER LE RÉSULTAT", PANEL, None, 44, 14)
        b_copier.opacity, b_copier.disabled = 0, True

        def copier(*a):
            if _copier(etat["texte"]):
                b_copier.text = "COPIÉ !"
                Clock.schedule_once(lambda dt: setattr(b_copier, 'text', "COPIER LE RÉSULTAT"), 2)
        b_copier.bind(on_release=copier)
        corps.add_widget(b_copier)

        def lancer(*a):
            arg = None
            if champ is not None:
                arg = champ.text.strip()
                if not arg:
                    zone.clear_widgets()
                    zone.add_widget(_label("Remplis le champ d'abord.", ROUGE2, 14, True))
                    return
                if not o.get("mdp"):
                    self.saisies[o["id"]] = arg
            b.disabled = True
            b.text = "EN COURS…"
            b_copier.opacity, b_copier.disabled = 0, True
            zone.clear_widgets()
            zone.add_widget(_label("En cours…", GRIS, 14))

            def fini(res):
                b.disabled = False
                b.text = o.get("bouton", "RELANCER")
                etat["texte"] = self._resultats(zone, res)
                if etat["texte"]:
                    b_copier.opacity, b_copier.disabled = 1, False
            _en_fond((lambda: o["fn"](arg)) if champ is not None else o["fn"], fini)

        b.bind(on_release=lancer)
        if champ is not None:
            champ.bind(on_text_validate=lancer)
        if o.get("auto"):
            lancer()

    # ------------------------------------------------------------------ générateur
    def _ecran_generateur(self):
        corps = self._page_interne("Générer un mot de passe")
        corps.add_widget(_label("Créé sur le téléphone avec un tirage aléatoire sûr : rien "
                                "n'est envoyé. Garde-le dans ton carnet secret.", GRIS, 13))
        corps.add_widget(_label("Longueur", BLANC, 14, True))
        rangee = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(8))
        corps.add_widget(rangee)
        b_sym = _bouton("", PANEL, None, 46, 14)
        corps.add_widget(b_sym)
        sortie = _champ("", "", hauteur=88, multiligne=True, police=POLICE_MONO)
        sortie.readonly = True
        sortie.font_size = sp(19)
        sortie.halign = 'center'
        corps.add_widget(sortie)
        statut = _label("", VERT, 13, True, 'center')

        def generer(*a):
            sortie.text = O.generer_mot_de_passe(self._gen["long"], self._gen["sym"])
            statut.text = ""

        def dessiner_choix():
            rangee.clear_widgets()
            for n in (12, 16, 20, 32):
                sel = self._gen["long"] == n
                rangee.add_widget(_bouton(str(n), ROUGE if sel else PANEL,
                                          (lambda k: lambda *a: choisir(k))(n), 46, 15))
            b_sym.text = ("Symboles (!@#…) : OUI" if self._gen["sym"]
                          else "Symboles (!@#…) : NON")

        def choisir(n):
            self._gen["long"] = n
            dessiner_choix()
            generer()

        def basculer(*a):
            self._gen["sym"] = not self._gen["sym"]
            dessiner_choix()
            generer()
        b_sym.bind(on_release=basculer)

        def copier(*a):
            statut.text = "Copié !" if _copier(sortie.text) else "Copie impossible."
        corps.add_widget(_ligne(_bouton("GÉNÉRER", ROUGE, generer),
                                _bouton("COPIER", PANEL, copier)))
        corps.add_widget(statut)
        dessiner_choix()
        generer()

    # ------------------------------------------------------------------ carnet secret
    def _carnet(self):
        return O.Carnet(self.user_data_dir)

    def _fermer_carnet(self, attendre=False):
        """Enregistre et oublie le mot de passe (quand on quitte l'écran / met en pause)."""
        mdp, self._carnet_mdp = self._carnet_mdp, None
        ed, self._carnet_editeur = self._carnet_editeur, None
        if mdp is None or ed is None:
            return
        texte = ed.text
        if attendre:
            try:
                self._carnet().ecrire(texte, mdp)
            except Exception:
                pass
        else:
            threading.Thread(target=lambda: self._carnet().ecrire(texte, mdp),
                             daemon=True).start()

    def _ecran_carnet(self, message=None, erreur=False):
        if self._carnet_mdp is not None:
            ed = self._carnet_editeur
            return self._carnet_editeur_page(texte=ed.text if ed is not None else None)
        carnet = self._carnet()
        corps = self._page_interne("Carnet secret")
        corps.add_widget(_label(
            "Tes notes sont chiffrées avec TON mot de passe (même chiffrement que le coffre "
            "du PC) et restent sur le téléphone.", GRIS, 13))
        statut = _label(esc(message or ""), ROUGE2 if erreur else VERT, 14, True)
        if not carnet.existe():
            corps.add_widget(_label("Crée ton carnet", BLANC, 16, True))
            m1 = _champ("Choisis un mot de passe (6 caractères min.)", mdp=True)
            m2 = _champ("Retape-le", mdp=True)
            corps.add_widget(m1)
            corps.add_widget(m2)
            corps.add_widget(_label("Attention : mot de passe oublié = notes perdues. Personne "
                                    "ne peut les récupérer.", ROUGE2, 12))

            def creer(*a):
                if len(m1.text) < 6:
                    statut.color, statut.text = ROUGE2, "6 caractères minimum."
                    return
                if m1.text != m2.text:
                    statut.color, statut.text = ROUGE2, "Les deux mots de passe sont différents."
                    return
                mdp = m1.text
                statut.color, statut.text = GRIS, "Création…"

                def fini(res):
                    if isinstance(res, Exception):
                        statut.color, statut.text = ROUGE2, esc(f"Échec : {res}")
                        return
                    self._carnet_mdp = mdp
                    self._carnet_editeur_page("Carnet créé.")
                _en_fond(lambda: carnet.ecrire("", mdp), fini)
            corps.add_widget(_bouton("CRÉER LE CARNET", ROUGE, creer))
            corps.add_widget(statut)
            return

        corps.add_widget(_label("Carnet verrouillé", BLANC, 16, True))
        m = _champ("Mot de passe du carnet", mdp=True)
        corps.add_widget(m)

        def ouvrir(*a):
            if not m.text:
                return
            mdp = m.text
            statut.color, statut.text = GRIS, "Ouverture…"

            def fini(res):
                if isinstance(res, PermissionError):
                    statut.color, statut.text = ROUGE2, "Mot de passe incorrect."
                elif isinstance(res, Exception):
                    statut.color, statut.text = ROUGE2, esc(str(res))
                else:
                    self._carnet_mdp = mdp
                    self._carnet_editeur_page(texte=res)
            _en_fond(lambda: carnet.lire(mdp), fini)
        m.bind(on_text_validate=ouvrir)
        corps.add_widget(_bouton("OUVRIR", ROUGE, ouvrir))
        corps.add_widget(statut)
        corps.add_widget(_espace(24))
        b_eff = _bouton("Mot de passe oublié ? Effacer le carnet", PANEL, None, 44, 13)

        def effacer(*a):
            if b_eff.text.startswith("Mot de passe"):
                b_eff.text = "Touche encore : TOUTES les notes seront effacées"
                b_eff.background_color = ROUGE3
                return
            carnet.supprimer()
            self._ecran_carnet("Carnet effacé.")
        b_eff.bind(on_release=effacer)
        corps.add_widget(b_eff)

    def _carnet_editeur_page(self, message=None, texte=None):
        corps = self._page_interne("Carnet secret")
        corps.add_widget(_label("Ouvert. Il se referme (et s'enregistre) quand tu quittes "
                                "cet écran.", GRIS, 12))
        ed = _champ("Écris tes notes ici…", texte or "", hauteur=320, multiligne=True)
        self._carnet_editeur = ed
        corps.add_widget(ed)
        statut = _label(esc(message or ""), VERT, 13, True)
        mdp = self._carnet_mdp

        def enregistrer(*a):
            contenu = ed.text
            statut.color, statut.text = GRIS, "Enregistrement…"

            def fini(res):
                if isinstance(res, Exception):
                    statut.color, statut.text = ROUGE2, esc(f"Échec : {res}")
                else:
                    statut.color, statut.text = VERT, "Enregistré (chiffré)."
            _en_fond(lambda: self._carnet().ecrire(contenu, mdp), fini)

        def verrouiller(*a):
            self._en_quittant = None
            self._fermer_carnet(attendre=True)
            self._ecran_carnet("Carnet enregistré et verrouillé.")
        corps.add_widget(_ligne(_bouton("ENREGISTRER", ROUGE, enregistrer),
                                _bouton("VERROUILLER", PANEL, verrouiller)))
        corps.add_widget(statut)
        self._en_quittant = self._fermer_carnet

    # ------------------------------------------------------------------ empreinte de fichier
    def _ecran_empreinte(self):
        corps = self._page_interne("Empreinte d'un fichier")
        corps.add_widget(_label(
            "Calcule l'empreinte SHA-256 d'un fichier du téléphone. Compare-la avec celle "
            "donnée par le site du téléchargement : identique = fichier authentique. Le "
            "fichier n'est ni copié ni envoyé.", GRIS, 13))
        attendu = _champ("Empreinte attendue (facultatif, à coller)")
        corps.add_widget(attendu)
        b = _bouton("CHOISIR UN FICHIER", ROUGE)
        corps.add_widget(b)
        zone = BoxLayout(orientation='vertical', size_hint_y=None, spacing=dp(7))
        zone.bind(minimum_height=zone.setter('height'))
        corps.add_widget(zone)
        etat = {"h": ""}
        b_copier = _bouton("COPIER L'EMPREINTE", PANEL, None, 44, 14)
        b_copier.opacity, b_copier.disabled = 0, True
        b_copier.bind(on_release=lambda *a: _copier(etat["h"]))
        corps.add_widget(b_copier)

        def fini(nom, taille, h):
            b.disabled = False
            if nom is None:
                self._resultats(zone, [("bad", "Fichier", h)])
                return
            etat["h"] = h
            res = [("sep", "Résultat"), ("kv", "Fichier", nom)]
            if taille is not None and taille >= 0:
                res.append(("kv", "Taille", O._octets(taille)))
            res.append(("kv", "SHA-256", h))
            voulu = "".join(attendu.text.split()).lower()
            if voulu:
                res.append(("ok", "IDENTIQUE : c'est bien le bon fichier.") if voulu == h else
                           ("bad", "DIFFÉRENT", "ce n'est PAS le même fichier (ou il a été "
                                                "modifié). Ne l'ouvre pas."))
            self._resultats(zone, res)
            b_copier.opacity, b_copier.disabled = 1, False

        def rappel(nom, taille, h):
            Clock.schedule_once(lambda dt: fini(nom, taille, h), 0)

        def choisir(*a):
            b.disabled = True
            zone.clear_widgets()
            zone.add_widget(_label("Choisis le fichier…", GRIS, 14))
            if O.sur_android():
                try:
                    O.choisir_et_hacher(rappel)
                except Exception as e:                 # noqa: BLE001
                    fini(None, None, f"Sélecteur de fichiers indisponible ({e}).")
            else:                                      # PC (tests) : on prend ce fichier-ci
                _en_fond(lambda: O.hacher_chemin(os.path.abspath(__file__)),
                         lambda r: fini(*r) if not isinstance(r, Exception)
                         else fini(None, None, str(r)))
        b.bind(on_release=choisir)


if __name__ == '__main__':
    X4LTApp().run()
