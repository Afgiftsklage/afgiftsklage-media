"""test/bench_wait.py: people who wait (waiting.py) on the bench: queue_idle 'act', and the stages 'group' (bus stop, six
people, 10 s) and 'ride' (three sit, one stands at a pole, the bus sways, 8 s), each with 'act' and 'old'.
Two helper stages for looking while building (not shots): wait_take (one raw take: WAIT_TAKE='id from to [m]') and
wait_long (one person, WAIT_MOOD / WAIT_SEED / WAIT_DUR / WAIT_CAST / WAIT_ARMS), e.g.
    WAIT_MOOD=bored WAIT_DUR=40 test/quick.py wait_long act step=24 yaw=35 dist=3.6"""
import math, os
import bench, human, act, waiting, face as hface
from mathutils import Vector
R = math.radians

@bench.stage('wait_take')
def _(S):
    """debug: one raw take on a figure. WAIT_TAKE='id a b [m]' WAIT_CAST=pax_m"""
    S.cast('her', os.environ.get('WAIT_CAST', 'pax_m')); S.mark = {}; S.dur = 8.0; S.cam = bench.cam34(bench._stand_pts((0, 0)), yaw=-48)

@bench.register('wait_take', 'act')
def _(S):
    her = S.figs['her']; a = os.environ.get('WAIT_TAKE', '113_21 0 99').split()
    m = act.load(a[0]).cut(float(a[1]), float(a[2]))
    if len(a) > 3: m = m.mirror()
    m = m.place((0, 0), 0.0, at=0.0); pf = act.Performance(her, m); S.dur = pf.seconds
    def pose(t): pf.pose(her, t)
    return pose

@bench.register('queue_idle', 'act')
def _(S):
    her, him, old = S.figs['her'], S.figs['him'], S.figs['old']; M = S.mark
    bus = (6.0, 6.0, 1.4)
    sd = [int(x) for x in os.environ.get('QUEUE_SEEDS', '3 7 1').split()]
    w = [waiting.stand(her, M['her'][:2], 0.0, S.dur, 'calm', seed=sd[0], look=dict(bus=bus)),
         waiting.stand(him, M['him'][:2], 0.0, S.dur, 'phone', seed=sd[1], look=dict(bus=bus, near=[her])),
         waiting.stand(old, M['old'][:2], 0.0, S.dur, 'calm', seed=sd[2], look=dict(bus=bus, near=[him]))]
    S.wait = w
    if os.environ.get('WAIT_DEBUG'): print('ACTS', [[(round(a[0], 1), a[1], a[2]) for a in x.acts] for x in w])
    def pose(t):
        for x, P in zip(w, (her, him, old)): x.pose(P, t)
    return pose

@bench.stage('wait_long')
def _(S):
    """debug: one person waits. WAIT_MOOD, WAIT_SEED, WAIT_DUR, WAIT_CAST, WAIT_ARMS"""
    E = os.environ.get; P = S.cast('her', E('WAIT_CAST', 'pax_m'))
    if E('WAIT_MOOD', 'calm') == 'phone': human.add_phone(P, 'r'); S.props['phone'] = [P['ph']]
    S.mark = {}; S.dur = float(E('WAIT_DUR', '40')); S.alive = 1.0; S.cam = bench.cam34(bench._stand_pts((0, 0)), yaw=-48)

@bench.register('wait_long', 'act')
def _(S):
    E = os.environ.get; P = S.figs['her']
    if E('WAIT_SIT'):
        w = waiting.sit(P, S.seat((0.0, 0.0), 0.0, 'seat_x'), 0.0, S.dur, E('WAIT_MOOD', 'calm'), seed=int(E('WAIT_SEED', '1')), look=dict(window=(1, -3, 1.3)),
                        sway=waiting.Sway(S.dur, seed=5) if E('WAIT_SWAY') else None)
        return lambda t: w.pose(P, t)
    kw = dict(sway=waiting.Sway(S.dur, seed=5), rail=('l', (0.40, 0.22, float(E('WAIT_RAIL'))))) if E('WAIT_RAIL') else {}
    w = waiting.stand(P, (0, 0), 0.0, S.dur, E('WAIT_MOOD', 'calm'), seed=int(E('WAIT_SEED', '1')), look=dict(bus=(5, 6, 1.4)), arms=E('WAIT_ARMS') or None, **kw)
    print('STEPS', [(round(t, 1), s) for t, s in w.steps]); print('ARMS', [(a, s, round(t0, 1), round(t1, 1)) for a, s, t0, t1 in w.arms])
    print('PIECES', w.m.pieces); print('ACTS', [(round(a[0], 1), a[1], a[2]) for a in w.acts])
    print('LOOKS', [(round(k[0], 1), k[3]) for k in w.look.names])
    return lambda t: w.pose(P, t)

# ---------------------------------------------------------------------------------------------------------------------
BUS = (9.0, -2.5, 1.4)          # where the bus comes from
@bench.stage('group')
def _(S):
    """six people wait at a bus stop for 10 s: two talk, a child holds still badly, one looks for the bus, one reads a phone"""
    S.cast('watch', 'pax_f', {'sweater': '#f6c419', 'pants': '#283040'}); S.cast('phone', 'pax_m', {'shirt': '#3f6ea8'}); S.cast('old', 'old_f')
    S.cast('ta', 'teen_m'); S.cast('tb', 'pax_f2'); S.cast('kid', 'kid_7')
    human.add_phone(S.figs['phone'], 'r'); S.props['phone'] = [S.figs['phone']['ph']]
    bench.box('stop_post', (0.05, 0.05, 2.3), (2.3, -0.75, 1.15), '#c9ccd1'); bench.box('stop_sign', (0.03, 0.42, 0.42), (2.3, -0.75, 2.2), '#f2c230')
    bench.box('kerb', (9.0, 0.12, 0.02), (0.0, -1.05, 0.01), '#8d9096')
    S.mark = dict(watch=(1.55, -0.45, R(-25)), phone=(0.55, 0.1, R(-80)), old=(-0.15, -0.5, R(-70)), talk=(-1.75, 0.55, R(25)), kid=(-0.75, -0.6, R(-75)))
    S.dur = float(os.environ.get('GROUP_DUR', 10.0)); S.alive = 1.0; S.cam = dict(loc=(-0.1, -6.3, 1.5), look=(-0.2, 0.0, 0.95), lens=34.0)      # (both talkers in the picture)

@bench.register('group', 'act')
def _(S):
    F = S.figs; M = S.mark; D = S.dur
    w = {'watch': waiting.stand(F['watch'], M['watch'][:2], M['watch'][2], D, 'watch', seed=11, look=dict(bus=BUS, near=[F['phone']]), arms='hang', acts=[(1.5, 'shift', 'l', 1.3), (6.3, 'sleeve', 'l', 2.4)]),
         'phone': waiting.stand(F['phone'], M['phone'][:2], M['phone'][2], D, 'phone', seed=12, look=dict(bus=BUS, near=[F['kid']], keys=[(0, 'phone'), (5.3, 'bus'), (7.0, 'phone')]), acts=[(3.4, 'step', 'l', 1.3), (8.6, 'shift', 'l', 1.3)]),
         'old': waiting.stand(F['old'], M['old'][:2], M['old'][2], D, 'calm', seed=13, look=dict(bus=BUS, near=[F['kid'], F['phone']]), acts=[(2.5, 'shift', 'l', 1.4), (7.9, 'step', 'r', 1.3)]),
         'kid': waiting.stand(F['kid'], M['kid'][:2], M['kid'][2], D, 'fidget', seed=14, look=dict(bus=BUS, near=[F['old'], F['ta'], F['phone']]))}
    w['ta'], w['tb'] = waiting.talk(F['ta'], F['tb'], M['talk'][:2], M['talk'][2], D, seed=15, look=dict(bus=BUS))
    S.wait = w
    if os.environ.get('WAIT_DEBUG'):
        print('ACTS', {k: [(round(a[0], 1), a[1], a[2]) for a in x.acts] for k, x in w.items()}); print('TURNS', [(round(a, 1), round(b, 1), c) for a, b, c in w['ta'].turns])
        print('PHRASES', [[(round(p[0], 1), round(p[1], 1), p[2], len(p[3])) for p in w[k].talk] for k in ('ta', 'tb')])
    def pose(t):
        for k, x in w.items(): x.pose(F[k], t)
    return pose

@bench.register('group', 'old')
def _(S):
    F = S.figs; M = S.mark; eio, rm = bench.eio, bench.rm; _keep()
    ta = Vector((M['talk'][0] - 0.52 * math.cos(M['talk'][2]), M['talk'][1] - 0.52 * math.sin(M['talk'][2]), 0)); tb = Vector((M['talk'][0] + 0.52 * math.cos(M['talk'][2]), M['talk'][1] + 0.52 * math.sin(M['talk'][2]), 0))
    def pose(t):
        # today's kit: the plain stance with its weight shift, the Mixamo talk clip, the phone hold, eased looks
        human.pose(F['watch'], Vector((*M['watch'][:2], 0)), M['watch'][2], t, arms='still')
        human.look(F['watch'], 0.0, 0.5 * eio(rm(t, 2.0, 2.6)) * (1 - eio(rm(t, 5.5, 6.1))))
        human.pose(F['phone'], Vector((*M['phone'][:2], 0)), M['phone'][2], t + 2.0, arms='keep_r')
        with human.kept_grip(F['phone'], 'r', 'phone'): human.hold_phone(F['phone'], lift=0.5, reach=0.0)
        human.look(F['phone'], 0.5, -0.05)
        human.pose(F['old'], Vector((*M['old'][:2], 0)), M['old'][2], t + 4.0, arms='still')
        human.pose(F['kid'], Vector((*M['kid'][:2], 0)), M['kid'][2], t + 7.0, arms='still')
        human.look(F['kid'], 0.1, 0.5 * math.sin(t * 1.3))
        human.clip(F['ta'], ta, M['talk'][2], t, 'mx_talk', k=1.0, t0=-1.0)
        human.pose(F['tb'], tb, M['talk'][2] + math.pi, t + 5.0, arms='still'); human.look(F['tb'], 0.05 * math.sin(t * 2.0), 0.0)
        bpy_update()
        bench._eyes(F['phone'], t, F['phone']['ph'].matrix_world.translation, reading=True)
        bench._eyes(F['watch'], t, Vector(BUS)); bench._eyes(F['old'], t + 4.0, Vector((5, -3, 1.3))); bench._eyes(F['kid'], t + 7.0, Vector((3, -4, 1.0)))
        bench._eyes(F['ta'], t, human.eye_world(F['tb'])); bench._eyes(F['tb'], t + 5.0, human.eye_world(F['ta']))
    return pose

def _keep():
    """the 'old' variants keep one fitted phone grip (human.kept_grip, the kit's own way): a fit on every frame takes 3-5 s"""
    human.GRIP_FILE = os.path.join(bench.OUT, 'wait_grips.json')

def bpy_update():
    import bpy; bpy.context.view_layer.update()

RAIL = Vector((0.72, 0.92, 1.22))        # where the standing passenger holds the pole
@bench.stage('ride')
def _(S):
    """a bus that sways gently for 8 s: three people sit, one stands and holds a pole"""
    S.cast('a', 'pax_f', {'sweater': '#f6c419', 'pants': '#283040'}); S.cast('b', 'pax_m', {'shirt': '#3f6ea8'}); S.cast('c', 'old_f'); S.cast('st', 'pax_m2')
    human.add_phone(S.figs['b'], 'r'); S.props['phone'] = [S.figs['b']['ph']]
    S.mark = dict(a=S.seat((0.0, 0.0), 0.0, 'seat_a'), b=S.seat((0.0, -0.5), 0.0, 'seat_b'), c=S.seat((-0.85, -0.5), 0.0, 'seat_c'), st=(0.30, 0.95, R(-35)), rail=RAIL)
    bench.box('pole', (0.034, 0.034, 2.1), (RAIL.x, RAIL.y, 1.05), '#e8c21a'); bench.box('wall', (3.0, 0.04, 0.8), (0.0, -0.80, 0.4), '#9aa0a8')
    S.dur = 8.0; S.alive = 1.0; S.cam = dict(loc=(3.7, 2.15, 1.7), look=(-0.1, 0.22, 0.80), lens=47.0)

@bench.register('ride', 'act')
def _(S):
    F = S.figs; M = S.mark; D = S.dur; sw = waiting.Sway(D, seed=5, events=[(1.9, -2.4, 0.6), (5.2, 0.5, 2.5)]); win = (1.0, -3.0, 1.3)
    bag = bench.box('lap_bag', (0.13, 0.30, 0.22), (0.0, 0.0, -1.0), '#7a4a2a'); S.props['bag'] = [bag]
    # everybody's looks and small acts at their own moments; the bus brakes at 1.9 s and takes a bend at 5.2 s, and all four answer that together
    ks = lambda *k, **kw: dict(kw, window=win, keys=k)
    w = {'a': waiting.sit(F['a'], M['a'], 0.0, D, 'calm', seed=21, sway=sw, look=ks((0, 'ahead'), (0.7, 'window'), (3.1, 'lap'), (4.7, 'ahead'), (6.6, 'near'), near=[F['st']]), lean=0.0, bag=bag,
                          acts=[(3.3, 'bag', 'r', 1.5)]),                                                                             # upright, a bag on the lap: pulls it in
         'b': waiting.sit(F['b'], M['b'], 0.0, D, 'phone', seed=22, sway=sw, look=ks((0, 'phone'), (4.2, 'window', 0.6), (5.9, 'phone')), style='apart',
                          acts=[(1.0, 'hand', 'l', 1.5), (6.4, 'settle', 'r', 1.6)]),                                                   # reads, feet apart, looks up once, sits better
         'c': waiting.sit(F['c'], M['c'], 0.0, D, 'window', seed=23, sway=sw, look=ks((0, 'window'), (2.6, 'ahead'), (5.4, 'window')), style='window', acts=[(2.4, 'settle', 'l', 1.6)]),
         'st': waiting.stand(F['st'], M['st'][:2], M['st'][2], D, 'calm', seed=24, sway=sw, rail=('l', tuple(M['rail'])), look=ks((0, 'window'), (2.3, 'ahead'), (5.0, 'window'), (7.2, 'near'), near=[F['a']]),
                             acts=[(3.9, 'shift', 'l', 1.3)])}
    S.wait = w
    def pose(t):
        for k, x in w.items(): x.pose(F[k], t)
    return pose

@bench.register('ride', 'old')
def _(S):
    F = S.figs; M = S.mark; _keep()
    def pose(t):
        human.sit(F['a'], M['a'], 0.0, t, floor_z=0.0); human.sit(F['c'], M['c'], 0.0, t + 3.0, floor_z=0.0)
        human.sit(F['b'], M['b'], 0.0, t + 5.0, floor_z=0.0, hands='keep'); human.relax(F['b'], 'l'); human._lap_hand(F['b'], 'l')
        with human.kept_grip(F['b'], 'r', 'phone'): human.hold_phone(F['b'], lift=0.4, reach=0.0)
        human.look(F['b'], 0.5, -0.05)
        human.pose(F['st'], Vector((*M['st'][:2], 0)), M['st'][2], t + 2.0, arms='keep_l')
        human.hand_on(F['st'], 'l', M['rail'] + Vector((0, 0.02, 0)), (0, 1, 0), along=(1, 0, 0.2)); human.grip(F['st'], 'l', 0.8)
        bpy_update()
        bench._eyes(F['b'], t, F['b']['ph'].matrix_world.translation, reading=True)
        bench._eyes(F['a'], t, Vector((6, -1, 1.2))); bench._eyes(F['c'], t + 3.0, Vector((6, 1, 1.2))); bench._eyes(F['st'], t + 2.0, Vector((1, -4, 1.3)))
    return pose
