# round trip part 2: play the clip on pax_f, measure against the ground truth, render side by side frames
import sys, math, os, json, bpy
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', '..'))
import human, limits
sys.path.insert(0, os.path.join(HERE, '..'))
import play
from mathutils import Vector, Matrix
bpy.ops.wm.read_factory_settings(use_empty=True)
human.ALIVE = 0.0; human.AUTO_GRASP = False
sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'TEXTURE'
sc.render.resolution_x = 720; sc.render.resolution_y = 1280
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 28
YAW = math.radians(float(os.environ.get('YAW', '0')))
d = Vector((math.cos(YAW), math.sin(YAW), 0)) * 2.6
cam.location = Vector((0, 0, 1.05)) + d; cam.rotation_euler = (Vector((0, 0, 1.0)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
P = human.build('a', 'pax_f'); human.tune_poles(P)
C = play.load(sys.argv[-2]); G = json.load(open(sys.argv[-1]))
out = os.environ.get('OUT', '/tmp/vm/rt/play'); os.makedirs(out, exist_ok=True)
REN = os.environ.get('REN', '1') == '1'
def bodypt(v): return P['root'].matrix_world.inverted() @ v
E = {k: [] for k in ('w', 'e', 'hy', 'hz', 'curl', 'head', 'over')}
for f, g in enumerate(G):
    t = g['t']; fr = play.frame_at(C, t)
    human.pose(P, (0, 0, 0), 0.0, t, 0.0, arms='keep', bend=fr.get('bend', 0.0))
    play.apply(P, fr)
    bpy.context.view_layer.update()
    pb = P['arm'].pose.bones; mw = P['arm'].matrix_world
    for s in 'lr':
        E['w'].append((bodypt(mw @ pb['hand_' + s].head) - Vector(g['wrist_' + s])).length * 100)
        E['e'].append((bodypt(mw @ pb['lowerarm_' + s].head) - Vector(g['elbow_' + s])).length * 100)
        Rh = (P['root'].matrix_world.inverted() @ mw @ pb['hand_' + s].matrix).to_3x3(); Rg = Matrix(g['hand_r3_' + s])
        E['hy'].append(math.degrees(Rh.col[1].angle(Rg.col[1]))); E['hz'].append(math.degrees(Rh.col[2].angle(Rg.col[2])))
        for fi in ('index', 'middle', 'ring', 'pinky'):
            for j in (1, 2, 3):
                E['curl'].append(math.degrees(pb['%s_0%d_%s' % (fi, j, s)].rotation_quaternion.angle) - g['curl_' + s][fi][j - 1])
    E['head'].append(math.degrees(abs(pb['head'].rotation_euler[1] / 0.6 - g['head'][1])))
    E['over'].append(sum(limits.check(P).get('over', 0) for _ in [0]) if hasattr(limits, 'check') else 0)
    if REN:
        sc.render.filepath = '%s/p%03d.png' % (out, f); bpy.ops.render.render(write_still=True)
json.dump(E, open(out + '/E.json', 'w'))
import statistics as st
for k, v in E.items():
    if v: print('RT %-5s mean %6.2f  median %6.2f  max %6.2f' % (k, st.mean(map(abs, v)), st.median(map(abs, v)), max(map(abs, v))))
