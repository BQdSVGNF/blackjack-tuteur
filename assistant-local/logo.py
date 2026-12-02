"""Le logo fsociety en DEMI-BLOCS « ▀ » (2 pixels par cellule) : lettres bulles
blanches, « f » et coulures de sang dans la couleur du thème, ombre portée.

La forme vient de logo_fsociety.bin (carte en niveaux de gris générée par
fsociety/dev/mklogo_hub.py) : les bords sont lissés (anti-crénelage), donc les
lettres restent nettes à toutes les tailles.
"""
import os
import random
import struct
import zlib

_ICI = os.path.dirname(os.path.abspath(__file__))
_CARTE = None                      # (largeur, hauteur, plan_lettres, plan_f)
_CACHE = {}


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


def _mix(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def _dims(tc):
    w, h, _, _ = _carte()
    ls = max(round(tc * h / w), 4)               # hauteur des lettres (sous-pixels)
    ds = round(ls * 0.34)                        # place des coulures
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


def pixels(tc, accent, sombre, graine=7):
    """Grille de sous-pixels (lignes × tc) : (r,g,b) ou None (fond)."""
    cle = (tc, accent, sombre, graine)
    if cle in _CACHE:
        return _CACHE[cle]
    w, h, pa, pf = _carte()
    ls, ds, _ = _dims(tc)
    A = _reduire(pa, w, h, tc, ls)
    F = _reduire(pf, w, h, tc, ls)
    H = ls + ds
    g = [[None] * tc for _ in range(H)]
    rnd = random.Random(graine)
    blanc_h, blanc_b = (255, 255, 255), (198, 200, 208)
    acc_h = _mix(accent, (255, 255, 255), 0.10)   # « f » : couleur pleine, léger volume
    acc_b = _mix(accent, (0, 0, 0), 0.30)
    sombre = tuple(int(v) for v in _mix(sombre, (0, 0, 0), 0.45))   # ombre discrète

    # 1) ombre portée (décalée d'1 colonne / 1 sous-pixel) : le relief
    for y in range(ls):
        for x in range(tc):
            a = A[y][x]
            if a > 0.25 and y + 1 < H and x + 1 < tc:
                g[y + 1][x + 1] = sombre

    # 2) coulures : par grappes de 1-2 colonnes, sous le bas des lettres
    bas = [-1] * tc
    for x in range(tc):
        for y in range(ls - 1, -1, -1):
            if A[y][x] >= 0.5:
                bas[x] = y
                break
    coulure = [0] * tc                            # longueur (sous-pixels) par colonne
    x = 0
    while x < tc:
        larg = rnd.choice((1, 1, 2))
        actif = rnd.random() < 0.42
        lg = int(round(ds * rnd.random() ** 1.3)) if actif else 0
        for k in range(larg):
            if x + k < tc and bas[x + k] >= 0:
                coulure[x + k] = max(0, min(ds + ls - 1 - bas[x + k], lg + rnd.randint(-1, 0)))
        x += larg

    # 3) lettres : blanc brillant (dégradé + reflet), « f » couleur du thème ;
    #    au-dessus d'une coulure, le bas de la lettre « fond » dans le sang
    for y in range(ls):
        v = y / max(ls - 1, 1)
        for x in range(tc):
            a = A[y][x]
            if a <= 0.03:
                continue
            est_f = F[y][x] >= 0.5 * a
            if est_f:
                c = _mix(acc_h, acc_b, v)
            else:
                c = _mix(blanc_h, blanc_b, v)
                if v < 0.30:                       # reflet en haut des lettres
                    c = _mix(c, (255, 255, 255), 0.5)
            if coulure[x] >= 2 and bas[x] >= 0 and not est_f:
                fonte = max(2, (bas[x] + 1) // 5)  # le bas de la lettre se teinte un peu
                t = (y - (bas[x] - fonte)) / fonte
                if t > 0:
                    c = _mix(c, accent, min(t, 1.0) * 0.8)
            fond = g[y][x]
            if a < 0.98:                           # bord lissé : mélange avec ce qui est dessous
                dessous = fond if fond is not None else (0, 0, 0)
                c = _mix(dessous, c, a)
            g[y][x] = (int(c[0]), int(c[1]), int(c[2]))

    # 4) les gouttes : sang qui s'assombrit en descendant, goutte arrondie au bout
    for x in range(tc):
        L = coulure[x]
        if not L or bas[x] < 0:
            continue
        for k in range(1, L + 1):
            y = bas[x] + k
            if y >= H:
                break
            t = k / L
            c = _mix(accent, _mix(accent, (0, 0, 0), 0.55), t)
            if k == L:                             # bout de la goutte : plus clair (brillant)
                c = _mix(accent, (255, 255, 255), 0.25)
            g[y][x] = (int(c[0]), int(c[1]), int(c[2]))
        y = bas[x] + L
        if L >= 3 and y < H:                       # goutte un peu plus large au bout
            for xx in (x - 1, x + 1):
                if 0 <= xx < tc and coulure[xx] < L and (g[y][xx] is None or g[y][xx] == sombre):
                    g[y][xx] = tuple(int(v) for v in _mix(accent, (0, 0, 0), 0.45))
        if L >= 4 and rnd.random() < 0.4:          # petit reflet sur la coulure
            yy = bas[x] + 1 + L // 3
            if yy < H:
                g[yy][x] = tuple(int(v) for v in _mix(accent, (255, 255, 255), 0.55))
    _CACHE[cle] = g
    return g


def lignes(tc, accent, sombre, fond, graine=7):
    """Le logo en lignes de texte ANSI (demi-blocs), chacune large de tc colonnes."""
    g = pixels(tc, accent, sombre, graine)
    fg = lambda c: f"\x1b[38;2;{c[0]};{c[1]};{c[2]}m"
    bg = lambda c: f"\x1b[48;2;{c[0]};{c[1]};{c[2]}m"
    out = []
    for r in range(0, len(g), 2):
        haut, bas = g[r], g[r + 1] if r + 1 < len(g) else [None] * tc
        buf, cf, cb = [], None, None
        for x in range(tc):
            ct, cbs = haut[x], bas[x]
            if ct is None and cbs is None:
                if cb != fond:
                    buf.append(bg(fond)); cb = fond
                buf.append(" ")
                continue
            ct = ct or fond
            cbs = cbs or fond
            if ct != cf:
                buf.append(fg(ct)); cf = ct
            if cbs != cb:
                buf.append(bg(cbs)); cb = cbs
            buf.append("▀")
        out.append("".join(buf) + "\x1b[0m")
    return out
