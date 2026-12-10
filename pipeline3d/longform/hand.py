"""The hand that holds the phone, as Mads designed it in the Hand pose studio (7 Dec 2026).

Studio: https://claude.ai/artifact/Qfr4RndyhDgtm4zgxVCDWV  (source /mnt/project-files/looktest/2026-12-07-hands/mockup/)
The numbers below are Mads's export, unchanged. Geometry is the same as the studio's (palm = rounded box on the
back of the phone, four three-joint fingers round the figure's left edge, a two-joint thumb on the right edge, a
wrist under the heel of the palm, the arm by two-bone IK from the shoulder).

Phone frame ("studio frame"): x = thickness (screen on -x, facing the figure), y = width (+y = the figure's left),
z = height. lkit uses it as is; lf's close-up phone maps it with a rotation + scale (see lf.build_hand_phone).
Every part is checked against the phone with a BVH test (handtest in the repo's test folder + the clip run)."""
import math
from mathutils import Vector, Matrix

R = math.radians
# Mads, 7 Dec 2026 11:46 CET (Hand pose studio export, version 1). Two values changed by Claude, because a
# segment-level check showed the forearm through the phone's bottom edge in every pose (the studio's first check
# only tested mesh corners): wDrop 0.03 -> 0.11 and wBack 0.022 -> 0.0, so the wrist sits just below the phone
# instead of on its back. Reach tilt -42 -> -20 (a starting pose Mads kept, not one he set) for the same reason.
HAND = dict(palmY=0.0, palmZ=-0.07, palmW=0.105, palmL=0.13, palmT=0.034, palmGap=0.002, palmTilt=0,
            fSide='left edge', fN=4, fLen=0.2, fR=0.02, fTaper=0.8, fSpace=0.043, fKnuckle=0, fCurl=90, fTip=90,
            fDroop=0, fGap=0.006, tOn='on', tZ=-0.096, tAcross=0.063, tLen=0.11, tR=0.022, tBase=50, tBend=60, tUp=50,
            wDrop=0.11, wBack=0.0, shY=-0.23, shZ=0.862, upL=0.415, foL=0.4, upR=0.05, foR=0.042, wrR=0.034, elbow=24)
# phone pose per pose (figure-local; z is multiplied by the figure height h). Mads set Normal; Lift, Show/tap and
# Call are the studio's starting poses (the kit's old ones) that he kept.
POSES = {'rest': ((0.585, 0.095, 1.02), (0, 15, 8)),
         'lift': ((0.42, -0.06, 1.14), (0, -10, 8)),
         'reach': ((0.64, -0.02, 1.03), (0, -20, 8)),
         'ear': ((0.03, -0.30, 1.25), (35, 0, -90))}
PHONE = (0.028, 0.2, 0.4)   # thickness, width, height of the lkit phone (ph_body)


def chain(root, side, lens, angs, tilt):
    """finger joints: starts pointing at the edge (y = side), each joint turns it round the vertical edge towards the
    screen (-x); tilt lifts the whole finger up (+) or down (-)"""
    p = Vector(root); th = 0.0; pts = [p.copy()]
    for L, a in zip(lens, angs):
        th += side * R(a)
        d = Vector((-math.sin(th) * side * math.cos(tilt), math.cos(th) * side * math.cos(tilt), math.sin(tilt)))
        p = p + d * L; pts.append(p.copy())
    return pts


def parts(H=HAND, phT=PHONE[0], phW=PHONE[1]):
    """the static hand in the studio frame: palm box, balls and tapered segments, the wrist point, the thumb set-up"""
    s = 1 if H['fSide'] == 'left edge' else -1
    back = phT / 2; edge = phW / 2
    out = {'palm': ((back + H['palmGap'] + H['palmT'] / 2, H['palmY'] * s, H['palmZ']), (H['palmT'], H['palmW'], H['palmL']), R(H['palmTilt'])),
           'balls': [], 'segs': [], 'fingers': []}
    fx = back + H['palmGap'] + H['palmT'] * 0.5
    kL = [1, 1.08, 1, 0.82]; n = int(H['fN']); fr = H['fR'] * (1.6 if n == 1 else 1)
    for i in range(n):
        k = 1 if n == 1 else kL[round(i * 3 / max(n - 1, 1))]
        fxf = max(fx, back + fr + 0.002)
        L1 = 0.42 * H['fLen'] * k; L2 = fxf + back + fr + 0.002; L3 = max(0.2 * H['fLen'] * k, 0.01)
        zt = H['palmZ'] + H['palmL'] / 2 - fr
        root = Vector((fxf, s * (edge + fr + H['fGap'] - L1 * math.cos(R(H['fKnuckle']))), zt - i * H['fSpace']))
        pts = chain(root, s, [L1, L2, L3], [H['fKnuckle'], H['fCurl'], H['fTip']], -R(H['fDroop']))
        out['fingers'].append(pts)
        rt = fr * H['fTaper']; rr = [fr + (rt - fr) * j / 3 for j in range(4)]
        out['balls'] += [(pts[j], rr[j], 'finger') for j in range(4)]
        out['segs'] += [(pts[j], pts[j + 1], rr[j], rr[j + 1], 'finger') for j in range(3)]
    wl = Vector((back + H['palmGap'] + H['palmT'] * 0.5 + H['wBack'], H['palmY'] * s, H['palmZ'] - H['palmL'] / 2 - H['wDrop']))
    out['wrist'] = wl
    out['balls'].append((wl, H['wrR'], 'wrist'))
    out['segs'].append((wl, Vector((out['palm'][0][0], out['palm'][0][1], H['palmZ'] - H['palmL'] * 0.3)), H['palmT'] * 0.5, H['palmT'] * 0.5, 'wrist'))   # heel of the hand, flat along the phone's back
    out['thumb'] = None
    if H['tOn'] == 'on':
        root = Vector((fx - H['palmT'] * 0.1, -s * (H['palmW'] / 2 - H['palmY'] + H['tAcross']), H['tZ']))
        pts = chain(root, -s, [H['tLen'] / 2] * 2, [H['tBase'], H['tBend']], R(H['tUp']))
        out['thumb'] = {'pts': pts, 'r': [H['tR'], H['tR'] * 0.91, H['tR'] * 0.82], 'len': H['tLen'] / 2}
    return out


def two_bone(a, b, L1, L2, pole):
    """middle joint of a two-segment limb from a to b, bending towards pole (a direction). Straight if out of reach."""
    d = b - a; dist = d.length; ax = d.normalized() if dist > 1e-9 else Vector((1, 0, 0))
    if dist >= L1 + L2 - 1e-4: return a + ax * (L1 * dist / (L1 + L2))
    if dist <= abs(L1 - L2): return a - ax * L1
    x = (L1 * L1 - L2 * L2 + dist * dist) / (2 * dist); y = math.sqrt(max(L1 * L1 - x * x, 0.0))
    perp = Vector(pole) - ax * Vector(pole).dot(ax)
    if perp.length < 1e-6: perp = Vector((0, 0, -1)) - ax * (-ax.z)
    return a + ax * x + perp.normalized() * y


def elbow(sh, wrist, H=HAND, side=-1):
    """the studio's arm IK: pole = straight down, turned round the shoulder-wrist line by H['elbow'] (+ = out)"""
    ax = (wrist - sh).normalized()
    down = Vector((0, 0, -1)) + ax * ax.z
    if down.length < 1e-4: down = Vector((-1, 0, 0))
    pole = Matrix.Rotation(side * R(H['elbow']), 3, ax) @ down.normalized()
    return two_bone(sh, wrist, H['upL'], H['foL'], pole)


def place(o, a, b):
    """put a depth-1 cone/cylinder (radii baked in the mesh) from a to b"""
    d = b - a
    o.location = (a + b) / 2; o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); o.scale = (1, 1, max(d.length, 1e-5))


def build(prefix, parent, mat, rot=None, k=1.0, phT=PHONE[0], phW=PHONE[1], names=None, H=HAND, thumb=True):
    """make the static hand under parent. rot (3x3) turns the studio frame into the parent's phone frame, k scales
    everything (lf's close-up phone); phT/phW are the phone size in the studio frame. names: part -> object name;
    default '<prefix>_hand' (palm), '<prefix>_fng' (fingers), '<prefix>_fngW' (wrist), '<prefix>_fngT' (thumb), so
    hide_self and the clip check treat them as hand. thumb=False leaves the thumb out (lf poses its own, to press).
    Returns (objects, parts())."""
    import kit
    rot = rot or Matrix.Identity(3)
    xf = lambda p: rot @ (Vector(p) * k)
    nm = names or {'palm': prefix + '_hand', 'finger': prefix + '_fng', 'wrist': prefix + '_fngW', 'thumb': prefix + '_fngT'}
    P = parts(H, phT, phW); objs = []
    loc, size, tilt = P['palm']
    o = kit.box(nm['palm'], tuple(v * k for v in size), xf(loc), mat, parent, bevel=min(size) * 0.48 * k)
    o.rotation_euler = (rot @ Matrix.Rotation(tilt, 3, 'X')).to_euler(); objs.append(o)
    for (p, r, tag) in P['balls']:
        objs.append(kit.sph(nm[tag], r * k, xf(p), mat, parent))
    for (a, b, r0, r1, tag) in P['segs']:
        c = kit.cyl(nm[tag], r0 * k, 1.0, (0, 0, 0), mat, parent, verts=14, r2=r1 * k)
        place(c, xf(a), xf(b)); objs.append(c)
    if thumb and P['thumb']:
        pts, rr = P['thumb']['pts'], P['thumb']['r']
        for p, r in zip(pts, rr): objs.append(kit.sph(nm['thumb'], r * k, xf(p), mat, parent))
        for i in range(2):
            c = kit.cyl(nm['thumb'], rr[i] * k, 1.0, (0, 0, 0), mat, parent, verts=14, r2=rr[i + 1] * k)
            place(c, xf(pts[i]), xf(pts[i + 1])); objs.append(c)
    return objs, P
