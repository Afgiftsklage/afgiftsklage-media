# pipeline3d/looktest/before.py: the "before" half of the asset look test (6 Dec 2026).
# The same bus-stop shot built from our own kit exactly as the shipped 3D Reels use it (kit.py, EEVEE).
#   ~/bpyenv/bin/python pipeline3d/looktest/before.py -- A|B <res%> <samples> <out.jpg>
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'blender'))
a = sys.argv[sys.argv.index('--') + 1:]
cam_id, res, samples, out = a[0], int(a[1]), int(a[2]), a[3]
sys.argv = sys.argv[:sys.argv.index('--') + 1] + ['still', str(res), str(samples), '0']
import kit
from kit import *
import bpy
from mathutils import Vector
kit.configure(dur=1.0, workdir='/tmp')
from shots_common import CAMS
cam = build_base(mblur=False)
bus = build_bus('Bus'); you = build_pawn('you', M['you'], scarf=True, phone=True); pD = build_pawn('pD', M['pD'])
pose_bus(bus, 0.0, 0.0, door=1.0)
L = Vector((0, -1.75, 0))   # kit's bus lane is at y = -1.75; the look-test layout has it at y = 0
pose_pawn(you, Vector(STOP), math.radians(150)); pose_phone(you, 'idle', 0)
pose_pawn(pD, Vector((4.05, -3.85, 0.15)), math.radians(110))
c = CAMS[cam_id]
loc = Vector(c['loc']) + L; tg = Vector(c['target']) + L; fo = Vector(c['focus']) + L
cam.location = loc; cam.rotation_euler = (tg - loc).to_track_quat('-Z', 'Y').to_euler()
cam.data.lens = c['lens']; cam.data.dof.aperture_fstop = c['fstop']; cam.data.dof.focus_distance = (fo - loc).length
sc = bpy.context.scene
sc.render.resolution_percentage = res; sc.eevee.taa_render_samples = samples
setup_glare()
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 92
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
