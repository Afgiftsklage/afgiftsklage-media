# long/01-check-ind-da/blender/make_tex.py: slips drawn with PIL in the brand font (Archivo), for the Blender plates.
# The 1.000 kr. slip from the Remotion textures clipped "KONTROLAFGIFT" at the right edge; these fit, and add the 750 kr. one.
#   python make_tex.py   -> tex/slip1000.png, tex/slip1100.png, tex/slip750.png
import os
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); FONT = os.path.join(HERE, '..', '..', '..', 'pipeline3d', 'longform', 'archivo.ttf')
def font(size, wght=800, wdth=100):
    f = ImageFont.truetype(FONT, size)
    try: f.set_variation_by_axes([wght, wdth][:len(f.get_variation_axes())])
    except Exception: pass
    return f
NAVY = (19, 31, 46); RED = (224, 73, 61); GREY = (86, 98, 112); DOT = (170, 172, 168)
def slip(path, who, amount, print1, print2, title='KONTROLAFGIFT', label='Årsag', reason=('Ikke checket ind', 'før påstigning'), what='BELØB'):
    W, H = 600, 840
    im = Image.new('RGB', (W, H)); d = ImageDraw.Draw(im)
    for y in range(H):                       # warm paper, a touch darker at the bottom
        c = int(244 - 14 * y / H); d.line([(0, y), (W, y)], fill=(c, c - 4, c - 12))
    ts = 64; tf = font(ts, 900, 112)
    while d.textlength(title, font=tf) > 512: ts -= 2; tf = font(ts, 900, 112)
    d.text((44, 112 - ts), title, font=tf, fill=NAVY)
    d.rectangle([44, 128, 556, 134], fill=NAVY)
    d.text((44, 176), label, font=font(30, 600), fill=GREY)
    for y, txt in zip((218, 266), reason): d.text((44, y), txt, font=font(38, 800), fill=RED)
    for y in (340, 436):
        for x in range(44, 556, 12): d.ellipse([x, y - 2, x + 3, y + 1], fill=DOT)
    d.text((44, 368), who, font=font(32, 600), fill=GREY)
    d.text((44, 478), what, font=font(30, 800, 125), fill=GREY)
    f = font(124, 900, 100); size = 124
    while d.textlength(amount, font=f) > 512: size -= 4; f = font(size, 900, 100)
    d.text((44, 560), amount, font=f, fill=NAVY)
    # real print, no placeholder bars (Mads 21 Dec): the 1.000 kr. slip carries case 25-0411 (fine issued 17 Sep 2025 kl. 13:42,
    # bus 2A from Aksel Møllers Have st.); the others carry plain issuer lines, no invented case
    for y, txt in ((716, print1), (758, print2)):
        f = font(28, 600); sz = 28
        while d.textlength(txt, font=f) > 512: sz -= 1; f = font(sz, 600)
        d.text((44, y), txt, font=f, fill=GREY)
    im.save(path)
slip(os.path.join(HERE, 'tex', 'slip1000.png'), 'Movia · bus', '1.000 kr.', 'Udstedt 17.09.2025 kl. 13:42', 'Linje 2A · Aksel Møllers Have st.')
# the other three cases on the desk in chapter 3 (decision PDFs): 25-0294, 25-0352, 26-0192
slip(os.path.join(HERE, 'tex', 'slip1000b.png'), 'Movia · bus', '1.000 kr.', 'Udstedt 03.07.2025 kl. 09:09', 'Linje 7A · Tårnvej')
slip(os.path.join(HERE, 'tex', 'slip1000c.png'), 'Movia · bus', '1.000 kr.', 'Udstedt 20.08.2025 kl. 13:40', 'Linje 600S · Hundige Kirke')
slip(os.path.join(HERE, 'tex', 'slip1000d.png'), 'Movia · bus', '1.000 kr.', 'Udstedt 11.03.2026', 'Linje 12 · Godthåbsvej')
# 1 Jan 2027, the last fact round: these three shots borrowed the slip of 25-0411 (Movia, "Ikke checket ind"), which is not their case.
# fyn6 = the real one of 25-0405 (FynBus; reason, date, line and amount as on the fine, page 4 of the decision PDF); pend8/cal8 =
# a valid commuter card that could not be shown (rules 2.7.5), gaeld10 = an unpaid fine and its reminder (2.7.6): examples, and they say so
slip(os.path.join(HERE, 'tex', 'slip1000fyn.png'), 'FynBus · bus', '1.000 kr.', 'Udstedt 26.09.2025 kl. 10:27', 'Linje 65 · Odense', reason=('Ingen billet', 'fremvist'))
slip(os.path.join(HERE, 'tex', 'slip1000pend.png'), 'Movia · bus', '1.000 kr.', 'Eksempel', '', reason=('Pendlerkort', 'ikke vist'))
slip(os.path.join(HERE, 'tex', 'slip1000ny.png'), 'Movia · bus', '1.000 kr.', 'Eksempel', '', label='Status', reason=('Ikke betalt',))
slip(os.path.join(HERE, 'tex', 'sliprykker.png'), 'Kontrolafgift · 1.000 kr.', '+ gebyr', 'Eksempel', '', title='PÅMINDELSE', label='Status', reason=('Stadig ikke betalt',), what='OVENI')
slip(os.path.join(HERE, 'tex', 'slip1100.png'), 'Midttrafik · bus', '1.100 kr.', 'Gælder fra 1. januar 2027', 'Midttrafik · Sydtrafik · FynBus · NT')
slip(os.path.join(HERE, 'tex', 'slip750.png'), 'DSB · Metroen', '750 kr.', 'Gælder hos', 'DSB · Metroen · Hovedstadens Letbane')
# the waiting screens: the lit dot of phone.buying / phone.slow runs (24 Dec). The picture itself has the middle one lit; .a = left, .c = right
for k in ('buying', 'slow'):
    im = Image.open(os.path.join(HERE, 'tex', 'phone.%s.png' % k)).convert('RGB')
    box = [(x, 295, x + 70, 365) for x in (115, 195, 275)]; dim, lit = im.crop(box[0]), im.crop(box[1])
    for n, tag in ((0, 'a'), (2, 'c')):
        o = im.copy(); o.paste(dim, box[1]); o.paste(lit, box[n]); o.save(os.path.join(HERE, 'tex', 'phone.%s.%s.png' % (k, tag)))
