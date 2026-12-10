# feasibility: real people (old_f, insp_b) in Reel 20's scene at the stop, standing; one still from the tip camera
import sys, os, math
sys.argv = [sys.argv[0], '--', 'cams'] + sys.argv[1:]
D = '/home/user/afgiftsklage-media/reels/20-foer-ni/blender'
sys.path.insert(0, D); sys.path.insert(0, '/home/user/afgiftsklage-media/pipeline3d/humans')
os.chdir(D)
import shots
from shots import *
import human
sc = bpy.context.scene
T = float(os.environ.get('HT', '33.0'))
her = human.build('hu_her', 'old_f', 'real', tints={'suit': '#8a5aa0'})
human.tune_poles(her); human.add_phone(her)
ins = human.build('hu_insp', 'insp_b', 'real'); human.tune_poles(ins); human.dress_inspector(ins, 'bus')
sc.frame_set(int(round(T * FPS))); shots.pose(sc)
# move the pawns away, put the people where they stand
for P in (S['st_you'], S['st_insp']): P['root'].location = (0, 0, -100)
human.pose(her, STOP, math.radians(90), T, walk_k=0.0); human.hold_phone(her, lift=0.4)
human.pose(ins, STOP + Vector((1.1, 0.5, 0)), math.radians(180), T, walk_k=0.0)
bpy.context.view_layer.update()
for nm, P in (('her', her), ('insp', ins)):
    zs = [ (o.matrix_world @ Vector(c)).z for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('hu_' + nm[:3]) for c in o.bound_box]
    print('HEIGHT', nm, round(max(zs) - min(zs), 3) if zs else None)
loc, tgt, lens, fs, foc, shk = CAM.at(S['cams'], T)
cd = bpy.data.cameras.new('htc'); cd.lens = lens; co = bpy.data.objects.new('htc', cd); sc.collection.objects.link(co)
co.location = loc; d = Vector(tgt) - Vector(loc); co.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
sc.camera = co
sc.render.resolution_percentage = 40; sc.cycles.samples = 24
sc.render.filepath = '/tmp/humtest/stop_%.1f.jpg' % T; sc.render.image_settings.file_format = 'JPEG'
bpy.ops.render.render(write_still=True); print('SAVED', sc.render.filepath)
