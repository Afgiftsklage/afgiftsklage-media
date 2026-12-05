# Hero object for the concept front page: our generic yellow kontrolafgift slip, lit like a product shot.
# Usage: blender -b -P slip_scene.py -- <out.png> <samples> <width> <height> [rotZdeg] [tiltXdeg] [gpu]
# Cloud preview: 48 samples on the CPU. PC final (RTX 3060 Ti): 512 samples, 2800 x 3600, add the word gpu at the end.
# Writes <out.png> and <out.png>.log.json (device, samples, size, seconds). Needs slip_tex.png next to this script.
import bpy, bmesh, math, os, sys
D = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
USE_GPU = 'gpu' in argv or bool(os.environ.get('GPU'))
argv = [a for a in argv if a != 'gpu']
import json, time
OUT = argv[0] if argv else os.path.join(D, 'slip.png')
SAMPLES = int(argv[1]) if len(argv) > 1 else 48
RW = int(argv[2]) if len(argv) > 2 else 1400
RH = int(argv[3]) if len(argv) > 3 else 1800
ROTZ = float(argv[4]) if len(argv) > 4 else -9.0
TILT = float(argv[5]) if len(argv) > 5 else 18.0

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ---------- the slip: 80 x 140 mm paper, gently curled, 0.25 mm thick ----------
SW, SH = 0.080, 0.140
bpy.ops.mesh.primitive_grid_add(x_subdivisions=48, y_subdivisions=84, size=1)
slip = bpy.context.object; slip.name = 'Slip'
slip.scale = (SW, SH, 1); bpy.ops.object.transform_apply(scale=True)
for v in slip.data.vertices:
    x, y = v.co.x / SW, v.co.y / SH                      # -0.5 .. 0.5
    z = 0.006 * (x * 2) ** 2                              # soft cylindrical curl across the width
    z += 0.009 * max(0.0, -y - 0.15) ** 2 * 6             # bottom end lifts a little, like a slip that has been in a pocket
    z += 0.004 * max(0.0, y - 0.3) * (x + 0.5)            # slight twist at the top corner
    v.co.z = z
bpy.ops.object.shade_smooth()
sol = slip.modifiers.new('thick', 'SOLIDIFY'); sol.thickness = 0.00025; sol.offset = 0

mat = bpy.data.materials.new('Paper'); mat.use_nodes = True
nt = mat.node_tree; bsdf = nt.nodes['Principled BSDF']
tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = bpy.data.images.load(os.path.join(D, 'slip_tex.png'))
tex.interpolation = 'Cubic'
nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
nt.links.new(tex.outputs['Alpha'], bsdf.inputs['Alpha'])
bsdf.inputs['Roughness'].default_value = 0.62
bsdf.inputs['Specular IOR Level'].default_value = 0.35
bsdf.inputs['Sheen Weight'].default_value = 0.25
bsdf.inputs['Subsurface Weight'].default_value = 0.04
# paper tooth: fine noise bump
noise = nt.nodes.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value = 900; noise.inputs['Detail'].default_value = 6
bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.08; bump.inputs['Distance'].default_value = 0.0002
nt.links.new(noise.outputs['Fac'], bump.inputs['Height']); nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
slip.data.materials.append(mat)
# UVs from the grid already map 0..1 across the face
slip.rotation_euler = (math.radians(TILT), math.radians(-6), math.radians(ROTZ))

# ---------- camera: long lens, product framing ----------
cam_d = bpy.data.cameras.new('Cam'); cam_d.lens = 105
cam_d.dof.use_dof = True; cam_d.dof.aperture_fstop = 9; cam_d.dof.focus_distance = 0.54
cam = bpy.data.objects.new('Cam', cam_d); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (0.0, -0.37, 0.40); cam.rotation_euler = (math.radians(42.5), 0, 0)

# ---------- light: one big soft key from the top right (same direction as the site's light), rim, faint fill ----------
def area(name, loc, rot, size, power, color=(1, 1, 1)):
    l = bpy.data.lights.new(name, 'AREA'); l.size = size; l.energy = power; l.color = color
    o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = rot
    return o
area('Key', (0.55, -0.05, 0.45), (math.radians(10), math.radians(52), math.radians(15)), 0.5, 7)
area('Rim', (-0.35, 0.45, 0.25), (math.radians(-65), math.radians(-30), 0), 0.25, 7, (0.75, 0.85, 1.0))
area('Fill', (-0.5, -0.5, 0.2), (math.radians(70), math.radians(-40), 0), 0.8, 1.2, (0.8, 0.88, 1.0))

world = bpy.data.worlds.new('W'); sc.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.012, 0.022, 0.04, 1)   # the navy band, for reflections
world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.6

# ---------- render ----------
sc.render.engine = 'CYCLES'
sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
DEVICE = 'CPU'
if USE_GPU:
    prefs = bpy.context.preferences.addons['cycles'].preferences
    for kind in ('OPTIX', 'CUDA'):                     # OptiX first (RTX), CUDA if OptiX isn't there
        try:
            prefs.compute_device_type = kind; prefs.get_devices()
            gpus = [dv for dv in prefs.devices if dv.type == kind]
        except Exception:
            gpus = []
        if gpus:
            for dv in prefs.devices: dv.use = dv.type == kind
            sc.cycles.device = 'GPU'; DEVICE = kind + ': ' + ', '.join(dv.name for dv in gpus); break
    if DEVICE == 'CPU': print('WARNING: no GPU found, rendering on the CPU')
sc.render.film_transparent = True
sc.render.resolution_x, sc.render.resolution_y = RW, RH
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'Medium High Contrast'
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
sc.render.filepath = OUT
import datetime
def _iso(ts=None): return datetime.datetime.fromtimestamp(ts or time.time()).astimezone().isoformat(timespec='seconds')
def status(stage, done, note):
    # Mads's PC queue progress bar (current.json, UTF-8); only when RENDER_STATUS_FILE is set; never fails the render
    f = os.environ.get('RENDER_STATUS_FILE')
    if not f: return
    try:
        os.makedirs(os.path.dirname(f), exist_ok=True)
        with open(f + '.tmp', 'w', encoding='utf-8') as fh:
            json.dump(dict(job='Website slip hero', stage=stage, frames_done=done, frames_total=1, started=_iso(t0), updated=_iso(), eta=None, note=note), fh, indent=1)
        os.replace(f + '.tmp', f)
    except Exception as e: print('status file not written:', e)
t0 = time.time()
status('Final frames', 0, '1 frame, %d samples, %s' % (SAMPLES, DEVICE))
bpy.ops.render.render(write_still=True)
info = dict(out=OUT, device=DEVICE, samples=SAMPLES, size=[RW, RH], seconds=round(time.time() - t0, 1), blender=bpy.app.version_string)
json.dump(info, open(OUT + '.log.json', 'w'), indent=1)
print('wrote', OUT, info)
status('Done', 1, 'rendered in %.0f s on %s' % (info['seconds'], DEVICE))
