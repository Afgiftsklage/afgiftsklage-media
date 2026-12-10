# pipeline3d/blender/camtest/presets_demo.py : every camera preset and camera-made transition in one 15 s clip on the
# kit's street, so a person can see them move. Low-res EEVEE in the cloud is enough for that:
#   ~/bpyenv/bin/python pipeline3d/blender/camtest/presets_demo.py -- anim 25 8 all look=0
#   ~/bpyenv/bin/python pipeline3d/blender/camtest/presets_demo.py -- check        (the camera rules only, no render)
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
import kit
from kit import *
import cam
kit.configure(dur=15.0, workdir=HERE)
for k_, v_ in dict(look=0).items(): kit.K.setdefault(k_, v_)

T_STOP, T_DOOR, T_TAP, T_OK, T_INSP = 2.0, 2.3, 4.0, 5.0, 9.2
YOU = Vector((STOP.x, STOP.y, 1.2)) if 'STOP' in dir(kit) else Vector((2.85, -4.0, 1.2))
def bus_x(t): return -60 * (1 - min(t, T_STOP) / T_STOP) ** 2.4
def insp_at(t):
    """the inspector hops down from the front door at T_INSP, then walks to the stop"""
    h = rm(t, T_INSP, T_INSP + 0.5); w = eio(rm(t, T_INSP + 0.6, T_INSP + 2.6))
    x = 2.85 + 1.4 * w; y = -2.9 - 0.9 * eio(h) - 1.1 * w
    return Vector((x, y, 0.15 + 0.6 * (1 - eio(h))))

CAMS = []
def build_scene(mblur=True):
    build_base(mblur)
    if kit.K.get('fast', 0) >= 1:          # cloud preview: no ray tracing, light volumes (the moves are what we look at)
        ee = bpy.context.scene.eevee
        for k_, v_ in (('use_raytracing', False), ('volumetric_samples', 8), ('volumetric_tile_size', '16'), ('use_shadows', True)):
            try: setattr(ee, k_, v_)
            except Exception: pass
    if kit.K.get('fast', 0) >= 2:          # Cycles on the CPU with few samples + denoiser: faster than software-GL EEVEE here
        sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
        sc.cycles.samples = int(kit.K.get('cs', 12)); sc.cycles.use_denoising = True
        try: sc.cycles.denoiser = 'OPENIMAGEDENOISE'
        except Exception: pass
        sc.cycles.max_bounces = 4
    S['bus'] = build_bus('Bus')
    S['you'] = build_pawn('you', M['you'], scarf=True, phone=True)
    S['insp'] = build_pawn('insp', M['uni']); dress_inspector(S['insp'])
    # the sheet of paper on the shelter bench: where the camera comes OUT after going into the phone
    S['paper'] = box('paper', (0.30, 0.42, 0.004), (-3.2, -6.4, 0.68), mat('paperw', srgb('#f2efe6'), 0.6, emit=srgb('#f2efe6'), es=0.25))
    make_cams()

def make_cams():
    """the camera timeline, built after the scene so the phone screen's real position can be used"""
    global CAMS
    you = V3(YOU); door = (2.85, -2.6, 1.5)
    WIDE = cam.F((7.6, -10.6, 3.0), (1.5, -2.6, 1.5), 35, 2.0, focus=you)
    CLOSE = cam.F((4.4, -6.6, 1.55), (2.85, -4.0, 1.25), 45, 2.0, focus=you)
    POV = cam.F((2.87, -4.7, 1.74), (2.85, -3.2, 1.09), 21, 1.4, focus=(2.85, -3.45, 1.15))
    # where the phone screen is when the camera pushes into it (pose the scene at that time and read it)
    bpy.context.scene.frame_set(int(6.0 * FPS)); pose(bpy.context.scene); bpy.context.view_layer.update(); scr = S['you']['screen'].matrix_world.translation
    scr = V3(scr); n = cam.V(POV.loc) - scr
    PAPER = (-3.2, -6.4, 0.685)
    SHELTER = cam.F((-0.6, -9.6, 2.1), (-3.0, -5.6, 1.0), 30, 2.8, focus=(-3.2, -6.0, 0.8))
    STREET = cam.F((-1.6, -8.6, 1.6), (2.85, -4.3, 1.3), 35, 2.2, focus=you)
    LAMP_NEAR, LAMP_FAR = (9.0, -3.4, 5.43), (-7.0, -3.4, 5.43)
    CAMS = [
        cam.seg('stop', 0.0, 3.4, cam.handover(WIDE, CLOSE, t0=1.3, t1=2.6), exit=cam.blur_in(dur=0.5), subject=you, name='1 hand-over'),
        cam.seg('phone', 3.4, 6.2, cam.rack(POV, focus_to=door, t0=0.9, t1=1.6),
                enter=cam.blur_out(dur=0.55), exit=cam.through_in(scr, n, dur=0.6), name='2 rack focus'),
        cam.seg('shelter', 6.2, 9.0, cam.pull(cam.F((-3.2, -7.4, 1.4), PAPER, 32, 2.8), SHELTER, t0=0.0, t1=1.6),
                enter=cam.through_out(PAPER, (0, 0, 1), dur=0.7), name='3 out of paper + pull'),
        cam.seg('door', 9.0, 11.8, cam.follow(lambda t: V3(insp_at(t)) + cam.V((0, 0, 1.0)), offset=(2.6, -3.4, 0.5), lens=32),
                exit=cam.into_light(LAMP_NEAR, dur=0.6, end_dist=0.3), name='4 follow'),
        cam.seg('street', 11.8, 15.0, cam.crash_zoom(STREET, 75, at=1.4), enter=cam.light_out(LAMP_FAR, dur=0.7, start_dist=0.3), subject=you, name='5 crash zoom'),
    ]

def V3(v): return cam.V((v[0], v[1], v[2]))
SHOTS = [('c1', 0.0, 3.4), ('c2', 3.4, 6.2), ('c3', 6.2, 9.0), ('c4', 9.0, 11.8), ('c5', 11.8, 15.0)]

def pose(scene, *args):
    t = scene.frame_current_final / FPS
    bx = bus_x(t); pose_bus(S['bus'], bx, bx, door=eio(rm(t, T_DOOR, T_DOOR + 0.6)))
    state = 'idle' if t < T_TAP else ('wait' if t < T_OK else 'ok')
    face = math.radians(165) + (math.radians(90) - math.radians(165)) * eio(rm(t, T_STOP - 0.5, T_STOP + 0.2))
    pose_pawn(S['you'], STOP, face, 0.015 * math.sin(t * 2.2)); pose_phone(S['you'], state, t)
    pov = 3.4 <= t < 6.2
    for o_ in S['you']['mesh']: o_.scale = (0.0001, 0.0001, 0.0001) if pov else (1, 1, 1)
    p = insp_at(t); pose_pawn(S['insp'], p, math.radians(-90) if t < T_INSP + 0.6 else math.radians(-40), hop(rm(t, T_INSP, T_INSP + 0.5), 0.3), 0, 1.0 if t > T_INSP - 0.1 else 0.0)
    if CAMS:
        loc, tg, lens, fs, fp, shk = cam.at(CAMS, t)
        aim_camera(S['cam'], loc, tg, lens, fs, fp, t, shake=shk)

if argv and argv[0] == 'check':
    build_scene(False); print(cam.check(CAMS))
else:
    run(build_scene, pose, SHOTS)
