# -*- coding: utf-8 -*-
"""X4LT — appli Android (version tactile).

Étape 1 : activation hors-ligne (coller la clé, vérifiée sur le téléphone, rien n'est
envoyé nulle part) + écran « activé ». Les outils réseau arrivent à l'étape 2.

Le code de licence (licence.py, ed25519_pur.py, marque.py, chemins.py) est partagé avec
l'outil PC : même vérification, même clé. On range les données dans le stockage privé de
l'appli pour que l'activation et l'empreinte restent stables."""
import os

# --- Kivy ---
from kivy.app import App
from kivy.core.window import Window
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.anchorlayout import AnchorLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView
from kivy.metrics import dp, sp
from kivy.utils import get_color_from_hex as H

# --- couleurs X4LT ---
NOIR   = H('#0a0a0cff')
PANEL  = H('#141418ff')
ROUGE  = H('#e81e37ff')
ROUGE2 = H('#ff5f6eff')
BLANC  = H('#f0f0f2ff')
GRIS   = H('#8a8a92ff')
VERT   = H('#50dc78ff')

Window.clearcolor = NOIR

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


def _bouton(texte, couleur=ROUGE, on_press=None, hauteur=54):
    b = Button(text=texte, size_hint_y=None, height=dp(hauteur),
               background_normal='', background_down='', background_color=couleur,
               color=BLANC, bold=True, font_size=sp(17))
    if on_press:
        b.bind(on_release=on_press)
    return b


def _label(texte, couleur=BLANC, taille=15, gras=False, halign='left'):
    lb = Label(text=texte, color=couleur, font_size=sp(taille), bold=gras,
               halign=halign, valign='top', markup=True, size_hint_y=None)
    lb.bind(width=lambda *a: setattr(lb, 'text_size', (lb.width, None)),
            texture_size=lambda *a: setattr(lb, 'height', lb.texture_size[1]))
    return lb


class X4LTApp(App):

    def build(self):
        self.title = "X4LT"
        # Toutes les données (licence, empreinte) dans le stockage privé de l'appli :
        # écriture garantie, et ça reste pareil à chaque lancement.
        try:
            os.environ["HOME"] = self.user_data_dir
        except Exception:
            pass

        self.racine = BoxLayout(orientation='vertical')
        self._afficher_selon_etat()
        return self.racine

    # ----- décor commun -----
    def _entete(self):
        bloc = BoxLayout(orientation='vertical', size_hint_y=None, height=dp(96),
                         padding=(dp(20), dp(14)))
        titre = Label(text="X4LT", color=ROUGE, bold=True, font_size=sp(44),
                      size_hint_y=None, height=dp(56), halign='center')
        sous = Label(text="[color=8a8a92]offline  ·  made by CLM[/color]", markup=True,
                     font_size=sp(12), size_hint_y=None, height=dp(20), halign='center')
        bloc.add_widget(titre)
        bloc.add_widget(sous)
        return bloc

    def _page(self):
        """Une page vide (en-tête + zone scrollable), prête à remplir."""
        self.racine.clear_widgets()
        self.racine.add_widget(self._entete())
        corps = BoxLayout(orientation='vertical', padding=(dp(20), dp(6), dp(20), dp(20)),
                          spacing=dp(14), size_hint_y=None)
        corps.bind(minimum_height=corps.setter('height'))
        scroll = ScrollView()
        scroll.add_widget(corps)
        self.racine.add_widget(scroll)
        return corps

    # ----- aiguillage -----
    def _afficher_selon_etat(self):
        import licence
        actif, c = licence.etat_local()
        if actif:
            self._page_actif(c)
        else:
            self._page_activation()

    # ----- écran : activation -----
    def _page_activation(self, message=None, erreur=False):
        corps = self._page()
        corps.add_widget(_label("ACTIVATION", ROUGE2, 22, True, 'center'))
        corps.add_widget(_label(
            "Colle la clé que l'admin t'a donnée, puis touche ACTIVER.", BLANC, 15))
        corps.add_widget(_label(
            "Ta clé est vérifiée directement sur le téléphone, sans Internet : "
            "rien n'est envoyé nulle part.  ·  1 clé = 1 appareil.", GRIS, 12))

        self.champ = TextInput(
            hint_text="Colle ta clé ici…", multiline=False,
            size_hint_y=None, height=dp(52), font_size=sp(15),
            background_color=PANEL, foreground_color=BLANC, cursor_color=ROUGE2,
            hint_text_color=GRIS, padding=(dp(12), dp(14)))
        corps.add_widget(self.champ)

        ligne = BoxLayout(size_hint_y=None, height=dp(54), spacing=dp(12))
        ligne.add_widget(_bouton("COLLER", PANEL, self._coller))
        ligne.add_widget(_bouton("ACTIVER", ROUGE, self._activer))
        corps.add_widget(ligne)

        self.statut = _label(message or "", ROUGE2 if erreur else VERT, 14, True)
        corps.add_widget(self.statut)
        corps.add_widget(_label("serrure " + _licence.config()["public"].hex()[:8]
                                + "…  ·  v1.1", GRIS, 10, False, 'center'))

    def _coller(self, *a):
        try:
            from kivy.core.clipboard import Clipboard
            texte = (Clipboard.paste() or "").strip()
            if texte:
                self.champ.text = texte
                self.statut.text = ""
            else:
                self.statut.color = GRIS
                self.statut.text = "Le presse-papier est vide."
        except Exception:
            self.statut.color = GRIS
            self.statut.text = "Impossible de coller — tape la clé à la main."

    def _activer(self, *a):
        import licence
        cle = (self.champ.text or "").strip()
        if not cle:
            self._dire("Colle d'abord ta clé.", True)
            return
        ok, c = licence.activer(cle)
        if ok:
            self._page_actif(c, bienvenue=True)
            return
        raisons = {
            "format": "Cette clé n'a pas le bon format. Vérifie que tu l'as collée en entier.",
            "jeton": "Clé invalide (signature non reconnue).",
            "mauvaise_marque": "Cette clé n'est pas une clé X4LT.",
            "expiree": "Cette clé est déjà expirée.",
        }
        self._dire(raisons.get(c, "Clé refusée.") + "  (code : " + str(c) + ")", True)

    def _dire(self, texte, erreur=False):
        self.statut.color = ROUGE2 if erreur else VERT
        self.statut.text = texte

    # ----- écran : activé -----
    def _page_actif(self, c, bienvenue=False):
        import licence
        corps = self._page()
        corps.add_widget(_label("✓ ACTIVÉ", VERT, 24, True, 'center'))
        if bienvenue:
            corps.add_widget(_label("C'est bon, bienvenue.", BLANC, 15, False, 'center'))
        corps.add_widget(_label("[b]" + licence.texte_fin(c) + "[/b]", BLANC, 17, False, 'center'))

        corps.add_widget(_label(" ", GRIS, 6))
        corps.add_widget(_label(
            "Les outils (réseau…) arrivent dans une prochaine mise à jour de l'appli.",
            GRIS, 13, False, 'center'))

        corps.add_widget(_label(" ", GRIS, 10))
        corps.add_widget(_bouton("Désactiver cet appareil", PANEL, self._desactiver))

    def _desactiver(self, *a):
        import licence
        licence.effacer_fichier()
        self._page_activation(message="Appareil désactivé.", erreur=False)


if __name__ == '__main__':
    X4LTApp().run()
