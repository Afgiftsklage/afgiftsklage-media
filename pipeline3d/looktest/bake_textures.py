# pipeline3d/looktest/bake_textures.py: draws the sign, plate, timetable and phone-screen images into textures/.
# Run in the cloud (needs Pillow); the PNGs are committed, so after.py needs no Pillow (Blender's Python on the PC has none).
#   python3 pipeline3d/looktest/bake_textures.py
import os
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); FONT = os.path.join(HERE, 'archivo.ttf')
TMP = os.path.join(HERE, 'textures'); os.makedirs(TMP, exist_ok=True)

def sign_image(text, name, w=960, h=128, fg=(255, 178, 30), mirror=False, rot=False):
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new('RGB', (w, h), (5, 6, 7)); d = ImageDraw.Draw(im)
    f = ImageFont.truetype(FONT, int(h * 0.62))
    tw = d.textlength(text, font=f); d.text(((w - tw) / 2, h * 0.14), text, font=f, fill=fg)
    if mirror: im = im.transpose(Image.FLIP_LEFT_RIGHT)
    if rot: im = im.transpose(Image.ROTATE_180)
    p = os.path.join(TMP, '%s.png' % name); im.save(p); return p

def screen_image(name):
    from PIL import Image, ImageDraw, ImageFont
    w, h = 420, 860
    im = Image.new('RGB', (w, h), (246, 244, 238)); d = ImageDraw.Draw(im)
    f1 = ImageFont.truetype(FONT, 46); f2 = ImageFont.truetype(FONT, 24)
    d.text((40, 90), 'Check ind', font=f1, fill=(20, 26, 36))
    d.rounded_rectangle((40, 700, 380, 770), radius=35, fill=(214, 220, 226)); d.ellipse((46, 706, 104, 764), fill=(53, 194, 122))
    d.text((40, 650), 'Swipe for at checke ind', font=f2, fill=(90, 98, 110))
    p = os.path.join(TMP, '%s.png' % name); im.save(p); return p

def bus_plate():
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new('RGB', (512, 512), (246, 196, 25)); d = ImageDraw.Draw(im); f = ImageFont.truetype(FONT, 150)
    tw = d.textlength('BUS', font=f); d.text(((512 - tw) / 2, 170), 'BUS', font=f, fill=(14, 26, 40))
    p = os.path.join(TMP, 'busplate.png'); im.save(p); return p
def timetable():
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new('RGB', (360, 560), (238, 236, 228)); d = ImageDraw.Draw(im); f = ImageFont.truetype(FONT, 26); f2 = ImageFont.truetype(FONT, 18)
    d.rectangle((0, 0, 360, 70), fill=(14, 26, 40)); d.text((20, 18), '7A  Centrum', font=f, fill=(246, 196, 25))
    y = 95
    for hh in range(5, 24, 2):
        d.text((20, y), '%02d' % hh, font=f2, fill=(14, 26, 40)); d.text((70, y), '  '.join('%02d' % m for m in (4, 16, 28, 40, 52)), font=f2, fill=(60, 66, 76)); y += 42
    p = os.path.join(TMP, 'timetable.png'); im.save(p); return p

if __name__ == '__main__':
    for p in (sign_image('7A  Centrum', 'sign7a'), screen_image('scr'), bus_plate(), timetable()): print(p)
