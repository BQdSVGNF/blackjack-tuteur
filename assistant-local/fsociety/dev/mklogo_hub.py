"""Génère assistant-local/logo_fsociety.bin : le logo « fsociety » en lettres bulles
(Inter Black + flou + seuil, comme mask.txt), mais en NIVEAUX DE GRIS (bords lissés)
pour le rendu en demi-blocs du menu Python.

Format : b'FSL1' + largeur (u16) + hauteur (u16) + zlib( plan « toutes les lettres »
+ plan « f seul » ), 1 octet (0-255) par pixel, pixels carrés.
Usage : python3 mklogo_hub.py [espacement=12] [flou=6] [largeur=640]"""
import os, struct, sys, zlib
from PIL import Image, ImageDraw, ImageFont, ImageFilter
FONT = '/usr/share/fonts/opentype/inter/Inter-Black.otf'
track = int(sys.argv[1]) if len(sys.argv) > 1 else 12
blur = float(sys.argv[2]) if len(sys.argv) > 2 else 6
larg = int(sys.argv[3]) if len(sys.argv) > 3 else 640
f = ImageFont.truetype(FONT, 420)
W, H = 2600, 700
tout = Image.new('L', (W, H), 0); seul_f = Image.new('L', (W, H), 0)
x = 60
for i, ch in enumerate('fsociety'):
    for lay in ([tout, seul_f] if i == 0 else [tout]):
        ImageDraw.Draw(lay).text((x, 80), ch, font=f, fill=255)
    x += f.getlength(ch) + track
bulle = lambda im: im.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: 255 if v > 40 else 0)
A, F = bulle(tout), bulle(seul_f)
bb = A.getbbox(); A, F = A.crop(bb), F.crop(bb)
haut = max(1, round(A.height * larg / A.width))
A = A.resize((larg, haut), Image.BOX); F = F.resize((larg, haut), Image.BOX)
sortie = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'logo_fsociety.bin')
with open(sortie, 'wb') as fh:
    fh.write(b'FSL1' + struct.pack('<HH', larg, haut) + zlib.compress(A.tobytes() + F.tobytes(), 9))
print(larg, haut, os.path.getsize(sortie), 'octets')
