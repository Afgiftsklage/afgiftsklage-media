# reels/_template/shots.py: the smallest working 3D Reel. Copy this folder to reels/NN-<name>/ and build the story here.
# 6 seconds, 3 shots: the bus arrives at the stop, close-up of "you" checking in on the phone, the inspector steps out.
#   blender -b --python reels/_template/shots.py -- still 50 64 1.0 3.0 5.0      (samples = Cycles samples; finals 256)
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'pipeline3d', 'blender'))
import kit
from kit import *
kit.configure(dur=6.0, workdir=HERE)
# The pro look (approved by Mads 7 Dec 2026, pipeline3d/blender/LOOK.md): Cycles, real materials, a city photo as sky,
# our GLB bus and stop. On by default for new Reels; look=0 on the command line gives the old EEVEE look.
# mega=1 (Mads 9 Dec 2026): Megascans pavement (~50 cm slabs, even grey) where afk-assets/megascans/ exists (the PC);
# elsewhere it falls back to the Poly Haven granite by itself (log: look.mega_polyhaven).
for k_, v_ in dict(look=1, glbbus=1, glbstop=1, mega=1).items(): kit.K.setdefault(k_, v_)
DUR = kit.DUR

# ----- timeline (seconds). Keep every time here and mirror it in remotion/src/timeline.ts
T_STOP, T_DOOR, T_TAP, T_OK = 2.0, 2.3, 2.6, 4.2
SHOTS = [('s01', 0.0, 2.4), ('s02', 2.4, 4.6), ('s03', 4.6, DUR)]

def bus_x(t):
    """bus centre x; the front door is at x + 2.85, which lines up with STOP when x = 0"""
    return -60 * (1 - min(t, T_STOP) / T_STOP) ** 2.4

def build_scene(mblur=True):
    build_base(mblur)                                                      # street, camera, world, render settings
    S['bus'] = build_bus('Bus')
    S['you'] = build_pawn('you', M['you'], scarf=True, phone=True)
    S['insp'] = build_pawn('insp', M['uni']); dress_inspector(S['insp'])
    S['other'] = build_pawn('other', M['pC'])
    if kit.K['look'] >= 1:                                                 # product-shot key + rim on "you"
        import look; look.hero_light(STOP)

def camera(t):
    """returns camera location, target, lens (mm), f-stop, focus point"""
    sid, a, b = kit.shot_at(SHOTS, t); u = rm(t, a, b); you = Vector((STOP.x, STOP.y, 1.2))
    if sid == 's01':   # wide, slow push in while the bus pulls in
        return lerp3((7.6, -10.6, 3.0), (6.8, -9.6, 2.6), eo(u)), (1.5, -2.6, 1.5), 35, 2.0, you
    if sid == 's02':   # point of view: your own phone in front of the open bus door (your pawn is hidden in pose())
        return lerp3((2.87, -4.7, 1.74), (2.85, -4.45, 1.72), eio(u)), (2.85, -3.2, 1.09), 21, 1.4, Vector((STOP.x, STOP.y + 0.55, 1.15))
    return lerp3((6.0, -7.5, 1.6), (5.4, -7.0, 1.5), eo(u)), (2.85, -2.8, 1.4), 32, 1.8, Vector((2.85, -3.0, 1.2))

def pose(scene, *args):
    t = scene.frame_current_final / FPS
    bx = bus_x(t)
    door = eio(rm(t, T_DOOR, T_DOOR + 0.6))
    pose_bus(S['bus'], bx, bx, door=door)
    state = 'idle' if t < T_TAP else ('wait' if t < T_OK else 'ok')
    sid = kit.shot_at(SHOTS, t)[0]; pov = sid == 's02'
    face = math.radians(165) + (math.radians(90) - math.radians(165)) * eio(rm(t, T_STOP - 0.5, T_STOP + 0.2))   # turn to the door
    pose_pawn(S['you'], STOP, face, 0.015 * math.sin(t * 2.2)); pose_phone(S['you'], state, t)
    for o_ in S['you']['mesh']: o_.scale = (0.0001, 0.0001, 0.0001) if pov else (1, 1, 1)   # hide your own body in the POV shot
    pose_pawn(S['other'], (-2.0, -5.0, 0.15), math.radians(80), 0.012 * math.sin(t * 1.7))
    # inspector: hidden until the door is open, then hops down from the front door
    h = rm(t, 4.7, 5.2)
    pose_pawn(S['insp'], (2.85, -2.9 - 0.9 * eio(h), 0.15 + 0.6 * (1 - eio(h))), math.radians(-90), hop(h, 0.3), 0, 1.0 if t > 4.6 else 0.0)
    loc, tg, lens, fs, fp = camera(t)
    aim_camera(S['cam'], loc, tg, lens, fs, fp, t)

def points():
    """screen points for Remotion (text and the app screen get pinned to these)"""
    return {'phone': S['you']['screen'].matrix_world @ Vector((-0.007, 0, 0)), 'door': S['bus']['body'].matrix_world @ Vector((2.85, -1.3, 1.6))}

run(build_scene, pose, SHOTS, points)
