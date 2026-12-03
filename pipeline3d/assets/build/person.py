# person.py: the game-piece figure used for every person in the Reels (no faces, no arms), as one file with
# switchable accessories. A passenger is the bare figure in any colour; the ticket inspector is the same figure
# in navy with a generic peaked cap, pale collar and badge (nobody's uniform).
#   ~/bpyenv/bin/python pipeline3d/assets/build/person.py        -> pipeline3d/assets/public/kit/person.glb
# 1.535 m tall, base 0.70 m wide: the same size as the Pawn in Reel 16, so it can replace it one for one.
# Front = Blender -Y (three.js +Z).
# Nodes: body, head, shadow, and the accessories (hidden unless asked for): cap, collar, badge, scanner,
#        backpack, bag, scarf, beanie, headphones, hair_short, hair_long.
# Materials to tint: body, head, backpack, bag, scarf, beanie, hair, cap.
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from akit import *

HEAD_Z, HEAD_R = 1.30, 0.235


def shell(name, r, m, planes, z=HEAD_Z, seg=32, rings=20, scale=(1, 1, 1)):
    """part of a sphere around the head: what is left after cutting with planes [(point, normal)], given relative
    to the head centre. The side the normal points to is kept. Clean edges, a little thickness."""
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=r)
    for v in bm.verts: v.co = Vector((v.co.x * scale[0], v.co.y * scale[1], v.co.z * scale[2]))
    for co, no in planes:
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=Vector(no).normalized(), clear_inner=True)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, z))
    o = obj_from_bm(name, bm, m); shade(o, 80)
    md = o.modifiers.new('s', 'SOLIDIFY'); md.thickness = 0.014; md.offset = 1
    sel([o], o); bpy.ops.object.modifier_apply(modifier=md.name); shade(o, 60)
    return o


def build():
    reset()
    body_m = mat('body', '#ef6a4e', rough=0.42)
    head_m = mat('head', '#ef6a4e', rough=0.42)
    cap_m = mat('cap', '#141f38', rough=0.6)
    pale = mat('cap_band', '#d9dee6', rough=0.5)
    visor_m = mat('visor', '#0d1528', rough=0.3)
    collar_m = mat('collar', '#d9dee6', rough=0.5)
    badge_m = mat('badge', '#f1efe8', rough=0.5)
    dark = mat('device', '#15191d', rough=0.4)
    scr_m = mat('light_scanner', '#2ad17f', rough=0.3, emit='#35e08a', es=1.5)
    pack_m = mat('backpack', '#3d5a80', rough=0.8)
    strap_m = mat('strap', '#22262b', rough=0.8)
    bag_m = mat('bag', '#b98b4e', rough=0.8)
    scarf_m = mat('scarf', '#c8553d', rough=0.9)
    beanie_m = mat('beanie', '#e2b04a', rough=0.95)
    phones_m = mat('headphones', '#1a1d21', rough=0.45)
    hair_m = mat('hair', '#3b2a20', rough=0.8)

    prof = [(0, 0), (0.300, 0), (0.335, 0.012), (0.348, 0.045), (0.342, 0.085), (0.315, 0.125), (0.268, 0.170), (0.228, 0.240),
            (0.198, 0.360), (0.178, 0.500), (0.160, 0.660), (0.144, 0.800), (0.131, 0.900), (0.127, 0.950), (0.160, 0.976),
            (0.202, 1.000), (0.217, 1.035), (0.204, 1.070), (0.160, 1.094), (0.080, 1.105), (0, 1.105)]
    body = lathe('body', prof, body_m, seg=40)
    head = apply_xf(sphere('head', HEAD_R, (0, 0, HEAD_Z), head_m, seg=32, rings=20))

    acc = {}
    # ---- inspector: peaked cap, collar, badge, hand scanner
    cp = [lathe('_crown', [(0, 1.445), (0.226, 1.445), (0.232, 1.47), (0.262, 1.55), (0.258, 1.572), (0.2, 1.588), (0, 1.592)], cap_m, seg=36),
          lathe('_band', [(0.228, 1.436), (0.237, 1.44), (0.239, 1.472), (0.232, 1.476)], pale, seg=36)]
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=0.20, radius2=0.20, depth=0.018)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, -0.10, 0), plane_no=(0, 1, 0), clear_outer=True)
    bmesh.ops.holes_fill(bm, edges=bm.edges)
    for v in bm.verts: v.co.z -= (abs(v.co.y) - 0.10) * 0.35
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0, -0.085, 1.45))
    cp.append(shade(obj_from_bm('_visor', bm, visor_m), 50))
    acc['cap'] = join(cp, 'cap')
    acc['collar'] = lathe('collar', [(0.196, 1.040), (0.217, 1.048), (0.222, 1.080), (0.205, 1.108), (0.17, 1.112)], collar_m, seg=36)
    bp = [box('_b', (0.085, 0.012, 0.115), (0.07, -0.158, 0.80), badge_m, bevel=0.006, seg=1, rot=('X', 0.12)),
          box('_bs', (0.085, 0.014, 0.03), (0.07, -0.160, 0.835), cap_m, rot=('X', 0.12))]
    acc['badge'] = join(bp, 'badge')
    sp = [box('_dev', (0.085, 0.035, 0.16), (-0.25, -0.22, 0.86), dark, bevel=0.012, seg=2, rot=('X', -0.5)),
          box('_scr', (0.066, 0.006, 0.085), (-0.25, -0.245, 0.885), scr_m, rot=('X', -0.5))]
    acc['scanner'] = join(sp, 'scanner')
    # ---- passengers
    kp = [box('_pack', (0.27, 0.15, 0.36), (0, 0.235, 0.66), pack_m, bevel=0.05, seg=3),
          box('_pocket', (0.19, 0.05, 0.16), (0, 0.315, 0.58), pack_m, bevel=0.02, seg=2)]
    for sx in (-1, 1): kp.append(box('_strap', (0.035, 0.30, 0.03), (sx * 0.09, 0.07, 0.86), strap_m, rot=('X', 0.55)))
    acc['backpack'] = join(kp, 'backpack')
    gp = [box('_bag', (0.07, 0.24, 0.20), (0.245, 0.0, 0.42), bag_m, bevel=0.02, seg=2),
          box('_bstrap', (0.02, 0.03, 0.62), (0.19, 0.0, 0.80), strap_m, rot=('Y', 0.18))]
    acc['bag'] = join(gp, 'bag')
    scp = [lathe('_ring', [(0.150, 1.03), (0.215, 1.02), (0.240, 1.06), (0.232, 1.11), (0.19, 1.135), (0.14, 1.125)], scarf_m, seg=32),
           box('_end', (0.085, 0.035, 0.30), (0.07, -0.205, 0.90), scarf_m, bevel=0.012, seg=1, rot=('X', 0.10))]
    acc['scarf'] = join(scp, 'scarf')
    bn = [shell('_bean', HEAD_R + 0.006, beanie_m, [((0, 0, 0.05), (0, 0, 1))], scale=(1, 1, 1.04)),
          lathe('_rim', [(0.236, 1.33), (0.252, 1.335), (0.254, 1.385), (0.238, 1.39)], beanie_m, seg=32),
          apply_xf(sphere('_pom', 0.05, (0, 0, HEAD_Z + 0.275), beanie_m, seg=12, rings=8))]
    acc['beanie'] = join(bn, 'beanie')
    hp = []
    for sx in (-1, 1):
        hp.append(cyl('_cup', 0.075, 0.05, (sx * 0.245, 0, HEAD_Z - 0.01), phones_m, axis='x', seg=20, bevel=0.012, bseg=1))
    bm = bmesh.new(); n = 20
    for i in range(n + 1):
        a = math.pi * i / n
        for (dr, dy) in ((0.012, -0.022), (0.012, 0.022), (-0.004, 0.022), (-0.004, -0.022)):
            bm.verts.new(((0.248 + dr) * math.cos(a), dy, HEAD_Z + (0.248 + dr) * math.sin(a)))
    bm.verts.ensure_lookup_table()
    for i in range(n):
        for j in range(4):
            a0, a1 = i * 4 + j, i * 4 + (j + 1) % 4
            bm.faces.new((bm.verts[a0], bm.verts[a1], bm.verts[a1 + 4], bm.verts[a0 + 4]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    hp.append(shade(obj_from_bm('_hb', bm, phones_m), 40))
    acc['headphones'] = join(hp, 'headphones')
    # hair: the hairline is a tilted cut, high over the forehead and low at the neck
    acc['hair_short'] = shell('hair_short', HEAD_R + 0.008, hair_m, [((0, -0.10, 0.13), (0, 0.62, 1))])
    hl = [shell('_hl', HEAD_R + 0.008, hair_m, [((0, -0.10, 0.13), (0, 0.62, 1))]),
          shell('_hl2', HEAD_R + 0.014, hair_m, [((0, -0.02, 0), (0, 1, 0.12)), ((0, 0, -0.36), (0, 0, 1)), ((0, 0, 0.10), (0, 0, -1))], scale=(1.0, 0.98, 1.55))]
    acc['hair_long'] = join(hl, 'hair_long')

    log('built: triangles', tris([body, head] + list(acc.values())))
    bake_ao('person', [body, head], size=1024, samples=160, dist=0.6, isolated=[(o, [body, head]) for o in acc.values()], lo=0.25)
    shadow = contact_shadow('shadow', [body, head], 1.5, 1.5, res=96, dist=1.2, strength=0.8)
    root = empty('person')
    for o in [body, head, shadow] + list(acc.values()): o.parent = root
    return export('person', root, extras=dict(kit='person', height=HEAD_Z + HEAD_R, base_radius=0.348))


if __name__ == '__main__':
    p = build(); describe(p)
