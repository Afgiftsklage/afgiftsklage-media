# reels/28-et-bip/blender/block.py: the whole Reel as plain boxes with the real camera and timing (plan.py). A draft for
# deciding the story, the order and the camera before the final scenes are built; never a final picture.
# It uses the places in the plan.py of commit 204fa24; the final scenes (shots.py) have their own since.
#   python3 block.py tex                              draws the small screen pictures (PIL)
#   ~/bpyenv/bin/python block.py <pct> <samples> <first> <last> <step> [outdir]     renders frames
#   python3 block.py join <outdir> <step> <out.mp4>   captions, cards, beeps, end card, one-picture-per-second sheet
import math, os, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from plan import *
TEX = os.path.join(H, 'blocktex'); FONT = os.path.join(H, '..', '..', '..', 'pipeline3d', 'longform', 'archivo.ttf')
def font(px, w=800):
    from PIL import ImageFont
    f = ImageFont.truetype(FONT, px)
    try: f.set_variation_by_axes([w, 100] if len(f.get_variation_axes()) > 1 else [w])
    except Exception: pass
    return f
def fit(d, lines, W, HH, col, mx=200, sp=1.12):
    px = mx
    while px > 8:
        f = font(px); w = max(d.textlength(l, font=f) for l in lines)
        if w <= W * 0.88 and len(lines) * px * sp <= HH * 0.86: break
        px -= 2
    y = HH / 2 - (len(lines) - 1) * px * sp / 2
    for l in lines: d.text((W / 2, y), l, font=f, fill=col, anchor='mm'); y += px * sp
def tex():
    from PIL import Image, ImageDraw
    os.makedirs(TEX, exist_ok=True)
    for k, wh, bg, col, L in [('idle', (600, 440), '#0f2740', '#cfe4ff', ['Hold kortet', 'til læseren']), ('out', (600, 440), '#0f2740', '#ffffff', ['På gensyn']),
                              ('in', (600, 440), '#0d5c34', '#ffffff', ['God fortsat', 'rejse']), ('oldidle', (600, 440), '#0b1c33', '#9fc4ff', ['Rejsekort']), ('oldok', (600, 440), '#0b1c33', '#7dffb0', ['OK']),
                              ('chk', (440, 560), '#10202e', '#cfe4ff', ['Kontrol']), ('red', (440, 560), '#a3161a', '#ffffff', ['Ikke', 'checket ind']),
                              ('kr', (600, 200), '#dfe3d6', '#0e1a28', ['17,25 kr.']), ('slip', (500, 700), '#f4f1e8', '#1a1a1a', ['Kontrolafgift', 'FynBus', '1.000 kr.'])]:
        im = Image.new('RGB', wh, bg); fit(ImageDraw.Draw(im), L, *wh, col); im.save(os.path.join(TEX, k + '.png'))
def join(out, step, mp4):
    import subprocess, glob
    from PIL import Image, ImageDraw
    W, HH = 720, 1280; k = W / 1080; tmp = out + '_j'; os.makedirs(tmp, exist_ok=True)
    def wrap(d, s, f, w):
        L, c = [], ''
        for x in s.split():
            if c and d.textlength(c + ' ' + x, font=f) > w: L.append(c); c = x
            else: c = (c + ' ' + x).strip()
        return L + [c]
    n = int(round(DUR * FPS)); last = None
    for i in range(0, n, step):
        t = i / FPS; im = Image.open(os.path.join(out, '%05d.png' % i)).convert('RGB').resize((W, HH), Image.LANCZOS)
        if t >= C['end']:
            u = cam.rm(t, C['end'], C['end'] + 0.35); im = Image.blend(im, Image.new('RGB', im.size, '#0e1a28'), 0.82 * u)
        d = ImageDraw.Draw(im)
        ln = next((l for l in LINES if l[1] <= t < l[2] + 0.28), None)
        f = font(int(54 * k)); f2 = font(int(62 * k), 900)
        if ln and t < C['end']:
            L = wrap(d, ln[3], f, 820 * k); y = 1440 * k - (len(L) - 1) * 32 * k
            for s in L: d.text((510 * k, y), s, font=f, fill='white', anchor='mm', stroke_width=int(6 * k), stroke_fill='#0b0f14'); y += 66 * k
            if ln[4] and t >= {'board': C['boardTap'], 'tap': C['tapBeep'], 'new': C['newBeep'] - 0.6, 'insp': C['red'], 'vote': C['redv'], 'tip': C['tip1']}.get(ln[0], ln[1]):
                w = d.textlength(ln[4], font=f2) / 2 + 28 * k; d.rounded_rectangle((540 * k - w, 262 * k, 540 * k + w, 372 * k), 18 * k, fill='#f6c419'); d.text((540 * k, 317 * k), ln[4], font=f2, fill='#0e1a28', anchor='mm')
        if t >= C['end']: d.text((W / 2, 800 * k), 'Læs mere på', font=font(int(64 * k)), fill='white', anchor='mm'); d.text((W / 2, 890 * k), 'afgiftsklage.dk', font=font(int(92 * k), 900), fill='#f6c419', anchor='mm')
        d.text((W - 14 * k, 26 * k), 'KLADDE  %.1f s' % t, font=font(int(30 * k)), fill='white', anchor='ra', stroke_width=2, stroke_fill='black')
        im.save(os.path.join(tmp, '%05d.jpg' % (i // step)), quality=93)
    beeps = [C[x] for x in ('hookBeep', 'boardTap', 'tapBeep', 'oldBeep', 'newBeep', 'tip1', 'tip2')]
    expr = '+'.join('0.25*sin(2*PI*1250*t)*between(t\\,%.3f\\,%.3f)' % (b, b + 0.13) for b in beeps)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS / step), '-i', tmp + '/%05d.jpg', '-f', 'lavfi', '-i', "aevalsrc='%s':d=%.2f:s=44100" % (expr, DUR), '-c:v', 'libx264', '-crf', '20', '-pix_fmt', 'yuv420p', '-r', '30', '-c:a', 'aac', '-shortest', mp4], check=True)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', mp4, '-vf', 'fps=1,scale=200:-1,tile=8x4', '-frames:v', '1', mp4.replace('.mp4', '-sheet.jpg')], check=True)

def render(pct, smp, f0, f1, step, out):
    import bpy
    from mathutils import Vector as V, Matrix
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; link = sc.collection.objects.link
    def srgb(h): return tuple(((int(h[i:i + 2], 16) / 255 + 0.055) / 1.055) ** 2.4 if int(h[i:i + 2], 16) > 10 else int(h[i:i + 2], 16) / 3294.6 for i in (1, 3, 5)) + (1,)
    mats = {}
    def mat(h, es=0.0, img=None, a=1.0):
        k = (h, es, img, a)
        if k in mats: return mats[k]
        m = bpy.data.materials.new(str(k)); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = 0.6
        b.inputs['Base Color'].default_value = srgb(h); b.inputs['Alpha'].default_value = a
        if es: b.inputs['Emission Color'].default_value = srgb(h); b.inputs['Emission Strength'].default_value = es
        if img:
            n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(os.path.join(TEX, img + '.png'), check_existing=True)
            m.node_tree.links.new(n.outputs[0], b.inputs['Base Color']); m.node_tree.links.new(n.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = es
        mats[k] = m; return m
    def obj(me, m, loc, par=None, rot=(0, 0, 0)):
        o = bpy.data.objects.new('o', me); link(o)
        if m: o.data.materials.append(m)
        o.location = loc; o.rotation_euler = rot; o.parent = par; return o
    def empty(loc=(0, 0, 0), par=None, rot=(0, 0, 0)): return obj(None, None, loc, par, rot)
    def box(sx, sy, sz, m, loc, par=None, rot=(0, 0, 0)):
        x, y, z = sx / 2, sy / 2, sz / 2; me = bpy.data.meshes.new('b')
        me.from_pydata([(a * x, b * y, c * z) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)], [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
        o = obj(me, m, loc, par, rot)
        if min(sx, sy, sz) > 0.02: bv = o.modifiers.new('b', 'BEVEL'); bv.width = min(0.06, min(sx, sy, sz) * 0.18); bv.segments = 2
        return o
    def cyl(r, h, m, loc, par=None, rot=(0, 0, 0), r2=None):
        import bmesh
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=r, radius2=r if r2 is None else r2, depth=h); me = bpy.data.meshes.new('c'); bm.to_mesh(me); bm.free()
        for p in me.polygons: p.use_smooth = len(p.vertices) == 4
        return obj(me, m, loc, par, rot)
    def ball(r, m, loc, par=None):
        import bmesh
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=r); me = bpy.data.meshes.new('s'); bm.to_mesh(me); bm.free()
        for p in me.polygons: p.use_smooth = True
        return obj(me, m, loc, par)
    def ring(R, r, m, loc, par=None, rot=(0, 0, 0)):
        vs, fs = [], []; A, B = 36, 8
        for i in range(A):
            for j in range(B):
                a, b = 2 * math.pi * i / A, 2 * math.pi * j / B; q = R + r * math.cos(b); vs.append((q * math.cos(a), q * math.sin(a), r * math.sin(b)))
                fs.append((i * B + j, ((i + 1) % A) * B + j, ((i + 1) % A) * B + (j + 1) % B, i * B + (j + 1) % B))
        me = bpy.data.meshes.new('t'); me.from_pydata(vs, [], fs)
        for p in me.polygons: p.use_smooth = True
        return obj(me, m, loc, par, rot)
    def pic(w, h, key, es, loc, par, rot=(0, 0, 0)):      # faces +z, up +y
        me = bpy.data.meshes.new('p'); me.from_pydata([(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)], [], [(0, 1, 2, 3)])
        uv = me.uv_layers.new(); [setattr(uv.data[i], 'uv', c) for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]
        return obj(me, mat('#000000', es, key), loc, par, rot)
    def swap(o, key, es=1.0): o.data.materials[0] = mat('#000000', es, key)
    def light(kind, loc, e, col=(1, 1, 1), size=1.0, aim=None):
        L = bpy.data.lights.new('l', kind); L.energy = e; L.color = col
        if kind == 'AREA': L.size = size
        elif kind == 'SUN': L.angle = 0.03
        o = bpy.data.objects.new('l', L); link(o); o.location = loc
        if aim is not None: o.rotation_euler = (V(aim) - V(loc)).to_track_quat('-Z', 'Y').to_euler()
        return o
    RINGOFF, RINGG, RINGR, RINGB = mat('#8fa3b5', 0.4), mat('#25e07a', 4.0), mat('#ff3a2a', 4.0), mat('#3f9bff', 3.0)
    YEL, GREY, DK, WHT, SKIN = mat('#f2c200'), mat('#8b9198'), mat('#15181c'), mat('#eef1f2'), mat('#d9a27c')
    # ---- the readers (front = +y of the root turned by rz: 0 looks to +y)
    def reader(x, y, z, rz, body, old=False):
        r = empty((x, y, z), None, (0, 0, rz)); top = 1.24 if old else SCR_Z - PT
        box(0.13, 0.08, top - 0.26, body, (0, -0.02, (top - 0.26) / 2), r); hd = empty((0, 0, top - 0.06), r, (math.radians(-14), 0, 0))
        box(0.24, 0.09, 0.42, body, (0, 0, -0.02), hd); box(0.20, 0.012, 0.37, DK, (0, 0.048, -0.02), hd)
        s = pic(0.165, 0.12, 'oldidle' if old else 'idle', 1.0, (0, 0.056, 0.075), hd, (math.radians(-90), math.pi, 0)); g = ring(0.05, 0.009, RINGB if old else RINGOFF, (0, 0.058, -0.095), hd, (math.radians(90), 0, 0))
        return dict(root=r, scr=s, ring=g, tap=empty((0, 0.085, -0.095), hd))
    def rd(R, key, col): swap(R['scr'], key, 1.1); R['ring'].data.materials[0] = col
    # ---- people: a rounded trunk, a ball, two legs, arms
    def person(shirt, legs, hair, card=False, term=False):
        P = dict(root=empty((0, 0, -90))); r = P['root']
        P['trunk'] = cyl(0.20, 0.62, mat(shirt), (0, 0, 1.17), r, r2=0.17); ball(0.19, mat(shirt), (0, 0, 1.46), r); cyl(0.055, 0.14, SKIN, (0, 0, 1.58), r); ball(0.125, SKIN, (0.01, 0, 1.74), r); ball(0.132, mat(hair), (-0.03, 0, 1.775), r)
        P['leg'] = [cyl(0.085, 0.9, mat(legs), (0, 0, 0), r) for _ in (0, 1)]; P['arm'] = [cyl(0.05, 1.0, mat(shirt), (0, 0, 0), r) for _ in range(4)]; P['hand'] = [ball(0.055, SKIN, (0, 0, 0), r) for _ in (0, 1)]
        P['card'] = box(0.086, 0.054, 0.003, mat('#dfe6ea', 0.15), (0, 0, -90)) if card else None
        if term: P['term'] = empty((0, 0, 0), r); box(0.09, 0.19, 0.03, DK, (0, 0, 0), P['term']); P['tscr'] = pic(0.078, 0.10, 'chk', 1.2, (0, 0.03, 0.017), P['term'])
        return P
    def bone(o, a, b): a, b = V(a), V(b); o.location = (a + b) / 2; o.rotation_euler = (b - a).to_track_quat('Z', 'Y').to_euler(); o.scale = (1, 1, (b - a).length / o['L'])
    def pose(P, loc, rz, walk=None, hands=(None, None)):
        """hands: world points for the right and left hand (None = hanging)"""
        r = P['root']; r.location = loc; r.rotation_euler = (0, 0, rz); r.scale = (1, 1, 1); inv = (Matrix.Translation(V(loc)) @ Matrix.Rotation(rz, 4, 'Z')).inverted()
        for i, sgn in enumerate((-1, 1)):
            sw = 0.0 if walk is None else 0.42 * math.sin(walk + (0 if sgn < 0 else math.pi)); P['leg'][i]['L'] = 0.9
            bone(P['leg'][i], (0, sgn * 0.09, 0.92), (0.9 * math.sin(sw), sgn * 0.09, 0.92 - 0.9 * math.cos(sw) + 0.02))
            sh = V((0, sgn * 0.21, 1.43)); h = hands[i]
            h = V((0.06 - 0.25 * math.sin(sw), sgn * 0.27, 0.90)) if h is None else inv @ V(h)
            d = h - sh; L = min(d.length, 0.62); h = sh + d.normalized() * L; mid = (sh + h) / 2; s = math.sqrt(max(0, 0.32 ** 2 - (L / 2) ** 2)); el = mid + V((-0.35, sgn * 0.35, -1)).normalized() * s
            for j, (a, b) in enumerate(((sh, el), (el, h))): o = P['arm'][i * 2 + j]; o['L'] = 1.0; bone(o, a, b)
            P['hand'][i].location = h
    def off(P): P['root'].location = (0, 0, -90)
    # ---- the tram: five parts, white with a near-black window band (LIVERY.md, no logo)
    BAND, GL = mat('#101214'), mat('#2a3a44')
    def tram(y, sgn, s=1.0, n=5):
        r = empty((0, y, 0)); r.scale = (s, s, s); L = 6.4; doors = []; W = mat('#f1f3f3')
        for i in range(n):
            x = (i - (n - 1) / 2) * (L + 0.35); e = L / 2; box(L, 2.65, 0.55, W, (x, 0, 0.48), r); box(L, 2.60, 0.42, W, (x, 0, 3.12), r); box(L, 2.3, 0.22, mat('#c9ced1'), (x, 0, 3.40), r); box(L - 0.1, 2.5, 0.06, GREY, (x, 0, FL - 0.03), r)
            has = i % 2 == 1 or n < 5 or i == 2
            for sy in (-1, 1):
                if has and sy == sgn:
                    for sx in (-1, 1): box(e - 0.72, 0.05, 2.2, BAND, (x + sx * (e + 0.72) / 2, sy * 1.29, 1.85), r); box(e - 0.95, 0.06, 1.25, GL, (x + sx * (e + 0.72) / 2, sy * 1.295, 2.0), r)
                    doors.append([box(0.70, 0.05, 2.45, GL, (x + sx * 0.35, sy * 1.30, 1.62), r) for sx in (-1, 1)] + [x])
                else: box(L, 0.05, 2.2, BAND, (x, sy * 1.29, 1.85), r); box(L - 0.4, 0.06, 1.25, GL, (x, sy * 1.295, 2.0), r)
            if i < n - 1: box(0.36, 2.3, 2.7, DK, (x + L / 2 + 0.175, 0, 1.75), r)
        for s_ in (-1, 1): x = s_ * ((n - 1) / 2 * (L + 0.35) + L / 2); box(0.9, 2.45, 2.2, BAND, (x + s_ * 0.2, 0, 2.0), r, (0, s_ * -0.18, 0)); box(1.1, 2.5, 0.75, W, (x + s_ * 0.2, 0, 0.6), r)
        return dict(root=r, doors=doors, len=n * L)
    def pose_tram(T, x, door):
        T['root'].location.x = x
        for a, b, cx in T['doors']: a.location.x = cx - 0.35 - 0.72 * door; b.location.x = cx + 0.35 + 0.72 * door
    # ---- the stop
    box(400, 200, 0.2, mat('#6f7a5b'), (0, 0, -0.16)); box(400, 4.2, 0.1, mat('#74835a'), (0, 1.7, -0.07)); PAVE, KERB = mat('#b9b4aa'), mat('#e6e3db')
    for y in TY.values():
        for s in (-1, 1): box(400, 0.07, 0.06, GREY, (0, y + s * 0.72, -0.02))
    for y0, y1, ke in ((-4.9, -1.42, -1.42), (4.82, 8.6, 4.82)):
        box(41, y1 - y0, PT, PAVE, (0, (y0 + y1) / 2, PT / 2)); box(41, 0.35, 0.02, KERB, (0, ke + (-0.2 if ke < 0 else 0.2), PT + 0.005))
    box(2.4, 14.5, 0.06, PAVE, (-20.2 - 1.6, 1.8, -0.005)); [box(0.5, 14, 0.01, KERB, (-22.75 + 1.9 * k, 1.8, 0.03)) for k in (0, 1)]
    for y, s in ((-4.4, 1), (8.1, -1)):      # shelters
        for x in (-9.5, 9.5):
            box(4.2, 1.5, 0.08, DK, (x, y + 0.3 * s, PT + 2.5)); box(4.0, 0.04, 2.0, mat('#a9c4cc', a=0.35), (x, y - 0.3 * s, PT + 1.25)); box(2.6, 0.4, 0.06, mat('#8a6a48'), (x, y + 0.05 * s, PT + 0.46)); [box(0.08, 0.08, 2.5, DK, (x + k, y - 0.3 * s, PT + 1.25)) for k in (-2, 2)]
    import random; rn = random.Random(4); x = -90
    for yy, s in ((-21, -1), (24, 1)):
        x = -95
        while x < 95: w = rn.uniform(8, 14); h = rn.uniform(9, 15); box(w - 0.1, 10, h, mat(rn.choice(['#b98a6a', '#cdb48f', '#9a6a55', '#d8cfc0', '#a9a39a'])), (x + w / 2, yy + 5 * s, h / 2)); [box(1.1, 0.1, 1.6, mat('#39454d'), (x + 1.4 + 2.2 * i, yy - 0.03 * s, 2.2 + 3 * j)) for i in range(int((w - 1.4) / 2.2)) for j in range(int(h / 3))]; x += w
    for i in range(9):
        for y in (-13.5, 16.5): tx = -52 + i * 13 + rn.uniform(-2, 2); cyl(0.16, 3, mat('#6b5140'), (tx, y, 1.5)); ball(1.9 + rn.random() * 0.6, mat('#5f8a4a'), (tx, y, 4.2))
    TA, TB = tram(TY['A'], -1), tram(TY['B'], 1)
    R1 = reader(RA[0], RA[1], PT, math.pi, YEL); R2 = reader(RB[0], RB[1], PT, 0.0, YEL)
    SUN = light('SUN', (0, 0, 50), 3.6, (1, 0.95, 0.86)); SUN.rotation_euler = (math.radians(40), 0, math.radians(28))
    # ---- the dark set
    box(30, 30, 0.1, mat('#0c0f14'), d_(0, 0, -0.05)); box(30, 0.2, 14, mat('#0a0d12'), d_(0, 5, 7)); RO = reader(*d_(0, 0, 0), math.pi, mat('#24457c'), old=True); RN = reader(*d_(GAP, 0, 0), math.pi, YEL)
    for x in (0, GAP): light('AREA', d_(x + 0.5, -1.3, 2.7), 22, (1, 0.93, 0.84), 0.7, d_(x, 0, 1.1)); light('AREA', d_(x - 0.7, 0.9, 2.2), 26, (0.6, 0.75, 1), 0.6, d_(x, 0, 1.1))
    # ---- inside the tram
    box(9, 2.5, 0.1, mat('#7d858b'), c_(0, 0, -0.05)); box(9, 2.5, 0.1, WHT, c_(0, 0, 2.25)); INW = mat('#e3e6e6')
    for s in (-1, 1):
        box(9, 0.08, 0.95, INW, c_(0, s * 1.25, 0.47)); box(9, 0.08, 0.35, INW, c_(0, s * 1.25, 2.05)); [box(0.16, 0.09, 1.0, INW, c_(x, s * 1.25, 1.4)) for x in (-4, -2.4, -0.8, 0.8, 2.4, 4)]
        for x in (1.9, 2.9, 3.8, -2.2): box(0.45, 0.85, 0.12, mat('#35505f'), c_(x, s * 0.78, 0.46)); box(0.1, 0.85, 0.75, mat('#35505f'), c_(x + 0.25, s * 0.78, 0.85))
    for x in (-1.6, 1.25): cyl(0.018, 2.2, mat('#f2c200'), c_(x, 0.42, 1.1))
    box(0.1, 2.5, 2.3, INW, c_(4.5, 0, 1.1)); light('AREA', c_(0.2, 0, 2.15), 60, (1, 0.97, 0.92), 2.2, c_(0.2, 0, 0)); box(60, 0.2, 9, mat('#8aa06c', 0.5), c_(0, 9, 1)); box(60, 0.2, 9, mat('#a9b79a', 0.5), c_(0, -9, 1))
    # ---- the table with the vote
    box(3, 3, 0.1, mat('#3a2a20'), t_(0, 0, -0.05)); SL = pic(0.17, 0.238, 'slip', 0.05, t_(0, 0.115, 0.004), None, (0, 0, 0.05)); VR = [ring(0.026, 0.0055, RINGOFF, t_((i - 2) * 0.071, -0.075, 0.007)) for i in range(5)]
    [cyl(0.031, 0.005, DK, t_((i - 2) * 0.071, -0.075, 0.0025)) for i in range(5)]
    light('AREA', t_(0.35, 0.3, 1.1), 11, (1, 0.86, 0.68), 0.35, t_(0, 0, 0)); light('AREA', t_(-0.9, 0.7, 0.8), 6, (0.6, 0.72, 1), 0.5, t_(0, 0, 0))
    # ---- the two trips: a small model of the line, two toy trams side by side
    box(6, 6, 0.1, mat('#dfe3d6'), m_(0, 0, -0.05)); toys, dots = [], []
    for i, x in enumerate((-0.17, 0.17)):
        box(0.05, 1.9, 0.01, mat('#3a4650'), m_(x, 0, 0.004)); T = tram(0, 1, 0.034, 3); T['root'].rotation_euler = (0, 0, math.pi / 2); toys.append((T, x))
        for j, (y, miss) in enumerate(((-0.62, 0), (-0.04, 0), (0.06, i == 0), (0.62, 0))): dots.append((ring(0.034, 0.008, RINGOFF, m_(x + (-0.10 if i == 0 else 0.10), y, 0.012)), i, j, y, miss))
    [box(0.62, 0.16, 0.008, mat('#c4c0b4'), m_(0, y, 0.0)) for y in (-0.62, 0.01, 0.62)]
    [pic(0.31, 0.103, 'kr', 0.05, m_(x * 1.05, 0.83, 0.075), None, (math.radians(62), 0, 0)) for x in (-0.17, 0.17)]
    light('AREA', m_(1.2, -1.0, 2.2), 65, (1, 0.94, 0.84), 0.5, m_(0, 0, 0))
    # ---- people
    MAN = person('#3b6ea5', '#2b2f38', '#4a3524', card=True); INS = person('#23272e', '#23272e', '#2a2420', term=True); OTH = [person('#b5573f', '#444', '#222'), person('#7a8f56', '#3a3a44', '#8a6a3a')] if False else [person('#b5573f', '#44474d', '#222222'), person('#7a8f56', '#3a3a44', '#8a6a3a')]
    # ---- world, camera, render
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']
    cd = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cd); link(co); sc.camera = co; cd.sensor_width = 36; cd.dof.use_dof = True; cd.clip_start = 0.02; cd.clip_end = 500
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = smp; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 3; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.08; sc.cycles.use_light_tree = False; sc.render.threads_mode = 'FIXED'; sc.render.threads = int(os.environ.get('BT', '2'))
    sc.render.use_persistent_data = True; sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1080, 1920, pct; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    HX = lambda R, k=0.0: tuple(R['tap'].matrix_world.translation + (R['tap'].matrix_world.to_3x3() @ V((0, 1, 0))) * k)
    io = lambda t, a, b: cam.e_io(cam.rm(t, a, b))
    def tapping(R, t, beep, rest, rel=0.45):
        """the hand point: from rest to the ring at the beep, a short hold, back"""
        k = io(t, beep - 0.42, beep - 0.03) - io(t, beep + rel, beep + rel + 0.4); p = V(HX(R, 0.03)); return tuple(V(rest).lerp(p, k)), k
    def card_at(hand, R=None, k=0.0, flat=None):
        c = MAN['card']
        if hand is None: c.location = (0, 0, -90); return
        c.location = hand
        c.rotation_euler = (R['tap'].matrix_world.to_3x3() @ Matrix.Rotation(math.radians(-90), 3, 'X')).to_euler() if R else (flat or (0, 0, 0))
    def man(t, loc, rz, R=None, hand=None, walk=None, k=0):
        pose(MAN, loc, rz, walk, (hand, None)); bpy.context.view_layer.update()
        if hand: h = MAN['hand'][0].matrix_world.translation; f = (V(HX(R, 0.0)) - V(h)).normalized() * 0.055 if R else V((0, 0, 0)); card_at(tuple(h + f + V((0, 0, 0.03))), R)
        else: card_at(None)
    def frame(t):
        sid = next(k for k, a, b in SEG if a <= t < b); bg.inputs[0].default_value = (0.42, 0.62, 0.92, 1); bg.inputs[1].default_value = 0.75; SUN.data.energy = 3.6; sc.view_settings.exposure = -0.35
        off(MAN); off(INS); [off(o) for o in OTH]; card_at(None); rd(R1, 'idle', RINGOFF); rd(R2, 'idle', RINGOFF); pose_tram(TA, 0, 1); pose_tram(TB, 60, 0)
        SUN.rotation_euler[2] = math.radians(152 if sid == 'tap' else 28)      # platform B faces the other way: its reader is lit in the draft too
        if sid in ('oldnew', 'insp', 'vote', 'price'): SUN.data.energy = 0; bg.inputs[1].default_value = {'oldnew': 0.02, 'insp': 0.45, 'vote': 0.03, 'price': 0.35}[sid]; sc.view_settings.exposure = 0.0
        A_ST = (RA[0] - 0.12, RA[1] - 0.66, PT); UP = math.pi / 2
        if sid == 'hook':
            rest = (RA[0] + 0.22, RA[1] - 0.32, PT + 1.0); h, k = tapping(R1, t, C['hookBeep'], rest, 1.4); man(t, (RA[0] + 0.40, RA[1] - 0.50, PT), UP + 0.45, R1, h)
            if t >= C['hookBeep']: rd(R1, 'out', RINGB)
        elif sid == 'board':
            w = cam.rm(t, C['boardWalk'], 4.75); rest = (RA[0] + 0.1, RA[1] - 0.4, PT + 0.95); h, k = tapping(R1, t, C['boardTap'], rest, 0.25); door = (0.0 + 3.375 + 3.375, 0)
            if t >= C['boardTap']: rd(R1, 'in', RINGG)
            if w <= 0: man(t, A_ST, UP, R1, h)
            else:
                P0, P1, P2 = V(A_ST), V((4.7, -3.6, PT)), V((6.75, -0.6, FL)); u = 0.18 * w + 0.82 * w * w if w < 1 else 1; q = (1 - u) ** 2 * P0 + 2 * u * (1 - u) * P1 + u * u * P2; dv = 2 * (1 - u) * (P1 - P0) + 2 * u * (P2 - P1)
                man(t, tuple(q), math.atan2(dv.y, dv.x), walk=(t - C['boardWalk']) * 9.5)
            pose(OTH[0], (9.6, -3.1, PT), 2.6)
        elif sid == 'change':
            pose_tram(TA, 6 + 26 * cam.e_in(cam.rm(t, 4.4, 8.2)) * 1.6, 0); pose_tram(TB, 1.5, 1); u = (t - 4.9) / 2.1; y = -1.6 + 3.1 * u; man(t, (-21.8, y, 0.02), UP, walk=(t - 4.9) * 9.0)
        elif sid == 'tap':
            pose_tram(TB, 1.5, 1); pose_tram(TA, 70, 0); st = (RB[0] + 0.12, RB[1] + 0.66, PT); rest = (RB[0] - 0.12, RB[1] + 0.42, PT + 1.0); h, k = tapping(R2, t, C['tapBeep'], rest, 1.0); man(t, st, -UP, R2, h); pose(OTH[1], (3.2, 5.9, PT), 0.4)
        elif sid == 'oldnew':
            for R, b, key, col in ((RO, C['oldBeep'], 'oldok', RINGG), (RN, C['newBeep'], 'out', RINGB)):
                rd(R, 'oldidle' if R is RO else 'idle', RINGB if R is RO else RINGOFF)
                if t >= b: rd(R, key, col)
            R, b, x = (RO, C['oldBeep'], 0.0) if t < C['toNew'] + 0.35 else (RN, C['newBeep'], GAP); p0 = V(d_(x + (-0.30 if x == 0 else 0.42), -0.75, 0.75)); k = io(t, b - 0.55, b - 0.03) - io(t, b + 0.35, b + 0.85); p = p0.lerp(V(HX(R, 0.01)), k)
            if k > 0.001: card_at(tuple(p), R)
        elif sid == 'insp':
            sw = 0.004 * math.sin(t * 9); pose(INS, c_(0.82, 0.03 + sw, 0), math.pi, None, (c_(0.42, 0.0, 1.33), None)); pose(MAN, c_(-0.42, 0.10 + sw, 0), 0.0, None, (c_(0.02, -0.12, 1.30), None)); bpy.context.view_layer.update()
            T = INS['term']; T.location = INS['root'].matrix_world.inverted() @ V(c_(0.40, 0.0, 1.40)); T.rotation_euler = (math.radians(38), 0, math.radians(90)); swap(INS['tscr'], 'red' if t >= C['red'] else 'chk', 1.4); k = io(t, 14.3, C['red'] - 0.1); card_at(tuple(V(c_(0.06, -0.12, 1.34)).lerp(V(c_(0.33, -0.05, 1.37)), k)), None, 0, (0.3, 0.7, 0)); pose(OTH[0], c_(1.95, 0.75, -0.42), math.pi)
        elif sid == 'vote':
            for i, r in enumerate(VR):
                m = RINGOFF
                if t >= C['green'] + 0.16 * i and i < 2: m = RINGG
                if t >= C['redv'] + 0.14 * (i - 2) and i >= 2: m = RINGR
                r.data.materials[0] = m
        elif sid == 'price':
            u = cam.e_io(cam.rm(t, C['trip'], C['trip'] + 2.1)); y = -0.62 + 1.24 * u
            for T, x in toys: T['root'].location = m_(x, y - 0.0, 0.01)
            for r, i, j, dy, miss in dots: r.data.materials[0] = (RINGR if miss else RINGG) if y >= dy - 0.01 else RINGOFF
        elif sid == 'tip':
            b = C['tip1'] if t < (C['tip1'] + C['tip2']) / 2 else C['tip2']; rest = (RA[0] - 0.02, RA[1] - 0.36, PT + 1.05); h, k = tapping(R1, t, b, rest, 0.12); man(t, A_ST, UP, R1, h)
            if t >= C['tip1']: rd(R1, 'out', RINGB)
            if t >= C['tip2']: rd(R1, 'in', RINGG)
        elif sid == 'send': rd(R1, 'in', RINGG); pose_tram(TA, 40 * cam.e_in(cam.rm(t, C['go'], 31.6)) , 1 - cam.rm(t, 25.9, C['go']))
    def shake(t, i): return math.sin(t * 1.3 + i) * 0.6 + math.sin(t * 2.9 + i * 2.1) * 0.3
    os.makedirs(out, exist_ok=True)
    for f in range(f0, f1, step):
        p = os.path.join(out, '%05d.png' % f)
        if os.path.exists(p): continue
        t = f / FPS; bpy.context.view_layer.update(); frame(t); loc, tgt, lens, fs, foc, s = cam.at(CAMS, t); loc = V(loc) + V([0.035 * s * shake(t, i) for i in (1, 2, 3)]); tgt = V(tgt)
        co.location = loc; co.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler(); cd.lens = lens; cd.dof.aperture_fstop = fs; cd.dof.focus_distance = (V(foc) - loc).length
        sc.render.filepath = p; bpy.ops.render.render(write_still=True)
if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'tex': tex()
    elif a[0] == 'join': join(a[1], int(a[2]), a[3])
    else: render(int(a[0]), int(a[1]), int(a[2]), int(a[3]), int(a[4]), a[5])
