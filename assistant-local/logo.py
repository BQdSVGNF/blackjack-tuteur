"""Le logo fsociety en DEMI-BLOCS « ▀ » (2 pixels par cellule), en relief et animé.

· lettres bulles blanches ÉCLAIRÉES (lumière en haut à gauche : reflet brillant,
  bords ombrés), « f » dans la couleur du thème avec un halo ;
· extrusion 3D sombre vers le bas à droite ;
· coulures de sang qui « respirent », gouttes qui se détachent et tombent ;
· animation d'entrée (assemblage en glitch → flash → reflet → le sang coule),
  battement du « f », reflet qui passe, glitchs rares.

La forme vient de logo_fsociety.bin (carte en niveaux de gris, générée par
fsociety/dev/mklogo_hub.py, mêmes lettres bulles que le logo en $).
"""
import math
import os
import random
import struct
import zlib

import chemins
import marque

_ICI = os.path.dirname(os.path.abspath(__file__))
_CARTE = None                      # (largeur, hauteur, plan_lettres, plan_f)
DUREE_ENTREE = 2.6                 # secondes


def _carte():
    global _CARTE
    if _CARTE is None:
        try:
            with open(chemins.ressource(_ICI, marque.M["logo"]), "rb") as f:
                brut = f.read()
            if brut[:4] != b"FSL1":
                raise ValueError("format")
            w, h = struct.unpack("<HH", brut[4:8])
            px = zlib.decompress(brut[8:])
            _CARTE = (w, h, px[:w * h], px[w * h:2 * w * h])
        except (OSError, ValueError, zlib.error, struct.error):
            _CARTE = (0, 0, b"", b"")
    return _CARTE


def _reduire(plan, w, h, tw, th):
    """Moyenne par zones (w×h → tw×th) : couverture 0..1 de chaque pixel cible."""
    xs = [int(i * w / tw) for i in range(tw + 1)]
    ys = [int(j * h / th) for j in range(th + 1)]
    sortie = []
    for j in range(th):
        y0, y1 = ys[j], max(ys[j + 1], ys[j] + 1)
        ligne = []
        for i in range(tw):
            x0, x1 = xs[i], max(xs[i + 1], xs[i] + 1)
            s = 0
            for y in range(y0, y1):
                base = y * w
                s += sum(plan[base + x0:base + x1])
            ligne.append(s / (255.0 * (y1 - y0) * (x1 - x0)))
        sortie.append(ligne)
    return sortie


def _flou(m, r):
    """Flou « boîte » de rayon r (séparable)."""
    H, W = len(m), len(m[0])
    tmp = [[0.0] * W for _ in range(H)]
    for y in range(H):
        row = m[y]
        for x in range(W):
            a, b = max(0, x - r), min(W, x + r + 1)
            tmp[y][x] = sum(row[a:b]) / (b - a)
    out = [[0.0] * W for _ in range(H)]
    for x in range(W):
        for y in range(H):
            a, b = max(0, y - r), min(H, y + r + 1)
            out[y][x] = sum(tmp[k][x] for k in range(a, b)) / (b - a)
    return out


def _mix(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def _dims(tc):
    w, h, _, _ = _carte()
    ls = max(round(tc * h / w), 4)               # hauteur des lettres (sous-pixels)
    ds = round(ls * 0.36)                        # place des coulures sous les lettres
    if (ls + ds) % 2:
        ds += 1
    return ls, ds, (ls + ds) // 2


def taille(largeur_max, lignes_max, largeur_pref=64):
    """Largeur (colonnes) du plus grand logo qui tient, ou 0 si trop petit."""
    if not _carte()[0]:
        return 0
    tc = min(largeur_pref, largeur_max)
    while tc >= 30:
        if _dims(tc)[2] <= lignes_max:
            return tc
        tc -= 1
    return 0


class LogoAnime:
    """Le logo prêt à animer pour une largeur donnée (tout le coûteux est précalculé)."""

    def __init__(self, tc, accent, ombre, fond, graine=7):
        w, h, pa, pf = _carte()
        self.tc = tc
        self.ls, self.ds, self.lignes = _dims(tc)
        self.H = self.ls + self.ds
        self.accent, self.fond = accent, fond
        ls, H = self.ls, self.H
        A = _reduire(pa, w, h, tc, ls)
        F = _reduire(pf, w, h, tc, ls)
        self.A, self.F = A, F
        rnd = random.Random(graine)
        self.rnd = random.Random(graine + 1)

        # --- éclairage : la pente du masque flouté donne l'orientation de la surface
        B = _flou(A, max(1, ls // 10))
        L = (-0.55, -0.62, 0.56)                     # lumière : en haut à gauche, de face
        nl = math.sqrt(sum(c * c for c in L))
        L = tuple(c / nl for c in L)
        blanc = (240, 240, 244)
        acc_h = _mix(accent, (255, 255, 255), 0.12)
        acc_b = _mix(accent, (0, 0, 0), 0.30)
        self.base = [[None] * tc for _ in range(ls)]     # couleur éclairée de la lettre
        self.cov = A
        self.est_f = [[False] * tc for _ in range(ls)]
        for y in range(ls):
            v = y / max(ls - 1, 1)
            for x in range(tc):
                a = A[y][x]
                if a <= 0.03:
                    continue
                gx = (B[y][min(x + 1, tc - 1)] - B[y][max(x - 1, 0)]) * 2.2
                gy = (B[min(y + 1, ls - 1)][x] - B[max(y - 1, 0)][x]) * 2.2
                n = (-gx, -gy, 0.55)
                nn = math.sqrt(n[0] * n[0] + n[1] * n[1] + n[2] * n[2])
                d = (n[0] * L[0] + n[1] * L[1] + n[2] * L[2]) / nn
                lum = 0.64 + 0.58 * max(d, -0.25)
                f_ = F[y][x] >= 0.5 * a
                self.est_f[y][x] = f_
                c = _mix(acc_h, acc_b, v) if f_ else _mix(blanc, (214, 216, 224), v * 0.7)
                c = tuple(min(255.0, ch * lum) for ch in c)
                if d > 0.72:                                  # reflet brillant
                    c = _mix(c, (255, 255, 255), min((d - 0.72) * 3.0, 0.9))
                self.base[y][x] = c

        # --- extrusion 3D (vers le bas à droite) + halo autour du « f »
        prof = max(2, ls // 10)
        self.extr = [[None] * tc for _ in range(H)]
        sombre = _mix(ombre, (0, 0, 0), 0.40)
        for k in range(prof, 0, -1):
            c = _mix(sombre, (0, 0, 0), (k - 1) / prof * 0.55)
            for y in range(ls):
                for x in range(tc):
                    if A[y][x] > 0.45 and y + k < H and x + k < tc and (
                            y + k >= ls or A[y + k][x + k] < 0.45):
                        # pas dans les creux fermés (« o », « e ») : seulement le dessous
                        if y + k + 1 >= ls or x + k + 1 >= tc or A[min(y + k + 1, ls - 1)][x + k] < 0.45 \
                                or y + k >= ls:
                            self.extr[y + k][x + k] = c
        Ff = _flou([[1.0 if (A[y][x] > 0.4 and self.est_f[y][x]) else 0.0 for x in range(tc)]
                    for y in range(ls)], max(2, ls // 7))
        self.halo = [[(Ff[y][x] if A[y][x] < 0.4 else 0.0) for x in range(tc)] for y in range(ls)]

        # --- bas des lettres + coulures
        self.bas = [-1] * tc
        for x in range(tc):
            for y in range(ls - 1, -1, -1):
                if A[y][x] >= 0.5:
                    self.bas[x] = y
                    break
        self.coulures = []                          # [x, largeur, longueur max, phase, vitesse]
        x = 0
        while x < tc:
            larg = rnd.choice((1, 1, 2))
            if rnd.random() < 0.40 and self.bas[x] >= 0 and all(
                    0 <= x + k < tc and self.bas[x + k] >= 0 for k in range(larg)):
                lmax = max(2, int(round(self.ds * (0.35 + 0.65 * rnd.random() ** 1.2))))
                lmax = min(lmax, H - 2 - self.bas[x])
                self.coulures.append([x, larg, lmax, rnd.uniform(0, 6.28), rnd.uniform(0.35, 0.9)])
            x += larg + rnd.randint(0, 1)
        self.gouttes = []                           # [x, y (sous-pixels), vitesse]
        self._t_prec = None

    # ------------------------------------------------------------------
    def _longueur(self, c, t, croissance):
        x, larg, lmax, ph, v = c
        respire = 0.72 + 0.28 * math.sin(ph + t * v)
        return lmax * respire * croissance

    def image(self, t, entree=1.0, glitch=False):
        """Grille de sous-pixels (H × tc) : (r,g,b) ou None.
        t : temps (s) ; entree : 0 → 1 pendant l'animation d'entrée ; glitch : parasites."""
        tc, ls, H, A = self.tc, self.ls, self.H, self.cov
        acc = self.accent
        g = [[None] * tc for _ in range(H)]
        nat = [[0] * tc for _ in range(H)]                # 1 relief, 2 halo, 3 lettre, 4 sang, 5 goutte
        pur = [[None] * tc for _ in range(H)]             # couleur de la lettre AVANT lissage des bords
        self.nature, self.pur = nat, pur
        p = entree
        # phases de l'entrée
        assemble = min(p / 0.30, 1.0)                      # lignes qui s'assemblent
        flash = max(0.0, 1.0 - abs(p - 0.34) / 0.06) if p < 0.42 else 0.0
        croissance = max(0.0, min((p - 0.45) / 0.45, 1.0))  # le sang se met à couler
        # battement du « f » (toutes les 3,6 s : « boum-boum »)
        cyc = (t % 3.6)
        coeur = max(0.0, 1.0 - abs(cyc - 0.10) / 0.10) + 0.7 * max(0.0, 1.0 - abs(cyc - 0.36) / 0.10)
        coeur *= min(1.0, p * 2)
        # reflet qui balaie le logo (pendant l'entrée, puis toutes les 7 s)
        if p < 1.0:
            s_ref = -12 + (tc + 30) * ((p - 0.42) / 0.30) if 0.42 <= p <= 0.72 else None
        else:
            cr = t % 7.0
            s_ref = -12 + (tc + 30) * (cr / 0.9) if cr < 0.9 else None

        # 1) extrusion (sous les lettres)
        if assemble >= 1.0:
            for y in range(H):
                ex = self.extr[y]
                row = g[y]
                for x in range(tc):
                    if ex[x] is not None:
                        row[x] = ex[x]
                        nat[y][x] = 1
        # 2) halo du « f »
        if p > 0.3:
            k_halo = 0.22 + 0.45 * coeur
            for y in range(ls):
                hy = self.halo[y]
                for x in range(tc):
                    h_ = hy[x]
                    if h_ > 0.04 and g[y][x] is None:
                        g[y][x] = tuple(c * min(1.0, h_ * 1.6) * k_halo for c in acc)
                        nat[y][x] = 2
        # 3) lettres (+ assemblage en glitch, flash, reflet, battement)
        rnd = self.rnd
        for y in range(ls):
            dec = 0
            if assemble < 1.0:
                sens = 1 if (y // 2) % 2 else -1
                dec = int(sens * (1.0 - assemble) ** 2 * (tc * 0.6) * (0.5 + 0.5 * math.sin(y * 1.7)))
            if glitch and rnd.random() < 0.18:
                dec = rnd.randint(-4, 4)
            base_y = self.base[y]
            row = g[y]
            for x in range(tc):
                c = base_y[x]
                if c is None:
                    continue
                xx = x + dec
                if not (0 <= xx < tc):
                    continue
                a = A[y][x]
                est_f = self.est_f[y][x]
                if assemble < 1.0 and rnd.random() < 0.25 * (1.0 - assemble):
                    c = acc if rnd.random() < 0.5 else (255, 255, 255)
                if est_f and coeur > 0.0:
                    c = _mix(c, _mix(acc, (255, 255, 255), 0.25), coeur * 0.55)
                if flash > 0.0:
                    c = _mix(c, (255, 255, 255), flash * 0.85)
                if s_ref is not None:
                    d = abs(x + y * 0.55 - s_ref)
                    if d < 3.5:
                        c = _mix(c, (255, 255, 255), (1.0 - d / 3.5) * 0.85)
                pur[y][xx] = c
                if a < 0.97:                                   # bord lissé
                    dessous = row[xx] if row[xx] is not None else self.fond
                    c = _mix(dessous, c, a)
                row[xx] = c
                nat[y][xx] = 3
        # 4) coulures (elles respirent) + gouttes qui se détachent
        if croissance > 0.0:
            dt = 0.0 if self._t_prec is None else max(0.0, min(t - self._t_prec, 0.2))
            for c in self.coulures:
                x0, larg = c[0], c[1]
                L = self._longueur(c, t, croissance)
                Li = int(L)
                for k in range(larg):
                    x = x0 + k
                    b = self.bas[x]
                    for j in range(1, Li + 1):
                        y = b + j
                        if y >= H:
                            break
                        u = j / max(L, 1.0)
                        col = _mix(acc, _mix(acc, (0, 0, 0), 0.5), u)
                        if k == 0 and larg == 2:
                            col = _mix(col, (255, 255, 255), 0.18)   # reflet sur la coulure
                        g[y][x] = col
                        nat[y][x] = 4
                    y = b + Li + 1                                   # bout arrondi, brillant
                    if Li >= 2 and y < H:
                        g[y][x] = _mix(acc, (255, 255, 255), 0.30)
                        nat[y][x] = 4
                # une goutte se détache parfois du bout d'une coulure pleine
                if croissance >= 1.0 and L > c[2] * 0.9 and rnd.random() < 0.012:
                    self.gouttes.append([x0, float(self.bas[x0] + Li + 1), 0.0])
            reste = []
            for gt in self.gouttes:
                gt[2] += 26.0 * dt                       # gravité (sous-pixels/s²)
                gt[1] += gt[2] * dt
                y = int(gt[1])
                if y < H:
                    reste.append(gt)
                    for yy, kk in ((y, 0.0), (y - 1, 0.45)):
                        if 0 <= yy < H:
                            g[yy][gt[0]] = _mix(_mix(acc, (255, 255, 255), 0.2), (0, 0, 0), kk)
                            nat[yy][gt[0]] = 5
            self.gouttes = reste
        self._t_prec = t
        return g

    def cellules(self, t, entree=1.0, glitch=False, quant=6):
        """Le logo en cellules (car, couleur_texte, couleur_fond) pour interface._emettre.
        Couleurs arrondies (quant) : moins de changements d'une image à l'autre."""
        from interface import _txt, _fond
        g = self.image(t, entree, glitch)
        q = lambda c: (int(c[0]) // quant * quant, int(c[1]) // quant * quant, int(c[2]) // quant * quant)
        out = []
        for r in range(0, self.H, 2):
            haut, bas = g[r], g[r + 1] if r + 1 < self.H else [None] * self.tc
            row = []
            for x in range(self.tc):
                ct, cb = haut[x], bas[x]
                if ct is None and cb is None:
                    row.append((" ", None, None))
                    continue
                ct = q(ct) if ct is not None else self.fond
                cb = q(cb) if cb is not None else self.fond
                row.append(("▀", _txt(*ct), _fond(*cb)))
            out.append(row)
        return out


    # ------------------------------------------------------------------
    # Rendu EN CARACTÈRES : l'intérieur des lettres en « $ » (comme le logo de
    # fsociety.ps1), les bords en caractères choisis selon leur FORME (/ \ ( ) _ . '
    # " o m d b p q…) pour que les courbes restent lisses.
    def _forme(self):
        """Le caractère de chaque case des lettres, d'après la couverture en 2×4."""
        if getattr(self, "_glyphes", None) is not None:
            return self._glyphes
        w, h, pa, _ = _carte()
        tc, ls = self.tc, self.ls
        fin = _reduire(pa, w, h, 2 * tc, 2 * ls)          # 2 colonnes × 4 lignes par case
        rangs = (ls + 1) // 2
        gl = [[" "] * tc for _ in range(rangs)]
        for r in range(rangs):
            for x in range(tc):
                bits = []
                for k in range(4):
                    yy = 4 * r + k
                    for dx in (0, 1):
                        bits.append(1 if yy < 2 * ls and fin[yy][2 * x + dx] >= 0.5 else 0)
                gl[r][x] = _glyphe(bits)
        self._glyphes = gl
        return gl

    def cellules_car(self, t, entree=1.0, glitch=False, quant=6):
        """Le logo en CARACTÈRES (car, couleur_texte, None) pour interface._emettre."""
        from interface import _txt
        g = self.image(t, entree, glitch)
        nat = self.nature
        forme = self._forme()
        rnd = self.rnd
        q = lambda c: (int(c[0]) // quant * quant, int(c[1]) // quant * quant, int(c[2]) // quant * quant)
        brouille = entree < 0.30 or glitch                  # assemblage / glitch : caractères au hasard
        out = []
        for r in range(0, self.H, 2):
            row = []
            cr = r // 2
            for x in range(self.tc):
                n1 = nat[r][x]
                n2 = nat[r + 1][x] if r + 1 < self.H else 0
                n = max(n1, n2)
                if n == 0:
                    row.append((" ", None, None))
                    continue
                src = self.pur if n == 3 else g                # lettres : couleur pure (le
                cs = [c for c, k in ((src[r][x], n1),           # caractère dessine déjà le bord)
                                     (src[r + 1][x] if r + 1 < self.H else None, n2))
                      if c is not None and k == n]
                c = cs[0] if len(cs) == 1 else _mix(cs[0], cs[1], 0.5)
                if n == 3:                                   # lettre (couleurs vives : un
                    c = _mix(c, (255, 255, 255) if c[1] > 90 else c, 0.25)   # caractère sombre s'efface)
                    ch = forme[cr][x] if cr < len(forme) else "$"
                    if ch == " " or brouille:
                        ch = "$" if not brouille else rnd.choice(_BROUILLE)
                    elif ch == "$" and rnd.random() < 0.004:  # la matrice « vit » : un $ scintille
                        ch = rnd.choice(_BROUILLE)
                        c = _mix(c, self.accent, 0.6)
                elif n in (4, 5):                            # sang : coulures et gouttes
                    if n1 == n and n2 == n:
                        ch = "$" if n == 4 else ":"
                    elif n1 == n:
                        ch = "'"
                    else:
                        ch = "." if n == 5 else ","
                else:                                        # relief / halo : rien en caractères
                    row.append((" ", None, None))
                    continue
                row.append((ch, _txt(*q(c)), None))
            out.append(row)
        return out


# Les formes 2×4 (lignes de haut en bas, colonne gauche puis droite) des caractères
_FORMES = {      # que des symboles : des lettres se liraient comme du texte parasite
    "$": "11111111", '"': "11000000", "`": "10000000", "'": "01000000",
    ".": "00000010", ",": "00000001", "_": "00000011", "-": "00001100", "=": "00111100",
    "[": "10101010", "]": "01010101", "(": "01101001", ")": "10010110",
    "/": "01011010", "\\": "10100101",
}
_FORMES_BITS = [(ch, [int(b) for b in bits]) for ch, bits in _FORMES.items()]
_BROUILLE = "$#%&@0123456789ABCDEF<>/\\|*+=?"
_MEMO_GLYPHE = {}


def _glyphe(bits):
    n = sum(bits)
    if n == 0:
        return " "
    if n >= 5:                                     # case presque pleine : « $ »
        return "$"
    if n == 1:                                     # un seul point : on l'oublie (moins de bruit)
        return " "
    cle = tuple(bits)
    if cle not in _MEMO_GLYPHE:
        _MEMO_GLYPHE[cle] = min(_FORMES_BITS, key=lambda f: sum(a != b for a, b in zip(f[1], bits)))[0]
    return _MEMO_GLYPHE[cle]


_CACHE = {}


def lignes(tc, accent, sombre, fond, graine=7, style="car"):
    """Le logo FIXE (au repos) en lignes de texte ANSI, larges de tc colonnes.
    style : « car » (en caractères) ou « blocs » (demi-blocs pleins)."""
    cle = (tc, accent, sombre, fond, graine, style)
    if cle not in _CACHE:
        lg = LogoAnime(tc, accent, sombre, fond, graine)
        lg.rnd = random.Random(3)
        cells = lg.cellules_car(1.3, 1.0) if style == "car" else lg.cellules(1.3, 1.0)
        out = []
        for row in cells:
            buf = []
            for ch, fg, bg in row:
                if ch == " ":
                    buf.append(f"\x1b[48;2;{fond[0]};{fond[1]};{fond[2]}m ")
                else:
                    buf.append(fg + (bg or f"\x1b[48;2;{fond[0]};{fond[1]};{fond[2]}m") + ch)
            out.append("".join(buf) + "\x1b[0m")
        _CACHE[cle] = out
    return _CACHE[cle]


# =====================================================================
#  Polices EN CARACTÈRES (figlet, tracés pré-calculés : rien à installer)
# =====================================================================
# « bloody » : les lettres dégoulinent de sang (█ ▓ ▒ ░) — 62 × 10
SANG = [
    '  █████▒ ██████  ▒█████   ▄████▄   ██▓▓█████▄▄▄█████▓▓██   ██▓',
    '▓██   ▒▒██    ▒ ▒██▒  ██▒▒██▀ ▀█  ▓██▒▓█   ▀▓  ██▒ ▓▒ ▒██  ██▒',
    '▒████ ░░ ▓██▄   ▒██░  ██▒▒▓█    ▄ ▒██▒▒███  ▒ ▓██░ ▒░  ▒██ ██░',
    '░▓█▒  ░  ▒   ██▒▒██   ██░▒▓▓▄ ▄██▒░██░▒▓█  ▄░ ▓██▓ ░   ░ ▐██▓░',
    '░▒█░   ▒██████▒▒░ ████▓▒░▒ ▓███▀ ░░██░░▒████▒ ▒██▒ ░   ░ ██▒▓░',
    ' ▒ ░   ▒ ▒▓▒ ▒ ░░ ▒░▒░▒░ ░ ░▒ ▒  ░░▓  ░░ ▒░ ░ ▒ ░░      ██▒▒▒ ',
    ' ░     ░ ░▒  ░ ░  ░ ▒ ▒░   ░  ▒    ▒ ░ ░ ░  ░   ░     ▓██ ░▒░ ',
    ' ░ ░   ░  ░  ░  ░ ░ ░ ▒  ░         ▒ ░   ░    ░       ▒ ▒ ░░  ',
    '             ░      ░ ░  ░ ░       ░     ░  ░         ░ ░     ',
    '                         ░                            ░ ░     ',
]
# « slant » : la même famille que « made by CLM » — 40 × 6
SLANT = [
    '    ____                _      __       ',
    '   / __/________  _____(_)__  / /___  __',
    '  / /_/ ___/ __ \\/ ___/ / _ \\/ __/ / / /',
    ' / __(__  ) /_/ / /__/ /  __/ /_/ /_/ / ',
    '/_/ /____/\\____/\\___/_/\\___/\\__/\\__, /  ',
    '                               /____/   ',
]

# Les mêmes polices pour la marque X4LT (le « X » joue le rôle du « f » rouge)
SANG_X4LT = [
    '▒██   ██▒  ██▓  ██▓  ██▓  ▄▄▄█████▓',
    '▒▒ █ █ ▒░ ▓██▒  ██▒ ▓██▒  ▓  ██▒ ▓▒',
    '░░  █   ░ ▒██░  ██░ ▒██░  ▒ ▓██░ ▒░',
    ' ░ █ █ ▒  ░██▄▄▄██▓ ▒██░  ░ ▓██▓ ░ ',
    '▒██▒ ▒██▒  ▀▀▀▀▀██▒ ░██████▒▒██▒ ░ ',
    '▒▒ ░ ░▓ ░       ██░ ░ ▒░▓  ░▒ ░░   ',
    '░░   ░▒ ░       ▒▓░ ░ ░ ▒  ░  ░    ',
    ' ░    ░         ░▒    ░ ░   ░      ',
    ' ░    ░          ░      ░  ░       ',
    '                                   ',
]
SLANT_X4LT = [
    '   _  ____ __  __  ______',
    '  | |/ / // / / / /_  __/',
    '  |   / // /_/ /   / /   ',
    ' /   /__  __/ /___/ /    ',
    '/_/|_| /_/ /_____/_/     ',
    '                         ',
]
COL_F_SANG, COL_F_SLANT = 8, 7                   # largeur de la lettre rouge (le « f »)
if marque.ID == "x4lt":
    SANG, SLANT = SANG_X4LT, SLANT_X4LT
    COL_F_SANG, COL_F_SLANT = 9, 6

_POIDS = {"█": 1.0, "▄": 1.0, "▀": 1.0, "▐": 1.0, "▌": 1.0, "▓": 0.78, "▒": 0.55, "░": 0.32}
_ORDRE_SANG = "░▒▓█"


class FigletAnime:
    """Un logo en police figlet, coloré et animé : le haut des lettres blanc, le sang
    qui coule en rouge, le « f » rouge ; entrée en décodage, reflet, battement du
    « f », glitch, et le sang qui « coule » (les ░▒▓ bougent doucement)."""

    def __init__(self, art, accent, fond, col_f=7, graine=11, fondu=True):
        self.art = art
        self.fondu = fondu                               # blanc → rouge vers le bas (police sang)
        self.L, self.W = len(art), max(len(l) for l in art)
        self.accent, self.fond, self.col_f = accent, fond, col_f
        self.rnd = random.Random(graine)
        rnd = random.Random(graine + 2)
        self.delai = [[rnd.random() * 0.55 for _ in range(self.W)] for _ in range(self.L)]
        # le sang qui coule : chaque case de ░▒▓ a sa phase
        self.phase = [[rnd.random() * 6.28 for _ in range(self.W)] for _ in range(self.L)]

    def _couleur(self, ch, x, y):
        v = y / max(self.L - 1, 1)
        poids = _POIDS.get(ch, 1.0)
        if x < self.col_f:                               # le « f »
            c = _mix(_mix(self.accent, (255, 255, 255), 0.15), _mix(self.accent, (0, 0, 0), 0.4), v)
        elif not self.fondu:                             # lettres blanches (slant)
            c = _mix((250, 250, 252), (200, 202, 210), v * 0.6)
        else:                                            # blanc en haut → sang en bas
            k = max(0.0, min((v - 0.25) / 0.55, 1.0))
            if poids < 0.9:
                k = max(k, 0.55 + 0.45 * (1 - poids))
            c = _mix((246, 246, 250), self.accent, k)
        return tuple(ch_ * (0.45 + 0.55 * poids) for ch_ in c)

    def cellules(self, t, entree=1.0, glitch=False, quant=6):
        from interface import _txt
        rnd = self.rnd
        q = lambda c: (int(c[0]) // quant * quant, int(c[1]) // quant * quant, int(c[2]) // quant * quant)
        flash = max(0.0, 1.0 - abs(entree - 0.66) / 0.07) if entree < 0.75 else 0.0
        cyc = t % 3.6
        coeur = max(0.0, 1.0 - abs(cyc - 0.10) / 0.10) + 0.7 * max(0.0, 1.0 - abs(cyc - 0.36) / 0.10)
        if entree < 1.0:
            s_ref = -10 + (self.W + 24) * ((entree - 0.70) / 0.30) if entree >= 0.70 else None
        else:
            cr = t % 7.0
            s_ref = -10 + (self.W + 24) * (cr / 0.8) if cr < 0.8 else None
        out = []
        for y, ligne in enumerate(self.art):
            dec = rnd.randint(-3, 3) if (glitch and rnd.random() < 0.3) else 0
            row = [(" ", None, None)] * self.W
            for x, ch in enumerate(ligne):
                if ch == " ":
                    continue
                xx = x + dec
                if not (0 <= xx < self.W):
                    continue
                apparu = entree >= 1.0 or entree * 1.0 >= self.delai[y][x]
                if not apparu:
                    continue
                c = self._couleur(ch, x, y)
                aff = ch
                if entree < 1.0 and entree < self.delai[y][x] + 0.10:   # en cours de décodage
                    aff = rnd.choice(_BROUILLE)
                    c = self.accent if rnd.random() < 0.5 else (255, 255, 255)
                elif ch in _ORDRE_SANG[:3] and math.sin(self.phase[y][x] + t * 1.3) > 0.93:
                    i = _ORDRE_SANG.index(ch)                # le sang « coule »
                    aff = _ORDRE_SANG[min(i + 1, 3)]
                if x < self.col_f and coeur > 0.0:
                    c = _mix(c, _mix(self.accent, (255, 255, 255), 0.3), coeur * 0.5)
                if flash > 0.0:
                    c = _mix(c, (255, 255, 255), flash * 0.8)
                if s_ref is not None:
                    d = abs(x + y * 0.8 - s_ref)
                    if d < 3.0:
                        c = _mix(c, (255, 255, 255), (1.0 - d / 3.0) * 0.8)
                row[xx] = (aff, _txt(*q(c)), None)
            out.append(row)
        return out


def lignes_figlet(art, accent, fond, col_f=7, fondu=False):
    """Un logo figlet FIXE en lignes ANSI."""
    cle = ("fig", tuple(art), accent, fond, col_f, fondu)
    if cle not in _CACHE:
        fa = FigletAnime(art, accent, fond, col_f, fondu=fondu)
        cells = fa.cellules(1.3, 1.0)
        out = []
        for row in cells:
            buf = []
            for ch, fg, _ in row:
                buf.append(f"\x1b[48;2;{fond[0]};{fond[1]};{fond[2]}m" + ((fg + ch) if ch != " " else " "))
            out.append("".join(buf) + "\x1b[0m")
        _CACHE[cle] = out
    return _CACHE[cle]
