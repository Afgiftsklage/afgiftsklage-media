"""pipeline3d/humans/test/bench.py: fixed test shots for how our people move (22 Dec 2026).

One small stage per everyday move (walk and stop, take a card out, tap a phone, hand a card over, sit down, stand up,
wait in a queue, scan a ticket, tap a reader). The stage (people, props, marks, camera) is fixed; a VARIANT is one way
of moving through it. 'old' = what a video thread does today with the kit's calls (eased 0..1 parameters into
hold_card / sit / pose, as Reels 20-26 do). New ways register under another name and are measured and filmed on the
same stage, so two variants can be compared number by number and side by side.

    AFK_HUMANS=/tmp/hum/humans.blend ~/bpyenv/bin/python -I bench.py list
    ... bench.py measure <shot> <variant>        scores (motion_score) -> /tmp/bench/<variant>/<shot>.json, table on stdout
    ... bench.py clip <shot> <variant>           /tmp/bench/<shot>_<variant>.mp4 (workbench, 24 fps, 540x720) + scores
    ... bench.py strip <shot> <variant>          contact sheet of that clip's frames -> /tmp/bench/<variant>/<shot>_strip.jpg
    ... bench.py compare <shot> <a> <b>          both variants side by side with a label under each, one mp4
    ... bench.py all <variant> [shots...]        clip + scores + strip for every shot -> /tmp/bench/<variant>/
    ... bench.py table <variant> [variant_b]     the score table of what has been measured (old vs real, or a vs b)
    ... bench.py rescore <variant> [shots...]    score the saved joints again after motion_score changed (no posing)
    ... bench.py dry <variant> [shots...]        pose 7 frames of each shot: does the variant run at all?
Options: --every N (strip: every Nth frame, default 4), --cols N, --tile W (strip tile width px), --alive X (finger
life 0..1; default per shot), --fast (no per-frame skin checks), --frames a:b (clip / measure only that frame range).
One process poses each frame once and both renders and records it. Never run two of these at once on the cloud box.

A new variant (another agent's file test/bench_<anything>.py is loaded automatically; or test/moves_<shot>.py with a
function named like the variant):

    import bench
    @bench.register('take_card', 'mocap')
    def take_card_mocap(S):                 # S = the staged shot: S.figs['her'], S.props, S.mark, S.dur, S.cam
        her = S.figs['her']
        def pose(t): ...                    # pose every figure for time t (seconds); bench updates the view layer
        return pose                         # may also set S.dur, S.cam, S.alive
A new shot: @bench.stage('name') def _(S): build people and props with S.cast() / S.seat() / S.pole(), set S.mark,
S.dur, S.cam = bench.cam34(...). Stages build on a flat floor at z = 0; people face +x at face 0.
"""
import sys, os, math, json, time, glob, subprocess, importlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..')); sys.path.insert(0, HERE)
sys.modules.setdefault('bench', sys.modules[__name__])          # plugins `import bench` and get THIS module, not a second copy
import bpy
from mathutils import Vector
import human, motion_score, face as hface

OUT = os.environ.get('BENCH_OUT', '/tmp/bench')
FPS = 24
RES = (540, 720)
STAGES = {}          # shot -> stage function(S)
MOVES = {}           # (shot, variant) -> function(S) -> pose(t)
SHOTS = ['walk_stop_turn', 'take_card', 'sit_down', 'stand_up', 'phone_tap', 'handover', 'queue_idle', 'scan', 'tap_reader']

# ---------- the small helpers every Reel's shots.py has ----------
def clamp(u, a=0.0, b=1.0): return max(a, min(b, u))
def lerp(a, b, u): return a + (b - a) * u
def rm(t, a, b): return clamp((t - a) / (b - a)) if b != a else (1.0 if t >= a else 0.0)
def eo(u): return 1 - (1 - u) ** 3                     # ease out
def eio(u): return 3 * u * u - 2 * u * u * u           # ease in-out
def R(d): return math.radians(d)

def path_dist(fn, a, t, step=1 / 48):
    """distance walked along fn(u) from a to t: drives the mocap walk phase (as Reel 24 does)"""
    if t <= a: return 0.0
    d = 0.0; u = a; p = fn(a)
    while u < t:
        u2 = min(u + step, t); q = fn(u2); d += (Vector(q) - Vector(p)).length; p = q; u = u2
    return d

def walk_to(a, b, t, t0, speed=1.25, ramp=0.3):
    """a straight walk a -> b that starts at t0: (loc, walk_k, dist, t_arrive). Speed ramps in and out over <ramp> s
    (the gait blends with it), as the Reels' walk helper does."""
    a = Vector(a); b = Vector(b); L = (b - a).length; T = L / speed + ramp
    def s(u):                                             # distance at time u: trapezoid speed
        u = clamp(u - t0, 0.0, T)
        if u < ramp: return 0.5 * speed * u * u / ramp
        if u > T - ramp: return L - 0.5 * speed * (T - u) ** 2 / ramp
        return speed * (u - 0.5 * ramp)
    d = s(t); k = rm(t, t0, t0 + ramp) * (1 - rm(t, t0 + T - ramp, t0 + T))
    return a.lerp(b, d / L if L > 0 else 0.0), k, d, t0 + T


# ---------- registry ----------
def stage(shot):
    def deco(fn): STAGES[shot] = fn; return fn
    return deco

def register(shot, variant):
    """@bench.register('sit_down', 'mocap') def moves(S): ... return pose"""
    def deco(fn): MOVES[(shot, variant)] = fn; return fn
    return deco

def _plugins():
    for p in sorted(glob.glob(os.path.join(HERE, 'bench_*.py'))):
        name = os.path.basename(p)[:-3]
        if name not in sys.modules: importlib.import_module(name)

def _moves(shot, variant):
    if (shot, variant) in MOVES: return MOVES[(shot, variant)]
    try:
        mod = importlib.import_module('moves_' + shot)
        if hasattr(mod, variant): return getattr(mod, variant)
    except ImportError: pass
    raise SystemExit('no variant %r for shot %r. Known: %s' % (variant, shot, ', '.join('%s/%s' % k for k in sorted(MOVES))))


class Shot:
    """a staged shot. figs: name -> figure dict (human.build); props: name -> [objects that play that one thing];
    mark: named points and times of the stage; cam: dict(loc, look, lens) (loc / look may be functions of t)."""
    def __init__(self, name, variant):
        self.name = name; self.variant = variant; self.figs = {}; self.props = {}; self.mark = {}
        self.dur = 6.0; self.cam = None; self.pose = None; self.alive = 0.0; self.fps = FPS

    def cast(self, name, char, tints=None, inspector=False):
        P = human.build(name, char, 'real', tints=tints or {}); human.tune_poles(P)
        if inspector: human.dress_inspector(P, 'bus')
        self.figs[name] = P
        return P

    def seat(self, at, face=0.0, name='seat'):
        """a bus seat: cushion top at z = 0.49, back rest behind. at = (x, y) of the cushion centre; face = the way a
        sitter looks. Returns the world point to give human.sit() (on the cushion, under the hips)."""
        c, s = math.cos(face), math.sin(face); x, y = at
        box(name + '_cushion', (0.44, 0.46, 0.10), (x, y, 0.44), '#3b4a63', rot=face)
        box(name + '_base', (0.36, 0.40, 0.39), (x, y, 0.195), '#5b5f66', rot=face)
        box(name + '_back', (0.08, 0.46, 0.62), (x - c * 0.25, y - s * 0.25, 0.75), '#3b4a63', rot=face)
        return Vector((x - c * 0.04, y - s * 0.04, 0.49))

    def pole(self, at, face=0.0, name='pole'):
        """a check-in pole: a post with a reader at 1.1 m whose screen looks along <face>. Returns the world point on
        the reader's screen."""
        c, s = math.cos(face), math.sin(face); x, y = at
        box(name + '_post', (0.06, 0.06, 1.25), (x, y, 0.625), '#c9ccd1')
        box(name + '_reader', (0.05, 0.14, 0.20), (x + c * 0.05, y + s * 0.05, 1.10), '#f2c230', rot=face)
        box(name + '_screen', (0.004, 0.10, 0.08), (x + c * 0.077, y + s * 0.077, 1.13), '#1d2733', rot=face)
        return Vector((x + c * 0.08, y + s * 0.08, 1.12))

    def __iter__(self):                                   # (figures, props, pose, duration, camera)
        return iter((self.figs, self.props, self.pose, self.dur, self.cam))


def box(name, size, loc, color, rot=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=(0, 0, rot))
    o = bpy.context.active_object; o.name = name; o.scale = size
    m = bpy.data.materials.new(name); c = human._srgb(color); m.diffuse_color = (c[0], c[1], c[2], 1.0)
    o.data.materials.append(m)
    return o

def cam34(points, yaw=35.0, lens=45.0, height=1.25, pitch_to=None, margin=0.05):
    """a 3/4 camera at chest height that holds every point in <points> (world points the action reaches; give feet and
    head tops): dict(loc, look, lens). yaw = degrees round from +x (0 = looking back along -x at people who face +x)."""
    pts = [Vector(p) for p in points]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    c = (lo + hi) * 0.5; look = Vector((c.x, c.y, pitch_to if pitch_to is not None else c.z))
    d = Vector((math.cos(R(yaw)), math.sin(R(yaw)), 0.0))
    ty = 18.0 / lens * (1 - 2 * margin); tx = ty * RES[0] / RES[1]      # half-angles' tangents (sensor 36 mm on the long side)
    for k in range(15, 200):
        dist = k * 0.1; loc = Vector((c.x, c.y, 0)) + d * dist; loc.z = height
        f = (look - loc).normalized(); r = f.cross(Vector((0, 0, 1))).normalized(); u = r.cross(f)
        if all(abs((p - loc).dot(r)) <= tx * (p - loc).dot(f) and abs((p - loc).dot(u)) <= ty * (p - loc).dot(f) for p in
               [Vector((x, y, z)) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]): break
    return dict(loc=tuple(loc), look=tuple(look), lens=lens)


def cam_follow(S, fig, at, yaw=15.0, dist=4.6, lens=45.0, height=1.2, z=0.92, lead=(0.0, 0.0)):
    """a camera that stands still <dist> m from the world point <at> (where the action ends up) and pans with a
    walking figure, so a 3 m walk does not shrink the person to fit the frame: dict(loc, look, lens)"""
    loc = Vector((at[0] + math.cos(R(yaw)) * dist, at[1] + math.sin(R(yaw)) * dist, height))
    def look(t):
        p = S.figs[fig]['root'].matrix_world.translation
        return (p.x + lead[0], p.y + lead[1], z)
    return dict(loc=tuple(loc), look=look, lens=lens)


def cam_with(S, fig, yaw=-50.0, dist=3.6, lens=45.0, height=1.15, z=0.92):
    """a camera that travels along with a walking figure (same size in the frame all the way)"""
    p = lambda t: S.figs[fig]['root'].matrix_world.translation
    return dict(loc=lambda t: (p(t).x + math.cos(R(yaw)) * dist, p(t).y + math.sin(R(yaw)) * dist, height), look=lambda t: (p(t).x, p(t).y, z), lens=lens)


# ---------- scene, camera, render ----------
def _scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading
    sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'; sh.show_shadows = True; sh.shadow_intensity = 0.35
    sh.show_cavity = True; sh.cavity_type = 'BOTH'; sh.show_specular_highlight = False
    sh.curvature_ridge_factor = 2.0; sh.cavity_ridge_factor = 2.0        # light edges: a black jacket still reads
    sc.display.light_direction = (0.35, 0.45, 0.82)
    sc.render.resolution_x, sc.render.resolution_y = RES; sc.render.resolution_percentage = 100
    sc.render.fps = FPS; sc.render.film_transparent = False
    sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 92
    sc.display.render_aa = os.environ.get('BENCH_AA', 'FXAA')
    if sc.world is None: sc.world = bpy.data.worlds.new('bench_world')
    sc.world.color = (0.60, 0.63, 0.67)
    bpy.ops.mesh.primitive_plane_add(size=30.0, location=(0, 0, 0)); fl = bpy.context.active_object; fl.name = 'bench_floor'
    m = bpy.data.materials.new('bench_floor'); m.diffuse_color = (0.56, 0.58, 0.61, 1.0); fl.data.materials.append(m)
    for i in range(-6, 7):                                # floor lines every 0.5 m: a sliding foot shows against them
        for ax in (0, 1):
            sz = (12.0, 0.010, 0.001) if ax == 0 else (0.010, 12.0, 0.001)
            lc = (0, i * 0.5, 0.0006) if ax == 0 else (i * 0.5, 0, 0.0006)
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=lc); o = bpy.context.active_object; o.scale = sz; o.name = 'bench_line'
            if 'bench_line' not in bpy.data.materials: bpy.data.materials.new('bench_line').diffuse_color = (0.30, 0.32, 0.35, 1.0)
            o.data.materials.append(bpy.data.materials['bench_line'])
    cam = bpy.data.objects.new('bench_cam', bpy.data.cameras.new('bench_cam')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.sensor_width = 36.0; cam.data.clip_start = 0.1; cam.data.clip_end = 100.0
    return sc

def _cam(S, t):
    cam = bpy.context.scene.camera; c = S.cam
    loc = Vector(c['loc'](t) if callable(c['loc']) else c['loc']); look = Vector(c['look'](t) if callable(c['look']) else c['look'])
    cam.location = loc; cam.data.lens = c.get('lens', 45.0)
    cam.rotation_euler = (look - loc).to_track_quat('-Z', 'Y').to_euler()

def solids(S):
    """every mesh of the stage that an arm could go through: not the people, not the floor"""
    own = {id(o) for P in S.figs.values() for o in P['own']}
    return [o for o in bpy.context.scene.objects if o.type == 'MESH' and id(o) not in own and not o.name.startswith(('bench_floor', 'bench_line'))]

def setup(shot, variant='old', alive=None):
    """build the stage and the variant's moves: a Shot with figs, props, pose(t), dur, cam (also unpacks as that tuple)"""
    _plugins()
    if shot not in STAGES: raise SystemExit('no shot %r. Known: %s' % (shot, ', '.join(STAGES)))
    _scene()
    S = Shot(shot, variant); STAGES[shot](S)
    pose = _moves(shot, variant)(S)
    if pose is not None: S.pose = pose
    if alive is not None: S.alive = alive
    human.ALIVE = S.alive
    if variant != 'old': import clear; S.pose = clear.keep(S.pose, S.figs, S.dur, things=solids(S))      # arms don't go through their owner or a thing
    return S

def _dirs(shot, variant):
    d = os.path.join(OUT, variant); os.makedirs(d, exist_ok=True)
    fr = os.path.join(OUT, 'frames', '%s_%s' % (shot, variant)); os.makedirs(fr, exist_ok=True)
    return d, fr

def run(shot, variant, render=True, mesh=True, alive=None, frames=None):
    """pose every frame once; record it (motion_score) and, with render, write its picture. Returns the report."""
    t0 = time.time(); S = setup(shot, variant, alive); sc = bpy.context.scene
    d, fr = _dirs(shot, variant)
    n = int(round(S.dur * FPS)); a, b = frames or (0, n)
    rec = motion_score.Recorder(S.figs, FPS, props=S.props, mesh=mesh, ground=getattr(S, 'ground', None))
    t_pose = t_rend = t_rec = 0.0; t_build = time.time() - t0
    if render:
        for f in glob.glob(os.path.join(fr, 'f*.jpg')): os.remove(f)
    for f in range(a, b):
        t = f / FPS; t1 = time.time()
        S.pose(t); bpy.context.view_layer.update(); t2 = time.time()
        rec.add(t); t3 = time.time()
        if render:
            _cam(S, t); sc.render.filepath = os.path.join(fr, 'f%04d.jpg' % f); bpy.ops.render.render(write_still=True)
        t4 = time.time(); t_pose += t2 - t1; t_rec += t3 - t2; t_rend += t4 - t3
        if f % 24 == 0: print('  %s/%s frame %d/%d  pose %.2f rec %.2f render %.2f s' % (shot, variant, f, b, t2 - t1, t3 - t2, t4 - t3), flush=True)
    rep = rec.report(); k = max(b - a, 1)
    rep.update(shot=shot, variant=variant, dur=S.dur, alive=S.alive,
               s_per_frame={'pose': round(t_pose / k, 3), 'record': round(t_rec / k, 3), 'render': round(t_rend / k, 3) if render else None,
                            'build_s': round(t_build, 1), 'total_s': round(time.time() - t0, 1)})
    json.dump(rep, open(os.path.join(d, shot + '.json'), 'w'), indent=1, default=_js)
    rec.save(os.path.join(d, shot + '_track.npz'))
    if render and frames is None: _mp4(fr, os.path.join(OUT, '%s_%s.mp4' % (shot, variant)))
    return rep

def _js(o):
    try: return float(o)
    except Exception: return str(o)

def _mp4(frames_dir, out, pattern='f%04d.jpg'):
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', os.path.join(frames_dir, pattern),
                    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20', '-threads', '2', out], check=True)
    return out

def _font(size):
    from PIL import ImageFont
    try: return ImageFont.load_default(size=size)
    except TypeError: return ImageFont.load_default()

def strip(shot, variant, every=4, cols=8, tile=360, out=None):
    """contact sheet of a rendered clip: every <every>th frame, <cols> across, frame number and time on each tile"""
    from PIL import Image, ImageDraw
    d, fr = _dirs(shot, variant); fs = sorted(glob.glob(os.path.join(fr, 'f*.jpg')))[::every]
    if not fs: raise SystemExit('no frames for %s/%s: run clip first' % (shot, variant))
    th = int(tile * RES[1] / RES[0]); rows = (len(fs) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * tile, rows * th + 34), (240, 240, 240)); dr = ImageDraw.Draw(sheet); fn = _font(20)
    dr.text((8, 6), '%s / %s   every %d frames at %d fps' % (shot, variant, every, FPS), fill=(20, 20, 20), font=fn)
    for i, p in enumerate(fs):
        im = Image.open(p).convert('RGB').resize((tile, th), Image.LANCZOS); x = (i % cols) * tile; y = 34 + (i // cols) * th
        sheet.paste(im, (x, y)); f = int(os.path.basename(p)[1:5])
        dr.text((x + 6, y + 4), 'f%d  %.2f s' % (f, f / FPS), fill=(15, 15, 15), font=fn)
    out = out or os.path.join(d, shot + '_strip.jpg'); sheet.save(out, quality=86)
    return out

def compare(shot, a, b, out=None):
    """two variants side by side, a label under each -> one mp4 (renders a variant that has no frames yet)"""
    from PIL import Image, ImageDraw
    frs = []
    for v in (a, b):
        d, fr = _dirs(shot, v)
        if not glob.glob(os.path.join(fr, 'f*.jpg')): run(shot, v)
        frs.append(sorted(glob.glob(os.path.join(fr, 'f*.jpg'))))
    tmp = os.path.join(OUT, 'frames', '%s_%s_vs_%s' % (shot, a, b)); os.makedirs(tmp, exist_ok=True)
    for f in glob.glob(os.path.join(tmp, 'c*.jpg')): os.remove(f)
    fn = _font(26); n = max(len(frs[0]), len(frs[1])); W, H = RES
    for i in range(n):
        im = Image.new('RGB', (2 * W + 8, H + 44), (24, 24, 26)); dr = ImageDraw.Draw(im)
        for k, (v, fl) in enumerate(zip((a, b), frs)):
            im.paste(Image.open(fl[min(i, len(fl) - 1)]).convert('RGB'), (k * (W + 8), 0))
            dr.text((k * (W + 8) + 12, H + 8), '%s: %s' % (shot, v), fill=(240, 240, 240), font=fn)
        im.save(os.path.join(tmp, 'c%04d.jpg' % i), quality=92)
    return _mp4(tmp, out or os.path.join(OUT, '%s_%s_vs_%s.mp4' % (shot, a, b)), 'c%04d.jpg')

def table(variant, other=None, shots=None):
    """the measured scores of a variant as text: per shot and figure, value against the band and against real capture
    (or against a second variant). Reads /tmp/bench/<variant>/<shot>.json."""
    rows = []
    for shot in shots or SHOTS + sorted(set(s for s, _ in MOVES) - set(SHOTS)):
        p = os.path.join(OUT, variant, shot + '.json')
        if not os.path.exists(p): continue
        r = json.load(open(p)); o = None
        if other and os.path.exists(os.path.join(OUT, other, shot + '.json')): o = json.load(open(os.path.join(OUT, other, shot + '.json')))
        rows.append('== %s  (%d frames, pose %.2f + record %.2f + render %s s/frame)  FAIL: %s' % (shot, r['frames'], r['s_per_frame']['pose'],
                    r['s_per_frame']['record'], r['s_per_frame']['render'], ', '.join(r['fail']) or 'none'))
        rows.append('   %-8s %-18s %9s %9s  %-13s %s' % ('figure', 'metric', variant, other or '', 'band', 'real lo / med / hi'))
        for fig, fr_ in r['figs'].items():
            for k, v in fr_['metrics'].items():
                if v['ok'] is None: continue
                ov = o['figs'].get(fig, {}).get('metrics', {}).get(k, {}).get('value') if o else None
                lo, hi = v['band']; F = motion_score._fmt
                rows.append('   %-8s %-18s %9s %9s  %-13s %-22s %s' % (fig[:8], k, F(v['value']), F(ov) if o else '', '%s..%s' % ('' if lo is None else F(lo), '' if hi is None else F(hi)),
                            ' / '.join(F(x) for x in v['real'][:3]) if v.get('real') else '-', '' if v['ok'] else 'FAIL'))
        for k, v in r.get('metrics', {}).items():
            if v['ok'] is not None: rows.append('   %-8s %-18s %9s %9s  ..%-11s %-22s %s' % ('props', k, motion_score._fmt(v['value']), '', motion_score._fmt(v['band'][1]), '-', '' if v['ok'] else 'FAIL'))
    return '\n'.join(rows)


# =====================================================================================================================
# the stages. People stand on z = 0 and face +x at face 0. Marks are world points / angles the moves aim at.
# =====================================================================================================================
def _stand_pts(*xy, top=1.85):
    out = []
    for x, y in xy: out += [(x - 0.35, y - 0.35, 0.0), (x + 0.35, y + 0.35, top)]
    return out

@stage('walk_stop_turn')
def _(S):
    """she walks 3 m along +x, stops at a check-in pole that stands to her left, turns 90 degrees to face its reader"""
    S.cast('her', 'pax_f', {'sweater': '#f6c419', 'pants': '#283040'})
    S.mark = dict(a=Vector((-3.0, 0, 0)), b=Vector((0, 0, 0)), reader=S.pole((0.0, 0.62), face=R(-90)), face1=R(90))
    S.dur = 6.0; S.cam = cam_follow(S, 'her', (0, 0.25), yaw=12, dist=4.3, lead=(0, 0.25))

@stage('take_card')
def _(S):
    """she stands opposite the inspector (1.1 m), takes her card out (trouser pocket / bag side) and shows it to him"""
    S.cast('her', 'pax_f', {'sweater': '#f6c419', 'pants': '#283040'}); S.cast('insp', 'insp_b', inspector=True)
    human.add_card(S.figs['her'], 'r', color='#e8c35a'); S.props['card'] = [S.figs['her']['card']]
    S.mark = dict(her=Vector((0, 0, 0)), insp=Vector((1.1, 0, 0)))
    S.dur = 5.0; S.cam = cam34(_stand_pts((0, 0), (1.1, 0)), yaw=-58, lens=50)

@stage('phone_tap')
def _(S):
    """he stands, brings his phone from the pocket up to reading height, taps twice with the thumb, puts it away"""
    S.cast('him', 'pax_m', {'shirt': '#3f6ea8'}); human.add_phone(S.figs['him'], 'r'); S.props['phone'] = [S.figs['him']['ph']]
    S.mark = dict(him=Vector((0, 0, 0)), taps=(2.4, 3.0))
    S.dur = 6.0; S.alive = 1.0; S.cam = cam34(_stand_pts((0, 0)), yaw=-35, lens=50)

@stage('handover')
def _(S):
    """passenger gives her card to the inspector (1 m apart); he takes it, looks at it, gives it back"""
    her = S.cast('her', 'pax_f', {'sweater': '#f6c419', 'pants': '#283040'}); insp = S.cast('insp', 'insp_b', inspector=True)
    human.add_card(her, 'r', color='#e8c35a'); human.add_card(insp, 'r', color='#e8c35a')
    S.props['card'] = [her['card'], insp['card']]         # one card, played by two objects: it must never jump
    S.mark = dict(her=Vector((0, 0, 0)), insp=Vector((1.0, 0, 0)))
    S.dur = 8.0; S.cam = cam34(_stand_pts((0, 0), (1.0, 0)), yaw=-60, lens=50)

@stage('sit_down')
def _(S):
    """she walks 1.6 m up to a bus seat, turns and sits"""
    S.cast('her', 'old_f')
    seat = S.seat((0.0, 0.0), face=0.0)
    S.mark = dict(seat=seat, a=Vector((1.9, 0.5, 0)), front=Vector((0.42, 0.0, 0)))
    S.dur = 6.5; S.cam = cam34(_stand_pts((1.9, 0.5), (0.0, 0.0)) + [(-0.4, 0, 0)], yaw=-52, lens=45)

@stage('stand_up')
def _(S):
    """she sits on a bus seat, stands up and takes a step away"""
    S.cast('her', 'pax_f', {'sweater': '#f6c419', 'pants': '#283040'})
    seat = S.seat((0.0, 0.0), face=0.0)
    S.mark = dict(seat=seat, front=Vector((0.42, 0.0, 0)), away=Vector((1.25, 0.0, 0)))
    S.dur = 5.0; S.cam = cam34(_stand_pts((1.25, 0.0), (0.0, 0.0)) + [(-0.4, 0, 0)], yaw=-52, lens=45)

@stage('queue_idle')
def _(S):
    """three people wait in a queue for 8 s"""
    S.cast('her', 'pax_f', {'sweater': '#f6c419', 'pants': '#283040'}); S.cast('him', 'pax_m', {'shirt': '#3f6ea8'}); S.cast('old', 'old_f')
    human.add_phone(S.figs['him'], 'r'); S.props['phone'] = [S.figs['him']['ph']]
    S.mark = dict(her=Vector((0.9, 0.05, 0)), him=Vector((0.0, -0.06, 0)), old=Vector((-0.95, 0.04, 0)))
    S.dur = 8.0; S.alive = 1.0; S.cam = cam34(_stand_pts((0.9, 0), (0, 0), (-0.95, 0)), yaw=-48, lens=45)

@stage('scan')
def _(S):
    """a seated passenger shows his phone; the standing inspector scans it with the handheld and reads the result"""
    him = S.cast('him', 'pax_m', {'shirt': '#3f6ea8'}); insp = S.cast('insp', 'insp_b', inspector=True)
    human.add_phone(him, 'r'); human.add_scanner(insp, 'l')       # his left hand is the camera side
    S.props['phone'] = [him['ph']]; S.props['scanner'] = [insp['scanner']]
    seat = S.seat((0.0, 0.0), face=0.0)
    S.mark = dict(seat=seat, insp=Vector((1.12, -0.16, 0)), insp_face=R(172))
    S.dur = 7.0; S.cam = cam34(_stand_pts((1.12, -0.16)) + [(-0.4, -0.3, 0), (0.2, 0.3, 1.4)], yaw=-64, lens=50)

@stage('tap_reader')
def _(S):
    """she walks up to a check-in pole, taps her card on the reader and walks on"""
    her = S.cast('her', 'pax_f', {'sweater': '#f6c419', 'pants': '#283040'}); human.add_card(her, 'r', color='#e8c35a')
    S.props['card'] = [her['card']]
    S.mark = dict(a=Vector((-1.6, 0, 0)), stop=Vector((0, 0, 0)), b=Vector((1.6, 0, 0)), reader=S.pole((0.36, -0.50), face=R(155)))
    S.dur = 6.5; S.cam = cam_follow(S, 'her', (0.2, -0.2), yaw=-14, dist=5.0, lead=(0.0, -0.2))


# =====================================================================================================================
# variant 'old': the best a video thread does today. Eased 0..1 parameters into the kit's calls, the mocap walk by
# distance, eyes aimed with face.life, the head with look(): the way Reels 20 / 22 / 24 / 26 are written. Not sabotaged:
# eyes lead the head by a few frames, the arm ramps in over ~0.5 s, gaits blend over 0.3 s, as HUMANS.md asks.
# =====================================================================================================================
def _eyes(P, t, at, **kw):
    hface.life(P, t, look_at=Vector(at), **kw)

@register('walk_stop_turn', 'old')
def _(S):
    her = S.figs['her']; M = S.mark
    T_ARR = walk_to(M['a'], M['b'], 0.0, 0.4)[3]
    def pose(t):
        loc, k, d, _ = walk_to(M['a'], M['b'], t, 0.4)
        turn = eio(rm(t, T_ARR + 0.15, T_ARR + 0.95))                       # turns on the spot to the pole
        human.pose(her, loc, M['face1'] * turn, t, walk_k=k, dist=d, arms='swing')
        lk = eio(rm(t, T_ARR + 0.6, T_ARR + 1.2))
        human.look(her, 0.22 * lk, 0.0)
        _eyes(her, t, M['reader'] if t > T_ARR + 0.05 else loc + Vector((4, 0, 1.4)), blinks=(T_ARR + 0.2,))
    return pose

@register('take_card', 'old')
def _(S):
    her, insp = S.figs['her'], S.figs['insp']; M = S.mark
    def pose(t):
        human.pose(her, M['her'], 0.0, t, arms='keep_r')
        human.pose(insp, M['insp'], R(180), t, arms='still')
        # no pocket in the kit: the card is in her hand from the first frame, resting at the waist, then comes up
        lift = eio(rm(t, 1.2, 1.9)) - 0.0
        human.hold_card(her, lift, aim=0.0)
        down = eio(rm(t, 0.5, 0.9)) * (1 - eio(rm(t, 1.5, 2.0)))            # glances at the card, then up at him
        human.look(her, 0.40 * down, 0.0)
        bpy.context.view_layer.update()
        _eyes(her, t, her['card'].matrix_world.translation if 0.4 < t < 1.6 else human.eye_world(insp), blinks=(1.55,))
        _eyes(insp, t, her['card'].matrix_world.translation if t > 1.5 else human.eye_world(her))
        human.look(insp, 0.25 * eio(rm(t, 1.7, 2.2)), 0.0)
    return pose

@register('phone_tap', 'old')
def _(S):
    him = S.figs['him']; M = S.mark
    def pose(t):
        human.pose(him, M['him'], 0.0, t, arms='keep_r')
        up = eio(rm(t, 0.8, 1.5)) * (1 - eio(rm(t, 4.4, 5.1)))              # no pocket: the phone waits low in front of him
        human.hold_phone(him, lift=0.4 * up, reach=0.0)
        tap = 0.0
        for t0 in M['taps']: tap = max(tap, math.sin(math.pi * rm(t, t0, t0 + 0.28)))
        human.thumb(him, tap=tap)
        human.look(him, 0.45 * up, -0.05 * up)
        bpy.context.view_layer.update()
        _eyes(him, t, him['ph'].matrix_world.translation if 0.7 < t < 4.6 else Vector((4, 0.5, 1.5)), reading=0.7 < t < 4.6)
    return pose

@register('handover', 'old')
def _(S):
    her, insp = S.figs['her'], S.figs['insp']; M = S.mark
    T_GIVE, T_BACK = 2.2, 5.6                                               # the card changes hands (one object hidden, the other shown)
    def pose(t):
        human.pose(her, M['her'], 0.0, t, arms='keep_r')
        human.pose(insp, M['insp'], R(180), t, arms='keep_r')
        his = T_GIVE <= t < T_BACK
        her['card'].hide_render = his; insp['card'].hide_render = not his
        # her arm: out to him, back to rest while he has it, out again to take it back
        out_h = eio(rm(t, 1.2, 1.9)) * (1 - eio(rm(t, 2.5, 3.2))) + eio(rm(t, 5.0, 5.6)) * (1 - eio(rm(t, 6.0, 6.8)))
        human.hold_card(her, out_h, aim=0.2, reach=1.15, height=0.10 * out_h)        # aimed and raised so the two hands meet as well as they can
        # his arm: out to take, down to read (lift 0.45), out again to give back
        out_i = eio(rm(t, 1.5, 2.2)) * (1 - 0.55 * eio(rm(t, 2.6, 3.3))) + 0.55 * eio(rm(t, 4.7, 5.4)) * (1 - 0) - eio(rm(t, 6.0, 6.8))
        human.hold_card(insp, clamp(out_i), aim=0.2, reach=1.15, height=-0.12 * clamp(out_i))
        read = eio(rm(t, 2.7, 3.3)) * (1 - eio(rm(t, 4.5, 5.0)))
        human.look(insp, 0.45 * read, 0.0); human.look(her, 0.12 * eio(rm(t, 1.0, 1.5)) * (1 - eio(rm(t, 2.4, 2.9))), 0.0)
        bpy.context.view_layer.update()
        card = (insp if his else her)['card'].matrix_world.translation
        _eyes(insp, t, card if 1.4 < t < 5.2 else human.eye_world(her), reading=2.8 < t < 4.6, blinks=(5.25,))
        _eyes(her, t, card if 1.0 < t < 2.4 or 5.0 < t < 5.8 else human.eye_world(insp), blinks=(2.45,))
    return pose

@register('sit_down', 'old')
def _(S):
    her = S.figs['her']; M = S.mark; seat = M['seat']
    spot = Vector((seat.x, seat.y, 0.0))                                    # human.sit() keeps the root at the seat point
    T_ARR = walk_to(M['a'], spot, 0.0, 0.3)[3]
    T_SIT = T_ARR + 1.0
    f0 = math.atan2(spot.y - M['a'].y, spot.x - M['a'].x)                   # walks facing the seat ...
    def pose(t):
        if t < T_SIT:
            loc, k, d, _ = walk_to(M['a'], spot + (M['a'] - spot).normalized() * 0.42, t, 0.3)
            # ... stops in front of it, turns round on the spot while backing the last 0.42 m to the seat point
            u = eio(rm(t, T_ARR - 0.15, T_SIT))
            loc = loc.lerp(spot, u)
            human.pose(her, loc, _turn(f0, 0.0, u), t, walk_k=k, dist=d, arms='swing')
        else:
            human.sit(her, seat, 0.0, t, floor_z=0.0, k=eio(rm(t, T_SIT, T_SIT + 1.1)), hands='lap')
        human.look(her, 0.30 * eio(rm(t, T_ARR - 0.6, T_ARR)) * (1 - eio(rm(t, T_SIT + 0.6, T_SIT + 1.4))), 0.0)
        _eyes(her, t, Vector((seat.x, seat.y, 0.5)) if t < T_SIT else Vector((4, 0.3, 1.2)), blinks=(T_SIT + 0.9,))
    return pose

def _turn(a, b, u):
    """turn from angle a to b the short way"""
    d = (b - a + math.pi) % (2 * math.pi) - math.pi
    return a + d * u

@register('stand_up', 'old')
def _(S):
    her = S.figs['her']; M = S.mark; seat = M['seat']; spot = Vector((seat.x, seat.y, 0.0))
    T_UP = 1.2; T_STAND = T_UP + 1.1
    def pose(t):
        if t < T_STAND:
            human.sit(her, seat, 0.0, t, floor_z=0.0, k=1 - eio(rm(t, T_UP, T_STAND)), hands='lap')
        else:
            loc, k, d, _ = walk_to(spot, M['away'], t, T_STAND + 0.1, speed=1.0)
            human.pose(her, loc, 0.0, t, walk_k=k, dist=d, arms='swing')
        human.look(her, 0.15 * eio(rm(t, 0.8, 1.3)) * (1 - eio(rm(t, T_STAND - 0.3, T_STAND + 0.3))), 0.0)
        _eyes(her, t, Vector((4, 0.2, 1.3)), blinks=(T_UP - 0.1,))
    return pose

@register('queue_idle', 'old')
def _(S):
    her, him, old = S.figs['her'], S.figs['him'], S.figs['old']; M = S.mark
    def pose(t):
        # the kit's two ways to wait: the Mixamo waiting clip, and the plain stance with its weight shift; one reads a phone
        human.clip(her, M['her'], 0.0, t, 'mx_idle_shift', k=1.0, t0=-3.0)
        human.pose(him, M['him'], 0.0, t, arms='keep_r')
        human.hold_phone(him, lift=0.5, reach=0.0); human.look(him, 0.5, -0.05)
        human.pose(old, M['old'], 0.0, t + 4.0, arms='still')
        look = eio(rm(t, 3.0, 3.6)) * (1 - eio(rm(t, 5.4, 6.0)))            # she looks down the road for the bus
        human.look(old, 0.0, 0.6 * look)
        bpy.context.view_layer.update()
        _eyes(him, t, him['ph'].matrix_world.translation, reading=True)
        _eyes(her, t, Vector((6, -1.5, 1.4)))
        _eyes(old, t + 4.0, Vector((5, 6, 1.4)) if 2.9 < t < 5.5 else Vector((6, 0.5, 1.2)), blinks=(2.95 + 4.0,))
    return pose

@register('scan', 'old')
def _(S):
    him, insp = S.figs['him'], S.figs['insp']; M = S.mark
    def pose(t):
        human.sit(him, M['seat'], 0.0, t, floor_z=0.0, hands='keep')
        human.relax(him, 'l'); human._lap_hand(him, 'l')
        human.pose(insp, M['insp'], M['insp_face'], t, arms='keep_l', bend=0.12 * eio(rm(t, 1.6, 2.4)) * (1 - eio(rm(t, 5.6, 6.4))))
        show = eio(rm(t, 0.6, 1.4)) * (1 - eio(rm(t, 4.6, 5.4)))            # he holds the phone out to be scanned
        human.hold_phone(him, lift=0.35 + 0.15 * show, reach=0.85 * show, look=False)
        human.look(him, 0.35 * (1 - show), 0.12 * show)
        bpy.context.view_layer.update()
        ph = him['ph'].matrix_world.translation.copy()
        up = eio(rm(t, 1.5, 2.2)) * (1 - eio(rm(t, 3.4, 4.0)))              # scanner up at the phone, then up to read the result
        rd = eio(rm(t, 3.5, 4.2)) * (1 - eio(rm(t, 5.4, 6.1)))
        _eyes(him, t, human.eye_world(insp) if 0.5 < t < 5.0 else ph, blinks=(0.55,))
        _eyes(insp, t, ph if t < 3.5 else insp['scanner'].matrix_world.translation, reading=3.6 < t < 5.4, blinks=(3.5,))
        if rd > 0.0 and t >= 3.7: human.read_scanner(insp, rd)
        else: human.hold_scanner(insp, up, target=ph)
    return pose

@register('tap_reader', 'old')
def _(S):
    her = S.figs['her']; M = S.mark
    T_ARR = walk_to(M['a'], M['stop'], 0.0, 0.2)[3]; T_GO = T_ARR + 1.9
    def pose(t):
        if t < T_GO: loc, k, d, _ = walk_to(M['a'], M['stop'], t, 0.2)
        else:
            loc, k, d, _ = walk_to(M['stop'], M['b'], t, T_GO); d += (M['stop'] - M['a']).length
        human.pose(her, loc, 0.0, t, walk_k=k, dist=d, arms='keep_r')
        tap = eio(rm(t, T_ARR - 0.25, T_ARR + 0.45)) * (1 - eio(rm(t, T_ARR + 1.15, T_ARR + 1.8)))
        human.tap_card(her, M['reader'], tap)
        human.look(her, 0.30 * tap, -0.75 * tap)
        _eyes(her, t, M['reader'] if T_ARR - 0.5 < t < T_ARR + 1.3 else loc + Vector((5, 0, 1.4)), blinks=(T_ARR + 1.35,))
    return pose


# ---------- command line ----------
def _opts(argv):
    o = dict(every=4, cols=8, tile=360, alive=None, fast=False, frames=None); rest = []
    it = iter(argv)
    for a in it:
        if a == '--every': o['every'] = int(next(it))
        elif a == '--cols': o['cols'] = int(next(it))
        elif a == '--tile': o['tile'] = int(next(it))
        elif a == '--alive': o['alive'] = float(next(it))
        elif a == '--variant': rest.append(next(it))
        elif a == '--fast': o['fast'] = True
        elif a == '--frames': x, y = next(it).split(':'); o['frames'] = (int(x), int(y))
        else: rest.append(a)
    return o, rest

def main(argv):
    o, a = _opts(argv); _plugins()
    cmd = a[0] if a else 'help'
    if cmd == 'list':
        for s in STAGES: print('%-16s %s' % (s, ', '.join(v for (s2, v) in sorted(MOVES) if s2 == s)), '|', (STAGES[s].__doc__ or '').strip())
    elif cmd in ('measure', 'clip'):
        rep = run(a[1], a[2] if len(a) > 2 else 'old', render=cmd == 'clip', mesh=not o['fast'], alive=o['alive'], frames=o['frames'])
        print(motion_score.table(rep)); print('s/frame', rep['s_per_frame']); print('FAIL', rep['fail'])
        print(json.dumps({'shot': a[1], 'variant': rep['variant'], 'json': os.path.join(OUT, rep['variant'], a[1] + '.json'),
                          'mp4': os.path.join(OUT, '%s_%s.mp4' % (a[1], rep['variant'])) if cmd == 'clip' else None}))
    elif cmd == 'strip':
        print(strip(a[1], a[2] if len(a) > 2 else 'old', o['every'], o['cols'], o['tile']))
    elif cmd == 'compare':
        print(compare(a[1], a[2], a[3]))
    elif cmd == 'all':
        v = a[1] if len(a) > 1 else 'old'
        for s in a[2:] or [s for s in SHOTS if (s, v) in MOVES]:
            rep = run(s, v, mesh=not o['fast'], alive=o['alive']); print(s, 's/frame', rep['s_per_frame'], 'FAIL', rep['fail'], flush=True)
            print(strip(s, v, o['every'], o['cols'], o['tile']))
        print(table(v))
    elif cmd == 'dry':                                    # pose a few frames of each shot: does the variant run at all?
        for s in a[2:] or [s for s in SHOTS if (s, a[1]) in MOVES]:
            t0 = time.time(); S = setup(s, a[1], o['alive'])
            for i in range(7): S.pose(S.dur * i / 6.001); bpy.context.view_layer.update()
            print('dry', s, a[1], 'ok %.1f s' % (time.time() - t0), flush=True)
    elif cmd == 'rescore':                                # score saved joints again (new bands / metrics), no posing
        v = a[1] if len(a) > 1 else 'old'
        for s in a[2:] or SHOTS:
            p = os.path.join(OUT, v, s + '.json')
            if not os.path.exists(p): continue
            rep = motion_score.rescore(json.load(open(p)), os.path.join(OUT, v, s + '_track.npz'))
            json.dump(rep, open(p, 'w'), indent=1, default=_js); print(s, 'FAIL', rep['fail'])
    elif cmd == 'table':
        print(table(a[1] if len(a) > 1 else 'old', a[2] if len(a) > 2 else None))
    else: print(__doc__)

if __name__ == '__main__':
    main(sys.argv[1:])
