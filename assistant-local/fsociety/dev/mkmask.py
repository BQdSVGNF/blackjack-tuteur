from PIL import Image, ImageDraw, ImageFont, ImageFilter
import sys
FONT = '/usr/share/fonts/opentype/inter/Inter-Black.otf'
S = 420
f = ImageFont.truetype(FONT, S)
text = 'fsociety'
track = int(sys.argv[1]) if len(sys.argv) > 1 else -10
blur = float(sys.argv[2]) if len(sys.argv) > 2 else 14
W, H = 2600, 700
lay_all = Image.new('L', (W, H), 0); lay_f = Image.new('L', (W, H), 0)
x = 60
for i, ch in enumerate(text):
    for lay in ([lay_all, lay_f] if i == 0 else [lay_all]):
        ImageDraw.Draw(lay).text((x, 80), ch, font=f, fill=255)
    x += f.getlength(ch) + track
def bubble(im):
    im = im.filter(ImageFilter.GaussianBlur(blur))
    return im.point(lambda v: 255 if v > 40 else 0)
A = bubble(lay_all); Fm = bubble(lay_f)
bb = A.getbbox(); A = A.crop(bb); Fm = Fm.crop(bb)
A.save('mask_px.png')
cols = 320
cw = A.width / cols; chh = cw * 2
rows = int(round(A.height / chh))
out = []
Ad = A.load(); Fd = Fm.load()
import math
for r in range(rows):
    line = ''
    for c in range(cols):
        x0, x1 = int(c * cw), max(int(c * cw) + 1, int((c + 1) * cw))
        y0, y1 = int(r * chh), min(A.height, max(int(r * chh) + 1, int((r + 1) * chh)))
        n = tot = fn = 0
        for yy in range(y0, y1, 1):
            for xx in range(x0, min(x1, A.width)):
                tot += 1
                if Ad[xx, yy]: n += 1
                if Fd[xx, yy]: fn += 1
        if tot and n / tot >= 0.5: line += 'f' if fn * 2 >= n else '#'
        else: line += ' '
    out.append(line)
open('mask.txt', 'w').write('\n'.join(out))
print(cols, rows)
