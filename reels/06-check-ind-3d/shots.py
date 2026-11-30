# reels/06-check-ind-3d/shots.py: Reel 6 "Check ind med det samme" in 3D (case 26-0059, Movia line 4A, 1.000 kr., upheld).
# Card, middle door, people at the first reader (the passenger's account), the next reader; the inspector boarded 13:24:47,
# check-in 13:25:09 (22 s later), the bus still at the stop (left 13:25:23). Daylight: the case was at 13:25.
# Direction: BRIEF.md. Facts and voice: ../REMAKE-PLAN.md section 8. Times are mirrored in remotion/src/timeline.ts.
#   blender -b --python reels/06-check-ind-3d/shots.py -- still 50 16 1.5 4.0 6.5 9.0 12.0 14.0 16.2 19.0 23.0 26.2 29.5
#   blender -b --python reels/06-check-ind-3d/shots.py -- anim 100 16 all
#   blender -b --python reels/06-check-ind-3d/shots.py -- track
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'pipeline3d', 'blender'))
import kit
from kit import *
kit.configure(dur=31.6, workdir=HERE, seed=6)
DUR = kit.DUR; NF = kit.NF

# ---------- timeline ----------
T_SLIP0, T_SLIPL0 = 2.75, 3.75
T_BOARD = 6.2                       # "Du stiger på ved midterdøren" (stiger 6.08)
T_WALK0 = 9.6                       # "så du går op til den næste" (går 9.66)
T_INSP = 11.5                       # "Imens stiger kontrolløren på" (stiger 11.48): 13:24:47
T_C0, T_CHECK = 13.04, 14.96        # the counter runs to +22 s; check-in at 13:25:09 ("ind" 14.96)
T_SLIP1, T_SLIPL1 = 15.7, 16.6
T_TK0, T_LOSE = 21.85, 23.36
T_A2, T_BOARD2, T_TAP2, T_OK2 = 24.7, 25.0, 25.95, 26.2
T_GO = 29.0
SHOTS = [('s01', 0.0, 2.6), ('s02', 2.6, 5.9), ('s03', 5.9, 7.8), ('s04', 7.8, 11.0), ('s05', 11.0, 13.0), ('s06', 13.0, 15.6),
         ('s07', 15.6, 17.0), ('s08', 17.0, 21.7), ('s09', 21.7, 24.7), ('s10', 24.7, 27.9), ('s11', 27.9, DUR)]
def shot_at(t): return kit.shot_at(SHOTS, t)

# ---------- daylight (see daytest.py) ----------
def daylight():
    sc = bpy.context.scene
    nt = sc.world.node_tree; bg = nt.nodes.get('Background')
    bg.inputs[0].default_value = (0.45, 0.62, 0.9, 1); bg.inputs[1].default_value = 0.55
    for n in list(nt.nodes):
        if n.type == 'PRINCIPLED_VOLUME': nt.nodes.remove(n)   # an infinite world volume swallows sunlight in EEVEE
    b = M['sky'].node_tree.nodes.get('Principled BSDF')
    b.inputs['Emission Color'].default_value = (0.42, 0.62, 0.95, 1); b.inputs['Emission Strength'].default_value = 1.6
    for o in bpy.data.objects:
        if o.type == 'LIGHT':
            if o.data.type == 'SUN': o.data.energy = 2.6; o.data.color = (1.0, 0.95, 0.86); o.rotation_euler = (math.radians(48), 0, math.radians(-25)); o.data.angle = 0.02
            elif o.name.startswith('lpl'): o.data.energy = 0
            elif o.name.startswith('b_spot'): o.data.energy *= 0.2
            elif o.name in ('sh_light', 'stop_key'): o.data.energy *= 0.15
    for key in ('road', 'pave', 'kerb'): M[key].node_tree.nodes.get('Principled BSDF').inputs['Emission Strength'].default_value = 0.0
    M['road'].node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value = (0.05, 0.055, 0.065, 1)
    M['pave'].node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value = (0.18, 0.18, 0.17, 1)
    M['kerb'].node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value = (0.45, 0.44, 0.42, 1)
    for i, m in enumerate(M['bld']):
        bb = m.node_tree.nodes.get('Principled BSDF'); bb.inputs['Emission Strength'].default_value = 0.0
        bb.inputs['Base Color'].default_value = [(0.36, 0.17, 0.11, 1), (0.42, 0.33, 0.22, 1), (0.2, 0.25, 0.32, 1), (0.48, 0.38, 0.26, 1)][i]
    for key in ('winA', 'winB'):
        bb = M[key].node_tree.nodes.get('Principled BSDF'); bb.inputs['Emission Strength'].default_value = 0.0; bb.inputs['Base Color'].default_value = (0.08, 0.12, 0.18, 1)
    for key in ('lamp', 'strip', 'glass', 'door', 'doorglow'):
        bb = M[key].node_tree.nodes.get('Principled BSDF'); bb.inputs['Emission Strength'].default_value *= 0.15
    M['tree'].node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value = (0.08, 0.22, 0.1, 1)
    sc.view_settings.exposure = -0.6

# ---------- interior cutaway with a middle-door gap and two readers ----------
IO = Vector((0, 200, 0))
RA = (-0.9, -0.75)      # first reader, by the middle door, screen facing +x
RB = (2.0, -0.55)       # the next reader, nearer the front, screen facing -x
RZ = 1.62
R_IDLE = (0.3, 0.55, 1.0, 0.32); R_OK = (0.12, 0.95, 0.42, 0.5)
def build_reader(name, parent, x, y, face):
    cyl(name + '_pole', 0.035, 2.3, (x, y, 1.6), M['pole'], parent)
    hb = empty(name, (x + 0.075 * math.cos(face), y + 0.075 * math.sin(face), RZ), parent); hb.rotation_euler = (0, 0, face)
    box(name + '_case', (0.1, 0.25, 0.38), (0, 0, 0), M['rcase'], hb, bevel=0.025)
    sc = box(name + '_screen', (0.012, 0.19, 0.14), (0.052, 0, 0.075), M['screen'], hb); sc.color = R_IDLE
    box(name + '_pad', (0.01, 0.17, 0.11), (0.052, 0, -0.09), M['rpad'], hb, bevel=0.01)
    return hb, sc
def build_interior():
    I = {}
    M['inwall2'] = mat('inwall2', srgb('#cfd8e0'), 0.5)
    M['rcase'] = mat('rcase', (0.035, 0.04, 0.05), 0.35, 0.2)
    M['rpad'] = mat('rpad', (0.02, 0.03, 0.05), 0.3, emit=(0.3, 0.6, 1.0), es=0.8)
    M['card'] = mat('card', (0.92, 0.92, 0.9), 0.4, emit=(1, 1, 0.97), es=0.25)
    root = empty('Interior', IO); I['root'] = root
    shake = empty('InShake', (0, 0, 0), root); I['shake'] = shake
    box('in_floor', (8.0, 2.4, 0.2), (0, 0, 0.35), M['floor'], shake, bevel=0.05)
    box('in_skirt', (8.05, 2.45, 0.5), (0, 0, 0.05), M['bus'], shake, bevel=0.08)
    box('in_wallF', (8.0, 0.1, 1.15), (0, 1.15, 1.0), M['bus'], shake, bevel=0.03)
    box('in_wallF2', (7.8, 0.02, 1.0), (0, 1.09, 1.0), M['inwall2'], shake)
    box('in_wallN1', (3.3, 0.1, 0.45), (-2.35, -1.15, 0.65), M['bus'], shake, bevel=0.03)   # near wall, cut low, with the middle-door gap
    box('in_wallN2', (3.65, 0.1, 0.45), (2.17, -1.15, 0.65), M['bus'], shake, bevel=0.03)
    box('in_front', (0.1, 2.4, 1.4), (3.95, 0, 1.1), M['bus'], shake, bevel=0.03)
    box('in_rear', (0.1, 2.4, 1.15), (-3.95, 0, 1.0), M['bus'], shake, bevel=0.03)
    box('in_dash', (0.6, 1.0, 0.7), (3.5, 0.6, 0.8), M['dark'], shake, bevel=0.05)
    for wx in (2.6, -2.6):
        for wy in (1.1, -1.1): cyl('in_tyre', 0.5, 0.3, (wx, wy, 0.0), M['tyre'], shake, rot=(math.pi / 2, 0, 0))
    seat = box('seat', (0.52, 0.5, 0.42), (0, 0, -60), M['seat'], None, bevel=0.06); back = box('seatb', (0.12, 0.5, 0.7), (0, 0, -60), M['seat'], None, bevel=0.05)
    for sx in (-3.2, -2.3, 0.6, 1.5, 2.4):
        dup(seat, (sx, 0.82, 0.66), shake); dup(back, (sx - 0.3, 0.82, 0.95), shake)
    for sx in (-3.2, -2.3):
        dup(seat, (sx, -0.78, 0.66), shake); dup(back, (sx - 0.3, -0.78, 0.95), shake)
    box('in_rail', (6.5, 0.04, 0.04), (-0.3, -0.1, 2.7), M['pole'], shake)
    I['rA'], I['sA'] = build_reader('rdA', shake, RA[0], RA[1], 0.0)
    I['rB'], I['sB'] = build_reader('rdB', shake, RB[0], RB[1], math.pi)
    cd = empty('card', (0, 0, -40), shake); I['card'] = cd
    box('card_b', (0.008, 0.17, 0.108), (0, 0, 0), M['card'], cd, bevel=0.004)
    box('card_s', (0.009, 0.17, 0.02), (0, 0, 0.03), M['scarf'], cd)
    I['you'] = build_pawn('you_in', M['you'], scarf=True); I['you']['root'].parent = shake
    I['red'] = build_pawn('red_in', M['uni']); dress_inspector(I['red']); I['red']['root'].parent = shake
    I['crowd'] = []
    for (cx, cy, f), mm in zip(((-0.25, -0.62, 2.9), (0.05, -0.12, 3.4), (-0.55, -0.2, 2.2)), ('pB', 'pC', 'pD')):   # standing at the first reader
        e = build_pawn('cr_in', M[mm]); e['root'].parent = shake; I['crowd'].append((e, (cx, cy, f)))
    for (sx, sy), mm in zip(((-2.3, 0.82), (1.5, 0.82), (-3.2, -0.78)), ('pE', 'pC', 'pB')):   # seated extras (never you)
        e = build_pawn('ex_in', M[mm], h=0.72); e['root'].parent = shake; pose_pawn(e, (sx + 0.02, sy, 0.86))
    light('in_key', 'AREA', (0, -0.2, 4.2), 380, (1.0, 0.97, 0.92), root, size=6, size_y=2.2, shape='RECTANGLE')
    box('in_road', (80, 16, 0.2), (0, 0, -0.62), M['road'], root)
    bpy.ops.mesh.primitive_plane_add(size=1); sl = bpy.context.object; sl.name = 'slip'
    for v in sl.data.vertices: v.co = Vector((v.co.x * 1.0, v.co.y * 1.42, 0))
    sl.data.materials.append(M['paper']); I['slip'] = sl
    md = sl.modifiers.new('solid', 'SOLIDIFY'); md.thickness = 0.012
    return I

# ---------- nine figures, none won ----------
CO = Vector((0, -200, 0))
def build_tokens():
    C = {}
    box('tk_floor', (60, 60, 0.2), (CO.x, CO.y + 10, -0.1), M['crowdfloor'])
    box('tk_back', (60, 0.4, 30), (CO.x, CO.y + 14, 14), M['crowdfloor'])
    cyl('tk_body', 0.34, 0.98, (0, 0, 0.49), M['token'], r2=0.15, verts=24); b = bpy.context.object
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=10, radius=0.245); hd = bpy.context.object; smooth(hd); hd.data.materials.append(M['token']); hd.location = (0, 0, 1.16)
    bpy.ops.object.select_all(action='DESELECT'); b.select_set(True); hd.select_set(True); bpy.context.view_layer.objects.active = b; bpy.ops.object.join()
    for v in b.data.vertices: v.co.z += 0.49
    b.location = (0, 0, -80)
    C['tok'] = [dup(b, (CO.x + (i % 3 - 1) * 1.15 + (0.3 if (i // 3) % 2 else 0), CO.y + (i // 3) * 1.25, 0), rot=(0, 0, random.random() * 6.28)) for i in range(9)]
    light('tk_top', 'AREA', (CO.x, CO.y + 1.5, 9), 900, (0.5, 0.65, 1.0), size=10, shadow=True)
    aim(light('tk_rim', 'SPOT', (CO.x - 5, CO.y + 9, 5), 9000, (1.0, 0.72, 0.4), spot_size=1.1, spot_blend=0.8), (CO.x, CO.y + 1.2, 0))
    return C
DIM = (0.08, 0.1, 0.15, 0.0); AMB = (1.0, 0.66, 0.06, 1.0); LOSE = (0.55, 0.1, 0.07, 0.35)
def mix4(a, b, u): return tuple(lerp(a[i], b[i], u) for i in range(4))
def pose_tokens(C, t):
    for i, o in enumerate(C['tok']):
        ta = T_TK0 + 0.06 * i; u = rm(t, ta, ta + 0.2)
        col = mix4(DIM, AMB, eo(u)); z = hop(rm(t, ta, ta + 0.34), 0.25)
        if t >= T_LOSE: col = mix4(AMB, LOSE, eo(rm(t, T_LOSE + 0.03 * i, T_LOSE + 0.03 * i + 0.3)))
        o.color = col; o.location.z = z

# ---------- street ----------
MID = Vector((-0.5, -4.3, 0.15))    # where you wait for the middle door
def bus_x(t):
    if t < T_GO: return 0.0         # the bus stands at the stop the whole story
    dt = t - T_GO; return 0.5 * 5.0 * dt * dt

# ---------- cameras: loc, target, lens, f-stop, focus, shake ----------
def camera(t):
    sid, a, b = shot_at(t); u = rm(t, a, b); bx = bus_x(t)
    if sid == 's01':     # the bus standing at the stop, doors open
        return lerp3((7.8, -11.4, 2.6), (7.2, -10.6, 2.45), eo(u)), (1.0, -2.2, 1.6), 30, 2.2, Vector((0.5, -3.0, 1.4)), 1.0
    if sid in ('s02', 's07'):   # the slip
        return tuple(IO + Vector(lerp3((4.9, -6.0, 4.9), (3.9, -5.0, 3.6), eio(rm(t, a, a + 1.2))))), tuple(IO + Vector((0.0, 0.0, 1.2))), 45, 2.8, IO + Vector((0.0, 0, 1.2)), 1.0
    if sid == 's03':     # you get on by the middle door
        return lerp3((3.4, -9.6, 2.2), (3.0, -9.0, 2.1), eo(u)), (-0.6, -2.6, 1.5), 34, 1.8, Vector((-0.5, -3.8, 1.2)), 1.0
    if sid in ('s04', 's06', 's08', 's10'):   # inside, from above the cut-open near wall
        k = {'s04': ((3.6, -5.6, 6.4), (3.3, -5.2, 6.0), (0.3, 0.0, 0.9), 34), 's06': ((-2.6, -5.0, 5.0), (-2.3, -4.7, 4.8), (1.1, -0.3, 1.0), 36),
             's08': ((2.6, -4.8, 5.0), (2.4, -4.6, 4.8), (-0.5, -0.4, 1.0), 38), 's10': ((2.8, -5.0, 5.2), (2.6, -4.8, 5.0), (-0.4, -0.5, 1.0), 38)}[sid]
        return tuple(IO + Vector(lerp3(k[0], k[1], eo(u)))), tuple(IO + Vector(k[2])), k[3], 2.4, IO + Vector(k[2]), 0.8
    if sid == 's05':     # outside: the inspector gets on at the front door
        return lerp3((7.4, -8.6, 1.9), (7.0, -8.2, 1.85), eo(u)), (2.9, -2.6, 1.6), 36, 1.8, Vector((2.85, -3.4, 1.3)), 1.0
    if sid == 's09':     # nine figures
        return lerp3((CO.x + 0.6, CO.y - 7.4, 4.4), (CO.x + 0.3, CO.y - 6.6, 4.0), eio(u)), (CO.x + 0.15, CO.y + 1.2, 0.7), 36, 2.6, Vector((CO.x, CO.y + 1.2, 0.8)), 0.6
    e = eio(rm(t, a, DUR))   # end card: the bus leaves
    return lerp3((6.2, -9.0, 2.35), (8.5, -14.5, 7.0), e), lerp3((2.4, -2.2, 1.75), (6.0 + min(bx, 30) * 0.5, -2.0, 1.8), e), lerp(40, 36, e), 1.8, Vector((2.85 + min(bx, 20), -2.6, 1.3)), 1.0

def slip_pose(I, t, cm, t0, t1, on):
    sl = I['slip']; us = rm(t, t0, t1)
    if on and us > 0:
        e = eo(us)
        start = Matrix.Translation(IO + Vector((-0.45, -0.5, 1.5))) @ Euler((math.radians(70), 0, math.radians(40))).to_matrix().to_4x4()
        end = cm @ Matrix.Translation(Vector((0.0, -0.1, -3.4))) @ Euler((math.radians(-4), math.radians(7), math.radians(-3.5))).to_matrix().to_4x4()
        drift = Euler((0.012 * math.sin(t * 1.9), 0.02 * math.sin(t * 1.4 + 1), 0.008 * math.sin(t * 1.1))).to_matrix().to_4x4()
        mw = start.lerp(end, e) @ Euler((0, 0, (1 - e) * 5.5)).to_matrix().to_4x4() @ drift
        sl.matrix_world = mw @ Matrix.Scale(lerp(0.08, 1.0, eo(rm(us, 0, 0.7))), 4)
    else:
        sl.matrix_world = Matrix.Translation(IO + Vector((0, 0, -30))) @ Matrix.Scale(0.001, 4)

def you_inside(t):
    """position and facing of your figure inside: in by the middle door, wait at the crowd, squeeze to the next reader"""
    door = Vector((-0.5, -0.95, 0.45)); wait = Vector((-0.45, -0.95, 0.45)); side = Vector((0.55, -0.85, 0.45)); atB = Vector((RB[0] - 0.82, RB[1], 0.45))
    if t < T_A2:
        u1 = eio(rm(t, T_WALK0, 12.4)); u2 = eio(rm(t, T_C0, T_CHECK - 0.25))
        p = wait.lerp(side, u1).lerp(atB, u2) if t >= T_C0 else wait.lerp(side, u1)
        face = math.radians(10) if t > T_WALK0 else math.radians(70)
        walking = (T_WALK0 < t < 12.4) or (T_C0 < t < T_CHECK - 0.25)
        return p, face, walking
    # doing it right: straight to the first reader
    atA = Vector((RA[0] + 0.82, RA[1] - 0.05, 0.45))
    p = door.lerp(atA, eio(rm(t, T_BOARD2 + 0.4, T_TAP2 - 0.25)))
    return p, math.pi, T_BOARD2 + 0.4 < t < T_TAP2 - 0.25

def card_at(I, t, tap, hold, pad):
    k = eo(rm(t, tap - 0.32, tap)) * (1 - eio(rm(t, tap + 0.7, tap + 1.05)))
    p = hold.lerp(pad, k); I['card'].location = p - IO

def pose(scene, *args):
    t = scene.frame_current_final / FPS
    sid, a, b = shot_at(t)
    bus, you = S['bus'], S['you']; I = S['in']
    bx = bus_x(t)
    d1 = 1.0 - eio(rm(t, T_GO - 0.8, T_GO - 0.3)); d2 = d1
    pose_bus(bus, bx, bx, door=d1, door2=d2)
    # you on the street, at the middle door
    act2 = t >= T_A2
    hop0 = T_BOARD if not act2 else T_BOARD2 - 0.25
    h1 = rm(t, hop0, hop0 + 0.36); h2 = rm(t, hop0 + 0.38, hop0 + 0.78)
    loc = Vector(MID); loc.y += 0.85 * eio(h1) + 0.95 * eio(h2); loc.z += 0.2 * eio(h2)
    vis = 1 - rm(t, hop0 + 0.66, hop0 + 0.8)
    if not act2 and t > 9: vis = 0.0
    if sid in ('s01',): vis = 0.0     # hook: nobody boards yet (you are already inside)
    pose_pawn(you, loc, math.radians(90), 0.015 * math.sin(t * 2.2) + hop(h1, 0.34) + hop(h2, 0.38), 0, vis)
    # the inspector outside: hops in at the front door at 13:24:47
    hi1 = rm(t, T_INSP, T_INSP + 0.36); hi2 = rm(t, T_INSP + 0.38, T_INSP + 0.78)
    il = Vector((2.85, -4.0, 0.15)); il.y += 0.7 * eio(hi1) + 0.95 * eio(hi2); il.z += 0.2 * eio(hi2)
    ivis = (1 - rm(t, T_INSP + 0.66, T_INSP + 0.8)) if sid == 's05' else 0.0
    if not hasattr(S, 'insp_out'): pass
    pose_pawn(S['insp'], il, math.radians(90), hop(hi1, 0.3) + hop(hi2, 0.34), 0, ivis)
    pose_pawn(S['pB'], (-3.4, -6.2, 0.15), math.radians(80), 0.012 * math.sin(t * 1.7 + 1))
    # interior
    p, face, walking = you_inside(t)
    wob = 0.03 * abs(math.sin(t * 9)) if walking else 0.0
    yvis = 0.0 if (sid == 's10' and t < T_BOARD2 + 0.4) else 1.0
    pose_pawn(I['you'], p, face, 0.01 * math.sin(t * 3) + wob, 0.05 * math.sin(t * 9) if walking else 0.0, yvis)
    for e, (cx, cy, f) in I['crowd']: pose_pawn(e, (cx, cy, 0.45), f, 0.008 * math.sin(t * 2 + cx * 3))
    # the inspector inside: at the front after boarding, walks towards you
    rx = lerp(3.1, 2.6, eio(rm(t, 12.6, 15.5)))
    pose_pawn(I['red'], (rx, -0.25, 0.45), math.pi, 0.0, 0.0, 1.0 if t > T_INSP + 0.8 and sid in ('s06', 's08') else (1.0 if sid in ('s02', 's07') else 0.0))
    if sid in ('s02', 's07'): pose_pawn(I['red'], (-0.2, -0.45, 0.45), math.radians(-20), 0.0, -0.1 * math.sin(rm(t, a + 0.1, a + 0.6) * math.pi))
    # readers and the card
    I['sA'].color = R_OK if (act2 and t >= T_OK2) else R_IDLE
    I['sB'].color = R_OK if (not act2 and t >= T_CHECK) else R_IDLE
    if sid == 's06':
        hold = IO + Vector((p.x + 0.45, p.y + 0.04, 1.42)); pad = IO + Vector((RB[0] - 0.15, RB[1], RZ - 0.09))
        card_at(I, t, T_CHECK - 0.05, hold, pad); I['card'].rotation_euler = (0, 0, 0)
    elif sid == 's10':
        hold = IO + Vector((p.x - 0.45, p.y + 0.04, 1.42)); pad = IO + Vector((RA[0] + 0.15, RA[1], RZ - 0.09))
        card_at(I, t, T_TAP2, hold, pad); I['card'].rotation_euler = (0, 0, 0)
    else: I['card'].location = (0, 0, -40)
    cl_, tg, lens, fs, fp, shk = camera(t)
    cm = Matrix.Translation(Vector(cl_)) @ (Vector(tg) - Vector(cl_)).to_track_quat('-Z', 'Y').to_matrix().to_4x4()
    if sid == 's02': slip_pose(I, t, cm, T_SLIP0, T_SLIPL0, True)
    elif sid == 's07': slip_pose(I, t, cm, T_SLIP1, T_SLIPL1, True)
    else: slip_pose(I, t, cm, 0, 1, False)
    pose_tokens(S['tok'], t)
    aim_camera(S['cam'], cl_, tg, lens, fs, fp, t, shake=shk)

def build_scene(mblur=True):
    build_base(mblur)
    S['bus'] = build_bus('Bus')
    S['you'] = build_pawn('you', M['you'], scarf=True)
    S['insp'] = build_pawn('insp', M['uni']); dress_inspector(S['insp'])
    S['pB'] = build_pawn('pB', M['pB'])
    S['in'] = build_interior()
    S['tok'] = build_tokens()
    daylight()      # last, so it also tones down the bus lights

def points():
    I = S['in']; P = {}
    for key, sc in (('A', I['sA']), ('B', I['sB'])):
        mw = sc.matrix_world
        for i, (yy, zz) in enumerate(((-0.095, 0.07), (0.095, 0.07), (0.095, -0.07), (-0.095, -0.07))): P['r%s%d' % (key, i)] = mw @ Vector((0.0062, yy, zz))
        P['r' + key] = mw @ Vector((0.0062, 0, 0))
    P['in_you'] = I['you']['head'].matrix_world.translation; P['in_red'] = I['red']['head'].matrix_world.translation
    P['crowd'] = I['crowd'][1][0]['head'].matrix_world.translation
    P['insp_out'] = S['insp']['head'].matrix_world.translation
    br = S['bus']['body'].matrix_world
    P['door'] = br @ Vector((2.85, -1.3, 1.6)); P['door2'] = br @ Vector((-0.5, -1.3, 1.6))
    sm = I['slip'].matrix_world
    for i, (xx, yy) in enumerate(((-0.5, 0.71), (0.5, 0.71), (0.5, -0.71), (-0.5, -0.71))): P['slip%d' % i] = sm @ Vector((xx, yy, 0.007))
    for i, o in enumerate(S['tok']['tok']): P['tk%d' % i] = o.matrix_world @ Vector((0, 0, 1.45))
    return P

run(build_scene, pose, SHOTS, points)
