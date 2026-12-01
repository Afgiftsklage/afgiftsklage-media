# phone.py: a generic smartphone (no brand). Real size: 74 x 152 x 8.5 mm; scale it up in a scene.
#   ~/bpyenv/bin/python pipeline3d/assets/build/phone.py         -> pipeline3d/assets/public/kit/phone.glb
# It stands upright with the screen towards three.js +Z; the origin is the centre of the phone.
# Nodes: body, screen (rounded panel, UV 0..1: put a canvas texture on it). Material to tint: phone_body.
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from akit import *

W, H, D = 0.074, 0.152, 0.0085


def build():
    reset()
    body_m = mat('phone_body', '#20252b', rough=0.35, metal=0.6)
    back_m = mat('phone_back', '#2c3540', rough=0.3, metal=0.2)
    lens_m = mat('lens', '#07090b', rough=0.1)
    rim_m = mat('lens_rim', '#8f979e', rough=0.3, metal=0.8)
    scr_m = mat('screen', '#05070a', rough=0.12, bake=False)

    b = box('_b', (W, D, H), (0, 0, 0), body_m, bevel=0.0115, seg=6, axes='y')
    md = b.modifiers.new('bv', 'BEVEL'); md.width = 0.0016; md.segments = 2; md.limit_method = 'ANGLE'; md.angle_limit = math.radians(60)
    sel([b], b); bpy.ops.object.modifier_apply(modifier=md.name)
    paint(b, back_m, lambda c, n: n.y > 0.9)
    parts = [b,
             box('_bump', (0.033, 0.0022, 0.036), (0.014, D / 2 + 0.0009, 0.050), back_m, bevel=0.007, seg=4, axes='y'),
             box('_pw', (0.0012, 0.003, 0.016), (W / 2 + 0.0004, 0, 0.026), body_m),
             box('_vol', (0.0012, 0.003, 0.026), (-W / 2 - 0.0004, 0, 0.030), body_m)]
    for (dx, dz) in ((0.007, 0.057), (0.021, 0.043)):
        parts.append(cyl('_rim', 0.0072, 0.0016, (dx, D / 2 + 0.0026, dz), rim_m, axis='y', seg=20))
        parts.append(cyl('_lens', 0.0052, 0.0018, (dx, D / 2 + 0.0028, dz), lens_m, axis='y', seg=20))
    body = join(parts, 'body'); shade(body, 40)
    screen = plane_uv('screen', W - 0.006, H - 0.006, (0, -D / 2 - 0.00012, 0), (0, -1, 0), scr_m, radius=0.0092)

    bake_ao('phone', [body], size=512, samples=128, dist=0.02, ground=None, lo=0.35)
    root = empty('phone')
    for o in (body, screen): o.parent = root
    return export('phone', root, extras=dict(kit='phone', width=W, height=H, depth=D, screen_w=W - 0.006, screen_h=H - 0.006))


if __name__ == '__main__':
    p = build(); describe(p)
