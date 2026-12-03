# dogbag.py: a soft carrier bag for a small dog (generic, no brand): mesh side panels, a blanket inside, and a top
# flap with a round opening for the head. The flap is hinged at the back, so the dog can be lifted out.
#   ~/bpyenv/bin/python pipeline3d/assets/build/dogbag.py        -> pipeline3d/assets/public/kit/dogbag.glb
# 0.46 m long (X), 0.34 m deep (Y), 0.30 m high. Front = Blender -Y (three.js +Z). Origin on the ground, centre.
# Nodes: shell (open-top bag with panels and end handles), blanket (inside, on the bottom),
#        flap (pivot on the back top edge; rotate about X to open), shadow.
# The dog (dog.glb) fits inside at three.js [0, 0.06, 0.01], scale 0.9, from the bag's origin; its head comes out of the hole at
# HOLE (three.js: x 0, z = -HOLE_Y).
# Materials to tint: bag, bag_mesh, blanket.
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from akit import *

L, D, H = 0.46, 0.34, 0.30
WALL = 0.018
HOLE = (0.0, -0.055, H)       # centre of the head opening on top
HOLE_R = 0.072


def build():
    reset()
    bag_m = mat('bag', '#4f7486', rough=0.85)
    mesh_m = mat('bag_mesh', '#24303a', rough=0.95, bake=False)
    trim_m = mat('bag_trim', '#2b3942', rough=0.7)
    blanket_m = mat('blanket', '#efe3cf', rough=0.95)

    # ---- shell: a rounded box, hollowed, open at the top
    shell = box('shell', (L, D, H), (0, 0, H / 2), bag_m, bevel=0.06, seg=5)
    cut = box('_in', (L - 2 * WALL, D - 2 * WALL, H), (0, 0, H / 2 + 0.045), bag_m, bevel=0.045, seg=4)
    boolean(shell, cut, cut_mat=bag_m)
    weld(shell)
    # piping along the top rim
    rim = box('_rim', (L - 0.012, D - 0.012, 0.016), (0, 0, H - 0.008), trim_m, bevel=0.006, seg=2)
    rcut = box('_rc', (L - 2 * WALL - 0.004, D - 2 * WALL - 0.004, 0.05), (0, 0, H), trim_m, bevel=0.03, seg=3, axes='z')
    boolean(rim, rcut, cut_mat=trim_m)
    sp = [shell, rim]
    # mesh windows: front, back and both ends
    sp.append(box('_mf', (L - 0.16, 0.004, H - 0.11), (0, -D / 2 + 0.0005, H / 2 + 0.005), mesh_m, bevel=0.035, seg=5, axes='y'))
    sp.append(box('_mb', (L - 0.16, 0.004, H - 0.11), (0, D / 2 - 0.0005, H / 2 + 0.005), mesh_m, bevel=0.035, seg=5, axes='y'))
    for sx in (-1, 1):
        sp.append(box('_me', (0.004, D - 0.12, H - 0.11), (sx * (L / 2 - 0.0005), 0, H / 2 + 0.005), mesh_m, bevel=0.03, seg=5, axes='x'))
        # a short carry loop on each end
        loop = []
        for k in range(2):
            loop.append(box('_lp', (0.012, 0.03, 0.08), (sx * (L / 2 + 0.004), (-1 if k == 0 else 1) * 0.045, H - 0.005), trim_m, bevel=0.004, seg=1))
        loop.append(box('_lt', (0.012, 0.12, 0.014), (sx * (L / 2 + 0.004), 0, H + 0.035), trim_m, bevel=0.005, seg=1))
        sp += loop
    shell = join(sp, 'shell'); shade(shell, 50)

    # ---- blanket on the bottom, with a soft fold standing up along the back
    bl = [box('_bl', (L - 2 * WALL - 0.01, D - 2 * WALL - 0.01, 0.03), (0, 0, 0.045 + 0.012), blanket_m, bevel=0.012, seg=2),
          box('_fold', (L - 2 * WALL - 0.03, 0.03, 0.10), (0, D / 2 - WALL - 0.02, 0.045 + 0.06), blanket_m, bevel=0.014, seg=2, rot=('X', -0.18))]
    blanket = join(bl, 'blanket'); shade(blanket, 60)

    # ---- flap: the top panel with the head opening and a blanket rim round it; hinged on the back edge
    flap = box('flap', (L - 0.008, D - 0.008, 0.022), (0, 0, H + 0.011), bag_m, bevel=0.02, seg=3, axes='z')
    md = flap.modifiers.new('bv', 'BEVEL'); md.width = 0.006; md.segments = 2; md.limit_method = 'ANGLE'; md.angle_limit = math.radians(50)
    sel([flap], flap); bpy.ops.object.modifier_apply(modifier=md.name)
    hole = cyl('_hole', HOLE_R, 0.1, HOLE, bag_m, seg=40)
    boolean(flap, hole, cut_mat=bag_m)
    weld(flap)
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=False, segments=40, radius1=HOLE_R + 0.016, radius2=HOLE_R + 0.004, depth=0.03)
    lip = obj_from_bm('_lip', bm, blanket_m, (HOLE[0], HOLE[1], HOLE[2] + 0.028))
    m2 = lip.modifiers.new('s', 'SOLIDIFY'); m2.thickness = 0.012; m2.offset = 0
    sel([lip], lip); bpy.ops.object.modifier_apply(modifier=m2.name)
    zipl = box('_zip', (L - 0.05, 0.006, 0.004), (0, -D / 2 + 0.03, H + 0.023), trim_m)
    flap = join([flap, lip, zipl], 'flap'); shade(flap, 50)

    log('built: triangles', tris([shell, blanket, flap]))
    bake_ao('dogbag', [shell, blanket, flap], size=1024, samples=160, dist=0.25, lo=0.28)
    shadow = contact_shadow('shadow', [shell], 0.75, 0.6, res=96, dist=0.4, strength=0.8)
    set_origin(flap, (0, D / 2 - 0.004, H))
    root = empty('dogbag')
    for o in (shell, blanket, flap, shadow): o.parent = root
    return export('dogbag', root, extras=dict(kit='dogbag', length=L, depth=D, height=H, hole_y=H, hole_z=-HOLE[1], hole_r=HOLE_R))


if __name__ == '__main__':
    p = build(); describe(p)
