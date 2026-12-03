# dog.py: a small sitting dog in the same toy style as the game-piece figures (round shapes, no fur, no breed).
#   ~/bpyenv/bin/python pipeline3d/assets/build/dog.py           -> pipeline3d/assets/public/kit/dog.glb
# About 0.40 m tall sitting (a little larger than a real small dog, so it reads next to the 1.535 m figures).
# Front = Blender -Y (three.js +Z). Origin on the ground under the middle of the dog.
# Nodes: body (torso, legs, paws, collar), head (pivot at the neck: head, snout, nose, eyes, ears),
#        tag (the round ID tag on the collar, its own node so it can glint), tail (pivot at its root), shadow.
# Materials to tint: dog (coat), dog_light (muzzle and chest), dog_dark (ears), collar.
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from akit import *

NECK = (0, -0.055, 0.285)
TAIL = (0, 0.150, 0.085)


def ell(name, loc, r, m, rot=None, seg=22, rings=14):
    """an ellipsoid with radii r = (rx, ry, rz), optionally turned [(axis, angle), ...] about its centre"""
    o = sphere(name, 1.0, (0, 0, 0), m, seg=seg, rings=rings, scale=r)
    for ax, a in (rot or []):
        o.data.transform(Matrix.Rotation(a, 4, ax))
    o.data.transform(Matrix.Translation(Vector(loc)))
    return o


def tube(name, a, b, r0, r1, m, seg=14):
    """a rounded tapered limb from point a to point b"""
    a, b = Vector(a), Vector(b); d = b - a
    o = cyl(name, r0, d.length, (0, 0, 0), m, seg=seg, r2=r1)
    q = Vector((0, 0, 1)).rotation_difference(d.normalized())
    o.data.transform(q.to_matrix().to_4x4()); o.data.transform(Matrix.Translation((a + b) / 2))
    caps = [apply_xf(sphere(name + 'c0', r0, a, m, seg=seg, rings=10)), apply_xf(sphere(name + 'c1', r1, b, m, seg=seg, rings=10))]
    return join([o] + caps, name)


def fuse(o, voxel=0.0065, ratio=0.55):
    """melt overlapping blobs into one smooth skin (no creases where they meet), then thin the mesh out"""
    for kind, kw in (('REMESH', dict(mode='VOXEL', voxel_size=voxel)), ('DECIMATE', dict(ratio=ratio))):
        md = o.modifiers.new(kind, kind)
        for k_, v_ in kw.items(): setattr(md, k_, v_)
        sel([o], o); bpy.ops.object.modifier_apply(modifier=md.name)
    shade(o, 80)
    return o


def build():
    reset()
    coat = mat('dog', '#c98a4b', rough=0.75)
    light = mat('dog_light', '#f1e2c8', rough=0.8)
    dark = mat('dog_dark', '#6e4426', rough=0.8)
    nose_m = mat('dog_nose', '#1d1714', rough=0.25)
    eye_m = mat('dog_eye', '#120e0c', rough=0.15)
    col_m = mat('collar', '#d2453a', rough=0.5)
    tag_m = mat('tag', '#e3b54a', rough=0.25, metal=0.85)

    # ---- body: haunches low at the back, chest upright in front
    skin = [
        ell('_haunch', (0, 0.050, 0.110), (0.105, 0.125, 0.105), coat),
        ell('_belly', (0, -0.010, 0.150), (0.088, 0.100, 0.110), coat, rot=[('X', 0.45)]),
        ell('_chest', (0, -0.050, 0.205), (0.080, 0.074, 0.105), coat, rot=[('X', 0.30)]),
        ell('_neck', (0, -0.058, 0.262), (0.058, 0.055, 0.050), coat),
    ]
    for sx in (-1, 1):
        skin.append(tube('_fleg', (sx * 0.045, -0.090, 0.200), (sx * 0.047, -0.098, 0.030), 0.030, 0.026, coat))
        skin.append(ell('_thigh', (sx * 0.070, 0.040, 0.090), (0.045, 0.085, 0.070), coat, rot=[('X', -0.25)]))
    parts = [fuse(join(skin, '_skin')), ell('_bib', (0, -0.100, 0.205), (0.054, 0.034, 0.078), light, rot=[('X', 0.30)])]
    for sx in (-1, 1):
        parts.append(ell('_fpaw', (sx * 0.048, -0.112, 0.018), (0.030, 0.040, 0.019), light))
        parts.append(ell('_bpaw', (sx * 0.078, -0.035, 0.018), (0.032, 0.050, 0.019), light))
    # collar: a ring around the base of the neck
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=False, segments=32, radius1=0.064, radius2=0.060, depth=0.022)
    ring = obj_from_bm('_collar', bm, col_m); md = ring.modifiers.new('s', 'SOLIDIFY'); md.thickness = 0.008; md.offset = 1
    sel([ring], ring); bpy.ops.object.modifier_apply(modifier=md.name); shade(ring, 60)
    ring.data.transform(Matrix.Rotation(0.42, 4, 'X')); ring.data.transform(Matrix.Translation((0, -0.060, 0.262)))
    parts.append(ring)
    body = join(parts, 'body'); shade(body, 70)

    tag = cyl('tag', 0.017, 0.005, (0, -0.128, 0.226), tag_m, axis='y', seg=24, bevel=0.0015, bseg=1)
    tag.data.transform(Matrix.Translation((0, 0, 0)))

    # ---- head (pivot at the neck)
    hx, hy, hz = 0, -0.070, 0.335
    hp = [
        fuse(join([ell('_skull', (hx, hy, hz), (0.082, 0.078, 0.076), coat),
                   ell('_cheek', (hx, hy - 0.035, hz - 0.025), (0.068, 0.055, 0.050), coat)], '_hd'), voxel=0.005),
        ell('_snout', (hx, hy - 0.092, hz - 0.024), (0.040, 0.052, 0.034), light, rot=[('X', -0.08)]),
        apply_xf(sphere('_nose', 0.017, (hx, hy - 0.142, hz - 0.014), nose_m, seg=16, rings=10, scale=(1.25, 0.9, 0.85))),
    ]
    for sx in (-1, 1):
        hp.append(apply_xf(sphere('_eye', 0.0115, (sx * 0.036, hy - 0.072, hz + 0.018), eye_m, seg=14, rings=8)))
        # floppy ears: flat drops hanging from the top of the head, tipped outwards
        e = ell('_ear', (0, 0, -0.045), (0.022, 0.040, 0.058), dark, rot=[('Y', sx * -0.35), ('X', -0.15)])
        e.data.transform(Matrix.Translation((sx * 0.072, hy + 0.012, hz + 0.050)))
        hp.append(e)
    head = join(hp, 'head'); shade(head, 70)

    # ---- tail (pivot at its root): a short curl up and back
    tp = [tube('_t1', TAIL, (0, 0.205, 0.140), 0.020, 0.016, coat), tube('_t2', (0, 0.205, 0.140), (0, 0.215, 0.205), 0.016, 0.011, coat)]
    tail = join(tp, 'tail')

    log('built: triangles', tris([body, head, tail, tag]))
    bake_ao('dog', [body, head, tail, tag], size=1024, samples=160, dist=0.25, lo=0.3)
    shadow = contact_shadow('shadow', [body, head, tail], 0.55, 0.6, center=(0, 0.02), res=96, dist=0.4, strength=0.8)
    root = empty('dog')
    set_origin(head, NECK); set_origin(tail, TAIL)
    for o in (body, head, tail, tag, shadow): o.parent = root
    return export('dog', root, extras=dict(kit='dog', height=0.42, neck_y=NECK[2], neck_z=-NECK[1]))


if __name__ == '__main__':
    p = build(); describe(p)
