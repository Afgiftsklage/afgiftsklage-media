# long/01-check-ind-da/blender/make_tex.py: slips drawn with PIL in the brand font (Archivo), for the Blender plates.
# The 1.000 kr. slip from the Remotion textures clipped "KONTROLAFGIFT" at the right edge; these fit, and add the 750 kr. one.
#   python make_tex.py   -> tex/slip1000.png, tex/slip750.png
import os
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); FONT = os.path.join(HERE, '..', '..', '..', 'pipeline3d', 'longform', 'archivo.ttf')
def font(size, wght=800, wdth=100):
    f = ImageFont.truetype(FONT, size)
    try: f.set_variation_by_axes([wght, wdth][:len(f.get_variation_axes())])
    except Exception: pass
    return f
NAVY = (19, 31, 46); RED = (224, 73, 61); GREY = (86, 98, 112); DOT = (170, 172, 168)
def slip(path, who, amount):
    W, H = 600, 840
    im = Image.new('RGB', (W, H)); d = ImageDraw.Draw(im)
    for y in range(H):                       # warm paper, a touch darker at the bottom
        c = int(244 - 14 * y / H); d.line([(0, y), (W, y)], fill=(c, c - 4, c - 12))
    ts = 64; tf = font(ts, 900, 112)
    while d.textlength('KONTROLAFGIFT', font=tf) > 512: ts -= 2; tf = font(ts, 900, 112)
    d.text((44, 112 - ts), 'KONTROLAFGIFT', font=tf, fill=NAVY)
    d.rectangle([44, 128, 556, 134], fill=NAVY)
    d.text((44, 176), 'Årsag', font=font(30, 600), fill=GREY)
    d.text((44, 218), 'Ikke checket ind', font=font(38, 800), fill=RED)
    d.text((44, 266), 'før påstigning', font=font(38, 800), fill=RED)
    for y in (340, 436):
        for x in range(44, 556, 12): d.ellipse([x, y - 2, x + 3, y + 1], fill=DOT)
    d.text((44, 368), who, font=font(32, 600), fill=GREY)
    d.text((44, 478), 'BELØB', font=font(30, 800, 125), fill=GREY)
    f = font(124, 900, 100); size = 124
    while d.textlength(amount, font=f) > 512: size -= 4; f = font(size, 900, 100)
    d.text((44, 560), amount, font=f, fill=NAVY)
    d.rounded_rectangle([44, 730, 464, 744], 7, fill=(198, 194, 182)); d.rounded_rectangle([44, 764, 344, 778], 7, fill=(198, 194, 182))
    im.save(path)
slip(os.path.join(HERE, 'tex', 'slip1000.png'), 'Movia · bus', '1.000 kr.')
slip(os.path.join(HERE, 'tex', 'slip750.png'), 'Tog · Metro · Letbane', '750 kr.')
