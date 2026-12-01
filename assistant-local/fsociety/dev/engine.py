import os
import random, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

MASK = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'mask.txt')).read().split('\n')
PAL = [(255, 36, 48), (215, 18, 32), (160, 8, 22), (255, 90, 70), (255, 150, 160), (255, 230, 230)]
PALW = [3, 3, 2, 1.5, 1, 0.4]
LEVELS = [1.0, 0.82, 0.64, 0.46, 0.3]
def shade(c, l): return tuple(int(v * LEVELS[l]) for v in c)
def pick_pal():
    t = random.random() * sum(PALW); a = 0
    for i, w in enumerate(PALW):
        a += w
        if t < a: return i
    return 0

class Logo:
    def __init__(s, tc):
        R, Cc = len(MASK), len(MASK[0])
        tr = int(round(tc * R / Cc)); s.tc, s.tr = tc, tr
        m = [[0] * tc for _ in range(tr)]
        for r in range(tr):
            y0 = math.floor(r * R / tr); y1 = max(y0 + 1, math.floor((r + 1) * R / tr))
            for c in range(tc):
                x0 = math.floor(c * Cc / tc); x1 = max(x0 + 1, math.floor((c + 1) * Cc / tc))
                n = fn = tot = 0
                for y in range(y0, y1):
                    line = MASK[y]
                    for x in range(x0, x1):
                        tot += 1; ch = line[x]
                        if ch != ' ':
                            n += 1
                            if ch == 'f': fn += 1
                if n * 2 >= tot: m[r][c] = 2 if fn * 2 >= n else 1
        s.m = m
        LH = tr; s.maxLen = ml = max(2, round(LH * 0.55))
        s.rows = tr + ml
        s.bot = [-1] * tc
        for c in range(tc):
            for r in range(tr - 1, -1, -1):
                if m[r][c]: s.bot[c] = r; break
        s.top = [0] * tc
        for c in range(tc):
            for r in range(tr):
                if m[r][c]: s.top[c] = r; break
        s.ov = [0] * tc; s.len = [0] * tc; s.pal = [0] * tc
        c = 0
        while c < tc:
            w = random.randint(1, 3); on = random.random() < 0.8
            fr = 0.22 + random.random() * 0.25; L0 = round(ml * random.random() ** 1.5); p = pick_pal()
            for k in range(w):
                if c >= tc: break
                if on and s.bot[c] >= 0:
                    s.ov[c] = max(1, round((s.bot[c] - s.top[c] + 1) * fr)); s.len[c] = max(0, min(ml, L0 + random.randint(-1, 1)))
                s.pal[c] = p; c += 1
        # static colour levels
        s.lvl = [[0] * tc for _ in range(s.rows)]
        for c in range(tc):
            for r in range(s.rows):
                if r <= s.bot[c]: s.lvl[r][c] = random.choice([0, 0, 1])
                else:
                    k = r - s.bot[c]; s.lvl[r][c] = min(4, int(k * 4 / ml) + random.choice([0, 0, 1]))
        s.dripcols = [c for c in range(tc) if s.ov[c] > 0]

    def cell(s, r, c, mode):
        """returns (char, rgb, bold) or None"""
        b = s.bot[c]
        if r <= b:
            v = s.m[r][c] if r < s.tr else 0
            if not v: return None
            if s.ov[c] and r > b - s.ov[c]:
                if mode == 'dim': return ('$', (95, 6, 18), False)
                return ('$', shade(PAL[s.pal[c]], s.lvl[r][c]), False)
            if mode == 'dim': return ('$', (95, 6, 18), False)
            if mode == 'white': return ('$', (245, 245, 245), True)
            if mode == 'red' or v == 2: return ('$', (235, 20, 45), False)
            return ('$', (245, 245, 245), False)
        if b >= 0 and r - b <= s.len[c]:
            if mode == 'dim': return ('█', (95, 6, 18), False)
            ch = '▓' if r - b == s.len[c] else '█'
            return (ch, shade(PAL[s.pal[c]], s.lvl[r][c]), False)
        return None
