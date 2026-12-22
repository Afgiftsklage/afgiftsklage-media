# three-angle check sheet of one move on pax_f (18 Dec 2026).
#   MOVE=old_wave   the hand-coded wave (wave_card without a card, before Mixamo)
#   MOVE=stand      the plain stance with its idle layer
#   MOVE=mx_wave    any Mixamo clip in motions/ (human.clip)
#   AFK_HUMANS=/tmp/hum/humans.blend OUT=/tmp/sheets ~/bpyenv/bin/python -I clip_sheet.py
# Also writes a 24 fps front-view clip (FRAMES=1) for the old-vs-new video.
import sys, os, math, bpy
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..'))
import human, sheet
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
human.ALIVE = 0.0 if os.environ.get('FAST') else human.ALIVE
MOVE = os.environ.get('MOVE', 'stand'); CHAR = os.environ.get('CHAR', 'pax_f')
OUT = os.environ.get('OUT', '/tmp/sheets'); os.makedirs(OUT, exist_ok=True)
P = human.build('a', CHAR); human.tune_poles(P)
if os.environ.get('PALM'): P['palm_turn'] = {'r': float(os.environ['PALM'])}    # palm turn about the forearm (deg)
ss = lambda x: max(0.0, min(1.0, x)) ** 2 * (3 - 2 * max(0.0, min(1.0, x)))
if MOVE.startswith('mx_'):
    L = human.clip_len(MOVE); T0 = 0.3
    if human.motion(MOVE).get('loop'): L = max(L, 2.4)          # a looping clip: play ~2.4 s of it
    def pose(t):
        k = ss((t - 0.05) / 0.4) * ss((L + T0 + 0.3 - t) / 0.4)
        human.clip(P, Vector((0, 0, 0)), 0.0, t, MOVE, k=k, t0=T0)
        human.look(P, 0.0, 0.0)
    DUR = L + 0.6 + T0
elif MOVE == 'old_wave':
    human.add_card(P, 'r')
    for k_ in ('card', 'card_face'):
        if k_ in P: P[k_].hide_render = True          # the wave alone, no card
    def pose(t):
        human.pose(P, Vector((0, 0, 0)), 0.0, t, 0.0, arms='keep_r')
        human.wave_card(P, t, k=ss(t / 0.5), aim=0.0, side='r')
    DUR = 3.0
else:
    def pose(t): human.pose(P, Vector((0, 0, 0)), 0.0, t, 0.0, arms='still')
    DUR = 6.0
times = [round(DUR * f, 2) for f in (0.1, 0.35, 0.6, 0.85)]
r = sheet.render(P, pose, times, os.path.join(OUT, '%s_%s%s_sheet.png' % (MOVE, CHAR, os.environ.get('TAG', ''))), label='%s on %s' % (MOVE, CHAR), t_end=DUR)
print('SHEET', r)
if os.environ.get('FRAMES'):
    sc = sheet.setup((540, 960)); cam = sc.camera; cam.data.lens = 40
    a = math.radians(float(os.environ.get('YAW', '25')))
    cam.location = Vector((math.cos(a) * 3.0, math.sin(a) * 3.0, 1.0))
    cam.rotation_euler = (Vector((0, 0, 0.95)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    fd = os.path.join(OUT, '%s_%s%s_frames' % (MOVE, CHAR, os.environ.get('TAG', ''))); os.makedirs(fd, exist_ok=True)
    for f in range(int(DUR * 24)):
        pose(f / 24); bpy.context.view_layer.update()
        sc.render.filepath = '%s/f%03d.png' % (fd, f); bpy.ops.render.render(write_still=True)
    print('FRAMES', fd)
