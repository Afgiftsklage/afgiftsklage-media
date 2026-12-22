# make_tex.py : every picture the Blender build shows, drawn once into blender/tex/*.png (Blender never draws text).
#   python3 tools/make_tex.py
# - the card, front and back: our own plain blue travel card. No logo, not a copy of the real Rejsekort's design; the back
#   has a simple outline of Denmark (Natural Earth, public domain: blender/dk_map.json)
# - the wall calendar: December 2026, January ... June 2027 (real weeks, Danish month names)
# - the phone: a plain payout form with no company name, no logo and no real data (dots instead of digits)
# - small print for the drawer: a till receipt, a take-away menu, a battery wrapper
import calendar, json, os, random
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'blender', 'tex'); os.makedirs(OUT, exist_ok=True)
ARC = os.path.join(HERE, '..', '..', '..', 'pipeline3d', 'longform', 'archivo.ttf')
INTER = '/usr/share/fonts/opentype/inter/Inter-%s.otf'
def arc(size, wght=800):
    f = ImageFont.truetype(ARC, size)
    try: f.set_variation_by_axes([wght, 100])
    except Exception: f.set_variation_by_axes([wght])
    return f
def inter(size, w='Regular'): return ImageFont.truetype(INTER % w, size)
def save(im, k): im.save(os.path.join(OUT, k + '.png'), compress_level=3)
def grain(im, amt=9, k=0.10):
    n = Image.effect_noise(im.size, amt * 6).convert('L'); return Image.blend(im, ImageChops.overlay(im, Image.merge('RGB', (n, n, n))), k)

# ---------- the card (85.6 x 54 mm at 20 px/mm) ----------
CW, CH = 1712, 1080
MAP = json.load(open(os.path.join(HERE, '..', 'blender', 'dk_map.json')))
def blue(top, bot):
    g0 = Image.linear_gradient('L'); g = g0.resize((CW, CH)); g2 = g0.rotate(90).resize((CW, CH))
    return Image.composite(Image.new('RGB', (CW, CH), bot), Image.new('RGB', (CW, CH), top), Image.blend(g, g2, 0.45))
def wear(im, seed, n=70):
    """years in a drawer and a wallet: fine scratches, scuffed edges"""
    R = random.Random(seed); s = Image.new('L', im.size, 0); d = ImageDraw.Draw(s)
    for _ in range(n):
        x, y, a = R.randrange(CW), R.randrange(CH), R.randrange(60, 520); dy = R.randrange(-90, 90)
        d.line([(x, y), (x + a, y + dy)], fill=R.randrange(25, 95), width=R.choice((1, 1, 2)))
    e = Image.new('L', im.size, 150); ImageDraw.Draw(e).rounded_rectangle([12, 12, CW - 12, CH - 12], 66, fill=0)
    nz = Image.effect_noise(im.size, 90).point(lambda v: 255 if v > 140 else 40)
    s = ImageChops.lighter(s.filter(ImageFilter.GaussianBlur(0.8)), ImageChops.multiply(e.filter(ImageFilter.GaussianBlur(7)), nz))
    return Image.composite(Image.new('RGB', im.size, '#cfdcee'), im, s.point(lambda v: int(v * 0.75)))
def front():
    im = blue('#1f72e0', '#0c3c98'); d = ImageDraw.Draw(im, 'RGBA')
    for i, a in enumerate((26, 20, 15)):      # two soft bands: a plain wave, no one's mark
        d.ellipse([-500 + i * 230, 520 + i * 90, 1900 + i * 230, 2300 + i * 90], fill=(255, 255, 255, a))
    # a contactless symbol (generic), a printed line, a number row in dots
    for r in (62, 104, 146): d.arc([1440 - r, 200 - r, 1440 + r, 200 + r], -48, 48, fill=(255, 255, 255, 235), width=17)
    d.text((112, 236), 'Rejs med bus, tog og metro', font=arc(74, 800), fill=(255, 255, 255, 245), anchor='ls')
    d.text((112, 318), 'Hold kortet mod læseren', font=inter(46, 'Medium'), fill=(222, 234, 252, 235), anchor='ls')
    d.text((112, 890), 'Kortnummer', font=inter(38, 'Medium'), fill=(222, 234, 252, 225), anchor='ls')
    x = 116
    for g in range(4):
        for k in range(4): d.ellipse([x, 930, x + 21, 951], fill=(255, 255, 255, 235)); x += 38
        x += 34
    return wear(grain(im), 4)
def poly(d, box, fill, outline=None, width=0):
    x0, y0, h = box
    for r in MAP['rings']:
        p = [(x0 + x * h, y0 - y * h) for x, y in r]; d.polygon(p, fill=fill)
        if outline: d.line(p + p[:2], fill=outline, width=width, joint='curve')
MAPPOS = (0.56, 0.50, 0.80)     # centre x, y (from the top) and height of the map on the card's back, as fractions of the card
def back(with_map=True):
    im = blue('#1b69d2', '#0b378a'); d = ImageDraw.Draw(im, 'RGBA')
    if with_map: poly(d, (CW * MAPPOS[0], CH * MAPPOS[1], CH * MAPPOS[2]), (240, 246, 255, 255))
    return wear(grain(im), 9, 55)
save(front(), 'card'); save(back(), 'cardback'); save(back(False), 'cardplain')

# ---------- the wall calendar ----------
PW, PH = 1000, 1300
MND = ['', 'Januar', 'Februar', 'Marts', 'April', 'Maj', 'Juni', 'Juli', 'August', 'September', 'Oktober', 'November', 'December']
GRID = dict(x0=84, y0=490, dx=119, dy=128)
def month(y, m):
    im = grain(Image.new('RGB', (PW, PH), '#f7f3ea'), 6, 0.06); d = ImageDraw.Draw(im); INK, RED, MUT = '#18222e', '#c8382c', '#7c7f80'
    d.rectangle([0, 0, PW, 26], fill='#1f4f8f')
    d.text((66, 290), MND[m], font=arc(160, 900), fill=INK, anchor='ls'); d.text((70, 126), str(y), font=arc(84, 700), fill='#1f4f8f', anchor='ls')
    g = GRID
    for i, n in enumerate(('Uge', 'Ma', 'Ti', 'On', 'To', 'Fr', 'Lø', 'Sø')):
        d.text((g['x0'] + i * g['dx'], 396), n, font=inter(42, 'SemiBold'), fill=MUT if i == 0 else (RED if i == 7 else INK), anchor='ms')
    d.line([(40, 428), (PW - 40, 428)], fill='#c9c3b4', width=3)
    for r, wk in enumerate(calendar.Calendar(0).monthdatescalendar(y, m)):
        yy = g['y0'] + 40 + r * g['dy']
        d.text((g['x0'], yy), str(wk[0].isocalendar()[1]), font=inter(36), fill=MUT, anchor='ms')
        for c, day in enumerate(wk):
            if day.month == m: d.text((g['x0'] + (c + 1) * g['dx'], yy), str(day.day), font=arc(66, 700), fill=RED if c == 6 else INK, anchor='ms')
    return im
for i, (y, m) in enumerate([(2026, 12), (2027, 1), (2027, 2), (2027, 3), (2027, 4), (2027, 5), (2027, 6)]): save(month(y, m), 'cal%d' % i)
rows = calendar.Calendar(0).monthdatescalendar(2027, 6)
for r, wk in enumerate(rows):
    for c, day in enumerate(wk):
        if (day.month, day.day) == (6, 29):
            json.dump({'u': (GRID['x0'] + (c + 1) * GRID['dx']) / PW, 'v': (GRID['y0'] + 40 + r * GRID['dy'] - 24) / PH}, open(os.path.join(HERE, '..', 'blender', 'ring.json'), 'w')); print('29 June 2027 =', day.strftime('%A'), 'row', r)

# ---------- the phone ----------
W, H = 828, 1748
def form(k):
    """k 0..4: empty, number typed (half, full), account typed, sent"""
    im = Image.new('RGB', (W, H), '#ffffff'); d = ImageDraw.Draw(im); INK, MUT, ACC = '#1d2228', '#5b636d', '#1f5fc4'
    d.rectangle([0, 0, W, 112], fill='#e9ecf0'); d.rounded_rectangle([40, 24, W - 40, 94], 34, fill='#ffffff'); d.text((W // 2, 72), 'Udbetaling', font=inter(32, 'Medium'), fill=MUT, anchor='ms')
    if k == 4:
        d.ellipse([W // 2 - 120, 520, W // 2 + 120, 760], fill='#1f9a5a'); d.line([(W // 2 - 56, 642), (W // 2 - 14, 688), (W // 2 + 62, 596)], fill='#ffffff', width=26, joint='curve')
        d.text((W // 2, 900), 'Ansøgning sendt', font=arc(78, 800), fill=INK, anchor='ms'); return im
    d.text((56, 250), 'Få pengene fra', font=arc(82, 850), fill=INK, anchor='ls'); d.text((56, 340), 'dit gamle kort', font=arc(82, 850), fill=INK, anchor='ls')
    def field(y, label, n, total, on):
        d.text((56, y), label, font=inter(38, 'SemiBold'), fill=INK, anchor='ls')
        d.rounded_rectangle([56, y + 26, W - 56, y + 146], 16, outline=ACC if on else '#9aa2ab', width=6 if on else 3)
        x = 92
        for i in range(n): d.ellipse([x, y + 74, x + 24, y + 98], fill=INK); x += 36 + (18 if i % 4 == 3 else 0)
        if on: d.rectangle([x + 4, y + 58, x + 9, y + 114], fill=ACC)
    field(500, 'Kortnummer', (0, 7, 16, 16)[k], 16, k < 2); field(730, 'Navn', (0, 0, 9, 9)[k], 9, False); field(960, 'Konto', (0, 0, 5, 12)[k], 12, k == 2)
    d.rounded_rectangle([56, 1220, W - 56, 1360], 24, fill=ACC if k == 3 else '#aebfda'); d.text((W // 2, 1308), 'Send ansøgning', font=inter(46, 'SemiBold'), fill='#ffffff', anchor='ms')
    return im
for k in range(5): save(form(k), 'phone.f%d' % k)

# ---------- drawer print ----------
def receipt():
    im = grain(Image.new('RGB', (420, 1100), '#f4f1ea'), 6, 0.08); d = ImageDraw.Draw(im); f = inter(30); y = 80
    d.text((210, y), 'KVITTERING', font=arc(48, 800), fill='#333', anchor='ms'); y += 80
    R = random.Random(2)
    for n in ('Rugbrød', 'Mælk', 'Batterier AA', 'Kaffe', 'Æbler', 'Elastikker', 'Pålæg', 'Havregryn', 'Tape', 'Lyspærer', 'Smør'):
        d.text((36, y), n, font=f, fill='#444', anchor='ls'); d.text((384, y), '%d,%02d' % (R.randrange(8, 60), R.choice((0, 50, 95))), font=f, fill='#444', anchor='rs'); y += 58
    d.line([(36, y), (384, y)], fill='#777', width=3); d.text((36, y + 60), 'Tak for besøget', font=f, fill='#444', anchor='ls'); return im
def menu():
    im = grain(Image.new('RGB', (900, 1300), '#b8352a'), 6, 0.08); d = ImageDraw.Draw(im)
    d.text((450, 220), 'PIZZA', font=arc(210, 900), fill='#fbe9c8', anchor='ms'); d.text((450, 310), 'Ring og bestil', font=inter(56, 'Medium'), fill='#fbe9c8', anchor='ms'); d.line([(90, 360), (810, 360)], fill='#fbe9c8', width=5)
    for i, n in enumerate(('Margherita', 'Vesuvio', 'Hawaii', 'Capricciosa', 'Pepperoni', 'Vegetar', 'Calzone', 'Kebab', 'Durum', 'Salat')):
        d.text((90, 460 + i * 80), '%d. %s' % (i + 1, n), font=inter(50, 'Medium'), fill='#fbe9c8', anchor='ls'); d.text((810, 460 + i * 80), str(65 + 5 * (i % 4)), font=inter(50, 'Medium'), fill='#fbe9c8', anchor='rs')
    return im
def battery(col):
    im = Image.new('RGB', (600, 640), '#16181b'); d = ImageDraw.Draw(im); d.rectangle([0, 0, 600, 170], fill=col)
    for x in (30, 330): d.text((x, 420), 'AA', font=arc(130, 900), fill='#f2f2f2', anchor='ls'); d.text((x, 490), '1,5 V  alkaline', font=inter(34, 'Medium'), fill='#d8d8d8', anchor='ls')
    d.text((30, 110), '+', font=arc(110, 900), fill='#16181b', anchor='ls'); return im
save(receipt(), 'receipt'); save(menu(), 'menu'); save(battery('#c98a3c'), 'batA'); save(battery('#3d9a56'), 'batB')
# place names on the big map: white on a navy pill (alpha), cut to the text; 1 px = 0.16 mm on the 10 x card
for k, t in (('lab_aal', 'Aalborg'), ('lab_aar', 'Aarhus'), ('lab_ode', 'Odense, 2 steder'), ('lab_kbh', 'København')):
    f = arc(150, 850); w = int(f.getlength(t)) + 130; im = Image.new('RGBA', (w, 230), (11, 26, 52, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([2, 2, w - 3, 227], 60, fill=(11, 26, 52, 255)); d.text((w // 2, 168), t, font=f, fill=(255, 255, 255, 255), anchor='ms'); save(im, k)
print('tex ->', sorted(os.listdir(OUT)))
