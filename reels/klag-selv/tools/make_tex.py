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

# the slip she gets: Movia bus, adult rate 1.000 kr. (rejseregler pkt. 2.7.2), generic, no logo; signal yellow like the
# slip on the site (50c), so it stands out from the 253 paper-white decisions in the grid
im = paper(600, 840, '#f2c53a'); d = ImageDraw.Draw(im)
d.text((44, 104), 'KONTROLAFGIFT', font=arc(50, 900), fill=INK, anchor='ls'); d.rectangle([44, 128, 556, 135], fill=INK)
d.text((44, 204), 'Årsag', font=arc(32, 600), fill='#5a4a10', anchor='ls')
d.text((44, 252), 'Ingen gyldig', font=arc(40, 800), fill=INK, anchor='ls'); d.text((44, 300), 'rejse', font=arc(40, 800), fill=INK, anchor='ls')
dotted(d, 44, 556, 340, '#8a6a00'); d.text((44, 398), 'Movia · bus · voksen', font=arc(34, 600), fill='#5a4a10', anchor='ls'); dotted(d, 44, 556, 436, '#8a6a00')
d.text((44, 506), 'BELØB', font=arc(34, 700), fill='#5a4a10', anchor='ls')
d.text((40, 660), '1.000 kr.', font=arc(112, 900), fill=INK, anchor='ls')
greek(d, 44, 730, [420, 300], 14, 34, '#c99f22')
im.save(os.path.join(OUT, 'slip.png'))
# one of the 253 decisions (generic, no amount: they are many companies and amounts) and a win (green band)
def gslip(win):
    im = paper(300, 420, '#ece7dc' if not win else '#f4f0e6'); d = ImageDraw.Draw(im)
    d.text((22, 56), 'KONTROLAFGIFT', font=arc(27, 900), fill=INK, anchor='ls'); d.rectangle([22, 68, 278, 72], fill=INK)
    greek(d, 22, 98, [190, 150], 9, 22); dotted(d, 22, 278, 160); greek(d, 22, 184, [220, 170, 120], 9, 22, '#d5d0c4')
    if win:
        d.rectangle([0, 300, 300, 372], fill=WIN); d.text((150, 349), 'MEDHOLD', font=arc(38, 900), fill='white', anchor='ms')
    else:
        d.rounded_rectangle([22, 318, 180, 346], 6, outline='#b9b2a4', width=3); d.text((32, 340), 'FASTHOLDT', font=arc(20, 800), fill='#9e9686', anchor='ls')
    return im
gslip(False).save(os.path.join(OUT, 'gslip.png')); gslip(True).save(os.path.join(OUT, 'gwin.png'))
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
