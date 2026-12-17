# round-trip test, part 1: render pax_f (workbench) taking out a phone, phone to the ear, showing + waving a card;
# writes frames/f###.png + gt.json (wrists, elbows, hand rotation, finger curls, bend, head). YAW=45 films from 45 deg.
# AFK_HUMANS=... python -I render_gt.py ; ffmpeg -framerate 24 -i frames/f%03d.png rt.mp4 ; extract.py ; clip.py ; play_rt.py
import sys, math, os, json, bpy
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', '..'))
import human, limits
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
human.ALIVE = 0.0; human.AUTO_GRASP = False
sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'TEXTURE'
sc.render.resolution_x = 720; sc.render.resolution_y = 1280
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 28
YAW = math.radians(float(os.environ.get('YAW', '0')))      # camera angle round the figure (0 = straight in front)
d = Vector((math.cos(YAW), math.sin(YAW), 0)) * 2.6
cam.location = Vector((0, 0, 1.05)) + d; cam.rotation_euler = (Vector((0, 0, 1.0)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
P = human.build('a', 'pax_f'); human.tune_poles(P)
N = int(os.environ.get('NF', '96')); gt = []
out = os.environ.get('OUT', '/tmp/vm/rt/frames')
os.makedirs(out, exist_ok=True)
def bodypt(v):  # world -> figure space (root frame)
    return P['root'].matrix_world.inverted() @ v
human.add_phone(P, 'r'); human.add_card(P, 'l')
for f in range(N):
    t = f / 24
    bend = 0.08 * math.sin(2 * math.pi * f / N); human.pose(P, (0, 0, 0), 0.0, t, 0.0, arms='keep', bend=bend)
    ss = lambda x: max(0.0, min(1.0, x)) ** 2 * (3 - 2 * max(0.0, min(1.0, x)))
    if f < 36: human.hold_phone(P, lift=ss(f / 30), side='r')
    elif f < 66: human.hold_phone(P, lift=1.0, side='r'); human.phone_ear(P, ss((f - 36) / 22), 'r')
    else: human.hold_phone(P, lift=1.0 - ss((f - 66) / 26), side='r')
    if f < 40: human.hold_card(P, lift=ss(f / 34), aim=math.radians(60), side='l')
    else: human.wave_card(P, t, k=1.0, aim=0.0, side='l')
    hp, hy = P['arm'].pose.bones['head'].rotation_euler[0] / 0.6, P['arm'].pose.bones['head'].rotation_euler[1] / 0.6
    bpy.context.view_layer.update()
    pb = P['arm'].pose.bones; mw = P['arm'].matrix_world
    g = {'t': t, 'bend': bend, 'head': [hp, hy]}
    for s_ in 'lr':
        g['wrist_' + s_] = list(bodypt(mw @ pb['hand_' + s_].head)); g['elbow_' + s_] = list(bodypt(mw @ pb['lowerarm_' + s_].head))
        g['hand_r3_' + s_] = [list(r) for r in (P['root'].matrix_world.inverted() @ mw @ pb['hand_' + s_].matrix).to_3x3()]
        g['shoulder_' + s_] = list(bodypt(mw @ pb['upperarm_' + s_].head))
        g['curl_' + s_] = {fi: [round(math.degrees(pb['%s_0%d_%s' % (fi, j, s_)].rotation_quaternion.angle), 1) for j in (1, 2, 3)] for fi in ('index', 'middle', 'ring', 'pinky')}
    gt.append(g)
    sc.render.filepath = '%s/f%03d.png' % (out, f); bpy.ops.render.render(write_still=True)
json.dump(gt, open(out + '/gt.json', 'w'))
print('GT done', N)
