# make_tex.py : the paper and screen images for the Blender build (blender/tex/*.png), drawn in the cloud.
# Same drawings as cut 1 (remotion/src/tex.ts), redrawn with PIL so the PNGs can be committed. Blender only loads the
# PNGs (never PIL on the PC). Facts on the papers come from decision 25-0345 (see README):
#   ticket: "1 Barn", 12 kr. (child), bought 14:13, valid to 15:28 (cash ticket from the driver)
#   slip:   Movia, bus, reason "børnebillet efter at være fyldt 16 år", 1.000 kr.
# Usage (from the Reel folder): python3 tools/make_tex.py
import os, math
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '..', 'blender', 'tex'); os.makedirs(OUT, exist_ok=True)
FONT = os.path.join(HERE, '..', '..', '..', 'pipeline3d', 'longform', 'archivo.ttf')
INK = (20, 32, 48); LOSE = (234, 75, 60); GREY = (85, 96, 109); STAMP_INK = (112, 4, 4); WIN = (22, 128, 76)
S = 2   # draw at twice the size of cut 1's canvas: the ticket fills the frame in close-ups

def font(size, weight):
    f = ImageFont.truetype(FONT, int(size * S)); f.set_variation_by_axes([weight, 100]); return f
def text(d, s, x, y, size, weight, col, align='left', track=0):
    """y = baseline, like canvas fillText"""
    f = font(size, weight); asc = f.getmetrics()[0]
    w = sum(f.getlength(ch) for ch in s) + track * S * max(0, len(s) - 1)
    x0 = x * S - (w if align == 'right' else w / 2 if align == 'center' else 0)
    cx = x0
    for ch in s:
        d.text((cx, y * S - asc), ch, font=f, fill=col); cx += f.getlength(ch) + track * S
def fit(s, size, weight, maxw):
    while size > 40 and font(size, weight).getlength(s) > maxw * S: size -= 2
    return size
def dotted(d, x0, x1, y, col=(180, 176, 166)):
    x = x0
    while x < x1: d.ellipse(((x - 2) * S, (y - 2) * S, (x + 2) * S, (y + 2) * S), fill=col); x += 12
def greek(d, x, y, widths, h=14, gap=30, col=(201, 196, 184)):
    for i, w in enumerate(widths): d.rounded_rectangle((x * S, (y + i * gap) * S, (x + w) * S, (y + i * gap + h) * S), radius=h * S / 2, fill=col)
def paper(w, h, tint=(244, 240, 230)):
    im = Image.new('RGB', (w * S, h * S), tint); d = ImageDraw.Draw(im)
    for y in range(h * S):                                        # a faint vertical falloff, like cut 1
        k = y / (h * S); c = tuple(int(v * (1 - 0.05 * k)) for v in tint); d.line(((0, y), (w * S, y)), fill=c)
    return im, d

def slip():
    im, d = paper(600, 840)
    text(d, 'KONTROLAFGIFT', 44, 104, fit('KONTROLAFGIFT', 58, 900, 470), 900, INK, track=1)
    d.rectangle((44 * S, 128 * S, 556 * S, 135 * S), fill=INK)
    text(d, 'Årsag', 44, 204, 32, 600, GREY)
    text(d, 'Børnebillet,', 44, 252, 40, 800, LOSE); text(d, 'fyldt 16 år', 44, 300, 40, 800, LOSE)
    dotted(d, 44, 556, 340); text(d, 'Movia · bus', 44, 398, 34, 600, GREY); dotted(d, 44, 556, 436)
    text(d, 'BELØB', 44, 506, 34, 700, GREY, track=4)
    text(d, '1.000 kr.', 40, 664, fit('1.000 kr.', 132, 900, 500), 900, INK, track=-3)
    text(d, 'Udstedt 30.06.2025', 44, 736, 28, 600, GREY); text(d, 'Betales senest 14.07.2025', 44, 776, 28, 600, GREY)   # real dates from the decision (no placeholder bars, Mads 21 Dec)
    im.save(os.path.join(OUT, 'slip.png'))

def ticket(name, kind, price, bought, until, kcol=INK):
    im, d = paper(420, 760, (247, 244, 236))
    for y in range(0, 760 * S, 5 * S): d.line(((0, y), (420 * S, y)), fill=(232, 229, 221))   # thermal paper lines
    text(d, 'KONTANTBILLET', 210, 66, 30, 700, (90, 99, 109), 'center', 4)
    d.rectangle((34 * S, 92 * S, 386 * S, 97 * S), fill=INK)
    sz = fit(kind, 128, 900, 360); text(d, kind, 210, 236, sz, 900, kcol, 'center', -2)
    d.rectangle((34 * S, 282 * S, 386 * S, 287 * S), fill=INK)
    text(d, 'Pris', 40, 352, 30, 600, (90, 99, 109)); text(d, price, 380, 352, 40, 800, INK, 'right')
    dotted(d, 40, 380, 392)
    if bought: text(d, 'Købt', 40, 452, 30, 600, (90, 99, 109)); text(d, bought, 380, 452, 40, 800, INK, 'right')
    if until: text(d, 'Gyldig til', 40, 512, 30, 600, (90, 99, 109)); text(d, until, 380, 512, 40, 800, INK, 'right')
    dotted(d, 40, 380, 556)
    for i in range(38):                                           # a bar code, nobody's
        w = 3 + ((i * 7) % 5) * 2; x = 48 + i * 8.6
        d.rectangle((x * S, 600 * S, (x + w * 0.6) * S, 710 * S), fill=INK)
    im.save(os.path.join(OUT, name + '.png'))

def till(name, l1, l2):
    im = Image.new('RGB', (300 * S, 164 * S), (13, 42, 34)); d = ImageDraw.Draw(im)
    text(d, l1, 150, 66, 40, 800, (191, 245, 216), 'center'); text(d, l2, 150, 128, 46, 900, (255, 209, 92), 'center')
    im.save(os.path.join(OUT, name + '.png'))

def stamp():
    """two lines, dark red ink; inside the frame the paper is lighter, so the print under it doesn't compete (29 Dec 2026: the old
    one-line stamp stood almost upright across the print in pale pink and couldn't be read)"""
    w, h = 900, 550; ink = STAMP_INK + (255,)
    im = Image.new('RGBA', (w * S, h * S), STAMP_INK + (0,)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((14 * S, 14 * S, 886 * S, 536 * S), radius=36 * S, fill=(250, 244, 236, 214), outline=ink, width=22 * S)
    a = fit('FASTHOLDT', 170, 900, 760); text(d, 'FASTHOLDT', 450, 150 + a * 0.36, a, 900, ink, 'center', 4)
    text(d, '3–2', 450, 372 + 270 * 0.36, 270, 900, ink, 'center', 10)
    im.save(os.path.join(OUT, 'stamp.png'))

def stop_sign():
    im = Image.new('RGB', (256 * S, 256 * S), (242, 239, 230)); d = ImageDraw.Draw(im); s = S
    d.rounded_rectangle((20 * s, 20 * s, 236 * s, 236 * s), radius=28 * s, fill=(23, 50, 58))
    d.rounded_rectangle((62 * s, 62 * s, 194 * s, 174 * s), radius=18 * s, fill=(242, 239, 230))
    d.rounded_rectangle((76 * s, 78 * s, 180 * s, 122 * s), radius=8 * s, fill=(23, 50, 58))
    for cx in (90, 166):
        d.ellipse(((cx - 15) * s, 171 * s, (cx + 15) * s, 201 * s), fill=(242, 239, 230))
        d.ellipse(((cx - 8) * s, 142 * s, (cx + 8) * s, 158 * s), fill=(23, 50, 58))
    im.save(os.path.join(OUT, 'stop.png'))

def reader():                                                     # the bus card reader, idle (set_bus_inside needs it)
    im = Image.new('RGB', (380 * S, 280 * S), (10, 24, 30)); d = ImageDraw.Draw(im)
    text(d, 'Hold kortet her', 190, 150, 34, 600, (150, 214, 226), 'center')   # no brand name (the plastic Rejsekort ended 29 Jun 2026; Mads 17 Dec)
    im.save(os.path.join(OUT, 'reader.idle.png'))

slip()
reader()
ticket('ticket.barn', '1 BARN', '12,00 kr.', '14:13', '15:28')
ticket('ticket.red', '1 BARN', '12,00 kr.', '14:13', '15:28', LOSE)
ticket('ticket.voksen', '1 VOKSEN', '24,00 kr.', None, None, WIN)
till('till.barn', '1 BARN', '12,00 kr.'); till('till.voksen', '1 VOKSEN', '24,00 kr.')
stamp(); stop_sign()
print('tex ->', os.path.abspath(OUT), sorted(os.listdir(OUT)))
