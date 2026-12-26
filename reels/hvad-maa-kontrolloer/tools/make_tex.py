# make_tex.py : every picture the Blender build shows, drawn once into blender/tex/*.png (Blender never draws text).
#   python3 tools/make_tex.py
# - the inspector's terminal (the Reel's one object): the name field empty / being typed / searched / found, the
#   camera view, the saved photo, the amount; a tool row of four symbols (ID, register, photo, phone) that light up
#   one by one in the rules part
# - the bus reader: idle, and "check-in refused, balance too low" (decision 25-0340: the screen showed a balance of 20 kr.)
# - a blank ID card (a silhouette, blurred lines, NO readable data, no flag, crown or real layout), a paper ticket
#   with blurred print, a phone with a call screen (not calling), the rule sheet (our own summary of pkt. 2.7.4)
# - the table: the decision as a plain letter (true facts of case 25-0340, our own layout, no logo), the slip, and a
#   plain complaint form on a phone with the text being written
# Nothing here carries a logo, a real name, a CPR number or a real document's layout.
import os, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'blender', 'tex'); os.makedirs(OUT, exist_ok=True)
ARC = os.path.join(HERE, '..', '..', '..', 'pipeline3d', 'longform', 'archivo.ttf')
def arc(size, wght=800):
    f = ImageFont.truetype(ARC, size)
    try: f.set_variation_by_axes([wght, 100])
    except Exception:
        try: f.set_variation_by_axes([wght])
        except Exception: pass
    return f
INK, PAPER, LOSE, MUTED, SIGNAL, WIN = '#142030', '#f4f0e6', '#ea4b3c', '#55606d', '#f6c419', '#35c27a'
UI, UI2, LINE, DIM, WHITE = '#0b1626', '#13233a', '#2a3d58', '#8493a8', '#f2f5f9'
def save(im, name): im.save(os.path.join(OUT, name + '.png')); print(name, im.size)

def paper(w, h, tint=PAPER, seed=1):
    """paper with grain and a faint light falloff: printed matter, not a flat panel (Mads 21 Dec 2026)"""
    im = Image.new('RGB', (w, h), tint); px = im.load()
    base = Image.new('RGB', (1, 1), tint).getpixel((0, 0))
    noise = Image.effect_noise((w // 2, h // 2), 9).resize((w, h)).load()
    for y in range(h):
        k = 1.025 - 0.05 * y / h
        for x in range(w):
            n = (noise[x, y] - 128) / 128.0 * 0.025
            px[x, y] = tuple(max(0, min(255, int(c * (k + n)))) for c in base)
    return im
WORDS = 'kontrol af billet og kort sker i bus tog og metro passageren skal på forlangende vise gyldig rejsehjemmel ved kontrol kan der udstedes en kontrolafgift som betales til selskabet klage sendes skriftligt inden fristen'.split()
def fine(d, x, y, w, n, font, col, R, gap=None):
    """n lines of small real words (fine print), never grey bars"""
    gap = gap or int(font.size * 1.45)
    for i in range(n):
        s = ''
        while d.textlength(s + ' ' + R.choice(WORDS), font=font) < w * (0.72 + 0.28 * R.random()): s = (s + ' ' + R.choice(WORDS)).strip()
        d.text((x, y + i * gap), s, font=font, fill=col)
    return y + n * gap
def blur_text(im, box, text, font, col, r=5):
    """a line of real letters blurred past reading: reads as hidden personal data, not as a placeholder"""
    x0, y0, x1, y1 = box
    t = Image.new('RGBA', (x1 - x0, y1 - y0), (0, 0, 0, 0)); ImageDraw.Draw(t).text((6, (y1 - y0) // 2), text, font=font, fill=col, anchor='lm')
    t = t.filter(ImageFilter.GaussianBlur(r)); im.paste(t, (x0, y0), t)
def person(d, cx, cy, s, col):
    """a plain head-and-shoulders silhouette"""
    d.ellipse([cx - 0.30 * s, cy - 0.62 * s, cx + 0.30 * s, cy - 0.02 * s], fill=col)
    d.pieslice([cx - 0.62 * s, cy + 0.08 * s, cx + 0.62 * s, cy + 1.25 * s], 180, 360, fill=col)

# ---------- the terminal ----------
TW, TH = 592, 800
def icon(d, kind, cx, cy, s, col):
    w = max(3, int(s * 0.11))
    if kind == 'id':
        d.rounded_rectangle([cx - s, cy - 0.66 * s, cx + s, cy + 0.66 * s], int(s * 0.18), outline=col, width=w)
        person(d, cx - 0.48 * s, cy + 0.12 * s, 0.42 * s, col)
        for i in range(3): d.line([(cx + 0.08 * s, cy - 0.28 * s + i * 0.28 * s), (cx + 0.72 * s, cy - 0.28 * s + i * 0.28 * s)], fill=col, width=w)
    elif kind == 'reg':
        d.ellipse([cx - 0.72 * s, cy - 0.8 * s, cx + 0.38 * s, cy + 0.3 * s], outline=col, width=w)
        d.line([(cx + 0.24 * s, cy + 0.18 * s), (cx + 0.86 * s, cy + 0.8 * s)], fill=col, width=int(w * 1.5))
    elif kind == 'photo':
        d.rounded_rectangle([cx - s, cy - 0.56 * s, cx + s, cy + 0.72 * s], int(s * 0.18), outline=col, width=w)
        d.rectangle([cx - 0.42 * s, cy - 0.78 * s, cx + 0.1 * s, cy - 0.54 * s], fill=col)
        d.ellipse([cx - 0.36 * s, cy - 0.28 * s, cx + 0.36 * s, cy + 0.44 * s], outline=col, width=w)
    elif kind == 'phone':
        d.rounded_rectangle([cx - 0.5 * s, cy - 0.9 * s, cx + 0.5 * s, cy + 0.9 * s], int(s * 0.16), outline=col, width=w)
        d.line([(cx - 0.16 * s, cy + 0.66 * s), (cx + 0.16 * s, cy + 0.66 * s)], fill=col, width=w)
        for i, r in enumerate((0.24, 0.44)): d.arc([cx + 0.62 * s - r * s, cy - 0.5 * s - r * s, cx + 0.62 * s + r * s, cy - 0.5 * s + r * s], 300, 60, fill=col, width=w)
KINDS = ['id', 'reg', 'photo', 'phone']
def term(name, lit=0, body=None, head='Kontrol', head_col=UI2):
    im = Image.new('RGB', (TW, TH), UI); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, TW, 96], fill=head_col)
    d.text((34, 50), head, font=arc(40, 800), fill=WHITE, anchor='lm')
    for i in range(3): d.rounded_rectangle([TW - 110 + i * 26, 60 - 9 * (i + 1), TW - 94 + i * 26, 64], 3, fill=DIM)   # signal bars
    if body: body(im, d)
    # the tool row: four symbols, lit ones in the signal yellow with a tick
    d.line([(0, TH - 150), (TW, TH - 150)], fill=LINE, width=3)
    for i, k in enumerate(KINDS):
        cx = 74 + i * 148; on = i < lit
        icon(d, k, cx, TH - 84, 34, SIGNAL if on else '#3d506c')
        if on:
            d.ellipse([cx + 26, TH - 132, cx + 62, TH - 96], fill=WIN)
            d.line([(cx + 35, TH - 114), (cx + 42, TH - 106), (cx + 54, TH - 122)], fill=UI, width=5)
    save(im, name)
def field(d, y, label, value=None, cursor=False, masked=0, note=None, note_col=DIM):
    d.text((34, y), label, font=arc(30, 600), fill=DIM)
    d.rounded_rectangle([30, y + 44, TW - 30, y + 128], 12, fill='#f2f5f9')
    x = 52
    for i in range(masked):
        if i == 5: x += 22; continue                                         # the gap between first and last name
        d.ellipse([x, y + 76, x + 20, y + 96], fill=INK); x += 31
    if value: d.text((52, y + 86), value, font=arc(40, 700), fill=INK, anchor='lm')
    if cursor: d.rectangle([x + 2, y + 60, x + 7, y + 112], fill=INK)
    if note: d.text((34, y + 146), note, font=arc(28, 600), fill=note_col)
def name_body(masked=0, cursor=False, note=None, note_col=DIM, bar=None):
    def body(im, d):
        d.text((34, 150), 'Hvem er passageren?', font=arc(44, 800), fill=WHITE)
        field(d, 236, 'Navn', cursor=cursor, masked=masked, note=note, note_col=note_col)
        if bar is not None:
            d.rounded_rectangle([30, 446, TW - 30, 462], 8, fill=LINE)
            d.rounded_rectangle([30, 446, 30 + int((TW - 60) * bar), 462], 8, fill=SIGNAL)
    return body
for lit in (0, 1, 3, 4):
    for c in (0, 1): term('term.n%dc%d' % (lit, c), lit, name_body(cursor=bool(c)))
for i, m in enumerate((4, 9, 14)): term('term.t%d' % (i + 1), 1, name_body(masked=m, cursor=True))
for i, b in enumerate((0.25, 0.6, 0.95)): term('term.s%d' % (i + 1), 1, name_body(masked=14, note='Søger i CPR-registret …', bar=b))
term('term.found', 2, name_body(masked=14, note='Fundet i CPR-registret', note_col=WIN, bar=1.0))
def cam_body(im, d):
    d.rectangle([0, 96, TW, TH - 150], fill='#05080d')
    d.text((TW // 2, 150), 'Foto af ID og billet', font=arc(34, 700), fill=WHITE, anchor='mm')
    x0, y0, x1, y1 = 60, 210, TW - 60, TH - 210; L = 56
    for (x, y, sx, sy) in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        d.line([(x, y), (x + sx * L, y)], fill=SIGNAL, width=7); d.line([(x, y), (x, y + sy * L)], fill=SIGNAL, width=7)
    d.ellipse([TW // 2 - 9, (y0 + y1) // 2 - 9, TW // 2 + 9, (y0 + y1) // 2 + 9], outline=DIM, width=3)
term('term.cam', 2, cam_body, head='Kamera')
def photo_body(im, d):
    d.text((34, 150), 'Foto gemt', font=arc(44, 800), fill=WHITE)
    d.rounded_rectangle([60, 226, TW - 60, 560], 14, fill='#dfe5ec')
    d.rounded_rectangle([92, 262, 330, 412], 12, fill='#f6f3ea', outline='#a9b4c2', width=3)     # the ID card, small
    person(d, 150, 346, 40, '#9aa5b4')
    for i in range(3): d.line([(206, 306 + i * 30), (306, 306 + i * 30)], fill='#b9c2ce', width=8)
    d.rounded_rectangle([372, 250, 500, 470], 8, fill='#fbfaf5', outline='#a9b4c2', width=3)     # the ticket, small
    for i in range(4): d.line([(390, 286 + i * 26), (482, 286 + i * 26)], fill='#b9c2ce', width=7)
    d.rectangle([404, 396, 468, 452], fill='#8f99a8')
    d.ellipse([TW - 150, 486, TW - 86, 550], fill=WIN); d.line([(TW - 134, 518), (TW - 122, 532), (TW - 100, 504)], fill=UI, width=8)
term('term.photo', 3, photo_body, head='Kamera')
def fee_body(im, d):
    d.text((34, 156), 'Kontrolafgift', font=arc(54, 800), fill=WHITE)
    d.text((34, 300), '1.000 kr.', font=arc(104, 900), fill=SIGNAL, anchor='lm')
    d.line([(34, 392), (TW - 34, 392)], fill=LINE, width=3)
    d.text((34, 420), 'Årsag', font=arc(28, 600), fill=DIM); d.text((34, 458), 'Ingen gyldig billet', font=arc(38, 700), fill=WHITE)
    d.text((34, 530), 'Selskab', font=arc(28, 600), fill=DIM); d.text((34, 568), 'Midttrafik', font=arc(38, 700), fill=WHITE)
term('term.fee', 0, fee_body, head='Udstedt', head_col='#b3372b')

# ---------- the bus reader (86 x 64 mm display) ----------
def reader(name, low):
    im = Image.new('RGB', (400, 300), UI); d = ImageDraw.Draw(im)
    if not low:
        d.text((200, 62), 'Hold kortet her', font=arc(46, 800), fill=WHITE, anchor='mm')
        d.rounded_rectangle([120, 120, 250, 204], 10, outline=WHITE, width=7); d.rectangle([138, 146, 168, 164], fill=WHITE)
        for i, r in enumerate((16, 30, 44)): d.arc([262 - r, 162 - r, 262 + r, 162 + r], 310, 50, fill=WHITE, width=6)
        d.text((200, 258), 'Check ind', font=arc(30, 700), fill=DIM, anchor='mm')
    else:
        d.rectangle([0, 0, 400, 92], fill=LOSE)
        d.text((200, 48), 'Check ind afvist', font=arc(42, 800), fill=WHITE, anchor='mm')
        d.text((200, 150), 'For lav saldo', font=arc(48, 800), fill=WHITE, anchor='mm')
        d.text((200, 214), 'Saldo 20 kr.', font=arc(34, 700), fill=SIGNAL, anchor='mm')
        d.text((200, 262), 'Minimum 25 kr.', font=arc(26, 600), fill=DIM, anchor='mm')
    save(im, name)
reader('reader.idle', False); reader('reader.low', True)

# ---------- the travel card in his hand: a plain light card, no name ----------
def card():
    im = Image.new('RGBA', (856, 540), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, 855, 539], 44, fill='#e9edf1')
    d.rounded_rectangle([0, 0, 855, 539], 44, outline='#c4ccd6', width=4)
    d.rounded_rectangle([56, 60, 800, 150], 20, fill='#2f6f8f')
    d.text((84, 105), 'Kort til bus, tog og metro', font=arc(40, 700), fill='#eef4f8', anchor='lm')
    for i, r in enumerate((26, 48, 70)): d.arc([700 - r, 330 - r, 700 + r, 330 + r], 310, 50, fill='#9aa7b6', width=10)
    d.text((60, 470), 'Personligt', font=arc(34, 600), fill='#7b8898', anchor='lm')
    save(im, 'card')
card()

# ---------- the blank ID card (rules part): no readable data, not a real layout ----------
def idcard():
    im = Image.new('RGB', (856, 540), '#eef0ea'); d = ImageDraw.Draw(im)
    R = random.Random(4)
    for i in range(46):                                                     # a faint guilloche: plain security-print feel
        y = 20 + i * 11; pts = [(x, y + 7 * __import__('math').sin(x / 46.0 + i * 0.5)) for x in range(0, 857, 8)]
        d.line(pts, fill='#dfe5e0' if i % 2 else '#e4e2d6', width=2)
    d.rounded_rectangle([44, 96, 300, 444], 18, fill='#c9d0d8'); person(d, 172, 300, 98, '#8b97a6')
    d.text((340, 96), 'ID', font=arc(92, 900), fill='#2b3a4f')
    f = arc(40, 700)
    for i, s in enumerate(('Mmmm Mmmmmmmm', '00.00.0000', 'Mmmmmmm 00', '000000 0000')): blur_text(im, (336, 216 + i * 62, 800, 216 + i * 62 + 56), s, f, '#3a4658', r=6)
    d.rounded_rectangle([640, 60, 800, 170], 14, fill='#d9c98f'); d.line([(640, 115), (800, 115)], fill='#b7a56a', width=3); d.line([(720, 60), (720, 170)], fill='#b7a56a', width=3)
    im = im.convert('RGBA'); m = Image.new('L', im.size, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, 855, 539], 44, fill=255); im.putalpha(m)
    save(im, 'idcard')
idcard()

# ---------- the paper ticket (rules part): print blurred past reading ----------
def ticket():
    w, h = 480, 840
    im = paper(w, h, '#fbf8ef', 7); d = ImageDraw.Draw(im); R = random.Random(9)
    d.text((40, 44), 'Billet', font=arc(64, 900), fill=INK)
    d.line([(40, 136), (w - 40, 136)], fill='#9aa3ad', width=3)
    f = arc(34, 700)
    for i, s in enumerate(('Mmmmmm 0 mmmmm', '00.00.0000 00:00', 'Mmmmm 000', '00 mm.')): blur_text(im, (36, 160 + i * 64, w - 30, 160 + i * 64 + 58), s, f, INK, r=5)
    q = Image.new('L', (26, 26), 255); qp = q.load()
    for y in range(26):
        for x in range(26): qp[x, y] = 0 if R.random() < 0.48 else 255
    q = q.resize((286, 286), Image.NEAREST).filter(ImageFilter.GaussianBlur(4.5))                 # a code-like block, not a code
    im.paste(Image.merge('RGB', (q, q, q)), (97, 450))
    d.line([(40, 772), (w - 40, 772)], fill='#9aa3ad', width=3)
    save(im, 'ticket')
ticket()

# ---------- the phone beside the terminal (rules part): dark, then a call screen that waits ----------
PW, PH = 414, 874
def phone(name, lit):
    im = Image.new('RGB', (PW, PH), '#04070b'); d = ImageDraw.Draw(im)
    if lit:
        for y in range(PH): d.line([(0, y), (PW, y)], fill=(10 + y // 60, 20 + y // 40, 36 + y // 30))
        d.ellipse([PW // 2 - 78, 150, PW // 2 + 78, 306], fill='#22344d'); person(d, PW // 2, 236, 62, '#8493a8')
        d.text((PW // 2, 372), 'Politiet', font=arc(58, 800), fill=WHITE, anchor='mm')
        d.text((PW // 2, 432), 'Ring op?', font=arc(32, 600), fill=DIM, anchor='mm')
        d.ellipse([PW // 2 - 62, 640, PW // 2 + 62, 764], fill=WIN)
        d.arc([PW // 2 - 30, 672, PW // 2 + 30, 732], 20, 160, fill=WHITE, width=12)
        d.ellipse([PW // 2 - 36, 690, PW // 2 - 14, 712], fill=WHITE); d.ellipse([PW // 2 + 14, 690, PW // 2 + 36, 712], fill=WHITE)
    save(im, name)
phone('rphone.off', False); phone('rphone.on', True)

# ---------- the rule sheet (our own summary; the four things all stand in pkt. 2.7.4) ----------
def sheet():
    w, h = 1000, 1414
    im = paper(w, h, '#f6f3ea', 3); d = ImageDraw.Draw(im); R = random.Random(11)
    d.text((80, 84), 'Fælles landsdækkende rejseregler', font=arc(46, 800), fill=INK)
    d.line([(80, 158), (w - 80, 158)], fill=INK, width=4)
    d.text((80, 192), '2.7.4', font=arc(84, 900), fill=INK); d.text((300, 216), 'Kontrol af billet og ID', font=arc(46, 700), fill=INK)
    y = fine(d, 80, 318, w - 160, 3, arc(26, 500), '#59626e', R)
    rows = [('id', 'Du skal vise ID'), ('reg', 'Opslag i CPR-registret'), ('photo', 'Foto af ID og billet'), ('phone', 'Politiet kan tilkaldes')]
    y += 30
    for n, (k, s) in enumerate(rows):
        d.rounded_rectangle([70, y, w - 70, y + 132], 18, fill='#f6c419')
        icon(d, k, 148, y + 66, 40, INK); d.text((236, y + 66), s, font=arc(54, 800), fill=INK, anchor='lm')
        y += 132 + 24
        if n < len(rows) - 1: y = fine(d, 80, y, w - 160, 2, arc(26, 500), '#59626e', R) + 28   # nothing under the last row: the page ends there
    save(im, 'sheet')
sheet()

# ---------- the table: the decision (true facts of case 25-0340, plain layout), the slip ----------
def letter():
    w, h = 1000, 1300
    im = paper(w, h, '#f7f5ee', 5); d = ImageDraw.Draw(im); R = random.Random(21)
    d.text((80, 90), 'Ankenævnet for Bus, Tog og Metro', font=arc(40, 700), fill=INK)
    d.text((80, 150), 'Sag 25-0340 · 22. april 2026', font=arc(30, 500), fill='#59626e')
    d.text((80, 250), 'Afgørelse', font=arc(92, 900), fill=INK)
    y = fine(d, 80, 386, w - 160, 3, arc(27, 500), '#59626e', R) + 34
    for lab, val in (('Selskab', 'Midttrafik'), ('Kontrolafgift', '1.000 kr.')):
        d.text((80, y), lab, font=arc(30, 600), fill='#59626e'); d.text((80, y + 40), val, font=arc(78 if 'kr' in val else 60, 900 if 'kr' in val else 800), fill=INK); y += 150
    y += 6
    d.rounded_rectangle([70, y, w - 70, y + 150], 20, fill='#dff3e7', outline=WIN, width=5)
    d.ellipse([100, y + 35, 180, y + 115], fill=WIN); d.line([(120, y + 76), (136, y + 94), (162, y + 58)], fill='#ffffff', width=10)
    d.text((210, y + 75), 'Midttrafik får medhold', font=arc(54, 800), fill=INK, anchor='lm')
    y = fine(d, 80, y + 200, w - 160, 4, arc(27, 500), '#59626e', R)
    save(im, 'letter')
letter()
def slip():
    w, h = 600, 840
    im = paper(w, h, '#f4f0e6', 2); d = ImageDraw.Draw(im); R = random.Random(31)
    d.text((40, 40), 'KONTROLAFGIFT', font=arc(54, 900), fill=INK)
    d.line([(40, 116), (w - 40, 116)], fill=INK, width=4)
    d.text((40, 150), '1.000 kr.', font=arc(118, 900), fill=INK)
    rows = [('Selskab', 'Midttrafik'), ('Linje', 'Bus 100'), ('Dato', '10. juni 2025'), ('Årsag', 'Ingen gyldig billet')]
    y = 330
    for lab, val in rows:
        d.text((40, y), lab, font=arc(26, 600), fill='#59626e'); d.text((40, y + 32), val, font=arc(40, 800), fill=INK); y += 98
    for x in range(40, w - 40, 13): d.line([(x, y + 4), (x + 5, y + 4)], fill='#9aa3ad', width=3)
    fine(d, 40, y + 26, w - 80, 2, arc(22, 500), '#59626e', R)
    save(im, 'slip')
slip()

# ---------- the phone at the table: a plain complaint form, the text being written ----------
TEXT = 'Jeg klager over kontrolafgiften fra bus 100 den 10. juni. Jeg mener, at afgiften er forkert, fordi'
def form(name, nchars, cursor=True):
    im = Image.new('RGB', (PW, PH), '#f3f5f8'); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, PW, 96], fill='#ffffff'); d.line([(0, 96), (PW, 96)], fill='#d7dde5', width=2)
    d.text((PW // 2, 56), 'Klage over kontrolafgift', font=arc(27, 800), fill=INK, anchor='mm')
    d.text((26, 128), 'Til', font=arc(21, 600), fill='#6b7787'); d.rounded_rectangle([22, 158, PW - 22, 212], 10, fill='#ffffff', outline='#cfd6df', width=2)
    d.text((38, 185), 'Midttrafik, kundecenter', font=arc(24, 700), fill=INK, anchor='lm')
    d.text((26, 240), 'Beskriv din klage', font=arc(21, 600), fill='#6b7787')
    d.rounded_rectangle([22, 270, PW - 22, 600], 10, fill='#ffffff', outline='#2f6f8f', width=3)
    f = arc(25, 500); words = TEXT[:nchars].split(' '); x, y = 38, 290; lx, ly = x, y
    for wd in words:
        wl = d.textlength(wd + ' ', font=f)
        if x + wl > PW - 34: x = 38; y += 36
        d.text((x, y), wd, font=f, fill=INK); x += wl; lx, ly = x - d.textlength(' ', font=f), y
    if cursor: d.rectangle([lx + 2, ly + 2, lx + 5, ly + 30], fill='#2f6f8f')
    d.rounded_rectangle([22, 626, PW - 22, 690], 14, fill='#142030'); d.text((PW // 2, 658), 'Send klage', font=arc(26, 800), fill='#ffffff', anchor='mm')
    kb = '#d3d8df'; d.rectangle([0, 716, PW, PH], fill=kb)                                        # a plain keyboard
    for r, keys in enumerate(('qwertyuiopå', 'asdfghjklæø', 'zxcvbnm')):
        kw = 33; x0 = (PW - len(keys) * (kw + 4)) // 2
        for i, ch in enumerate(keys):
            d.rounded_rectangle([x0 + i * (kw + 4), 730 + r * 46, x0 + i * (kw + 4) + kw, 730 + r * 46 + 40], 6, fill='#ffffff')
            d.text((x0 + i * (kw + 4) + kw // 2, 750 + r * 46), ch, font=arc(21, 500), fill=INK, anchor='mm')
    d.rounded_rectangle([96, 824, PW - 96, 862], 6, fill='#ffffff')
    save(im, name)
STEPS = [0, 16, 31, 47, 62, 78, len(TEXT)]
for i, n in enumerate(STEPS): form('form.%d' % i, n)
