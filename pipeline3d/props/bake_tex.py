# pipeline3d/props/bake_tex.py: draws the screen, label and pictogram images the props show (props.py) into tex/.
# Run in the cloud (needs Pillow); the PNGs are committed, so props.py needs no Pillow (Blender's Python on the PC has none).
#   python3 pipeline3d/props/bake_tex.py
# Every text is generic Danish (no brand names, no logos). A Reel that needs its own screen draws it the same way into
# its own tex/ folder and calls props.screen(prop, '<file>.png').
import os, math
from PIL import Image, ImageDraw, ImageFont
import textfit       # measures every text against its image: a text that runs off its paper fails the bake
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'tex'); os.makedirs(OUT, exist_ok=True)
FONT = os.path.join(HERE, '..', 'looktest', 'archivo.ttf')
def F(px): return ImageFont.truetype(FONT, int(px))

NAVY = (10, 22, 38); INK = (16, 22, 30); WHITE = (244, 246, 248); GREY = (150, 160, 172)
GREEN = (38, 178, 98); RED = (214, 52, 46); BLUE = (40, 120, 230); AMBER = (246, 196, 25)

def save(im, name):
    p = os.path.join(OUT, name + '.png'); im.save(p); print(p)

def ctext(d, cx, y, s, f, fill):
    w = d.textlength(s, font=f); d.text((cx - w / 2, y), s, font=f, fill=fill)

def card_icon(d, cx, cy, s, col, waves=True):
    """a card with contactless waves: the pictogram every reader in Denmark shows (generic, not any one system's)"""
    w, h = s, s * 0.63
    d.rounded_rectangle((cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), radius=s * 0.08, outline=col, width=max(2, int(s * 0.06)))
    d.rectangle((cx - w * 0.36, cy - h * 0.18, cx - w * 0.14, cy + h * 0.06), fill=col)
    if waves:
        for i in range(3):
            r = s * (0.22 + i * 0.13)
            d.arc((cx + w * 0.62 - r, cy - r, cx + w * 0.62 + r, cy + r), -40, 40, fill=col, width=max(2, int(s * 0.05)))

def reader_screen(name, band, title, sub, icon='card', w=400, h=300):
    """the small colour display on a check-in reader: a coloured status band, one big line, one small line"""
    im = Image.new('RGB', (w, h), NAVY); d = textfit.draw(im, name)
    if band: d.rectangle((0, 0, w, h * 0.30), fill=band)
    ctext(d, w / 2, h * 0.05, title, F(h * 0.17), WHITE)
    if icon == 'card': card_icon(d, w / 2, h * 0.60, w * 0.30, WHITE)
    elif icon == 'tick':
        d.line([(w * 0.40, h * 0.60), (w * 0.48, h * 0.70), (w * 0.62, h * 0.46)], fill=GREEN, width=int(h * 0.05), joint='curve')
    elif icon == 'cross':
        for a, b in (((0.42, 0.46), (0.58, 0.72)), ((0.58, 0.46), (0.42, 0.72))):
            d.line([(w * a[0], h * a[1]), (w * b[0], h * b[1])], fill=RED, width=int(h * 0.05))
    ctext(d, w / 2, h * 0.82, sub, F(h * 0.09), GREY if not band else WHITE)
    save(im, name)

def touch_screen(name, title, sub, band=None, w=480, h=800):
    """portrait touch screen of the newer slim check-in stand (one stand for check-in and check-out)"""
    im = Image.new('RGB', (w, h), (12, 16, 22)); d = textfit.draw(im, name)
    if band: d.rectangle((0, 0, w, h * 0.16), fill=band)
    ctext(d, w / 2, h * 0.045, title, F(h * 0.06), WHITE)
    card_icon(d, w / 2 - w * 0.46 * 0.30, h * 0.42, w * 0.46, WHITE)     # card + waves centred as one group (the waves ran off the right edge)
    ctext(d, w / 2, h * 0.62, sub, F(h * 0.04), GREY)
    for i, (lab, col) in enumerate((('Check ind', GREEN), ('Check ud', RED))):
        x0 = w * 0.08 + i * w * 0.44; d.rounded_rectangle((x0, h * 0.76, x0 + w * 0.40, h * 0.88), radius=18, fill=col)
        ctext(d, x0 + w * 0.20, h * 0.795, lab, F(h * 0.04), WHITE)
    ctext(d, w / 2, h * 0.93, 'English  ·  Deutsch', F(h * 0.028), GREY)
    save(im, name)

def label(name, text, bg, fg=WHITE, w=512, h=128, size=0.56):
    im = Image.new('RGB', (w, h), bg); d = textfit.draw(im, name)
    f = F(h * size); tw = d.textlength(text, font=f); d.text(((w - tw) / 2, h * (0.5 - size * 0.62)), text, font=f, fill=fg)
    save(im, name)

def machine_home():
    w, h = 1024, 768
    im = Image.new('RGB', (w, h), (236, 239, 242)); d = textfit.draw(im, 'machine_home')
    d.rectangle((0, 0, w, 110), fill=NAVY); d.text((48, 26), 'Køb billet', font=F(58), fill=WHITE)
    d.text((w - 250, 40), '14:32', font=F(40), fill=GREY)
    items = [('Enkeltbillet', 'Voksen · 2 zoner'), ('Børnebillet', '0-15 år'), ('Pensionist', 'Med rabat'),
             ('Hund / cykel', 'Tillægsbillet'), ('Døgnbillet', '24 timer'), ('Flere zoner', 'Vælg rejse')]
    for i, (a, b) in enumerate(items):
        cx, cy = 48 + (i % 2) * 476, 150 + (i // 2) * 170
        d.rounded_rectangle((cx, cy, cx + 452, cy + 146), radius=22, fill=WHITE if i else BLUE, outline=(205, 212, 220), width=3)
        d.text((cx + 30, cy + 26), a, font=F(46), fill=WHITE if not i else INK); d.text((cx + 30, cy + 88), b, font=F(28), fill=(220, 232, 250) if not i else (96, 106, 118))
    d.rectangle((0, h - 70, w, h), fill=(214, 220, 226)); d.text((48, h - 56), 'English   Deutsch   Hjælp', font=F(32), fill=(70, 80, 92))
    save(im, 'machine_home')

def machine_pay():
    w, h = 1024, 768
    im = Image.new('RGB', (w, h), (236, 239, 242)); d = textfit.draw(im, 'machine_pay')
    d.rectangle((0, 0, w, 110), fill=NAVY); d.text((48, 26), 'Betal', font=F(58), fill=WHITE)
    d.text((48, 170), 'Enkeltbillet, voksen', font=F(52), fill=INK); d.text((48, 250), '2 zoner', font=F(36), fill=(96, 106, 118))
    d.text((w - 330, 190), '24,00 kr.', font=F(64), fill=INK)
    d.rounded_rectangle((48, 380, w - 48, 560), radius=26, fill=WHITE, outline=(205, 212, 220), width=3)
    card_icon(d, 160, 470, 130, BLUE); d.text((330, 440), 'Hold kortet mod terminalen', font=F(40), fill=INK)
    d.rounded_rectangle((48, 620, 340, 720), radius=22, fill=(214, 220, 226)); d.text((110, 645), 'Tilbage', font=F(38), fill=INK)
    save(im, 'machine_pay')

def machine_header():
    """the lit header strip: a ticket pictogram and one generic word, white on navy"""
    w, h = 1024, 200
    im = Image.new('RGB', (w, h), NAVY); d = textfit.draw(im, 'machine_header')
    x, y = 70, 50; d.rounded_rectangle((x, y, x + 150, y + 100), radius=12, outline=WHITE, width=8)
    for i in range(5): d.ellipse((x + 104, y + 10 + i * 18, x + 112, y + 18 + i * 18), fill=WHITE)
    d.line([(x + 24, y + 34), (x + 84, y + 34)], fill=WHITE, width=8)
    d.line([(x + 24, y + 62), (x + 70, y + 62)], fill=WHITE, width=8)
    d.text((280, 42), 'Billetter', font=F(108), fill=WHITE)
    save(im, 'machine_header')

def terminal_lcd():
    w, h = 256, 128
    im = Image.new('RGB', (w, h), (150, 178, 130)); d = textfit.draw(im, 'terminal_lcd')
    d.text((14, 16), 'INDSÆT ELLER', font=F(30), fill=(28, 40, 26)); d.text((14, 62), 'HOLD KORT', font=F(30), fill=(28, 40, 26))
    save(im, 'terminal_lcd')

def scanner_screen(name, band, title, lines):
    w, h = 360, 640
    im = Image.new('RGB', (w, h), (240, 242, 245)); d = textfit.draw(im, name)
    d.rectangle((0, 0, w, 40), fill=(30, 34, 40)); d.text((14, 6), '09:41', font=F(24), fill=WHITE); d.text((w - 70, 6), '▮▮▮', font=F(22), fill=WHITE)
    d.rectangle((0, 40, w, 200), fill=band); ctext(d, w / 2, 82, title, F(64), WHITE)
    for i, (a, b) in enumerate(lines):
        y = 230 + i * 92; d.text((24, y), a, font=F(24), fill=(110, 118, 128)); d.text((24, y + 30), b, font=F(36), fill=INK)
        d.line([(24, y + 80), (w - 24, y + 80)], fill=(215, 220, 226), width=2)
    d.rounded_rectangle((24, h - 92, w - 24, h - 24), radius=16, fill=(30, 34, 40)); ctext(d, w / 2, h - 80, 'Scan igen', F(34), WHITE)
    save(im, name)

def scanner_scan():
    w, h = 360, 640
    im = Image.new('RGB', (w, h), (18, 22, 28)); d = textfit.draw(im, 'scanner_scan')
    d.rectangle((0, 0, w, 40), fill=(30, 34, 40)); d.text((14, 6), '09:41', font=F(24), fill=WHITE)
    ctext(d, w / 2, 90, 'Scan billet', F(46), WHITE)
    d.rounded_rectangle((60, 190, w - 60, 430), radius=16, outline=(90, 200, 255), width=6)
    d.line([(70, 310), (w - 70, 310)], fill=(255, 60, 50), width=4)
    ctext(d, w / 2, 470, 'QR-kode, kort eller telefon', F(24), GREY)
    save(im, 'scanner_scan')

if __name__ == '__main__':
    reader_screen('reader_idle', None, 'Hold kortet her', 'Check ind / Check ud')
    reader_screen('reader_in', GREEN, 'Check ind', 'God rejse', icon='tick')
    reader_screen('reader_out', RED, 'Check ud', 'Tak for rejsen', icon='tick')
    reader_screen('reader_error', (200, 120, 20), 'Prøv igen', 'Hold kortet stille', icon='cross')
    touch_screen('touch_idle', 'Hold kortet her', 'Kort eller telefon')
    touch_screen('touch_in', 'Check ind OK', 'God rejse', band=GREEN)
    label('label_in', 'ind', (20, 120, 210)); label('label_out', 'ud', (200, 40, 40)); label('label_both', 'ind / ud', (20, 120, 210))
    machine_home(); machine_pay(); machine_header(); terminal_lcd()
    scanner_scan()
    scanner_screen('scanner_ok', GREEN, 'Gyldig', [('Billet', 'Voksen, 2 zoner'), ('Gyldig til', '10:15'), ('Kontrolleret', '09:41')])
    scanner_screen('scanner_bad', RED, 'Ikke gyldig', [('Billet', 'Ingen gyldig billet'), ('Check ind', 'Ikke fundet'), ('Kontrolleret', '09:41')])
    paths = sorted(os.path.join(OUT, f) for f in os.listdir(OUT) if f.endswith('.png'))
    textfit.sheet(paths, os.path.join(HERE, 'test', 'tex_sheet.jpg'))
    bad = textfit.report(strict=False)          # a text outside its image...
    cut = textfit.check_files(paths, strict=False)   # ...or anything else cut off by an image edge fails the bake
    if bad or cut: raise SystemExit(1)
