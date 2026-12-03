"""L'œil d'accueil dans SA PROPRE FENÊTRE — comme la vidéo de référence (« Eye - Crimson »).

Pourquoi une fenêtre : dans un terminal, chaque case est deux fois plus haute que large
et la police est grosse ; l'œil de la vidéo est dessiné dans une fenêtre graphique avec
~168 × 74 PETITS caractères presque carrés. Ici on fait pareil, avec tkinter (fourni
avec Python, rien à installer) :

  · globe oculaire en 3D (sphère) qui TOURNE vers le curseur de la souris (yaw / pitch),
    même quand le curseur est hors de la fenêtre ;
  · iris en texture (pétales rouges / fibres blanches) plaqué sur la sphère, pupille qui
    se rétracte quand le curseur s'approche (« menace »), reflets de la cornée ;
  · paupières (ouverture max 0,88 comme la vidéo), clignements, peau texturée autour ;
  · rendu « encre » 3 tons (noir, rouge, blanc) en glyphes lourds $ & W M @ ;
  · parasites : bandes décalées avec dédoublement RVB (franges cyan / rouges).

Rendu rapide en pur Python : chaque case reçoit un CODE (glyphe × couleur) ; chaque
ligne est une chaîne de codes, découpée par couleur avec str.translate (en C), et chaque
(ligne, couleur) est UN objet texte du Canvas, mis à jour seulement s'il a changé.

ENTRÉE (ou double-clic) = entrer · ÉCHAP = quitter. lancer() renvoie "enter" / "esc".
"""
import math
import os
import random
import sys
import time

try:
    import tkinter as tk
    import tkinter.font as tkfont
except Exception:                                   # Python sans tkinter : on n'ouvre pas de fenêtre
    tk = None

COLS_CIBLE = 168                                    # comme la vidéo (168 × 74 glyphes)
RAPPORT_CASE = 1.24                                 # hauteur / largeur d'une case (≈ 7,8 / 6,3 px)
POLICES = ("Consolas", "Cascadia Mono", "Lucida Console", "DejaVu Sans Mono", "Courier New")
IPS = 60                                            # images par seconde visées

GLYPHES = " $&8BWM@#S%-01*+=<>/\\|?!ACEFHKXZ"
G = {c: i for i, c in enumerate(GLYPHES)}
PLUIE_CARS = "01$#@%&*+=<>/\\|?!ACEFHKXZ"


def disponible():
    """Peut-on ouvrir la fenêtre ? (tkinter présent + un écran graphique)."""
    if tk is None:
        return False
    if os.name == "nt":
        return True
    return bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))


# ---------------------------------------------------------------- palette (3 tons)
def _mix(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def _palette(acc, blanc=(240, 236, 236)):
    """Rampe « photocopie » : rouge (8 niveaux), rose (3), blanc (6), + cyan / rouge vif
    pour les parasites. Renvoie (liste RGB, index de départ de chaque famille)."""
    P = []
    base = {}
    base["R"] = len(P)
    for k in (0.13, 0.22, 0.34, 0.48, 0.63, 0.80, 1.0):
        P.append(tuple(v * k for v in acc))
    P.append(_mix(acc, blanc, 0.30))
    base["P"] = len(P)
    rose = _mix(acc, blanc, 0.52)
    for k in (0.45, 0.70, 1.0):
        P.append(tuple(v * k for v in rose))
    base["B"] = len(P)
    for k in (0.30, 0.42, 0.55, 0.68, 0.83, 1.0):
        P.append(tuple(v * k for v in blanc))
    base["C"] = len(P); P.append((40, 225, 220))         # cyan (parasites)
    base["X"] = len(P); P.append((255, 52, 72))          # rouge vif (parasites)
    P = [tuple(max(0, min(255, int(v))) for v in c) for c in P]
    return P, base


# ---------------------------------------------------------------- bruit / textures
def _bruit(W, H, sx, sy, rng):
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


NR, NA = 40, 360                                    # texture de l'iris (rayon × angle)


def _texture_iris(seed):
    """Iris en coordonnées polaires, comme la référence : fond blanc ($), larges RAYONS
    rouges qui partent de la pupille (bords roses), couronne rouge contre la pupille,
    bande blanche à l'extérieur. → (genre[ri][ai], lum[ri][ai]) ; genre 0 blanc, 1 rose, 2 rouge."""
    rng = random.Random(seed)
    ph = [rng.uniform(0, 6.283) for _ in range(8)]
    n1 = rng.choice((12, 13, 14))
    larg = [rng.uniform(-0.35, 0.35) for _ in range(64)]     # largeur propre à chaque rayon
    sin, cos = math.sin, math.cos
    genre, lum = [], []
    for ri in range(NR):
        t = ri / (NR - 1)                           # 0 = bord de la pupille, 1 = limbe
        gr, lr = [], []
        for ai in range(NA):
            a = ai * 6.283185 / NA
            tw = a + 0.10 * sin(2.5 * t + ph[6]) * t   # rayons légèrement courbes
            k1 = int(((tw * n1 / 6.283185) % n1))
            v = (0.5 + 0.5 * cos(n1 * tw + ph[0])) + 0.30 * larg[k1]
            v += 0.26 * (0.5 + 0.5 * cos(31 * tw + ph[1] + 1.5 * sin(3 * tw)))   # rayons fins
            v += 0.10 * (rng.random() - 0.5)
            seuil = 0.70 - 0.30 * max(0.0, 0.22 - t) / 0.22 + 0.22 * max(0.0, t - 0.62) / 0.24
            if t > 0.86:
                seuil = 9.0                          # bande blanche extérieure
            d = v - seuil
            g = 2 if d > 0.08 else 1 if d > -0.08 else 0
            if t < 0.07:
                g = 2 if v > 0.25 else 1             # couronne contre la pupille
            if g == 2:
                l = 0.78 + 0.22 * min(1.0, d * 2.0) + 0.06 * (rng.random() - 0.5)
            elif g == 1:
                l = 0.80 + 0.20 * rng.random()
            else:
                l = 0.80 + 0.20 * rng.random()
                if 0.82 < t < 0.87:
                    l *= 0.85
            if t > 0.95:
                l *= 1.0 - (t - 0.95) / 0.05 * 0.5
            gr.append(g); lr.append(min(l, 1.0))
        genre.append(gr); lum.append(lr)
    return genre, lum


# ---------------------------------------------------------------- moteur de l'œil
class Oeil:
    """Calcule, pour un état (regard, pupille, paupières), une grille de CODES
    (glyphe × couleur). Géométrie en pixels, grille cols × rows de cases cw × ch."""

    def __init__(self, cols, rows, cw, ch, acc, seed=None, bas_libre=0.13):
        self.cols, self.rows, self.cw, self.ch = cols, rows, cw, ch
        self.seed = seed if seed is not None else random.randint(1, 10 ** 6)
        self.pal, self.base = _palette(acc)
        self.NP = len(self.pal)
        GW, GH = cols * cw, rows * ch
        self.cx = GW * 0.5
        self.cy = GH * (1.0 - bas_libre) * 0.53
        self.Wo = GW * 0.405                        # demi-largeur de l'amande
        self.Ho = min(self.Wo / 2.05, GH * (1.0 - bas_libre) * 0.44)
        self.Wo = min(self.Wo, self.Ho * 2.05)
        self.Ri = self.Wo * 0.66                    # rayon de l'iris (coupé par les paupières)
        self.Rb = self.Wo * 1.06                    # rayon du globe
        self.sin_a = self.Ri / self.Rb
        self.cos_a = math.sqrt(1.0 - self.sin_a ** 2)
        rng = random.Random(self.seed)
        self.RND = [[rng.random() for _ in range(cols)] for _ in range(rows)]
        self.tex_g, self.tex_l = _texture_iris(self.seed)
        self._peau()
        self.cache = {}

    def code(self, glyphe, pal):
        return G[glyphe] * self.NP + pal

    def _peau(self):
        """Peau autour de l'œil (et paupières) : calculée une seule fois."""
        cols, rows, cw, ch = self.cols, self.rows, self.cw, self.ch
        rng = random.Random(self.seed * 3 + 1)
        V1 = _bruit(cols, rows, 14.0, 9.0, rng)
        V2 = _bruit(cols, rows, 5.0, 3.5, rng)
        V3 = _bruit(cols, rows, 3.2, 1.4, rng)     # éclats étirés (rides, cils)
        R, B, NP = self.base["R"], self.base["B"], self.NP
        GW, GH = cols * cw, rows * ch
        V4 = _bruit(cols, rows, 22.0, 12.0, rng)   # grappes d'éclats (zones de peau qui brillent)
        sk = []
        for r in range(rows):
            Y = (r + 0.5) * ch
            ny = (Y - self.cy) / self.Ho
            row = []
            for c in range(cols):
                X = (c + 0.5) * cw
                nx = (X - self.cx) / self.Wo
                e = math.hypot(nx, ny)
                rnd = self.RND[r][c]
                m = 0.55 * V1[r][c] + 0.30 * V2[r][c] + 0.15 * rnd
                vig = min(1.0, X / (GW * 0.06), (GW - X) / (GW * 0.06), Y / (GH * 0.08),
                          (GH * 0.90 - Y) / (GH * 0.06))
                vig = max(vig, 0.0)
                if e < 1.0:                          # paupières (quand l'œil se ferme)
                    L = (0.16 + 0.24 * m) * (0.7 + 0.3 * (1 - abs(ny)))
                else:
                    proche = max(0.0, 1.0 - (e - 1.0) / 1.2)
                    L = (m - 0.30) * (0.30 + 0.45 * proche)
                    if ny < 0 and 1.03 < e < 1.28:
                        L *= 0.25                    # ombre sous l'arcade
                    elif ny > 0 and 1.03 < e < 1.14:
                        L *= 0.35                    # pli sous l'œil
                    L *= vig
                gl = "W" if rnd < 0.50 else "&" if rnd < 0.88 else "M"
                code = None
                if e >= 1.10 and vig > 0.3:          # éclats blancs, en grappes
                    grappe = V4[r][c]
                    pres = max(0.0, 1.0 - abs(e - 1.65) / 1.1)
                    zone = (grappe - 0.50) * 3.2 * pres
                    s = V3[r][c]
                    if zone > 0.05 and s > 0.70 - 0.22 * min(zone, 1.0) and rnd > 0.18:
                        k = min((s - 0.45) * 2.0, 1.0)
                        if rnd > 0.42:
                            pal = B + min(5, 2 + int(k * 4))
                        else:
                            pal = R + min(7, 3 + int(k * 5))
                        code = G["&" if rnd > 0.58 else "W"] * NP + pal
                if code is None:
                    if L < 0.04:
                        code = 0
                    else:
                        code = G[gl] * NP + R + min(4, int(L * 8))
                row.append(code)
            sk.append(row)
        self.skin = sk

    # -------------------------------------------------------------------------
    def rendu(self, yaw, pitch, pupille, ouv):
        """Grille de codes (liste de listes) pour cet état. Mise en cache."""
        cle = (round(yaw, 3), round(pitch, 3), round(pupille, 2), round(ouv, 2))
        g = self.cache.get(cle)
        if g is not None:
            return g
        if len(self.cache) > 90:
            self.cache.pop(next(iter(self.cache)))
        g = self._calcul(yaw, pitch, pupille, ouv)
        self.cache[cle] = g
        return g

    def _prepare(self):
        """Tout ce qui ne dépend PAS du regard, calculé une seule fois par case :
        position sur la sphère, éclairage, bruit, glyphes. _calcul n'a plus qu'à tourner."""
        cols, rows, cw, ch = self.cols, self.rows, self.cw, self.ch
        cx, cy, Wo, Rb = self.cx, self.cy, self.Wo, self.Rb
        NP = self.NP
        R0, P0, B0 = self.base["R"], self.base["P"], self.base["B"]
        cDOL, cAND, c8, cW, cM, cS = G["$"], G["&"], G["8"], G["W"], G["M"], G["S"]
        GH = (G["@"], G["#"], G["&"], G["M"], G["@"], G["W"])
        Lx, Ly, Lz = -0.36, -0.46, 0.81              # lumière (en haut à gauche, devant)
        self.pX = [(c + 0.5) * cw for c in range(cols)]
        P = []
        for r in range(rows):
            Y = (r + 0.5) * ch
            uy = (Y - cy) / Rb
            UX, NZ, SB, SN, RG, CR, CP, CB, I2, I1, I0, BORD, HL, HS, ROSE = ([] for _ in range(15))
            for c in range(cols):
                X = (c + 0.5) * cw
                ux = (X - cx) / Rb
                q = 1.0 - ux * ux - uy * uy
                nz = math.sqrt(q) if q > 0.0 else 0.0
                rnd = self.RND[r][c]
                r2 = (rnd * 7.31) % 1.0
                lam = ux * Lx + uy * Ly + nz * Lz
                UX.append(ux)
                NZ.append(nz)
                SB.append((0.40 + 0.60 * (lam if lam > 0 else 0.0)) * (0.50 + 0.50 * nz))
                SN.append((r2 - 0.5) * 0.22)
                RG.append(abs((X - cx) / Wo) ** 2.0 * 0.95 + (r2 - 0.5) * 0.35)
                CR.append((cW if rnd < 0.6 else cAND) * NP + R0)
                CP.append((cM if rnd < 0.5 else cW) * NP + P0)
                CB.append((cM if r2 < 0.45 else cW if r2 < 0.93 else cDOL) * NP + B0)
                I2.append((cAND if rnd < 0.82 else c8) * NP + R0)
                I1.append((cAND if rnd < 0.6 else c8) * NP + P0)
                I0.append((cDOL if rnd < 0.80 else c8 if rnd < 0.93 else cS) * NP + B0)
                BORD.append((cW if rnd > 0.5 else cM) * NP + R0 + 2)
                HL.append(GH[int(rnd * 6)] * NP + B0)
                HS.append(0.12 + 0.50 * rnd)
                ROSE.append(rnd < 0.10)
            P.append((Y, uy, 0.90 + 0.10 * (uy * 0.5 + 0.5), UX, NZ, SB, SN, RG, CR, CP, CB, I2, I1, I0,
                      BORD, HL, HS, ROSE))
        self.P = P

    def _calcul(self, yaw, pitch, pupille, ouv):
        if getattr(self, "P", None) is None:
            self._prepare()
        cols, rows, cw, ch = self.cols, self.rows, self.cw, self.ch
        cx, cy, Wo, Ho, Rb = self.cx, self.cy, self.Wo, self.Ho, self.Rb
        NP = self.NP
        R0 = self.base["R"]
        tex_g, tex_l, P, pX = self.tex_g, self.tex_l, self.P, self.pX
        g = [row[:] for row in self.skin]
        sy, cyw = math.sin(yaw), math.cos(yaw)
        sp, cp = math.sin(pitch), math.cos(pitch)
        inv_sa = 1.0 / self.sin_a
        pf = max(0.10, min(0.97, 0.47 * pupille))   # pupille (fraction du rayon de l'iris)
        atan2, hyp, sin, acos = math.atan2, math.hypot, math.sin, math.acos
        # centre de l'iris à l'écran (pour les reflets) : direction du regard
        gx, gyv = sy * cp, -sp
        icx, icy = cx + Rb * gx, cy + Rb * gyv
        rp = pf * self.Ri
        h1x, h1y, h1r = icx - 0.42 * rp, icy - 0.44 * rp, max(0.24 * rp, 1.2 * cw)
        h2x, h2y, h2r = icx + 0.56 * rp, icy + 0.34 * rp, max(0.14 * rp, 0.9 * cw)
        k = max(ouv, 0.0) / 0.88                    # 1 = ouvert normalement
        lev = pitch * 0.22 * Ho                     # la paupière haute suit le regard
        fente = R0 + 1 + G["W"] * NP
        inv_pi2 = 1.0 / 6.283185307
        n_r1, n_a = NR - 1, NA
        inv_1pf = 1.0 / (1.0 - pf)
        inv_ch = 1.0 / ch
        rmin = max(int((cy - Ho * max(k, 1.0) - lev) / ch) - 2, 0)
        rmax = min(int((cy + Ho * max(k, 1.0)) / ch) + 3, rows)
        cmin = max(int((cx - Wo) / cw) - 1, 0)
        cmax = min(int((cx + Wo) / cw) + 2, cols)
        haut, bas = [None] * cols, [None] * cols
        for c in range(cmin, cmax):
            nx = ((c + 0.5) * cw - cx) / Wo
            b = 1.0 - nx * nx
            if b <= 0.0:
                continue
            tilt = 0.12 * nx * Ho                    # coin interne un peu plus bas
            haut[c] = cy - Ho * k * b ** 0.62 - tilt - lev * b
            bas[c] = cy + Ho * k * 0.95 * b ** 0.85 - tilt * 0.6
        colonnes = [c for c in range(cmin, cmax) if haut[c] is not None]
        for r in range(rmin, rmax):
            Y, uy, uyf, UX, NZ, SB, SN, RG, CR, CPk, CB, I2, I1, I0, BORD, HL, HS, ROSE = P[r]
            grow = g[r]
            spuy, cpuy = sp * uy, cp * uy
            for c in colonnes:
                yu = haut[c]
                yl = bas[c]
                du = (Y - yu) * inv_ch               # en cases, > 0 sous la paupière haute
                dl = (yl - Y) * inv_ch
                ded = du if du < dl else dl
                if yl - yu < ch * 0.5:               # fermé ici : la fente (cils)
                    if abs(Y - (yu + yl) * 0.5) < ch * 0.8:
                        grow[c] = fente
                    continue
                if ded < -0.5:
                    if ded > -1.6 or (du < 0 and ded > -2.8):
                        grow[c] = 0                  # contour noir : bord des paupières, cils
                    continue
                if ded < 0.5:                        # le bord humide des paupières
                    grow[c] = BORD[c]
                    continue
                ux = UX[c]
                nz = NZ[c]
                # repère de l'œil (rotation inverse yaw / pitch)
                cz = sy * ux + cyw * nz
                lz = cp * cz - spuy
                lx = cyw * ux - sy * nz
                ly = cpuy + sp * cz
                v = (du - 0.3) / 2.8
                ombre = 0.45 + 0.55 * (0.0 if v < 0.0 else 1.0 if v > 1.0 else v)
                if dl < 1.2:
                    ombre *= 0.8
                rr = hyp(lx, ly) * inv_sa if lz > 0.0 else 9.0
                if rr < 1.0:                         # ---- iris / pupille
                    if rr < pf:
                        code = 0
                        X = pX[c]
                        hs = HS[c]
                        d = hyp(X - h1x, Y - h1y) / h1r  # reflets de la cornée (tramés)
                        if d < 1.0 and (1.0 - d) > hs:
                            code = HL[c] + min(5, int((0.45 + 0.55 * (1.0 - d)) * 6))
                        else:
                            d = hyp(X - h2x, Y - h2y) / h2r
                            if d < 1.0 and (1.0 - d) > hs:
                                code = HL[c] + min(5, int((0.45 + 0.55 * (1.0 - d)) * 6))
                        grow[c] = code
                        continue
                    t = (rr - pf) * inv_1pf
                    ri = int(t * n_r1)
                    ai = int((atan2(ly, lx) * inv_pi2 + 0.5) * n_a) % n_a
                    L = tex_l[ri][ai] * ombre * uyf
                    if t < 0.05:
                        L *= 0.45 + 0.55 * t / 0.05   # ombre au bord de la pupille
                    if L < 0.10:
                        grow[c] = 0
                        continue
                    gen = tex_g[ri][ai]
                    if gen == 2:
                        n = 1 + int(L * 6.6)
                        grow[c] = I2[c] + (n if n < 7 else 7)
                    elif gen == 1:
                        n = int(L * 3)
                        grow[c] = I1[c] + (n if n < 2 else 2)
                    else:
                        n = int(L * 6)
                        grow[c] = I0[c] + (n if n < 5 else 5)
                    continue
                if rr < 1.085:                       # ---- limbe : l'anneau noir autour de l'iris
                    grow[c] = 0
                    continue
                # ---- blanc de l'œil (sphère éclairée, tramé blanc / rose / rouge)
                s = SB[c] * ombre + SN[c]
                if rr < 1.20:
                    s *= 0.70 + 0.30 * (rr - 1.085) / 0.115
                if s < 0.12:
                    grow[c] = 0
                    continue
                rouge = RG[c]
                if rouge <= 0.62:                    # petites veines (seulement si ça change qqch)
                    phi = atan2(ly, lx)
                    ang = acos(lz if lz < 1.0 else 1.0)
                    v = sin(23.0 * phi + 4.0 * sin(3.0 * phi) + 7.0 * ang)
                    if -0.08 < v < 0.08 and sin(5.0 * phi + 3.0 * ang) > 0.1:
                        rouge += 0.6
                if rouge > 0.62:
                    n = 1 + int(s * 6)
                    grow[c] = CR[c] + (n if n < 7 else 7)
                elif rouge > 0.36 or ROSE[c]:
                    n = int(s * 3)
                    grow[c] = CPk[c] + (n if n < 2 else 2)
                else:
                    n = int(s * 6.2)
                    grow[c] = CB[c] + (n if n < 5 else 5)
        return g


# ---------------------------------------------------------------- la fenêtre
class Fenetre:
    def __init__(self, marque="fsociety", slogan="hello, friend.", texte_entree="entrer dans fsociety",
                 couleur=(235, 20, 45), hud=True, plein_ecran=True, taille=None):
        if os.name == "nt":
            try:                                     # texte net sur les écrans à 125 % / 150 %
                import ctypes
                ctypes.windll.shcore.SetProcessDpiAwareness(1)
            except Exception:
                pass
        self.root = root = tk.Tk()
        root.title(f"{marque} — œil")
        root.configure(bg="#000000")
        if plein_ecran:
            root.attributes("-fullscreen", True)
            W, H = root.winfo_screenwidth(), root.winfo_screenheight()
        else:
            W, H = taille or (1280, 720)
            root.geometry(f"{W}x{H}+0+0")
        self.W, self.H = W, H
        self.cv = tk.Canvas(root, width=W, height=H, bg="#000000", highlightthickness=0, bd=0)
        self.cv.pack(fill="both", expand=True)
        # police : la plus grande dont la largeur tient dans W / 168
        fam = "Courier"
        dispo = set(tkfont.families(root))
        for f in POLICES:
            if f in dispo:
                fam = f
                break
        cw_cible = W / COLS_CIBLE
        px = 40
        while px > 6:
            fo = tkfont.Font(root=root, family=fam, size=-px, weight="bold")
            if fo.measure("W") <= cw_cible:
                break
            px -= 1
        self.police = fo
        cw = max(fo.measure("W"), 4)
        ch = cw * RAPPORT_CASE
        self.cols = max(min(int(W // cw), 240), 40)
        self.rows = max(int(H // ch), 20)
        self.cw, self.ch = cw, ch
        self.x0 = (W - self.cols * cw) // 2
        self.y0 = (H - self.rows * ch) / 2 - fo.metrics("ascent") * 0.10
        self.oeil = Oeil(self.cols, self.rows, cw, ch, couleur)
        NP = self.oeil.NP
        self.NP = NP
        self.hex = ["#%02x%02x%02x" % c for c in self.oeil.pal]
        # tables de découpe : code → glyphe (si c'est la bonne couleur) ou espace
        base_cp = 0xE000
        self.CH = [chr(base_cp + i) for i in range(len(GLYPHES) * NP)]
        self.TT = []
        for p in range(NP):
            t = {}
            for gi, gch in enumerate(GLYPHES):
                for q in range(NP):
                    t[base_cp + gi * NP + q] = gch if q == p else " "
            self.TT.append(t)
        tc = self.cv.tk.call
        self._tc = tc
        self._cvw = self.cv._w
        self.items = [[self.cv.create_text(self.x0, self.y0 + r * ch, anchor="nw", text="", fill=self.hex[p],
                                           font=fo) for p in range(NP)] for r in range(self.rows)]
        self.prec = [[""] * NP for _ in range(self.rows)]
        # dessin rapide : on ne retouche que les lignes qui ont changé, et dans une ligne,
        # seulement les couleurs présentes (avant ou maintenant)
        self.PAL = [-1 if i < NP else i % NP for i in range(len(GLYPHES) * NP)]   # espace → aucune
        self.lignes_av = [None] * self.rows
        self.marges = [[0] * NP for _ in range(self.rows)]     # espaces de tête retirés (en cases)
        self.pals_av = [set() for _ in range(self.rows)]
        # textes du bas (slogan, invite, suivi)
        tpx = max(int(H * 0.022), 12)
        self.f_txt = tkfont.Font(root=root, family=fam, size=-tpx, weight="bold")
        self.f_hud = tkfont.Font(root=root, family=fam, size=-max(int(tpx * 0.72), 10))
        acc_hex = "#%02x%02x%02x" % tuple(int(v) for v in couleur)
        self.t_slogan = self.cv.create_text(W // 2, int(H * 0.915), text="", fill="#f2f2f2", font=self.f_txt)
        self.t_inv1 = self.cv.create_text(W // 2 - tpx * 5, int(H * 0.955), text="", fill="#f2f2f2",
                                          font=self.f_txt, anchor="e")
        self.t_inv2 = self.cv.create_text(W // 2 - tpx * 5 + tpx // 2, int(H * 0.955), text="", fill="#8a8a8a",
                                          font=self.f_txt, anchor="w")
        self.t_inv3 = self.cv.create_text(W // 2 + tpx * 9, int(H * 0.955), text="", fill=acc_hex,
                                          font=self.f_txt, anchor="w")
        self.t_hud = self.cv.create_text(int(W * 0.012), int(H * 0.988), text="", fill="#6c6c6c",
                                         font=self.f_hud, anchor="sw")
        self.slogan, self.texte_entree, self.hud = slogan, texte_entree, hud
        self.resultat = None
        self.t0 = time.time()
        self.yaw = self.pitch = 0.0
        self.t_prec = 0.0
        self.textes = {}                            # dernier texte posé sur chaque élément
        self.t_hud_maj = -1.0
        self.prochaine = None                       # heure prévue de la prochaine image
        self.pupille = 1.0
        self.ouv = 0.02
        self.pointeur_av = None
        self.t_bouge = -100.0
        self.sac = (0.0, 0.0)
        self.t_sac = 0.0
        self.prochain_clin = 4.5 + random.uniform(0, 2)
        self.prochain_gl = 3.2
        self.gl_fin = 0.0
        self.gl_fort = False
        self.sortie = None                          # t de début de la plongée (ENTRÉE)
        self.pluie = [(-random.uniform(0.0, 0.9), random.uniform(38, 70)) for _ in range(self.cols)]
        root.bind("<Return>", lambda e: self._entrer())
        root.bind("<KP_Enter>", lambda e: self._entrer())
        root.bind("<Double-Button-1>", lambda e: self._entrer())
        root.bind("<Escape>", lambda e: self._fin("esc"))
        root.protocol("WM_DELETE_WINDOW", lambda: self._fin("esc"))
        root.after(30, self._au_premier_plan)

    # ------------------------------------------------------------------
    def _au_premier_plan(self):
        try:
            self.root.lift()
            self.root.attributes("-topmost", True)
            self.root.focus_force()
            self.root.after(400, lambda: self.root.attributes("-topmost", False))
        except Exception:
            pass

    def _entrer(self):
        if self.sortie is None and self.resultat is None:
            self.sortie = time.time() - self.t0

    def _fin(self, r):
        if self.resultat is None:
            self.resultat = r
            try:
                self.root.after(10, self.root.destroy)
            except Exception:
                pass

    def pointeur(self):
        """Position du curseur sur l'écran (même hors de la fenêtre)."""
        return self.root.winfo_pointerxy()

    # ------------------------------------------------------------------
    def _etat(self, t):
        """Regard, pupille, paupières, parasites à l'instant t."""
        px, py = self.pointeur()
        rx, ry = self.root.winfo_rootx(), self.root.winfo_rooty()
        mx = px - rx - self.x0 - self.oeil.cx
        my = py - ry - self.y0 - self.oeil.cy
        if self.pointeur_av is not None and (px, py) != self.pointeur_av:
            self.t_bouge = t
        self.pointeur_av = (px, py)
        D = self.W * 1.55                            # distance de l'œil à l'écran (virtuelle)
        suit = t - self.t_bouge < 6.0
        if suit:
            cy_ = max(-0.21, min(0.21, math.atan2(mx, D) * 1.10))
            cp_ = max(-0.15, min(0.15, math.atan2(-my, D) * 1.10))
        else:                                        # micro-saccades quand la souris dort
            if t > self.t_sac:
                self.sac = (random.uniform(-0.06, 0.06), random.uniform(-0.04, 0.04)) \
                    if random.random() > 0.35 else (0.0, 0.0)
                self.t_sac = t + random.uniform(0.8, 2.6)
            cy_, cp_ = self.sac
        # lissage indépendant du nombre d'images par seconde (même vitesse à 30 ou 60 ips)
        dt = min(max(t - self.t_prec, 0.0), 0.1)
        self.t_prec = t
        a = 1.0 - 0.65 ** (dt * 30.0)
        self.yaw += (cy_ - self.yaw) * a
        self.pitch += (cp_ - self.pitch) * a
        # menace : le curseur s'approche de la pupille → elle se rétracte
        o = self.oeil
        icx = o.cx + o.Rb * math.sin(self.yaw) * math.cos(self.pitch)
        icy = o.cy - o.Rb * math.sin(self.pitch)
        d = math.hypot(px - rx - self.x0 - icx, py - ry - self.y0 - icy) / o.Ri
        menace = max(0.0, min(1.0, 1.25 - d)) if suit else 0.0
        hippus = 0.035 * math.sin(t * 1.7) + 0.02 * math.sin(t * 4.3)
        cible_p = 1.0 - 0.62 * menace + hippus
        # ouverture : s'ouvre au début, clignements de temps en temps
        if t < 1.7:
            ouv = 0.02
        elif t < 2.6:
            u = (t - 1.7) / 0.9
            ouv = 0.02 + 0.86 * (u if u < 0.45 else 0.45 - (u - 0.45) * 0.6 if u < 0.6 else
                                 0.36 + (u - 0.6) / 0.4 * 0.64)
        else:
            ouv = 0.88
        if 2.9 < t < 3.9:                            # le frisson : pupille minuscule + déchirure
            u = (t - 2.9) / 1.0
            cible_p = min(cible_p, 0.30 + 0.70 * abs(u - 0.4) / 0.6 if u > 0.4 else 1.0 - u / 0.4 * 0.7)
            ouv = min(0.98, ouv * 1.1)
            if 0.15 < u < 0.6:
                self.gl_fin = max(self.gl_fin, t + 0.08); self.gl_fort = u < 0.35
        if t > self.prochain_clin:
            u = (t - self.prochain_clin) / 0.28
            if u < 1.0:
                ouv = ouv * abs(1.0 - 2.0 * u) ** 0.8
            else:
                self.prochain_clin = t + random.uniform(3.0, 7.0)
        self.pupille += (cible_p - self.pupille) * (1.0 - 0.70 ** (dt * 30.0))
        if t > self.prochain_gl:                     # parasites (plus souvent si menace)
            self.gl_fin = t + random.uniform(0.10, 0.22)
            self.gl_fort = random.random() < 0.3
            self.prochain_gl = t + random.uniform(2.0, 5.5) * (1.0 - 0.6 * menace)
        etat = "[CLOSE]" if menace > 0.55 else "[TRACKING]" if suit else "[UNKNOWN]"
        return ouv, menace, etat, (px - rx, py - ry)

    # ------------------------------------------------------------------
    def _parasites(self, g, fort):
        o = self.oeil
        NP, cols = self.NP, self.cols
        cyan = G["$"] * NP + o.base["C"]
        r0 = max(int((o.cy - o.Ho) / o.ch) - 2, 0)
        r1 = min(int((o.cy + o.Ho) / o.ch) + 3, self.rows)
        clair = self._clair
        for _ in range(random.randint(5, 10) if fort else random.randint(2, 4)):
            ya = random.randint(r0, r1 - 1)
            h = random.randint(1, 6 if fort else 3)
            d = random.choice((1, 2, 2, 3, 4))
            dec = random.choice((-1, 1)) * random.randint(0, int(cols * (0.10 if fort else 0.04)) + 1)
            for r in range(ya, min(ya + h, self.rows)):
                src = g[r]
                if dec:
                    src = src[-dec:] + src[:-dec]
                new = src[:]
                for c in range(cols):
                    if not clair[src[c]]:
                        if c >= d and clair[src[c - d]]:
                            new[c] = (src[c - d] // NP) * NP + o.base["C"]
                        elif c + d < cols and clair[src[c + d]]:
                            new[c] = (src[c + d] // NP) * NP + o.base["X"]
                g[r] = new
        for _ in range(random.randint(1, 4 if fort else 2)):    # traits qui balaient
            r = random.randint(r0, r1 - 1)
            xa = random.randint(int(cols * 0.1), int(cols * 0.7))
            lon = random.randint(8, int(cols * 0.45))
            coul = o.base["B"] + 5 if random.random() < 0.5 else o.base["X"]
            row = g[r] = g[r][:]
            for c in range(xa, min(xa + lon, cols)):
                row[c] = G["-" if random.random() < 0.72 else "$"] * NP + coul
        if fort:
            row = g[random.randint(r0, r1 - 1)]
            for c in range(0, cols, 3):
                if random.random() < 0.3:
                    row[c] = cyan

    def _pluie(self, g, t):
        """Ouverture : des gouttes tombent et DÉVOILENT l'image (sinon noir)."""
        o = self.oeil
        NP, rows = self.NP, self.rows
        tete = G["$"] * NP + o.base["B"] + 5
        for c in range(self.cols):
            t0, v = self.pluie[c]
            y = (t - 0.15 - t0 * 1.0) * v           # position de la tête (en cases)
            if y >= rows + 8:
                continue
            yi = int(y)
            for r in range(max(yi + 1, 0), rows):
                g[r][c] = 0                          # pas encore dévoilé
            for k in range(0, 7):
                r = yi - k
                if 0 <= r < rows:
                    ch_ = G[PLUIE_CARS[(r * 7 + c * 13 + int(t * 20)) % len(PLUIE_CARS)]]
                    g[r][c] = tete if k == 0 else ch_ * NP + o.base["R"] + max(1, 7 - k)

    def _sortie(self, g, u):
        """ENTRÉE : la pupille avale l'écran (disque noir qui grandit)."""
        o = self.oeil
        rad = (u ** 1.6) * math.hypot(self.W, self.H)
        icx = o.cx + o.Rb * math.sin(self.yaw) * math.cos(self.pitch)
        icy = o.cy - o.Rb * math.sin(self.pitch)
        for r in range(self.rows):
            Y = (r + 0.5) * o.ch
            dy = Y - icy
            if abs(dy) >= rad:
                continue
            demi = math.sqrt(rad * rad - dy * dy)
            c0 = max(int((icx - demi) / o.cw), 0)
            c1 = min(int((icx + demi) / o.cw) + 1, self.cols)
            row = g[r] = g[r][:]
            for c in range(c0, c1):
                row[c] = 0

    def _dessiner(self, g):
        tc, cvw, CH, TT, items, prec = self._tc, self._cvw, self.CH, self.TT, self.items, self.prec
        pal_de, av, pals_av, marges = self.PAL.__getitem__, self.lignes_av, self.pals_av, self.marges
        car = CH.__getitem__
        x0, cw, y0, chh = self.x0, self.cw, self.y0, self.ch
        for r in range(self.rows):
            row = g[r]
            if row is av[r] or row == av[r]:        # ligne identique : rien à refaire
                continue
            av[r] = row
            pals = set(map(pal_de, row))
            pals.discard(-1)
            ligne = "".join(map(car, row))
            pr = prec[r]
            it = items[r]
            mg = marges[r]
            for p in pals | pals_av[r]:
                s = ligne.translate(TT[p]).rstrip() if p in pals else ""
                if s != pr[p]:
                    pr[p] = s
                    t = s.lstrip()                   # moins de caractères à dessiner pour Tk
                    n = len(s) - len(t)
                    if n != mg[p] and t:
                        mg[p] = n
                        tc(cvw, "coords", it[p], x0 + n * cw, y0 + r * chh)
                    tc(cvw, "itemconfigure", it[p], "-text", t)
            pals_av[r] = pals

    def _image(self):
        if self.resultat is not None:
            return
        t = time.time() - self.t0
        ouv, menace, etat, (mx, my) = self._etat(t)
        pup = self.pupille
        if self.sortie is not None:
            u = min((t - self.sortie) / 0.75, 1.0)
            pup = self.pupille + (2.2 - self.pupille) * u
            ouv = 0.88
        g = self.oeil.rendu(self.yaw, self.pitch, pup, ouv)
        if t < 1.8 or t < self.gl_fin or self.sortie is not None:
            g = [row[:] for row in g]
        if t < 1.8:
            self._pluie(g, t)
        if t < self.gl_fin and t > 1.8:
            self._parasites(g, self.gl_fort)
        if self.sortie is not None:
            u = min((t - self.sortie) / 0.75, 1.0)
            if u > 0.25:
                self._sortie(g, (u - 0.25) / 0.75)
            if u >= 1.0:
                self._dessiner(g)
                self._fin("enter")
                return
        self._dessiner(g)
        if t > 2.6 and self.sortie is None:
            self._texte(self.t_slogan, self.slogan)
            allume = int(t * 1.6) % 2 == 0
            self._texte(self.t_inv1, "[ENTRÉE]", "#f2f2f2" if allume else "#6a6a6a")
            self._texte(self.t_inv2, self.texte_entree)
            self._texte(self.t_inv3, "[ÉCHAP]  quitter")
            if self.hud and t - self.t_hud_maj >= 0.1:   # le suivi : 10 fois par seconde suffit
                self.t_hud_maj = t
                self._texte(self.t_hud, f"[TRACK] x={max(mx, 0):04d} y={max(my, 0):04d} | "
                            f"yaw={self.yaw:+.2f} pitch={self.pitch:+.2f} | pupil={pup:.2f} {etat}")
        else:
            for it in (self.t_slogan, self.t_inv1, self.t_inv2, self.t_inv3, self.t_hud):
                self._texte(it, "")
        # cadence fixe : la prochaine image part à l'heure prévue (pas de dérive)
        maintenant = time.time()
        pas = 1.0 / IPS
        if self.prochaine is None or maintenant - self.prochaine > pas:
            self.prochaine = maintenant              # en retard : on repart d'ici
        self.prochaine += pas
        self.root.after(max(int((self.prochaine - maintenant) * 1000), 1), self._image)

    def _texte(self, item, texte, couleur=None):
        """Change un texte SEULEMENT s'il a changé (sinon Tk redessine pour rien)."""
        cle = (texte, couleur)
        if self.textes.get(item) != cle:
            self.textes[item] = cle
            if couleur:
                self.cv.itemconfigure(item, text=texte, fill=couleur)
            else:
                self.cv.itemconfigure(item, text=texte)

    @property
    def _clair(self):
        c = getattr(self, "_clair_tab", None)
        if c is None:
            NP = self.NP
            lum = [(0.30 * p[0] + 0.59 * p[1] + 0.11 * p[2]) / 255 for p in self.oeil.pal]
            c = [gi != 0 and lum[q] > 0.40 for gi in range(len(GLYPHES)) for q in range(NP)]
            self._clair_tab = c
        return c

    def lancer(self):
        horloge_fine = _horloge_fine(True)          # Windows : minuterie à 1 ms (sinon ~15 ms)
        try:
            self.root.after(20, self._image)
            self.root.mainloop()
        finally:
            if horloge_fine:
                _horloge_fine(False)
        return self.resultat or "esc"


def _horloge_fine(oui):
    """Sous Windows, la minuterie système avance par pas de ~15,6 ms : « attendre 4 ms »
    attend en fait 15 ms et l'animation plafonne vers 30 images/s. timeBeginPeriod(1) la
    règle à 1 ms le temps de l'animation (ce que font les jeux), timeEndPeriod la remet."""
    if os.name != "nt":
        return False
    try:
        import ctypes
        f = ctypes.windll.winmm.timeBeginPeriod if oui else ctypes.windll.winmm.timeEndPeriod
        return f(1) == 0
    except Exception:
        return False


def lancer(**k):
    """Ouvre la fenêtre de l'œil ; renvoie "enter" ou "esc" (ou lève une exception)."""
    if not disponible():
        raise RuntimeError("pas d'écran graphique / tkinter")
    return Fenetre(**k).lancer()


if __name__ == "__main__":
    plein = "--fenetre" not in sys.argv
    print(lancer(plein_ecran=plein))
