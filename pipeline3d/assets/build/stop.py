# stop.py: a bus stop: pavement with kerb, glass shelter with bench and poster box, stop pole with a flag sign,
# a litter bin and a tree. Generic: no company's sign design.
#   ~/bpyenv/bin/python pipeline3d/assets/build/stop.py          -> pipeline3d/assets/public/kit/stop.glb
# The kerb face is at three.js z = 0 and the pavement runs towards +Z (Blender -Y); the road is on the -Z side.
# Put it beside a bus with  <Stop z={1.45} />  (the bus is 2.55 m wide and drives along X at z = 0).
# Pavement top is at y = 0.14: figures on the pavement stand at y = 0.14.
# Nodes (each with its pivot at its own base, so code can move it): pavement, shelter (+ shelter_glass, poster),
#        pole (+ sign_front, sign_back, timetable), bin, tree.
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from akit import *

KERB = 0.14
LEN, DEPTH = 16.0, 4.2


def build():
    reset()
    kerb_m = mat('kerb', '#a9a8a2', rough=0.85)
    under_m = mat('pavement_side', '#6f6f6b', rough=0.9)
    steel = mat('steel', '#2a3238', rough=0.45, metal=0.5)
    roof_m = mat('shelter_roof', '#1d2327', rough=0.5)
    wood = mat('wood', '#9a6a3c', rough=0.7)
    glass_m = mat('glass', '#16242a', rough=0.06, alpha=0.30, bake=False); glass_m.use_backface_culling = False
    poster_m = mat('poster', '#8d949b', rough=0.6, bake=False)
    sign_m = mat('sign', '#1c2f55', rough=0.5, bake=False)
    paper_m = mat('timetable', '#e8e4d8', rough=0.8, bake=False)
    bin_m = mat('bin', '#2f4a3c', rough=0.6)
    trunk_m = mat('trunk', '#5a4634', rough=0.9)
    leaf_m = mat('leaves', '#4f8a3f', rough=0.9)
    leaf2_m = mat('leaves_light', '#6ea04a', rough=0.9)
    paving_m = mat_image('paving', paving_image(512, 5, base=(150, 149, 144), groove=(112, 112, 109), var=3.5), rough=0.88)

    # ---------------- pavement: a row of kerb stones, a slab, and the paved top (repeating texture)
    pv = []
    n = int(LEN)
    for i in range(n):
        x = -LEN / 2 + 0.5 + i
        pv.append(box('_k', (0.99, 0.16, KERB + 0.10), (x, -0.08, (KERB - 0.10) / 2), kerb_m, bevel=0.018, seg=2))
    pv.append(box('_slab', (LEN, DEPTH - 0.16, KERB + 0.098), (0, -(DEPTH + 0.16) / 2, (KERB - 0.102) / 2), under_m))
    pavement = join(pv, 'pavement'); shade(pavement, 40)
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, KERB)) for x, y in ((-LEN / 2, -0.165), (LEN / 2, -0.165), (LEN / 2, -DEPTH), (-LEN / 2, -DEPTH))]
    f = bm.faces.new(vs)
    if f.normal.z < 0: f.normal_flip()
    top = obj_from_bm('pavement_top', bm, paving_m); uv_planar(top, 0.5)       # the texture is 5 slabs across and covers 2 m: slabs of 40 cm

    # ---------------- shelter (pivot at the middle of its floor)
    SX, SY = -2.6, -2.75                    # centre
    SW, SD, SH = 4.0, 1.45, 2.32
    sp = []
    for sx in (-1, 0, 1):
        sp.append(box('_post', (0.06, 0.06, SH), (SX + sx * SW / 2 * 0.985, SY - SD / 2, KERB + SH / 2), steel, bevel=0.008, seg=1))
    for sx in (-1, 1):
        sp.append(box('_post', (0.06, 0.06, SH), (SX + sx * SW / 2 * 0.985, SY + SD / 2 - 0.25, KERB + SH / 2), steel, bevel=0.008, seg=1))
    sp.append(box('_roof', (SW + 0.5, SD + 0.55, 0.07), (SX, SY + 0.12, KERB + SH + 0.035), roof_m, bevel=0.03, seg=2))
    sp.append(box('_roofrim', (SW + 0.42, SD + 0.47, 0.05), (SX, SY + 0.12, KERB + SH - 0.02), steel))
    for z in (0.12, 1.15, SH - 0.06):
        sp.append(box('_rail', (SW, 0.04, 0.04), (SX, SY - SD / 2, KERB + z), steel))
    # bench: three slats on two brackets
    for i in range(3):
        sp.append(box('_slat', (2.6, 0.11, 0.035), (SX - 0.3, SY - SD / 2 + 0.22 + i * 0.13, KERB + 0.47), wood, bevel=0.01, seg=1))
    for sx in (-1, 1):
        sp.append(box('_br', (0.05, 0.42, 0.05), (SX - 0.3 + sx * 1.0, SY - SD / 2 + 0.33, KERB + 0.43), steel))
        sp.append(box('_leg', (0.05, 0.05, 0.43), (SX - 0.3 + sx * 1.0, SY - SD / 2 + 0.2, KERB + 0.215), steel))
    # poster box at the end nearest the bus door
    PX = SX + SW / 2 * 0.985
    sp.append(box('_pbox', (0.14, 1.16, 1.78), (PX, SY - 0.05, KERB + 1.05), steel, bevel=0.02, seg=2))
    shelter = join(sp, 'shelter'); shade(shelter, 40)
    gp = [box('_g', (SW / 2 - 0.10, 0.012, 1.86), (SX + sx * SW / 4 * 0.985, SY - SD / 2, KERB + 0.12 + 0.99), glass_m) for sx in (-1, 1)]
    gp.append(box('_g', (0.012, SD - 0.32, 1.86), (SX - SW / 2 * 0.985, SY - 0.13, KERB + 0.12 + 0.99), glass_m))
    sglass = join(gp, 'shelter_glass')
    poster = plane_uv('poster', 1.00, 1.60, (PX + 0.0715, SY - 0.05, KERB + 1.05), (1, 0, 0), poster_m)
    poster2 = plane_uv('poster_back', 1.00, 1.60, (PX - 0.0715, SY - 0.05, KERB + 1.05), (-1, 0, 0), poster_m)

    # ---------------- stop pole with a flag sign that faces the pavement and the road
    QX, QY = 5.4, -0.62
    pp = [cyl('_pole', 0.034, 2.62, (QX, QY, KERB + 1.31), steel, seg=16),
          cyl('_foot', 0.09, 0.03, (QX, QY, KERB + 0.015), steel, seg=16),
          box('_flag', (0.66, 0.035, 0.50), (QX - 0.36, QY, KERB + 2.36), steel, bevel=0.012, seg=1),
          box('_tt', (0.32, 0.045, 0.44), (QX, QY - 0.045, KERB + 1.45), steel, bevel=0.012, seg=1)]
    pole = join(pp, 'pole'); shade(pole, 40)
    s1 = plane_uv('sign_front', 0.62, 0.46, (QX - 0.36, QY - 0.0185, KERB + 2.36), (0, -1, 0), sign_m)
    s2 = plane_uv('sign_back', 0.62, 0.46, (QX - 0.36, QY + 0.0185, KERB + 2.36), (0, 1, 0), sign_m)
    tt = plane_uv('timetable', 0.27, 0.39, (QX, QY - 0.0685, KERB + 1.45), (0, -1, 0), paper_m)

    # ---------------- bin
    BX, BY = 3.7, -1.05
    bp = [cyl('_bin', 0.20, 0.72, (BX, BY, KERB + 0.42), bin_m, seg=28, bevel=0.02, bseg=2),
          cyl('_lid', 0.215, 0.05, (BX, BY, KERB + 0.80), steel, seg=28, bevel=0.015, bseg=1),
          cyl('_leg', 0.03, 0.10, (BX, BY, KERB + 0.05), steel, seg=12)]
    for z in (0.30, 0.55): bp.append(cyl('_band', 0.204, 0.025, (BX, BY, KERB + z), steel, seg=28))
    binn = join(bp, 'bin'); shade(binn, 40)

    # ---------------- tree: a trunk and a few soft blobs
    TX, TY = -6.6, -3.2
    tp = [cyl('_trunk', 0.11, 2.3, (TX, TY, KERB + 1.15), trunk_m, seg=12, r2=0.075)]
    blobs = [((0, 0, 3.1), 1.05, leaf_m), ((0.7, 0.2, 2.75), 0.72, leaf2_m), ((-0.65, -0.25, 2.8), 0.78, leaf_m), ((0.1, -0.55, 3.55), 0.66, leaf2_m), ((-0.2, 0.55, 3.45), 0.6, leaf_m)]
    for (dx, dy, z), r, m in blobs:
        bmm = bmesh.new(); bmesh.ops.create_icosphere(bmm, subdivisions=2, radius=r)
        for v in bmm.verts: v.co = Vector((v.co.x, v.co.y, v.co.z * 0.86))
        bmesh.ops.translate(bmm, verts=bmm.verts, vec=(TX + dx, TY + dy, KERB + z))
        o = obj_from_bm('_blob', bmm, m); shade(o, 80); tp.append(o)
    tp.append(box('_grate', (1.1, 1.1, 0.02), (TX, TY, KERB + 0.008), steel))
    tree = join(tp, 'tree')

    log('built: triangles', tris([pavement, shelter, pole, binn, tree]))
    bake_ao('stop', [pavement, shelter, pole, binn, tree], size=1024, samples=128, dist=1.0, ground=KERB, occluders=[top])

    # soft baked shadows on the paving for each movable thing
    sh_shelter = contact_shadow('shadow_shelter', [shelter], SW + 2.4, SD + 2.4, center=(SX, SY + 0.1), res=128, dist=2.6, strength=0.6, z=KERB + 0.004)
    sh_tree = contact_shadow('shadow_tree', [tree], 4.4, 4.4, center=(TX, TY), res=128, dist=4.0, strength=0.75, z=KERB + 0.024)
    sh_bin = contact_shadow('shadow_bin', [binn], 1.3, 1.3, center=(BX, BY), res=64, dist=1.0, strength=0.75, z=KERB + 0.004)

    # pivots and tree: each movable thing gets its origin at its own base
    root = empty('stop')
    set_origin(shelter, (SX, SY, KERB)); set_origin(pole, (QX, QY, KERB)); set_origin(binn, (BX, BY, KERB)); set_origin(tree, (TX, TY, KERB))
    for o in (sglass, poster, poster2, sh_shelter): child(o, shelter)
    for o in (s1, s2, tt): child(o, pole)
    child(sh_tree, tree); child(sh_bin, binn); child(top, pavement)
    for o in (pavement, shelter, pole, binn, tree): o.parent = root
    return export('stop', root, extras=dict(kit='stop', kerb=KERB, length=LEN, depth=DEPTH))


if __name__ == '__main__':
    p = build(); describe(p)
