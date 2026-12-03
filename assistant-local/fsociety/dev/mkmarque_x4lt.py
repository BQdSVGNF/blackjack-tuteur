"""Fabrique les fichiers de la marque X4LT à partir de x4lt_source.jpg (le pirate) :
  · pirate_x4lt.bin  : le portrait (niveaux de gris + plan rouge de l'œil), format PIR1
  · logo_x4lt.bin    : « X4LT » en lettres bulles (même format FSL1 que logo_fsociety.bin)
  · mask_x4lt.txt    : le masque du logo pour X4LT.ps1 (# = blanc, f = rouge)
  · x4lt.ico         : l'icône (le pirate)
Usage : python3 mkmarque_x4lt.py"""
import os, struct, zlib
from PIL import Image, ImageDraw, ImageFont, ImageFilter
ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.normpath(os.path.join(ICI, "..", ".."))
FONT = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
src = Image.open(os.path.join(ICI, "x4lt_source.jpg")).convert("RGB")
# ---- 1) le pirate
c = src.crop((235, 20, 860, 612))
W = 360
c = c.resize((W, round(c.height * W / c.width)), Image.LANCZOS)
px = c.load()
gris = Image.new("L", c.size); rouge = Image.new("L", c.size)
g, r = gris.load(), rouge.load()
for y in range(c.height):
    for x in range(c.width):
        R, Gv, B = px[x, y]
        rr = max(0, R - max(Gv, B))
        r[x, y] = min(255, rr * 2)
        g[x, y] = min(255, int(0.30 * R + 0.59 * Gv + 0.11 * B)) if rr < 40 else 0
with open(os.path.join(RACINE, "pirate_x4lt.bin"), "wb") as f:
    f.write(b"PIR1" + struct.pack("<HH", c.width, c.height) + zlib.compress(gris.tobytes() + rouge.tobytes(), 9))
print("pirate", c.size)
# ---- 2) logo bulles « X4LT » (X en rouge)
fo = ImageFont.truetype(FONT, 420)
def lettres(track, blur):
    tout = Image.new("L", (2000, 700), 0); seul = Image.new("L", (2000, 700), 0)
    x = 60
    for i, ch in enumerate("X4LT"):
        for lay in ([tout, seul] if i == 0 else [tout]):
            ImageDraw.Draw(lay).text((x, 80), ch, font=fo, fill=255)
        x += fo.getlength(ch) + track
    bulle = lambda im: im.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: 255 if v > 40 else 0)
    A, F = bulle(tout), bulle(seul)
    bb = A.getbbox()
    return A.crop(bb), F.crop(bb)
A, F = lettres(12, 6)
larg = 640 * 4 // 8 + 120                       # 4 lettres : moins large que « fsociety »
haut = max(1, round(A.height * larg / A.width))
A2, F2 = A.resize((larg, haut), Image.BOX), F.resize((larg, haut), Image.BOX)
with open(os.path.join(RACINE, "logo_x4lt.bin"), "wb") as f:
    f.write(b"FSL1" + struct.pack("<HH", larg, haut) + zlib.compress(A2.tobytes() + F2.tobytes(), 9))
print("logo", larg, haut)
# ---- 3) masque pour le .ps1 (même méthode que mkmask.py)
A, F = lettres(-10, 14)
cols = 200
cw = A.width / cols; chh = cw * 2
rows = int(round(A.height / chh))
Ad, Fd = A.load(), F.load()
out = []
for rr_ in range(rows):
    line = ""
    for cc in range(cols):
        x0, x1 = int(cc * cw), max(int(cc * cw) + 1, int((cc + 1) * cw))
        y0, y1 = int(rr_ * chh), min(A.height, max(int(rr_ * chh) + 1, int((rr_ + 1) * chh)))
        n = tot = fn = 0
        for yy in range(y0, y1):
            for xx in range(x0, min(x1, A.width)):
                tot += 1
                n += 1 if Ad[xx, yy] else 0
                fn += 1 if Fd[xx, yy] else 0
        line += ("f" if fn * 2 >= n else "#") if tot and n / tot >= 0.5 else " "
    out.append(line)
open(os.path.join(ICI, "mask_x4lt.txt"), "w").write("\n".join(out))
print("masque", cols, rows)
# ---- 4) icône
ic = src.crop((235, 15, 860, 640)).resize((256, 256), Image.LANCZOS)
ic.save(os.path.join(ICI, "..", "x4lt.ico"), sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
print("icône ok")
