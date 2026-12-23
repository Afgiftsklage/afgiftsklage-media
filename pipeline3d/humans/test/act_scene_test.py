"""test/act_scene_test.py: the movement layer in real scenes (raised floors, a moving bus, children on adult seats, one
performance after another). Proves with numbers what ACT.md says; exit code 1 if anything fails.

    AFK_HUMANS=/path/humans.blend ~/bpyenv/bin/python -I test/act_scene_test.py [parts ...] [sheet=1]
    parts: child floor chain bus speed handover   (default: all; each builds its own small scene, 20-90 s)
    sheet=1: also writes contact sheets to /tmp/bench/scene/<name>.jpg (child sitting, three joins)

What is measured:
  jump      a joint moving in one frame (24 fps) more than in BOTH neighbouring frames by over 15 mm = a pop
  slide     the way a foot travels along the floor while it is on it, inside a cross-fade (limit 20 mm)
  base      the same call with floor_z / base: every joint moved by exactly that offset (0.05 mm)
  parent    figure parented to a moved and turned Empty, points in its space: every joint exactly where the Empty takes it
  stateless frames posed in another order give the same pose (0.05 mm)
"""
import sys, os, math, time, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
import bpy, numpy as np
import bench, human, act, travel, meet, hands, waiting
from mathutils import Vector, Matrix
R = math.radians; FPS = 24
BONES = ('pelvis', 'spine_03', 'head', 'upperarm_l', 'upperarm_r', 'lowerarm_l', 'lowerarm_r', 'hand_l', 'hand_r', 'index_03_l', 'index_03_r',
         'calf_l', 'calf_r', 'foot_l', 'foot_r', 'ball_l', 'ball_r')
FAILS = []; OUT = os.path.join(os.environ.get('BENCH_OUT', '/tmp/bench'), 'scene')

def check(name, value, limit, unit='mm', less=True):
    ok = value <= limit if less else value >= limit
    print('%-4s %-58s %9.3f %s  (%s %g)' % ('ok' if ok else 'FAIL', name, value, unit, '<=' if less else '>=', limit)); sys.stdout.flush()
    if not ok: FAILS.append(name)
    return ok

def fresh():
    bench._scene()

def cast(name, char, parent=None, **tints):
    P = human.build(name, char, 'real', tints=tints or {}, parent=parent); human.tune_poles(P); return P

def joints(P, extra=()):
    """world places of the main joints (and the head's far end: where the head points), metres"""
    bpy.context.view_layer.update(); W = P['arm'].matrix_world; pb = P['arm'].pose.bones
    d = {b: np.array(W @ pb[b].head) for b in BONES}; d['head_tip'] = np.array(W @ pb['head'].tail)
    for k, o in extra: d[k] = np.array(o.matrix_world.translation)
    return d

def record(pose, P, times, extra=()):
    out = []
    for t in times: pose(t); out.append(joints(P, extra))
    return out

def diff(a, b, off=None):
    """largest distance between two recordings (mm); off = a 4x4 the first is taken through first"""
    m = 0.0
    for x, y in zip(a, b):
        for k in x:
            p = x[k] if off is None else np.array(off @ Vector(x[k]))
            m = max(m, float(np.linalg.norm(p - y[k])))
    return m * 1000.0

def pops(rec, keys=None):
    """(mm, frame, joint): the worst one-frame jump beyond the motion round it"""
    worst = (0.0, 0, '')
    for k in (keys or rec[0].keys()):
        p = np.array([r[k] for r in rec]); d = np.linalg.norm(np.diff(p, axis=0), axis=1)
        for i in range(1, len(d) - 1):
            e = d[i] - max(d[i - 1], d[i + 1])
            if e > worst[0]: worst = (float(e), i, k)
    return worst[0] * 1000.0, worst[1], worst[2]

def slide(rec, floor=0.0, up=0.008):
    """mm a foot travels over the floor while it stands on it (ball joint within `up` of its lowest)"""
    out = 0.0
    for s in 'lr':
        p = np.array([r['ball_' + s] for r in rec]); z0 = p[:, 2].min(); on = p[:, 2] < z0 + up; d = 0.0
        for i in range(len(p) - 1):
            if on[i] and on[i + 1]: d += float(np.linalg.norm(p[i + 1, :2] - p[i, :2]))
        out = max(out, d)
    return out * 1000.0

def stateless(pose, P, times, extra=(), name='stateless'):
    a = record(pose, P, times, extra); order = list(range(len(times))); random.Random(5).shuffle(order); b = [None] * len(times)
    for i in order: pose(times[i]); b[i] = joints(P, extra)
    return check(name, diff(a, b), 0.05)

def sheet(name, pose, P, times, yaw=50.0, dist=3.2, z=0.9, cols=8, w=300, h=400, lens=45.0, center=None):
    """a contact sheet of small pictures, one per time, the camera following the figure"""
    from PIL import Image, ImageDraw
    os.makedirs(OUT, exist_ok=True); sc = bpy.context.scene; sc.render.resolution_x, sc.render.resolution_y = w, h; fs = []; y = R(yaw); cam = sc.camera
    for i, t in enumerate(times):
        pose(t); bpy.context.view_layer.update(); c = Vector(center) if center is not None else Vector(joints(P)['pelvis']); L = Vector((c.x, c.y, z)); cam.data.lens = lens
        cam.location = L + Vector((math.cos(y) * dist, math.sin(y) * dist, 0.35)); cam.rotation_euler = (L - cam.location).to_track_quat('-Z', 'Y').to_euler()
        p = os.path.join(OUT, '_%s_%03d.jpg' % (name, i)); sc.render.filepath = p; bpy.ops.render.render(write_still=True); fs.append((t, p))
    im = Image.new('RGB', (w * cols, h * ((len(fs) - 1) // cols + 1)), 'white'); d = ImageDraw.Draw(im)
    for i, (t, p) in enumerate(fs):
        x, yy = i % cols * w, i // cols * h; im.paste(Image.open(p), (x, yy)); d.text((x + 4, yy + 3), '%.2f' % t, fill='black'); os.remove(p)
    p = os.path.join(OUT, name + '.jpg'); im.save(p, quality=88); print('SHEET', p)

def seat_boxes(at, face=0.0, floor=0.0, top=0.49, name='seat'):
    """the bench's bus seat (cushion 0.44 deep, top at `top` over `floor`); -> the seat point"""
    c, s = math.cos(face), math.sin(face); x, y = at
    bench.box(name + '_cushion', (0.44, 0.46, 0.10), (x, y, floor + top - 0.05), '#3b4a63', rot=face)
    bench.box(name + '_base', (0.36, 0.40, top - 0.10), (x, y, floor + (top - 0.10) / 2), '#5b5f66', rot=face)
    bench.box(name + '_back', (0.08, 0.46, 0.62), (x - c * 0.25, y - s * 0.25, floor + top + 0.26), '#3b4a63', rot=face)
    return Vector((x - c * 0.04, y - s * 0.04, floor + top))

# ---------------------------------------------------------------- 1. children on adult seats
def part_child(o):
    fresh(); kids = {c: cast(c, c) for c in ('kid_7', 'kid_5')}; t0 = time.time(); human.add_phone(kids['kid_7'], 'r')
    for c, P in kids.items():
        for top in (0.45, 0.49):
            seat = (0.0, 0.0, top); G = act.Geom(P)
            for mood in (('calm', 'window', 'fidget', 'bored', 'phone', 'ride') if (c, top) == ('kid_7', 0.49) else ('calm',)):
                kw = dict(sway=waiting.Sway(12.0, seed=2)) if mood == 'ride' else {}
                w = waiting.sit(P, seat, 0.0, 12.0, 'calm' if mood == 'ride' else mood, seed=3, look={'window': (1, -3, 1.3)}, **kw)
                rec = record(lambda t: w.pose(P, t), P, [i / 6.0 for i in range(72)]); tag = '%s seat %.2f %s: ' % (c, top, mood)
                lo = min(min(r['ball_l'][2], r['ball_r'][2]) for r in rec); check(tag + 'feet off the floor (lowest ball joint)', lo * 1000, 40.0, less=False)
                kn = max(abs(r['calf_' + s][0] - 0.26) for r in rec for s in 'lr'); check(tag + 'knees at the cushion edge (0.26 m), off by', kn * 1000, 50.0)
                ang = [math.degrees(math.atan2(r['foot_' + s][0] - r['calf_' + s][0], r['calf_' + s][2] - r['foot_' + s][2])) for r in rec for s in 'lr']
                check(tag + 'lower legs hang (degrees from plumb, most)', max(abs(a) for a in ang), 40.0, 'deg')
                check(tag + 'legs swing now and then (range of that angle)', max(ang) - min(ang), 8.0, 'deg', less=False)
                hip = np.mean([r['pelvis'][2] for r in rec]); check(tag + 'hips on the cushion (pelvis over the seat top)', (hip - top) * 1000, 150.0)
                check(tag + 'hips on the cushion (not in it)', (hip - top) * 1000, 30.0, less=False)
                p = pops(rec[::1]); check(tag + 'no pop (6 fps steps are coarse: limit 60)', p[0], 60.0)
            if (c, top) == ('kid_7', 0.49):
                stateless(lambda t: w.pose(P, t), P, [0.5, 3.0, 7.25, 11.0], name='kid_7 seat 0.49: waiting.sit stateless')
    P = kids['kid_7']; seat = (0.0, 0.0, 0.49)
    b = meet.seated(P, seat, 0.0, 4.0); b.pose(P, 1.0); j = joints(P); check('kid_7 meet.seated: feet off the floor', min(j['ball_l'][2], j['ball_r'][2]) * 1000, 40.0, less=False)
    for fn, call in (('sit_down', lambda: meet.sit_down(P, seat, 0.0)), ('walk_sit', lambda: meet.walk_sit(P, [(2.0, 0.5)], seat, 0.0)), ('stand_up', lambda: meet.stand_up(P, seat, 0.0))):
        try: call(); ok = 0.0
        except ValueError as e: ok = 1.0 if 'waiting.sit' in str(e) else 0.5
        check('kid_7 meet.%s on a 0.49 m seat: a ValueError that says what to do' % fn, ok, 1.0, '', less=False)
    lowP = kids['kid_7']; b = meet.sit_down(lowP, (0.0, 0.0, 0.30), 0.0); b.pose(lowP, 3.0); check('kid_7 meet.sit_down on a 0.30 m seat still works', 1.0, 1.0, '', less=False)
    print('child: %.0f s' % (time.time() - t0))
    if o.get('sheet'):
        seat_boxes((0.04, 0.0)); P = kids['kid_7']; P['ph'].hide_render = True; kids['kid_5']['root'].location = (0, 30, 0)
        w = waiting.sit(P, (0.0, 0.0, 0.49), 0.0, 12.0, 'calm', seed=3, look={'window': (1, -3, 1.3)})
        def pose(t):
            w.pose(P, t); kids['kid_5']['root'].location = (0, 30, 0)
        sheet('child_sit', pose, P, [i * 0.5 for i in range(16)], yaw=-62, dist=2.3, z=0.62)
        sheet('child_sit_front', pose, P, [i * 0.75 for i in range(8)], yaw=12, dist=2.3, z=0.62)

# ---------------------------------------------------------------- 3. one performance after another
def _join(name, P, A, B, T, blend=0.6, extra=(), o=None, floor=0.0, sheet_kw=None, slide_lim=20.0):
    ch = act.Chain(P, [(0.0, A), (T, B)], blend=blend); f = lambda t: ch.pose(t)
    act._pose_obj(A, P, T); a = joints(P); act._pose_obj(B, P, 0.0); b = joints(P); cut = max(float(np.linalg.norm(a[k] - b[k])) for k in a) * 1000
    times = [T - 0.5 + i / FPS for i in range(int((blend + 1.0) * FPS) + 1)]; rec = record(f, P, times, extra); p = pops(rec)
    print('     %s: a hard cut at %.2f s would jump %.0f mm' % (name, T, cut))
    check(name + ': worst one-frame jump beyond the motion (%s, %.2f s)' % (p[2], times[p[1]]), p[0], 15.0)
    win = [r for t, r in zip(times, rec) if T - 0.05 <= t <= T + blend + 0.05]; check(name + ': feet slide on the floor in the cross-fade', slide(win), slide_lim)
    act._pose_obj(A, P, T - 0.5); a0 = joints(P); f(T - 0.5); check(name + ': before the join it is the first one, untouched', diff([a0], [joints(P)]), 0.05)
    act._pose_obj(B, P, blend + 0.5); b0 = joints(P); f(T + blend + 0.5); check(name + ': after the join it is the second one, untouched', diff([b0], [joints(P)]), 0.05)
    stateless(f, P, [T - 0.2, T + 0.1, T + 0.3, T + 0.5, T + blend + 0.2], extra, name + ': stateless')
    if o and o.get('sheet') and sheet_kw is not None: sheet('join_' + name.split(':')[0].replace(' ', '_').replace('>', 'to').replace('.', '_'), f, P, [T - 0.3 + i * 0.1 for i in range(16)], **sheet_kw)
    return ch

def part_chain(o):
    only = o.get('only', ''); sk = dict(yaw=55, dist=3.4)
    def want(n): return not only or n in only.split(',')
    def start():
        fresh(); her = cast('her', 'pax_f', sweater='#f6c419', pants='#283040'); w = travel.go(her, [(0, 0), (3.0, 0)], seed=3); return (her, w) + act.where(w) + (w.seconds - 0.65,)
    if want('stand'):
        her, w, x, y, f, T = start(); human.add_phone(her, 'r'); ph = [('phone', her['ph'])]
        for mood in ('calm', 'phone', 'bored'):
            v = waiting.stand(her, (x, y), f, 6.0, mood, seed=4); d = act.start_at(v, w); her['ph'].hide_render = mood != 'phone'
            _join('go -> waiting.stand %s' % mood, her, w, v, T, extra=ph if mood == 'phone' else (), o=o, sheet_kw=sk if mood == 'phone' else None)
            print('     (stand built at act.where: off by %.0f mm, %.1f deg before act.start_at)' % (1000 * math.hypot(d[0], d[1]), d[2]))
    if want('hands'):                                               # (the phone is in the pocket and the slip on the tray until the hand takes them: not followed here)
        her, w, x, y, f, T = start(); human.add_phone(her, 'r')
        a = hands.phone_check(her, (x, y), f, t0=0.9); act.start_at(a, w); _join('go -> hands.phone_check', her, w, a, T, o=o, sheet_kw=sk)
        her, w, x, y, f, T = start(); human.add_card(her, 'r')
        slip = Matrix.Translation((x + 0.40, y - 0.12, 0.875)) @ Matrix.Rotation(-math.pi / 2, 4, 'Z')
        a = hands.take_ticket(her, (x, y), f, ticket=slip, t0=1.0); _join('go -> hands.take_ticket', her, w, a, T)
        a = hands.tap_reader(her, (3.4 + 0.23, -0.42, 1.12), stop=(3.4, 0), face=0.0, face_n=(math.cos(R(155)), math.sin(R(155)), 0.0))
        x0, y0, f0 = act.where(a, 0.0); w2 = travel.go(her, [(x0 - 2.2, y0), (x0, y0), (x0 + 1.5, y0)], seed=3, stop=False)       # walking -> an actor that walks in: joined in mid-stride
        tj = float(np.argmin(np.abs(w2.pel[:, 0] - x0))) / act.FPS; tb = act.best_cut(w2.m, a.pf.m, wa=((tj - 0.6) / w2.seconds, (tj + 0.6) / w2.seconds), wb=(0.0, 0.15))
        act.start_at(a, w2, tb[0], tb[1]); ch = act.Chain(her, [(0.0, w2), (tb[0], a, tb[1])], blend=0.4); times = [tb[0] - 0.5 + i / FPS for i in range(40)]
        rec = record(lambda t: ch.pose(t), her, times); p = pops(rec)
        own = max(pops(record(lambda t: w2.pose(her, t), her, times))[0], pops(record(lambda t: a.pose(t), her, [t - tb[0] + tb[1] for t in times]))[0])
        check('go (walking) -> hands.tap_reader (walks in): worst one-frame jump (%s) beyond the two walks\' own (%.0f mm)' % (p[2], own), p[0] - own, 15.0)
        check('go (walking) -> hands.tap_reader: feet slide (two strides mixed: limit 60)', slide([r for t, r in zip(times, rec) if tb[0] <= t <= tb[0] + 0.45]), 60.0)
        if o.get('sheet'): sheet('join_go_to_tap_reader', lambda t: ch.pose(t), her, [tb[0] - 0.3 + i * 0.1 for i in range(16)], **sk)
    if want('sit'):
        her, w, x, y, f, T = start()
        seat = seat_boxes((0.04, 0.0)); b = meet.walk_sit(her, [(3.2, 0.75)], seat, 0.0, seconds=7.0); s = waiting.sit(her, seat, 0.0, 8.0, 'calm', seed=21)
        _join('meet.walk_sit -> waiting.sit', her, b, s, b.t_sit + 1.6, o=o, sheet_kw=dict(yaw=-52, dist=3.0), slide_lim=30.0)
        u = meet.stand_up(her, seat, 0.0, t0=1.5, seconds=6.0); _join('waiting.sit -> meet.stand_up', her, s, u, 3.0, slide_lim=30.0)
    if want('walk'):
        her, w, x, y, f, T = start()
        st = meet.standing(her, (x, y), f, 6.0); act.start_at(st, w); _join('travel.go -> meet.standing', her, w, st, T)
        st = meet.standing(her, (0, 0), 0.0, 6.0); x, y, f = act.where(st, 2.0); g = travel.go(her, [(x, y), (x + 3.0, y)], face_start=f, t_go=0.9, seed=2); act.start_at(g, st, 2.0)
        _join('meet.standing -> travel.go', her, st, g, 2.0)
        v = waiting.stand(her, (0, 0), 0.0, 6.0, 'calm', seed=4); x, y, f = act.where(v, 3.0); r = travel.go(her, [(x, y), (x + 7.0, y)], face_start=f, style='run', t_go=0.9, seed=2); act.start_at(r, v, 3.0)
        _join("waiting.stand -> travel.go(style='run')", her, v, r, 3.0, o=o, sheet_kw=dict(yaw=60, dist=4.0))

# ---------------------------------------------------------------- 2. raised floors: floor_z= and base= on every object
def _same(name, P, poses, times, offs, extra=()):
    """poses[0] is the reference; every other one must be the same motion moved by its offset"""
    ref = record(poses[0], P, times, extra)
    for i, (f, off) in enumerate(zip(poses[1:], offs)):
        check('%s [%d]: every joint moved by exactly %s' % (name, i + 1, tuple(off)), diff(ref, record(f, P, times, extra), Matrix.Translation(off)), 0.05)

def part_floor(o):
    fresh(); her = cast('her', 'pax_f'); him = cast('him', 'pax_m'); insp = cast('insp', 'insp_b'); Z = (0.0, 0.0, 0.30); B = (1.0, 2.0, 0.30); ts = [0.4, 2.0, 3.7]
    human.add_card(her, 'r'); human.add_card(insp, 'r'); card = [('card', her['card'])]
    # waiting
    mk = lambda **kw: waiting.stand(her, kw.pop('xy', (1.0, 2.0)), 0.5, 5.0, 'bored', seed=4, **kw); a, b, c = mk(), mk(floor_z=0.30), mk(xy=(0.0, 0.0), base=B)
    _same('waiting.stand floor_z / base', her, [lambda t, w=w: w.pose(her, t) for w in (a, b, c)], ts, [Z, Z])
    mk = lambda z=0.49, **kw: waiting.sit(her, (0.0, 0.0, z), 0.0, 5.0, 'calm', seed=21, **kw); a, b, c = mk(), mk(0.79, floor_z=0.30), mk(base=B)
    _same('waiting.sit floor_z (was 0.30 m too low) / base', her, [lambda t, w=w: w.pose(her, t) for w in (a, b, c)], ts, [Z, B])
    r = []                                                           # (each looks at the other's LAST built waiting object: one pair at a time)
    for kw in ({}, dict(floor_z=0.30)):
        w = waiting.talk(her, him, (0, 0), 0.0, 5.0, seed=1, **kw); r.append(record(lambda t: (w[0].pose(her, t), w[1].pose(him, t)), him, ts))
    check('waiting.talk floor_z: every joint moved by exactly (0, 0, 0.3)', diff(r[0], r[1], Matrix.Translation(Z)), 0.05)
    # hands
    fn = (math.cos(R(155)), math.sin(R(155)), 0.0); mk = lambda rz=1.12, **kw: hands.tap_reader(her, (0.23, -0.42, rz), stop=(0, 0), face=0.0, face_n=fn, **kw); a, b = mk(), mk(1.42, floor_z=0.30)
    _same('hands.tap_reader floor_z (reader 0.30 higher too)', her, [lambda t, w=w: w.pose(t) for w in (a, b)], [a.marks['touch'] - 0.4, a.marks['touch'] + 0.1], [Z], card)
    mk = lambda z=1.5, **kw: hands.card_from_pocket(her, (0, 0), 0.0, show_to=(1.1, 0.0, z), t0=0.6, **kw); a, b = mk(), mk(1.8, floor_z=0.30)
    _same('hands.card_from_pocket floor_z', her, [lambda t, w=w: w.pose(t) for w in (a, b)], [0.5, 2.6, 4.0], [Z], card)
    human.add_phone(her, 'l')
    hands.phone_check(her, (0, 0), 0.0)                              # (the first actor built puts the phone in the pocket; the next ones find it there)
    a = hands.phone_check(her, (0, 0), 0.0, t0=0.5); b = hands.phone_check(her, (0, 0), 0.0, t0=0.5, floor_z=0.30); c = hands.phone_check(her, (0, 0), 0.0, t0=0.5, base=B)
    _same('hands.phone_check floor_z / base', her, [lambda t, w=w: w.pose(t) for w in (a, b, c)], [0.4, 2.0, 3.5], [Z, B], [('phone', her['ph'])])
    slip = Matrix.Translation((0.40, -0.12, 0.875)) @ Matrix.Rotation(-math.pi / 2, 4, 'Z'); a = hands.take_ticket(her, (0, 0), 0.0, ticket=slip, t0=0.5)
    b = hands.take_ticket(her, (0, 0), 0.0, ticket=Matrix.Translation(Z) @ slip, t0=0.5, floor_z=0.30)
    _same('hands.take_ticket floor_z (machine 0.30 higher too)', her, [lambda t, w=w: w.pose(t) for w in (a, b)], [0.3, a.marks['grab'] - 0.1, a.marks['grab'] + 0.6], [Z])
    # meet
    a = meet.seated(him, (0, 0, 0.49), 0.0, 5.0); b = meet.seated(him, (0, 0, 0.79), 0.0, 5.0, floor_z=0.30); c = meet.seated(him, (0, 0, 0.49), 0.0, 5.0, base=B)
    _same('meet.seated floor_z / base', him, [lambda t, w=w: w.pose(him, t) for w in (a, b, c)], [0.5, 3.0], [Z, B])
    mk = lambda **kw: meet.walk_up(insp, (3.75, -0.72), (0.80, -0.62), (0.1, 0.0), 7.0, **kw); a, b, c = mk(), mk(floor_z=0.30), mk(base=B)
    _same('meet.walk_up floor_z / base', insp, [lambda t, w=w: w.pose(insp, t) for w in (a, b, c)], [0.5, 2.0, 5.0], [Z, B])
    seat = (0.0, 0.0, 0.49); a = meet.sit_down(her, seat, 0.0, t0=0.3, seconds=5.0); b = meet.sit_down(her, (0, 0, 0.79), 0.0, t0=0.3, seconds=5.0, floor_z=0.30); c = meet.sit_down(her, seat, 0.0, t0=0.3, seconds=5.0, base=B)
    _same('meet.sit_down floor_z / base', her, [lambda t, w=w: w.pose(her, t) for w in (a, b, c)], [0.2, 2.0, 4.0], [Z, B])
    def pair(**kw):
        h = meet.Handover(her, insp, t0=0.8, after=meet.card_read, **kw); b1 = meet.standing(her, (0, 0), 0.0, 5.0, leans=[h], toward=(1.12, 0), **kw)
        b2 = meet.standing(insp, (1.12, 0), R(180), 5.0, 'calm', leans=[h], toward=(0, 0), **kw); return lambda t: (b1.pose(her, t), b2.pose(insp, t), h.pose(t))
    _same('meet.standing + Handover floor_z', her, [pair(), pair(floor_z=0.30)], [0.5, 1.9, 3.5], [Z], [('card', her['card']), ('card_i', insp['card'])])
    # travel
    def walk(**kw):
        w = travel.go(her, [(0, 0), (3.0, 0)], seed=3, **kw); z = kw.get('floor_z', 0.0); c = travel.Suitcase(her, w, 'r', name='case%d' % int(z * 100))
        rl = travel.Rail(her, w, 'l', [(0.8, 0.45, 0.95 + z), (2.2, 0.45, 0.95 + z)])
        return (lambda t: (w.pose(her, t), c.pose(her, t), rl.pose(her, t))), c.root
    (f0, c0), (f1, c1) = walk(), walk(floor_z=0.30); r0 = record(f0, her, [0.5, 1.8, 2.6], [('case', c0)]); r1 = record(f1, her, [0.5, 1.8, 2.6], [('case', c1)])
    check('travel.go + Suitcase + Rail floor_z: every joint and the case moved by exactly (0, 0, 0.3)', diff(r0, r1, Matrix.Translation(Z)), 0.05)
    if o.get('dog', '1') == '1':
        import dog, doghand
        D = dog.build('dog', lead=False); x0 = doghand.Lap(her, D, (0, 0, 0.49), 0.0); x1 = doghand.Lap(her, D, (0, 0, 0.79), 0.0, floor_z=0.30); dg = lambda: np.array(D['last']['out']['head'][1])
        r = []
        for x in (x0, x1): x.pose(1.5); j = joints(her); j['dog'] = dg(); r.append(j)
        check('doghand.Lap floor_z (was 0.30 m too low): person and dog moved by exactly (0, 0, 0.3)', diff([r[0]], [r[1]], Matrix.Translation(Z)), 0.05)
        D2 = dog.build('dog2', lead=True, lead_len=1.05); x0 = doghand.Lead(her, D2, start=(-2, 0), face=0.0); x1 = doghand.Lead(her, D2, start=(-2, 0), face=0.0, floor_z=0.30); dg = lambda: np.array(D2['last']['out']['head'][1]); r = []
        for x in (x0, x1): x.pose(1.5); j = joints(her); j['dog'] = dg(); r.append(j)
        check('doghand.Lead floor_z: person and dog moved by exactly (0, 0, 0.3)', diff([r[0]], [r[1]], Matrix.Translation(Z)), 0.05)

# ---------------------------------------------------------------- 4. a bus that moves, the people parented to it
def part_bus(o):
    fresh(); bus = bpy.data.objects.new('bus', None); bpy.context.scene.collection.objects.link(bus)
    her = cast('her', 'pax_f', parent=bus); him = cast('him', 'pax_m', parent=bus); human.add_card(her, 'r'); card = [('card', her['card'])]
    def drive(t):                                                      # along a bend, climbing a little, leaning into it
        if t is None: bus.location = (0, 0, 0); bus.rotation_euler = (0, 0, 0)
        else: bus.location = (12.0 + 6.0 * t, -3.0 + 0.8 * t * t, 0.4 + 0.05 * t); bus.rotation_euler = (R(2.0), R(-1.5), R(25.0 + 9.0 * t))
        bpy.context.view_layer.update(); return bus.matrix_world.copy()
    def both(name, P, pose, times, extra=()):
        drive(None); ref = record(pose, P, times, extra); m = 0.0
        for i, t in enumerate(times):
            M = drive(t); pose(t); m = max(m, diff([ref[i]], [joints(P, extra)], M))
        drive(None); check(name + ': on the moving bus every joint is where the bus takes it', m, 0.05)
    eye = (1.1, 0.0, 1.55); ts = [0.4, 1.7, 3.1]
    w = waiting.stand(her, (0.5, 0.2), 0.0, 5.0, 'watch', seed=24, sway=waiting.Sway(5.0, seed=2), rail=('l', (0.82, 0.45, 1.25)), look={'bus': (6, 2, 1.4), 'near': [him]})
    v = waiting.sit(him, (2.0, 0.0, 0.49), R(180), 5.0, 'window', seed=3, look={'window': (2.0, -3, 1.3)})
    both('waiting.stand (rail, looks, a neighbour to look at)', her, lambda t: (v.pose(him, t), w.pose(her, t)), ts)
    both('waiting.sit (window look)', him, lambda t: v.pose(him, t), ts)
    g = travel.go(her, [(0, 0), (3.0, 0)], seed=3); rl = travel.Rail(her, g, 'l', [(0.8, 0.45, 0.95), (2.2, 0.45, 0.95)]); pl = travel.Pole(her, g, 'l', (1.5, 0.42)); cs = travel.Suitcase(her, g, 'r')
    gz = act.Gaze([(0.0, None), (0.8, (4.0, 1.5, 1.2)), (2.0, lambda t: bus.matrix_world @ Vector((4.0, -2.0, 1.6)))])
    both('travel.go + Rail + Gaze (a point, then a function of t)', her, lambda t: (g.pose(her, t), rl.pose(her, t), gz.pose(her, t)), [0.5, 1.4, 2.0, 2.9])
    both('travel.go + Pole + Suitcase', her, lambda t: (g.pose(her, t), pl.pose(her, t), cs.pose(her, t)), [0.5, 1.4, 2.0, 2.9], [('case', cs.root)])
    check('  (the pole and the rail are really taken: seconds of hold)', min(pl.b - pl.a, rl.b - rl.a), 0.15, 's', less=False)
    a = hands.card_from_pocket(her, (0, 0), 0.0, show_to=eye, t0=0.6); both('hands.card_from_pocket (show_to a point)', her, lambda t: a.pose(t), [0.5, 2.6, 4.0], card)
    a2 = hands.card_from_pocket(her, (0, 0), 0.0, show_to=lambda t: bus.matrix_world @ Vector(eye), t0=0.6); both('hands.card_from_pocket (show_to a function of t)', her, lambda t: a2.pose(t), [0.5, 2.6, 4.0], card)
    drive(None); r0 = record(lambda t: a.pose(t), her, [2.6, 4.0], card); M = drive(1.0); a3 = hands.card_from_pocket(her, (0, 0), 0.0, show_to=eye, t0=0.6)
    check('hands.card_from_pocket BUILT while the bus is somewhere else: the same', diff(r0, record(lambda t: a3.pose(t), her, [2.6, 4.0], card), M), 0.05); drive(None)
    fn = (math.cos(R(155)), math.sin(R(155)), 0.0); a = hands.tap_reader(her, (0.23, -0.42, 1.12), stop=(0, 0), face=0.0, face_n=fn)
    both('hands.tap_reader (reader on the bus)', her, lambda t: a.pose(t), [a.marks['touch'] - 0.4, a.marks['touch'] + 0.1, a.marks['touch'] + 1.0], card)
    slip = Matrix.Translation((0.40, -0.12, 0.875)) @ Matrix.Rotation(-math.pi / 2, 4, 'Z'); a = hands.take_ticket(her, (0, 0), 0.0, ticket=slip, t0=0.5)
    both('hands.take_ticket (machine on the bus)', her, lambda t: a.pose(t), [0.3, a.marks['grab'] - 0.1, a.marks['grab'] + 0.6, a.marks['read']], card)

# ---------------------------------------------------------------- 5. speed: one grip fit per hold
def _reset_grips(P, locs):
    for k in ('_meet_grip', 'grasp_placed', 'meet_primed', 'still', 'held'): P.pop(k, None)
    for o_, l in locs: o_.location = l.copy()

def part_speed(o):
    fresh(); him = cast('him', 'pax_m'); insp = cast('insp', 'insp_b'); human.dress_inspector(insp, 'bus'); human.add_phone(him, 'r'); human.add_scanner(insp, 'l')
    seat = Vector((0, 0, 0.49)); human.ALIVE = 1.0; props = [('phone', him['ph']), ('scanner', insp['scanner'])]; locs = [(him['ph'], him['ph'].location.copy()), (insp['scanner'], insp['scanner'].location.copy())]
    sc = meet.Scan(insp, him, t0=1.0); b1 = meet.seated(him, seat, 0.0, 8.0, leans=[sc], toward=(1.12, -0.16), deg=22.0)
    b2 = meet.standing(insp, (1.12, -0.16), R(172), 8.0, 'calm', leans=[sc], toward=(0.3, 0), deg=9.0)
    def scan(t): b1.pose(him, t); b2.pose(insp, t); sc.pose(t)
    def timed(f, times):
        f(times[0]); out = []
        for t in times: t0 = time.time(); f(t); bpy.context.view_layer.update(); out.append(time.time() - t0)
        return float(np.median(out)), max(out)
    times = [0.5 + i * 0.25 for i in range(22)]; md, mx = timed(scan, times)
    check('scan at human.ALIVE = 1: seconds a frame (median; was 3.2)', md, 0.8, 's'); print('     slowest frame %.2f s' % mx)
    stateless(scan, insp, [1.0, 2.6, 3.4, 5.0], props, name='scan: stateless (frames in another order)')
    ref = record(scan, insp, [2.6], props + [('pax_index', None)][:0]); refp = record(scan, him, [2.6])
    _reset_grips(him, locs[:1]); _reset_grips(insp, locs[1:]); scan(5.2); got = record(scan, insp, [2.6], props)
    check('scan: the one grip fit made on another frame first (caches emptied): the same pose', diff(ref, got), 0.3)
    b3 = meet.walk_up(insp, (3.75, -0.72), (0.80, -0.62), (0.1, 0.0), 9.0); b4 = meet.seated(him, seat, 0.0, 9.0)
    def appr(t):
        b3.pose(insp, t); b4.pose(him, t); act.lap(him, 'l', 1.0); meet.scanner_hang(insp, 'l')
        meet.phone_up(him, human.eye_world(insp), act.bell((t - b3.t_say - 0.9) / 0.85), 'r', t, out=0.40, tip=0.5)
    md, mx = timed(appr, [0.5 + i * 0.4 for i in range(20)]); check('approach at human.ALIVE = 1: seconds a frame (median; was 3.4)', md, 0.8, 's'); print('     slowest frame %.2f s' % mx)
    stateless(appr, him, [1.0, 4.0, 6.5, 8.0], props, name='approach: stateless')
    human.ALIVE = 0.0

# ---------------------------------------------------------------- 6. a handover from 0.8 to 1.4 m apart
def part_handover(o):
    fresh(); her = cast('her', 'pax_f'); insp = cast('insp', 'insp_b'); human.add_card(her, 'r'); human.add_card(insp, 'r'); human.ALIVE = 0.0
    for d in (0.8, 1.0, 1.12, 1.2, 1.3, 1.4):
        h = meet.Handover(her, insp, t0=1.0, after=meet.card_read); b1 = meet.standing(her, (0, 0), 0.0, 6.0, leans=[h], toward=(d, 0))
        b2 = meet.standing(insp, (d, 0), R(180), 6.0, 'calm', leans=[h], toward=(0, 0)); rec = []; times = [0.5 + i / FPS for i in range(int(4.0 * FPS))]
        for t in times:
            b1.pose(her, t); b2.pose(insp, t); h.pose(t); bpy.context.view_layer.update(); j = joints(her); k = joints(insp)
            o_ = her['card'] if not her['card'].hide_render else insp['card']; rec.append(dict(card=np.array(o_.matrix_world.translation), **{'g_' + n: v for n, v in j.items()}, **{'t_' + n: v for n, v in k.items()}))
        p = pops(rec, ['card']); q = pops(rec)
        check('handover %.2f m apart: the card that shows, worst one-frame jump (%.2f s; swap at %.2f)' % (d, times[p[1]], h.t_swap), p[0], 15.0)
        check('handover %.2f m apart: bodies, worst one-frame jump (%s)' % (d, q[2]), q[0], 15.0)
        check('handover %.2f m apart: feet slide' % d, max(slide([{k_[2:]: v for k_, v in r.items() if k_.startswith(pre)} for r in rec]) for pre in ('g_', 't_')), 25.0)
        if o.get('sheet') and d == 1.4:
            sheet('handover_140', lambda t: (b1.pose(her, t), b2.pose(insp, t), h.pose(t)), her, [0.4 + i * 0.2 for i in range(16)], yaw=-80, dist=4.2, center=(0.7, 0, 0))

PARTS = dict(child=part_child, floor=part_floor, chain=part_chain, bus=part_bus, speed=part_speed, handover=part_handover)

def main(argv):
    o = dict(a.split('=', 1) for a in argv if '=' in a); names = [a for a in argv if '=' not in a] or list(PARTS)
    for n in names:
        print('---- ' + n); t0 = time.time(); PARTS[n](o); print('---- %s: %.0f s' % (n, time.time() - t0))
    print('FAILED: ' + ', '.join(FAILS) if FAILS else 'ALL OK'); sys.exit(1 if FAILS else 0)

if __name__ == '__main__': main(sys.argv[1:])
