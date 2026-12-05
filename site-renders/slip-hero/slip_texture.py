# The printed face of our generic example kontrolafgift slip (no company name, no logo).
# Same fields and values as the explorable slip on the front page. Output: slip_tex.png (RGBA, perforated top edge in alpha).
import os, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
D = os.path.dirname(os.path.abspath(__file__))
W, H = 1200, 2100
PAPER = (246, 200, 40)          # slip yellow, a touch warmer than the site's #f6c419 so it reads as paper under light
INK = (24, 30, 40)
img = Image.new('RGBA', (W, H), PAPER + (255,))
d = ImageDraw.Draw(img)
black = ImageFont.truetype(os.path.join(D, 'archivo-black.ttf'), 104)
semi = ImageFont.truetype(os.path.join(D, 'archivo-semi.ttf'), 34)
semis = ImageFont.truetype(os.path.join(D, 'archivo-semi.ttf'), 30)
mono = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf', 44)

# paper fibre: faint noise so the light has something to catch
random.seed(4)
noise = Image.new('L', (W // 4, H // 4))
noise.putdata([random.randint(118, 138) for _ in range(noise.width * noise.height)])
noise = noise.resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(1.2))
img = Image.composite(img, Image.new('RGBA', (W, H), (226, 182, 30, 255)), noise.point(lambda v: 255 if v > 126 else 215))
d = ImageDraw.Draw(img)

x0, x1 = 90, W - 90
y = 150
sz = 104
while d.textlength('KONTROLAFGIFT', font=black) > x1 - x0:
    sz -= 2; black = ImageFont.truetype(os.path.join(D, 'archivo-black.ttf'), sz)
d.text((x0, y), 'KONTROLAFGIFT', font=black, fill=INK)
y += 150
d.rectangle((x0, y, x1, y + 7), fill=INK)
y += 60
rows = [('Dato og tid', '25.11.2026 kl. 08.14'), ('Sted', 'Linje 12, Stationsvej'), ('Årsag', 'Ingen gyldig billet'),
        ('Kontrollørens bemærkning', 'Kunden kunne ikke vise billet'), ('Beløb', '750,00 kr.'),
        ('Afgiftsnummer', '123 456 789'), ('Betalingsfrist', '09.12.2026')]
for k, v in rows:
    d.text((x0, y), k, font=semi, fill=(70, 62, 30))
    y += 52
    d.text((x0, y), v, font=mono, fill=INK)
    y += 78
    for xx in range(x0, x1, 22):                     # dashed rule
        d.line((xx, y, xx + 11, y), fill=(150, 120, 30), width=3)
    y += 44
# bottom: a generic barcode-like strip (random bars, encodes nothing)
y = H - 330
random.seed(11)
xx = x0
while xx < x1 - 10:
    w = random.choice([4, 4, 7, 10])
    d.rectangle((xx, y, xx + w, y + 150), fill=INK)
    xx += w + random.choice([5, 7, 9])
d.text((x0, y + 180), 'EKSEMPEL, ikke en rigtig afgift', font=semis, fill=(70, 62, 30))

# perforated top edge: half holes punched out of the alpha channel
a = img.getchannel('A')
ad = ImageDraw.Draw(a)
r, step = 16, 48
for cx in range(step // 2, W, step):
    ad.ellipse((cx - r, -r, cx + r, r), fill=0)
img.putalpha(a)
img.save(os.path.join(D, 'slip_tex.png'))
print('slip_tex.png', img.size)
