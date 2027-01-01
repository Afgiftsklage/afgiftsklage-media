# reels/28-et-bip/blender/tex.py: the small pictures on screens, card and papers of Reel 28 (run in the cloud: python3 tex.py).
# Our own generic screens: no company logo, name of a card system or copied layout. The two reader texts "På gensyn" (out)
# and "God fortsat rejse" (in) are the ones in the decision (26-0362, p. 4-6). Every amount and number is in facts.md.
import os, sys
from PIL import Image, ImageDraw, ImageFont
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, '..', '..', '..', 'pipeline3d', 'props'))
import textfit
OUT = os.path.join(H, 'tex'); os.makedirs(OUT, exist_ok=True)
FONT = os.path.join(H, '..', '..', '..', 'pipeline3d', 'longform', 'archivo.ttf')
def F(px, w=700):
    f = ImageFont.truetype(FONT, int(px))
    try: f.set_variation_by_axes([w, 100] if len(f.get_variation_axes()) > 1 else [w])
    except Exception: pass
    return f
INK, WHITE = '#0e1a28', '#ffffff'
def new(name, w, h, bg, mode='RGB'): im = Image.new(mode, (w, h), bg); return im, textfit.draw(im, name)
def text(d, x, y, s, px, col, w=700, anchor='mm'): d.text((x, y), s, font=F(px, w), fill=col, anchor=anchor)
def save(im, name): im.save(os.path.join(OUT, name + '.png'))
def card(d, cx, cy, s, col):
    w, h = s, s * 0.63; d.rounded_rectangle((cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), radius=s * 0.09, outline=col, width=int(s * 0.06))
    d.rectangle((cx - w * 0.36, cy - h * 0.2, cx - w * 0.14, cy + h * 0.06), fill=col)
    for i in range(3): r = s * (0.20 + i * 0.12); d.arc((cx + w * 0.60 - r, cy - r, cx + w * 0.60 + r, cy + r), -40, 40, fill=col, width=int(s * 0.05))
def grad(im, a, b):
    from PIL import ImageColor
    A, B = ImageColor.getrgb(a), ImageColor.getrgb(b); d = ImageDraw.Draw(im)
    for y in range(im.height): k = y / im.height; d.line([(0, y), (im.width, y)], fill=tuple(int(p + (q - p) * k) for p, q in zip(A, B)))
# the yellow reader's screen, 0.098 x 0.068 m: a pale light picture with a ring and an arrow, as in the decision's own photos (p. 5-6)
W, HH = 980, 680
def rdscr(name, bg, ring, lines, arrow):
    im, d = new(name, W, HH, bg); cx, cy, r = W / 2, 190, 128
    if arrow is None: card(d, cx - 45, cy, 250, INK)
    else:
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=ring, width=27); s = arrow; d.line([(cx - s * 62, cy), (cx + s * 56, cy)], fill=ring, width=27)
        d.line([(cx + s * 8, cy - 54), (cx + s * 62, cy), (cx + s * 8, cy + 54)], fill=ring, width=27, joint='curve')
    y = 480 if len(lines) == 1 else 430
    for l in lines: text(d, cx, y, l, 172 if len(lines) == 1 else 150, '#16211f', 800); y += 148
    save(im, name)
rdscr('rd.idle', '#d5e3e8', INK, ['Hold kortet', 'til læseren'], None)
rdscr('rd.out', '#d8e6ec', '#d2262b', ['På gensyn'], -1)
rdscr('rd.in', '#b9e6c4', '#0c7a40', ['God fortsat', 'rejse'], 1)
# the card mark on the glass below it (our own drawing of a card and waves)
im, d = new('mark', 512, 512, '#08090b'); d.rounded_rectangle((210, 230, 450, 385), 24, fill='#eef0f0')
for r in (90, 150, 210): d.arc((225 - r, 300 - r, 225 + r, 300 + r), 120, 262, fill='#eef0f0', width=30)
save(im, 'mark')
im, d = new('checkind', 600, 480, '#3f9b3c'); text(d, 300, 165, 'Check', 175, WHITE, 800); text(d, 300, 325, 'ind', 175, WHITE, 800); save(im, 'checkind')      # the green plate on the old post
im, d = new('station', 1160, 170, '#17181a'); text(d, 580, 84, 'Albani Torv', 120, WHITE, 700); save(im, 'station')
im, d = new('station.1', 1160, 170, '#17181a'); text(d, 580, 84, 'Vesterbro', 120, WHITE, 700); save(im, 'station.1')      # where he first got on (the decision, p. 2); only in the shot 'board'
im, d = new('plan', 420, 720, '#f4f3ee'); d.rectangle((0, 0, 420, 90), fill='#17181a')
import random as _r; _q = _r.Random(8)
for i in range(4):
    for j in range(9): d.rounded_rectangle((34 + i * 92, 130 + j * 62, 34 + i * 92 + _q.randint(50, 76), 146 + j * 62), 5, fill='#9aa0a4' if j % 3 else '#4a5157')
save(im, 'plan')
# the old blue stand's small display, 0.105 x 0.078 m
def small(name, bg, big, sub, tick):
    im, d = new(name, 640, 476, bg)
    if tick: d.line([(225, 165), (295, 235), (425, 90)], fill='#4df08f', width=44, joint='curve')
    else: card(d, 290, 160, 210, '#cfe4ff')
    text(d, 320, 320, big, 84, WHITE, 800); text(d, 320, 410, sub, 50, '#a9c8ee', 600); save(im, name)
small('old.idle', '#0b1c33', 'Hold kortet', 'til læseren', False); small('old.ok', '#0b2a1f', 'OK', 'God rejse', True)
# the inspector's terminal
def term(name, bg, band, L):
    im, d = new(name, 560, 760, bg); d.rectangle((0, 0, 560, 110), fill=band); text(d, 280, 56, 'Kontrol', 58, WHITE, 700); y = 300
    for s, px, col in L: text(d, 280, y, s, px, col, 800); y += px * 1.25
    save(im, name)
term('term.chk', '#10202e', '#1c3a55', [('Hold kortet', 78, '#cfe4ff'), ('til enheden', 78, '#cfe4ff')])
term('term.red', '#b3171c', '#7c0d11', [('Ikke', 128, WHITE), ('checket ind', 92, WHITE), ('', 60, WHITE), ('Kl. 10.24', 74, '#ffd9d6')])
# his card: a plain light travel card, our own (never the real design)
im, d = new('card', 1012, 638, '#dfe7ea'); grad(im, '#eef3f4', '#c3d3da'); d.rectangle((0, 470, 1012, 638), fill='#2e7f8c'); card(d, 200, 190, 210, '#2e5560'); text(d, 60, 555, 'Bus, tog og letbane', 66, WHITE, 700, 'lm'); save(im, 'card')
# the decision on the table (A5) and the fine
im, d = new('letter', 1050, 1485, '#f5f2ea'); text(d, 90, 130, 'Ankenævnets afgørelse', 70, INK, 800, 'lm'); text(d, 90, 215, 'Sag 26-0362', 52, '#4a5563', 600, 'lm'); d.line((90, 285, 960, 285), fill='#0e1a28', width=5)
text(d, 90, 370, 'Kontrolafgift', 56, '#4a5563', 600, 'lm'); text(d, 90, 500, '1.000 kr.', 170, INK, 900, 'lm'); text(d, 90, 640, 'FynBus, Odense Letbane', 56, INK, 700, 'lm')
import random; r = random.Random(3)
for i in range(8): d.rounded_rectangle((90, 760 + i * 62, 90 + r.randint(620, 870), 780 + i * 62), 9, fill='#c9c6bd')
save(im, 'letter')
# the price signs in the model
im, d = new('kr', 900, 330, '#fbf8ef'); d.rectangle((0, 0, 900, 330), outline=INK, width=14); text(d, 450, 168, '17,25 kr.', 190, INK, 900); save(im, 'kr')
for n, s in (('bip1', '1 bip'), ('bip2', '2 bip')): im, d = new(n, 600, 240, '#f6c419'); text(d, 300, 122, s, 160, INK, 900); save(im, n)
textfit.report()

# ---------- the street that passes outside the tram's windows: a soft strip of our own house colours, no real place
def outside():
    import random
    from PIL import Image, ImageDraw, ImageFilter
    rn = random.Random(28); W, H = 4096, 512; im = Image.new('RGB', (W, H), '#cfe0ee'); d = ImageDraw.Draw(im); x = 0
    while x < W:
        w = rn.randint(260, 420); c = rn.choice(['#c98d3c', '#a8503f', '#d8c39a', '#b9b3a6', '#8f6f5a']); top = rn.randint(20, 110); d.rectangle([x, top, x + w, 390], fill=c)
        for yy in range(top + 34, 300, 74):
            for xx in range(x + 28, x + w - 40, 62): d.rectangle([xx, yy, xx + 30, yy + 44], fill='#54606a')
        d.rectangle([x, 318, x + w, 390], fill='#4a4744'); d.rectangle([x + 20, 330, x + w - 20, 384], fill='#8f9aa0'); x += w + rn.choice([0, 0, 90])
    d.rectangle([0, 390, W, H], fill='#a7a49c')
    for i in range(16): cx = rn.randint(0, W); d.ellipse([cx - 60, 170, cx + 60, 310], fill='#5f8a45'); d.rectangle([cx - 5, 300, cx + 5, 392], fill='#5b4a3a')
    a = im.crop((0, 0, 200, H)); im.paste(a, (W - 200, 0)); im.filter(ImageFilter.GaussianBlur(5)).save(os.path.join(OUT, 'outside.png'))
if __name__ == '__main__': outside()
