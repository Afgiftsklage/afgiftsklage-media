# pipeline3d/blender/test/cabin_timing.py: one still inside the GLB bus with four people, to time the kit changes of
# 22 Dec 2026 on the PC's GPU (the cloud has no GPU, so seconds per frame and video memory were never measured).
#   cabin=1 (default) the two ceiling strips + glass that lets light through | cabin=0 the old 900 W panel
#   fl=1 a face light on the passenger in front (human.face_light)          | fl=0 (default) none
#   rep=2 writes to a second folder (a repeat run, to see how much two identical runs differ)
#   seats=1 the modelled seats, fabric and worn surfaces (cabin.py) | seats=2 also corner dirt and rounded edges | seats=0 (default) the box seats
#   blender -b --python pipeline3d/blender/test/cabin_timing.py -- still 100 256 1.0 cabin=1 fl=0
# Writes cabin_<cabin>_<fl>/frames/st_1.0.jpg and log_still.json (render seconds under "stills", the look and speed
# settings under "look", and under "checks" the eye and lens numbers of the passenger). Exits 1 if the run failed.
import os, sys, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..')); sys.path.insert(0, os.path.join(HERE, '..', '..', 'humans'))
import kit
from kit import *
for k_, v_ in dict(look=1, glbbus=1, glbstop=1, cabin=1, fl=0, rep=1, seats=0).items(): kit.K.setdefault(k_, v_)
TAG = 'cabin_%d_%d' % (int(kit.K['cabin']), int(kit.K['fl'])) + ('' if kit.K['seats'] < 1 else '_seats%d' % int(kit.K['seats'])) + ('' if kit.K['rep'] <= 1 else '_rep%d' % int(kit.K['rep']))
kit.configure(dur=2.0, workdir=os.path.join(HERE, TAG))
SHOTS = [('s01', 0.0, 2.0)]
OFF = 2.85 - 4.15                       # the GLB bus's front door against the kit bus's (look.GLB_FRONT)
def Bv(x, y, z): return Vector((x + OFF, y, z))
FL = 0.40                               # cabin floor in the bus body's frame
BX = 20.0                               # where the bus stands on the street
SEATS = [('her', 'pax_f', Bv(0.40, 0.47, 0.89), {'sweater': '#3f6f7a', 'pants': '#283040'}),
         ('man', 'pax_m', Bv(-0.42, 0.86, 0.89), {'shirt': '#5a6e7a'}),
         ('com', 'com_f', Bv(-1.22, 0.47, 0.89), {'suit': '#a8814f'})]

def build_scene(mblur=True):
    import human
    build_base(mblur)
    S['bus'] = build_bus('Bus')
    for nm, ch, at, tints in SEATS:
        S[nm] = human.build(nm, ch, 'real', tints=tints, parent=S['bus']['body']); human.tune_poles(S[nm])
    S['insp'] = human.build('insp', 'insp_b', 'real', parent=S['bus']['body']); human.dress_inspector(S['insp'], 'bus'); human.tune_poles(S['insp'])

def pose(scene, *args):
    import human
    t = scene.frame_current_final / FPS
    pose_bus(S['bus'], BX, BX, door=0.0)
    for i, (nm, ch, at, tints) in enumerate(SEATS):
        human.sit(S[nm], at, 0.0, t + 1.3 * i, FL, 1.0, hands='lap'); human.look(S[nm], 0.05 * i, 0.15 * (i - 1) - (0.3 if i == 0 else 0.0))
    human.pose(S['insp'], Bv(-2.3, 0.0, FL), 0.0, t, 0.0, arms='still'); human.look(S['insp'], 0.1, 0.2)
    bpy.context.view_layer.update()
    e = human.eye_world(S['her'])
    aim_camera(S['cam'], tuple(e + Vector((1.9, -0.75, 0.04))), tuple(e + Vector((0, 0, -0.10))), 40, 2.8, tuple(e), t, shake=0.0)
    if kit.K['fl'] >= 1:
        bpy.context.view_layer.update(); human.face_light(S['her'], S['cam'])

run(build_scene, pose, SHOTS, None)

# ---- after the render: measure the passenger's eyes and the lens, and fail loudly (kit.run only writes errors to the log)
log_p = os.path.join(HERE, TAG, 'log_still.json'); LOGD = json.load(open(log_p)) if os.path.isfile(log_p) else {'EXC': 'no log written'}
if 'EXC' in LOGD:
    print(LOGD['EXC']); sys.exit(1)
try:
    import checks
    still = os.path.join(HERE, TAG, 'frames', 'st_%s.jpg' % kit.argv[3])
    r = checks.eye_lum(S['her'], S['cam'], still)
    LOGD['checks'] = {'eye_material': checks.eye_material(S['her']), 'eye_seen': r['seen'], 'eye_ok': r['ok'], 'eye_ratio': r['ratio'],
                      'lens': checks.face_lens(S['her'], S['cam']),
                      'lights': sorted((o.name, o.data.type, round(o.data.energy, 1)) for o in bpy.data.objects if o.type == 'LIGHT' and o.data.energy > 0)}
    json.dump(LOGD, open(log_p, 'w'), indent=1)
    print('CABIN_TIMING', TAG, 'render_s', LOGD.get('stills'), 'checks', LOGD['checks']['eye_ratio'], LOGD['checks']['lens'])
except Exception:
    import traceback; traceback.print_exc(); sys.exit(1)
