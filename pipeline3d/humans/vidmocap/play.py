"""Play a motion clip (clip.py) on one of our figures, inside Blender.

    import vidmocap.play as vm
    C = vm.load('clip.json')
    fr = vm.frame_at(C, t)                       # t in seconds of the clip (linear between frames)
    human.pose(P, loc, face, t, arms='keep', bend=fr.get('bend', 0.0))     # or human.sit(..., hands='keep')
    vm.apply(P, fr)                              # arms, hands, fingers, head; every wrist still goes through
                                                 # limits.fix_wrist and every finger through limits.clamp_curl
apply(P, fr, arms='lr', fingers=True, head=True, k=1.0): k < 1 blends from the figure's current pose towards the clip
(not for arms: an arm is either on the clip or left alone). A hand the camera lost gets human.relax().
The clip is in the actor's chest frame, scaled by arm length, so it fits kids and adults; held props still need the
kit's hold calls (the clip gives the arm path, grasp.py makes the grip real).
"""
import json, math
from mathutils import Vector, Matrix, Quaternion

FINGERS = ('index', 'middle', 'ring', 'pinky')

def load(path):
    C = json.load(open(path)); C['_ok'] = [i for i, f in enumerate(C['frames']) if 'bend' in f]
    return C

def _lerp(a, b, u):
    if a is None or b is None: return a if u < 0.5 else b
    if isinstance(a, (int, float)): return a + (b - a) * u
    if isinstance(a, dict): return {k: _lerp(a[k], b.get(k), u) for k in a}
    if a and isinstance(a[0], list) and len(a) == 3 and len(a[0]) == 3:      # 3x3 rotation: slerp
        qa = Matrix(a).to_quaternion(); qb = Matrix(b).to_quaternion()
        return [list(r) for r in qa.slerp(qb, u).to_matrix()]
    return [_lerp(x, y, u) for x, y in zip(a, b)]

def frame_at(C, t):
    """the clip at time t (seconds), linear between the two nearest frames with a body"""
    F = C['frames']; ok = C['_ok']
    if not ok: return {}
    x = t * C['fps']; i0 = max(0, min(len(F) - 1, int(math.floor(x)))); i1 = min(len(F) - 1, i0 + 1); u = x - i0
    a, b = F[i0], F[i1]
    if 'bend' not in a or 'bend' not in b:
        j = min(ok, key=lambda j: abs(j - x)); return F[j]
    return {k: _lerp(a[k], b.get(k), u) for k in a if k != 't'} | {'t': t}

def _palm(pts, side):
    """palm frame (columns x, y, z) from wrist, index, middle, little knuckle; the same convention as clip.py"""
    w, i5, m9, p17 = pts
    y = (m9 - w).normalized(); n = (i5 - w).cross(p17 - w)
    z = (-n if side == 'l' else n).normalized(); z = (z - y * z.dot(y)).normalized()
    return Matrix((y.cross(z), y, z)).transposed()

def _signed(a, b, n):
    a = a.normalized(); b = b.normalized(); ang = a.angle(b, 0.0)
    return ang if (b - a).dot(n) >= 0 else -ang

def ref(P):
    """per figure, once: hand-bone offset from the palm frame, the fingers' own rest bends, arm length"""
    if '_vm_ref' in P: return P['_vm_ref']
    B = P['arm'].data.bones; R = {}
    for s in 'lr':
        hp = lambda n: B[n].head_local.copy()
        w = hp('hand_' + s); Rp = _palm((w, hp('index_01_' + s), hp('middle_01_' + s), hp('pinky_01_' + s)), s)
        Rb = B['hand_' + s].matrix_local.to_3x3()
        z = Rp.col[2]; rest = {}
        for f in FINGERS + ('thumb',):
            pts = [hp('%s_0%d_%s' % (f, j, s)) for j in (1, 2, 3)] + [B['%s_03_%s' % (f, s)].tail_local.copy()]
            segs = [pts[k + 1] - pts[k] for k in range(3)]
            j1 = _signed(pts[0] - w, segs[0], z) if f != 'thumb' else 0.0
            rest[f] = [j1, _signed(segs[0], segs[1], z), _signed(segs[1], segs[2], z)]
            if f == 'thumb': rest[f] = [0.0, abs(rest[f][1]), abs(rest[f][2])]
        L = (B['lowerarm_' + s].head_local - B['upperarm_' + s].head_local).length + (w - B['lowerarm_' + s].head_local).length
        R[s] = dict(off=Rp.inverted() @ Rb, rest=rest, L=L)
    P['_vm_ref'] = R
    return R

def apply(P, fr, arms='lr', fingers=True, head=True, k=1.0):
    import human
    if not fr or 'bend' not in fr: return
    R = ref(P); bend = P.get('bend', 0.0); Rb = Matrix.Rotation(bend, 3, 'Y'); rest = P['rest']
    for s in arms:
        a = fr.get(s)
        if not a: continue
        sh = rest['upperarm_' + s]; L = R[s]['L']
        w = human._torso(P, sh + Vector(a['wrist']) * L)
        e = human._torso(P, sh + Vector(a['elbow']) * L)
        shp = human._torso(P, sh); ax = (w - shp); out = e - shp
        out = out - ax * (out.dot(ax) / max(ax.length_squared, 1e-9))
        if out.length < 0.02:                                   # arm almost straight: elbow back and out
            out = Vector((-0.4, 0.5 if s == 'l' else -0.5, -0.2))
        pole = e + out.normalized() * 0.4
        if a.get('r3'):
            r3 = Rb @ Matrix(a['r3']) @ R[s]['off']
        else:                                                   # no hand seen: it carries on the forearm's line
            fy = (w - e).normalized(); med = Vector((0, -1.0 if s == 'l' else 1.0, 0))   # palm towards the body
            if abs(fy.dot(med)) > 0.95: med = Vector((-1.0, 0, 0))
            r3 = human._frame(fy, med) @ R[s]['off']
        human._arm_to(P, s, w, r3, pole)
        if not fingers: continue
        if a.get('curl'):
            pb = P['arm'].pose.bones
            for f in FINGERS:
                for j in range(3):
                    bone = '%s_0%d_%s' % (f, j + 1, s)
                    cur = pb[bone].rotation_quaternion.angle if pb[bone].rotation_mode == 'QUATERNION' else 0.0
                    want = a['curl'][f][j] - R[s]['rest'][f][j]
                    human._curl(P, bone, cur + (want - cur) * k, s)
            for j in (1, 2):
                human._curl(P, 'thumb_0%d_%s' % (j + 1, s), (a['thumb'][j - 1] - R[s]['rest']['thumb'][j]) * k, s)
        else:
            human.relax(P, s, k)
    if head and fr.get('head'):
        human.look(P, fr['head'][0] * k, fr['head'][1] * k)
