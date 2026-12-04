"""Le pirate X4LT (le logo de la marque) en caractères BRAILLE : chaque caractère = 2 × 4
points, parfait pour un dessin au trait. Traits blancs, œil ROUGE qui luit et pulse.

La forme vient de pirate_x4lt.bin (fsociety/dev/mkmarque_x4lt.py, depuis la photo) :
b'PIR1' + largeur (u16) + hauteur (u16) + zlib( niveaux de gris + plan rouge ).
"""
import math
import os
import random
import struct
import zlib

import chemins

_ICI = os.path.dirname(os.path.abspath(__file__))
_IMG = None
_CACHE = {}
# bit de chaque point braille (colonne, ligne) dans U+2800
_BITS = {(0, 0): 0x01, (0, 1): 0x02, (0, 2): 0x04, (1, 0): 0x08, (1, 1): 0x10, (1, 2): 0x20,
         (0, 3): 0x40, (1, 3): 0x80}


def _image():
    global _IMG
    if _IMG is None:
        try:
            with open(chemins.ressource(_ICI, "pirate_x4lt.bin"), "rb") as f:
                brut = f.read()
            if brut[:4] != b"PIR1":
                raise ValueError
            w, h = struct.unpack("<HH", brut[4:8])
            px = zlib.decompress(brut[8:])
            _IMG = (w, h, px[:w * h], px[w * h:2 * w * h])
        except (OSError, ValueError, zlib.error, struct.error):
            _IMG = (0, 0, b"", b"")
    return _IMG


def disponible():
    return _image()[0] > 0


def taille(cols_max, lignes_max):
    """(colonnes, lignes) la plus grande qui tient (les points braille sont « carrés »
    dans une case 1 × 2 : 2 points de large, 4 de haut)."""
    w, h, _, _ = _image()
    if not w:
        return 0, 0
    cols = min(cols_max, int(lignes_max * 4 * w / h / 2))
    lignes = int(round(cols * 2 * h / w / 4))
    while lignes > lignes_max and cols > 4:
        cols -= 1
        lignes = int(round(cols * 2 * h / w / 4))
    return (cols, lignes) if cols >= 8 and lignes >= 4 else (0, 0)


def _grille(cols, lignes):
    """Pour chaque case : (motif braille, intensité du blanc 0-1, rouge 0-1)."""
    cle = (cols, lignes)
    if cle in _CACHE:
        return _CACHE[cle]
    w, h, gris, rouge = _image()
    pw, ph = cols * 2, lignes * 4
    sx, sy = w / pw, h / ph
    out = []
    for r in range(lignes):
        ligne = []
        for c in range(cols):
            bits = 0
            somme = rmax = 0.0
            n = 0
            for (dx, dy), b in _BITS.items():
                x0, y0 = int((c * 2 + dx) * sx), int((r * 4 + dy) * sy)
                x1, y1 = max(int((c * 2 + dx + 1) * sx), x0 + 1), max(int((r * 4 + dy + 1) * sy), y0 + 1)
                v = rv = 0
                k = 0
                for yy in range(y0, min(y1, h)):
                    base = yy * w
                    for xx in range(x0, min(x1, w)):
                        v = max(v, gris[base + xx])
                        rv = max(rv, rouge[base + xx])
                        k += 1
                if v > 70 or rv > 90:
                    bits |= b
                    somme += max(v, rv)
                    n += 1
                rmax = max(rmax, rv / 255)
            ligne.append((chr(0x2800 + bits) if bits else " ", (somme / n / 255) if n else 0.0, rmax))
        out.append(ligne)
    # centre de l'œil (pour la lueur)
    tot = sx_ = sy_ = 0.0
    for r, ligne in enumerate(out):
        for c, (_, _, rv) in enumerate(ligne):
            if rv > 0.5:
                tot += rv; sx_ += c * rv; sy_ += r * rv
    oeil = (sx_ / tot, sy_ / tot) if tot else None
    _CACHE[cle] = (out, oeil)
    return out, oeil


def cellules(cols, lignes, t=0.0, accent=(235, 30, 55), apparition=1.0, glitch=False):
    """Lignes de cellules (car, couleur ANSI, fond) pour la grille du menu.
    apparition < 1 : le dessin se « décode » de haut en bas."""
    from interface import _txt                       # couleurs mises en cache par l'interface
    out, oeil = _grille(cols, lignes)
    puls = 0.75 + 0.25 * math.sin(t * 3.1)
    res = []
    rnd = random.Random(int(t * 12))
    for r, ligne in enumerate(out):
        row = []
        seuil = apparition * (lignes + 6) - 6
        for c, (ch, lum, rv) in enumerate(ligne):
            if r > seuil + rnd.random() * 6:
                row.append((" ", None, None))
                continue
            d = math.hypot(c - oeil[0], (r - oeil[1]) * 2) if oeil else 99
            if rv > 0.35 and ch != " ":
                k = 0.55 + 0.45 * puls
                fg = _txt(int(255 * k), int(40 * k), int(50 * k))
            elif ch != " ":
                L = 0.35 + 0.65 * lum
                if d < 9:                            # le blanc près de l'œil rougeoie un peu
                    m = (1 - d / 9) * 0.6 * puls
                    fg = _txt(int(235 * L + (accent[0] - 235 * L) * m), int(235 * L * (1 - m)),
                              int(240 * L * (1 - m)))
                else:
                    fg = _txt(int(235 * L), int(235 * L), int(240 * L))
            elif d < 4.5 * puls:                     # la lueur autour de l'œil
                fg = _txt(*(int(v * 0.5) for v in accent))
                ch = "⠂" if (r + c) % 3 else "⠄"
            else:
                row.append((" ", None, None))
                continue
            if glitch and rnd.random() < 0.04:
                ch = chr(0x2800 + rnd.randint(1, 255))
            row.append((ch, fg, None))
        res.append(row)
    if oeil and 0.3 < (t % 4.0) < 0.55:              # éclat horizontal (comme la photo)
        r = int(round(oeil[1]))
        if 0 <= r < len(res):
            for c in range(max(0, int(oeil[0]) - 10), min(cols, int(oeil[0]) + 11)):
                if res[r][c][0] == " ":
                    res[r][c] = ("─", _txt(*(int(v * 0.7) for v in accent)), None)
    return res


def lignes_ansi(cols, lignes, accent=(235, 30, 55)):
    """Le pirate en lignes de texte ANSI (écrans fixes)."""
    reset = "\x1b[0m"
    out = []
    for row in cellules(cols, lignes, 0.0, accent):
        s, cour = "", None
        for ch, fg, _ in row:
            if fg and fg != cour:
                s += fg
                cour = fg
            s += ch
        out.append(s + reset)
    return out
