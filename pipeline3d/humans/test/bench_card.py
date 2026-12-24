"""test/bench_card.py: one travel card, shown three ways, filmed close enough to judge the hands: 'show_viewer' (held up
to the camera), 'scan_card' (the inspector's handheld reads it) and 'tap_stander' (a real check-in stand from props/)."""
import math, os, sys
import bpy, bench, human, act, meet, hands, clear
import bench_meet
from mathutils import Vector
R = math.radians
CARD_PNG = os.path.join(bench.OUT, 'card_face.png')

def _props():
    d = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'props'); sys.path.insert(0, d) if d not in sys.path else None
    import props; return props

def travel_card(P, side='r'):
    """a made-up travel card (no logo, no real name or number) on the kit's card, so a card held the wrong way shows"""
    from PIL import Image, ImageDraw
    os.makedirs(bench.OUT, exist_ok=True)
    im = Image.new('RGB', (1024, 646), '#1f5fa8'); d = ImageDraw.Draw(im)
    d.polygon([(0, 646), (0, 430), (1024, 250), (1024, 646)], fill='#2f86d8'); d.text((60, 50), 'BASISKORT', fill='#ffffff', font=bench._font(110))
    d.rectangle((60, 260, 210, 370), fill='#e8c35a'); d.text((60, 520), 'EKSEMPEL 0000 0000', fill='#ffffff', font=bench._font(64)); im.save(CARD_PNG)
    m = bpy.data.materials.new('bench_card_face'); m.use_nodes = True; nt = m.node_tree; t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(CARD_PNG, check_existing=True)
    nt.links.new(t.outputs['Color'], nt.nodes['Principled BSDF'].inputs['Base Color']); nt.nodes.active = t
    return human.add_card(P, side, face_mat=m, color='#1f5fa8')

def dress(P):
    human.tuck_layers(P, waist=0.10, waist_pull=0.012); human.fill_neck(P); human.fill_openings(P)

def colours():
    """the test picture (Workbench) draws a material's viewport colour: give every plain one the colour it renders with"""
    for m in bpy.data.materials:
        if not m.use_nodes or m.name.startswith('bench'): continue
        g = next((n for n in m.node_tree.nodes if n.type == 'GROUP' and n.node_tree), None)
        if g:                                                     # eyes and skin keep their picture inside a group, which Workbench cannot see
            im = [n.image for n in g.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image]
            if im: t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = im[0]; m.node_tree.nodes.active = t
            print('colours', m.name, [i.name for i in im])
        b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if b and not b.inputs['Base Color'].is_linked: m.diffuse_color = tuple(b.inputs['Base Color'].default_value)

@bench.stage('show_viewer')
def _(S):
    """she digs her card out of the pocket and holds it up to the camera, print to the lens"""
    her = S.cast('her', 'pax_f', {'sweater': '#f6c419', 'pants': '#283040'}); travel_card(her); dress(her); S.props['card'] = [her['card']]
    S.mark = dict(her=Vector((0, 0, 0)), lens=Vector((1.95, 0.02, 1.40))); S.dur = 6.6
    S.cam = dict(loc=tuple(S.mark['lens']), look=(0.0, -0.09, 1.25), lens=74)

@bench.register('show_viewer', 'act')
def _(S):
    her = S.figs['her']; M = S.mark
    a = hands.card_from_pocket(her, M['her'][:2], 0.0, show_to=tuple(M['lens']), t0=0.35, viewer=True, reply=5.3, seconds=7.0)
    colours(); S.dur = min(6.8, a.seconds); S.act = a; print('show_viewer marks', a.marks)
    return a.pose

@bench.stage('show_straight')
def _(S):
    """the same, held up on a nearly straight arm; the camera low and close"""
    her = S.cast('her', 'pax_f', {'sweater': '#f6c419', 'pants': '#283040'}); travel_card(her); dress(her); S.props['card'] = [her['card']]
    S.mark = dict(her=Vector((0, 0, 0)), lens=Vector((1.50, 0.25, 0.95))); S.dur = 6.9
    S.cam = dict(loc=tuple(S.mark['lens']), look=(0.0, -0.12, 1.33), lens=56)

@bench.register('show_straight', 'act')
def _(S):
    her = S.figs['her']; M = S.mark
    a = hands.card_from_pocket(her, M['her'][:2], 0.0, show_to=tuple(M['lens']), t0=0.35, viewer='straight', reply=5.5, seconds=7.3)
    colours(); S.dur = min(7.1, a.seconds); S.act = a; print('show_straight marks', a.marks)
    return a.pose

@bench.stage('scan_card')
def _(S):
    """a passenger holds the card out; the inspector's handheld reads it, he looks at the result and nods"""
    her = S.cast('her', 'pax_f', {'sweater': '#f6c419', 'pants': '#283040'}); insp = S.cast('insp', 'insp_b', inspector=True)
    travel_card(her); dress(her); human.add_scanner(insp, 'l'); _props().upgrade_scanner(insp); S.props['card'] = [her['card']]; S.props['scanner'] = [insp['scanner']]
    S.mark = dict(her=Vector((0, 0, 0)), insp=Vector((1.14, -0.10, 0)), insp_face=R(175)); S.dur = 8.4
    S.cam = bench.cam34([(-0.12, -0.2, 0.86), (1.22, 0.1, 1.86)], yaw=72, lens=60, height=1.95)      # from the side of their free arms: from the other side his own forearm hides the scan

@bench.register('scan_card', 'act')
def _(S):
    her, insp = S.figs['her'], S.figs['insp']; M = S.mark
    if not os.environ.get('BENCH_CYCLES'): bench_meet._light(insp)      # (his black clothes swallow his arms in the test picture)
    b = hands.Actor(insp, None, perf=meet.standing(insp, M['insp'][:2], M['insp_face'], 1.0, 'calm')); b.body_only(0.0); eye0 = tuple(human.eye_world(insp))
    shown = 0.35 + 0.15 + 2.50; sc = meet.Scan(insp, her, t0=shown - 0.30, card='card', near=0.085, over=0.012); S.sc = sc
    a = hands.card_from_pocket(her, M['her'][:2], 0.0, show_to=eye0, t0=0.35, reply=sc.t_press + 0.55, seconds=sc.t_end + 1.0)
    S.dur = min(a.seconds, sc.t_end + 0.5)
    class _L: t0 = sc.t_start; t_end = sc.t_back + 0.2; of = sc
    b_in = meet.standing(insp, M['insp'][:2], M['insp_face'], S.dur, 'calm', leans=[_L], toward=(0.35, -0.15), deg=7.0, turn=-10.0, idle=[(sc.t_start + 0.5, 'r', 20), (sc.t_end - 0.4, 'r', 4)])
    eye_h = lambda t: human.eye_world(her)
    g_in = act.Gaze([(0.0, eye_h), (0.9, lambda t: tuple(human._body_mw(her) @ Vector((0.25, -0.1, 0.95)))), (1.9, eye_h), (sc.t_start + 0.1, sc.phone_point), (sc.t_back + 0.25, sc.scanner_point), (sc.t_tap + 0.55, eye_h), (sc.t_tap + 1.0, sc.scanner_point), (sc.t_look, eye_h)], head=0.5)
    colours(); print('scan_card marks', a.marks, 'press', sc.t_press)
    def pose(t):
        a.pose(t); b_in.pose(insp, t); sc.pose(t); g_in.pose(insp, t); meet.nod(insp, t, sc.t_look + 0.3, 7.0)
    return pose

def ring(R_):
    """the middle of the lit ring on the glass, and the way the tilted glass faces"""
    bpy.context.view_layer.update(); m = R_['ring'].matrix_world; n = (m.to_3x3() @ Vector((1, 0, 0))).normalized(); return m.translation + n * 0.009, n

@bench.stage('tap_stander')
def _(S):
    """she walks up to a check-in stand (props.stander), holds her card on the lit ring until it answers, walks on"""
    props = _props()
    her = S.cast('her', 'pax_f', {'sweater': '#f6c419', 'pants': '#283040'}); travel_card(her); dress(her); S.props['card'] = [her['card']]
    at = Vector((0.40, -0.42)); f = R(160); S.R = R_ = props.stander((at.x, at.y, 0.0), f, 'in'); t = ring(R_)[0]; off = Vector(t.xy) - at      # the stand's lit ring ends up where the arm likes it
    R_['root'].location.x -= off.x; R_['root'].location.y -= off.y; bpy.context.view_layer.update(); c, n = ring(R_); S.mark = dict(reader=tuple(c), n=tuple(n), face=f); S.dur = 6.3
    S.cam = bench.cam34([(-0.15, -0.55, 0.85), (0.5, 0.15, 1.72)], yaw=-160, lens=60, height=2.05)      # over her left shoulder: her own forearm hides the card from lower down
    print('stander target', S.mark['reader'])

@bench.register('tap_stander', 'act')
def _(S):
    import props
    her = S.figs['her']; M = S.mark; f = M['face']
    a = hands.tap_reader(her, M['reader'], stop=(0.06, -0.05), face=0.0, face_n=M['n']); S.dur = min(6.3, a.seconds); S.act = a; T = a.marks; print('tap_stander marks', T)
    colours()
    def pose(t):
        a.pose(t); k = hands.ss((t - T['touch'] - 0.18) / 0.10) * (1 - hands.ss((t - T['off'] - 1.2) / 0.3)); props.state(S.R, 'in' if k > 0 else 'idle', k)
    return pose
