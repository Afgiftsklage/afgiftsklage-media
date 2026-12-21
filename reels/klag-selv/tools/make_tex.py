# make_tex.py : every picture the Blender build shows, drawn once into blender/tex/*.png (Blender never draws text).
#   python3 tools/make_tex.py <captures-50c folder>
# - the slip (Movia bus, 1.000 kr., no logo), the travel card, the grid slips (one generic slip for the 253, the same
#   with a green "Medhold" band for the 6 wins), the glow behind a case like hers
# - her phone: a plain complaint form (no company name, no logo; a browser tab strip with the afgiftsklage.dk tab she
#   taps), cursor on/off; site 50c screens captured at phone size (828 x 1748) by cap50c.mjs (project files,
#   social/klag-selv-2026-12/tools): front page, step 1, the verdict and the letter as full pages (scrolled in Blender)
import os, sys, shutil
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'blender', 'tex'); os.makedirs(OUT, exist_ok=True)
CAP = sys.argv[1] if len(sys.argv) > 1 else '/mnt/project-files/social/klag-selv-2026-12/captures-50c'
ARC = os.path.join(HERE, '..', '..', '..', 'pipeline3d', 'longform', 'archivo.ttf')
INTER = '/usr/share/fonts/opentype/inter/Inter-%s.otf'
def arc(size, wght=800):
    f = ImageFont.truetype(ARC, size)
    try: f.set_variation_by_axes([wght, 100])
    except Exception:
        try: f.set_variation_by_axes([wght])
        except Exception: pass
    return f
def inter(size, w='Regular'): return ImageFont.truetype(INTER % w, size)
INK, PAPER, LOSE, MUTED, SIGNAL, WIN = '#142030', '#f4f0e6', '#ea4b3c', '#55606d', '#f6c419', '#35c27a'
def paper(w, h, tint=PAPER):
    im = Image.new('RGB', (w, h), tint); d = ImageDraw.Draw(im)
    for y in range(h):     # a faint diagonal light, like the Reel 22 slip
        k = y / h; c = tuple(int(v * (1.03 - 0.07 * k)) for v in Image.new('RGB', (1, 1), tint).getpixel((0, 0)))
        d.line([(0, y), (w, y)], fill=tuple(min(255, x) for x in c))
    return im
def dotted(d, x0, x1, y, col='#9aa3ad'):
    for x in range(x0, x1, 13): d.line([(x, y), (x + 4, y)], fill=col, width=3)
def greek(d, x, y, widths, h=14, gap=30, col='#c9c4b8'):
    for i, w in enumerate(widths): d.rounded_rectangle([x, y + i * gap, x + w, y + i * gap + h], h // 2, fill=col)

# paper with grain: printed matter, not a flat panel (Mads 21 Dec 2026: "the slips ... are quite weird to look at")
import random as _r
def paper(w, h, tint=PAPER, seed=1):
    im = Image.new('RGB', (w, h), tint); px = im.load(); R = _r.Random(seed)
    base = Image.new('RGB', (1, 1), tint).getpixel((0, 0))
    noise = Image.effect_noise((w // 2, h // 2), 9).resize((w, h)).load()
    for y in range(h):
        k = 1.025 - 0.05 * y / h
        for x in range(w):
            n = (noise[x, y] - 128) / 128.0 * 0.025
            px[x, y] = tuple(max(0, min(255, int(c * (k + n)))) for c in base)
    return im
def stamp(im, text, col, cx, cy, size, angle, seed):
    """a rubber stamp: rounded frame + word, uneven ink, rotated"""
    f = arc(size, 900); tw = int(f.getlength(text)); pad = int(size * 0.35)
    st = Image.new('L', (tw + 2 * pad + 12, size + 2 * pad + 12), 0); d = ImageDraw.Draw(st)
    d.rounded_rectangle([6, 6, st.width - 6, st.height - 6], size // 5, outline=255, width=max(3, size // 9))
    d.text((st.width // 2, st.height // 2), text, font=f, fill=255, anchor='mm')
    R = _r.Random(seed); n = Image.effect_noise(st.size, 60).point(lambda v: 255 if v > 70 + R.randint(0, 20) else 0)
    from PIL import ImageChops
    st = ImageChops.multiply(st, n).filter(ImageFilter.GaussianBlur(0.6)).rotate(angle, expand=True, resample=Image.BICUBIC)
    ink = Image.new('RGB', st.size, col); a = st.point(lambda v: int(v * 0.88))
    im.paste(ink, (cx - st.width // 2, cy - st.height // 2), a)
def lines(d, x, y, widths, gap, font, col, R):
    """small real words (fine print), not grey bars"""
    words = 'kontrolafgift rejse billet gyldig kontrol afgift betaling klage frist selskabet bus takst voksen kort rejsekort check ind dato tid linje stoppested beløb'.split()
    for i, w in enumerate(widths):
        t = ''
        while f_len(font, t) < w: t += R.choice(words) + ' '
        d.text((x, y + i * gap), t.strip(), font=font, fill=col, anchor='ls')
def f_len(font, t): return font.getlength(t)

# the slip she gets: Movia bus, adult rate 1.000 kr. (rejseregler pkt. 2.7.2), generic, no logo, no numbers or names;
# signal yellow like the slip on the site (50c), so it stands out from the 253 paper-white decisions in the grid
im = paper(1200, 1680, '#f2c53a', seed=3); d = ImageDraw.Draw(im); R = _r.Random(7)
INKY, SUB = '#1a1a1a', '#4a3c0c'
d.text((88, 196), 'KONTROLAFGIFT', font=arc(104, 900), fill=INKY, anchor='ls'); d.rectangle([88, 236, 1112, 246], fill=INKY)
d.text((88, 330), 'Udstedt i bus · Movia', font=inter(46, 'Medium'), fill=SUB, anchor='ls')
dotted(d, 88, 1112, 380, '#8a6a00')
d.text((88, 470), 'Årsag', font=inter(44, 'Medium'), fill=SUB, anchor='ls')
d.text((88, 556), 'Ingen gyldig rejse', font=arc(76, 800), fill=INKY, anchor='ls')
d.text((88, 650), 'Takst', font=inter(44, 'Medium'), fill=SUB, anchor='ls'); d.text((420, 650), 'Voksen', font=arc(50, 700), fill=INKY, anchor='ls')
dotted(d, 88, 1112, 700, '#8a6a00')
d.text((88, 800), 'Beløb', font=inter(44, 'Medium'), fill=SUB, anchor='ls')
d.text((80, 1010), '1.000 kr.', font=arc(220, 900), fill=INKY, anchor='ls')
dotted(d, 88, 1112, 1080, '#8a6a00')
fp = inter(34)
for i, t in enumerate(['Kontrolafgiften skal betales inden fristen.', 'Mener du, at afgiften er givet forkert,',
                       'kan du klage til selskabet.', 'Gem denne kvittering.']):
    d.text((88, 1160 + i * 52), t, font=fp, fill=SUB, anchor='ls')
im = im.filter(ImageFilter.GaussianBlur(0.5)); im.save(os.path.join(OUT, 'slip.png'))
# the 253 decisions: printed slips with real fine print, an amount, and the board's stamp (FASTHOLDT for the 247
# that lost, MEDHOLD for the 6 wins); 6 loser variants so the wall isn't 247 copies of one picture
# company + adult amount (rejseregler pkt. 2.7.2) + a reason category that occurs in the 253 decisions
CASES = [('DSB · tog', '750 kr.', 'Ingen gyldig billet'), ('Movia · bus', '1.000 kr.', 'Ikke checket ind'),
         ('Metro', '750 kr.', 'Checket ind for sent'), ('Midttrafik · bus', '1.000 kr.', 'Kort ikke vist'),
         ('DSB · S-tog', '750 kr.', 'Forkert billettype'), ('Movia · bus', '1.000 kr.', 'Ingen gyldig rejse')]
def gslip(win, v):
    R = _r.Random(100 + v + (50 if win else 0)); co, amt, why = CASES[v % 6]
    tint = ['#efeadf', '#f2eee4', '#ece6d8', '#f0ece2', '#eee9dd', '#f3efe6'][v % 6]
    im = paper(480, 672, tint, seed=10 + v); d = ImageDraw.Draw(im)
    d.text((36, 82), 'KONTROLAFGIFT', font=arc(44, 900), fill=INK, anchor='ls'); d.rectangle([36, 100, 444, 105], fill=INK)
    lab, val = inter(22, 'Medium'), arc(30, 800)
    d.text((36, 150), co, font=inter(24, 'Medium'), fill='#5b636d', anchor='ls')
    dotted(d, 36, 444, 180)
    d.text((36, 226), 'Årsag', font=lab, fill='#6a717a', anchor='ls'); d.text((36, 266), why, font=val, fill=INK, anchor='ls')
    d.text((36, 326), 'Beløb', font=lab, fill='#6a717a', anchor='ls'); d.text((36, 388), amt, font=arc(54, 900), fill=INK, anchor='ls')
    dotted(d, 36, 444, 424)
    d.text((36, 466), 'Ankenævnet for Bus, Tog og Metro', font=inter(20), fill='#7a8088', anchor='ls')
    if win: stamp(im, 'MEDHOLD', '#1f9a5a', 240, 570, 62, R.uniform(-9, -4), 200 + v)
    else: stamp(im, 'FASTHOLDT', '#b83a2e', 240, 570, 54, R.uniform(-10, 8), 300 + v)
    return im.filter(ImageFilter.GaussianBlur(0.4))
for v in range(6): gslip(False, v).save(os.path.join(OUT, 'gslip%d.png' % v))
gslip(True, 0).save(os.path.join(OUT, 'gwin.png'))
# a soft yellow glow (alpha) behind a case like hers
g = Image.new('RGBA', (300, 420), (0, 0, 0, 0)); gd = ImageDraw.Draw(g); gd.rounded_rectangle([40, 40, 260, 380], 30, fill=(246, 196, 25, 255))
g = g.filter(ImageFilter.GaussianBlur(26)); g.save(os.path.join(OUT, 'glow.png'))
# the travel card (plain: no name, no system's design; the Reel 22 drawing)
c = Image.new('RGBA', (428, 270), (0, 0, 0, 0)); cd = ImageDraw.Draw(c)
grad = Image.new('RGB', (428, 270)); gp = grad.load()
for y in range(270):
    for x in range(428):
        k = (x / 428 + y / 270) / 2; gp[x, y] = (int(0x2c + (0x1b - 0x2c) * k), int(0x6f + (0x3f - 0x6f) * k), int(0xd6 + (0x8f - 0xd6) * k))
mask = Image.new('L', (428, 270), 0); ImageDraw.Draw(mask).rounded_rectangle([0, 0, 427, 269], 26, fill=255); c.paste(grad, (0, 0), mask)
cd.rounded_rectangle([40, 92, 110, 146], 10, fill='#e8c45a'); cd.rounded_rectangle([40, 200, 220, 216], 8, fill=(255, 255, 255, 150))
c.save(os.path.join(OUT, 'card.png'))

# ---------- her phone ----------
W, H = 828, 1748
def form(cursor):
    """a plain company complaint form in a phone browser (no name, no logo, no company colours), empty"""
    im = Image.new('RGB', (W, H), '#ffffff'); d = ImageDraw.Draw(im)
    # browser tab strip: the form (active) and afgiftsklage.dk (the tab she taps)
    d.rectangle([0, 0, W, 112], fill='#e4e7eb')
    d.rounded_rectangle([20, 22, 404, 100], 18, fill='#ffffff'); d.text((48, 74), 'Klageformular', font=inter(30, 'SemiBold'), fill='#1d2228', anchor='ls')
    d.rounded_rectangle([424, 22, 808, 100], 18, fill='#d3d7dc'); d.text((452, 74), 'afgiftsklage.dk', font=inter(30, 'Medium'), fill='#4a525c', anchor='ls')
    y = 210
    d.text((56, y), 'Klage over', font=inter(60, 'Bold'), fill='#1d2228', anchor='ls'); d.text((56, y + 74), 'kontrolafgift', font=inter(60, 'Bold'), fill='#1d2228', anchor='ls')
    d.text((56, y + 140), 'Udfyld felterne. Felter med * skal udfyldes.', font=inter(28), fill='#5b636d', anchor='ls')
    def field(y, label, h=96):
        d.text((56, y), label, font=inter(30, 'SemiBold'), fill='#1d2228', anchor='ls')
        d.rounded_rectangle([56, y + 22, W - 56, y + 22 + h], 10, outline='#9aa2ab', width=3, fill='#ffffff')
        return y + 22
    field(470, 'Kontrolafgiftens nummer *'); field(640, 'Dato for kontrollen *')
    ty = field(810, 'Beskriv din klage *', 560)
    if cursor:
        d.rounded_rectangle([56, ty, W - 56, ty + 560], 10, outline='#2f6fd6', width=5)
        d.rectangle([84, ty + 30, 88, ty + 78], fill='#1d2228')
    d.text((56, 1440), 'Vedhæft billede af kontrolafgiften', font=inter(28), fill='#5b636d', anchor='ls')
    d.rounded_rectangle([56, 1466, 400, 1546], 12, outline='#9aa2ab', width=3); d.text((228, 1518), 'Vælg fil', font=inter(30, 'SemiBold'), fill='#1d2228', anchor='ms')
    d.rounded_rectangle([56, 1600, W - 56, 1700], 14, fill='#c9ced4'); d.text((W // 2, 1664), 'Send klage', font=inter(34, 'SemiBold'), fill='#ffffff', anchor='ms')
    return im
form(False).save(os.path.join(OUT, 'phone.form0.png')); form(True).save(os.path.join(OUT, 'phone.form1.png'))
# the site 50c screens (live build), unchanged
for src, key in [('01-front.png', 'phone.front'), ('02-start.png', 'phone.start'), ('16-copied.png', 'phone.copied')]:
    Image.open(os.path.join(CAP, src)).convert('RGB').save(os.path.join(OUT, key + '.png'))
# full pages for the finger scrolls (Blender pans a window down them: shots.py SCROLLERS); not phone.* (no layer copies)
# cropped above the site footer (it carries the owner's home address): the scrolls never show below 900 + 1748 px
for src, key, hmax in [('full-assessment.png', 'page.assess', 2700), ('full-letter.png', 'page.letter', 3200)]:
    im = Image.open(os.path.join(CAP, src)).convert('RGB'); im = im.crop((0, 0, W, min(im.height, hmax))); im.save(os.path.join(OUT, key + '.png'))
print('tex ->', os.path.normpath(OUT), sorted(os.listdir(OUT)))
