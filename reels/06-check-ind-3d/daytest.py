# quick look test for Reel 6: the kit street in daylight (the case was at 13:25)
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'pipeline3d', 'blender'))
import kit
from kit import *
kit.configure(dur=4.0, workdir=HERE)

def daylight():
    sc = bpy.context.scene
    w = sc.world; nt = w.node_tree; bg = nt.nodes.get('Background')
    bg.inputs[0].default_value = (0.45, 0.62, 0.9, 1); bg.inputs[1].default_value = 0.55
    for n in nt.nodes:
        if n.type == 'PRINCIPLED_VOLUME': nt.nodes.remove(n)   # an infinite world volume swallows sunlight in EEVEE
    sky = M['sky']; b = sky.node_tree.nodes.get('Principled BSDF')
    b.inputs['Emission Color'].default_value = (0.42, 0.62, 0.95, 1); b.inputs['Emission Strength'].default_value = 1.6
    for o in bpy.data.objects:
        if o.type == 'LIGHT':
            if o.data.type == 'SUN': o.data.energy = 2.6; o.data.color = (1.0, 0.95, 0.86); o.rotation_euler = (math.radians(48), 0, math.radians(-25)); o.data.use_shadow = True; o.data.angle = 0.02; LOG['sunrot'] = tuple(o.matrix_world.to_3x3() @ Vector((0, 0, -1)))
            elif o.name.startswith('lpl'): o.data.energy = 0
            elif o.name.startswith('b_spot'): o.data.energy *= 0.2
    for key in ('road', 'pave', 'kerb'):
        bb = M[key].node_tree.nodes.get('Principled BSDF')
        bb.inputs['Emission Strength'].default_value = 0.0
    M['road'].node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value = (0.05, 0.055, 0.065, 1)
    M['pave'].node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value = (0.18, 0.18, 0.17, 1)
    M['kerb'].node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value = (0.45, 0.44, 0.42, 1)
    for i, m in enumerate(M['bld']):
        bb = m.node_tree.nodes.get('Principled BSDF'); bb.inputs['Emission Strength'].default_value = 0.0
        bb.inputs['Base Color'].default_value = [(0.36, 0.17, 0.11, 1), (0.42, 0.33, 0.22, 1), (0.2, 0.25, 0.32, 1), (0.48, 0.38, 0.26, 1)][i]
    for key in ('winA', 'winB'):
        bb = M[key].node_tree.nodes.get('Principled BSDF'); bb.inputs['Emission Strength'].default_value = 0.0; bb.inputs['Base Color'].default_value = (0.08, 0.12, 0.18, 1)
    for key in ('lamp', 'strip', 'glass', 'door', 'doorglow'):
        bb = M[key].node_tree.nodes.get('Principled BSDF'); bb.inputs['Emission Strength'].default_value *= 0.15
    M['tree'].node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value = (0.08, 0.22, 0.1, 1)
    sc.view_settings.exposure = -0.6; sc.eevee.use_volumetric_shadows = False
    LOG['lights'] = [(o.name, o.data.type, round(o.data.energy, 2)) for o in bpy.data.objects if o.type == 'LIGHT' and o.data.type == 'SUN']
    LOG['vol'] = [n.type for n in nt.nodes]

def build_scene(mblur=True):
    build_base(mblur); daylight()
    S['bus'] = build_bus('Bus'); S['you'] = build_pawn('you', M['you'], scarf=True, phone=True)
def pose(scene, *a):
    t = scene.frame_current_final / FPS
    pose_bus(S['bus'], 0.0, 0.0, door=1.0); pose_pawn(S['you'], STOP, math.radians(150))
    aim_camera(S['cam'], (7.6, -10.6, 3.0), (1.5, -2.6, 1.5), 35, 2.0, (2.85, -4.3, 1.2), t)
run(build_scene, pose, [('s01', 0.0, 4.0)])
