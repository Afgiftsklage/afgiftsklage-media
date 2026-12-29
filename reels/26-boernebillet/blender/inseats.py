# inseats.py: the inside of the bus gets the same modelled seats as the bus seen from outside (busout.py) in place of the
# kit's box seats. Same places, cushions at the old height, so the people who sit there stay as they were.
import bpy, math
import kit, cabin, busout, props
def upgrade(I, floor, rows=((-3.2, 0.82), (-2.3, 0.82), (0.6, 0.82), (1.5, 0.82), (2.4, 0.82), (-3.2, -0.78), (-2.3, -0.78)), pad_top=0.42):
    """I: set_bus_inside()'s dict; floor: height of the floor in the bus's own coordinates"""
    PM = props.materials(); sh = I['shake']; n = 0
    for o in list(sh.children):
        if o.name.split('.')[0] in ('seat', 'seatb'): o.hide_render = True; o.hide_viewport = True; o.location.z -= 100; n += 1
    fab = cabin.fabric('moquette_in', *busout.FABRIC)
    shell = props.mat('seat_shell_in', '#262b31', 0.42, rvar=0.35, rscale=9, bump=0.1, bscale=1400, ao=0.5)
    dz = pad_top - 0.49                                       # cabin.py's cushion ends 0.49 m over its floor
    parts = [cabin.rb('is_base', (0.43, 0.46, 0.035), (0, 0, 0.405 + dz), shell, 0.012),
             cabin.rb('is_pad', (0.40, 0.43, 0.075), (0.005, 0, 0.4525 + dz), fab, 0.03),
             cabin.rb('is_back', (0.04, 0.46, 0.68), (-0.262, 0, 0.77 + dz), shell, 0.016, rot=(0, -0.10, 0)),
             cabin.rb('is_bpad', (0.05, 0.41, 0.50), (-0.228, 0, 0.745 + dz), fab, 0.022, rot=(0, -0.10, 0)),
             kit.cyl('is_leg', 0.024, 0.39 + dz, (-0.03, 0, (0.39 + dz) / 2), PM['steel_dark'], None, verts=16),
             cabin.rb('is_foot', (0.16, 0.11, 0.012), (-0.03, 0, 0.006), PM['steel_dark'], 0.004)]
    bpy.ops.mesh.primitive_torus_add(major_radius=0.06, minor_radius=0.0115, major_segments=28, minor_segments=10)
    hd = bpy.context.object; hd.name = 'is_handle'; kit.smooth(hd); hd.data.materials.append(PM['yellow_pole']); hd.rotation_euler = (0, math.radians(90), 0)
    for i, (x, y) in enumerate(rows):
        e = kit.empty('iseat%d' % i, (x - 0.04, y, floor), sh)
        for p in parts: c = p.copy(); kit.link(c); c.parent = e
        h = hd.copy(); kit.link(h); h.parent = e; h.location = (-0.335, -math.copysign(0.15, y), 1.115 + dz)
    for p in parts + [hd]: p.hide_render = True; p.location.z -= 80
    # the driver's seat: the kit's blue drum showed under the ticket machine in tip; now black like the one seen from outside
    for o in list(sh.children):
        if o.name.split('.')[0] == 'cab_seat':
            x, y, z = o.location; o.hide_render = True; o.hide_viewport = True; o.location.z -= 100; top = z + 0.21
            blk = props.mat('cab_seat_in', '#15181c', 0.6, rvar=0.3, rscale=9, bump=0.1, bscale=1400, ao=0.5)
            for q in (cabin.rb('cs_pad', (0.46, 0.46, 0.10), (x, y, top - 0.05), blk, 0.04),
                      cabin.rb('cs_base', (0.42, 0.42, 0.05), (x, y, top - 0.12), shell, 0.015),
                      kit.cyl('cs_leg', 0.05, top - 0.14 - floor, (x, y, (top - 0.14 + floor) / 2), PM['steel_dark'], None, verts=24),
                      cabin.rb('cs_foot', (0.30, 0.30, 0.02), (x, y, floor + 0.01), PM['steel_dark'], 0.006)): q.parent = sh
            print('INSEATS: the driver sits on a black seat')
    print('INSEATS: %d box parts away, %d seats in' % (n, len(rows)))
