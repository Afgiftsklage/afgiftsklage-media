# test scene for pipeline3d/longform/lf.py: station, Reel 16 machine, five travellers, metro boarding, phone close-up
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '../../..'))
sys.path[:0] = [os.path.join(ROOT, 'pipeline3d/blender'), os.path.join(ROOT, 'pipeline3d/longform')]
import bpy
from mathutils import Vector
import kit
kit.configure(14, HERE)
import lf
from kit import M, S, rm, eo, eio, clamp, lerp

MPOS = Vector((-3.4, 5.2, 0)); MFACE = math.pi          # machine front faces -y (towards the track)
COLS = ['gYou', 'gLav', 'gCoral', 'gCream', 'gYel']
P = []
def screens():
    def app(img, d, F):
        d.rounded_rectangle((0, 0, 639, 1299), 60, fill=(10, 18, 26, 255))
        d.rectangle((0, 0, 639, 160), fill=(31, 181, 164, 255)); d.text((40, 60), 'Check in', font=F(64, 850), fill=(4, 22, 27, 255))
        d.rounded_rectangle((60, 520, 580, 700), 90, fill=(246, 196, 25, 255)); d.text((320, 610), 'CHECK IN', font=F(70, 900), fill=(17, 22, 27, 255), anchor='mm')
    return {'app': lf.png('scr_app', 640, 1300, app)}

def build(mblur):
    lf.base16x9(mblur)
    lf.build_station()
    lf.build_machine(MPOS, MFACE)
    for i, c in enumerate(COLS):
        P.append(kit.build_pawn('p%d' % i, M[c], scarf=(i == 0)))
    lf.build_hand_phone(screens())

def mw(local):  # machine local -> world
    r = lf.MC['root']; return r.matrix_world @ Vector(local)

QUEUE = [(-2.75, 4.2), (-1.9, 3.6), (-2.4, 3.05), (-1.5, 2.6), (-2.9, 2.5)]
STAG = [0, 0.5, 0.25, 0.85, 1.1]
def pose(scene, *a):
    t = scene.frame_current / kit.FPS
    bpy.context.view_layer.update()
    printed = [clamp((t - (0.6 + i * 0.55)) / 0.9) for i in range(5)]
    take = clamp((t - 4.4) / 0.6)
    lf.pose_machine(t, printed, taken=[take], light_k=rm(t, 0.4, 0.8) * (1 - rm(t, 4.0, 4.6)), printing=0.6 < t < 3.6,
                    take_to=(0.05, 0.85, 1.05))
    lf.pose_train(0.0, rm(t, 6.0, 6.8))
    for i, p in enumerate(P):
        q = QUEUE[i]
        if t < 7.0:
            face = math.pi / 2 if i == 0 else math.atan2(MPOS.y - q[1], MPOS.x - q[0])
            idle = math.sin(t * 1.6 + i) * 0.015
            kit.pose_pawn(p['root'] if False else p, Vector((q[0], q[1], 0)), face=face, bob=max(0, idle), tilt=0.02 * math.sin(t + i))
        else:
            w = lf.walk(t, 7.0 + STAG[i], lf.metro_in(q, 0.0, inside=(0.6 - i * 0.55, -1.5 + (i % 2) * 0.5)), speed=1.35, face1=math.pi / 2)
            lf.pose_walker(p, w)
    cam = S['cam']
    if t < 4.0:   # wide: five at the machine, train beyond
        kit.aim_camera(cam, (-4.7 + t * 0.06, 1.5 + t * 0.08, 1.5), (-3.1, 4.8, 1.2), 30, 2.4, (-3.0, 4.5, 1.1), t, 0.5)
    elif t < 7.0: # tray close-up
        tr = mw((0, 0.45, 0.78)); k = eo(rm(t, 4.0, 7.0))
        kit.aim_camera(cam, tr + Vector((-0.5 + k * 0.08, -0.7 + k * 0.1, 0.38)), tr, 45, 2.0, tr, t, 0.3)
        lf.pose_close_phone(Vector((0, 0, -50)), 0, 0, t)
    elif t >= 12.5:   # phone close-up, over her shoulder, phone faces her eyes
        who = Vector((3.0, 3.2, 0)); kit.pose_pawn(P[0], who, face=math.pi / 2 + 0.3)
        eye, tg, ph = lf.pose_close_phone(who, math.pi / 2 + 0.3, rm(t, 12.5, 13.0), t, 'app')
        kit.aim_camera(cam, eye, tg, 42, 2.2, ph, t, 0.2)
    else:         # boarding, from the platform end
        lf.pose_close_phone(Vector((0, 0, -50)), 0, 0, t)
        kit.aim_camera(cam, (5.5, 3.0, 1.7), (-0.5, 0.6, 1.0), 32, 4.0, (0.0, 0.5, 1.0), t, 0.5)

SHOTS = [('s01', 0, 4), ('s02', 4, 7), ('s03', 7, 14)]
kit.run(build, pose, SHOTS)
