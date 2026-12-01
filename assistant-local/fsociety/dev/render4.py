import sys, subprocess, random, math
sys.path.insert(0, '.')
from engine import Logo
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
random.seed(21)

W, H, FPS = 1920, 1080, 30
CW, CH, FS = 9, 19, 15
FR = ImageFont.truetype('/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Regular.ttf', FS)
FBd = ImageFont.truetype('/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Bold.ttf', FS)
FDJ = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf', FS)
FUI = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-Black.otf', 15) if False else ImageFont.truetype('/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Regular.ttf', 14)
FKEY = ImageFont.truetype('/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Bold.ttf', 34)
RED = (235, 20, 45); RED2 = (170, 10, 30); REDDIM = (95, 6, 18); WHITE = (245, 245, 245); WHITEB = (255, 255, 255)
GRAY = (150, 150, 150); DARK = (75, 75, 75); GREEN = (80, 230, 120)
NOISE = '░▒▓█<>/\\|#$%&@*+=01'
MADEBY = open('madeby.txt').read().split('\n')

MODE = 'full'; COLS, ROWS = 213, 56
WIN_COLS, WIN_ROWS = 120, 30
def set_mode(m):
    global MODE, COLS, ROWS
    MODE = m
    COLS, ROWS = (213, 56) if m == 'full' else (WIN_COLS, WIN_ROWS)
    S.clear()

class Screen:
    def __init__(s): s.cursor = None; s.g = []
    def clear(s): s.g = [[None] * COLS for _ in range(ROWS)]
    def put(s, row, col, text, fg, bold=False, bg=None):
        r = row - 1
        if not 0 <= r < ROWS: return
        for i, ch in enumerate(text):
            c = col - 1 + i
            if 0 <= c < COLS: s.g[r][c] = None if (ch == ' ' and bg is None) else (ch, fg, bold, bg)
    def clrline(s, row):
        if 1 <= row <= ROWS: s.g[row - 1] = [None] * COLS
S = Screen(); S.clear()

_gc = {}
def glyph(ch, bold):
    k = (ch, bold)
    if k not in _gc:
        im = Image.new('L', (CW * 2, CH + 6), 0)
        f = FBd if bold else FR
        if ch in '►▲▼↑↓←→✔✘': f = FDJ
        ImageDraw.Draw(im).text((0, 1), ch, font=f, fill=255)
        _gc[k] = im
    return _gc[k]

BOX = set('█▓▒░─│┌┐└┘┤├')
def boxdraw(dr, x0, y0, ch, col):
    x1, y1 = x0 + CW - 1, y0 + CH - 1; cx, cy = x0 + CW // 2, y0 + CH // 2
    if ch == '█': dr.rectangle([x0, y0, x1, y1], fill=col)
    elif ch in '▓▒░':
        k = {'░': .3, '▒': .55, '▓': .78}[ch]; dr.rectangle([x0, y0, x1, y1], fill=tuple(int(v * k) for v in col))
    elif ch == '─': dr.rectangle([x0, cy - 1, x1, cy], fill=col)
    elif ch == '│': dr.rectangle([cx - 1, y0, cx, y1], fill=col)
    elif ch == '┤': dr.rectangle([cx - 1, y0, cx, y1], fill=col); dr.rectangle([x0, cy - 1, cx, cy], fill=col)
    elif ch == '├': dr.rectangle([cx - 1, y0, cx, y1], fill=col); dr.rectangle([cx, cy - 1, x1, cy], fill=col)
    else:
        h = 1 if ch in '┌└' else -1; v = 1 if ch in '┌┐' else -1
        dr.rectangle([min(cx, x1 if h > 0 else x0), cy - 1, max(cx, x1 if h > 0 else x0), cy], fill=col)
        dr.rectangle([cx - 1, min(cy, y1 if v > 0 else y0), cx, max(cy, y1 if v > 0 else y0)], fill=col)

ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                       '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p', '-movflags', '+faststart',
                       'fsociety-demo.mp4'], stdin=subprocess.PIPE)
frame_no = 0
KEYCAP = None   # (text, frames_left)

# desktop background for window mode
DESK = Image.new('RGB', (W, H), (14, 14, 18)); dd = ImageDraw.Draw(DESK)
for y in range(H):
    t = y / H; dd.line([(0, y), (W, y)], fill=(int(18 + 22 * t), int(12 + 4 * t), int(16 + 6 * t)))
DESK = DESK.filter(ImageFilter.GaussianBlur(2))
WX, WY = (W - WIN_COLS * CW) // 2, (H - WIN_ROWS * CH - 34) // 2 + 34

def render_grid(img, ox, oy):
    dr = ImageDraw.Draw(img)
    for r in range(ROWS):
        y = oy + r * CH
        for c in range(COLS):
            v = S.g[r][c]
            if v is None: continue
            ch, fg, b, bg = v; x = ox + c * CW
            if bg: dr.rectangle([x, y, x + CW - 1, y + CH - 1], fill=bg)
            if ch == ' ': continue
            if ch in BOX: boxdraw(dr, x, y, ch, fg); continue
            img.paste(fg, (x, y), glyph(ch, b))
    if S.cursor and (frame_no // 15) % 2 == 0:
        r, c = S.cursor; x = ox + (c - 1) * CW; y = oy + (r - 1) * CH
        dr.rectangle([x, y + 2, x + CW - 1, y + CH - 2], fill=(230, 230, 230))

GLOWM = Image.new('RGB', (W, H), (110, 110, 110))
def emit(n=1):
    global frame_no, KEYCAP
    if MODE == 'full':
        img = Image.new('RGB', (W, H), (0, 0, 0))
        render_grid(img, (W - COLS * CW) // 2, (H - ROWS * CH) // 2)
        glow = img.filter(ImageFilter.GaussianBlur(7)); img = ImageChops.add(img, ImageChops.multiply(glow, GLOWM))
    else:
        term = Image.new('RGB', (WIN_COLS * CW, WIN_ROWS * CH), (0, 0, 0))
        render_grid(term, 0, 0)
        glow = term.filter(ImageFilter.GaussianBlur(7)); term = ImageChops.add(term, ImageChops.multiply(glow, Image.new('RGB', term.size, (110, 110, 110))))
        img = DESK.copy(); d = ImageDraw.Draw(img)
        d.rectangle([WX - 1, WY - 35, WX + term.width, WY + term.height], fill=(60, 60, 60))
        d.rectangle([WX, WY - 34, WX + term.width - 1, WY - 1], fill=(32, 32, 32))
        d.rounded_rectangle([WX + 6, WY - 30, WX + 260, WY + 4], radius=6, fill=(12, 12, 12))
        d.text((WX + 18, WY - 24), '>_  fsociety :: made by CLM', font=FUI, fill=(220, 220, 220))
        for i, sym in enumerate(['—', '□', '✕']): d.text((WX + term.width - 120 + i * 40, WY - 26), sym, font=FDJ, fill=(200, 200, 200))
        img.paste(term, (WX, WY))
    if KEYCAP:
        txt, left = KEYCAP
        d = ImageDraw.Draw(img); bx, by = W - 230, H - 150
        d.rounded_rectangle([bx, by, bx + 150, by + 90], radius=14, fill=(25, 25, 25), outline=RED, width=3)
        d.text((bx + 75, by + 45), txt, font=FKEY, fill=WHITEB, anchor='mm')
        KEYCAP = (txt, left - 1) if left > 1 else None
    data = img.tobytes()
    for _ in range(n): ff.stdin.write(data); frame_no += 1

def wait(sec): emit(max(1, round(sec * FPS)))
def center(n): return max(1, (COLS - n) // 2 + 1)
def typed(row, col, text, color, cps, bold=False):
    acc = 0.0; i = 0
    while i < len(text):
        acc += cps / FPS; k = int(acc); acc -= k
        if k: S.put(row, col + i, text[i:i + k], color, bold); i += k; S.cursor = (row, col + i)
        emit()

# ─────────── INTRO ───────────
def rain(sec):
    S.clear(); S.cursor = None
    Hh = ROWS - 1; pool = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ$#@%&*+=<>?/\\|'
    trail = max(8, int(Hh * 0.5)); N = COLS * 2
    head = [-random.randint(0, Hh * 2) for _ in range(N)]; speed = [0.45 + random.random() * 0.7 for _ in range(N)]; acc = [0.0] * N
    grid = [[' '] * COLS for _ in range(Hh)]
    sk = [0, 1, 3, int(trail * .5), int(trail * .8)]
    sc = [(255, 255, 255), (255, 120, 130), (235, 20, 45), (150, 10, 28), (70, 5, 14)]
    nfr = int(sec * FPS)
    for f in range(nfr):
        respawn = f < nfr * 0.75
        for d in range(N):
            acc[d] += speed[d]
            if acc[d] < 1: continue
            acc[d] -= 1; head[d] += 1; y = head[d]; x = d % COLS
            if 0 <= y < Hh: grid[y][x] = random.choice(pool)
            for k, c in zip(sk, sc):
                yy = y - k
                if 0 <= yy < Hh: S.g[yy][x] = (grid[yy][x], c, False, None)
            ye = y - trail
            if 0 <= ye < Hh: S.g[ye][x] = None
            if ye >= Hh and respawn: head[d] = -random.randint(0, Hh); speed[d] = 0.45 + random.random() * 0.7
        for _ in range(60):
            d = random.randrange(N); yy = head[d] - random.randint(2, trail - 1)
            if 0 <= yy < Hh:
                x = d % COLS; grid[yy][x] = random.choice(pool)
                S.g[yy][x] = (grid[yy][x], WHITE if random.random() < .35 else sc[2], False, None)
        emit()
    S.clear(); emit(2)

def madeby():
    w = len(MADEBY[0]); col = center(w); row = (ROWS - len(MADEBY)) // 2 + 1
    for x in range(0, w + 1, 2):
        for i, l in enumerate(MADEBY): S.put(row + i, col, l[:x], RED)
        wait(0.022)
    wait(0.5)
    for i in range(6):
        for j, l in enumerate(MADEBY): S.put(row + j, col, l, WHITEB if i % 2 else REDDIM, bool(i % 2))
        wait(0.07)
    for j, l in enumerate(MADEBY): S.put(row + j, col, l, RED)
    wait(1.0); S.clear()
    wl = 'B I E N V E N U E   S U R'
    typed(ROWS // 2, center(len(wl)), wl, GRAY, cps=22); S.cursor = None
    wait(0.7); S.clear(); emit(1)

# ─────────── OUTILS ───────────
N1 = [('01', 'Ip Port Scanner', "Ports TCP ouverts d'une machine (la tienne ou autorisée)"), ('02', 'Ip Pinger', 'Ping : la machine répond-elle, et en combien de ms ?'),
      ('03', 'Traceroute', 'Chemin réseau jusqu’à une machine, saut par saut'), ('04', 'Dns Lookup', 'Enregistrements DNS : A, AAAA, MX, NS, TXT, CNAME, SOA, CAA'),
      ('05', 'Reverse Dns', "Nom d'hôte associé à une adresse IP"), ('06', 'Mac Lookup', "Fabricant d'une carte réseau à partir de son adresse MAC"),
      ('07', 'Ssl Checker', 'Certificat HTTPS : émetteur, validité, domaines couverts'), ('08', 'Proxy Checker', 'Teste un proxy HTTP (ou une liste) : en ligne, vitesse, IP'),
      ('09', 'Network Scanner', 'Appareils connectés à ton réseau local (IP, nom, MAC)'), ('10', 'Banner Grabber', "Bannière d'un service (SSH, FTP, SMTP, HTTP...)"),
      ('11', 'Http Headers', 'En-têtes HTTP + vérification des en-têtes de sécurité'), ('12', 'Ip Config', 'Ta configuration réseau : IP locales, passerelle, DNS'),
      ('13', 'Public Ip', 'Ton adresse IP publique et ton fournisseur'), ('14', 'Ip Geolocation', "Pays, ville, FAI et ASN d'une IP ou d'un domaine"),
      ('15', 'Url Expander', 'Dévoile la vraie destination d’un lien raccourci'), ('16', 'Wifi Info', 'Infos sur ta connexion Wi-Fi et les réseaux autour')]
N2 = [('17', 'Email Breach Checker', 'Une adresse email apparaît-elle dans des fuites publiques ?'), ('18', 'Password Leak Check', 'Un mot de passe a-t-il fuité ? (il ne quitte jamais ton PC)'),
      ('19', 'Email Validator', 'Email valide ? domaine, serveurs mail, jetable, Gravatar'), ('20', 'Phone Number Lookup', 'Pays, indicatif, type de ligne et format d’un numéro'),
      ('21', 'Username Finder', 'Cherche un pseudo sur une vingtaine de sites publics'), ('22', 'Domain Whois', "Âge d'un domaine, registrar, dates, serveurs DNS"),
      ('23', 'Subdomain Finder', "Sous-domaines connus d'un site (certificats publics)"), ('24', 'Wayback Machine', "Archives d'un site : première et dernière capture"),
      ('25', 'File Metadata Viewer', "Métadonnées d'un fichier + EXIF et GPS des photos"), ('26', 'Password Generator', 'Mots de passe solides (aléa cryptographique)'),
      ('27', 'Hash Identifier', "Devine l'algorithme d'un hash (MD5, SHA, bcrypt...)"), ('28', 'Hash Tool', "Hash d'un texte : MD5, SHA-1, SHA-256, SHA-512"),
      ('29', 'File Hasher', "Empreinte d'un fichier : MD5, SHA-1, SHA-256"), ('30', 'Text Encoder/Decoder', 'Base64, URL, Hex, Binaire, Morse'),
      ('31', 'Crypter / Decrypter', 'Chiffre et déchiffre textes et fichiers en AES-256'), ('32', 'Classic Ciphers', 'César, ROT13, Vigenère, Atbash (+ force brute César)'),
      ('33', 'Archive Tool', 'Compresse un fichier/dossier en .zip ou extrait un .zip')]
PANELS = [('Network', N1), ('Osint', N2)]
SEL = [0, 0]; SCROLL = [0, 0]
L = {}
LOGOS = {}
sparks = []

def layout():
    global sparks
    sparks = []
    Wd, Ht = COLS, ROWS
    gap = max(3, min(12, int(Wd / 20))); bw = max(40, min(58, int((Wd - 8 - gap) / 2)))
    if 2 * bw + gap > Wd - 2: bw = int((Wd - 2 - gap) / 2)
    maxItems = 17; ratio = 320 / 37; found = False
    for tabs in (3, 0):
        for vis in range(maxItems, 5, -1):
            if tabs == 3 and vis < 10: break
            avail = Ht - 3 - (tabs + vis + 7)
            if avail >= 11: found = True; break
        if found: break
    lh = max(6, min(math.floor(avail / 1.55), math.floor(Wd * 0.60 / ratio)))
    tc = round(lh * ratio)
    if tc not in LOGOS: LOGOS[tc] = Logo(tc)
    lg = LOGOS[tc]
    total = lg.rows + 1 + tabs + vis + 7
    top = max(1, (Ht - total) // 2 + 1)
    L.update(lg=lg, tc=tc, LT=top, LL=center(tc), tabs=tabs, vis=vis, TABS=top + lg.rows + 1, BW=bw)
    L['BOX'] = L['TABS'] + tabs; L['DESC'] = L['BOX'] + vis + 2; L['FOOT'] = L['DESC'] + 1; L['PROMPT'] = L['FOOT'] + 2
    x0 = center(bw * 2 + gap); L['PX'] = [x0, x0 + bw + gap]
    L['POS'] = [(top + r, L['LL'] + c) for r in range(lg.tr) for c in range(tc) if lg.m[r][c]]
    for p in (0, 1): SCROLL[p] = min(SCROLL[p], max(0, len(PANELS[p][1]) - vis))
    sync_scroll()

def sync_scroll():
    p, i, v = SEL[0], SEL[1], L['vis']; s = SCROLL[p]
    if i < s: s = i
    elif i >= s + v: s = i - v + 1
    s = min(s, max(0, len(PANELS[p][1]) - v)); ch = s != SCROLL[p]; SCROLL[p] = s; return ch

def draw_logo(mode='normal', noise=0.0, jitter=0):
    lg, LT, LL, tc = L['lg'], L['LT'], L['LL'], L['tc']
    for r in range(lg.rows):
        row = LT + r; S.clrline(row)
        off = random.randint(-jitter, jitter) if (jitter and random.random() < .5) else 0
        for c in range(tc):
            v = lg.cell(r, c, mode)
            if v:
                cc = LL + off + c
                if 1 <= cc <= COLS: S.g[row - 1][cc - 1] = (v[0], v[1], v[2], None)
    if noise:
        for _ in range(int(len(L['POS']) * noise)):
            rr, cc = random.choice(L['POS'])
            S.g[rr - 1][cc - 1] = (random.choice(NOISE), RED if random.random() < .5 else WHITE, False, None)

def flicker(sec):
    t = 0
    while t < sec:
        p = random.random()
        if p < .35: draw_logo('normal')
        elif p < .6: draw_logo('red')
        elif p < .8: draw_logo('white')
        elif p < .9: draw_logo('dim')
        else: draw_logo('normal', .08, 2)
        dt = random.randint(45, 130) / 1000; wait(dt); t += dt
    draw_logo('normal')

sparks = []
def setcell(r, c):
    lg = L['lg']
    if not 0 <= r < lg.rows: return
    v = lg.cell(r, c, 'normal')
    S.g[L['LT'] + r - 1][L['LL'] + c - 1] = (v[0], v[1], v[2], None) if v else None
def update_drips():
    global sparks
    lg = L['lg']
    for (r, c) in sparks: setcell(r, c)
    sparks = []
    for _ in range(max(2, int(len(lg.dripcols) * 0.05))):
        c = random.choice(lg.dripcols); new = max(0, min(lg.maxLen, lg.len[c] + random.randint(-1, 1)))
        if new == lg.len[c]: continue
        lg.len[c] = new
        for k in range(1, lg.maxLen + 1): setcell(lg.bot[c] + k, c)
    for _ in range(3):
        c = random.choice(lg.dripcols); r = lg.bot[c] - lg.ov[c] + 1 + random.randrange(lg.ov[c] + lg.len[c])
        if 0 <= r < lg.rows and lg.cell(r, c, 'normal'):
            S.g[L['LT'] + r - 1][L['LL'] + c - 1] = ('$', WHITEB, True, None); sparks.append((r, c))

def colors(p): return (GRAY, RED, WHITE, RED) if p == 0 else (RED, GRAY, RED, WHITE)
def draw_frame(p):
    x, bw = L['PX'][p], L['BW']; border, tabB, tabT, _ = colors(p); title, items = PANELS[p]
    if L['tabs'] == 3:
        t = '  ' + title + '  '; tx = x + (bw - len(t) - 2) // 2
        S.put(L['TABS'], tx, '┌' + '─' * len(t) + '┐', tabB)
        S.put(L['TABS'] + 1, tx, '│', tabB); S.put(L['TABS'] + 1, tx + 1, t, tabT, True); S.put(L['TABS'] + 1, tx + 1 + len(t), '│', tabB)
        S.put(L['TABS'] + 2, tx, '└' + '─' * len(t) + '┘', tabB)
        S.put(L['BOX'], x, '┌' + '─' * (bw - 2) + '┐', border)
    else:
        t = ' ' + title + ' '
        S.put(L['BOX'], x, '┌─', border); S.put(L['BOX'], x + 2, '┤', tabB); S.put(L['BOX'], x + 3, t, tabT, True)
        S.put(L['BOX'], x + 3 + len(t), '├', tabB); S.put(L['BOX'], x + 4 + len(t), '─' * (bw - 5 - len(t)) + '┐', border)
    s, v = SCROLL[p], L['vis']; bottom = L['BOX'] + v + 1
    S.put(bottom, x, '└' + '─' * (bw - 2) + '┘', border)
    if len(items) > v:
        S.put(bottom, x + 2, ' %d-%d / %d ' % (s + 1, min(len(items), s + v), len(items)), DARK)
        if s > 0: S.put(L['BOX'], x + bw - 5, ' ▲ ', RED)
        if s + v < len(items): S.put(bottom, x + bw - 5, ' ▼ ', RED)
def draw_item(p, i):
    items = PANELS[p][1]; x, bw = L['PX'][p], L['BW']; r = L['BOX'] + 1 + (i - SCROLL[p])
    if r <= L['BOX'] or r > L['BOX'] + L['vis']: return
    border, _, _, nameC = colors(p); nw = bw - 9
    S.put(r, x, ' ' * bw, WHITE); S.put(r, x, '│', border); S.put(r, x + bw - 1, '│', border)
    if i >= len(items): return
    mid, name, _ = items[i]; sel = SEL == [p, i]
    S.put(r, x + 1, '►' if sel else ' ', RED); S.put(r, x + 3, '[', RED); S.put(r, x + 4, mid, WHITE); S.put(r, x + 6, ']', RED)
    if sel: S.put(r, x + 8, name[:nw].ljust(nw), WHITEB, True, RED)
    else: S.put(r, x + 8, name[:nw], nameC)
def draw_items(p):
    for j in range(L['vis']): draw_item(p, SCROLL[p] + j)
def draw_desc():
    d = PANELS[SEL[0]][1][SEL[1]][2]; S.clrline(L['DESC']); c = center(len(d) + 2)
    S.put(L['DESC'], c, '» ', RED); S.put(L['DESC'], c + 2, d, GRAY)
def draw_footer():
    parts = [('↑↓←→', ' naviguer'), ('ENTRÉE', ' lancer'), ('01-33', ' accès direct'), ('F11', ' plein écran'), ('00', ' quitter')]
    sep = 5; ln = sum(len(a) + len(b) + 2 + sep for a, b in parts)
    if ln > COLS - 2: sep = 2; ln = sum(len(a) + len(b) + 2 + sep for a, b in parts)
    x = center(ln - sep); S.clrline(L['FOOT'])
    for a, b in parts:
        S.put(L['FOOT'], x, '[', RED); S.put(L['FOOT'], x + 1, a, WHITE); S.put(L['FOOT'], x + 1 + len(a), ']', RED); S.put(L['FOOT'], x + 2 + len(a), b, GRAY)
        x += len(a) + len(b) + 2 + sep
def draw_panels(animate):
    draw_frame(0); draw_frame(1)
    for j in range(L['vis']):
        draw_item(0, SCROLL[0] + j); draw_item(1, SCROLL[1] + j)
        if animate: wait(0.025)
    draw_desc(); draw_footer()

def show_main(animate):
    layout(); S.clear(); S.cursor = None
    if animate:
        for f in range(14): draw_logo('white', 0.9 - f * 0.065, max(0, 6 - f)); wait(0.045)
        flicker(2.6)
    else:
        for f in range(4): draw_logo('white', 0.4 - f * 0.1, 2); wait(0.035)
        draw_logo('normal')
    draw_panels(animate)

def draw_prompt():
    p = L['PROMPT']; col = L['PX'][0]; x = col
    S.clrline(p); S.clrline(p + 1)
    for t, c in [('┌──(', DARK), ('root', RED), ('@', DARK), ('fsociety', WHITE), (')-[', DARK), ('~/CLM', GRAY), (']', DARK)]:
        S.put(p, x, t, c); x += len(t)
    S.put(p + 1, col, '└─', DARK); S.put(p + 1, col + 2, '$ ', RED); S.cursor = (p + 1, col + 4); return col + 4

def idle(sec):
    t = 0; tick = 0
    while t < sec:
        wait(0.05); t += 0.05; tick += 1
        if random.random() < 0.03:
            cur = S.cursor; S.cursor = None
            p = random.random()
            if p < .4: draw_logo('white')
            elif p < .7: draw_logo('red')
            else: draw_logo('normal', .06, 2)
            dt = random.randint(50, 110) / 1000; wait(dt); t += dt
            draw_logo('normal'); S.cursor = cur
        elif tick % 3 == 0: update_drips()

def nav(seq, pause=0.26):
    for k in seq:
        oldP = SEL[0]
        if k == 'D': SEL[1] = (SEL[1] + 1) % len(PANELS[SEL[0]][1])
        elif k == 'U': SEL[1] = (SEL[1] - 1) % len(PANELS[SEL[0]][1])
        elif k == 'L': SEL[0] = 0
        elif k == 'R': SEL[0] = 1
        SEL[1] = min(SEL[1], len(PANELS[SEL[0]][1]) - 1)
        sync_scroll(); draw_frame(0); draw_frame(1); draw_items(0); draw_items(1); draw_desc()
        idle(pause)

def type_text(x, txt):
    for i, ch in enumerate(txt):
        S.put(L['PROMPT'] + 1, x + i, ch, WHITE); S.cursor = (L['PROMPT'] + 1, x + i + 1); idle(0.2)
    idle(0.3); S.cursor = None

# ─────────── écrans d'outils ───────────
ROW = [5]
def header(mid, name, desc):
    S.clear(); x = 4
    for t, c, b in [('f', RED, True), (' s o c i e t y', WHITE, True), ('   ::   ', DARK, False), ('[', RED, False), (mid, WHITE, False), (']', RED, False), ('  //  ', DARK, False), (name.upper(), WHITE, False)]:
        S.put(2, x, t, c, b); x += len(t)
    S.put(3, 4, '─' * (COLS - 8), RED2); ROW[0] = 5
    line([(' » ', RED), (desc, GRAY)])
def line(segs, pause=0.03):
    x = 4
    for t, c in segs: S.put(ROW[0], x, t, c); x += len(t)
    ROW[0] += 1; wait(pause)
def kv(k, v, vc=WHITE): line([('› ', RED), (k.ljust(25), GRAY), (v, vc)])
def good(k, v): line([('› ', RED), (k.ljust(25), GRAY), ('✔ ' + v, GREEN)])
def bad(k, v): line([('› ', RED), (k.ljust(25), GRAY), ('✘ ' + v, RED)])
def note(s): line([(s, DARK)])
def blank(): ROW[0] += 1
def ask(label, value, secret=False, cps=14):
    blank(); r = ROW[0]; S.put(r, 4, '› ', RED); S.put(r, 6, label + ' ', GRAY)
    shown = '*' * len(value) if secret else value
    typed(r, 7 + len(label), shown, WHITE, cps); S.cursor = None; ROW[0] += 1; wait(0.3)
def menu(opts):
    blank()
    for i, o in enumerate(opts): line([('[', RED), (str(i + 1), WHITE), ('] ', RED), (o, GRAY)])
def progress(label, sec, hexfx=True):
    r = ROW[0]; n = int(sec * FPS)
    for f in range(n + 1):
        pct = f / n; fill = int(30 * pct); S.clrline(r)
        S.put(r, 4, '› ', RED); S.put(r, 6, label + ' ', GRAY); x = 7 + len(label)
        S.put(r, x, '█' * fill, RED); S.put(r, x + fill, '░' * (30 - fill), REDDIM)
        S.put(r, x + 31, '%3d%%' % int(pct * 100), WHITE)
        if hexfx: S.put(r, x + 37, '0x%08X' % random.getrandbits(32), DARK)
        emit()
    S.clrline(r)
def back():
    blank(); line([('[', RED), (' appuie sur une touche pour revenir ', GRAY), (']', RED)])

def run_portscan():
    header('01', 'Ip Port Scanner', N1[0][2])
    note("À utiliser uniquement sur tes appareils ou ceux pour lesquels tu as l'autorisation.")
    ask('Hôte ou IP :', '192.168.1.1'); ask('Ports (vide = ports courants, ex : 1-1024 ou 80,443) :', '', cps=10)
    kv('Cible', '192.168.1.1 (192.168.1.1)'); kv('Ports à tester', '42'); blank()
    for port, svc in [(53, 'DNS'), (80, 'HTTP'), (443, 'HTTPS'), (1900, '?'), (5000, 'UPnP/Dev')]:
        progress('scan', 0.35); good('Port %d' % port, 'ouvert   ' + svc)
    progress('scan', 0.25); blank(); kv('Ports ouverts', '5 / 42   en 1 s'); back(); wait(1.8)

def run_crypter():
    header('31', 'Crypter / Decrypter', N2[14][2])
    note('AES-256 + HMAC-SHA256, clé dérivée de ton mot de passe (PBKDF2, 200 000 tours). Sans le mot de passe, impossible de récupérer les données.')
    menu(['Chiffrer un texte', 'Déchiffrer un texte', 'Chiffrer un fichier', 'Déchiffrer un fichier (.fsoc)'])
    ask('Choix :', '1'); ask('Texte à chiffrer :', 'rendez-vous à 23h, salle des serveurs')
    ask('Mot de passe :', 'xxxxxxxxxxxx', True); ask('Confirme le mot de passe :', 'xxxxxxxxxxxx', True)
    blank(); progress('chiffrement AES-256', 0.8)
    import base64, os
    b = base64.b64encode(b'FSOC1' + os.urandom(16 + 16 + 48 + 32)).decode()
    good('Texte chiffré', '%d caractères' % len(b))
    for i in range(0, len(b), 76): line([('│ ', RED), (b[i:i + 76], WHITE)])
    note('copié dans le presse-papiers : colle-le où tu veux.'); back(); wait(2.2)

def run_username():
    header('21', 'Username Finder', N2[4][2])
    ask('Pseudo :', 'mrrobot_demo'); blank()
    res = [('GitHub', 1), ('GitLab', 0), ('Reddit', 1), ('Dev.to', 0), ('Medium', 0), ('Chess.com', 1), ('Lichess', 0), ('Hacker News', 0), ('Docker Hub', 0),
           ('PyPI', 0), ('npm', 0), ('SoundCloud', 1), ('Vimeo', 0), ('Linktree', 0), ('Steam', 1), ('Replit', 0), ('Codeberg', 0), ('Bitbucket', 0),
           ('Gravatar', 0), ('Minecraft', 1), ('Pastebin', 2), ('Patreon', 0), ('Keybase', 0), ('Twitch (API)', 0)]
    urls = {'GitHub': 'https://github.com/mrrobot_demo', 'Reddit': 'https://www.reddit.com/user/mrrobot_demo/about.json', 'Chess.com': 'https://api.chess.com/pub/player/mrrobot_demo',
            'SoundCloud': 'https://soundcloud.com/mrrobot_demo', 'Steam': 'https://steamcommunity.com/id/mrrobot_demo', 'Minecraft': 'https://api.mojang.com/users/profiles/minecraft/mrrobot_demo'}
    for i, (n, st) in enumerate(res):
        r = ROW[0]; S.put(r, 4, '› ', RED); S.put(r, 6, 'test de %s' % n, GRAY); wait(0.06); S.clrline(r)
        if st == 1: line([('› ', RED), (n.ljust(25), GRAY), ('✔ ' + urls[n], GREEN)], 0.04)
        elif st == 0: line([('· ' + n.ljust(25) + 'absent', DARK)], 0.04)
        else: line([('? ' + n.ljust(25) + 'indéterminé (code 403)', DARK)], 0.04)
    blank(); kv('Profils trouvés', '6 / 24')
    note('un même pseudo peut appartenir à des personnes différentes selon les sites.'); back(); wait(2.0)

# ─────────── TIMELINE ───────────
set_mode('full')
rain(6.0)
madeby()
show_main(True)
draw_prompt(); idle(1.2)
nav('D', 0.4); nav('U', 0.4)
idle(0.3); S.cursor = None
run_portscan()
show_main(False); draw_prompt(); idle(0.6)
nav('R' + 'D' * 14, 0.17)
idle(0.4); S.cursor = None
run_crypter()
# ---- F11 : passage en fenêtre ----
show_main(False); draw_prompt(); idle(0.8)
KEYCAP = ('F11', 30); set_mode('window'); show_main(False); draw_prompt(); idle(1.0)
nav('DD', 0.35); nav('LDDDDDDDDD', 0.18); idle(0.6)
KEYCAP = ('F11', 30); set_mode('full'); show_main(False); draw_prompt(); idle(1.0)
x = draw_prompt(); idle(0.4); type_text(x, '21')
run_username()
show_main(False); x = draw_prompt(); idle(1.0); type_text(x, '00')
S.clear(); msg = 'goodbye, friend.'; row = ROWS // 2
typed(row, center(len(msg)), msg, RED, cps=14); S.cursor = None; wait(0.9)
for i in range(4): S.put(row, center(len(msg)), msg, REDDIM); wait(0.07); S.put(row, center(len(msg)), msg, WHITE); wait(0.05)
S.put(row, center(len(msg)), msg, RED); wait(0.8); S.clear(); wait(0.6)
ff.stdin.close(); ff.wait()
print('frames', frame_no, round(frame_no / FPS, 1))
