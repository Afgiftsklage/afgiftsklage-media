# rail.py: rail vehicles from one builder: a driverless metro car and a regional/S-style train car, each as an end
# car (with a nose) and a middle car. Generic shapes and colours: nobody's livery, no logos.
#   ~/bpyenv/bin/python pipeline3d/assets/build/rail.py [metro|train]
#        -> pipeline3d/assets/public/kit/metro.glb, metro_mid.glb, train.glb, train_mid.glb
# Front (nose) = +X. Doors on both sides: 'r' is the three.js +Z side, 'l' the -Z side.
# The origin is at PLATFORM level under the middle of the car (so figures on a platform stand at y = 0, as they
# do everywhere else); the top of the rails is at y = -0.95 and the car floor at y = +0.06.
# Nodes: body, interior, glass, door_r1_a/b, door_r2_a/b, door_l1_a/b, door_l2_a/b (+ *_glass),
#        sign_front (end car), sign_r, sign_l, shadow.
# Materials to change in code: paint, accent, door, light_head, light_tail, light_cabin.
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from akit import *

RAIL = -0.95
ZB = -0.55                 # underside of the body
FLOOR = 0.06
Z0 = 0.34                  # the nose is upright below this height and raked above it

CFG = dict(
    metro=dict(L=13.0, W=2.65, roof=2.55, band=(0.84, 2.02), win=(0.94, 1.92), doors=(-3.25, 3.25), dw=1.5, dh=2.0,
               nose=1.3, rake=0.50, paint='#e4e7e3', accent='#1d8f86', door='#e4e7e3', seats='bench', panto=False,
               screen=(0.42, 2.06), stripe=(0.56, 0.70)),
    train=dict(L=18.6, W=2.95, roof=3.05, band=(0.90, 2.16), win=(1.00, 2.06), doors=(-5.2, 5.2), dw=1.5, dh=2.08,
               nose=1.9, rake=0.95, paint='#c9ced2', accent='#b3261e', door='#b3261e', seats='rows', panto=True,
               screen=(1.02, 2.10), stripe=(0.60, 0.76)),
)


def rounded_shell(name, size, center, m, r_vert, r_top, r_bot, seg=6):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts: v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    es = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > 1e-6]
    bmesh.ops.bevel(bm, geom=es, offset=r_vert, segments=seg, affect='EDGES', profile=0.5)
    zt, zb = size[2] / 2, -size[2] / 2
    for z, r, sg in ((zt, min(r_top, r_vert - 0.02), 5), (zb, r_bot, 2)):   # a top radius above the corner radius twists the roof corners
        if r <= 0: continue
        es = [e for e in bm.edges if abs(e.verts[0].co.z - z) < 1e-6 and abs(e.verts[1].co.z - z) < 1e-6]
        bmesh.ops.bevel(bm, geom=es, offset=r, segments=sg, affect='EDGES', profile=0.5)
    bmesh.ops.translate(bm, verts=bm.verts, vec=center)
    return obj_from_bm(name, bm, m)


def build(kind, nose):
    c = CFG[kind]
    reset()
    L, W, ZR = c['L'], c['W'], c['roof']
    XF, XR = L / 2, -L / 2
    B0, B1 = c['band']; W0, W1 = c['win']
    RV = 0.26                                            # corner radius of the body, seen from above
    theta = math.atan2(c['rake'], ZR - Z0) if nose else 0.0

    paint_m = mat('paint', c['paint'], rough=0.36)
    accent_m = mat('accent', c['accent'], rough=0.4)
    door_m = mat('door', c['door'], rough=0.4)
    band = mat('band', '#0c0f12', rough=0.22)
    dark = mat('trim_dark', '#22272b', rough=0.6)
    black = mat('trim_black', '#0e1113', rough=0.45)
    rubber = mat('rubber', '#0a0b0c', rough=0.8)
    roof_m = mat('roof', '#8f9896', rough=0.6)
    interior_m = mat('interior', '#c4c2ba', rough=0.75)
    floor_m = mat('floor', '#39424a', rough=0.8)
    seat_m = mat('seat', '#256f78' if kind == 'metro' else '#3b4f8a', rough=0.85)
    seat2_m = mat('seat_shell', '#2b3338', rough=0.6)
    pole_m = mat('pole', '#c8d0d3', rough=0.3, metal=0.8)
    steel = mat('steel', '#6d7479', rough=0.45, metal=0.7)
    unit_m = mat('roof_unit', '#aab0ae', rough=0.55)
    head_m = mat('light_head', '#fff6e0', rough=0.2, emit='#fff1d0', es=3.0)
    tail_m = mat('light_tail', '#c21d1d', rough=0.3, emit='#ff2a1a', es=1.2)
    cabin_m = mat('light_cabin', '#fff3da', rough=0.4, emit='#fff0d2', es=1.4)
    glass_m = mat('glass', '#10181c', rough=0.06, alpha=0.42, bake=False); glass_m.use_backface_culling = False
    sign_m = mat('sign', '#050607', rough=0.3, bake=False)

    def dx(x, z):
        """how far the nose leans back at height z (0 everywhere but the front end)"""
        if not nose or x < XF - 0.6 or z <= Z0: return 0.0
        return -c['rake'] * (z - Z0) / (ZR - Z0)
    def lean(o):
        if nose:
            bisect(o, (0, 0, Z0), (0, 0, 1))          # the crease where the upright part ends
            for v in o.data.vertices: v.co.x += dx(v.co.x, v.co.z)
        return o
    def front_x(z): return XF + (-c['rake'] * (z - Z0) / (ZR - Z0) if (nose and z > Z0) else 0.0)

    # ---------------- shell
    zc = (ZB + ZR) / 2
    shell = rounded_shell('body', (L, W, ZR - ZB), Vector((0, 0, zc)), paint_m, RV, RV - 0.02, 0.04)
    S0, S1 = c['stripe']
    for z in (-0.18, S0, S1, B0, B1, ZR - 0.36): bisect(shell, (0, 0, z), (0, 0, 1))
    paint(shell, dark, lambda p, n: p.z < -0.18 and abs(n.z) < 0.9)
    paint(shell, dark, lambda p, n: n.z < -0.9)
    paint(shell, accent_m, lambda p, n: S0 < p.z < S1)
    paint(shell, band, lambda p, n: B0 < p.z < B1)
    paint(shell, roof_m, lambda p, n: p.z > ZR - 0.36)
    if nose:      # a dark face: everything on the front above the lamps
        paint(shell, band, lambda p, n: p.x > XF - RV * 0.75 and p.z > Z0 and p.z < ZR - 0.36)
    lean(shell)
    cav = lean(rounded_shell('_cav', (L - 0.18, W - 0.18, (ZR - 0.14) - FLOOR), Vector((0, 0, ((ZR - 0.14) + FLOOR) / 2)), None, RV - 0.07, RV - 0.09, 0.0))
    boolean(shell, cav, cut_mat=interior_m)
    paint(shell, floor_m, lambda p, n: n.z > 0.9 and abs(p.z - FLOOR) < 0.01)

    def cutter(size, loc, axes, r=0.08):
        return box('_cut', size, loc, None, bevel=r, seg=3, axes=axes)

    glass_parts = []
    # ---------------- side windows between the doors
    dws = c['dw']; gaps = [(d - dws / 2 - 0.28, d + dws / 2 + 0.28) for d in c['doors']]
    x_lo = XR + 0.55; x_hi = XF - (c['nose'] + 0.35 if nose else 0.55)
    spans = []; cur = x_lo
    for g0, g1 in gaps:
        if g0 - cur > 0.6: spans.append((cur, g0))
        cur = g1
    if x_hi - cur > 0.6: spans.append((cur, x_hi))
    for a, b in spans:
        n = max(1, round((b - a) / 1.75)); pw = (b - a - (n - 1) * 0.12) / n
        for i in range(n):
            x0 = a + i * (pw + 0.12)
            for sy in (-1, 1):
                boolean(shell, cutter((pw, 0.5, W1 - W0), (x0 + pw / 2, sy * W / 2, (W0 + W1) / 2), 'y'), cut_mat=rubber)
                glass_parts.append(box('_g', (pw + 0.06, 0.012, W1 - W0 + 0.06), (x0 + pw / 2, sy * (W / 2 - 0.045), (W0 + W1) / 2), glass_m))
    # door openings
    DH = c['dh']
    for d in c['doors']:
        for sy in (-1, 1):
            boolean(shell, cutter((dws, 0.5, DH + 0.1), (d, sy * W / 2, FLOOR + DH / 2 - 0.05), 'y', r=0.05), cut_mat=rubber)
    # ---------------- the ends: windscreen in the nose, a gangway at a flat end
    parts = [shell]
    def add(o): parts.append(o); return o
    ends = [(XF, 1, nose), (XR, -1, False)]
    for xe, sgn, is_nose in ends:
        if is_nose:
            s0, s1 = c['screen']; zm = (s0 + s1) / 2
            cut = cutter((0.9, W - 0.56, (s1 - s0) / math.cos(theta)), (0, 0, 0), 'x', r=0.12)
            cut.data.transform(Matrix.Translation((front_x(zm), 0, zm)) @ Matrix.Rotation(-theta, 4, 'Y'))
            boolean(shell, cut, cut_mat=rubber)
        else:
            add(box('_gang', (0.26, 1.34, 2.06), (xe, 0, FLOOR + 1.03), rubber, bevel=0.05, seg=2))
            add(box('_gdoor', (0.02, 0.9, 1.9), (xe + sgn * 0.135, 0, FLOOR + 0.98), black))
            add(box('_buf', (0.16, 0.5, 0.2), (xe + sgn * 0.02, 0, -0.42), dark, bevel=0.03, seg=1))
    if nose:
        gsh = lean(rounded_shell('_gsh', (L - 0.09, W - 0.09, ZR - ZB - 0.09), Vector((0, 0, zc)), glass_m, RV - 0.035, RV - 0.055, 0.03))
        bm = bmesh.new(); bm.from_mesh(gsh.data)
        s0, s1 = c['screen']
        for co, no in (((0, 0, s0 - 0.12), (0, 0, 1)), ((0, 0, s1 + 0.12), (0, 0, -1)), ((XF - c['nose'] - 0.2, 0, 0), (1, 0, 0))):
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, clear_inner=True)
        kill = [f for f in bm.faces if abs(f.normal.y) > 0.95]            # keep the front and the corners only
        bmesh.ops.delete(bm, geom=kill, context='FACES')
        bm.to_mesh(gsh.data); bm.free(); shade(gsh); glass_parts.append(gsh)
        # lamps, coupler, a lip under the screen
        for sy in (-1, 1):
            add(box('_hl', (0.06, 0.30, 0.11), (XF - 0.012, sy * (W / 2 - 0.62), -0.02), head_m, bevel=0.02, seg=2))
            add(box('_tl', (0.06, 0.13, 0.11), (XF - 0.012, sy * (W / 2 - 0.36), -0.02), tail_m, bevel=0.02, seg=2))
        add(box('_mask', (0.04, W - 0.52, 0.22), (XF - 0.006, 0, -0.02), band, bevel=0.012, seg=1))
        add(box('_coupler', (0.5, 0.36, 0.26), (XF + 0.08, 0, -0.52), dark, bevel=0.05, seg=2))
        add(box('_plow', (0.14, W - 0.5, 0.26), (XF - 0.03, 0, -0.50), dark, bevel=0.05, seg=2))

    # ---------------- underframe and bogies
    for bx in (-(L / 2 - 2.4), L / 2 - 2.4):
        add(box('_bogie', (2.5, 1.9, 0.32), (bx, 0, -0.62), dark, bevel=0.05, seg=1))
        for ax in (-0.75, 0.75):
            add(cyl('_axle', 0.06, 1.6, (bx + ax, 0, RAIL + 0.42), dark, axis='y', seg=10))
            for sy in (-1, 1):
                add(cyl('_wh', 0.42, 0.13, (bx + ax, sy * 0.72, RAIL + 0.42), steel, axis='y', seg=28, bevel=0.02, bseg=1))
    for ux, uw in ((-1.6, 2.2), (1.3, 2.6)):
        add(box('_under', (uw, W - 0.5, 0.36), (ux, 0, -0.70), dark, bevel=0.04, seg=1))
    # ---------------- roof
    for ux in (-L / 4, L / 4):
        add(box('_ac', (2.6, 1.5, 0.16), (ux, 0, ZR + 0.06), unit_m, bevel=0.06, seg=2))
        add(box('_acv', (1.7, 0.9, 0.03), (ux, 0, ZR + 0.145), dark))
    if c['panto'] and nose:
        px = L / 2 - 5.2; zb = ZR + 0.06
        add(box('_pb', (1.5, 1.1, 0.10), (px, 0, zb), dark, bevel=0.02, seg=1))
        for sy in (-1, 1):
            add(box('_pa1', (1.25, 0.035, 0.035), (px - 0.2, sy * 0.32, zb + 0.30), steel, rot=('Y', -0.42)))
            add(box('_pa2', (1.25, 0.035, 0.035), (px - 0.2, sy * 0.32, zb + 0.78), steel, rot=('Y', 0.42)))
        add(box('_ph', (0.10, 1.5, 0.04), (px + 0.36, 0, zb + 1.04), steel))
    body = join(parts, 'body'); shade(body, 40)

    # ---------------- interior
    ip = []
    if c['seats'] == 'bench':
        for a, b in spans:
            ln = b - a - 0.3
            for sy in (-1, 1):
                ip.append(box('_s', (ln, 0.46, 0.10), ((a + b) / 2, sy * (W / 2 - 0.36), FLOOR + 0.42), seat_m, bevel=0.03, seg=1))
                ip.append(box('_sb', (ln, 0.08, 0.46), ((a + b) / 2, sy * (W / 2 - 0.15), FLOOR + 0.68), seat_m, bevel=0.03, seg=1))
                ip.append(box('_ss', (ln - 0.2, 0.36, 0.36), ((a + b) / 2, sy * (W / 2 - 0.34), FLOOR + 0.18), seat2_m))
    else:
        for a, b in spans:
            n = int((b - a) / 0.85)
            for i in range(n):
                x = a + 0.45 + i * 0.85
                for y in (W / 2 - 0.36, W / 2 - 0.82, -(W / 2 - 0.36), -(W / 2 - 0.82)):
                    ip.append(box('_s', (0.46, 0.43, 0.10), (x, y, FLOOR + 0.44), seat_m, bevel=0.03, seg=1))
                    ip.append(box('_sb', (0.09, 0.43, 0.66), (x - 0.25, y, FLOOR + 0.76), seat_m, bevel=0.03, seg=1, rot=('Y', -0.10)))
                    ip.append(box('_ss', (0.05, 0.36, 0.40), (x - 0.02, y, FLOOR + 0.20), seat2_m))
    for d in c['doors']:
        for ddx in (-dws / 2 - 0.12, dws / 2 + 0.12):
            for sy in (-1, 1):
                ip.append(cyl('_p', 0.02, ZR - 0.16 - FLOOR, (d + ddx, sy * (W / 2 - 0.62), (ZR - 0.16 + FLOOR) / 2), pole_m, seg=10))
        ip.append(cyl('_pc', 0.02, ZR - 0.16 - FLOOR, (d, 0, (ZR - 0.16 + FLOOR) / 2), pole_m, seg=10))
    for y in (-0.55, 0.55):
        ip.append(box('_cl', (x_hi - x_lo, 0.10, 0.02), ((x_hi + x_lo) / 2, y, ZR - 0.155), cabin_m))
        ip.append(cyl('_rail', 0.018, x_hi - x_lo, ((x_hi + x_lo) / 2, y * 0.8, ZR - 0.42), pole_m, axis='x', seg=10))
    if nose and kind == 'train':        # the driver's desk
        ip.append(box('_desk', (0.5, W - 0.7, 0.9), (XF - c['nose'] + 0.55, 0, FLOOR + 0.45), dark, bevel=0.05, seg=2))
        ip.append(box('_cabwall', (0.06, W - 0.2, ZR - 0.2 - FLOOR), (XF - c['nose'] - 0.25, 0, (ZR - 0.2 + FLOOR) / 2), interior_m))
    interior = join(ip, 'interior'); shade(interior, 40)
    glass = join(glass_parts, 'glass')

    # ---------------- doors: two leaves per opening, sliding apart along the outside of the body
    doors = []
    for di, d in enumerate(c['doors'], 1):
        for side, sy in (('r', -1), ('l', 1)):
            for tag, sx in (('a', 1), ('b', -1)):
                lw = dws / 2 - 0.012; h = DH - 0.03
                cx = d + sx * dws / 4; y = sy * (W / 2 - 0.03)
                piv = (cx, y, FLOOR + 0.01)
                leaf = box(f'door_{side}{di}_{tag}', (lw, 0.05, h), (cx, y, FLOOR + 0.01 + h / 2), door_m, bevel=0.012, seg=1, at=piv)
                wz = W0 - FLOOR - 0.01 + 0.02
                cut = box('_c', (lw - 0.20, 0.3, h - wz - 0.16), (cx, y, FLOOR + 0.01 + wz + (h - wz - 0.16) / 2), None, bevel=0.05, seg=2, axes='y')
                boolean(leaf, cut, cut_mat=rubber); shade(leaf, 40)
                g = box(f'door_{side}{di}_{tag}_glass', (lw - 0.16, 0.012, h - wz - 0.12), (cx, y, FLOOR + 0.01 + wz + (h - wz - 0.16) / 2), glass_m, at=piv)
                g.parent = leaf; g.location = (0, 0, 0)
                leaf['slide'] = sx * (lw - 0.02)             # metres along X for fully open
                leaf['out'] = 0.07                           # metres outwards before it slides
                doors.append(leaf)

    # ---------------- signs
    signs = []
    for side, sy in (('r', -1), ('l', 1)):
        sxp = c['doors'][1] - dws / 2 - 0.95
        signs.append(plane_uv(f'sign_{side}', 0.90, 0.16, (sxp, sy * (W / 2 - 0.052), W1 - 0.14), (0, sy, 0), sign_m))
    if nose:
        s0, s1 = c['screen']; zs = s1 - 0.17
        nrm = (math.cos(theta), 0, math.sin(theta)); up = (-math.sin(theta), 0, math.cos(theta))
        signs.append(plane_uv('sign_front', 1.30, 0.20, (front_x(zs) - 0.075 * math.cos(theta), 0, zs - 0.075 * math.sin(theta)), nrm, sign_m, up=up))

    for o in (body, interior): weld(o)
    log(f'{kind} {"end" if nose else "mid"}: triangles', tris([body, interior, glass] + doors))
    name = kind if nose else kind + '_mid'
    bake_ao(name, [body, interior] + doors, size=2048, samples=128, dist=1.3, ground=RAIL - 0.16, weights={'interior': 0.55})
    shadow = contact_shadow('shadow', [body], L + 3.0, W + 3.4, res=192, dist=2.6, strength=0.9, z=RAIL - 0.15)
    root = empty(name)
    for o in [body, interior, glass, shadow] + doors + signs: o.parent = root
    return export(name, root, extras=dict(kit=name, length=L, width=W, height=ZR, floor=FLOOR, rail=RAIL, nose=1 if nose else 0,
                                          door_1_x=c['doors'][0], door_2_x=c['doors'][1], coupling=0.30))


if __name__ == '__main__':
    kinds = [a for a in sys.argv[1:] if a in CFG] or list(CFG)
    which = [a for a in sys.argv[1:] if a in ('end', 'mid')] or ['end', 'mid']
    for k in kinds:
        for w in which:
            describe(build(k, w == 'end'))
