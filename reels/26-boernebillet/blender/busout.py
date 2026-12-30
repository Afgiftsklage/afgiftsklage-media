# busout.py: the bus seen from outside (board, send) in the same detail as the bus seen from inside (Mads, 29 Dec 2026:
# "The yellow bus is not consistent in the level of detail").
# Until then the two street shots had the kit's box bus with an empty lined room behind the door. Now they have the shared
# GLB bus with its real cabin, dressed by busx.py (outside) and cabin.py (seats); both files are copies from media main
# f22f392, kept in this folder so the pinned kit 84ec324, and with it every other shot, stays exactly as it was.
# Inside sit the same people as in the bus shots, the driver has the same wheel grip, and the same ticket machine stands
# by the cab. Coordinates: the GLB's chassis (front = +x, doors on -y, z = 0 the road).
import math, bpy
import kit
from mathutils import Vector
from kit import srgb
FABRIC = (srgb('#2b5fa6'), srgb('#6a93c9'), srgb('#1b3b6b'))      # the seats' blue in the bus shots, with quiet flecks
FLOOR = 0.412                      # the tread plate on the 0.40 m floor, and room for a rolling sole
OFF = 2.85 - 4.15                  # the GLB's front door stands where the kit bus had its front door
def W(B, x, y, z): return Vector((B['root'].location.x + OFF + x, kit.LANE_Y + y, z))
DRV = (4.12, 0.72, 0.40 + 0.595)
WHEEL = (4.46, 0.74, 0.40 + 0.93)      # 7 cm higher over the floor than inside: he sits higher here, and the rim must clear his legs
MACH = (4.30, 0.24, 0.40 + 1.07)
SEATS = (('pax_f2', 1.25, -0.52), ('old_f', -1.95, -0.52), ('pax_m2', -0.35, 0.52))

def build(name, S, M, K):
    """K: shots.py's own helpers (fig_h, box, cyl, empty, img_plane, waist)"""
    import cabin, busx
    old = kit.K.get('glbbus', 0); kit.K['glbbus'] = 1
    B = kit.build_bus(name); kit.K['glbbus'] = old
    cabin.fabric_colours = FABRIC
    for m_ in bpy.data.materials:                                                  # the dark blue-grey floor of the bus shots
        if m_.name.split('.')[0] == 'floor_pbr': m_.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value = (0.05, 0.06, 0.08, 1)
    B['cabin'] = cabin.upgrade(B)
    busx.upgrade(B, body='#f2b90f')                                                # the yellow of the kit bus
    B['parts']['driver'].hide_render = True; B['parts']['driver'].hide_viewport = True
    g = B['parts']['interior'].parent
    # leg room for the driver: the dash is one solid block from the knees to the front; its near side goes 42 cm forward
    I = B['parts']['interior']; bpy.context.view_layer.update(); m = g.matrix_world.inverted() @ I.matrix_world; mi = m.inverted()
    n = 0
    for v in I.data.vertices:
        c = m @ v.co
        if 4.46 < c.x < 4.58 and 0.05 < c.y < 1.19 and 0.39 < c.z < 1.03: c.x += 0.42; v.co = mi @ c; n += 1
    print('BUSOUT dash vertices moved', n)
    P = {'drv': K['fig_h']('odrv', 'driver', {'shirt': '#1f2b3d'}), 'pax': []}
    # the cabin light sits right over him and made his black hair shine grey, unlike in the driver shot: a duller copy
    for o in P['drv']['col'].objects:
        for sl in getattr(o, 'material_slots', ()):
            if 'short04' in o.name and sl.material:
                sl.material = sl.material.copy(); b = next((q for q in sl.material.node_tree.nodes if q.type == 'BSDF_PRINCIPLED'), None)
                b.inputs['Specular IOR Level'].default_value = 0.12; b.inputs['Roughness'].default_value = 0.8; b.inputs['Anisotropic'].default_value = 0.0
                print('BUSOUT hair', o.name, [round(v, 3) for v in b.inputs['Base Color'].default_value], b.inputs['Base Color'].is_linked)
    for ch, x, y in SEATS:
        f = K['fig_h']('osit_' + ch, ch); P['pax'].append((f, x, y))
        if ch == 'pax_f2': K['waist'].tuck_in(f)
    # the wheel in his hands, the same one as inside (shots.py, drv_wheel); without it he steered thin air
    dk = kit.M['dark']; wp = Vector(WHEEL) + Vector((0.03, 0, -0.02))
    bpy.ops.mesh.primitive_torus_add(major_radius=0.15, minor_radius=0.014, major_segments=40, minor_segments=10)
    wh = bpy.context.object; wh.name = 'odrv_wheel'; kit.smooth(wh); wh.data.materials.append(dk); wh.parent = g
    wh.location = wp; wh.rotation_euler = (0, math.radians(-58), 0)
    K['cyl']('odrv_column', 0.03, 0.4, wp + Vector((0.16, 0, -0.2)), dk, g, rot=(0, math.radians(32), 0))
    print('BUSOUT steering wheel in')
    # the driver's ticket machine, as in the driver shot, but its screen is still dark: "1 BARN" shows first in the close-up
    mr = K['empty']('omach', MACH, g)
    import props as RP; PM = RP.materials()
    K['box']('omach_body', (0.26, 0.24, 0.22), (0, 0, 0), PM['coat_graphite'], mr, bevel=0.025)
    K['box']('omach_tray', (0.2, 0.1, 0.02), (0, -0.07, 0.12), PM['steel'], mr, bevel=0.006)
    pl = MACH[2] - 0.11 - 0.40
    K['cyl']('omach_post', 0.025, pl, (0, 0.05, -0.11 - pl / 2), PM['steel'], mr)
    K['box']('omach_slot', (0.15, 0.012, 0.012), (0, -0.121, -0.072), PM['slot'], mr)
    K['box']('omach_scr', (0.16, 0.003, 0.087), (0, -0.1205, 0.035), PM['slot'], mr)
    B['people'] = P
    return B

def pose(B, t, human, wheel_hands, x, wheel, pitch=0.0, door=0.0, look_yaw=0.0):
    import busx, cabin
    kit.pose_bus(B, x, wheel, pitch=pitch, door=door)
    busx.pose(B, door, None)
    bpy.context.view_layer.update()
    P = B['people']; D = P['drv']
    human.sit(D, W(B, *DRV), 0.0, t, 0.408, hands='keep')
    wheel_hands(D, W(B, *WHEEL)); human.look(D, math.radians(4), look_yaw)
    for f, sx, sy in P['pax']:
        up = cabin.lift_at(sx)
        human.sit(f, W(B, sx, sy, 0.40 + up + 0.52), 0.0, t, 0.408 + up)
