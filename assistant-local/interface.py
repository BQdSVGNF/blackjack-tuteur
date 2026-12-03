"""Interface console : couleurs, écrans, saisies, l'œil et la pluie de l'accueil.

Fonctionne dans le cmd de Windows 10/11 (couleurs ANSI 24 bits).
Mets la variable d'environnement SANS_ANIMATION=1 pour couper les animations.
"""
import functools
import math
import os
import random
import re
import shutil
import sys
import time

ANIMATIONS = os.environ.get("SANS_ANIMATION") != "1" and sys.stdout.isatty()

CRT = False                # effet scanlines / vieil écran (les petits traits) : coupé par défaut
PLEIN_ECRAN = False        # True : une console classique passe aussi en plein écran (Alt+Entrée) au lancement


# ---------- Couleurs ----------

@functools.lru_cache(maxsize=16384)
def _txt(r, g, b):
    return f"\x1b[38;2;{r};{g};{b}m"


@functools.lru_cache(maxsize=16384)
def _fond(r, g, b):
    return f"\x1b[48;2;{r};{g};{b}m"


RESET = "\x1b[0m"
GRAS = "\x1b[1m"
# ----- Thème « dark / hacker » : fond quasi-noir, néons -----
FOND = _fond(6, 8, 12)             # noir profond légèrement bleuté
TEXTE = _txt(150, 205, 185)        # cyan-vert doux (lisible)
DISCRET = _txt(78, 120, 110)       # gris-vert éteint
VERT = _txt(50, 255, 130)          # vert néon « matrix »
OR = _txt(235, 185, 70)            # ambre
ROUGE = _txt(255, 70, 80)          # rouge néon
BLANC = _txt(235, 245, 240)
CYAN = _txt(60, 230, 230)          # cyan néon
BASE = RESET + FOND + TEXTE        # style « normal »

# Mise à jour SYNCHRONISÉE (DEC mode 2026) : le terminal met en tampon tout ce qui
# arrive entre DÉBUT et FIN et affiche l'image d'UN SEUL COUP → aucune déchirure
# (indispensable sur Windows Terminal pour les animations plein écran). Les
# terminaux qui ne la gèrent pas ignorent simplement ces séquences.
_SYNC_DEBUT = "\x1b[?2026h"
_SYNC_FIN = "\x1b[?2026l"


def _ecrire(s):
    sys.stdout.write(s)
    sys.stdout.flush()


def _dim():
    """Taille RÉELLE du terminal (ignore les variables COLUMNS/LINES figées,
    pour voir les agrandissements de fenêtre en direct)."""
    try:
        s = os.get_terminal_size(sys.stdout.fileno())
        return s.columns, s.lines
    except Exception:
        try:
            s = shutil.get_terminal_size((100, 30))
            return s.columns, s.lines
        except Exception:
            return 100, 30


class _Taille:
    """Petit objet .columns/.lines (compatibilité avec le code existant)."""
    def __init__(self):
        self.columns, self.lines = _dim()


def largeur():
    return _dim()[0]


def effacer():
    """Efface l'écran et remet le curseur en haut."""
    _ecrire(BASE + "\x1b[2J\x1b[H")


def agrandir_fenetre():
    """Agrandit la fenêtre UNIQUEMENT quand c'est sans aucun risque.

    Règle d'or : on ne modifie JAMAIS la taille du buffer de la console. C'est ce
    qui détruisait l'affichage : sous Windows Terminal (même lancé par un simple
    double-clic, où AUCUNE variable d'environnement ne permet de le reconnaître),
    le programme croyait alors disposer d'un écran géant (400×160) et dessinait
    hors de la fenêtre → texte replié, défilement, bouillie.

    Seul cas traité : une VRAIE console Windows classique, reconnue par la classe
    de sa fenêtre (« ConsoleWindowClass ») et visible à l'écran. On la maximise,
    exactement comme un clic sur le bouton « agrandir ». Partout ailleurs (Windows
    Terminal, VS Code, Linux, macOS…) on ne touche à rien : le programme lit la
    taille réelle de la fenêtre et s'y ADAPTE."""
    if os.name != "nt":
        return
    try:
        import ctypes
        k32, u32 = ctypes.windll.kernel32, ctypes.windll.user32
        k32.GetConsoleWindow.restype = ctypes.c_void_p     # poignée complète (64 bits)
        hwnd = k32.GetConsoleWindow()
        if not hwnd:
            return
        h = ctypes.c_void_p(hwnd)
        if not u32.IsWindowVisible(h):
            return                                   # pseudo-fenêtre cachée (terminal moderne)
        classe = ctypes.create_unicode_buffer(64)
        u32.GetClassNameW(h, classe, 64)
        if classe.value != "ConsoleWindowClass":
            return                                   # pas une console classique → on n'y touche pas
        u32.ShowWindow(h, 3)                         # SW_MAXIMIZE (comme le bouton « agrandir »)
        time.sleep(0.15)                             # laisse la console adopter sa nouvelle taille
        if PLEIN_ECRAN:                              # puis plein écran, comme un Alt+Entrée au clavier
            avant = _dim()
            u32.SetForegroundWindow(h)
            time.sleep(0.05)
            for vk, haut in ((0x12, 0), (0x0D, 0), (0x0D, 2), (0x12, 2)):   # Alt↓ Entrée↓ Entrée↑ Alt↑
                u32.keybd_event(vk, 0, haut, 0)
            for _ in range(30):                      # on attend que la taille change (1,5 s max)
                time.sleep(0.05)
                if _dim() != avant:
                    time.sleep(0.25)
                    break
    except Exception:
        pass


_souris_dll = None


def _souris():
    """Position de la souris (Windows) par rapport au centre de l'œil dans la fenêtre :
    (-1..1, -1..1), ou None. Elle sert UNIQUEMENT à faire suivre le regard de l'œil
    d'accueil ; rien n'est enregistré ni envoyé nulle part."""
    global _souris_dll
    if os.name != "nt":
        return None
    try:
        import ctypes
        from ctypes import wintypes
        if _souris_dll is None:
            u = ctypes.WinDLL("user32")              # copie à part : n'altère pas windll.user32
            k = ctypes.WinDLL("kernel32")
            k.GetConsoleWindow.restype = ctypes.c_void_p
            u.GetAncestor.argtypes = [ctypes.c_void_p, wintypes.UINT]
            u.GetAncestor.restype = ctypes.c_void_p
            u.GetWindowRect.argtypes = [ctypes.c_void_p, ctypes.POINTER(wintypes.RECT)]
            _souris_dll = (u, k)
        u, k = _souris_dll
        pt = wintypes.POINT()
        if not u.GetCursorPos(ctypes.byref(pt)):
            return None
        rc = wintypes.RECT()
        hwnd = k.GetConsoleWindow()
        if hwnd:
            hwnd = u.GetAncestor(hwnd, 3) or hwnd    # GA_ROOTOWNER : la vraie fenêtre (Windows Terminal)
        if not (hwnd and u.GetWindowRect(hwnd, ctypes.byref(rc))
                and rc.right - rc.left > 200 and rc.bottom - rc.top > 150):
            rc.left, rc.top = 0, 0                   # sinon : l'écran entier (on est en plein écran)
            rc.right, rc.bottom = u.GetSystemMetrics(0), u.GetSystemMetrics(1)
        w, h = rc.right - rc.left, rc.bottom - rc.top
        if w <= 0 or h <= 0:
            return None
        return ((pt.x - (rc.left + w * 0.5)) / (w * 0.5), (pt.y - (rc.top + h * 0.45)) / (h * 0.5))
    except Exception:
        return None


def initialiser():
    """Active les couleurs et bascule sur un ÉCRAN ALTERNATIF (comme vim/htop) :
    pas d'historique de défilement, donc pas de doublons ni d'intro « scrollable »."""
    if os.name == "nt":
        os.system("")  # active le mode ANSI de la console Windows
    agrandir_fenetre()                          # on ouvre la fenêtre en grand
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stdin.reconfigure(encoding="utf-8")
    except Exception:
        pass
    _ecran_alternatif(True)           # écran alternatif (plein écran figé)
    # coupe tout rapport de souris/molette et le collage encadré : en écran
    # alternatif, la molette enverrait sinon des séquences qui polluent la saisie.
    _ecrire("\x1b[?1000l\x1b[?1002l\x1b[?1003l\x1b[?1006l\x1b[?1015l\x1b[?2004l")
    _ecrire(BASE + "\x1b[2J\x1b[H")


_ecran_alt = False                   # sommes-nous sur l'écran alternatif ?


def _ecran_alternatif(actif):
    """Bascule entre deux écrans du terminal (ne fait rien si on y est déjà) :
      · ALTERNATIF : plein écran FIGÉ, sans historique → accueil, menu ;
      · NORMAL     : le texte DÉFILE et reste dans l'historique → on peut REMONTER à la
                     molette pour relire un long résultat."""
    global _ecran_alt
    if actif == _ecran_alt:
        return
    _ecran_alt = actif
    _ecrire("\x1b[?1049h" if actif else "\x1b[?1049l")


def ecran_defilant():
    """Passe sur l'écran NORMAL (défilant, molette utilisable) et le nettoie. Pour les
    outils qui affichent du texte long (optimisation, coffre…). Le retour au menu
    (afficher_menu) rebascule tout seul sur l'écran alternatif."""
    _ecran_alternatif(False)
    _ecrire(BASE + "\x1b[2J\x1b[H")


def restaurer():
    """Fin propre : on rend le terminal dans son état normal."""
    _ecrire("\x1b[?25h")             # réaffiche le curseur
    _ecrire("\x1b[?1000l\x1b[?1002l\x1b[?1003l\x1b[?1006l\x1b[?1015l\x1b[?2004l")
    if _ecran_alt:                   # écran alternatif : on l'efface puis on le quitte
        _ecrire(BASE + "\x1b[2J\x1b[H")
        _ecran_alternatif(False)
    _ecrire(RESET + "\n")            # écran normal : on laisse la conversation visible


# ---------- Intro animée (étoiles + logo qui brille et dégouline) ----------

def _cacher_curseur():
    _ecrire("\x1b[?25l")


def _montrer_curseur():
    _ecrire("\x1b[?25h")


def _crt(grille, f):
    """Ajoute un effet CRT léger : scanlines fixes (immobiles). Pas de barre
    roulante : elle réémettait des lignes entières à chaque image (coûteux sur
    la console Windows, d'où les ralentissements)."""
    if not CRT or not grille:
        return grille
    H, W = len(grille), len(grille[0])
    scan = _txt(13, 28, 32)
    for y in range(0, H, 3):                     # scanlines discrètes et STABLES
        row = grille[y]
        for x in range(W):
            if row[x][0] == " " and row[x][1] is None:
                row[x] = ("─", scan, None)
    return grille


_crt_f = 0
_intro_offset = 0          # marge gauche pour centrer l'intro dans la fenêtre
_intro_voffset = 0         # marge haute pour centrer l'intro dans la fenêtre


def _rendu_depuis(g, vo=0, ho=0):
    """Image PLEIN ÉCRAN à partir d'une grille FINALE (CRT déjà posé)."""
    dec = " " * ho
    out = ["\x1b[H"]
    for _ in range(vo):                          # lignes vides au-dessus (centrage vertical)
        out.append(BASE + "\x1b[K\n")
    for rangee in g:
        morceaux = [BASE, dec]
        cfg = cbg = None
        for ch, fg, bg in rangee:
            dfg = fg or TEXTE
            dbg = bg or FOND
            if dfg != cfg:
                morceaux.append(dfg); cfg = dfg
            if dbg != cbg:
                morceaux.append(dbg); cbg = dbg
            morceaux.append(ch)
        out.append("".join(morceaux) + BASE + "\x1b[K\n")
    return "".join(out)


_fb_prev = None          # dernier cadre émis (cellules finales), pour le rendu différentiel


def _reinit_cadre():
    """À appeler après un effacement d'écran : le prochain cadre sera plein."""
    global _fb_prev
    _fb_prev = None


def _emettre(grille):
    """Rendu DIFFÉRENTIEL : n'émet que les cellules qui ont changé depuis le dernier
    cadre (repositionnement du curseur). INDISPENSABLE sur la console Windows :
    repeindre tout l'écran en 24 bits à chaque image la fait ramer/figer. Le 1er
    cadre (ou après _reinit_cadre) est plein écran."""
    global _fb_prev, _crt_f
    g = _crt(grille, _crt_f)
    _crt_f += 1
    H = len(g)
    W = len(g[0]) if H else 0
    vo, ho = _intro_voffset, _intro_offset
    if _fb_prev is None or len(_fb_prev) != H or (H and len(_fb_prev[0]) != W):
        _fb_prev = [row[:] for row in g]
        return _SYNC_DEBUT + _rendu_depuis(g, vo, ho) + _SYNC_FIN   # plein écran
    prev = _fb_prev
    out = []
    for y in range(H):
        row = g[y]
        prow = prev[y]
        if row == prow:                          # ligne inchangée → rien à émettre
            continue
        x = 0
        while x < W:
            if row[x] != prow[x]:
                xs = x
                seg = ["\x1b[%d;%dH" % (y + 1 + vo, xs + 1 + ho), BASE]
                cfg = cbg = None
                while x < W and row[x] != prow[x]:
                    ch, fg, bg = row[x]
                    dfg = fg or TEXTE
                    dbg = bg or FOND
                    if dfg != cfg:
                        seg.append(dfg); cfg = dfg
                    if dbg != cbg:
                        seg.append(dbg); cbg = dbg
                    seg.append(ch)
                    x += 1
                out.append("".join(seg))
            else:
                x += 1
    _fb_prev = [row[:] for row in g]
    return (_SYNC_DEBUT + "".join(out) + BASE + _SYNC_FIN) if out else ""


# ---------- Écran d'accueil : un œil détaillé et étiré qui s'ouvre ----------
#
# L'affichage de départ, c'est UNIQUEMENT l'œil (plus détaillé, plus long, plus
# étiré) + un slogan de hacker juste dessous + l'invite « ENTRÉE / ÉCHAP ».
# ENTRÉE → on entre (le menu s'affiche). ÉCHAP → on quitte le programme.

_GARB = "!<>/\\#%&01=?*¦:+"

_SLOGANS = [
    "LA MAISON NE PERD JAMAIS.",
    "JE VOIS DÉJÀ DANS TON JEU.",
    "LA CHANCE EST UNE ILLUSION.",
    "RIEN N'EST LAISSÉ AU HASARD.",
    "LA PARTIE A DÉJÀ COMMENCÉ.",
    "TU AS DÉJÀ PERDU. TU L'IGNORES.",
    "MONTRE-MOI TON JEU.",
]


class _Clavier:
    """Lecture clavier NON bloquante. .get() renvoie 'enter', 'esc' ou None.
    Windows : msvcrt. Linux/Mac : termios en mode cbreak."""
    def __enter__(self):
        self.nt = (os.name == "nt")
        self.ok = False
        self._buf = ""                       # séquence d'échappement en attente (fragment)
        self._esc_hold = 0                   # ESC seul en attente d'une éventuelle suite
        try:
            if self.nt:
                import msvcrt
                self.msvcrt = msvcrt
                self.ok = True
            else:
                import termios, tty
                self.termios = termios
                self.fd = sys.stdin.fileno()
                self.old = termios.tcgetattr(self.fd)
                tty.setcbreak(self.fd)
                self.ok = True
        except Exception:
            self.ok = False
        return self

    def __exit__(self, *a):
        if self.ok and not self.nt:
            try:
                self.termios.tcsetattr(self.fd, self.termios.TCSADRAIN, self.old)
            except Exception:
                pass

    def vider(self):
        """Jette les touches déjà tapées (évite qu'un double appui saute une étape)."""
        if not self.ok:
            return
        try:
            if self.nt:
                while self.msvcrt.kbhit():
                    self.msvcrt.getwch()
            else:
                self.termios.tcflush(self.fd, self.termios.TCIFLUSH)
        except Exception:
            pass

    def _lire_bruts(self):
        """Renvoie les caractères bruts disponibles (non bloquant). Les séquences
        d'échappement (flèches, souris/molette) arrivent en rafale : si les
        données finissent par ESC, on attend ~15 ms la suite pour l'avoir entière
        et pouvoir l'écarter proprement (sinon ses chiffres pollueraient la saisie).
        Côté Windows, les touches spéciales à préfixe \\x00/\\xe0 sont jetées ici."""
        if self.nt:
            def _lot():
                out = []
                while self.msvcrt.kbhit():
                    ch = self.msvcrt.getwch()
                    if ch in ("\x00", "\xe0"):            # flèche/F../Inser… (console héritée)
                        # un préfixe de touche spéciale est TOUJOURS suivi d'un code :
                        # on l'attend (jusqu'à ~40 ms) et on le JETTE, sans se fier à
                        # kbhit() qui peut répondre False juste après le préfixe (sinon
                        # le code — H/P/K/M pour les flèches — polluerait la saisie).
                        for _ in range(40):
                            if self.msvcrt.kbhit():
                                self.msvcrt.getwch()
                                break
                            time.sleep(0.001)
                        continue
                    out.append(ch)
                return "".join(out)
            s = _lot()
            if s.endswith("\x1b"):                        # VT : flèche = ESC [ … ; on attend la fin
                time.sleep(0.015)
                s += _lot()
            return s
        import select
        r, _, _ = select.select([self.fd], [], [], 0)
        if not r:
            return ""
        s = os.read(self.fd, 1024).decode("utf-8", "ignore")
        if s.endswith("\x1b"):
            r2, _, _ = select.select([self.fd], [], [], 0.015)
            if r2:
                s += os.read(self.fd, 1024).decode("utf-8", "ignore")
        return s

    @staticmethod
    def _analyser_echap(s, i):
        """Analyse l'ESC à l'indice i. Renvoie :
        None          -> on ne sait pas encore (séquence incomplète / ESC en fin) ;
        ('esc', j)    -> Échap isolé (le reste du buffer sera lu normalement) ;
        ('seq', j)    -> séquence à JETER (flèche, molette/souris, F.., clavier num.),
                         j = indice juste après. Couvre CSI (ESC [ … octet final
                         0x40-0x7E, rapports souris ESC [ < … M/m inclus) et SS3 (ESC O x)."""
        n = len(s)
        if i + 1 >= n:
            return None                                   # juste ESC pour l'instant
        c = s[i + 1]
        if c == "[":
            if i + 2 < n and s[i + 2] == "M":             # souris X10 : ESC [ M + 3 octets bruts
                return ("seq", i + 6) if i + 5 < n else None
            k = i + 2
            while k < n and "\x20" <= s[k] <= "\x3f":     # paramètres + octets intermédiaires
                k += 1
            if k < n and "\x40" <= s[k] <= "\x7e":        # octet final
                return ("seq", k + 1)
            return None                                   # CSI pas encore complet
        if c == "O":
            return ("seq", i + 3) if i + 2 < n else None
        return ("esc", i + 1)                             # ESC + autre : vrai Échap

    def evenements(self):
        """Lit TOUTES les touches dispo (non bloquant) pour un éditeur de ligne.
        Renvoie une liste d'événements : ('char', c) / ('enter',) / ('back',) /
        ('esc',) / ('ctrl-c',). Flèches et molette sont silencieusement ignorées."""
        evs = []
        if not self.ok:
            return evs
        try:
            nouveau = self._lire_bruts()
        except KeyboardInterrupt:
            raise
        except Exception:
            return evs
        if nouveau:
            self._esc_hold = 0                            # du nouveau est arrivé : on re-décide
        self._buf += nouveau
        s = self._buf
        i, n = 0, len(s)
        while i < n:
            ch = s[i]
            if ch == "\x1b":
                r = self._analyser_echap(s, i)
                if r is None:                             # ESC en fin, ou CSI incomplet
                    if i == n - 1:                        # ESC tout seul au bout
                        if self._esc_hold >= 1:           # resté seul un tour → vrai Échap
                            evs.append(("esc",))
                            i += 1
                            self._esc_hold = 0
                            continue
                        self._esc_hold += 1               # on attend une éventuelle flèche fragmentée
                    break                                 # garde le reste pour le prochain tour
                kind, fin = r
                if kind == "esc":
                    evs.append(("esc",))
                    i += 1                                # le caractère suivant sera lu normalement
                else:
                    i = fin                               # flèche/souris : jetée
                continue
            evs.append(self._classer(ch))
            i += 1
        self._buf = s[i:]
        return evs

    def get(self):
        """Renvoie 'enter', 'esc' ou None (les autres touches et les séquences
        d'échappement sont ignorées)."""
        if not self.ok:
            return None
        res = None
        for ev in self.evenements():
            if ev[0] == "ctrl-c":
                raise KeyboardInterrupt
            if ev[0] in ("enter", "esc"):
                res = ev[0]
        return res

    @staticmethod
    def _classer(ch):
        if ch in ("\r", "\n"):
            return ("enter",)
        if ch in ("\x7f", "\b"):
            return ("back",)
        if ch == "\x1b":
            return ("esc",)
        if ch == "\x03":
            return ("ctrl-c",)
        if ch < " ":
            return ("autre",)
        return ("char", ch)


def _nouvelle_grille(W, H):
    return [[(" ", None, None) for _ in range(W)] for _ in range(H)]


# L'œil est rendu en DEMI-BLOCS « ▀ » : chaque cellule = 2 pixels empilés
# (couleur du haut = avant-plan, couleur du bas = fond). Ça DOUBLE la résolution
# verticale → iris rond, dégradés lisses, bien plus réaliste. Dans cet espace
# « sous-pixel », 1 colonne de large ≈ 1 demi-cellule de haut (quasi carré).
_ASP = 2.05                         # (gardé pour la plongée/zoom)
_FOND_OEIL = (6, 8, 12)             # noir de fond sous l'œil

# --- Palette NOIR & BLANC (argent froid) : l'œil n'est plus rouge mais acier ---
_IRIS_IN = (208, 218, 232)          # cœur de l'iris : argent clair et froid
_IRIS_OUT = (38, 46, 60)            # bord de l'iris (limbe) : ardoise sombre
_PUP = (5, 6, 10)                   # pupille : noir profond
_SCLERE = (224, 230, 239)           # blanc de l'œil (très légèrement bleuté)
_PAUP_HAUT = (33, 36, 45)           # paupière haute (peau dans l'ombre)
_PAUP_BAS = (46, 50, 61)            # paupière basse

# Style de l'œil, modifiable par une appli (fsociety le passe en rouge & blanc) :
#   sang     : force des capillaires rouges sur le blanc de l'œil (0 = aucun)
#   fibres   : part de fibres BLANCHES dans l'iris (0 = aucune)
#   glitch   : parasites rouge/blanc pendant l'attente
OEIL = {
    "sclere": _SCLERE, "paup_haut": _PAUP_HAUT, "paup_bas": _PAUP_BAS,
    "ourlet": ((95, 99, 114), (92, 97, 110)), "fond": _FOND_OEIL,
    "sang": 0.0, "veine": (190, 18, 32), "fibres": 0.0,
    "slogan": (212, 224, 238), "entree": (228, 234, 244), "echap": (208, 120, 120),
    "gris": (116, 126, 140), "glitch": False, "glitch_coul": ((235, 20, 45), (245, 245, 245)),
    # pluie (de la tête de goutte à la fin de la traînée) et « made by » de l'intro pluie
    "pluie": ((255, 255, 255), (200, 210, 225), (140, 150, 168), (80, 88, 102), (40, 44, 54)),
    "signature": (212, 224, 238),
}


def _oeil_geo(W, H):
    """Géométrie de l'œil GÉANT (il remplit l'écran) + lignes slogan / invite.
    Wx = demi-largeur (colonnes), Hy = demi-hauteur (cellules), Ri = rayon
    vertical de l'iris (cellules). L'amande est couplée ~2.5:1 (largeur:hauteur
    visuelle) pour rester naturelle quelle que soit la taille de la fenêtre."""
    if OEIL.get("rendu") == "encre":
        return _encre_geo(W, H)
    cx = W // 2
    cy = int(H * 0.455)
    hy_vert = max(min(cy - 1, (H - cy) - 5), 3)      # place laissée en bas (slogan)
    wx_horiz = max(cx - 3, 12)
    k = 5.0                                           # Wx ≈ 5·Hy → amande allongée
    Hy = max(min(float(hy_vert), wx_horiz / k), 3.0)
    Wx = max(min(float(wx_horiz), k * Hy), 12.0)
    Ri = Hy * 0.98                                    # iris presque aussi haut que l'œil
    r_slogan = min(int(cy + Hy) + 2, H - 3)
    r_invite = min(int(cy + Hy) + 4, H - 1)
    return cx, cy, Wx, Hy, Ri, r_slogan, r_invite


_oeil_seed = 0                                      # fixe les veines pour tout un lancement


def _dessiner_oeil(grille, W, H, ouv, gx, gy, dil, f, veines=1.0, ri_scale=1.0):
    """Œil réaliste GÉANT en demi-blocs « ▀ » (2 sous-pixels par case), v2 :
    · bords LISSÉS (pupille, iris, paupières) ;
    · iris détaillé : fibres sur 2 couches, collerette en zigzag, cryptes, sillons,
      anneau limbique, lumière qui l'éclaire par en bas ;
    · cornée mouillée : reflet de fenêtre (avec sa croisée), reflet secondaire,
      liseré lumineux ; ombre de la paupière sur le globe ;
    · blanc ombré en sphère, coins rosés, larme brillante, veines (selon le style) ;
    · paupières avec pli, bord humide et vrais cils courbés.
    ouv 0→1 ouverture · gx,gy regard · dil pupille · ri_scale taille de l'iris."""
    if OEIL.get("rendu") == "encre":
        return _dessiner_oeil_encre(grille, W, H, ouv, gx, gy, dil, f, veines, ri_scale)
    cx, cy, Wx, Hy, Ri, _, _ = _oeil_geo(W, H)
    cyp = 2.0 * cy                               # centre vertical (sous-pixels)
    Hyp = 2.0 * Hy                               # demi-hauteur de l'ouverture (sous-pixels)
    icx = cx + gx
    icyp = cyp + 2.0 * gy
    Riy = max(2.0 * Ri * ri_scale, 1.0)
    Rix = max(Riy * 1.02, 1.0)
    pupf = max(min(0.40 * dil, 0.95), 0.03)
    ep_h = Hyp * 0.30 + 2.0                      # paupière haute (avec le pli)
    ep_b = Hyp * 0.16 + 1.5                      # paupière basse
    seed = (_oeil_seed % 628) / 100.0

    sin = math.sin; hypot = math.hypot; atan2 = math.atan2
    I_IN, I_OUT = _IRIS_IN, _IRIS_OUT
    st = OEIL
    SCL, PH, PB = st["sclere"], st["paup_haut"], st["paup_bas"]
    OURH, OURB = st["ourlet"]
    FB = st["fond"]
    PUP = st.get("pupille", _PUP)
    vein_a = 0.45 * veines
    sang = st["sang"] * (0.6 + 0.4 * veines)
    VEINE = st["veine"]
    fibres_bl = st["fibres"]
    ep0 = 9.0 / max(Hyp, 1.0)
    aa_i = 1.2 / Riy                             # largeur du lissage (en rayon d'iris)
    ombre_l = max(Hyp * 0.24, 1.5)               # ombre portée de la paupière sur l'œil

    def mix(a, b, t):
        return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)

    def lisse(e0, e1, v):
        t = (v - e0) / (e1 - e0)
        t = 0.0 if t < 0.0 else 1.0 if t > 1.0 else t
        return t * t * (3.0 - 2.0 * t)

    def sclere(x, yp, nx, dy):
        anx = nx if nx >= 0 else -nx
        yy = dy / Hyp
        s = 1.0 - 0.34 * anx * anx - 0.20 * yy * yy        # globe : plus sombre vers les bords
        r, g, b = SCL[0] * s, SCL[1] * s, SCL[2] * s
        if anx > 0.78:                                      # coins rosés (caroncule)
            m = (anx - 0.78) / 0.22
            r += 10 * m; g -= 52 * m * s; b -= 46 * m * s
        if sang > 0.0 and anx > 0.20:                       # capillaires (œil injecté)
            ep = ep0 * (0.55 + 1.1 * (anx - 0.20))
            a = 0.0
            v1 = sin(yy * 9.0 + 2.2 * sin(nx * 7.0 + seed) + nx * 3.0)
            if -ep < v1 < ep and sin(nx * 5.0 + yy * 3.0 + seed * 2.0) > -0.25:
                a = 1.0 - (v1 if v1 > 0 else -v1) / ep
            v2 = sin(yy * 6.5 - nx * 4.0 + 1.8 * sin(nx * 11.0 + 1.3 + seed))
            e2 = ep * 0.75
            if -e2 < v2 < e2 and sin(nx * 4.0 - yy * 5.0 + 1.0 + seed) > 0.0:
                a2 = 0.85 * (1.0 - (v2 if v2 > 0 else -v2) / e2)
                if a2 > a:
                    a = a2
            k = sang * min((anx - 0.20) / 0.50, 1.0) * a
            if anx > 0.62:
                k = k + sang * 0.22 * (anx - 0.62) / 0.38 * (1.0 - k)
            if k > 0.0:
                k = k if k < 1.0 else 1.0
                r += (VEINE[0] - r) * k; g += (VEINE[1] - g) * k; b += (VEINE[2] - b) * k
        elif vein_a > 0.0 and anx > 0.42:                   # fines veines (œil acier)
            vn = sin(x * 0.42 + yp * 0.9) + 0.7 * sin(x * 1.1 - yp * 0.5 + 1.0)
            if vn > 1.52:
                k2 = vein_a * (anx - 0.42)
                r -= 15 * k2; g -= 40 * k2; b -= 38 * k2
        return (r, g, b)

    def iris(dxn, dyn, rn):
        t = (rn - pupf) / (1.0 - pupf)
        t = 0.0 if t < 0.0 else 1.0 if t > 1.0 else t
        th = atan2(dyn, dxn)
        f1 = sin(th * 46.0 + 2.5 * sin(th * 6.0 + seed) + rn * 7.0)
        f2 = sin(th * 15.0 - rn * 5.0 + seed * 2.0)
        fib = 0.55 + 0.28 * f1 + 0.17 * f2
        col_r = 0.30 + 0.035 * sin(th * 13.0 + seed)        # collerette (zigzag)
        br = 0.52 + 0.62 * fib
        if t < col_r:
            br *= 1.14                                      # zone pupillaire, plus claire
        dc = t - col_r
        dc = dc if dc > 0 else -dc
        if dc < 0.04:
            br *= 1.0 + 0.55 * (1.0 - dc / 0.04)            # la collerette en relief
        if 0.38 < t < 0.78 and sin(th * 7.0 + seed * 3.0) * sin(t * 18.0 + th * 2.0) > 0.70:
            br *= 0.50                                      # cryptes (creux sombres)
        if t > 0.60 and sin(t * 58.0) > 0.86:
            br *= 0.72                                      # sillons de contraction
        if t > 0.84:
            br *= 0.30 + 0.70 * (1.0 - (t - 0.84) / 0.16) * 0.55   # anneau limbique
        if t < 0.05:
            br *= 0.55                                      # liseré au bord de la pupille
        br *= 0.80 + 0.30 * (dyn * 0.5 + 0.5)               # lumière : le bas de l'iris s'allume
        k = t ** 0.8
        r = (I_IN[0] + (I_OUT[0] - I_IN[0]) * k) * br
        g = (I_IN[1] + (I_OUT[1] - I_IN[1]) * k) * br
        b = (I_IN[2] + (I_OUT[2] - I_IN[2]) * k) * br
        if fibres_bl > 0.0 and 0.12 < t < 0.84 and fib > 0.80:
            m = fibres_bl * (fib - 0.80) / 0.20 * (1.0 - abs(t - 0.48) * 1.6)
            if m > 0.0:
                r += (255 - r) * m; g += (255 - g) * m; b += (255 - b) * m
        return (r, g, b)

    # --- tampon de sous-pixels (marge en haut pour la paupière et les cils)
    x0 = max(int(cx - Wx) - 2, 0); x1 = min(int(cx + Wx) + 3, W)
    yp0 = max(int(cyp - Hyp - ep_h - Hyp * 0.30) - 2, 0)
    yp1 = min(int(cyp + Hyp + ep_b + Hyp * 0.12) + 3, 2 * H)
    if yp1 <= yp0 or x1 <= x0:
        return
    buf = [[None] * W for _ in range(yp1 - yp0)]
    Lu = [0.0] * W; Ll = [0.0] * W; NX = [0.0] * W
    for x in range(x0, x1):
        nx = (x - cx) / Wx
        NX[x] = nx
        base = 1.0 - nx * nx
        if base > 0.0:
            Lu[x] = ouv * Hyp * base ** 0.48           # paupière haute : arc plus haut
            Ll[x] = ouv * Hyp * 0.90 * base ** 0.60    # paupière basse : plus plate
    for yp in range(yp0, yp1):
        row = buf[yp - yp0]
        dy = yp - cyp
        for x in range(x0, x1):
            nx = NX[x]
            if nx <= -1.0 or nx >= 1.0:
                continue
            lu, ll = Lu[x], Ll[x]
            du = dy + lu                                  # > 0 : sous le bord de la paupière haute
            dl = ll - dy                                  # > 0 : au-dessus du bord de la paupière basse
            dedans = du if du < dl else dl
            if lu + ll < 0.8:
                dedans = -1.0                             # œil fermé à cet endroit
            if dedans < -0.6:                             # ---- paupières (peau)
                if dy < (ll - lu) * 0.5:                  # au-dessus de la ligne de fermeture
                    e = -du if du < 0.0 else 0.0          # (œil fermé : on est SUR le bord)
                    if e > ep_h:
                        continue
                    k = e / ep_h
                    c = mix(PH, (PH[0] * 1.25 + 6, PH[1] * 1.25 + 6, PH[2] * 1.25 + 6), 0.5 - 0.5 * k)
                    pli = ep_h * 0.55 * (0.75 + 0.25 * (1.0 - nx * nx))
                    dp = e - pli
                    if -0.9 < dp < 0.9:                   # le pli de la paupière
                        c = mix(c, (c[0] * 0.45, c[1] * 0.45, c[2] * 0.45), 1.0 - abs(dp) / 0.9)
                    elif 0.9 <= dp < 2.4:
                        c = mix(c, (c[0] * 1.3 + 8, c[1] * 1.3 + 8, c[2] * 1.3 + 8), 0.35)
                    if e < 1.4:
                        c = mix(OURH, c, e / 1.4)         # bord humide
                    if k > 0.78:
                        c = mix(c, FB, (k - 0.78) / 0.22)
                else:
                    e = -dl if dl < 0.0 else 0.0
                    if e > ep_b:
                        continue
                    k = e / ep_b
                    c = PB if e >= 1.2 else mix(OURB, PB, e / 1.2)
                    c = mix(c, FB, k ** 1.6)
                row[x] = c
                continue
            # ---- intérieur : sclère / iris / pupille (bords lissés)
            dxn = (x - icx) / Rix
            dyn = (yp - icyp) / Riy
            rn = hypot(dxn, dyn)
            if rn > 1.0 + aa_i:
                c = sclere(x, yp, nx, dy)
            else:
                c = iris(dxn, dyn, rn)
                if rn > 1.0 - aa_i:                       # limbe : fondu doux iris → blanc
                    c = mix(c, sclere(x, yp, nx, dy), lisse(1.0 - aa_i, 1.0 + aa_i, rn))
                if rn < pupf + aa_i:                      # pupille (bord net mais lissé)
                    c = mix(PUP, c, lisse(pupf - aa_i * 0.7, pupf + aa_i * 0.5, rn))
            if dl < 2.2 and dl > 0.0:                     # larme : liseré brillant en bas
                c = mix(c, (255, 255, 255), 0.22 * (1.0 - dl / 2.2))
            sh = 0.50 + 0.50 * lisse(0.0, ombre_l, du)    # ombre de la paupière haute
            c = (c[0] * sh, c[1] * sh, c[2] * sh)
            if dedans < 1.0:                              # bord des paupières : lissé
                rim = OURH if du < dl else OURB
                c = mix(rim, c, lisse(-0.6, 1.0, dedans))
            row[x] = c

    def dans_ouverture(x, yp):
        return 0 <= x < W and -Lu[x] + 0.6 < yp - cyp < Ll[x] - 0.6

    # --- reflets sur la cornée
    if ouv > 0.35:
        hx, hy = icx - 0.36 * Rix, icyp - 0.40 * Riy
        hw, hh = max(0.16 * Rix, 0.8), max(0.19 * Riy, 0.8)
        rc = min(hw, hh) * 0.45
        croisee = hw > 2.2 and hh > 2.2
        for yp in range(int(hy - hh - 2), int(hy + hh + 3)):
            if not (yp0 <= yp < yp1):
                continue
            row = buf[yp - yp0]
            for x in range(int(hx - hw - 2), int(hx + hw + 3)):
                if not dans_ouverture(x, yp) or row[x] is None:
                    continue
                qx = abs(x - hx) - hw + rc; qy = abs(yp - hy) - hh + rc
                d = hypot(max(qx, 0.0), max(qy, 0.0)) + min(max(qx, qy), 0.0) - rc
                a = lisse(1.0, -0.4, d)
                if a <= 0.0:
                    continue
                if croisee and (abs(x - hx) < 0.55 or abs(yp - hy) < 0.55):
                    a *= 0.45                             # la croisée de la fenêtre
                row[x] = mix(row[x], (255, 255, 255), 0.93 * a)
        sx, sy = icx + 0.44 * Rix, icyp + 0.48 * Riy      # reflet secondaire
        rs = max(0.07 * Riy, 0.7)
        for yp in range(int(sy - rs - 2), int(sy + rs + 3)):
            if not (yp0 <= yp < yp1):
                continue
            row = buf[yp - yp0]
            for x in range(int(sx - rs - 2), int(sx + rs + 3)):
                if dans_ouverture(x, yp) and row[x] is not None:
                    a = lisse(rs + 0.8, rs - 0.6, hypot(x - sx, yp - sy))
                    if a > 0.0:
                        row[x] = mix(row[x], (235, 238, 245), 0.55 * a)
        for yp in range(int(icyp - Riy - 2), int(icyp + 2)):        # liseré lumineux (haut-gauche)
            if not (yp0 <= yp < yp1):
                continue
            row = buf[yp - yp0]
            for x in range(int(icx - Rix - 2), int(icx + Rix * 0.5 + 3)):
                if not dans_ouverture(x, yp) or row[x] is None:
                    continue
                dxn = (x - icx) / Rix; dyn = (yp - icyp) / Riy
                rn = hypot(dxn, dyn)
                if 0.86 < rn < 1.02:
                    th = atan2(dyn, dxn)
                    if -2.7 < th < -1.25:                 # l'arc apparaît et s'efface en douceur
                        w_ = sin((th + 2.7) / 1.45 * math.pi)
                        row[x] = mix(row[x], (255, 255, 255), 0.22 * w_ * (1.0 - abs(rn - 0.94) / 0.08))

    # --- cils : des traits CONTINUS et courbés (haut : longs, vers l'extérieur ;
    #     bas : quelques-uns, courts). Fins au bout (ils s'estompent).
    if ouv > 0.05 and Hyp >= 8:
        rng = random.Random(_oeil_seed + 77)
        CIL = st.get("cils") or (int(PH[0] * 0.6 + 40), int(PH[1] * 0.6 + 36), int(PH[2] * 0.6 + 40))

        def trait(xa, ya, dx, dy, courbe, lon, force):
            pas = max(int(lon * 2.2), 3)
            for i in range(pas + 1):
                s_ = i / pas
                px = xa + (dx + courbe * s_) * lon * s_
                py = ya + dy * lon * s_
                xi, yi = int(round(px)), int(round(py))
                if yp0 <= yi < yp1 and 0 <= xi < W:
                    row = buf[yi - yp0]
                    dessous = row[xi] if row[xi] is not None else FB
                    row[xi] = mix(dessous, CIL, force * (1.0 - 0.75 * s_))

        n = max(int(2.0 * Wx / 3.2), 6)
        for k in range(n):
            xb = cx - Wx * 0.82 + k * (1.64 * Wx / max(n - 1, 1)) + rng.uniform(-0.5, 0.5)
            xi = int(round(xb))
            if not (x0 <= xi < x1) or Lu[xi] <= 0.0:
                continue
            nx = (xb - cx) / Wx
            lon = Hyp * (0.26 + 0.12 * rng.random()) * (1.0 - 0.45 * nx * nx)
            trait(xb, cyp - Lu[xi] - 0.6, nx * 0.55 + rng.uniform(-0.1, 0.1), -0.85,
                  nx * 0.9 + (0.25 if nx >= 0 else -0.25), lon, 0.95)
        for k in range(max(n // 4, 2)):
            xb = cx - Wx * 0.55 + k * (1.1 * Wx / max(n // 4 - 1, 1)) + rng.uniform(-0.8, 0.8)
            xi = int(round(xb))
            if not (x0 <= xi < x1) or Ll[xi] <= 0.0:
                continue
            nx = (xb - cx) / Wx
            trait(xb, cyp + Ll[xi] + 0.8, nx * 0.4, 0.8, nx * 0.4, Hyp * (0.07 + 0.04 * rng.random()), 0.6)

    # --- sous-pixels → cases « ▀ »
    txt = _txt; fond = _fond
    def q(c):
        r, g, b = int(c[0]), int(c[1]), int(c[2])
        return (0 if r < 0 else 255 if r > 255 else r,
                0 if g < 0 else 255 if g > 255 else g,
                0 if b < 0 else 255 if b > 255 else b)
    for y in range(max(yp0 // 2, 0), min((yp1 + 1) // 2, H)):
        rt = 2 * y - yp0; rb = rt + 1
        ht = buf[rt] if 0 <= rt < len(buf) else None
        hb = buf[rb] if 0 <= rb < len(buf) else None
        grow = grille[y]
        for x in range(x0, x1):
            ct = ht[x] if ht is not None else None
            cb = hb[x] if hb is not None else None
            if ct is None and cb is None:
                continue
            grow[x] = ("▀", txt(*q(ct if ct is not None else FB)), fond(*q(cb if cb is not None else FB)))


# ---------- Œil « ENCRE » : tout en caractères, 3 tons (noir, rouge, blanc) ----------
# Comme un œil photocopié en ASCII : chaque case est un glyphe lourd ($ & W M @ 8),
# la couleur porte la lumière. Iris énorme (coupé par les paupières) strié de rayons
# rouges et blancs, grosse pupille noire avec deux reflets, peau texturée tout autour
# (taches sombres + éclats blancs), parasites RVB (rouge / cyan). OEIL["rendu"]="encre".

_RGB_TXT = {}                                       # code couleur → (r, g, b) (pour les parasites)


def _tx(r, g, b):
    s = _txt(r, g, b)
    if s not in _RGB_TXT:
        _RGB_TXT[s] = (r, g, b)
    return s


def _q8(v):
    v = int(v) & ~3 if v > 0 else 0                 # couleurs arrondies : moins d'écritures console
    return 255 if v > 255 else v


def _encre_geo(W, H):
    """Amande ≈ 2:1 à l'écran, plus ronde que l'œil v2 ; l'iris (Ri, en lignes) est
    PLUS HAUT que l'ouverture : les paupières le coupent en haut et en bas."""
    cx = W // 2
    cy = int(H * 0.45)
    place = (H - cy) - 5                            # sous l'œil : slogan + invite
    Hy = max(min(cy - 0.5, float(place), W * 0.44 / 3.7), 3.0)
    Wx = max(min(3.7 * Hy, W * 0.44), 12.0)
    Ri = Hy * 1.42
    r_slogan = min(int(cy + Hy) + 2, H - 3)
    r_invite = min(int(cy + Hy) + 4, H - 1)
    return cx, cy, Wx, Hy, Ri, r_slogan, r_invite


def _bruit_valeur(W, H, sx, sy, rng):
    """Bruit lisse (valeurs aléatoires interpolées) : taches de la peau."""
    gw, gh = int(W / sx) + 3, int(H / sy) + 3
    g = [[rng.random() for _ in range(gw)] for _ in range(gh)]
    out = []
    for y in range(H):
        fy = y / sy; iy = int(fy); ty = fy - iy; ty = ty * ty * (3 - 2 * ty)
        r0, r1 = g[iy], g[iy + 1]
        row = []
        for x in range(W):
            fx = x / sx; ix = int(fx); tx = fx - ix; tx = tx * tx * (3 - 2 * tx)
            a = r0[ix] + (r0[ix + 1] - r0[ix]) * tx
            b = r1[ix] + (r1[ix + 1] - r1[ix]) * tx
            row.append(a + (b - a) * ty)
        out.append(row)
    return out


_GL_PEAU = "W&M8%W&B"
_GL_ECLAT = "W&MW&@W"
_GL_ROUGE = "&&8&&&B&"
_GL_BLANC = "$$$$$$$S"
_GL_REFLET = "@M&#W@&M"
_peau_cache = {}


def _encre_couleurs():
    st = OEIL
    acc = st.get("encre") or (250, 60, 76)
    bl = st.get("encre_blanc") or (240, 236, 236)
    return acc, bl, st["fond"]


def _peau_encre(W, H):
    """La peau autour de l'œil (fixe pour un lancement → calculée une fois) :
    grille de cases + table d'aléa par case (choix des glyphes, tramage)."""
    acc, bl, fb = _encre_couleurs()
    cle = (W, H, _oeil_seed, acc, bl, fb)
    if cle in _peau_cache:
        return _peau_cache[cle]
    if len(_peau_cache) > 6:
        _peau_cache.clear()
    rng = random.Random(_oeil_seed * 7 + 13)
    cx, cy, Wx, Hy, _, r_slogan, r_invite = _encre_geo(W, H)
    V1 = _bruit_valeur(W, H, 9.0, 3.5, rng)         # grandes taches
    V2 = _bruit_valeur(W, H, 3.5, 1.6, rng)         # taches moyennes
    V3 = _bruit_valeur(W, H, 4.5, 1.1, rng)         # éclats (étirés : rides, cils)
    R = [[rng.random() for _ in range(W)] for _ in range(H)]
    vide = (" ", None, None)
    g = []
    for y in range(H):
        row = []
        ny = (y - cy) / Hy
        for x in range(W):
            nx = (x - cx) / Wx
            e = math.hypot(nx, ny)                  # ≈ 1 au bord de l'amande
            r = R[y][x]
            m = 0.55 * V1[y][x] + 0.30 * V2[y][x] + 0.15 * r
            # vignette : la peau s'éteint vers les bords de l'écran
            bx = min(x, W - 1 - x) / max(W * 0.10, 1.0)
            by = min(y, H - 1 - y) / max(H * 0.12, 1.0)
            vig = min(1.0, bx, by)
            if e < 1.0:                              # paupières (visibles quand l'œil se ferme)
                L = (0.20 + 0.30 * m) * (0.65 + 0.35 * (1.0 - abs(ny)))
            else:
                proche = 1.0 - min((e - 1.0) / 1.6, 1.0)
                L = (m - 0.30) * (0.22 + 0.40 * proche)
                if ny < 0 and 1.12 < e < 1.42:       # pli de la paupière haute : ombre
                    L *= 0.35
                L *= vig
            ch = _GL_PEAU[int(r * 8) % 8]
            col = None
            if e >= 1.06:                            # éclats de lumière sur la peau
                anneau = max(0.0, 1.0 - abs(e - 1.55) / 1.0)
                bas_g = max(0.0, -nx) * max(0.0, ny) # lumière qui vient d'en bas à gauche
                dens = anneau * (0.55 + 1.2 * bas_g) * vig
                s = V3[y][x]
                if s > 0.78 - 0.16 * dens and r > 0.38 and dens > 0.15:
                    k = min((s - 0.52) * 2.2, 1.0) * (0.55 + 0.45 * dens)
                    base = (bl[0] * 0.92, bl[1] * 0.80, bl[2] * 0.82) if r > 0.55 else acc
                    col = (base[0] * k, base[1] * k, base[2] * k)
                    ch = _GL_ECLAT[int(r * 7) % 7]
            if col is None:
                if L < 0.05:
                    row.append(vide)
                    continue
                k = min(L * 1.5, 1.0)
                col = (acc[0] * k * 0.55, acc[1] * k * 0.45, acc[2] * k * 0.48)
            row.append((ch, _tx(_q8(col[0]), _q8(col[1]), _q8(col[2])), None))
        g.append(row)
    for yy in (r_slogan, r_slogan + 1, r_invite):   # bandes noires pour le slogan et l'invite
        if 0 <= yy < H and yy > cy + Hy:
            g[yy] = [vide] * W
    _peau_cache[cle] = (g, R)
    return g, R


def _dessiner_oeil_encre(grille, W, H, ouv, gx, gy, dil, f, veines=1.0, ri_scale=1.0):
    cx, cy, Wx, Hy, Ri, _, _ = _encre_geo(W, H)
    peau, R = _peau_encre(W, H)
    for y in range(min(H, len(grille))):
        grille[y] = peau[y][:]
    acc, bl, fb = _encre_couleurs()
    A = _ASP
    icx, icy = cx + gx, cy + gy
    Riy = max(Ri * (1.0 - (1.0 - ri_scale) * 0.30), 1.0)     # l'iris ne rétrécit qu'un peu…
    pupf = max(min(0.43 * dil, 0.97), 0.05)                  # … c'est la pupille qui réagit
    rp = pupf * Riy
    seed = (_oeil_seed % 628) / 100.0
    sang = OEIL.get("sang", 1.0) * (0.6 + 0.4 * veines)
    kbg = OEIL.get("encre_fond", 0.16)                       # lueur : fond teinté sous chaque glyphe
    blanc_i = (bl[0] * 0.97, bl[1] * 0.90, bl[2] * 0.91)     # blanc de l'iris, à peine rosé
    sin = math.sin; hypot = math.hypot; atan2 = math.atan2
    noir_bg = _fond(*fb)
    NB = 9.0 if Riy > 9 else 7.0                             # grands pétales rouges
    NF = 31.0 if Riy > 20 else 23.0 if Riy > 9 else 15.0     # fins rayons entre eux

    def lisse(e0, e1, v):
        t = (v - e0) / (e1 - e0)
        t = 0.0 if t < 0.0 else 1.0 if t > 1.0 else t
        return t * t * (3.0 - 2.0 * t)

    def mix(a, b, t):
        return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)

    x0 = max(int(cx - Wx) - 1, 0); x1 = min(int(cx + Wx) + 2, W)
    y0 = max(int(cy - Hy * max(ouv, 1.0)) - 2, 0); y1 = min(int(cy + Hy * max(ouv, 1.0)) + 3, H)
    Lu = [0.0] * W; Ll = [0.0] * W
    for x in range(x0, x1):
        nx = (x - cx) / Wx
        base = 1.0 - nx * nx
        if base > 0.0:
            Lu[x] = ouv * Hy * base ** 0.72
            Ll[x] = ouv * Hy * 0.92 * base ** 0.88
    # reflets dans la pupille (positions en « lignes »), fixés à la pupille
    h1 = (-0.44 * rp, -0.46 * rp, max(0.26 * rp, 0.9))
    h2 = (0.58 * rp, 0.36 * rp, max(0.15 * rp, 0.7))
    for y in range(y0, y1):
        dy = y - cy
        grow = grille[y]
        Ry = R[y]
        for x in range(x0, x1):
            lu, ll = Lu[x], Ll[x]
            if lu + ll < 0.6:
                if lu + ll > 0.0 and abs(dy - (ll - lu) * 0.5) < 0.6:   # œil fermé : la fente
                    grow[x] = ("W" if Ry[x] > 0.5 else "M", _tx(*[_q8(v * 0.45) for v in acc]), None)
                continue
            du = dy + lu                             # > 0 : sous la paupière haute
            dl = ll - dy                             # > 0 : au-dessus de la paupière basse
            dedans = du if du < dl else dl
            if dedans < -0.5:
                if dedans > -1.7 or (du < 0 and dedans > -2.6):
                    grow[x] = (" ", None, noir_bg)   # contour noir (bord des paupières, cils)
                continue                             # sinon : peau / paupière (déjà posée)
            r_ = Ry[x]
            if dedans < 0.45:                        # le bord des paupières, dans l'ombre
                c = (acc[0] * 0.30, acc[1] * 0.12, acc[2] * 0.14)
                grow[x] = ("W" if r_ > 0.5 else "M", _tx(_q8(c[0]), _q8(c[1]), _q8(c[2])), noir_bg)
                continue
            nx = (x - cx) / Wx
            dxv = (x - icx) / A
            dyv = y - icy
            rr = hypot(dxv, dyv)
            r = rr / Riy
            ombre = 0.42 + 0.58 * lisse(0.4, 3.2, du)     # ombre de la paupière haute
            if dl < 1.4:
                ombre *= 0.80 + 0.20 * lisse(0.4, 1.4, dl)
            if r >= 1.0:                             # ---- blanc de l'œil
                anx = abs(nx)
                s = 1.0 - 0.50 * anx ** 1.8 - 0.12 * (dy / Hy) ** 2
                c = (bl[0] * s, bl[1] * s, bl[2] * s)
                c = mix(c, (acc[0] * 0.80, acc[1] * 0.80, acc[2] * 0.80), min(0.45, 0.55 * anx ** 2.2))
                if sang > 0.0 and anx > 0.18:        # capillaires rouges
                    v1 = sin(dy / Hy * 9.0 + 2.2 * sin(nx * 7.0 + seed) + nx * 3.0)
                    if -0.22 < v1 < 0.22 and sin(nx * 5.0 + dy * 0.4 + seed * 2.0) > -0.2:
                        c = mix(c, acc, min(0.85, sang * (anx - 0.18) * 1.6))
                ch = _GL_BLANC[int(r_ * 8) % 8] if s > 0.72 else ("M" if r_ > 0.5 else "W")
                if r < 1.08:                         # fondu vers l'anneau sombre
                    c = mix((c[0] * 0.30, c[1] * 0.30, c[2] * 0.30), c, lisse(1.0, 1.08, r))
            elif r >= 0.88:                          # ---- anneau sombre (limbe)
                k = 0.10 + 0.22 * lisse(0.96, 1.0, r)
                c = (acc[0] * k * 0.8, acc[1] * k * 0.5, acc[2] * k * 0.5)
                ch = "&" if r_ > 0.5 else "8"
            elif rr >= rp - 0.35:                    # ---- iris : rayons rouges et blancs
                t = (rr - rp) / max(Riy * 0.88 - rp, 0.5)
                t = 0.0 if t < 0.0 else 1.0 if t > 1.0 else t
                th = atan2(dyv, dxv)
                larges = sin(NB * th + 1.3 * sin(2.0 * th + seed) + 0.9 * sin(5.0 * th - seed) + 0.6 * t)
                fins = sin(NF * th + 2.0 * sin(3.0 * th + seed * 1.7))
                rayon = larges + 0.45 * fins + 0.30 * (r_ - 0.5) + 0.34
                w_rouge = lisse(-0.20, 0.20, rayon)
                if t > 0.84:
                    w_rouge *= max(0.0, 1.0 - (t - 0.84) / 0.06)  # bande blanche extérieure
                c = mix(blanc_i, acc, w_rouge)
                br = 0.86 + 0.24 * (dyv / Riy * 0.5 + 0.5)         # le bas de l'iris s'allume
                if t > 0.94:
                    br *= 1.0 - 0.45 * (t - 0.94) / 0.06
                c = (c[0] * br, c[1] * br, c[2] * br)
                ch = _GL_ROUGE[int(r_ * 8) % 8] if w_rouge > 0.5 else _GL_BLANC[int(r_ * 8) % 8]
                if rr < rp + 0.9:                    # bord de la pupille (adouci, un peu d'ombre)
                    a = 0.15 + 0.85 * lisse(rp - 0.35, rp + 0.9, rr)
                    c = (c[0] * a, c[1] * a, c[2] * a)
            else:                                    # ---- pupille : noir profond
                c = (0.0, 0.0, 0.0)
                ch = " "
            if rr < rp + 0.6:                        # reflets de la cornée (tramés)
                for hx, hy, hr in (h1, h2):
                    d = hypot(dxv - hx, dyv - hy) / hr
                    if d < 1.0:
                        a = 1.0 - d
                        if a > 0.12 + 0.55 * r_:
                            v = 0.55 + 0.45 * a
                            c = (bl[0] * v, bl[1] * v, bl[2] * v)
                            ch = _GL_REFLET[int(r_ * 8) % 8]
                            ombre = max(ombre, 0.9)
            c = (c[0] * ombre, c[1] * ombre, c[2] * ombre)
            if ch == " " or c[0] + c[1] + c[2] < 40:
                grow[x] = (" ", None, noir_bg)
                continue
            r8, g8, b8 = _q8(c[0]), _q8(c[1]), _q8(c[2])
            grow[x] = (ch, _tx(r8, g8, b8), _fond(_q8(r8 * kbg), _q8(g8 * kbg), _q8(b8 * kbg)))


_CYAN_GL = (40, 225, 220)


def _glitch_encre(grille, W, H, fort=False):
    """Parasites de la vidéo : bandes décalées avec un DÉDOUBLEMENT RVB (franges
    cyan d'un côté, rouges de l'autre), traits horizontaux qui balaient l'œil."""
    cx, cy, Wx, Hy, _, _, _ = _encre_geo(W, H)
    y0, y1 = max(int(cy - Hy) - 2, 0), min(int(cy + Hy) + 3, H)
    if y1 - y0 < 2:
        return
    acc, bl, fb = _encre_couleurs()
    cyan = _tx(*_CYAN_GL)
    rouge = _tx(*[min(int(v * 1.1) + 20, 255) for v in acc])
    rgb = _RGB_TXT

    def lum(cell):
        if cell[0] == " ":
            return 0.0
        c = rgb.get(cell[1])
        return (0.30 * c[0] + 0.59 * c[1] + 0.11 * c[2]) / 255.0 if c else 0.0

    n = random.randint(5, 9) if fort else random.randint(2, 4)
    for _ in range(n):
        ya = random.randint(y0, y1 - 1)
        h = random.randint(1, 5 if fort else 3)
        d = random.choice((1, 2, 2, 3))
        dec = random.choice((-1, 1)) * random.randint(0, max(int(Wx * (0.22 if fort else 0.10)), 1))
        for y in range(ya, min(ya + h, H)):
            src = grille[y]
            if dec:
                src = src[-dec:] + src[:-dec]
            L = [lum(c) for c in src]
            new = src[:]
            for x in range(W):
                if L[x] < 0.30:
                    if x >= d and L[x - d] > 0.45:
                        new[x] = (src[x - d][0], cyan, src[x][2])
                    elif x + d < W and L[x + d] > 0.45:
                        new[x] = (src[x + d][0], rouge, src[x][2])
            grille[y] = new
    for _ in range(random.randint(1, 4 if fort else 2)):    # traits qui balaient
        y = random.randint(y0, y1 - 1)
        xa = random.randint(max(int(cx - Wx), 0), max(int(cx + Wx * 0.5), 1))
        lon = random.randint(6, max(int(Wx * 0.8), 7))
        coul = _tx(*bl) if random.random() < 0.5 else rouge
        row = grille[y]
        for x in range(xa, min(xa + lon, W)):
            row[x] = ("-" if random.random() < 0.7 else "$", coul, row[x][2])


def _poser_centre(grille, W, H, row, s, couleur):
    if not (0 <= row < H):
        return
    x0 = max((W - len(s)) // 2, 0)
    for i, ch in enumerate(s):
        if 0 <= x0 + i < W:
            grille[row][x0 + i] = (ch, couleur, None)


def _poser_segments(grille, W, H, row, segments):
    if not (0 <= row < H):
        return
    total = sum(len(t) for t, _ in segments)
    x = max((W - total) // 2, 0)
    for t, couleur in segments:
        for ch in t:
            if 0 <= x < W:
                grille[row][x] = (ch, couleur, None)
            x += 1


def _poser_slogan(grille, W, H, texte):
    _, _, _, _, _, r_slogan, _ = _oeil_geo(W, H)
    _poser_centre(grille, W, H, r_slogan, texte, _txt(*OEIL["slogan"]))


TEXTE_ENTREE = "entrer dans la partie"   # ce que fait ENTRÉE sur l'œil (fsociety le change)


def _poser_invite(grille, W, H, allume=True):
    _, _, _, _, _, _, r_invite = _oeil_geo(W, H)
    eteint = lambda c: _txt(*(int(v * 0.45) for v in c))
    ent = _txt(*OEIL["entree"]) if allume else eteint(OEIL["entree"])
    ech = _txt(*OEIL["echap"]) if allume else eteint(OEIL["echap"])
    gris = _txt(*OEIL["gris"])
    _poser_segments(grille, W, H, r_invite, [
        ("[ENTRÉE]", ent), (f"  {TEXTE_ENTREE:<22}        ", gris),
        ("[ÉCHAP]", ech), ("  quitter", gris),
    ])


def _interp(t, ks):
    for i in range(len(ks) - 1):
        (t0, v0), (t1, v1) = ks[i], ks[i + 1]
        if t <= t1:
            k = (t - t0) / (t1 - t0) if t1 > t0 else 1.0
            return v0 + (v1 - v0) * k
    return ks[-1][1]


def _oeil_ouverture(W, H, kb):
    """L'œil GÉANT s'ouvre : deux clignements puis grande ouverture, avec un léger
    balayage du regard. Rendu fluide. Renvoie 'enter'/'esc' si on appuie."""
    cx, cy, Wx, Hy, Ri, _, _ = _oeil_geo(W, H)
    cles = [(0.00, 0.0), (0.10, 0.0), (0.16, 0.60), (0.22, 0.05), (0.31, 0.72),
            (0.37, 0.06), (0.50, 1.0), (0.70, 1.0), (0.74, 0.14), (0.80, 1.0), (1.0, 1.0)]
    frames = 66                                      # moins d'images = moins de charge console
    for f in range(frames):
        t = f / (frames - 1)
        ouv = _interp(t, cles)
        look = max(0.0, min((t - 0.50) / 0.45, 1.0))
        gx = (Wx * 0.14) * math.sin(t * 5.0) * look
        gy = (Hy * 0.10) * math.sin(t * 3.1 + 1) * look
        if t > 0.90:                                 # recentre le regard à la fin
            gx *= max((1 - t) / 0.10, 0.0)
            gy *= max((1 - t) / 0.10, 0.0)
        dil = 1.0 + 0.05 * math.sin(f * 0.22)
        grille = _nouvelle_grille(W, H)
        _dessiner_oeil(grille, W, H, ouv, gx, gy, dil, f)
        _ecrire(_emettre(grille))
        k = kb.get()
        if k:
            return k
        time.sleep(0.018)
    return None


def _oeil_revele(W, H, slogan, kb):
    """Le slogan se décode sous l'œil, puis l'invite apparaît."""
    frames = 22
    for f in range(frames):
        p = (f + 1) / frames
        grille = _nouvelle_grille(W, H)
        _dessiner_oeil(grille, W, H, 1.0, 0.0, 0.0, 1.0 + 0.05 * math.sin(f * 0.3), 900 + f)
        _ambiance(grille, W, H)
        n = int(len(slogan) * p)
        aff = "".join(slogan[i] if i < n else random.choice(_GARB) for i in range(len(slogan)))
        _poser_slogan(grille, W, H, aff)
        if p > 0.5:
            _poser_invite(grille, W, H, allume=True)
        _ecrire(_emettre(grille))
        k = kb.get()
        if k:
            return k
        time.sleep(0.04)
    return None


def _oeil_frisson(W, H, slogan, kb):
    """Un bref frisson : l'iris se rétracte D'UN COUP (minuscule), l'œil se fige
    et s'écarquille, puis tout revient à la normale. « Ça fait peur, mais pas trop. »"""
    frames = 48
    for f in range(frames):
        t = f / (frames - 1)
        if t < 0.22:                                     # rétraction vive
            u = t / 0.22
            ri = 1.0 - u * 0.72
            dil = 1.0 - u * 0.56
        elif t < 0.50:                                   # maintien : iris minuscule
            ri, dil = 0.28, 0.44
        else:                                            # retour en douceur
            u = (t - 0.50) / 0.50
            ri = 0.28 + u * 0.72
            dil = 0.44 + u * 0.56
        pic = 0.16 < t < 0.58
        veg = 2.6 if pic else 0.7                        # veines gonflées au pic
        ouv = 1.14 if pic else 1.0                       # œil écarquillé
        jit = random.uniform(-0.7, 0.7) if (0.20 < t < 0.50) else 0.0   # tremblement
        grille = _nouvelle_grille(W, H)
        _dessiner_oeil(grille, W, H, ouv, jit, 0.0, dil, 1500 + f, veines=veg, ri_scale=ri)
        _ambiance(grille, W, H)
        if OEIL.get("rendu") == "encre" and OEIL.get("glitch") and 0.18 < t < 0.52 and f % 4 < 2:
            _glitch_encre(grille, W, H, fort=f % 8 == 0)   # la menace : l'image se déchire
        _poser_slogan(grille, W, H, slogan)
        _poser_invite(grille, W, H, allume=True)
        _ecrire(_emettre(grille))
        k = kb.get()
        if k:
            return k
        time.sleep(0.03)
    return None


def _oeil_zoom(W, H):
    """Transition : la caméra plonge dans la pupille (le noir envahit l'écran)."""
    _reinit_cadre()                                  # on vient d'une phase quelconque
    cx, cy, Wx, Hy, Ri, _, _ = _oeil_geo(W, H)
    maxr = math.hypot(W / _ASP, H) + 2
    noir = _fond(*OEIL["fond"])
    frames = 20
    for f in range(frames):
        p = (f + 1) / frames
        grille = _nouvelle_grille(W, H)
        _dessiner_oeil(grille, W, H, 1.0, 0.0, 0.0, 1.0 + p * 7.0, 3000 + f, veines=1.0)
        rad = (p ** 1.7) * maxr                          # disque noir qui grandit
        if rad > 0.5:
            ry = int(rad)
            for y in range(max(cy - ry, 0), min(cy + ry + 1, H)):
                d2 = rad * rad - (y - cy) ** 2
                if d2 <= 0:
                    continue
                demi = _ASP * math.sqrt(d2)
                rowg = grille[y]
                for x in range(max(int(cx - demi), 0), min(int(cx + demi) + 1, W)):
                    rowg[x] = (" ", None, noir)
        _ecrire(_emettre(grille))
        time.sleep(0.03)
    _ecrire(BASE + "\x1b[2J\x1b[H")
    _reinit_cadre()


_GLITCH_CH = "░▒▓█$#/\\|<>01"


def _glitch_oeil(grille, W, H):
    """Parasites façon fsociety : quelques bandes de l'œil décalées + caractères
    rouges et blancs. (Ne touche qu'à quelques lignes → le rendu reste léger.)"""
    if OEIL.get("rendu") == "encre":
        return _glitch_encre(grille, W, H, fort=random.random() < 0.3)
    cx, cy, Wx, Hy, _, _, _ = _oeil_geo(W, H)
    y0, y1 = max(int(cy - Hy), 0), min(int(cy + Hy) + 1, H)
    if y1 - y0 < 2:
        return
    c1, c2 = OEIL["glitch_coul"]
    noir = OEIL["fond"]
    for _ in range(random.randint(2, 4)):
        y = random.randint(y0, y1 - 1)
        dx = random.choice((-1, 1)) * random.randint(2, max(int(Wx * 0.12), 3))
        for yy in range(y, min(y + random.randint(1, 2), H)):
            ligne = grille[yy]
            grille[yy] = ligne[-dx:] + ligne[:-dx]       # rotation de dx colonnes
        for _ in range(random.randint(4, 12)):
            x = random.randint(max(int(cx - Wx), 0), min(int(cx + Wx), W - 1))
            coul = c1 if random.random() < 0.6 else c2
            grille[y][x] = (random.choice(_GLITCH_CH), _txt(*coul), _fond(*noir))


class _Pluie:
    """Pluie « matrix » : une goutte allume sa cellule (tête blanche), puis la cellule
    s'éteint peu à peu (rose → rouge → sombre) : de vraies traînées. Les couleurs
    sont quantifiées en 5 niveaux → peu de cellules changent d'une image à l'autre."""
    CARS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ$#@%&*+=<>?/\\|"

    def __init__(self, W, H, densite=2.0, eclat=1.0, vitesse=(0.45, 1.15)):
        self.W, self.H = W, H
        self.lum = [0.0] * (W * H)
        self.car = [" "] * (W * H)
        self.gouttes = []
        self.vitesse = vitesse
        self.relance = 1.0                       # proba de relancer une goutte arrivée en bas
        self.filtre = None                       # colonne → proba de relance (fin de pluie)
        self.eclat(eclat)
        for x in range(W):
            n = int(densite) + (1 if random.random() < densite - int(densite) else 0)
            for _ in range(n):
                self.gouttes.append([x, -random.uniform(0, H * 1.4), random.uniform(*vitesse)])

    def eclat(self, k):
        """Luminosité de toute la pluie (1 = normale) : la tête reste nette."""
        self._k = round(k, 2)
        cols = OEIL["pluie"]
        self.niv = [_txt(*(int(v * (k if i else max(k, 0.7))) for v in c)) for i, c in enumerate(cols)]

    def goutte(self, x, y, v=None):
        self.gouttes.append([x, float(y), v or random.uniform(*self.vitesse)])

    def pas(self):
        """Fait tomber les gouttes ; renvoie les cellules touchées par une tête."""
        W, H, lum, car = self.W, self.H, self.lum, self.car
        for i in range(W * H):
            l = lum[i]
            if l > 0.0:
                l *= 0.84
                lum[i] = l if l > 0.05 else 0.0
        tetes = []
        garde = []
        CARS = self.CARS
        for g in self.gouttes:
            x = g[0]
            y0 = math.floor(g[1]); g[1] += g[2]; y1 = math.floor(g[1])
            for y in range(max(y0 + 1, 0), min(y1, H - 1) + 1):   # cases franchies
                i = y * W + x
                lum[i] = 1.0
                car[i] = random.choice(CARS)
                tetes.append((y, x))
            if g[1] < H + 1:
                garde.append(g)
            else:
                p = self.relance if self.filtre is None else self.filtre(x)
                if random.random() < p:
                    g[1] = -random.uniform(0, H * 0.6); g[2] = random.uniform(*self.vitesse)
                    garde.append(g)
        self.gouttes = garde
        for _ in range(W * H // 90):             # scintillement : la pluie « vit »
            i = random.randrange(W * H)
            if lum[i] > 0.1:
                car[i] = random.choice(CARS)
        return tetes

    def niveau(self, i):
        l = self.lum[i]
        if l <= 0.0:
            return -1
        return 0 if l > 0.97 else 1 if l > 0.74 else 2 if l > 0.46 else 3 if l > 0.22 else 4

    def poser(self, grille, libre=None, tetes_seules=None):
        """Dessine la pluie dans la grille. libre(y, x) → False : case réservée
        (sauf pour la tête de goutte si tetes_seules(y, x) est vrai)."""
        W, H, niv, car = self.W, self.H, self.niv, self.car
        for y in range(min(H, len(grille))):
            row = grille[y]
            base = y * W
            for x in range(min(W, len(row))):
                n = self.niveau(base + x)
                if n < 0:
                    continue
                if libre is not None and not libre(y, x):
                    if not (n == 0 and tetes_seules is not None and tetes_seules(y, x)):
                        continue
                    dessous = row[x][2]              # la goutte glisse SUR l'œil (pas de trou)
                    row[x] = (car[base + x], niv[0], dessous)
                    continue
                row[x] = (car[base + x], niv[n], None)


_pluie_ambiante = None                              # pluie légère derrière l'œil (fsociety)


def _ambiance(grille, W, H):
    """Ajoute la pluie d'ambiance dans les cases vides (jamais sur l'œil ni le texte)."""
    p = _pluie_ambiante
    if p is None:
        return
    if p.W != W or p.H != H:                     # fenêtre redimensionnée : on repart
        p.__init__(W, H, **_AMBIANCE)
    p.pas()
    _, _, _, _, _, r_slogan, r_invite = _oeil_geo(W, H)
    vide = (" ", None, None)
    if OEIL.get("rendu") == "encre":                 # la pluie passe sur la peau (cases sans fond)
        libre = lambda y, x: grille[y][x][2] is None and y not in (r_slogan, r_invite)
    else:
        libre = lambda y, x: grille[y][x] == vide and y not in (r_slogan, r_invite)
    p.poser(grille, libre=libre)


def _intro_pluie(W, H, kb, signature=None, sans_oeil=False):
    """La pluie tombe ; « made by … » se dessine DANS la pluie puis fond en gouttes ;
    enfin les gouttes RÉVÈLENT l'œil (la pluie le peint) et la pluie s'arrête autour.
    sans_oeil : on s'arrête après « made by » (l'œil s'ouvre ensuite dans sa fenêtre).
    Renvoie une touche ('enter', 'esc', 'taille') ou None à la fin."""
    p = _Pluie(W, H, densite=2.0)
    vide = (" ", None, None)
    if sans_oeil:
        cible_oeil, cols_oeil = {}, set()
    else:
        oeil = _nouvelle_grille(W, H)
        _dessiner_oeil(oeil, W, H, 1.0, 0.0, 0.0, 1.0, 0)
        cible_oeil = {(y, x): oeil[y][x] for y in range(H) for x in range(W) if oeil[y][x] != vide}
        cols_oeil = {x for (_, x) in cible_oeil}
    sig = {}
    if signature and W >= max(len(l) for l in signature) + 4 and H >= len(signature) + 6:
        r0 = (H - len(signature)) // 2 - 1
        c0 = (W - max(len(l) for l in signature)) // 2
        coul = _txt(*OEIL["signature"])
        for i, l in enumerate(signature):
            for j, ch in enumerate(l):
                if ch != " ":
                    sig[(r0 + i, c0 + j)] = (ch, coul, None)
    # minutage (secondes)
    t_sig = 1.1
    t_tient = t_sig + 1.7 if sig else t_sig
    t_fond = t_tient + 0.7 if sig else t_sig
    t_oeil = t_fond + 0.7 if sig else t_sig
    t_fin = t_oeil + (0.8 if sans_oeil else 2.7)
    fonte = {c: t_fond + random.uniform(0.0, 0.6) for c in sig}       # quand chaque trait fond
    vu = {}                                     # cellules révélées → ce qu'on y montre
    vague = nettoye = False
    flash_c = [_txt(*OEIL["pluie"][0]), _txt(*(int(v * 0.45) for v in OEIL["signature"]))]
    t0 = time.time()
    f = 0
    while True:
        t = time.time() - t0
        if t >= t_fin + 0.5:
            return None
        if sig:                                     # la pluie s'efface derrière « made by »
            if t_sig <= t < t_fond:
                a = min((t - t_sig) / 0.8, 1.0)
                p.relance = 1.0 - 0.8 * a
                k = 1.0 - 0.62 * a
            elif t_fond <= t < t_oeil + 0.4:
                a = min((t - t_fond) / (t_oeil + 0.4 - t_fond), 1.0)
                p.relance = 0.2 + 0.8 * a
                k = 0.38 + 0.62 * a
            else:
                k = 1.0
            if abs(k - p._k) >= 0.04:
                p.eclat(k)
        tetes = p.pas()
        # --- « made by » : révélé par les gouttes, il clignote, puis fond en gouttes
        if sig and t_sig <= t < t_fond:
            for c in tetes:
                if c in sig:
                    vu[c] = sig[c]
            if t > t_tient - 0.45:                  # ce qui manque se décode d'un coup
                for c in sig:
                    if c not in vu and random.random() < 0.35:
                        vu[c] = sig[c]
            if t >= t_tient:                        # clignement blanc / sombre (comme la vidéo)
                k = int((t - t_tient) / 0.07)
                coul = flash_c[k % 2] if k < 6 else sig[next(iter(sig))][1]
                for c in sig:
                    if c in vu:
                        vu[c] = (sig[c][0], coul, None)
        elif sig and t_fond <= t < t_oeil:
            for c, tf in fonte.items():
                if c in vu and t >= tf:
                    del vu[c]
                    p.goutte(c[1], c[0], random.uniform(0.7, 1.3))   # le trait devient une goutte
        # --- l'œil : chaque tête de goutte qui passe dessus le dévoile
        if t >= t_oeil and not vague:               # une vague de gouttes balaie l'œil
            vague = True
            for x in cols_oeil:
                for _ in range(2):
                    p.goutte(x, -random.uniform(0.0, 8.0), random.uniform(0.9, 1.6))
        if t >= t_oeil:
            if sig and not nettoye:                 # restes de « made by » : une seule fois
                nettoye = True
                for c in sig:
                    vu.pop(c, None)
            u = (t - t_oeil) / (t_fin - t_oeil)
            for c in tetes:
                if c in cible_oeil:
                    vu[c] = cible_oeil[c]
            if u > 0.62:                            # le reste se dévoile vite (« décodage »)
                prob = 0.10 + 0.6 * (u - 0.62) / 0.38
                for c, cell in cible_oeil.items():
                    if c not in vu and random.random() < prob:
                        vu[c] = cell
            fin_dehors = max(0.0, 1.0 - u / 0.55)   # la pluie s'arrête hors de l'œil
            p.filtre = (lambda x, a=fin_dehors: 1.0 if (x in cols_oeil and u < 0.75) else a)
            if t >= t_fin:
                vu = dict(cible_oeil)
                p.filtre = lambda x: 0.0
        # --- image
        grille = _nouvelle_grille(W, H)
        for (y, x), cell in vu.items():
            grille[y][x] = cell
        tetes_set = set(tetes)
        p.poser(grille, libre=lambda y, x: (y, x) not in vu,
                tetes_seules=lambda y, x: (y, x) in tetes_set)
        k = kb.get()                                # touche OU fenêtre redimensionnée :
        if k:                                       # on vérifie AVANT d'envoyer l'image
            return k
        _ecrire(_emettre(grille))
        f += 1
        reste = 0.04 - ((time.time() - t0) - t)
        if reste > 0:
            time.sleep(reste)


def _oeil_reveil(W, H, kb):
    """L'œil vient d'être peint par la pluie : il se réveille (un clignement lent)."""
    cles = [(0.0, 1.0), (0.25, 0.08), (0.45, 0.0), (0.7, 0.55), (1.0, 1.0)]
    frames = 18
    for i in range(frames):
        t = i / (frames - 1)
        grille = _nouvelle_grille(W, H)
        _dessiner_oeil(grille, W, H, _interp(t, cles), 0.0, 0.0, 1.0, 700 + i)
        _ambiance(grille, W, H)
        k = kb.get()
        if k:
            return k
        _ecrire(_emettre(grille))
        time.sleep(0.035)
    return None


def _oeil_attente(W, H, slogan, kb):
    """L'œil reste VIVANT mais ÉCONOME : il tient son regard immobile (rendu nul),
    et ne se redessine que lors d'un clignement, d'une saccade ou du pouls de
    l'invite. Indispensable pour ne pas saturer la console pendant l'attente."""
    f = 0
    clin = [0.55, 0.12, 0.0, 0.0, 0.15, 0.55, 1.0]
    prochain_clin = random.randint(90, 180)
    prochain_gl = random.randint(40, 80)             # premier glitch (si le style en veut)
    invite_on = True
    besoin = True                                    # redessiner ce tour ?
    cache = {}                                       # yeux déjà calculés (ouverture, regard, pupille)
    cx_, cy_, Wx_, Hy_, _, _, _ = _oeil_geo(W, H)
    regard = [0.0, 0.0]                              # micro-saccades : le regard bouge un peu
    depart, cible, t_sac = [0.0, 0.0], [0.0, 0.0], -10
    prochain_sac = random.randint(25, 55)
    encre = OEIL.get("rendu") == "encre"
    souris_av, t_souris = None, -10 ** 6             # l'œil encre SUIT la souris (Windows)
    while True:
        Wn, Hn = _taille_oeil()                      # la fenêtre a-t-elle changé de taille ?
        if (Wn, Hn) != (W, H):                       # oui → on se ré-adapte (pas de bouillie)
            W, H = Wn, Hn
            _ecrire(BASE + "\x1b[2J\x1b[H")
            _reinit_cadre()
            cache.clear()
            cx_, cy_, Wx_, Hy_, _, _, _ = _oeil_geo(W, H)
            regard, cible, depart = [0.0, 0.0], [0.0, 0.0], [0.0, 0.0]
            if _pluie_ambiante is not None:
                _pluie_ambiante.__init__(W, H, **_AMBIANCE)
            besoin = True
        if _pluie_ambiante is not None:
            besoin = True                            # la pluie bouge à chaque image
        ouv = 1.0
        bf = f - prochain_clin
        if 0 <= bf < len(clin):                      # clignement en cours
            ouv = clin[bf]; besoin = True
        elif bf == len(clin):                        # fin du clignement → œil rouvert
            prochain_clin = f + random.randint(110, 240); besoin = True
        on = (f // 11) % 2 == 0                       # pouls de l'invite (~1 s)
        if on != invite_on:
            invite_on = on; besoin = True
        gl = f - prochain_gl
        glitch = OEIL["glitch"] and 0 <= gl < 3       # 3 images de parasites
        if OEIL["glitch"] and 0 <= gl <= 3:
            besoin = True                             # (la 4e image efface les parasites)
            if gl == 3:
                prochain_gl = f + random.randint(50, 120)
        m = _souris() if encre else None
        if m is not None:
            if souris_av is not None and (abs(m[0] - souris_av[0]) > 0.004 or abs(m[1] - souris_av[1]) > 0.004):
                t_souris = f                          # la souris a bougé
            souris_av = m
        if f - t_souris < 120:                        # suivi de la souris (6 s après le dernier mouvement)
            cs = (max(-1.0, min(1.0, m[0] * 1.4)) * Wx_ * 0.22,
                  max(-1.0, min(1.0, m[1] * 1.4)) * Hy_ * 0.30)
            nouveau = [regard[0] + (cs[0] - regard[0]) * 0.45, regard[1] + (cs[1] - regard[1]) * 0.45]
            if abs(nouveau[0] - regard[0]) > 0.05 or abs(nouveau[1] - regard[1]) > 0.05:
                besoin = True
            regard = nouveau
            depart, cible, t_sac = regard[:], regard[:], -10
            prochain_sac = f + random.randint(30, 60)
        elif f >= prochain_sac:                       # une micro-saccade : le regard saute un peu
            depart = regard[:]
            if random.random() < 0.35:
                cible = [0.0, 0.0]                    # … et revient souvent te fixer
            else:
                cible = [random.uniform(-0.07, 0.07) * Wx_, random.uniform(-0.06, 0.06) * Hy_]
            t_sac = f
            prochain_sac = f + random.randint(25, 70)
        u = (f - t_sac) / 3.0
        if 0.0 <= u <= 1.0:
            u = u * u * (3 - 2 * u)
            regard = [depart[0] + (cible[0] - depart[0]) * u, depart[1] + (cible[1] - depart[1]) * u]
            besoin = True
        dil = 1.0 + 0.04 * round(math.sin(f * 0.055) * 2) / 2   # la pupille « respire »
        pas = 0.5 if encre else 0.1                   # l'œil encre est dessiné case par case
        cle = (ouv, round(regard[0] / pas) * pas, round(regard[1] / pas) * pas, dil)
        if cle not in cache:
            besoin = True
        if besoin:                                    # on NE dessine QUE si quelque chose bouge
            if cle not in cache:
                if len(cache) > 48:
                    cache.pop(next(iter(cache)))
                g0 = _nouvelle_grille(W, H)
                _dessiner_oeil(g0, W, H, ouv, cle[1], cle[2], dil, f)
                cache[cle] = g0
            grille = [row[:] for row in cache[cle]]
            _ambiance(grille, W, H)
            if glitch:
                _glitch_oeil(grille, W, H)
            _poser_slogan(grille, W, H, slogan)
            _poser_invite(grille, W, H, allume=invite_on)
            _ecrire(_emettre(grille))
            besoin = False
        k = kb.get()
        if k in ("enter", "esc"):
            return k
        f += 1
        time.sleep(0.05)


def _taille_oeil():
    """Taille de dessin de l'accueil = la taille RÉELLE de la fenêtre (moins 1 colonne
    et 1 ligne, pour ne jamais toucher le bord). Jamais plus : sinon tout se décale."""
    c, l = _dim()
    return max(min(c - 1, 400), 8), max(min(l - 1, 160), 4)


class _GardeTaille:
    """Enveloppe le clavier pendant l'intro : répond « taille » dès que la fenêtre
    change de dimensions, pour qu'on cesse aussitôt de dessiner à l'ancienne taille
    (agrandir ou réduire la fenêtre en pleine animation ne doit rien casser)."""
    def __init__(self, kb, taille):
        self.kb, self.taille = kb, taille

    def get(self):
        if _taille_oeil() != self.taille:
            return "taille"
        return self.kb.get()


_AMBIANCE = {"densite": 0.32, "eclat": 0.55, "vitesse": (0.35, 0.8)}


def _accueil_oeil(modele, slogans=None, pluie=False, signature=None):
    """Lève le rideau : l'œil géant s'ouvre → slogan →
    frisson (iris minuscule) → attente. ENTRÉE plonge dans la pupille (menu),
    ÉCHAP quitte. True = entrer, False = quitter."""
    global _intro_offset, _intro_voffset, _oeil_seed, _pluie_ambiante
    _intro_offset = _intro_voffset = 0
    _pluie_ambiante = None
    _reinit_cadre()                                  # premier cadre = plein écran
    W, H = _taille_oeil()
    slogan = random.choice(slogans or _SLOGANS)
    _oeil_seed = random.randint(1, 10 ** 6)          # veines fixes pour ce lancement
    _cacher_curseur()
    try:
        with _Clavier() as kb:
            garde = _GardeTaille(kb, (W, H))
            debut = ((lambda: _intro_pluie(W, H, garde, signature),   # la pluie peint l'œil
                      lambda: _oeil_reveil(W, H, garde)) if pluie
                     else (lambda: _oeil_ouverture(W, H, garde),))      # l'œil géant s'ouvre
            if pluie:
                _pluie_ambiante = _Pluie(W, H, **_AMBIANCE)
            phases = debut + (
                lambda: _oeil_revele(W, H, slogan, garde),   # slogan + invite
                lambda: _oeil_frisson(W, H, slogan, garde),  # l'iris devient minuscule
            )
            r = None
            for phase in phases:
                r = phase()
                if r:
                    break
            if r not in ("enter", "esc"):
                if r == "taille":                    # fenêtre redimensionnée en pleine intro :
                    _ecrire(BASE + "\x1b[2J\x1b[H")  # on repart proprement à la nouvelle taille
                    _reinit_cadre()
                    W, H = _taille_oeil()
                r = _oeil_attente(W, H, slogan, kb)  # attend ENTRÉE / ÉCHAP (suit la taille)
            if r == "esc":
                return False
            W, H = _taille_oeil()                    # la taille du moment (elle a pu changer)
            _pluie_ambiante = None                   # plus de pluie pendant la plongée
            _oeil_zoom(W, H)                         # plongée dans la pupille
            return True
    finally:
        _pluie_ambiante = None
        _montrer_curseur()


def _console_au_premier_plan():
    """Après la fenêtre de l'œil : rend la main (le clavier) à la console. Windows seulement."""
    if os.name != "nt":
        return
    try:
        import ctypes
        u32 = ctypes.WinDLL("user32")
        h = ctypes.WinDLL("kernel32").GetConsoleWindow()
        if h:
            u32.SetForegroundWindow(u32.GetAncestor(h, 3) or h)
    except Exception:
        pass


def accueil_fenetre(modele, slogans=None, signature=None, couleur=None):
    """Le lancement « comme la vidéo » : la pluie et « made by … » dans le terminal, puis
    l'œil s'ouvre dans SA PROPRE FENÊTRE plein écran (oeil_fenetre.py : globe en 3D qui
    suit le curseur de la souris, pupille qui se rétracte quand il s'approche).
    True = entrer, False = quitter, None = pas de fenêtre possible (on garde l'œil du terminal).
    La position de la souris sert seulement à animer l'œil : rien n'est gardé ni envoyé."""
    try:
        import oeil_fenetre as _of
    except Exception:
        return None
    if not _of.disponible():
        return None
    global _pluie_ambiante
    _pluie_ambiante = None
    _reinit_cadre()
    W, H = _taille_oeil()
    _cacher_curseur()
    try:
        with _Clavier() as kb:
            r = _intro_pluie(W, H, _GardeTaille(kb, (W, H)), signature, sans_oeil=True)
        if r == "esc":
            return False
        W, H = _dim()
        msg = "l'œil s'ouvre dans sa fenêtre  ·  [ENTRÉE] entrer  ·  [ÉCHAP] quitter"
        _ecrire(BASE + "\x1b[2J" + "\x1b[%d;%dH" % (max(H // 2, 1), max((W - len(msg)) // 2 + 1, 1))
                + DISCRET + msg + BASE)
        try:
            r = _of.lancer(marque=modele, slogan=random.choice(slogans or _SLOGANS),
                           texte_entree=TEXTE_ENTREE, couleur=couleur or OEIL.get("encre", (250, 60, 76)))
        except Exception:
            return None
        finally:
            _console_au_premier_plan()
            _ecrire(BASE + "\x1b[2J\x1b[H")
            _reinit_cadre()
        return r == "enter"
    finally:
        _montrer_curseur()


# ---------- Menu en sections ----------


def _long_visible(s):
    return len(re.sub(r"\x1b\[[0-9;]*m", "", s))


# ---------- Fond animé du menu : pluie Matrix + titre arc-en-ciel ----------


_cpu_prev = None           # échantillon CPU précédent


def _stat_cpu():
    """Charge CPU en % (échantillonnée entre deux appels). None si indispo."""
    global _cpu_prev
    try:
        if os.name == "nt":
            import ctypes
            from ctypes import wintypes
            idle, kern, user = wintypes.FILETIME(), wintypes.FILETIME(), wintypes.FILETIME()
            ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kern),
                                                  ctypes.byref(user))
            q = lambda ft: (ft.dwHighDateTime << 32) | ft.dwLowDateTime
            idl, tot = q(idle), q(kern) + q(user)
        else:
            with open("/proc/stat") as f:
                v = [int(p) for p in f.readline().split()[1:]]
            idl, tot = v[3] + v[4], sum(v)
        if _cpu_prev is None:
            _cpu_prev = (idl, tot)
            return None
        di, dt = idl - _cpu_prev[0], tot - _cpu_prev[1]
        _cpu_prev = (idl, tot)
        return max(0, min(100, int(100 * (1 - di / dt)))) if dt > 0 else None
    except Exception:
        return None


def _stat_ram():
    """% de RAM utilisée. None si indispo."""
    try:
        if os.name == "nt":
            import ctypes

            class _MS(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            ("a", ctypes.c_ulonglong), ("b", ctypes.c_ulonglong),
                            ("c", ctypes.c_ulonglong), ("d", ctypes.c_ulonglong),
                            ("e", ctypes.c_ulonglong), ("f", ctypes.c_ulonglong),
                            ("g", ctypes.c_ulonglong)]
            ms = _MS()
            ms.dwLength = ctypes.sizeof(_MS)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(ms))
            return int(ms.dwMemoryLoad)
        with open("/proc/meminfo") as f:
            d = {}
            for line in f:
                parts = line.split()
                d[parts[0].rstrip(":")] = int(parts[1])
        tot = d["MemTotal"]
        dispo = d.get("MemAvailable", d.get("MemFree", 0))
        return int(100 * (tot - dispo) / tot) if tot else None
    except Exception:
        return None


def lire_touche(valides=None):
    """Attend UNE touche, sans appuyer sur Entrée.

    valides : ensemble de jetons acceptés — des caractères en minuscules ('h') et/ou
    les noms 'enter' / 'esc'. None = n'importe quelle touche. Renvoie le jeton.
    Repli si le terminal n'a pas de lecture brute : on lit une ligne avec input()."""
    attendus = set(valides) if valides else None
    with _Clavier() as kb:
        if kb.ok:
            kb.vider()
            while True:
                for ev in kb.evenements():
                    quoi = ev[0]
                    if quoi == "ctrl-c":
                        raise KeyboardInterrupt
                    if quoi in ("enter", "esc"):
                        jeton = quoi
                    elif quoi == "char":
                        jeton = ev[1].lower()
                    else:
                        continue
                    if attendus is None or jeton in attendus:
                        return jeton
                time.sleep(0.02)
    while True:                                   # repli : pas de clavier brut
        s = input().strip().lower()
        jeton = s[:1] if s else "enter"
        if attendus is None or jeton in attendus:
            return jeton


def attendre_touche(message="Appuie sur une touche pour revenir au menu"):
    _ecrire("\n  " + DISCRET + "╾  " + message + "  ╼" + BASE)
    return lire_touche()


# ---------- Conversation ----------


def demander_texte(invite):
    _ecrire("\n" + OR + "  " + invite + " › " + BLANC)
    try:
        return input().strip()
    finally:
        _ecrire(BASE)


def info(texte, couleur=DISCRET):
    _ecrire(BASE + couleur + texte + BASE + "\n")


def erreur(texte):
    info("✖ " + texte, ROUGE)


