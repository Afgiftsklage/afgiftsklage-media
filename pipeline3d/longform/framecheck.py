# Frame-to-frame scene check (dry run, no rendering): poses every frame of a render id and compares it with the frame
# before. Writes <workdir>/framecheck/<rid>.json and prints one FC line per fault.
#   PEN   a person's mesh sinks more than PEN_MM into a solid (bus shell, door leaf, wall, seat, machine, train ...)
#   GONE  an object that covered part of the frame vanishes (or appears) from one frame to the next with no camera cut
#   POP   an object's screen position jumps (acceleration spike) with no camera cut
#   JIT   a root object (bus, train, person) jerks in world space: |second difference| over JIT_MM per frame^2
# A camera cut inside a shot (camera jumps > 0.25 m or turns > 8 deg in one frame) resets the comparison.
import bpy, math, json, os
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view

PEN_MM = float(os.environ.get('PEN_MM', '40')); HAND_MM = float(os.environ.get('HAND_MM', '1.5')); JIT_MM = float(os.environ.get('JIT_MM', '12'))
FLOORISH = ('floor', 'ground', 'road', 'plat', 'pave', 'kerb', 'curb', 'sky', 'town', 'grass', 'street', 'in_road', 'track', 'rail_bed', 'sleeper', 'd_floor', 'd_step', 'shadow', 'd_glow', 'd_cut')

def persons():
    out = []
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.name.startswith('pw_body') and o.parent is not None:
            body = o.parent; ms = []
            def walk(e, in_phone):
                for c in e.children:
                    ph = in_phone or c.name.endswith('_ph') or c.name.startswith(('ph_', 'ph'))
                    if c.type == 'MESH' and not ph and '_scr' not in c.name: ms.append(c)
                    walk(c, ph)
            walk(body, False)
            root = body
            while root.parent is not None: root = root.parent
            out.append((root, ms))
    hp = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.split('.')[0] in ('hp_thumb', 'hp_fist', 'hp_arm')]
    if hp: out.append((bpy.data.objects.get('handphone') or hp[0], hp))   # the close-up hand: checked against its own phone too (HAND_MM)
    return out

def world_aabb(o):
    cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return Vector((min(c.x for c in cs), min(c.y for c in cs), min(c.z for c in cs))), Vector((max(c.x for c in cs), max(c.y for c in cs), max(c.z for c in cs))), cs

def overlap(a, b):
    return all(a[0][i] <= b[1][i] and b[0][i] <= a[1][i] for i in range(3))

def screen_box(sc, cam, cs, W, H):
    pts = [world_to_camera_view(sc, cam, c) for c in cs]
    if all(p.z <= 0 for p in pts): return None
    pts = [p for p in pts if p.z > 0]
    x0 = max(0.0, min(p.x for p in pts)); x1 = min(1.0, max(p.x for p in pts))
    y0 = max(0.0, min(p.y for p in pts)); y1 = min(1.0, max(p.y for p in pts))
    if x1 <= x0 or y1 <= y0: return None
    return ((x0 + x1) / 2 * W, (y0 + y1) / 2 * H, (x1 - x0) * (y1 - y0), min(x0, y0, 1 - x1, 1 - y1))

def bvh_world(o, dg):
    oe = o.evaluated_get(dg); me = oe.to_mesh()
    mw = o.matrix_world; vs = [mw @ v.co for v in me.vertices]; ps = [tuple(p.vertices) for p in me.polygons]
    oe.to_mesh_clear()
    return BVHTree.FromPolygons(vs, ps) if ps else None

def person_verts(ms, dg):
    vs = []
    for o in ms:
        oe = o.evaluated_get(dg); me = oe.to_mesh(); mw = o.matrix_world
        vs += [(mw @ v.co, o.name) for v in me.vertices]; oe.to_mesh_clear()
    return vs

def run(sc, renders, shot, set_pane, pose, CUR, FPS, ids, workdir):
    os.makedirs(workdir + '/framecheck', exist_ok=True)
    cam = sc.camera; PS = persons(); pset = set(o for _, ms in PS for o in ms)
    W, H = sc.render.resolution_x, sc.render.resolution_y
    summary = {}
    for rid in ids:
        sid, lay = renders[rid]; CUR['id'] = rid; set_pane(lay); a, b = shot(sid)
        f0, f1 = int(round(a * FPS)), int(round(b * FPS))
        faults = []; prev = None; prev_cam = None; hist = {}
        for f in range(f0, f1):
            sc.frame_set(f)
            try: pose(sc)
            except Exception as e: faults.append(['ERR', f, str(e)[:80]]); continue
            bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
            mw = cam.matrix_world; cp = mw.translation.copy(); fw = mw.to_quaternion() @ Vector((0, 0, -1))
            cut = prev_cam is None or (cp - prev_cam[0]).length > 0.25 or fw.angle(prev_cam[1], 0) > math.radians(8) or abs(cam.data.lens - prev_cam[2]) > 4
            prev_cam = (cp, fw, cam.data.lens)
            vis = {}; boxes = {}
            for o in sc.objects:
                if o.type != 'MESH' or o.hide_render or o.hide_get(): continue
                if o.matrix_world.translation.z < -20 or o.matrix_world.to_scale().length < 1e-3: continue
                bb = world_aabb(o); s = screen_box(sc, cam, bb[2], W, H)
                if s is None: continue
                vis[o.name] = s; boxes[o.name] = bb
            # PEN: people inside solids
            for root, ms in PS:
                ms_v = [m for m in ms if m.name in vis]
                if not ms_v: continue
                pb = None
                for m in ms_v:
                    bb = boxes[m.name]; pb = bb if pb is None else (Vector(map(min, pb[0], bb[0])), Vector(map(max, pb[1], bb[1])), None)
                cands = [n for n, bb in boxes.items() if n not in {m.name for m in ms} and bpy.data.objects[n] not in pset
                         and not any(k in n.lower() for k in FLOORISH) and bb[1].z > 0.25 and overlap(pb, bb)]
                if not cands: continue
                pv = person_verts(ms_v, dg)
                for n in cands:
                    o = bpy.data.objects[n]
                    t = bvh_world(o, dg)
                    if t is None: continue
                    if min(o.dimensions) < 0.002: continue                 # a plane (screen, sign) has no inside
                    deep = 0.0; cnt = 0; part = ''
                    inv = o.matrix_world.inverted(); lb0 = Vector(map(min, *[Vector(c) for c in o.bound_box])); lb1 = Vector(map(max, *[Vector(c) for c in o.bound_box]))
                    for v, pn in pv:
                        if not (boxes[n][0].x - 0.01 <= v.x <= boxes[n][1].x + 0.01 and boxes[n][0].y - 0.01 <= v.y <= boxes[n][1].y + 0.01 and boxes[n][0].z - 0.01 <= v.z <= boxes[n][1].z + 0.01): continue
                        lv = inv @ v          # outside the solid's own box is never inside it (a flipped face normal on a bevel gave 30 mm 'hits' 1 cm beside the phone)
                        if not all(lb0[i] <= lv[i] <= lb1[i] for i in range(3)): continue
                        loc, nor, _, d = t.find_nearest(v)
                        if loc is not None and (v - loc).dot(nor) < 0:
                            cnt += 1
                            if d > deep: deep = d; part = pn; dv = o.matrix_world.inverted() @ v
                    lim = HAND_MM if n.split('.')[0] in ('hp_body', 'ph_body') else PEN_MM    # hands vs phones: millimetres matter
                    if deep * 1000 > lim and cnt >= (1 if lim == HAND_MM else 3) and vis[n][2] > 0.0005:
                        faults.append(['PEN', f, root.name, n + '<' + part, round(deep * 1000), cnt])
                        if os.environ.get('FC_DEBUG'): print('FCDBG', f, n, part, tuple(round(x, 3) for x in dv))
            # GONE / POP against the previous frame
            if prev is not None and not cut:
                for n in set(prev) | set(vis):
                    p, c = prev.get(n), vis.get(n)
                    if (p is None) != (c is None):
                        s = p or c
                        if s[2] > 0.004 and s[3] > 0.02:      # covered 0.4 % of the frame, not at the edge
                            faults.append(['GONE' if c is None else 'APPEAR', f, n, round(s[2] * 100, 2)])
                    elif p and c and c[2] > 0.003:
                        v1 = (c[0] - p[0], c[1] - p[1]); h = hist.get(n)
                        if h is not None:
                            acc = math.hypot(v1[0] - h[0], v1[1] - h[1])
                            if acc > 30 and acc > 2.5 * math.hypot(*h) and c[3] > 0.01: faults.append(['POP', f, n, round(acc)])
                        hist[n] = v1
                if cut: hist = {}
            else: hist = {}
            # JIT: root objects in world space
            for o in sc.objects:
                if o.parent is not None or o.type not in ('EMPTY', 'MESH'): continue
                if o.matrix_world.translation.z < -20: continue
                p = o.matrix_world.translation.copy(); hh = hist.setdefault('_w_' + o.name, [])
                hh.append((f, p))
                if len(hh) > 3: hh.pop(0)
                if len(hh) == 3 and hh[0][0] == f - 2 and not cut:
                    acc = (hh[2][1] - 2 * hh[1][1] + hh[0][1]).length * 1000
                    near = any(n.startswith(o.name) for n in vis) or o.name in ('Bus', 'Train', 'Interior')
                    if acc > JIT_MM and (hh[2][1] - hh[1][1]).length < 3 and near: faults.append(['JIT', f, o.name, round(acc)])
            prev = vis
        # merge runs of the same fault so one long overlap is one line
        def key(ft): return (ft[0], ft[2], ft[3] if ft[0] == 'PEN' else '')
        def val(ft): return ft[4] if ft[0] == 'PEN' else (ft[3] if len(ft) > 3 and isinstance(ft[3], (int, float)) else 0)
        merged = []
        for ft in faults:
            if ft[0] == 'ERR': merged.append([ft, ft[1], ft[1], 0]); continue
            if merged and key(merged[-1][0]) == key(ft) and ft[1] - merged[-1][2] <= 2:
                merged[-1][2] = ft[1]; merged[-1][3] = max(merged[-1][3], val(ft))
            else: merged.append([ft, ft[1], ft[1], val(ft)])
        out = [{'kind': m[0][0], 'from_s': round(m[1] / FPS, 2), 'to_s': round(m[2] / FPS, 2), 'what': list(key(m[0])[1:]) if m[0][0] != 'ERR' else m[0][2:], 'max': m[3]} for m in merged]
        json.dump(out, open(workdir + '/framecheck/%s.json' % rid, 'w'), indent=1)
        for m in out: print('FC', rid, m['kind'], m['from_s'], m['to_s'], *m['what'], m['max'])
        summary[rid] = len(out); print('FCDONE', rid, f1 - f0, len(out), flush=True)
    return summary
