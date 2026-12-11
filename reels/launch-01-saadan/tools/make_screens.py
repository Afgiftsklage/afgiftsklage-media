# reels/launch-01-saadan/tools/make_screens.py: the phone screens of showcase v2 (tex/phone.*.png) from one capture
# run of site 48c (cap48c.mjs, kept in the project files). Static screens are copied; each finger scroll gets one image
# per video frame, cut from the full-page capture at that frame's scroll offset (blender/flow.py: scroll_px), so the
# page moves with the finger and glides to a stop (PC review 11 Dec: stepped images stuttered and ghosted).
#   python3 -I tools/make_screens.py <capture dir>        (needs Pillow; run in the cloud, the PNGs are committed)
import os, sys, glob
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'blender'))
import flow
SRC = sys.argv[1]; TEX = os.path.join(HERE, '..', 'blender', 'tex')
STATIC = {'phone.front': '01-front.png', 'phone.start': '02-start.png', 'phone.company': '03-company.png',
          'phone.reasons': '04-reasons.png', 'phone.summary': '06-summary.png', 'phone.passer': '09-passer.png',
          'phone.tick1': '11-tick1.png', 'phone.tick2': '12-tick2.png', 'phone.tick3': '13-tick3.png',
          'phone.letter': '14-letter-top.png', 'phone.copy': '15-copy.png', 'phone.copied': '16-copied.png'}
KEEP = {'phone.000'}
def crop(full, off):
    return full.crop((0, int(round(off)), flow.W_PX, int(round(off)) + flow.H_PX))
# clear every old phone screen (v1 keys), keep the black screen
for f in glob.glob(os.path.join(TEX, 'phone.*.png')):
    if os.path.basename(f)[:-4] not in KEEP: os.remove(f)
for key, fn in STATIC.items():
    im = Image.open(os.path.join(SRC, fn)).convert('RGB'); assert im.size == (flow.W_PX, flow.H_PX), (fn, im.size)
    im.save(os.path.join(TEX, key + '.png'), optimize=True)
n = 0
for i, (t0, pre, fullname, D, first, last) in enumerate(flow.SCROLLS):
    full = Image.open(os.path.join(SRC, fullname)).convert('RGB')
    if first.endswith(('assess',)): crop(full, 0).save(os.path.join(TEX, first + '.png'), optimize=True)
    if last in ('phone.assessend', 'phone.passerend'): crop(full, D).save(os.path.join(TEX, last + '.png'), optimize=True)
    for f in flow.scroll_frames(i):
        off = flow.scroll_px(f / flow.FPS - t0, D)
        crop(full, off).save(os.path.join(TEX, 'phone.%s%04d.png' % (pre, f)), optimize=True); n += 1
print('static', len(STATIC) + 2, 'scroll frames', n, 'drag px', [round(flow.drag_px(s[3])) for s in flow.SCROLLS])
