"""test/bench_travel.py: stages for getting from A to B (travel.py) + variants 'act' (travel.go / turn / steps /
Suitcase) and 'old' (today's human.pose(..., walk_k, dist, ground=), written the way bench.py writes 'old')."""
import math, sys, os
import bpy
import bench, human, act, travel, face as hface
from bench import walk_to, rm, eio, eo, clamp, lerp, cam_follow, cam34, box
from mathutils import Vector
R = math.radians

def _eyes(P, t, at, **kw): hface.life(P, t, look_at=Vector(at), **kw)

def _cam_climb(S, fig, yaw, dist, lens=45.0):
    """bench.cam_with for stairs: the camera rises and sinks with the hips"""
    def at(t):
        P = S.figs[fig]; return P['arm'].matrix_world @ P['arm'].pose.bones['pelvis'].head
    return dict(loc=lambda t: (at(t).x + math.cos(R(yaw)) * dist, at(t).y + math.sin(R(yaw)) * dist, at(t).z + 0.2), look=lambda t: (at(t).x, at(t).y, at(t).z - 0.05), lens=lens)

# ------------------------------------------------------------------ walk_turn_go: 3 m, a 90 degree corner, 2 m, stop
@bench.stage('walk_turn_go')
def _(S):
    """she walks 3 m along +x, turns the corner to her left, walks 2 m along +y and stops on the mark"""
    S.cast('her', 'pax_f', {'sweater': '#f6c419', 'pants': '#283040'})
    S.mark = dict(a=Vector((-3.0, 0, 0)), b=Vector((0, 0, 0)), c=Vector((0, 2.0, 0)))
    box('mark_c', (0.30, 0.30, 0.004), (0, 2.0, 0.002), '#d94f3a')
    S.dur = 7.5; S.cam = bench.cam_with(S, 'her', yaw=-48, dist=3.9)

@bench.register('walk_turn_go', 'old')
def _(S):
    her = S.figs['her']; M = S.mark
    T1 = walk_to(M['a'], M['b'], 0.0, 0.4)[3]
    T2 = walk_to(M['b'], M['c'], 0.0, T1 - 0.3)[3]
    S.dur = T2 + 1.0
    def pose(t):
        if t < T1 - 0.15: loc, k, d, _ = walk_to(M['a'], M['b'], t, 0.4); k = max(k, rm(t, 0.4, 0.7) * 1.0) if t > 1 else k
        else:
            loc, k, d, _ = walk_to(M['b'], M['c'], t, T1 - 0.3); d += 3.0; k = max(k, 1 - rm(t, T2 - 0.3, T2))  if t < T2 - 0.3 else k
        face = R(90) * eio(rm(t, T1 - 0.45, T1 + 0.25))                      # the corner: the root turns while she walks
        human.pose(her, loc, face, t, walk_k=k, dist=d, arms='swing')
        _eyes(her, t, loc + Vector((4 * math.cos(face), 4 * math.sin(face), 1.4)))
    return pose

@bench.register('walk_turn_go', 'act')
def _(S):
    her = S.figs['her']; M = S.mark
    w = travel.go(her, [M['a'], M['b'], M['c']], t_go=0.4, seed=int(os.environ.get('TV_SEED', 1)), style=os.environ.get('TV_STYLE', 'plain'))
    S.perf = w; S.dur = w.seconds; print('travel', w.info, w.marks)
    gz = act.Gaze([(0.0, None)])
    def pose(t):
        w.pose(her, t); gz.pose(her, t)
    return pose

# ------------------------------------------------------------------ turn_52: walk, stop, then turn 52 degrees standing
@bench.stage('turn_52')
def _(S):
    """he walks 2.5 m, stops, waits a moment, then turns 52 degrees to his left while standing (a waiting passenger
    who turns to look down the road; the old way slides both feet round)"""
    S.cast('him', 'pax_m')
    S.mark = dict(a=Vector((-2.5, 0, 0)), b=Vector((0, 0, 0)), face1=R(52), look=Vector((4, 5.1, 1.3)))
    S.dur = 6.5; S.cam = cam_follow(S, 'him', (0.2, 0.2), yaw=25, dist=4.6, lead=(0, 0.0))

@bench.register('turn_52', 'old')
def _(S):
    him = S.figs['him']; M = S.mark
    T = walk_to(M['a'], M['b'], 0.0, 0.4)[3]; S.dur = T + 2.6
    def pose(t):
        loc, k, d, _ = walk_to(M['a'], M['b'], t, 0.4)
        face = M['face1'] * eio(rm(t, T + 0.6, T + 1.5))
        human.pose(him, loc, face, t, walk_k=k, dist=d, arms='swing')
        human.look(him, 0.0, 0.25 * eio(rm(t, T + 0.5, T + 0.9)) * (1 - eio(rm(t, T + 1.0, T + 1.5))))
        _eyes(him, t, M['look'] if t > T + 0.45 else loc + Vector((4, 0, 1.4)))
    return pose

@bench.register('turn_52', 'act')
def _(S):
    him = S.figs['him']; M = S.mark
    w = travel.go(him, [M['a'], M['b']], face_end=M['face1'], turn_wait=0.1, t_go=0.4, seed=int(os.environ.get('TV_SEED', 2)))
    S.perf = w; S.dur = w.seconds; print('travel', w.info, w.marks)
    gz = act.Gaze([(0.0, None), (w.marks['arrive'] + 0.25, M['look'])])
    def pose(t):
        w.pose(him, t); gz.pose(him, t)
    return pose

# ------------------------------------------------------------------ walk_people: three people, each with their own gait
@bench.stage('walk_people')
def _(S):
    """a man, a woman and a child each walk 5 m and stop, side by side but not together: three people, three gaits"""
    S.cast('him', 'pax_m'); S.cast('her', 'pax_f', {'sweater': '#f6c419', 'pants': '#283040'}); S.cast('kid', 'kid_5', {'tee': '#f2c14e'})
    S.mark = dict(him=(Vector((-5.0, 0.9, 0)), Vector((0.0, 0.9, 0)), 0.3), her=(Vector((-5.0, 0.0, 0)), Vector((0.2, 0.0, 0)), 0.7), kid=(Vector((-4.2, -0.9, 0)), Vector((0.1, -0.9, 0)), 0.5))
    S.dur = 6.5; S.cam = bench.cam_with(S, 'her', yaw=-60, dist=4.2)

@bench.register('walk_people', 'old')
def _(S):
    def pose(t):
        for n, (a, b, t0) in S.mark.items():
            loc, k, d, _ = walk_to(a, b, t, t0); human.pose(S.figs[n], loc, 0.0, t, walk_k=k, dist=d, arms='swing')
    return pose

@bench.register('walk_people', 'act')
def _(S):
    sd = int(os.environ.get('TV_SEED', 1)); st = os.environ.get('TV_STYLE', 'plain'); who = os.environ.get('TV_WHO', '')
    W = {n: travel.go(S.figs[n], [a, b], t_go=t0, seed=sd + i, style=st, person=(who + n) if who != '-' else None) for i, (n, (a, b, t0)) in enumerate(S.mark.items())}
    S.perf = W['her']; S.walks = W; S.dur = max(w.seconds for w in W.values())
    for n, w in W.items(): print('travel', n, {k: (round(v, 2) if isinstance(v, float) else v) for k, v in w.info.items() if k != 'log'}, 'arrive %.2f' % w.marks['arrive'])
    gz = {n: act.Gaze([(0.0, None)]) for n in W}
    def pose(t):
        for n, w in W.items(): w.pose(S.figs[n], t); gz[n].pose(S.figs[n], t)
    return pose

# ------------------------------------------------------------------ a look at one raw piece (building aid)
@bench.stage('tv_dbg')
def _(S):
    S.cast('him', os.environ.get('TV_CHAR', 'pax_m')); S.dur = 3.0; S.cam = cam_follow(S, 'him', (0, 0), yaw=40, dist=5)

@bench.register('tv_dbg', 'act')
def _(S):
    him = S.figs['him']; nm, a, b = (os.environ.get('TV_PIECE', '133_11:0:2.9').split(':') + ['0', '99'])[:3]
    m = travel._src(nm).cut(float(a), float(b)); m = m.place((0, 0), 0.0, at=0.0); w = act.Performance(him, m); S.dur = w.seconds
    def pose(t): w.pose(him, t)
    return pose

# ------------------------------------------------------------------ steps: 5 steps of 0.17 m rise / 0.29 m going
RISE, GOING, NSTEP, X0 = 0.17, 0.29, 5, 1.0
def _stair_boxes(up):
    """the stair as boxes: walking +x from x = X0; up: floor 0 -> top NSTEP * RISE; down: top -> floor 0"""
    H = NSTEP * RISE
    for k in range(1, NSTEP + 1):
        z = k * RISE if up else H - k * RISE; x0 = X0 + (k - 1) * GOING; x1 = x0 + GOING if k < NSTEP else x0 + 3.0
        if z > 0: box('tread%d' % k, (x1 - x0, 1.2, z), ((x0 + x1) / 2, 0, z / 2), '#8d9199' if k % 2 else '#7b8088')
    if not up: box('landing', (3.5, 1.2, H), (X0 - 1.75, 0, H / 2), '#8d9199')

RAIL_Y = -0.44
def _rail(up):
    """a handrail on her right, 0.86 m over the step edges: its top line (and a rod to see it)"""
    H = NSTEP * RISE
    a, b = ((X0 - GOING, RAIL_Y, 0.86), (X0 + (NSTEP - 1) * GOING, RAIL_Y, H + 0.86)) if up else ((X0, RAIL_Y, H + 0.86), (X0 + NSTEP * GOING, RAIL_Y, 0.86))
    A, B = Vector(a) - Vector((0, 0, 0.02)), Vector(b) - Vector((0, 0, 0.02)); d = B - A
    bpy.ops.mesh.primitive_cylinder_add(radius=0.02, depth=d.length, vertices=12, location=(A + B) / 2); o = bpy.context.active_object; o.name = 'rail'
    o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    for p_ in (A, B): box('rail_post%d' % int(p_.x * 100), (0.03, 0.03, p_.z - (H if (p_ is A) != up else 0)), (p_.x, RAIL_Y, (p_.z + (H if (p_ is A) != up else 0)) / 2), '#55585e')
    return [a, b]

def _steps_stage(S, up):
    S.cast('her', 'pax_f', {'sweater': '#f6c419', 'pants': '#283040'}); _stair_boxes(up); H = NSTEP * RISE
    S.ground = travel.stairs((X0, 0), 0.0, NSTEP, RISE if up else -RISE, GOING, z0=0.0 if up else H); S.rail = _rail(up)
    S.mark = dict(a=Vector((-1.2, 0, 0.0 if up else H)), b=Vector((X0 + NSTEP * GOING + 1.3, 0, H if up else 0.0)))
    S.dur = 8.0; S.cam = _cam_climb(S, 'her', yaw=-62, dist=4.6)

@bench.stage('steps_down')
def _(S):
    """she walks along a landing and down a stair of 5 steps (0.17 m rise, 0.29 m going), walks on and stops"""
    _steps_stage(S, False)

@bench.stage('steps_up')
def _(S):
    """she walks to a stair of 5 steps (0.17 m rise, 0.29 m going), up it, walks on and stops"""
    _steps_stage(S, True)

def _old_steps(S):
    her = S.figs['her']; M = S.mark; g = S.ground
    T = walk_to(M['a'], M['b'], 0.0, 0.4, speed=0.9)[3]; S.dur = T + 0.8
    def pose(t):
        loc, k, d, _ = walk_to(M['a'], M['b'], t, 0.4, speed=0.9)
        human.pose(her, Vector((loc.x, loc.y, 0.0)), 0.0, t, walk_k=k, dist=d, speed=0.9, arms='swing', ground=g)
        _eyes(her, t, Vector((loc.x + 3, 0, g(loc.x + 1.0, 0) + 0.6)))
    return pose
bench.register('steps_down', 'old')(_old_steps); bench.register('steps_up', 'old')(_old_steps)

def _act_steps(S):
    her = S.figs['her']; M = S.mark
    w = travel.go(her, [M['a'], M['b']], t_go=0.4, ground=S.ground, seed=int(os.environ.get('TV_SEED', 1)))
    S.perf = w; S.dur = w.seconds; print('travel', w.info, w.marks)
    gz = travel.look_steps(w, S.ground); rail = travel.Rail(her, w, 'r', S.rail) if os.environ.get('TV_RAIL', '1' if M['a'].z > M['b'].z else '0') == '1' else None      # down: a hand on the rail; up it still fails the joint check (TV_RAIL=1 to see)
    def pose(t):
        w.pose(her, t)
        if rail: rail.pose(her, t)
        gz.pose(her, t)
    return pose
bench.register('steps_down', 'act')(_act_steps); bench.register('steps_up', 'act')(_act_steps)

# ------------------------------------------------------------------ board: pavement -> bus floor 0.30 m up, through a door
BUS_Z, DOOR_X = 0.30, 1.0
@bench.stage('board')
def _(S):
    """an adult, then a child, step up from the pavement (z = 0) through a door onto a bus floor 0.30 m up and walk on
    1.5 m"""
    S.cast('him', 'pax_m'); S.cast('kid', os.environ.get('TV_KID', 'kid_7'), {'tee': '#f2c14e'})
    box('bus_floor', (4.0, 1.92, BUS_Z), (DOOR_X + 2.0, 0.24, BUS_Z / 2), '#6f747c')          # its near side ends just past the door post: a wider one hid the legs of whoever climbs in (they seemed to kneel)
    for sy in (-1, 1):
        box('door_post%d' % sy, (0.08, 0.08, 2.1), (DOOR_X + 0.04, sy * 0.62, BUS_Z + 1.05), '#d6b43a')
    box('door_top', (0.08, 1.32, 0.08), (DOOR_X + 0.04, 0, BUS_Z + 2.14), '#d6b43a'); box('bus_wall', (0.06, 1.4, 2.1), (DOOR_X + 0.04, 1.36, BUS_Z + 1.05), '#c9ccd1')
    S.ground = travel.stairs((DOOR_X, 0), 0.0, 1, BUS_Z, 0.45)
    S.mark = dict(a=Vector((-1.9, 0.25, 0)), b=Vector((DOOR_X + 1.5, 0.25, BUS_Z)), ka=Vector((-2.0, -0.32, 0)), kb=Vector((DOOR_X + 0.9, -0.28, BUS_Z)), t_kid=0.9,
                  pole=(DOOR_X + 0.14, 0.50), post=(DOOR_X + 0.04, -0.62))
    bpy.ops.mesh.primitive_cylinder_add(radius=0.017, depth=2.0, vertices=12, location=(DOOR_X + 0.14, 0.50, BUS_Z + 1.0)); bpy.context.active_object.name = 'grab_pole'
    S.dur = 7.0; S.cam = cam34([(-0.2, -0.3, 0), (DOOR_X + 1.2, 0.3, 2.0)], yaw=-62, lens=40, height=1.3)

@bench.register('board', 'old')
def _(S):
    him, kid = S.figs['him'], S.figs['kid']; M = S.mark; g = S.ground
    Ta = walk_to(M['a'], M['b'], 0.0, 0.4, speed=1.0)[3]; Tk = walk_to(M['ka'], M['kb'], 0.0, M['t_kid'], speed=0.8)[3]; S.dur = max(Ta, Tk) + 0.8
    def pose(t):
        for P, a, b, t0, sp in ((him, M['a'], M['b'], 0.4, 1.0), (kid, M['ka'], M['kb'], M['t_kid'], 0.8)):
            loc, k, d, _ = walk_to(a, b, t, t0, speed=sp); face = math.atan2(b.y - a.y, b.x - a.x)
            human.pose(P, Vector((loc.x, loc.y, 0.0)), face, t, walk_k=k, dist=d, speed=sp, arms='swing', ground=g)
            _eyes(P, t, Vector((loc.x + 3, loc.y, 1.2)))
    return pose

@bench.register('board', 'act')
def _(S):
    him, kid = S.figs['him'], S.figs['kid']; M = S.mark; sd = int(os.environ.get('TV_SEED', 1))
    wa = travel.go(him, [M['a'], M['b']], t_go=0.4, ground=S.ground, seed=sd, speed=1.1, after=1.9)
    wk = travel.go(kid, [M['ka'], M['kb']], t_go=M['t_kid'], ground=S.ground, seed=sd + 4, speed=1.15)
    S.perf = wa; S.perf_kid = wk; S.dur = max(wa.seconds, wk.seconds); print('travel', wa.info, wa.marks, '\nkid', wk.info, wk.marks)
    ga = travel.look_steps(wa, S.ground); pole = travel.Pole(him, wa, 'l', M['pole'], radius=0.017) if os.environ.get('TV_POLE') == '1' else None
    gk = travel.look_steps(wk, S.ground, ahead=0.7); push = travel.Climb(kid, wk); push.on = push.on and os.environ.get('TV_PUSH') == '1'      # the hand on the thigh still snaps for a frame on the way: off unless asked
    post = travel.Pole(kid, wk, 'r', M['post'], z=0.78, radius=0.035, when=(4.85, 5.18), palm=(1.0, -0.2)) if os.environ.get('TV_POST', '1') == '1' else None      # a child up a step of half its legs: a hand on the door post
    def pose(t):
        wa.pose(him, t)
        if pole: pole.pose(him, t)
        ga.pose(him, t); wk.pose(kid, t); push.pose(kid, t); post and post.pose(kid, t); gk.pose(kid, t)
    return pose

# ------------------------------------------------------------------ alight: bus floor 0.30 m up -> pavement, through the door
@bench.stage('alight')
def _(S):
    """she walks along the bus floor, takes the door pole and steps down 0.30 m onto the pavement, walks on and stops"""
    S.cast('her', 'pax_f', {'sweater': '#f6c419', 'pants': '#283040'})
    box('bus_floor', (4.0, 2.4, BUS_Z), (DOOR_X - 2.0, 0, BUS_Z / 2), '#6f747c')
    for sy in (-1, 1):
        box('door_post%d' % sy, (0.04, 0.04, 2.1), (DOOR_X - 0.04, sy * 0.52, BUS_Z + 1.05), '#d6b43a')
    box('door_top', (0.08, 1.12, 0.08), (DOOR_X - 0.04, 0, BUS_Z + 2.14), '#d6b43a')
    S.ground = travel.stairs((DOOR_X, 0), 0.0, 1, -BUS_Z, 0.45, z0=BUS_Z)
    S.mark = dict(a=Vector((-1.2, 0.2, BUS_Z)), b=Vector((DOOR_X + 1.9, 0.2, 0)), pole=(DOOR_X - 0.14, 0.44))
    bpy.ops.mesh.primitive_cylinder_add(radius=0.017, depth=2.0, vertices=12, location=(DOOR_X - 0.14, 0.44, BUS_Z + 1.0)); bpy.context.active_object.name = 'grab_pole'
    S.dur = 6.0; S.cam = cam34([(0.0, -0.3, 0), (DOOR_X + 1.3, 0.3, 1.9)], yaw=-58, lens=40, height=1.2)

@bench.register('alight', 'old')
def _(S):
    her = S.figs['her']; M = S.mark; g = S.ground
    T = walk_to(M['a'], M['b'], 0.0, 0.4, speed=0.9)[3]; S.dur = T + 0.8
    def pose(t):
        loc, k, d, _ = walk_to(M['a'], M['b'], t, 0.4, speed=0.9)
        human.pose(her, Vector((loc.x, loc.y, 0.0)), 0.0, t, walk_k=k, dist=d, speed=0.9, arms='swing', ground=g)
        _eyes(her, t, Vector((loc.x + 3, 0, g(loc.x + 1.0, 0) + 0.6)))
    return pose

@bench.register('alight', 'act')
def _(S):
    her = S.figs['her']; M = S.mark
    w = travel.go(her, [M['a'], M['b']], t_go=0.4, ground=S.ground, seed=int(os.environ.get('TV_SEED', 1)), speed=1.05)
    S.perf = w; S.dur = w.seconds; print('travel', w.info, w.marks)
    gz = travel.look_steps(w, S.ground, ahead=1.2); pole = travel.Pole(her, w, 'l', M['pole'], radius=0.017) if os.environ.get('TV_POLE') == '1' else None
    def pose(t):
        w.pose(her, t)
        if pole: pole.pose(her, t)
        gz.pose(her, t)
    return pose

# ------------------------------------------------------------------ suitcase: pulled behind, round a corner, parked
@bench.stage('suitcase')
def _(S):
    """she stands with a cabin case, pulls it 3 m, round a corner to her left, 2 m more, stops and stands it up"""
    S.cast('her', 'com_f', {'suit': '#a8814f'})
    S.mark = dict(a=Vector((-3.0, 0, 0)), b=Vector((0, 0, 0)), c=Vector((0, 2.0, 0)))
    S.dur = 8.0; S.cam = bench.cam_with(S, 'her', yaw=-35, dist=4.0)

def _old_case(P):
    c = box('old_case', (0.23, 0.36, 0.55), (0, 0, 0.3), '#2f5d8a'); return c

@bench.register('suitcase', 'old')
def _(S):
    her = S.figs['her']; M = S.mark; case = _old_case(her); S.props['case'] = [case]
    T1 = walk_to(M['a'], M['b'], 0.0, 0.4)[3]; T2 = walk_to(M['b'], M['c'], 0.0, T1 - 0.3)[3]; S.dur = T2 + 1.0
    human.grip_point(her, 'r')
    def pose(t):
        if t < T1 - 0.15: loc, k, d, _ = walk_to(M['a'], M['b'], t, 0.4)
        else: loc, k, d, _ = walk_to(M['b'], M['c'], t, T1 - 0.3); d += 3.0
        face = R(90) * eio(rm(t, T1 - 0.45, T1 + 0.25))
        human.pose(her, loc, face, t, walk_k=k, dist=d, arms='carry_r'); human.carry(her, 'r')
        bpy.context.view_layer.update(); g = her['grip_r'].matrix_world.translation           # the case rides rigidly behind the hand
        case.location = (g.x - 0.45 * math.cos(face), g.y - 0.45 * math.sin(face), 0.31); case.rotation_euler = (0, R(-35) * k, face)
        _eyes(her, t, loc + Vector((4 * math.cos(face), 4 * math.sin(face), 1.4)))
    return pose

@bench.register('suitcase', 'act')
def _(S):
    her = S.figs['her']; M = S.mark
    w = travel.go(her, [M['a'], M['b'], M['c']], t_go=1.2, seed=int(os.environ.get('TV_SEED', 3)), speed=1.1, swing=0.8, after=1.7)
    case = travel.Suitcase(her, w, side='r'); S.props['case'] = [case.root]
    S.perf = w; S.dur = w.seconds; print('travel', w.info, w.marks)
    gz = case.look()
    def pose(t):
        w.pose(her, t); case.pose(her, t); gz.pose(her, t)
    return pose

# ------------------------------------------------------------------ run_bus: stands, sees the bus, jogs 9 m, slows, stops at the door
RUN_WHO = {'pax_m': dict(speed=2.8, seed=2), 'old_f': dict(speed=2.1, seed=3), 'kid_7': dict(speed=2.9, seed=4), 'pax_f': dict(speed=2.7, seed=5)}
@bench.stage('run_bus')
def _(S):
    """a passenger stands 9 m from the bus door, sees the bus, jogs to it (a gentle bend on the way), slows over a few
    steps and stops on the door mark. TV_CHAR = pax_m (default) | old_f (a slow, hurried jog) | kid_7 | pax_f"""
    ch = os.environ.get('TV_CHAR', 'pax_m'); S.cast('who', ch); S.char = ch
    box('bus', (6.0, 0.10, 2.6), (1.2, 1.25, 1.3), '#d6b43a'); box('door', (1.1, 0.04, 2.0), (0.0, 1.19, 1.05), '#3b4048'); box('mark_door', (0.30, 0.30, 0.004), (0, 0.45, 0.002), '#d94f3a')
    S.mark = dict(a=Vector((-9.0, -0.4, 0)), mid=Vector((-3.5, -0.1, 0)), b=Vector((0.0, 0.45, 0)), door=Vector((0.0, 1.2, 1.5)))
    S.dur = 7.0; S.cam = bench.cam_with(S, 'who', yaw=float(os.environ.get('TV_YAW', -75)), dist=4.4)

@bench.register('run_bus', 'old')
def _(S):
    P = S.figs['who']; M = S.mark; sp = RUN_WHO[S.char]['speed']
    T = walk_to(M['a'], M['b'], 0.0, 0.6, speed=sp)[3]; S.dur = T + 1.0
    def pose(t):
        loc, k, d, _ = walk_to(M['a'], M['b'], t, 0.6, speed=sp); face = math.atan2(M['b'].y - M['a'].y, M['b'].x - M['a'].x)
        human.pose(P, loc, face, t, walk_k=k, speed=3.3, dist=d, gait='run'); _eyes(P, t, M['door'])
    return pose

@bench.register('run_bus', 'act')
def _(S):
    P = S.figs['who']; M = S.mark; o = RUN_WHO[S.char]
    w = travel.go(P, [M['a'], M['mid'], M['b']], style='run', t_go=0.6, speed=float(os.environ.get('TV_SPEED', o['speed'])), seed=int(os.environ.get('TV_SEED', o['seed'])), after=3.6)
    S.perf = w; S.dur = w.seconds; print('travel', {k: v for k, v in w.info.items() if k != 'person'}, w.marks, 'flights', len(w.flights), 'rise %.3f drop %.3f' % (w.rise, w.drop_run))
    gz = act.Gaze([(0.0, M['door']), (w.marks['arrive'] + 0.55, (0.9, 1.2, 1.0)), (w.marks['arrive'] + 1.75, (2.6, 1.0, 1.6)), (w.marks['arrive'] + 2.75, M['door'])], head=0.6)      # eyes on the door all the way, then down for a breath, along the bus, back
    def pose(t):
        w.pose(P, t); gz.pose(P, t)
    return pose
