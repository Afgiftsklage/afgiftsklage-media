# long/01-check-ind-da/blender/details.py: two small things that three shots need and no other shot (26 Dec 2026).
# Every other render id returns at once, so its frames stay exactly as they were rendered.
#   tri1.metro (0:24): the kit's metro train is a tube without ends. When it leaves you looked straight into the empty
#                      carriage, so the rear gets a wall, a dark window and two tail lamps.
#   tri7.bus, tri11.bus: the man in the bus door has all-white sneakers that look like bare feet in the warm bus light,
#                      so they are navy with a white sole there.
# DA_DETAILS=0 turns both off (to compare). Nothing here uses the shared random series (kit.py) and nothing that is already in a set moves.
import os
import bpy
from kit import box, cyl, mat, M
import math

REAR = ('tri1.metro',)
SHOES = ('tri7.bus', 'tri11.bus')
NAVY = (0.055, 0.085, 0.17, 1.0)
SOLE_Z = 0.026          # rest height of the shoe mesh up to which it is sole (the lowest point is -0.015)

def rear(T):
    """close the rear end (x = -14 in the train's own frame) of longform/lf.py's metro train"""
    root = T['root']; body = next(o for o in root.children if o.name.startswith('tr_panelHi')).material_slots[0].material
    x, yc = -14.0, -1.6
    new = [box('tr_rear', (0.10, 2.78, 3.02), (x + 0.03, yc, 1.56), body, root, bevel=0.03),
           box('tr_rearwin', (0.02, 1.9, 0.95), (x - 0.025, yc, 1.95), M['black'], root, bevel=0.008),
           box('tr_rearstripe', (0.02, 2.7, 0.07), (x - 0.022, yc, 1.12), M['trainstripe'], root)]
    lamp = mat('da_tail', (0.6, 0.02, 0.015), 0.3, emit=(1.0, 0.05, 0.03), es=2.5)
    for sy in (-1, 1): new.append(cyl('tr_rearlamp', 0.07, 0.03, (x - 0.03, yc + sy * 1.08, 0.82), lamp, root, rot=(0, math.pi / 2, 0)))
    # seen and mirrored, but no part of the light: the carriage is lit exactly as in the frames before it comes into view
    for o in new: o.visible_diffuse = o.visible_shadow = False

def shoes(P):
    """navy uppers on the figure's own shoes; the sole keeps the shoe's white"""
    for o in P['root'].children_recursive:
        if o.type != 'MESH' or '.shoes' not in o.name: continue
        o.data = o.data.copy(); old = o.data.materials[0]; new = old.copy(); new.name = 'da_navyshoe'
        nt = new.node_tree; b = nt.nodes['Principled BSDF']; src = b.inputs['Base Color'].links[0].from_socket
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
        mx.inputs[0].default_value = 1.0; mx.inputs[7].default_value = NAVY
        nt.links.new(src, mx.inputs[6]); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
        o.data.materials.append(new); v = o.data.vertices
        for p in o.data.polygons:
            if max(v[i].co.z for i in p.vertices) > SOLE_Z: p.material_index = 1

def apply(ids, figs, train):
    if os.environ.get('DA_DETAILS') == '0': return
    done = []
    if len(ids) == 1 and ids[0] in REAR and train: rear(train); done.append('rear')
    if len(ids) == 1 and ids[0] in SHOES:
        for P in figs:
            if P['root'].name == 'st_teen': shoes(P); done.append('shoes')
    if done: print('DETAILS on:', ids[0], *done)
