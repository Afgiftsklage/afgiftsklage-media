# bus.py: a generic low-floor city bus, plain yellow (no logo, no livery details of any company).
#   ~/bpyenv/bin/python pipeline3d/assets/build/bus.py          -> pipeline3d/assets/public/kit/bus.glb
# 10.4 m long, 2.55 m wide, 3.0 m high. Front = +X, doors on -Y (three.js: +Z).
# Nodes: body, interior, glass, driver, door_front_a/b, door_mid_a/b (+ *_glass), wheel_fl/fr/rl/rr,
#        sign_front, sign_side, sign_rear (UV 0..1 for a canvas texture), shadow, mount_reader, mount_driver.
#        Everything except the wheels and the shadow sits under 'chassis'.
# Materials to change in code: paint (body colour), light_head, light_tail, light_ind, light_cabin, sign.
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from akit import *

L, W = 10.4, 2.55
Z0, Z1 = 0.30, 3.02              # underside and roof of the body
XF, XR = L / 2, -L / 2
YD = -W / 2                      # the door side
FLOOR = 0.40
AX_F, AX_R = 2.72, -3.15         # axles
WR = 0.48                        # wheel radius
DOORS = {'front': (4.15, 1.20), 'mid': (0.10, 1.36)}     # centre x, opening width
DZ0, DZ1 = FLOOR, 2.46           # door opening bottom and top
BAND0, BAND1 = 1.16, 2.50        # the dark window band


def rounded_shell(name, size, center, m, r_vert, r_top, r_bot, seg=6):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts: v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    es = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > 1e-6]
    bmesh.ops.bevel(bm, geom=es, offset=r_vert, segments=seg, affect='EDGES', profile=0.5)
    zt, zb = size[2] / 2, -size[2] / 2
    for z, r, sg in ((zt, r_top, 4), (zb, r_bot, 2)):
        if r <= 0: continue
        es = [e for e in bm.edges if abs(e.verts[0].co.z - z) < 1e-6 and abs(e.verts[1].co.z - z) < 1e-6]
        bmesh.ops.bevel(bm, geom=es, offset=r, segments=sg, affect='EDGES', profile=0.5)
    bmesh.ops.translate(bm, verts=bm.verts, vec=center)
    return obj_from_bm(name, bm, m)


def build():
    reset()
    paint_m = mat('paint', '#f4bf12', rough=0.34)
    band = mat('band', '#0c0f12', rough=0.22)
    dark = mat('trim_dark', '#22272b', rough=0.6)
    black = mat('trim_black', '#0e1113', rough=0.45)
    rubber = mat('rubber', '#0a0b0c', rough=0.8)
    interior_m = mat('interior', '#b9b6ad', rough=0.75)
    floor_m = mat('floor', '#3a4248', rough=0.8)
    seat_m = mat('seat', '#256f78', rough=0.85)
    seat2_m = mat('seat_shell', '#2b3338', rough=0.6)
    pole_m = mat('pole', '#e9b21c', rough=0.4)
    tyre_m = mat('tyre', '#121315', rough=0.9)
    rim_m = mat('rim', '#aeb4b8', rough=0.38, metal=0.75)
    unit_m = mat('roof_unit', '#d8d9d4', rough=0.55)
    plate_m = mat('plate', '#e9e6dc', rough=0.5)
    head_m = mat('light_head', '#fff6e0', rough=0.2, emit='#fff1d0', es=3.0)
    tail_m = mat('light_tail', '#c21d1d', rough=0.3, emit='#ff2a1a', es=1.6)
    ind_m = mat('light_ind', '#f08a10', rough=0.3)
    cabin_m = mat('light_cabin', '#fff3da', rough=0.4, emit='#fff0d2', es=1.2)
    glass_m = mat('glass', '#10181c', rough=0.06, alpha=0.42, bake=False)
    sign_m = mat('sign', '#050607', rough=0.3, bake=False)
    glass_m.use_backface_culling = False

    # ---------------- body shell: paint regions, hollow, openings
    zc = (Z0 + Z1) / 2
    shell = rounded_shell('body', (L, W, Z1 - Z0), Vector((0, 0, zc)), paint_m, 0.30, 0.18, 0.05)
    for z in (0.62, BAND0, BAND1): bisect(shell, (0, 0, z), (0, 0, 1))
    paint(shell, dark, lambda c, n: c.z < 0.62 and abs(n.z) < 0.9)
    paint(shell, dark, lambda c, n: n.z < -0.9)
    paint(shell, band, lambda c, n: BAND0 < c.z < BAND1)

    cav = rounded_shell('_cav', (L - 0.16, W - 0.16, 2.94 - FLOOR), Vector((0, 0, (2.94 + FLOOR) / 2)), None, 0.22, 0.10, 0.0)
    boolean(shell, cav, cut_mat=interior_m)
    paint(shell, floor_m, lambda c, n: n.z > 0.9 and abs(c.z - FLOOR) < 0.01)

    # wheel housings: solid lumps inside, then the arches are cut into them from outside
    for xa in (AX_F, AX_R):
        for sy in (-1, 1):
            lump = box('_lump', (1.42, 0.50, 1.16 - FLOOR + 0.02), (xa, sy * (W / 2 - 0.27), (1.16 + FLOOR) / 2 - 0.01), None, bevel=0.05, seg=2)
            boolean(shell, lump, op='UNION', cut_mat=interior_m)
    for xa in (AX_F, AX_R):
        for sy in (-1, 1):
            arch = cyl('_arch', 0.585, 0.80, (xa, sy * (W / 2 + 0.02), WR + 0.02), None, axis='y', seg=40)
            sk = box('_sk', (1.17, 0.80, 0.6), (xa, sy * (W / 2 + 0.02), 0.2), None)
            boolean(arch, sk, op='UNION')
            boolean(shell, arch, cut_mat=dark)

    def cutter(size, loc, axes, r=0.07):
        return box('_cut', size, loc, None, bevel=r, seg=3, axes=axes)

    glass_parts = []
    # side windows: a row of panes on each side, with gaps for the doors on the door side
    WZ0, WZ1 = 1.24, 2.42
    def side_window(x0, x1, sy, z0=WZ0, z1=WZ1):
        w = x1 - x0
        boolean(shell, cutter((w, 0.5, z1 - z0), ((x0 + x1) / 2, sy * W / 2, (z0 + z1) / 2), 'y'), cut_mat=rubber)
        glass_parts.append(box('_g', (w + 0.06, 0.012, z1 - z0 + 0.06), ((x0 + x1) / 2, sy * (W / 2 - 0.04), (z0 + z1) / 2), glass_m))

    left = [(-4.78, -3.50), (-3.38, -2.10), (-1.98, -0.70), (-0.58, 0.70), (0.82, 2.10), (2.22, 3.50)]
    for a, b in left: side_window(a, b, 1)
    side_window(3.62, 4.72, 1, 1.02, WZ1)                       # driver's window, lower sill
    fx, fw = DOORS['front']; mx, mw = DOORS['mid']
    right = [(-4.78, -3.50), (-3.38, -2.10), (-1.98, mx - mw / 2 - 0.14), (mx + mw / 2 + 0.14, 2.10), (2.22, fx - fw / 2 - 0.14)]
    for a, b in right: side_window(a, b, -1)
    # door openings
    for (dx, dw) in DOORS.values():
        boolean(shell, cutter((dw, 0.5, DZ1 - DZ0 + 0.1), (dx, YD, (DZ0 + DZ1) / 2 - 0.05), 'y', r=0.05), cut_mat=rubber)
    # windscreen and rear window (their glass follows the rounded corners)
    boolean(shell, cutter((0.7, 2.22, 1.26), (XF, 0, 1.82), 'x', r=0.10), cut_mat=rubber)
    boolean(shell, cutter((0.7, 1.9, 0.86), (XR, 0, 1.97), 'x', r=0.10), cut_mat=rubber)
    gsh = rounded_shell('_gsh', (L - 0.08, W - 0.08, Z1 - Z0 - 0.08), Vector((0, 0, zc)), glass_m, 0.26, 0.14, 0.03)
    bm = bmesh.new(); bm.from_mesh(gsh.data)
    kill = [f for f in bm.faces if not ((abs(f.calc_center_median().x) > 4.55) and 1.0 < f.calc_center_median().z < 2.62)]
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 1.05), plane_no=(0, 0, 1))
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 2.60), plane_no=(0, 0, 1))
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(4.6, 0, 0), plane_no=(1, 0, 0))
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(-4.6, 0, 0), plane_no=(1, 0, 0))
    kill = [f for f in bm.faces if not (abs(f.calc_center_median().x) > 4.6 and 1.05 < f.calc_center_median().z < 2.60)]
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    bm.to_mesh(gsh.data); bm.free(); shade(gsh)
    glass_parts.append(gsh)

    # ---------------- outside details (joined into the body)
    parts = [shell]
    def add(o): parts.append(o); return o
    for sy in (-1, 1):
        add(box('_hl', (0.05, 0.36, 0.13), (XF - 0.012, sy * 0.80, 0.83), head_m, bevel=0.02, seg=2))
        add(box('_drl', (0.04, 0.36, 0.035), (XF - 0.008, sy * 0.80, 0.95), head_m, bevel=0.01, seg=1))
        add(box('_ind', (0.05, 0.10, 0.13), (XF - 0.03, sy * 1.045, 0.83), ind_m, bevel=0.02, seg=2))
        add(box('_tl', (0.05, 0.13, 0.46), (XR + 0.012, sy * 0.86, 1.12), tail_m, bevel=0.02, seg=2))
        add(box('_ti', (0.05, 0.13, 0.12), (XR + 0.012, sy * 0.86, 1.46), ind_m, bevel=0.02, seg=2))
        # mirrors
        add(box('_ma', (0.34, 0.035, 0.035), (XF + 0.10, sy * (W / 2 + 0.05), 2.56), black, rot=('Z', sy * 0.35)))
        add(box('_mh', (0.07, 0.17, 0.36), (XF + 0.25, sy * (W / 2 + 0.11), 2.36), black, bevel=0.03, seg=2))
        # side markers
        for x in (-3.9, -1.2, 1.5): add(box('_sm', (0.10, 0.012, 0.035), (x, sy * (W / 2 + 0.002), 0.70), ind_m))
    add(box('_mask', (0.03, 2.02, 0.27), (XF - 0.005, 0, 0.86), band, bevel=0.012, seg=1))     # dark panel the lamps sit in
    add(box('_bf', (0.12, 2.06, 0.25), (XF - 0.01, 0, 0.46), dark, bevel=0.04, seg=2))
    add(box('_br', (0.12, 2.06, 0.25), (XR + 0.01, 0, 0.46), dark, bevel=0.04, seg=2))
    add(box('_pf', (0.012, 0.50, 0.11), (XF + 0.052, 0, 0.47), plate_m))
    add(box('_pr', (0.012, 0.50, 0.11), (XR - 0.052, 0, 0.47), plate_m))
    add(box('_grille', (0.03, 1.36, 0.42), (XR + 0.004, 0, 0.98), dark, bevel=0.012, seg=1))
    for i in range(5): add(box('_slat', (0.02, 1.24, 0.02), (XR - 0.012, 0, 0.84 + i * 0.07), black))
    add(box('_signbox', (0.04, 1.92, 0.30), (XF - 0.006, 0, 2.675), band, bevel=0.015, seg=1))
    add(box('_sideSign', (1.74, 0.03, 0.28), (2.28, YD + 0.004, 2.675), band, bevel=0.012, seg=1))
    add(box('_rearSign', (0.03, 1.92, 0.30), (XR + 0.006, 0, 2.675), band, bevel=0.015, seg=1))
    # wipers
    for sy in (-1, 1): add(box('_wip', (0.02, 0.62, 0.022), (XF + 0.012, sy * 0.42, 1.29), black, rot=('X', sy * 0.12)))
    # roof: cooling unit, hatches
    add(box('_ac', (2.3, 1.56, 0.20), (-0.9, 0, Z1 + 0.09), unit_m, bevel=0.07, seg=3))
    add(box('_acv', (1.5, 1.0, 0.03), (-0.9, 0, Z1 + 0.195), dark, bevel=0.01, seg=1))
    for x in (2.6, -3.6): add(box('_hatch', (0.72, 0.72, 0.05), (x, 0, Z1 + 0.02), dark, bevel=0.02, seg=1))
    # door push buttons
    for (dx, dw) in DOORS.values(): add(box('_btn', (0.05, 0.02, 0.07), (dx + dw / 2 + 0.11, YD - 0.004, 1.02), ind_m, bevel=0.008, seg=1))
    body = join(parts, 'body'); shade(body, 40)

    # ---------------- interior
    ip = []
    def seat(x, y, lift=0.0):
        z = FLOOR + lift
        ip.append(box('_s', (0.44, 0.43, 0.10), (x, y, z + 0.44), seat_m, bevel=0.03, seg=1))
        ip.append(box('_sb', (0.09, 0.43, 0.62), (x - 0.24, y, z + 0.74), seat_m, bevel=0.03, seg=1, rot=('Y', -0.10)))
        ip.append(box('_ss', (0.05, 0.36, 0.40), (x - 0.02, y, z + 0.20), seat2_m))
    def lift_at(x):
        return 0.30 if (abs(x - AX_F) < 0.9 or abs(x - AX_R) < 0.9) else 0.0
    for x in (-4.35, -3.55, -2.75, -1.95, -1.15, -0.35, 0.45, 1.25, 2.05, 2.85):
        for y in (0.98, 0.52): seat(x, y, lift_at(x))
    for x in (-4.35, -3.55, -2.75, -1.95, 1.25, 2.05, 2.85):
        for y in (-0.98, -0.52): seat(x, y, lift_at(x))
    # rear bench
    ip.append(box('_rb', (0.46, 2.1, 0.12), (-4.82, 0, FLOOR + 0.5), seat_m, bevel=0.03, seg=1))
    # poles and rails
    for (x, y) in ((fx - 0.75, -0.95), (mx - 0.82, -0.95), (mx + 0.82, -0.95), (mx, 0.20), (-2.4, 0.26), (2.4, 0.26)):
        ip.append(cyl('_p', 0.02, 2.94 - FLOOR, (x, y, (2.94 + FLOOR) / 2), pole_m, seg=10))
    for y in (-0.30, 0.30): ip.append(cyl('_rail', 0.018, 8.0, (-0.6, y, 2.62), pole_m, axis='x', seg=10))
    for y in (-0.62, 0.62): ip.append(box('_cl', (8.6, 0.10, 0.02), (-0.4, y, 2.925), cabin_m))
    # driver's place
    ip.append(box('_dash', (0.50, 1.10, 0.62), (4.72, 0.62, FLOOR + 0.31), dark, bevel=0.05, seg=2))
    ip.append(box('_dseat', (0.46, 0.46, 0.12), (4.12, 0.72, FLOOR + 0.52), seat2_m, bevel=0.03, seg=1))
    ip.append(box('_dback', (0.10, 0.46, 0.74), (3.86, 0.72, FLOOR + 0.90), seat2_m, bevel=0.03, seg=1))
    ip.append(cyl('_wheelcol', 0.02, 0.30, (4.50, 0.72, FLOOR + 0.72), black, axis='x', seg=10))
    sw = cyl('_sw', 0.21, 0.03, (4.40, 0.72, FLOOR + 0.80), black, axis='x', seg=24, bevel=0.012, bseg=1)
    ip.append(sw)
    ip.append(box('_part', (0.04, 0.80, 1.00), (3.66, 0.80, FLOOR + 0.50), interior_m, bevel=0.01, seg=1))
    interior = join(ip, 'interior'); shade(interior, 40)

    glass = join(glass_parts, 'glass')

    # ---------------- a seated driver: a short figure in the driver's seat (hide the node 'driver' for an empty cab)
    drv_m = mat('driver', '#3d4654', rough=0.5); drvh_m = mat('driver_head', '#e3cdb0', rough=0.5)
    dz = FLOOR + 0.58
    dp = [lathe('_dbody', [(0, 0), (0.185, 0), (0.205, 0.05), (0.195, 0.20), (0.165, 0.38), (0.130, 0.50), (0.07, 0.545), (0, 0.55)], drv_m, seg=24, loc=(4.11, 0.72, dz)),
          sphere('_dhead', 0.16, (4.11, 0.72, dz + 0.70), drvh_m, seg=20, rings=14)]
    driver = join(dp, 'driver')

    # ---------------- doors: two leaves each, hinged at their outer edge, folding inwards
    doors = []
    for dn, (dx, dw) in DOORS.items():
        lw = dw / 2 - 0.012; h = DZ1 - DZ0 - 0.03
        for tag, sx in (('a', 1), ('b', -1)):
            cx = dx + sx * (dw / 4)
            hinge = (dx + sx * (dw / 2 - 0.006), YD + 0.03, DZ0 + 0.01)
            leaf = box(f'door_{dn}_{tag}', (lw, 0.045, h), (cx, YD + 0.03, DZ0 + 0.01 + h / 2), black, bevel=0.012, seg=1, at=hinge)
            cut = box('_c', (lw - 0.14, 0.3, h - 0.42), (cx, YD + 0.03, DZ0 + 0.30 + (h - 0.42) / 2), None, bevel=0.04, seg=2, axes='y')
            boolean(leaf, cut, cut_mat=rubber); shade(leaf, 40)
            g = box(f'door_{dn}_{tag}_glass', (lw - 0.10, 0.012, h - 0.38), (cx, YD + 0.03, DZ0 + 0.30 + (h - 0.42) / 2), glass_m, at=hinge)
            g.parent = leaf; g.location = (0, 0, 0)
            leaf['open_rot'] = -sx * 1.45        # radians about the vertical axis for fully open
            doors.append(leaf)

    # ---------------- wheels (one mesh, four nodes)
    wp = [cyl('_t', WR, 0.30, (0, 0, 0), tyre_m, axis='y', seg=40, bevel=0.055, bseg=3)]
    for sy in (-1, 1):
        wp.append(cyl('_rim', 0.30, 0.012, (0, sy * 0.151, 0), rim_m, axis='y', seg=32))
        wp.append(cyl('_rim2', 0.265, 0.03, (0, sy * 0.150, 0), rim_m, axis='y', seg=32, bevel=0.012, bseg=1))
        wp.append(cyl('_hub', 0.10, 0.06, (0, sy * 0.165, 0), dark, axis='y', seg=20, bevel=0.015, bseg=1))
        for i in range(8):
            a = i * math.pi / 4
            wp.append(cyl('_bolt', 0.016, 0.02, (0.15 * math.cos(a), sy * 0.172, 0.15 * math.sin(a)), rim_m, axis='y', seg=8))
        for i in range(5):
            a = i * 2 * math.pi / 5 + 0.3
            wp.append(cyl('_hole', 0.036, 0.012, (0.215 * math.cos(a), sy * 0.168, 0.215 * math.sin(a)), tyre_m, axis='y', seg=12))
    wheel = join(wp, 'wheel_fl'); shade(wheel, 40)
    wy = W / 2 - 0.215
    wheel.location = (AX_F, wy, WR)
    wheels = [wheel,
              instance('wheel_fr', wheel, (AX_F, -wy, WR)),
              instance('wheel_rl', wheel, (AX_R, wy, WR)),
              instance('wheel_rr', wheel, (AX_R, -wy, WR))]

    # ---------------- signs (a canvas texture goes on these in code)
    signs = [plane_uv('sign_front', 1.80, 0.24, (XF + 0.0155, 0, 2.675), (1, 0, 0), sign_m),
             plane_uv('sign_side', 1.65, 0.22, (2.28, YD - 0.0125, 2.675), (0, -1, 0), sign_m),
             plane_uv('sign_rear', 1.80, 0.24, (XR - 0.0105, 0, 2.675), (-1, 0, 0), sign_m)]

    log('built: triangles', tris([body, interior, glass] + doors + wheels))

    # ---------------- bake and export
    bake_ao('bus', [body, interior] + doors, size=2048, samples=160, dist=1.3, isolated=[wheel, (driver, [interior])], weights={'interior': 0.55})
    shadow = contact_shadow('shadow', [body] + wheels, 14.0, 6.0, res=256, dist=2.4, strength=0.9)

    # chassis = everything that rides on the springs (leans in a turn, dips when braking); wheels and shadow stay level
    root = empty('bus'); chassis = empty('chassis'); chassis.parent = root
    for o in [body, interior, glass, driver] + doors + signs: o.parent = chassis
    for o in [shadow] + wheels: o.parent = root
    for nm, loc in (('mount_reader', (fx - 0.62, -0.62, FLOOR)), ('mount_driver', (4.12, 0.72, FLOOR + 0.20)), ('mount_passenger', (fx, -0.55, FLOOR))):
        e = empty(nm, loc); e.parent = chassis
    return export('bus', root, extras=dict(kit='bus', length=L, width=W, height=Z1, floor=FLOOR, wheel_radius=WR,
                                           door_front_x=fx, door_mid_x=mx, door_side=1))


if __name__ == '__main__':
    p = build(); describe(p)
