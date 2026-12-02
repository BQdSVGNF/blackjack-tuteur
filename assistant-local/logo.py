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

_ICI = os.path.dirname(os.path.abspath(__file__))
_CARTE = None                      # (largeur, hauteur, plan_lettres, plan_f)
DUREE_ENTREE = 2.6                 # secondes


def _carte():
    global _CARTE
    if _CARTE is None:
        try:
            with open(os.path.join(_ICI, "logo_fsociety.bin"), "rb") as f:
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
        # 2) halo du « f »
        if p > 0.3:
            k_halo = 0.22 + 0.45 * coeur
            for y in range(ls):
                hy = self.halo[y]
                for x in range(tc):
                    h_ = hy[x]
                    if h_ > 0.04 and g[y][x] is None:
                        g[y][x] = tuple(c * min(1.0, h_ * 1.6) * k_halo for c in acc)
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
                if a < 0.97:                                   # bord lissé
                    dessous = row[xx] if row[xx] is not None else self.fond
                    c = _mix(dessous, c, a)
                row[xx] = c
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
                    y = b + Li + 1                                   # bout arrondi, brillant
                    if Li >= 2 and y < H:
                        g[y][x] = _mix(acc, (255, 255, 255), 0.30)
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


_CACHE = {}


def lignes(tc, accent, sombre, fond, graine=7):
    """Le logo FIXE (au repos) en lignes de texte ANSI, larges de tc colonnes."""
    cle = (tc, accent, sombre, fond, graine)
    if cle not in _CACHE:
        lg = LogoAnime(tc, accent, sombre, fond, graine)
        cells = lg.cellules(1.3, 1.0)
        out = []
        for row in cells:
            buf = []
            for ch, fg, bg in row:
                if ch == " ":
                    buf.append(f"\x1b[48;2;{fond[0]};{fond[1]};{fond[2]}m ")
                else:
                    buf.append(fg + bg + ch)
            out.append("".join(buf) + "\x1b[0m")
        _CACHE[cle] = out
    return _CACHE[cle]
