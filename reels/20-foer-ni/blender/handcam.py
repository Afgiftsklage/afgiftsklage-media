# close-up stills of her card hand from three angles (her view, the side, behind), seated pose
import sys, os, math
sys.argv = [sys.argv[0], '--', 'cams']
D = '/home/user/afgiftsklage-media/reels/20-foer-ni/blender'
sys.path.insert(0, D); os.chdir(D)
import shots
from shots import *
sc = bpy.context.scene
T = 8.4
sc.frame_set(int(round(T * FPS))); shots.pose(sc); bpy.context.view_layer.update()
P = S['in_you']; ph = P['ph']
ph.parent = None; ph.matrix_world = Matrix.Translation((0, 0, 60)); bpy.context.view_layer.update(); mw = ph.matrix_world
sun = light('hc_sun', 'SUN', (0, 0, 70), 3, (1, 0.97, 0.92)); sun.rotation_euler = (math.radians(40), 0, math.radians(-120))
c = mw @ Vector((0, CG_Y - 0.02, CZ - CH / 2 - 0.01))
views = {'front': Vector((-0.45, -0.06, 0.08)), 'side': Vector((-0.12, -0.45, 0.03)), 'back': Vector((0.45, -0.06, 0.05)), 'below': Vector((-0.25, -0.2, -0.3))}
cd = bpy.data.cameras.new('hc'); cd.lens = 50; cd.dof.use_dof = False; co = bpy.data.objects.new('hc', cd); sc.collection.objects.link(co); sc.camera = co
sc.render.resolution_x, sc.render.resolution_y = 900, 900; sc.render.resolution_percentage = 50; sc.cycles.samples = 24
sc.render.image_settings.file_format = 'JPEG'
for k, off in views.items():
    loc = mw @ (Vector((0, CG_Y - 0.02, CZ - CH / 2 - 0.01)) + off)
    co.location = loc; co.rotation_euler = (c - loc).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = '/tmp/humtest/hand_%s.jpg' % k; bpy.ops.render.render(write_still=True); print('SAVED', k)
