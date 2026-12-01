from PIL import Image, ImageDraw, ImageFont, ImageFilter
f = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-BlackItalic.otf', 300)
im = Image.new('L', (3600, 600), 0); d = ImageDraw.Draw(im)
d.text((40, 60), 'made by CLM', font=f, fill=255)
im = im.crop(im.getbbox())
cols = 240; cw = im.width / cols; ch = cw * 2; rows = round(im.height / ch)
px = im.load(); out = []
for r in range(rows):
    line = ''
    for c in range(cols):
        x0, x1 = int(c * cw), max(int(c * cw) + 1, int((c + 1) * cw)); y0, y1 = int(r * ch), min(im.height, int((r + 1) * ch))
        n = tot = 0
        for y in range(y0, y1):
            for x in range(x0, min(x1, im.width)):
                tot += 1; n += px[x, y] > 127
        line += '#' if tot and n * 2 >= tot else ' '
    out.append(line)
open('mask2.txt', 'w').write('\n'.join(out)); print(cols, rows)
