# reader.py: a generic card reader on a stand (check-in point). Not the look of any real system: graphite with a
# ring of light that code can colour (idle, ok, error) and a small screen for a texture.
#   ~/bpyenv/bin/python pipeline3d/assets/build/reader.py        -> pipeline3d/assets/public/kit/reader.glb
# Front = three.js +Z. Origin on the ground under the stand. The head's own pivot is the middle of its back,
# so the head can be used alone (hide 'stand') on a pole in a bus or on a wall.
# Nodes: stand, head (+ screen), shadow. Materials: reader_body, reader_face, light_ring, reader_pad, screen.
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from akit import *

HZ = 1.12          # height of the head's centre
TILT = 0.30        # the head leans back


def build():
    reset()
    body_m = mat('reader_body', '#262c32', rough=0.5, metal=0.3)
    face_m = mat('reader_face', '#39424a', rough=0.45)
    pad_m = mat('reader_pad', '#11161a', rough=0.35)
    ring_m = mat('light_ring', '#9fe8e0', rough=0.3, emit='#5fe0d2', es=1.6)
    foot_m = mat('reader_foot', '#1a1e22', rough=0.6, metal=0.4)
    scr_m = mat('screen', '#05070a', rough=0.15, bake=False)

    sp = [cyl('_foot', 0.17, 0.025, (0, 0, 0.0125), foot_m, seg=32, bevel=0.008, bseg=1),
          box('_pole', (0.10, 0.075, 1.02), (0, 0.02, 0.535), body_m, bevel=0.02, seg=3, axes='z'),
          box('_neck', (0.14, 0.10, 0.10), (0, 0.02, 1.02), body_m, bevel=0.02, seg=2)]
    stand = join(sp, 'stand'); shade(stand, 40)

    c = (0, 0, HZ)
    hp = [box('_head', (0.25, 0.10, 0.36), c, body_m, bevel=0.035, seg=4),
          box('_face', (0.215, 0.012, 0.325), (0, -0.05, HZ), face_m, bevel=0.03, seg=4, axes='y'),
          cyl('_ring', 0.068, 0.010, (0, -0.058, HZ - 0.055), ring_m, axis='y', seg=40),
          cyl('_pad', 0.056, 0.012, (0, -0.058, HZ - 0.055), pad_m, axis='y', seg=40),
          box('_lamp', (0.15, 0.008, 0.012), (0, -0.057, HZ + 0.152), ring_m, bevel=0.003, seg=1),
          box('_scrframe', (0.165, 0.008, 0.095), (0, -0.056, HZ + 0.085), pad_m, bevel=0.01, seg=2, axes='y')]
    for i in range(3): hp.append(box('_grille', (0.05, 0.006, 0.004), (0, -0.057, HZ - 0.138 - i * 0.009), pad_m))
    head = join(hp, 'head'); shade(head, 40)
    screen = plane_uv('screen', 0.150, 0.082, (0, -0.0603, HZ + 0.085), (0, -1, 0), scr_m, radius=0.006, rseg=3)
    piv = (0, 0.05, HZ)
    for o in (head, screen): rot_about(o, piv, 'X', TILT)

    bake_ao('reader', [stand, head], size=512, samples=128, dist=0.35, lo=0.25)
    shadow = contact_shadow('shadow', [stand, head], 1.0, 1.0, res=64, dist=1.0, strength=0.7)
    root = empty('reader')
    set_origin(head, piv); child(screen, head)
    for o in (stand, head, shadow): o.parent = root
    return export('reader', root, extras=dict(kit='reader', head_height=HZ, tilt=TILT))


if __name__ == '__main__':
    p = build(); describe(p)
