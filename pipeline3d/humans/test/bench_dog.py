"""pipeline3d/humans/test/bench_dog.py: test shots for the dog (dog.py), 22 Dec 2026.

    dog_walk   stands, walks 2 m, stops, sits down, looks up at its owner, wags
    dog_idle   stands: looks at a sound, sniffs the floor, shakes off, sits, pants, lies down, gets up
    dog_lift   a point under the chest lifts it from the floor to lap height; the rump hand comes; it settles on the lap
    dog_held   held upright against a chest: tucked, paws draped, looks about, leans into a stroke
    dog_trot   walks, breaks into a trot round a bend, stops

Runs on its own (one Blender process, Workbench for motion; never two at once on the cloud box):
    ~/bpyenv/bin/python -I bench_dog.py clip dog_walk            /tmp/dog/dog_walk.mp4 + dog_walk_strip.jpg (9:16)
    ~/bpyenv/bin/python -I bench_dog.py measure dog_walk         paw slide, joint ranges, one-frame jumps (no render)
    ~/bpyenv/bin/python -I bench_dog.py still dog_walk 5.5 [fur] one Cycles still with the coat (low samples)
    options: --every N (strip), --side (camera square from the side), --fur X, --res WxH, --frames a:b
and as a plugin of bench.py (auto-loaded): shots dog_walk / dog_idle / dog_lift / dog_trot, variant 'dog':
    ~/bpyenv/bin/python -I bench.py clip dog_walk dog
Person + dog shots (doghand.py; bench.py only): dog_pickup / dog_lap / dog_lead, variants 'act' (captured motion,
hands solved onto the coat) and 'old' (human.pose / sit + hands_on, for comparison); dog_lead also 'travel' (a walk made
by travel.py). DOG_FUR=1.0 in the environment builds the dog with its full coat (for a Cycles still).
    ~/bpyenv/bin/python -I bench.py measure dog_pickup act --fast
"""
import sys, os, math, json, glob, subprocess, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
import numpy as np
import dog

OUT = os.environ.get('DOG_OUT', '/tmp/dog')
FPS = 24

# ---------------------------------------------------------------- the shots: (plan, carry, duration, focus)
def shot_walk():
    P = dog.Plan(loc=(-1.0, 0.0), face=0.0)
    P.stand(0.7).walk(2.0, speed=0.72).stand(0.9).sit(4.0)
    owner = (1.55, -0.45, 1.55)                       # the owner's face: up and to its right
    P.look(yaw=math.radians(-35), pitch=math.radians(5), t=4.3, hold=0.7)
    P.look(at=owner, t=5.6, hold=3.5, tilt=math.radians(7)); P.wag(dur=2.2, amp=0.9, t=6.0); P.perk(dur=1.0, t=5.6)
    return P, None, P.t, None

def shot_idle():
    P = dog.Plan(loc=(0.0, 0.0), face=math.radians(20))
    P.stand(8.2).sit(4.0).lie(3.5).stand(1.8)
    P.look(at=(-0.6, 1.8, 0.5), t=1.2, hold=1.6); P.perk(dur=1.5, t=1.2)        # a sound behind and to the left
    P.sniff(dur=2.4, t=3.2); P.shake(dur=1.15, t=6.4)
    P.pant(dur=3.2, t=9.0); P.wag(dur=1.6, amp=0.7, t=9.6); P.look(at=(1.0, -0.6, 1.5), t=9.0, hold=2.5)
    return P, None, P.t, None

def shot_lift():
    P = dog.Plan(loc=(0.0, 0.0), face=0.0); P.stand(12.0)
    P.look(at=(0.6, -0.9, 1.5), t=0.5, hold=1.2); P.look(yaw=math.radians(40), pitch=math.radians(-5), t=4.3, hold=1.0)
    P.look(at=(0.3, -1.3, 1.35), t=6.2, hold=1.6, tilt=math.radians(-6)); P.wag(dur=1.5, amp=0.6, t=6.4)
    P.bake(); st0 = np.array([dog.STERNUM[0], 0.0, dog.STERNUM[2]])     # under the chest as it stands
    LAP_Z = 0.55; lap = np.array([0.10, -0.55, LAP_Z + 0.012])
    top = np.array([0.08, -0.25, 0.80])
    def e(a, b, t): return dog.sstep5((t - a) / (b - a))
    def carry(t):
        if t < 1.3: return None
        k = e(1.3, 1.65, t)                            # the hand comes under the chest and takes the weight
        up = e(1.6, 2.9, t); dn = e(3.3, 4.6, t)       # up to the top, then down to the lap
        c = st0 + (top - st0) * up; c = c + (lap - top) * dn
        c = c + np.array([0, 0, 0.012 * math.sin(math.pi * up) ])
        face = math.radians(-90) * e(2.0, 4.0, t)      # turned to lie across the lap
        pitch = math.radians(38) * e(1.5, 2.3, t) * (1 - e(3.2, 4.4, t)) + math.radians(6) * dn
        support = e(2.5, 3.1, t)                       # the second hand goes under the rump
        return dict(chest=c, k=k, face=face, pitch=pitch, support=support, tuck=0.75 * support, surface=LAP_Z,
                    settle=e(3.9, 4.7, t), drape=0.0)
    return P, carry, 8.0, dict(lap=LAP_Z)

def shot_held():
    """held upright against a chest (the owner stands at +x, facing -x): hind legs tucked on one forearm, front paws
    over the other, the head looks about, leans into a stroke, settles"""
    P = dog.Plan(loc=(0.0, 0.0), face=0.0); P.stand(9.0)
    P.look(yaw=math.radians(50), pitch=math.radians(-8), t=0.8, hold=1.2); P.look(yaw=math.radians(-45), pitch=math.radians(4), t=2.2, hold=0.9)
    P.look(yaw=math.radians(10), pitch=math.radians(12), t=3.3, hold=3.2); P.look(yaw=math.radians(-60), pitch=math.radians(-12), t=6.9, hold=1.5); P.perk(dur=0.8, t=6.9)
    P.wag(dur=2.0, amp=0.5, t=3.6)
    def e(a, b, t): return dog.sstep5((t - a) / (b - a))
    def carry(t):
        sway = np.array([0.006 * math.sin(2 * math.pi * 0.21 * t), 0.008 * math.sin(2 * math.pi * 0.17 * t + 1.0), 0.005 * math.sin(2 * math.pi * 0.25 * t)])   # the owner breathes and shifts
        hitch = 0.035 * math.sin(math.pi * dog.clamp((t - 5.9) / 0.5)) ** 2                                                                    # hitches it up a little
        return dict(chest=np.array([0.0, 0.0, 1.12 + hitch]) + sway, k=1.0, face=0.0, pitch=math.radians(58) + math.radians(4) * math.sin(2 * math.pi * 0.2 * t),
                    roll=math.radians(7), support=1.0, tuck=0.85, drape=0.9, stroke=e(3.4, 3.9, t) * (1 - e(6.0, 6.5, t)), stroke_side=0.6)
    return P, carry, 9.0, None

def shot_trot():
    P = dog.Plan(loc=(-1.2, -0.4), face=0.0)
    P.stand(0.5).walk(0.8, speed=0.75).trot(2.6, speed=1.5, turn=math.radians(70)).stand(1.5)
    return P, None, P.t, None

SHOTS = dict(dog_walk=shot_walk, dog_idle=shot_idle, dog_lift=shot_lift, dog_held=shot_held, dog_trot=shot_trot)

# ---------------------------------------------------------------- numbers (pure numpy)
def measure(name, fps=FPS, t0=0.0, t1=None):
    """toe slide while planted, joint ranges against the passive limits, the biggest one-frame move of the trunk / head"""
    P, carry, dur, _ = SHOTS[name](); P.bake(); t1 = dur if t1 is None else t1
    slide = {l: 0.0 for l in dog.LEGS}; smax = 0.0; rng = {}; jump = 0.0; jat = None; prev = None; low = 0.0; stance = {l: 0 for l in dog.LEGS}
    n = int(round((t1 - t0) * fps)); lim = {}
    for i in range(n + 1):
        t = t0 + i / fps; S = dog.state(t, P, carry); out = dog.solve(S); A = dog.joint_angles(S, out)
        pos = {b: out[b][1] + out[b][0] @ (dog.RT[b] - dog.RH[b]) for b in dog.BN}
        for l in dog.LEGS:
            for j, a in A[l].items():
                lo, hi = rng.get(j, (999, -999)); rng[j] = (min(lo, a), max(hi, a))
            if S['legs'][l]['swing'] < 0 and S['held']['k'] == 0:
                stance[l] += 1; low = min(low, pos[dog.LEGB[l][4]][2] - S['ground'] - 0.008)
        if prev is not None:
            for l in dog.LEGS:
                if S['legs'][l]['swing'] < 0 and prev[0]['legs'][l]['swing'] < 0 and S['held']['k'] == 0 and prev[0]['held']['k'] == 0:
                    d = float(np.linalg.norm(pos[dog.LEGB[l][4]] - prev[1][dog.LEGB[l][4]])); slide[l] += d; smax = max(smax, d)
            for b in ('pelvis', 'spine2', 'spine4', 'head', 'tail5'):
                d = float(np.linalg.norm(pos[b] - prev[1][b]))
                if d > jump: jump, jat = d, (b, round(t, 2))
        prev = (S, pos)
    for j, (lo, hi) in rng.items(): lim[j] = 'ok' if (lo >= dog.LIMITS[j][0] - 1 and hi <= dog.LIMITS[j][1] + 1) else 'OUT of %s' % (dog.LIMITS[j],)
    return dict(shot=name, frames=n + 1, fps=fps, toe_slide_total_mm={l: round(v * 1000, 2) for l, v in slide.items()}, toe_slide_max_mm_per_frame=round(smax * 1000, 2),
                stance_share={l: round(stance[l] / (n + 1), 2) for l in dog.LEGS}, joint_range_deg={j: (round(a), round(b), lim[j]) for j, (a, b) in rng.items()},
                max_one_frame_move_mm=round(jump * 1000, 1), at=jat, toe_below_ground_mm=round(low * 1000, 1))

def order_test(name, n=25):
    """the pose is a pure function of t: frames posed forwards, backwards and shuffled give the same bones"""
    P, carry, dur, _ = SHOTS[name](); P.bake(); ts = [dur * i / (n - 1) for i in range(n)]
    def key(t):
        out = dog.solve(dog.state(t, P, carry)); return np.concatenate([np.concatenate([out[b][0].ravel(), out[b][1]]) for b in dog.BN])
    a = [key(t) for t in ts]; idx = list(range(n)); idx = idx[::-1][::2] + idx[::3]
    return max(float(np.abs(key(ts[i]) - a[i]).max()) for i in idx)

# ---------------------------------------------------------------- own render loop
def _scene(res, fur, engine='BLENDER_WORKBENCH', spp=24, lead=False):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    sc.render.threads_mode = 'FIXED'; sc.render.threads = int(os.environ.get('DOG_THREADS', '2'))
    D = dog.build('dog', fur=fur, lead=lead)
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.fps = FPS
    sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 90
    sc.world = bpy.data.worlds.new('w')
    if engine == 'CYCLES':
        sc.render.engine = 'CYCLES'; sc.cycles.samples = spp; sc.cycles.use_denoising = True; sc.cycles.device = 'CPU'
        sc.world.use_nodes = True; bg = sc.world.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.75, 0.8, 0.9, 1); bg.inputs[1].default_value = 0.6
        sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun); sun.data.energy = 3.0; sun.data.angle = 0.2; sun.rotation_euler = (0.9, 0.2, 0.6)
    else:
        sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'VERTEX'
        sh.show_shadows = True; sh.shadow_intensity = 0.4; sh.show_cavity = True; sc.display.render_aa = '5'; sc.world.color = (0.6, 0.63, 0.67)
    def mat(nm, c):
        m = bpy.data.materials.new(nm); m.diffuse_color = c; m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = c; return m
    bpy.ops.mesh.primitive_plane_add(size=30); fl = bpy.context.active_object; fl.data.materials.append(mat('fl', (0.5, 0.5, 0.52, 1)))
    lm = mat('line', (0.36, 0.38, 0.41, 1))
    for i in range(-20, 21):                             # floor lines every 0.25 m: a sliding paw shows against them
        for ax in (0, 1):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, i * 0.25, 0.0004) if ax == 0 else (i * 0.25, 0, 0.0004))
            o = bpy.context.active_object; o.scale = (12, 0.004, 0.0008) if ax == 0 else (0.004, 12, 0.0008); o.data.materials.append(lm)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 50
    return sc, D, cam

def _extras(name, info):
    """stand-ins for the human in dog_lift: the lap, and a ball where each hand would be (from dog.contacts)"""
    import bpy
    X = {}
    if name == 'dog_lift':
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.10, -0.62, info['lap'] - 0.06)); o = bpy.context.active_object; o.scale = (0.42, 0.40, 0.12)
        m = bpy.data.materials.new('lap'); m.diffuse_color = (0.16, 0.19, 0.27, 1); o.data.materials.append(m)
        for k, c in (('chest', (0.85, 0.55, 0.42, 1)), ('rump', (0.85, 0.55, 0.42, 1))):
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.035, segments=16, ring_count=8); h = bpy.context.active_object
            mm = bpy.data.materials.new('hand_' + k); mm.diffuse_color = c; h.data.materials.append(mm); X[k] = h
    return X

def clip(name, res=(360, 640), fur=0.0, every=3, side=False, frames=None, engine='BLENDER_WORKBENCH', spp=16, tag=''):
    import bpy
    from mathutils import Vector
    P, carry, dur, info = SHOTS[name](); P.bake()
    sc, D, cam = _scene(res, fur, engine, spp, lead=(name == 'dog_walk')); X = _extras(name, info)
    fr = os.path.join(OUT, 'frames', name + tag); os.makedirs(fr, exist_ok=True)
    for f in glob.glob(os.path.join(fr, 'f*.jpg')): os.remove(f)
    n = int(round(dur * FPS)); a, b = frames or (0, n + 1); cx = None; t0 = time.time()
    order = list(range(a, b))
    if os.environ.get('DOG_SHUFFLE'): order = order[::-1]                # render back to front: the result must not change
    for f in order:
        t = f / FPS
        hand = None
        if D.get('lead') is not None:                                    # the owner's hand: walks beside, 0.75 m up
            hx, hy, hh = P.path(float(P._arr(P.s, t)) + 0.15); hand = (hx + 0.25 * math.sin(hh), hy - 0.25 * math.cos(hh) - 0.1, 0.78)
        S = dog.pose(D, t, P, carry)
        if hand: dog.lead(D, hand, slack=0.10)
        C = dog.contacts(D)
        for k, h in X.items():
            c = carry(t) if carry else None
            vis = c is not None and (k == 'chest' or c.get('support', 0) > 0.05)
            h.hide_render = not vis; p_, n_ = C['chest' if k == 'chest' else 'rump_under']; h.location = Vector(p_ - n_ * 0.03)
        ctr = np.array(S['hip']) + dog.rz(S['yaw']) @ np.array([0.10, 0, 0]); ctr[2] = max(ctr[2] - 0.06, 0.16)
        cx = ctr if cx is None else cx
        if name == 'dog_lift': ctr = np.array([0.08, -0.25, 0.42]); dist = 2.3
        else: dist = 1.55
        az = math.radians(-90 if side else -62)
        if name == 'dog_idle': ctr = np.array([0.05, 0.0, 0.20]); dist = 1.5
        loc = ctr + np.array([math.cos(az) * dist, math.sin(az) * dist, 0.22 if not side else 0.05]); 
        if name == 'dog_held': ctr = np.array([0.02, 0.0, 1.12]); loc = ctr + np.array([-0.55, -1.05, 0.12])
        if name == 'dog_lift': ctr = np.array(C['back'][0]) * np.array([0.5, 0.5, 0.6]) + np.array([0.04, -0.14, 0.17]); loc = ctr + np.array([0.75, 1.35, 0.25])
        cam.location = Vector(loc); cam.rotation_euler = (Vector(ctr) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(fr, 'f%04d.jpg' % f); bpy.ops.render.render(write_still=True)
    print('rendered %d frames in %.0f s' % (b - a, time.time() - t0))
    mp4 = os.path.join(OUT, name + tag + '.mp4')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-start_number', str(a), '-i', os.path.join(fr, 'f%04d.jpg'),
                    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '19', '-threads', '2', mp4], check=True)
    return mp4, strip(name + tag, every)

def strip(name, every=3, cols=10, tile=216):
    from PIL import Image, ImageDraw
    fs = sorted(glob.glob(os.path.join(OUT, 'frames', name, 'f*.jpg')))[::every]
    im0 = Image.open(fs[0]); th = int(tile * im0.size[1] / im0.size[0]); rows = (len(fs) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * tile, rows * th), (240, 240, 240)); dr = ImageDraw.Draw(sheet)
    for i, p in enumerate(fs):
        im = Image.open(p).convert('RGB').resize((tile, th), Image.LANCZOS); x, y = (i % cols) * tile, (i // cols) * th
        sheet.paste(im, (x, y)); f = int(os.path.basename(p)[1:5]); dr.text((x + 4, y + 3), '%.2f s' % (f / FPS), fill=(10, 10, 10))
    out = os.path.join(OUT, name + '_strip.jpg'); sheet.save(out, quality=85); return out

def still(name, t, fur=0.35, res=(540, 960), spp=32):
    import bpy
    from mathutils import Vector
    P, carry, dur, info = SHOTS[name](); P.bake(); sc, D, cam = _scene(res, fur, 'CYCLES', spp); _extras(name, info) if info else None
    S = dog.pose(D, t, P, carry); ctr = np.array(S['hip']) + dog.rz(S['yaw']) @ np.array([0.10, 0, 0]); ctr[2] = max(ctr[2] - 0.04, 0.17)
    loc = ctr + np.array([0.55, -0.85, 0.22]); cam.location = Vector(loc); cam.rotation_euler = (Vector(ctr) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    out = os.path.join(OUT, '%s_%.2fs_coat.jpg' % (name, t)); sc.render.filepath = out; bpy.ops.render.render(write_still=True); return out

# ---------------------------------------------------------------- as a plugin of bench.py
if 'bench' in sys.modules and __name__ != '__main__':
    import bench
    def _reg(name):
        @bench.stage(name)
        def _stage(S, name=name):
            P, carry, dur, info = SHOTS[name](); P.bake()
            S.dog = dog.build('dog', fur=float(os.environ.get('DOG_FUR', 0.0))); S.plan, S.carry = P, carry; S.dur = dur
            def ctr(t):
                St = dog.state(t, P, carry); c = np.array(St['hip']) + dog.rz(St['yaw']) @ np.array([0.10, 0, 0]); c[2] = max(c[2] - 0.05, 0.17); return c
            S.cam = dict(loc=lambda t: tuple(ctr(t) + np.array([0.75, -1.4, 0.22])), look=lambda t: tuple(ctr(t)), lens=50)   # follows the dog, low
        @bench.register(name, 'dog')
        def _moves(S):
            def pose(t): dog.pose(S.dog, t, S.plan, S.carry)
            return pose
    for _n in SHOTS: _reg(_n)

    # ---- a person and the dog (doghand.py): variant 'act' = captured motion + hands solved onto the posed dog
    TINT = {'sweater': '#f6c419', 'pants': '#283040'}
    def _dogcam(S, pts, yaw, lens=45):
        S.cam = bench.cam34(pts, yaw=yaw, lens=lens)
    @bench.stage('dog_pickup')
    def _pickup_stage(S):
        """she stands by her standing dog, squats, lifts it with one hand under the chest and one under the rump, stands"""
        S.cast('her', 'pax_f', TINT); S.dog = dog.build('dog', fur=float(os.environ.get('DOG_FUR', 0.0))); S.mark = dict(at=(0.0, 0.0), face=0.0)
        S.dur = 7.0; _dogcam(S, [(-0.4, -0.5, 0.0), (0.7, 0.5, 1.75)], 50)
    @bench.register('dog_pickup', 'act')
    def _pickup_act(S):
        import doghand
        S.act = doghand.Pickup(S.figs['her'], S.dog, S.mark['at'], S.mark['face']); S.dur = min(10.5, S.act.dur); return S.act.pose

    @bench.stage('dog_lap')
    def _lap_stage(S):
        """she sits on a bus seat with the dog on her lap, strokes it, looks out of the window"""
        S.cast('her', 'pax_f', TINT); S.dog = dog.build('dog', fur=float(os.environ.get('DOG_FUR', 0.0))); S.mark = dict(seat=S.seat((0.0, 0.0), face=0.0), face=0.0, window=(1.2, 3.0, 1.35))
        S.dur = 10.0; _dogcam(S, [(-0.45, -0.45, 0.0), (0.75, 0.45, 1.45)], -40, 50)
    @bench.register('dog_lap', 'act')
    def _lap_act(S):
        import doghand
        S.act = doghand.Lap(S.figs['her'], S.dog, S.mark['seat'], S.mark['face'], window=S.mark['window']); S.dur = min(11.0, S.act.dur); return S.act.pose

    @bench.stage('dog_lead')
    def _lead_stage(S):
        """she walks with the dog on a lead, stops; the dog stops a moment later and sits"""
        S.cast('her', 'pax_f', TINT); S.dog = dog.build('dog', fur=float(os.environ.get('DOG_FUR', 0.0)), lead=True, lead_len=1.05); S.mark = dict(start=(-3.0, 0.0), face=0.0)
        S.dur = 8.0; S.cam = bench.cam_follow(S, 'her', (0.2, 0.2), yaw=40, dist=3.9, lead=(0.2, 0.2), z=0.8)
    @bench.register('dog_lead', 'act')
    def _lead_act(S):
        import doghand
        S.act = doghand.Lead(S.figs['her'], S.dog, S.mark['start'], S.mark['face']); S.dur = min(8.0, S.act.dur); return S.act.pose
    # ---- the kit as it was (no captured motion): human.pose / sit + human.hands_on, the dog moved by hand
    def _e(a, b, t): return dog.sstep5((t - a) / (b - a))
    @bench.register('dog_pickup', 'old')
    def _pickup_old(S):
        import human, bpy
        P = S.figs['her']; D = S.dog; plan = dog.Plan(loc=(0.40, 0.0), face=math.pi / 2).stand(S.dur + 1).bake()
        def ctr(t): return np.array([0.40, 0.0, 0.20]) + _e(2.2, 3.6, t) * np.array([-0.16, 0.0, 0.76])
        def carry(t): return dict(chest=ctr(t) + np.array([0, 0.05, 0.03]), k=_e(2.1, 2.4, t), face=math.pi / 2, pitch=0.0, roll=0.0, support=1.0, tuck=0.5, drape=0.0, surface=None, settle=None, dangle=True)
        def pose(t):
            human.pose(P, (0.0, 0.0, 0.0), 0.0, t, arms='keep', bend=0.95 * (_e(0.8, 2.0, t) - _e(2.3, 3.6, t)))
            dog.pose(D, t, plan, carry); human.hands_on(P, tuple(ctr(t)), width=0.15, k=_e(1.2, 2.0, t))
        return pose
    @bench.register('dog_lap', 'old')
    def _lap_old(S):
        import human
        P = S.figs['her']; D = S.dog; plan = dog.Plan(loc=(0.3, 0.0), face=math.pi / 2).lie(S.dur + 1).bake(); st = np.array(S.mark['seat'])
        c = np.array([st[0] + 0.30, st[1] + 0.05, st[2] + 0.24])
        def carry(t): return dict(chest=c, k=1.0, face=math.pi / 2, pitch=0.0, roll=0.0, support=1.0, tuck=0.8, drape=0.0, surface=float(st[2] + 0.13), settle=1.0, dangle=False)
        def pose(t):
            human.sit(P, S.mark['seat'], S.mark['face'], t, hands='lap'); dog.pose(D, t, plan, carry)
            human.hands_on(P, (c[0], c[1] - 0.07, c[2] + 0.01), width=0.15)
        return pose
    @bench.register('dog_lead', 'old')
    def _lead_old(S):
        import human, bpy
        P = S.figs['her']; D = S.dog; x0, y0 = S.mark['start']; tt = np.arange(0, S.dur + 1, 1 / 24.0); wk = np.array([_e(0.3, 1.0, t) - _e(3.4, 4.2, t) for t in tt])
        ss = np.cumsum(1.2 * wk) / 24.0; plan = dog.Plan(loc=(x0 + 0.5, y0 + 0.4), face=0.0)
        j = int(4.3 * 24); ts = tt[:j] + 0.3; ts[0] = 0.0; plan.follow(ts, ss[:j]); plan.stand(0.9).sit(4.0); plan.bake()
        def pose(t):
            i = min(int(t * 24), len(tt) - 1); human.pose(P, (x0 + ss[i], y0, 0.0), 0.0, t, walk_k=float(wk[i]), speed=1.2, dist=float(ss[i]), arms='carry_l')
            dog.pose(D, t, plan, None); bpy.context.view_layer.update()
            dog.lead(D, np.array(P['arm'].matrix_world @ P['arm'].pose.bones['hand_l'].tail))
        return pose

    @bench.register('dog_lead', 'travel')
    def _lead_travel(S):
        """the same with a walk made by travel.py (any length)"""
        import doghand, travel
        w = travel.go(S.figs['her'], [S.mark['start'], (S.mark['start'][0] + 4.2, 0.0)], seed=3)
        S.act = doghand.Lead(S.figs['her'], S.dog, S.mark['start'], S.mark['face'], perf=w); S.dur = min(9.0, S.act.dur); return S.act.pose

if __name__ == '__main__':
    a = sys.argv[1:]; opt = {}
    while '--' in ''.join(a) and any(x.startswith('--') for x in a):
        i = next(i for i, x in enumerate(a) if x.startswith('--')); k = a.pop(i)[2:]
        opt[k] = a.pop(i) if (i < len(a) and k not in ('side',)) else True
    cmd = a[0] if a else 'help'
    res = tuple(int(x) for x in opt['res'].split('x')) if 'res' in opt else (360, 640)
    if cmd == 'measure':
        for nme in (a[1:] or list(SHOTS)):
            r = measure(nme); r['order_max_diff'] = order_test(nme); print(json.dumps(r, indent=1, default=str))
    elif cmd == 'clip':
        fr = tuple(int(x) for x in opt['frames'].split(':')) if 'frames' in opt else None
        print(clip(a[1], res, float(opt.get('fur', 0)), int(opt.get('every', 3)), bool(opt.get('side')), fr,
                   'CYCLES' if 'cycles' in opt else 'BLENDER_WORKBENCH', int(opt.get('spp', 16)), opt.get('tag', '')))
    elif cmd == 'still': print(still(a[1], float(a[2]), float(a[3]) if len(a) > 3 else 0.35, res if 'res' in opt else (540, 960)))
    else: print(__doc__)
