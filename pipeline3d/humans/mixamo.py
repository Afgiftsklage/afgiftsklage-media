"""pipeline3d/humans/mixamo.py: turn a Mixamo FBX clip (a wave, a standing idle, a shrug ...) into a motion file for
human.py, the same format mocap.py makes from CMU takes (per frame: the direction of each body segment in figure
space, x forward, y left, z up, plus the pelvis line and offset). Also stores each palm's facing, so a wave shows its
palm, and each finger's curl, so the hand opens and closes as the actor's did.

Mixamo (Adobe): free, royalty-free for commercial projects; the raw files must not be redistributed, so only the
converted direction data goes into git (motions/mx_*.json), never the FBX.
Download settings: Format FBX Binary, Skin "Without Skin", 30 fps, Keyframe Reduction none, In Place on if offered.
    ~/bpyenv/bin/python mixamo.py <clip.fbx> motions/mx_wave.json [start_s end_s] [loop=1]
"""
import sys, os, json, math
import bpy
from mathutils import Vector

SIDES = {'l': 'Left', 'r': 'Right'}
# segment -> (from joint, to joint) as Mixamo bone names; a joint = that bone's head
LIMB = {'thigh': ('{S}UpLeg', '{S}Leg'), 'calf': ('{S}Leg', '{S}Foot'), 'foot': ('{S}Foot', '{S}ToeBase'),
        'ball': ('{S}ToeBase', '{S}ToeBase.tail'), 'clavicle': ('{S}Shoulder', '{S}Arm'),
        'upperarm': ('{S}Arm', '{S}ForeArm'), 'lowerarm': ('{S}ForeArm', '{S}Hand'), 'hand': ('{S}Hand', '{S}HandMiddle1')}
SPINE = {'spine_01': ('Hips', 'Spine1'), 'spine_02': ('Spine1', 'Spine2'), 'spine_03': ('Spine2', 'Neck'),
         'neck_01': ('Neck', 'Head'), 'head': ('Head', 'Head.tail')}
FINGERS = ('Thumb', 'Index', 'Middle', 'Ring', 'Pinky')

def main(fbx, out, a=None, b=None, loop=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=fbx, automatic_bone_orientation=False)
    arm = next(o for o in bpy.context.scene.objects if o.type == 'ARMATURE')
    pre = ''
    for n in arm.pose.bones.keys():
        if n.endswith('Hips'): pre = n[:-4]; break
    act = arm.animation_data.action
    f0, f1 = [int(round(v)) for v in act.frame_range]
    sc = bpy.context.scene; fps = sc.render.fps / sc.render.fps_base
    if a is not None: f0 = max(f0, int(round(a * fps)))
    if b is not None: f1 = min(f1, int(round(b * fps)))
    W = arm.matrix_world
    def J(name):
        tail = name.endswith('.tail'); nm = pre + (name[:-5] if tail else name)
        pb = arm.pose.bones[nm]
        return W @ (pb.tail if tail else pb.head)
    def seg(x, y): return (J(y) - J(x))
    raw = []
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        r = {}
        for key, (x, y) in LIMB.items():
            for s, S in SIDES.items(): r[key + '_' + s] = seg(x.format(S=S), y.format(S=S))
        for key, (x, y) in SPINE.items(): r[key] = seg(x, y)
        r['_hips'] = J('Hips').copy(); r['_lhip'] = J('LeftUpLeg').copy(); r['_rhip'] = J('RightUpLeg').copy()
        for s, S in SIDES.items():
            d = J(S + 'HandMiddle1') - J(S + 'Hand'); acr = J(S + 'HandIndex1') - J(S + 'HandPinky1')
            r['palm_' + s] = d.cross(acr) if s == 'l' else acr.cross(d)        # out of the palm (checked: T-pose = down)
            for F in FINGERS:
                try:
                    p = [J(S + 'Hand' + F + str(i)) for i in (1, 2, 3, 4)]
                except KeyError:
                    continue
                v = [(p[i + 1] - p[i]).normalized() for i in range(3)]
                base = d.normalized() if F != 'Thumb' else v[0]
                ang = (base.angle(v[0]) if F != 'Thumb' else 0.0) + v[0].angle(v[1]) + v[1].angle(v[2])
                r['curl_%s_%s' % (F.lower(), s)] = ang
        raw.append(r)
    # figure frame from the first frame: up = z, left = hip line, forward = left x up
    up = Vector((0, 0, 1)); lh = raw[0]['_lhip'] - raw[0]['_rhip']; lh.z = 0; left = lh.normalized()
    fwd = left.cross(up).normalized()
    def fig(v): return Vector((v.dot(fwd), v.dot(left), v.dot(up)))
    leg = sum((raw[0][k].length for k in ('thigh_l', 'calf_l')))
    hips0 = sum((r['_hips'] for r in raw), Vector()) / len(raw)
    frames = []
    for r in raw:
        o = {}
        for k, v in r.items():
            if k.startswith('_') or k.startswith('curl_'): continue
            o[k] = [round(c, 5) for c in fig(v).normalized()]
        o['pelvis_left'] = [round(c, 5) for c in fig(r['_lhip'] - r['_rhip']).normalized()]
        po = fig(r['_hips'] - hips0) / leg; po.z = 0.0
        o['pelvis_off'] = [round(c, 5) for c in po]
        for k, v in r.items():
            if k.startswith('curl_'): o[k] = round(v, 4)
        frames.append(o)
    d = dict(source='Mixamo ' + os.path.basename(fbx), clip=True, loop=bool(loop), fps=fps, leg_units=leg,
             stride_per_leg=1.0, seconds=len(frames) / fps, frames=frames)
    json.dump(d, open(out, 'w'), separators=(',', ':'))
    print('MIXAMO OK', out, len(frames), 'frames', round(len(frames) / fps, 2), 's')

if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    kw = {a_.split('=')[0]: a_.split('=')[1] for a_ in argv if '=' in a_}
    pos = [a_ for a_ in argv if '=' not in a_]
    main(pos[0], pos[1], float(pos[2]) if len(pos) > 2 else None, float(pos[3]) if len(pos) > 3 else None,
         loop=kw.get('loop', '0') == '1')
