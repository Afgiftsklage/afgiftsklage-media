# platform_track.py: an open-air platform with one track: edge stones, a warning strip, paving, the track bed with
# (The file is not called platform.py because that name would shadow a Python standard module.)
# sleepers and rails, a bench, two lamps and a station sign. Generic, no operator's design.
#   ~/bpyenv/bin/python pipeline3d/assets/build/platform_track.py   -> pipeline3d/assets/public/kit/platform.glb
# The platform edge is at three.js z = 0 and the platform runs towards +Z; its top is y = 0, so figures stand at
# y = 0. The track centre is at z = -1.6 and the top of the rails at y = -0.95: a metro or train from this kit put
# at z = -1.6 (train) or z = -1.45 (metro) stands on the rails with its floor level with the platform.
# 26 m long; put two side by side for a longer one.
# Nodes: platform, track, bench, lamp_a, lamp_b, sign (+ sign_front, sign_back). Lamps: material light_lamp.
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from akit import *

LEN, DEPTH = 26.0, 5.0
RAIL = -0.95
TRACK_Y = 1.6          # Blender +Y is the track side
BED = RAIL - 0.17      # top of the ballast


def build():
    reset()
    coping_m = mat('coping', '#b4b3ad', rough=0.8)
    wall_m = mat('platform_wall', '#5f615f', rough=0.9)
    tact_m = mat('tactile', '#d9c46a', rough=0.8)
    sleeper_m = mat('sleeper', '#8b8a84', rough=0.9)
    rail_m = mat('rail', '#8d9499', rough=0.35, metal=0.85)
    side_m = mat('ballast_side', '#4f4942', rough=0.95)
    steel = mat('steel', '#2a3238', rough=0.45, metal=0.5)
    wood = mat('wood', '#9a6a3c', rough=0.7)
    lamp_m = mat('light_lamp', '#fff3da', rough=0.4, emit='#ffe9c4', es=1.0)
    sign_m = mat('sign', '#1c2f55', rough=0.5, bake=False)
    paving_m = mat_image('paving', paving_image(512, 5, base=(134, 134, 131), groove=(98, 98, 96), var=3.0, brick=True), rough=0.88)
    ballast_m = mat_image('ballast', gravel_image(), rough=0.95)

    # ---------------- platform
    pp = []
    for i in range(int(LEN)):
        pp.append(box('_cop', (0.99, 0.40, 0.12), (-LEN / 2 + 0.5 + i, -0.14, -0.06), coping_m, bevel=0.018, seg=2))
    pp.append(box('_wall', (LEN, 0.30, 1.05), (0, -0.21, -0.645), wall_m))
    pp.append(box('_slab', (LEN, DEPTH - 0.34, 1.168), (0, -(DEPTH + 0.34) / 2, -0.586), wall_m))
    for i in range(5):
        pp.append(box('_tact', (LEN, 0.036, 0.012), (0, -0.62 - i * 0.066, 0.004), tact_m, bevel=0.005, seg=1, axes='x'))
    pp.append(box('_tactbase', (LEN, 0.36, 0.006), (0, -0.752, 0.002), tact_m))
    platform = join(pp, 'platform'); shade(platform, 40)
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, 0.0)) for x, y in ((-LEN / 2, -0.345), (LEN / 2, -0.345), (LEN / 2, -DEPTH), (-LEN / 2, -DEPTH))]
    f = bm.faces.new(vs)
    if f.normal.z < 0: f.normal_flip()
    top = obj_from_bm('platform_top', bm, paving_m); uv_planar(top, 0.5)

    # ---------------- track
    tp = [box('_bedside', (LEN, 3.6, 0.3), (0, TRACK_Y, BED - 0.151), side_m)]
    n = int(LEN / 0.62)
    for i in range(n):
        tp.append(box('_sl', (0.25, 2.5, 0.15), (-LEN / 2 + 0.31 + i * 0.62, TRACK_Y, BED + 0.045), sleeper_m))
    for sy in (-1, 1):
        tp.append(box('_rail', (LEN, 0.07, 0.05), (0, TRACK_Y + sy * 0.7175, RAIL - 0.025), rail_m, bevel=0.012, seg=1, axes='x'))
        tp.append(box('_web', (LEN, 0.022, 0.09), (0, TRACK_Y + sy * 0.7175, RAIL - 0.085), rail_m))
        tp.append(box('_foot', (LEN, 0.13, 0.02), (0, TRACK_Y + sy * 0.7175, RAIL - 0.135), rail_m))
    track = join(tp, 'track'); shade(track, 40)
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, BED)) for x, y in ((-LEN / 2, TRACK_Y - 1.8), (LEN / 2, TRACK_Y - 1.8), (LEN / 2, TRACK_Y + 1.8), (-LEN / 2, TRACK_Y + 1.8))]
    f = bm.faces.new(vs)
    if f.normal.z < 0: f.normal_flip()
    bed = obj_from_bm('track_bed', bm, ballast_m); uv_planar(bed, 0.6)

    # ---------------- bench
    BX, BY = -3.4, -3.3
    bp = []
    for i in range(3): bp.append(box('_slat', (2.2, 0.11, 0.035), (BX, BY + 0.14 - i * 0.13, 0.46), wood, bevel=0.01, seg=1))
    for i in range(2): bp.append(box('_back', (2.2, 0.035, 0.11), (BX, BY - 0.24, 0.66 + i * 0.15), wood, bevel=0.01, seg=1))
    for sx in (-1, 1):
        bp.append(box('_leg', (0.05, 0.44, 0.44), (BX + sx * 0.85, BY, 0.22), steel, bevel=0.01, seg=1))
        bp.append(box('_bk', (0.05, 0.05, 0.50), (BX + sx * 0.85, BY - 0.21, 0.66), steel))
    bench = join(bp, 'bench'); shade(bench, 40)

    # ---------------- lamps
    lamps = []
    for nm, lx in (('lamp_a', -8.0), ('lamp_b', 8.0)):
        ly = -4.3
        lp = [cyl('_pole', 0.05, 4.3, (lx, ly, 2.15), steel, seg=14, r2=0.04),
              cyl('_foot', 0.11, 0.05, (lx, ly, 0.025), steel, seg=14),
              box('_arm', (0.06, 1.3, 0.06), (lx, ly + 0.62, 4.28), steel, bevel=0.012, seg=1),
              box('_headb', (0.34, 0.80, 0.08), (lx, ly + 1.1, 4.25), steel, bevel=0.03, seg=2),
              box('_lens', (0.26, 0.68, 0.02), (lx, ly + 1.1, 4.20), lamp_m)]
        o = join(lp, nm); shade(o, 40); set_origin(o, (lx, ly, 0)); lamps.append(o)

    # ---------------- station sign on two posts
    SX, SY = 4.2, -3.9
    sp = [box('_board', (2.4, 0.06, 0.52), (SX, SY, 2.36), steel, bevel=0.02, seg=1)]
    for sx in (-1, 1): sp.append(cyl('_post', 0.035, 2.62, (SX + sx * 1.05, SY, 1.31), steel, seg=12))
    sign = join(sp, 'sign'); shade(sign, 40)
    s1 = plane_uv('sign_front', 2.32, 0.44, (SX, SY - 0.031, 2.36), (0, -1, 0), sign_m)
    s2 = plane_uv('sign_back', 2.32, 0.44, (SX, SY + 0.031, 2.36), (0, 1, 0), sign_m)

    log('built: triangles', tris([platform, track, bench, sign] + lamps))
    bake_ao('platform', [platform, track, bench, sign] + lamps, size=1024, samples=128, dist=1.0, ground=None, occluders=[top, bed])
    sh_bench = contact_shadow('shadow_bench', [bench], 3.4, 1.8, center=(BX, BY - 0.05), res=96, dist=1.0, strength=0.7, z=0.004)

    root = empty('platform_root')
    set_origin(bench, (BX, BY, 0)); set_origin(sign, (SX, SY, 0))
    child(top, platform); child(bed, track); child(sh_bench, bench); child(s1, sign); child(s2, sign)
    for o in [platform, track, bench, sign] + lamps: o.parent = root
    return export('platform', root, extras=dict(kit='platform', length=LEN, depth=DEPTH, rail=RAIL, track_z=-TRACK_Y))


if __name__ == '__main__':
    p = build(); describe(p)
