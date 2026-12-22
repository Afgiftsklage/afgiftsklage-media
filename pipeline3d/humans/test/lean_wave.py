# a girl leaning out of an open train door, left hand on the frame, waving with the right (Mixamo clip on one arm):
#   AFK_HUMANS=... CLIP=mx_wave_b OUT=/tmp/sheets ~/bpyenv/bin/python -I lean_wave.py   (FRAMES=1 for a clip)
import sys, os, math, bpy
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..'))
import human, sheet
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
CLIP = os.environ.get('CLIP', 'mx_wave_b'); CHAR = os.environ.get('CHAR', 'pax_f'); OUT = os.environ.get('OUT', '/tmp/sheets')
P = human.build('a', CHAR); human.tune_poles(P)
bpy.ops.mesh.primitive_cube_add(size=1, location=(0.05, 0.42, 1.1)); post = bpy.context.active_object
post.scale = (0.08, 0.06, 2.2); post.name = 'door_post'          # the door frame post at her left
ss = lambda x: max(0.0, min(1.0, x)) ** 2 * (3 - 2 * max(0.0, min(1.0, x)))
L = human.clip_len(CLIP); T0 = 0.8
UP, LIFT, OUTW = (float(os.environ.get(k, d)) for k, d in (('UPRIGHT', '0.6'), ('LIFT', '25'), ('OUTW', '20')))   # train-door wave: hand up by her head, clear of her face
if human.motion(CLIP).get('loop'): L = max(L, 2.4)
def pose(t):
    human.lean_out(P, Vector((0, 0, 0)), 0.0, t, ss(t / 0.7), Vector((0.05, 0.39, 1.38)), Vector((0, -1, 0)), side='l', yaw=0.35, lean=0.4)
    human.clip_arm(P, t, CLIP, 'r', k=ss((t - T0 + 0.25) / 0.45) * ss((T0 + L + 0.2 - t) / 0.45), t0=T0, upright=UP, lift=LIFT, out=OUTW)
DUR = T0 + L + 0.8
times = [round(DUR * f, 2) for f in (0.15, 0.4, 0.6, 0.8)]
r = sheet.render(P, pose, times, os.path.join(OUT, 'lean_%s_%s_sheet.png' % (CLIP, CHAR)), label='lean out + %s' % CLIP, t_end=DUR)
print('SHEET', r)
if os.environ.get('FRAMES'):
    sc = sheet.setup((540, 960)); cam = sc.camera; cam.data.lens = 40
    a = math.radians(float(os.environ.get('YAW', '-30')))
    cam.location = Vector((math.cos(a) * 3.2, math.sin(a) * 3.2, 1.3))
    cam.rotation_euler = (Vector((0.2, 0, 1.15)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    fd = os.path.join(OUT, 'lean_%s_frames' % CLIP); os.makedirs(fd, exist_ok=True)
    for f in range(int(DUR * 24)):
        pose(f / 24); bpy.context.view_layer.update()
        sc.render.filepath = '%s/f%03d.png' % (fd, f); bpy.ops.render.render(write_still=True)
    print('FRAMES', fd)
