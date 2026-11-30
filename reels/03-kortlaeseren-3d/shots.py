# reels/03-kortlaeseren-3d/shots.py: Reel 3 "Kortlæseren virkede ikke" in 3D (case 26-0012, Movia, cancelled).
# The card reader says "Fejl" twice, you check in with the app after boarding, kontrolafgift 1.000 kr.,
# Movia could not document that the reader worked, the board cancelled it. 1 of 6 such cases was won.
# Direction: BRIEF.md. Facts and voice: ../REMAKE-PLAN.md section 5. Times are mirrored in remotion/src/timeline.ts.
#   blender -b --python reels/03-kortlaeseren-3d/shots.py -- still 50 16 1.9 4.4 6.0 7.1 9.0
#   blender -b --python reels/03-kortlaeseren-3d/shots.py -- anim 100 16 all
#   blender -b --python reels/03-kortlaeseren-3d/shots.py -- track
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'pipeline3d', 'blender'))
import kit
from kit import *
kit.configure(dur=37.7, workdir=HERE, seed=3)
DUR = kit.DUR; NF = kit.NF

# ---------- timeline (seconds) ----------
# Voice: vo_a lines 1-2 (the hook), then board_fejl_a.mp3 at 5.45 ("Du stiger på bussen, og kortlæseren siger fejl."),
# then vo_a from 5.29 s onwards placed at 8.75 (so everything after line 2 is 3.46 s later than in vo_a).
D = 3.46
T_TAP1, T_ERR1 = 1.3, 1.75          # hook: a tap and "Fejl" (voice: "fejl" 1.8)
T_SLIP0, T_SLIPL0 = 2.75, 3.7       # hook: the slip, 1.000 kr. (voice: "1.000" 3.14)
T_STOP, T_DOORS, T_BOARD = 5.0, 5.1, 5.85   # back to the start: the bus is at the stop, you get on ("Du stiger på bussen" 5.53)
T_TAPA, T_ERRA = 7.85, 8.30         # first try ("og kortlæseren siger fejl", "fejl" 8.30)
T_TAP2, T_ERR2 = 6.45 + D, 6.88 + D # second try, second "Fejl" ("Samme" 10.34): the one moment
T_APP, T_OK = 8.55 + D, 9.75 + D    # app check-in pressed, then confirmed
T_CLOSE, T_GO = 9.85 + D, 10.35 + D
T_KONTROL, T_SLIP, T_SLIPLAND = 12.55 + D, 14.0 + D, 15.0 + D
T_TK0, T_WIN, T_LOSE = 22.55 + D, 24.0 + D, 24.68 + D
T_FLASH = 28.1 + D
T_GO2 = 31.0 + D
SHOTS = [('s01', 0.0, 2.6), ('s02', 2.6, 5.45), ('s03', 5.45, 6.9), ('s04', 6.9, 10.21), ('s05', 10.21, 11.41), ('s06', 11.41, 13.66),
         ('s07', 13.66, 15.66), ('s08', 15.66, 17.41), ('s09', 17.41, 19.06), ('s10', 19.06, 20.46), ('s11', 20.46, 25.91),
         ('s12', 25.91, 30.81), ('s13', 30.81, 33.86), ('s14', 33.86, DUR)]
def shot_at(t): return kit.shot_at(SHOTS, t)

# ---------- interior cutaway (far from the street), with the card reader ----------
IO = Vector((0, 200, 0))
RX, RY, RZ = 2.15, -0.55, 1.62          # reader pole (x, y) and housing height, interior coordinates
YR = (3.0, -0.55, 0.45)                 # where you stand at the reader (facing -x)
RD_IDLE = (0.3, 0.55, 1.0, 0.32); RD_ERR = (1.0, 0.04, 0.02, 0.5); RD_OFF = (0.12, 0.2, 0.35, 0.12)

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
    box('in_wallN', (8.0, 0.1, 0.45), (0, -1.15, 0.65), M['bus'], shake, bevel=0.03)
    box('in_front', (0.1, 2.4, 1.4), (3.95, 0, 1.1), M['bus'], shake, bevel=0.03)
    box('in_rear', (0.1, 2.4, 1.15), (-3.95, 0, 1.0), M['bus'], shake, bevel=0.03)
    box('in_dash', (0.6, 1.0, 0.7), (3.5, 0.6, 0.8), M['dark'], shake, bevel=0.05)
    for wx in (2.6, -2.6):
        for wy in (1.1, -1.1): cyl('in_tyre', 0.5, 0.3, (wx, wy, 0.0), M['tyre'], shake, rot=(math.pi / 2, 0, 0))
    seat = box('seat', (0.52, 0.5, 0.42), (0, 0, -60), M['seat'], None, bevel=0.06); back = box('seatb', (0.12, 0.5, 0.7), (0, 0, -60), M['seat'], None, bevel=0.05)
    for sx in (-3.2, -2.3, -1.4, 0.6):
        dup(seat, (sx, 0.82, 0.66), shake); dup(back, (sx - 0.3, 0.82, 0.95), shake)
    for sx in (-3.2, -2.3):
        dup(seat, (sx, -0.78, 0.66), shake); dup(back, (sx - 0.3, -0.78, 0.95), shake)
    for px, py in ((-0.5, 0.05), (-2.8, -0.2)): cyl('in_pole', 0.035, 2.3, (px, py, 1.6), M['pole'], shake)
    box('in_rail', (6.5, 0.04, 0.04), (-0.3, -0.1, 2.7), M['pole'], shake)
    # the card reader on its own pole, screen facing +x (towards you)
    cyl('rd_pole', 0.035, 2.3, (RX, RY, 1.6), M['pole'], shake)
    hb = empty('rd', (RX + 0.075, RY, RZ), shake); I['rd'] = hb
    box('rd_case', (0.1, 0.25, 0.38), (0, 0, 0), M['rcase'], hb, bevel=0.025)
    sc = box('rd_screen', (0.012, 0.19, 0.14), (0.052, 0, 0.075), M['screen'], hb); sc.color = RD_IDLE; I['rscreen'] = sc
    box('rd_pad', (0.01, 0.17, 0.11), (0.052, 0, -0.09), M['rpad'], hb, bevel=0.01)
    I['rlight'] = light('rd_l', 'POINT', (0.3, 0, 0.07), 0, (1.0, 0.12, 0.06), hb, shadow=False, shadow_soft_size=0.05)
    # the card (plain white, yellow stripe)
    cd = empty('card', (0, 0, -40), shake); I['card'] = cd
    box('card_b', (0.008, 0.17, 0.108), (0, 0, 0), M['card'], cd, bevel=0.004)
    box('card_s', (0.009, 0.17, 0.02), (0, 0, 0.03), M['scarf'], cd)
    # people
    I['you'] = build_pawn('you_in', M['you'], scarf=True, phone=True); I['you']['root'].parent = shake
    I['red'] = build_pawn('red_in', M['uni']); dress_inspector(I['red']); I['red']['root'].parent = shake
    for (sx, sy), mm in zip(((-2.3, 0.82), (-1.4, 0.82), (-3.2, -0.78)), ('pB', 'pE', 'pD')):
        e = build_pawn('ex_in', M[mm], h=0.72); e['root'].parent = shake; pose_pawn(e, (sx + 0.02, sy, 0.86))
    # cooler strip light than Reel 1 (the look of this batch)
    light('in_key', 'AREA', (0, -0.2, 4.2), 560 * K['key'], (0.82, 0.92, 1.0), root, size=6, size_y=2.2, shape='RECTANGLE')
    aim(light('in_fill', 'AREA', (3, -6, 3), 170, (0.45, 0.6, 1.0), root, size=5, shadow=False), (0, 0, 1))
    aim(light('in_rdkey', 'SPOT', (3.6, -1.6, 3.0), 160, (0.85, 0.93, 1.0), root, spot_size=0.9, spot_blend=0.9, shadow_soft_size=0.3), (RX, RY, RZ))
    I['sweep'] = [light('in_sweep%d' % i, 'POINT', (0, -3.2, 4.5), 0, (1.0, 0.74, 0.4), root, shadow=True, shadow_soft_size=0.3) for i in range(2)]
    box('in_road', (80, 16, 0.2), (0, 0, -0.62), M['road'], root)
    I['dashes'] = [box('in_dash%d' % i, (2.2, 0.16, 0.02), (0, -2.6, -0.5), M['dash'], root) for i in range(8)]
    bpy.ops.mesh.primitive_plane_add(size=1); sl = bpy.context.object; sl.name = 'slip'
    for v in sl.data.vertices: v.co = Vector((v.co.x * 1.0, v.co.y * 1.42, 0))
    sl.data.materials.append(M['paper']); I['slip'] = sl
    md = sl.modifiers.new('solid', 'SOLIDIFY'); md.thickness = 0.012
    return I

# ---------- six figures: 1 of 6 cases won (far away) ----------
CO = Vector((0, -200, 0)); WIN_I = 1
def tk_pos(i):
    row, col = divmod(i, 3)
    return Vector((CO.x + (col - 1) * 1.15 + (0.35 if row else 0.0), CO.y + row * 1.35, 0))
def build_tokens():
    C = {}
    box('tk_floor', (60, 60, 0.2), (CO.x, CO.y + 10, -0.1), M['crowdfloor'])
    box('tk_back', (60, 0.4, 30), (CO.x, CO.y + 14, 14), M['crowdfloor'])
    cyl('tk_body', 0.34, 0.98, (0, 0, 0.49), M['token'], r2=0.15, verts=24); b = bpy.context.object
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=10, radius=0.245); hd = bpy.context.object; smooth(hd); hd.data.materials.append(M['token']); hd.location = (0, 0, 1.16)
    bpy.ops.object.select_all(action='DESELECT'); b.select_set(True); hd.select_set(True); bpy.context.view_layer.objects.active = b; bpy.ops.object.join()
    for v in b.data.vertices: v.co.z += 0.49
    b.location = (0, 0, -80)
    C['tok'] = [dup(b, tuple(tk_pos(i)), rot=(0, 0, random.random() * 6.28)) for i in range(6)]
    light('tk_top', 'AREA', (CO.x, CO.y + 1, 9), 900, (0.5, 0.65, 1.0), size=10, shadow=True)
    aim(light('tk_rim', 'SPOT', (CO.x - 5, CO.y + 8, 5), 9000, (1.0, 0.72, 0.4), spot_size=1.1, spot_blend=0.8), (CO.x, CO.y + 0.6, 0))
    return C
DIM = (0.08, 0.1, 0.15, 0.0); AMB = (1.0, 0.66, 0.06, 1.0); LOSE = (0.55, 0.1, 0.07, 0.35); WINC = (0.12, 0.95, 0.42, 1.6)
def mix4(a, b, u): return tuple(lerp(a[i], b[i], u) for i in range(4))
def pose_tokens(C, t):
    for i, o in enumerate(C['tok']):
        ta = T_TK0 + 0.12 * i                       # they light up one by one as the line starts
        u = rm(t, ta, ta + 0.2); col = mix4(DIM, AMB, eo(u)); z = hop(rm(t, ta, ta + 0.36), 0.25); s = 1.0
        if i == WIN_I and t >= T_WIN:
            v = eo(rm(t, T_WIN, T_WIN + 0.3)); col = mix4(AMB, WINC, v); z = hop(rm(t, T_WIN, T_WIN + 0.5), 0.8) + 0.2 * eo(rm(t, T_WIN + 0.5, T_WIN + 0.9)); s = 1 + 0.2 * v
        elif i != WIN_I and t >= T_LOSE:
            col = mix4(AMB, LOSE, eo(rm(t, T_LOSE + 0.04 * i, T_LOSE + 0.04 * i + 0.3)))
        o.color = col; o.location.z = z; o.scale = (s, s, s)

# ---------- the street ----------
def bus_x(t):
    if t <= T_STOP: return -70 * (1 - t / T_STOP) ** 2.4
    if t <= T_GO: return 0.0
    if t < T_GO2 - 1:                                # pulls away
        dt = t - T_GO; a = 5.0; tv = 2.2
        return 0.5 * a * dt * dt if dt < tv else 0.5 * a * tv * tv + a * tv * (dt - tv)
    return 200.0                                     # gone by the end card
def settle(t, t0):
    dip = 0.022 * rm(t, t0 - 1.3, t0 - 0.15) * (1 - rm(t, t0 - 0.05, t0 + 0.02))
    after = t - t0
    return dip + (-0.02 * math.exp(-after * 4.5) * math.cos(after * 13) if after > 0 else 0.0)

# ---------- cameras: returns loc, target, lens, f-stop, focus point, shake ----------
def rd_world(dx=0.0, dy=0.0, dz=0.0): return IO + Vector((RX + 0.13 + dx, RY + dy, RZ + 0.075 + dz))
def camera(t):
    sid, a, b = shot_at(t); u = rm(t, a, b); bx = bus_x(t)
    scr = rd_world()
    if sid == 's01':     # reader close-up; the card comes in from the right
        return tuple(IO + Vector(lerp3((2.95, -1.12, 1.92), (2.82, -1.02, 1.86), eo(u)))), tuple(scr + Vector((0, 0, -0.04))), 50, 2.2, scr, 0.35
    if sid == 's03':     # the stop: the bus pulls in, you get on
        return lerp3((6.8, -10.0, 2.6), (6.2, -9.2, 2.35), eo(u)), lerp3((1.4, -2.8, 1.6), (2.2, -3.0, 1.45), eo(u)), 36, 1.8, Vector((2.85, -3.4, 1.2)), 1.0
    if sid == 's04':     # over your shoulder at the reader
        return tuple(IO + Vector(lerp3((3.75, -1.55, 2.35), (3.62, -1.45, 2.25), eo(u)))), tuple(scr + Vector((0.03, 0.0, -0.1))), 32, 2.0, scr, 0.6
    if sid == 's05':     # punch-in on the second "Fejl"
        k = eo(rm(t, T_ERR2 - 0.02, T_ERR2 + 0.22))
        return tuple(IO + Vector(lerp3((2.85, -0.98, 1.84), (2.62, -0.86, 1.77), k))), tuple(scr + Vector((0, 0, -0.04))), lerp(50, 53, k), 2.4, scr, 0.3
    if sid == 's06':     # point of view: your phone, the reader behind it
        return tuple(IO + Vector(lerp3((3.36, -0.47, 1.76), (3.3, -0.47, 1.73), eio(u)))), tuple(IO + Vector((1.9, -0.6, 1.2))), 21, 1.4, IO + Vector((2.45, -0.55, 1.42)), 0.4
    if sid == 's07':     # the bus pulls away with you inside
        return lerp3((9.5, -9.0, 2.2), (8.6, -8.3, 2.0), u), (min(bx, 14) * 0.7 + 0.5, -1.6, 1.7), 30, 1.8, Vector((bx + 1.0, -2.6, 1.5)), 1.0
    if sid == 's08':     # the cutaway: the inspector comes down the aisle
        return tuple(IO + Vector(lerp3((5.6, -6.8, 5.4), (4.9, -6.0, 4.9), eo(u)))), tuple(IO + Vector((-0.2, 0.1, 1.0))), 50, 1.8, IO + Vector((0.0, 0, 1.2)), 1.0
    if sid in ('s02', 's09'):     # the slip flies into the lens
        return tuple(IO + Vector(lerp3((4.9, -6.0, 4.9), (3.9, -5.0, 3.6), eio(rm(t, a, a + 1.2))))), tuple(IO + Vector((0.0, 0.0, 1.2))), 45, 2.8, IO + Vector((0.0, 0, 1.2)), 1.0
    if sid == 's10':     # the complaint: slow push on the reader
        return tuple(IO + Vector(lerp3((3.55, -1.7, 2.1), (3.25, -1.45, 1.98), eio(u)))), tuple(scr + Vector((0.1, 0, -0.12))), 40, 2.0, scr, 0.5
    if sid == 's11':     # "Virkede kortlæseren?": a slow arc round the reader
        ang = lerp(-0.62, -0.25, eio(u)); r = lerp(1.6, 1.42, eio(u))
        return tuple(scr + Vector((r * math.cos(ang), r * math.sin(ang), 0.14))), tuple(scr + Vector((0, 0, -0.13))), 45, 2.2, scr, 0.35
    if sid == 's12':     # six figures
        return lerp3((CO.x + 0.6, CO.y - 7.6, 4.2), (CO.x + 0.4, CO.y - 6.6, 3.6), eio(u)), (CO.x + 0.15, CO.y + 0.7, 0.7), 40, 2.6, Vector((CO.x, CO.y + 0.6, 0.8)), 0.6
    if sid == 's13':     # you photograph the error
        return tuple(IO + Vector(lerp3((3.35, -1.45, 1.98), (3.25, -1.38, 1.94), eo(u)))), tuple(scr + Vector((0.2, 0.05, -0.15))), 30, 2.0, IO + Vector((2.45, -0.55, 1.5)), 0.5
    e = eio(rm(t, a, DUR))   # end card: the empty stop, the camera rises
    return lerp3((6.2, -9.0, 2.3), (8.0, -13.5, 6.2), e), lerp3((2.4, -2.6, 1.6), (3.5, -1.5, 1.4), e), 36, 1.8, Vector((2.85, -3.8, 1.2)), 1.0

# ---------- pose ----------
def card_pose(I, t, tap):
    """the card: comes up to the reader, hangs a beat, goes back. Returns visibility."""
    hold = IO + Vector((YR[0] - 0.5, YR[1] - 0.04, 1.42)); pad = IO + Vector((RX + 0.075 + 0.075, RY, RZ - 0.09))
    k = eo(rm(t, tap - 0.32, tap)) * (1 - eio(rm(t, tap + 0.7, tap + 1.05)))
    p = hold.lerp(pad, k); p.z += 0.03 * math.sin(rm(t, tap - 0.32, tap) * math.pi)
    I['card'].location = p - IO; I['card'].rotation_euler = (0.0, -0.12 * (1 - k), 0.15 * (1 - k))
    return 1.0

def pose(scene, *args):
    t = scene.frame_current_final / FPS
    sid, a, b = shot_at(t)
    I = S['in']; you, bus = S['you'], S['bus']
    # ----- bus on the street
    bx = bus_x(t)
    d = eio(rm(t, T_DOORS, T_DOORS + 0.6)) * (1 - eio(rm(t, T_CLOSE, T_CLOSE + 0.5)))
    lean = -0.012 * rm(t, T_GO, T_GO + 0.5) * (1 - rm(t, T_GO + 1.6, T_GO + 2.4)) if t > T_GO else 0.0
    st = settle(t, T_STOP)
    pose_bus(bus, bx, bx, pitch=st + lean, dz=-abs(st) * 0.6, door=d)
    # ----- you on the street: wait, turn to the door, hop in
    face = math.radians(165) + (math.radians(90) - math.radians(165)) * eio(rm(t, T_STOP - 0.5, T_STOP + 0.2))
    h1 = rm(t, T_BOARD, T_BOARD + 0.36); h2 = rm(t, T_BOARD + 0.38, T_BOARD + 0.78)
    loc = Vector(STOP); loc.y += 0.85 * eio(h1) + 0.95 * eio(h2); loc.z += 0.2 * eio(h2)
    vis = 1 - rm(t, T_BOARD + 0.66, T_BOARD + 0.8)
    if t > 12 + D: vis = 0.0
    pose_pawn(you, loc, face, 0.015 * math.sin(t * 2.2) + hop(h1, 0.34) + hop(h2, 0.38), 0, vis)
    you['ph'].scale = (0.0001, 0.0001, 0.0001)
    pose_pawn(S['pB'], (-3.4, -6.2, 0.15), math.radians(80), 0.012 * math.sin(t * 1.7 + 1), 0, 1.0 if t < 12 + D else 0.0)
    # ----- interior: bus shake only once it drives
    moving = t > T_GO
    I['shake'].location = (0, 0, (0.012 * math.sin(t * 31) + 0.008 * math.sin(t * 47 + 1)) if moving else 0.0)
    I['shake'].rotation_euler = (0.004 * math.sin(t * 9) if moving else 0.0, 0, 0)
    for i, lg in enumerate(I['sweep']):
        ph = ((t * 0.55 + i * 0.5) % 1.0); lg.location = (lerp(14, -14, ph), -3.4, 4.6); lg.data.energy = (1500 * math.sin(ph * math.pi)) if moving else 0.0
    for i, dd in enumerate(I['dashes']): dd.location.x = 20 - (((t - T_GO) * 11 if moving else 0) + i * 5.5) % 44
    # reader screen: idle / error
    err = (T_ERR1 <= t < T_ERR1 + 0.9 and sid == 's01') or (T_ERRA <= t < T_ERRA + 0.9 and sid == 's04') or (T_ERR2 <= t < 9.0 + D and sid in ('s05',)) or sid == 's13'
    if sid in ('s10', 's11'): col = RD_OFF
    elif err:
        fl = 1.0 if sid == 's13' else (0.75 + 0.25 * math.cos((t - (T_ERR2 if sid == 's05' else T_ERRA if sid == 's04' else T_ERR1)) * 18))
        col = (RD_ERR[0], RD_ERR[1], RD_ERR[2], RD_ERR[3] * fl)
    else: col = RD_IDLE
    I['rscreen'].color = col; I['rlight'].data.energy = 9.0 * col[3] if err else 0.0
    # card: visible in the tap shots
    if sid == 's01': card_pose(I, t, T_TAP1); cvis = True
    elif sid in ('s04', 's05'): card_pose(I, t, T_TAPA if t < T_TAPA + 1.1 else T_TAP2); cvis = True
    else: cvis = False
    if not cvis: I['card'].location = (0, 0, -40)
    # you inside: at the reader until the bus drives, then in the aisle
    yi = I['you']
    at_reader = sid in ('s01', 's04', 's05', 's06', 's10', 's11', 's13')
    if at_reader:
        nod = 0.12 * math.sin(rm(t, T_APP - 0.12, T_APP + 0.3) * math.pi) if sid == 's06' else 0.0
        jolt = -0.08 * math.sin(rm(t, T_ERR2, T_ERR2 + 0.35) * math.pi) if sid == 's05' else 0.0
        pose_pawn(yi, YR, math.pi, 0.01 * math.sin(t * 2.4), nod + jolt)
        state = 'ok' if (sid == 's06' and t >= T_OK) else ('wait' if sid == 's06' and t >= T_APP else 'idle')
        if sid == 's13': state = 'ok'
        pose_phone(yi, state, t)
        show_phone = sid in ('s06', 's13')
        yi['ph'].scale = (1, 1, 1) if show_phone else (0.0001, 0.0001, 0.0001)
        if sid == 's13':   # phone raised towards the reader, a flash on "billede"
            yi['ph'].location = (0.6, -0.3, 1.2); yi['ph'].rotation_euler = (0, 0.05, -0.6)
            fl = math.exp(-max(0.0, t - T_FLASH) * 14) if t >= T_FLASH else 0.0
            yi['plight'].data.energy = 46 + 900 * fl; yi['plight'].data.color = (1, 1, 1) if fl > 0.02 else (0.3, 1.0, 0.55)
        else:
            yi['ph'].location = (0.55, 0, 1.0); yi['ph'].rotation_euler = (0, 0.3, 0)
    else:
        pose_pawn(yi, (0.6, -0.32, 0.45), math.pi, 0.01 * math.sin(t * 6), 0.1 * math.sin(rm(t, 13.2 + D, 13.9 + D) * math.pi))
        pose_phone(yi, 'ok', t); yi['ph'].scale = (1, 1, 1); yi['ph'].location = (0.55, 0, 1.0); yi['ph'].rotation_euler = (0, 0.3, 0)
    pov = sid == 's06'
    hide = pov or sid == 's11'      # s10 arcs round the reader; your figure would hide its screen (and the overlay can't be hidden behind it)
    for o_ in yi['mesh']: o_.scale = (0.0001, 0.0001, 0.0001) if hide else (1, 1, 1)
    if pov: c_ = yi['screen'].color; yi['screen'].color = (c_[0], c_[1], c_[2], c_[3] * 0.25)
    # inspector
    rx = lerp(-3.2, -0.55, eio(rm(t, 12.05 + D, 13.45 + D))) if sid != 's02' else -0.55
    pose_pawn(I['red'], (rx, -0.32, 0.45), 0.0, hop((rm(t, 12.05 + D, 13.45 + D) * 4) % 1.0, 0.07) if 12.05 + D < t < 13.45 + D else 0.0, -0.12 * math.sin(rm(t, 13.45 + D, 14.1 + D) * math.pi), 1.0 if sid in ('s02', 's08', 's09') else 0.0)
    # slip: from the inspector into the lens
    sl = I['slip']; cam = S['cam']
    cl_, tg, lens, fs, fp, shk = camera(t)
    cm = Matrix.Translation(Vector(cl_)) @ (Vector(tg) - Vector(cl_)).to_track_quat('-Z', 'Y').to_matrix().to_4x4()
    us = rm(t, T_SLIP0, T_SLIPL0) if sid == 's02' else rm(t, T_SLIP, T_SLIPLAND)
    if sid in ('s02', 's09') and us > 0:
        e = eo(us)
        start = Matrix.Translation(IO + Vector((-0.45, -0.5, 1.5))) @ Euler((math.radians(70), 0, math.radians(40))).to_matrix().to_4x4()
        end = cm @ Matrix.Translation(Vector((0.0, -0.1, -3.4))) @ Euler((math.radians(-4), math.radians(7), math.radians(-3.5))).to_matrix().to_4x4()
        drift = Euler((0.012 * math.sin(t * 1.9), 0.02 * math.sin(t * 1.4 + 1), 0.008 * math.sin(t * 1.1))).to_matrix().to_4x4()
        mw = start.lerp(end, e) @ Euler((0, 0, (1 - e) * 5.5)).to_matrix().to_4x4() @ drift
        sl.matrix_world = mw @ Matrix.Scale(lerp(0.08, 1.0, eo(rm(us, 0, 0.7))), 4)
    else:
        sl.matrix_world = Matrix.Translation(IO + Vector((0, 0, -30))) @ Matrix.Scale(0.001, 4)
    # ----- six figures
    pose_tokens(S['tok'], t)
    # ----- camera (a small shake on the second error)
    kick = 0.0
    if sid == 's05': kick = 0.02 * math.exp(-max(0, t - T_ERR2) * 7) * math.sin((t - T_ERR2) * 60) if t >= T_ERR2 else 0.0
    aim_camera(cam, Vector(cl_) + Vector((0, 0, kick)), tg, lens, fs, fp, t, shake=shk)

def build_scene(mblur=True):
    build_base(mblur)
    S['bus'] = build_bus('Bus')
    S['you'] = build_pawn('you', M['you'], scarf=True, phone=True)
    S['pB'] = build_pawn('pB', M['pB'])
    S['in'] = build_interior()
    S['tok'] = build_tokens()

def points():
    """the things the Remotion overlay pins to"""
    I = S['in']; P = {}
    rs = I['rscreen'].matrix_world
    for i, (yy, zz) in enumerate(((-0.095, 0.07), (0.095, 0.07), (0.095, -0.07), (-0.095, -0.07))): P['rs%d' % i] = rs @ Vector((0.0062, yy, zz))
    P['reader'] = rs @ Vector((0.0062, 0, 0))
    mw = I['you']['screen'].matrix_world
    for i, (yy, zz) in enumerate(((0.165, 0.31), (-0.165, 0.31), (-0.165, -0.31), (0.165, -0.31))): P['ps%d' % i] = mw @ Vector((-0.007, yy, zz))
    P['phone'] = mw @ Vector((-0.007, 0, 0))
    sm = I['slip'].matrix_world
    for i, (xx, yy) in enumerate(((-0.5, 0.71), (0.5, 0.71), (0.5, -0.71), (-0.5, -0.71))): P['slip%d' % i] = sm @ Vector((xx, yy, 0.007))
    P['in_red'] = I['red']['head'].matrix_world.translation; P['in_you'] = I['you']['head'].matrix_world.translation
    for i, o in enumerate(S['tok']['tok']): P['tk%d' % i] = o.matrix_world @ Vector((0, 0, 1.45))
    P['door'] = S['bus']['body'].matrix_world @ Vector((2.85, -1.3, 1.6))
    return P

run(build_scene, pose, SHOTS, points)
