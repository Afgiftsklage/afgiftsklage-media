# pipeline3d/humans/checks.py: measured checks that run in the cloud before a video gets PC time (22 Dec 2026).
# Why: the Blender process review found that 61 % of the PC hours of Reels 19-21 were re-renders, and that three of
# the faults behind them would have shown in a pose-only pass or on one cheap still:
#   Steady      a finger that jumps between two fits for single frames (Reel 20: "the lady's hand is twitching a lot",
#               up to 57 mm and back). hand_check() looks for skin through a prop and limits.check() for joint range;
#               neither looks at a finger over time.
#   rest_gap    a hand that should lie on something and hovers above it (sales Reel end shot, the Danish long video's
#               phone, the showcase finger). hand_check() finds a hand inside a prop, never a gap.
#   eye_lum     eyes that render black (every pro-look close-up before 22 Dec). Measured on a rendered still: the eye
#               region against the cheek.
# All three need only bpy + numpy (no Pillow), so they also run in Blender's own Python on the PC.
#
#   st = checks.Steady()
#   for f in frames: pose_everything(f / fps); st.add(P_her, f); st.add(P_insp, f)
#   rep = st.report()            # rep['hits'] == 0 passes; rep['worst'] lists the biggest one-frame jumps
#
#   g = checks.rest_gap(P, 'r', [table])          # g['gap_mm'] > checks.GAP_MM means the hand floats
#   e = checks.eye_lum(P, cam, 'still.jpg')       # e['ok'] False = black eyes; e['seen'] False = eyes not in the picture
import bpy, math
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

DIGITS = ('thumb', 'index', 'middle', 'ring', 'pinky')
JUMP_MM = 5.0        # a finger tip that moves more than this in ONE frame, in the frame of what the hand holds, is a hit
FLIP_BACK = 0.5      # ...and it is a "flip" when the next frame brings it back to within this share of the jump
GAP_MM = 5.0         # a resting hand further than this from what it rests on reads as floating in a close-up
EYE_MIN = 0.19       # white of the eye under this share of what it would show if lit like the cheek = black eyes
SCLERA_TONE = 0.92   # display brightness of a fully lit white of the eye (human.SCLERA 0.82 linear)
EYE_PX = 4           # an eye that shows fewer pixels of white than this is not judged
LENS_MIN = 35.0      # HUMANS.md rule 9: people are shot at 35-50 mm...
FACE_SHARE = 0.12    # ...which matters once the head is taller than this share of the picture
ABOVE_DEG = 15.0     # ...and the lens should not look down on the face by more than this
AWAY = -0.34         # ...unless the head is turned more than ~110 degrees from the lens: no face in the picture to distort


def _name(P):
    return P['root'].name


def _held(P, side):
    """what the hand holds NOW, or None. human._fit() records a prop in P['held'] and nothing clears it, so a slip that
    is put away (hidden from the render, as hand_check already reads it via grasp._meshes, or scaled to nothing) would
    otherwise still count: the free hand would be measured against an object that no longer follows it (Reel 22,
    22 Dec 2026: about 1,090 false hits of 40-125 mm on a walking hand)."""
    held = P.get('held', {}).get(side)
    if not (held and held[0] and held[0][0] is not None): return None
    import grasp
    ob = held[0][0]
    if not grasp._meshes(held[0]): return None                              # nothing of it shows in the render
    if abs(ob.matrix_world.to_3x3().determinant()) < 1e-9: return None      # scaled to nothing
    return ob


class Steady:
    """finger tips over time. add(P, frame) after the figure is posed for that frame; report() lists one-frame jumps.
    A hand that holds something is measured in that object's own frame (so a card that moves with the hand reads
    0 mm), a free hand in its hand bone's frame (so an arm swing reads 0 mm and only finger motion counts). A prop that
    is hidden in this frame is not held (_held); the frame where it appears or goes is not compared."""
    def __init__(self, jump_mm=JUMP_MM, fps=30.0):
        self.jump = jump_mm * 30.0 / fps; self.rows = {}        # the limit is per frame at 30 fps (living fingers reach ~3.6 mm)

    def add(self, P, frame):
        arm = P['arm']; pb = arm.pose.bones; mw = arm.matrix_world
        for side in ('l', 'r'):
            ob = _held(P, side)
            if ob is not None:
                ref = ob.matrix_world; kind = ob.name
            else:
                ref = mw @ pb['hand_' + side].matrix; kind = 'hand'
            Ri = ref.inverted()
            tips = [Ri @ (mw @ pb['%s_03_%s' % (d, side)].tail) for d in DIGITS]
            self.rows.setdefault((_name(P), side), []).append((int(frame), kind, tips))

    def report(self, top=8):
        """{'hits': n, 'flips': n, 'worst': [(mm, figure, side, digit, frame, 'flip'|'jump')], 'frames': n,
        'max_mm': {(figure, side): mm}}. A hit = one digit over the limit between two neighbouring frames."""
        out = {'hits': 0, 'flips': 0, 'worst': [], 'frames': 0, 'max_mm': {}}
        for (fig, side), rows in self.rows.items():
            rows = sorted(rows, key=lambda r: r[0]); out['frames'] = max(out['frames'], len(rows)); mx = 0.0
            for i in range(1, len(rows)):
                f0, k0, a = rows[i - 1]; f1, k1, b = rows[i]
                if f1 - f0 != 1 or k0 != k1: continue          # a gap in the frames, or the hand took / let go of a prop
                for j, d in enumerate(DIGITS):
                    mm = (b[j] - a[j]).length * 1000.0; mx = max(mx, mm)
                    if mm <= self.jump: continue
                    flip = False
                    if i + 1 < len(rows) and rows[i + 1][0] - f1 == 1 and rows[i + 1][1] == k1:
                        flip = (rows[i + 1][2][j] - a[j]).length * 1000.0 < mm * FLIP_BACK
                    out['hits'] += 1; out['flips'] += int(flip)
                    out['worst'].append((round(mm, 1), fig, side, d, f1, 'flip' if flip else 'jump'))
            out['max_mm'][(fig, side)] = round(mx, 2)
        out['worst'].sort(reverse=True); out['worst'] = out['worst'][:top]
        return out


def rest_gap(P, side, on, radius=0.19):
    """how far the hand's skin is from what it rests on: {'gap_mm': nearest skin point to the surface (0 = touching),
    'hits': skin triangles that go through it (as hand_check counts them; a few on soft cloth is contact, many is a hand
    sunk into a table), 'ok': gap_mm <= GAP_MM}. `on` = the objects the hand should touch (a table, a bag, a seat
    back; their visible children count), or 'lap' for the figure's own trousers or skirt. Call after the frame is posed."""
    import grasp
    if on == 'lap':
        import human
        legs = [o for o in P['own'] if any(k in human._base(o.name).lower() for k in ('pants', 'suit', 'skirt', 'dress'))]
        on = legs or [o for o in P['own'] if human._kind(o) == 'garment']
    dg = bpy.context.evaluated_depsgraph_get()
    sk = P['skin']; ev = sk.evaluated_get(dg); me = ev.to_mesh(); mw = sk.matrix_world
    arm = P['arm']; pb = arm.pose.bones
    c = arm.matrix_world @ pb['hand_' + side].tail
    wrist = arm.matrix_world @ pb['hand_' + side].head
    axis = (c - wrist).normalized()
    verts = [mw @ v.co for v in me.vertices]
    verts = [v for v in verts if (v - c).length < radius and (v - wrist).dot(axis) > -0.01]      # the hand, not the forearm
    ev.to_mesh_clear()
    tg = grasp.Target(grasp._meshes(on))
    rep = {'gap_mm': None, 'hits': 0, 'ok': False}
    if not verts or not tg.trees: return rep
    best = min(min(t.find_nearest(v)[3] for t in tg.trees) for v in verts)
    rep['gap_mm'] = round(best * 1000.0, 1); rep['ok'] = rep['gap_mm'] <= GAP_MM
    if best < 0.001: rep['hits'] = grasp.check(P, grasp._meshes(on), side)['hits']     # touching: how much of the hand goes through?
    return rep


def _pixels(image):
    """(h, w) luma array, row 0 at the BOTTOM (Blender's order), from a file path or a bpy image"""
    import numpy as np
    img = bpy.data.images.load(image, check_existing=False) if isinstance(image, str) else image
    w, h = img.size; a = np.empty(w * h * 4, dtype=np.float32); img.pixels.foreach_get(a)
    if isinstance(image, str): bpy.data.images.remove(img)
    a = a.reshape(h, w, 4)
    return 0.2126 * a[:, :, 0] + 0.7152 * a[:, :, 1] + 0.0722 * a[:, :, 2]


def _tex_images(nt):
    out = []
    for n in nt.nodes:
        if n.type == 'TEX_IMAGE' and n.image: out.append(n.image)
        elif n.type == 'GROUP' and n.node_tree: out += _tex_images(n.node_tree)
    return out


def skin_tone(P):
    """display brightness (0-1) of the figure's skin colour: the median of its skin texture, or the flat colour of a
    vinyl figure. eye_lum() needs it: against dark skin even a black eye is not much darker than the cheek."""
    if 'skin_tone' in P: return P['skin_tone']
    import numpy as np
    tone = 0.6
    try:
        m = P['skin'].material_slots[0].material
        ims = [i for i in _tex_images(m.node_tree) if i.size[0] > 0 and i.colorspace_settings.name == 'sRGB']
        ims = [i for i in ims if 'diffuse' in i.name.lower()] or [i for i in ims if 'sss' not in i.name.lower()]
        if ims:
            im = ims[0]; n = im.size[0] * im.size[1]
            a = np.empty(n * 4, dtype=np.float32); im.pixels.foreach_get(a); a = a.reshape(-1, 4)[::97]
            tone = float(np.median(0.2126 * a[:, 0] + 0.7152 * a[:, 1] + 0.0722 * a[:, 2]))
        else:
            b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value
            tone = (0.2126 * b[0] + 0.7152 * b[1] + 0.0722 * b[2]) ** (1 / 2.2)
    except Exception:
        pass
    P['skin_tone'] = min(max(tone, 0.08), SCLERA_TONE)
    return P['skin_tone']


def eye_material(P, scene=None):
    """no render needed: will this figure's eyes go black? True = fine. The known cause: the eyeball sits behind a
    refractive shell and the render has refractive caustics off (look.enable() does that), so no light gets in.
    human.pro_materials() rebuilds the shell (flag afk_eye_pro on the eye's node tree); a Reel that replaces the eye
    material with its own must not bring transmission back."""
    scene = scene or bpy.context.scene
    if scene.cycles.caustics_refractive: return True
    for o in P['own']:
        if not ('high-poly' in o.name.lower() or 'low-poly' in o.name.lower()): continue
        for sl in o.material_slots:
            m = sl.material
            if m is None or not m.use_nodes: continue
            for n in m.node_tree.nodes:
                nt = n.node_tree if n.type == 'GROUP' else None
                if nt is not None and nt.get('afk_eye_pro'): continue
                for q in ([n] if nt is None else nt.nodes):
                    if q.type == 'BSDF_PRINCIPLED' and (q.inputs['Transmission Weight'].is_linked or q.inputs['Transmission Weight'].default_value > 0.01):
                        return False
                    if q.type in ('BSDF_GLASS', 'BSDF_REFRACTION'): return False
    return True


def _rays(scene, cam, w, h):
    """pixel -> world ray for a perspective camera: returns f(x, y) -> (origin, direction)"""
    fr = cam.data.view_frame(scene=scene)                    # four corners in camera space, at z = -1 for a 1 m focal plane
    x0 = min(c.x for c in fr); x1 = max(c.x for c in fr); y0 = min(c.y for c in fr); y1 = max(c.y for c in fr); z = fr[0].z
    M = cam.matrix_world; o = M.translation.copy(); R3 = M.to_3x3()
    def ray(x, y):
        d = R3 @ Vector((x0 + (x1 - x0) * (x + 0.5) / w, y0 + (y1 - y0) * (y + 0.5) / h, z))
        return o, d.normalized()
    return ray


def eye_lum(P, cam, image, scene=None, max_rays=1600):
    """measure the eyes on a rendered still of the CURRENT pose and camera: {'seen': an eye could be judged, 'ok': not
    black, 'ratio': how bright the white of the eye is, as a share of what it would show if it were lit like the cheek
    (the lower of the two eyes), 'eyes': per eye detail}.
    For every pixel around each eye a ray from the lens finds what is there; the pixels that land on the WHITE of this
    figure's eyeball (the eye mesh, more than 35 degrees off the gaze axis) are compared with a patch of cheek 3.5 cm
    below, and the figure's skin tone is taken out (against dark skin a black eye is not much darker than the cheek).
    Measured on eight stills of three people: lit eyes 0.29-0.58 (lids and brows shade the eyeball), the black-eye
    fault 0.03-0.18. An eye is not judged when it faces away, is outside the picture, is hidden (hair, a hand, a closed lid)
    or shows fewer than EYE_PX pixels of white."""
    import numpy as np
    scene = scene or bpy.context.scene
    arm = P['arm']; pb = arm.pose.bones; mw = arm.matrix_world
    L = _pixels(image); h, w = L.shape
    el = mw @ pb['eye_l'].head; er = mw @ pb['eye_r'].head
    right = (er - el).normalized()
    up = (mw.to_3x3() @ pb['head'].matrix.to_3x3().col[1]).normalized()
    up = (up - right * up.dot(right)).normalized()
    camp = cam.matrix_world.translation
    mid = (el + er) * 0.5
    look = (camp - mid).normalized()
    hf = (mid - mw @ pb['head'].head); hf = (hf - up * hf.dot(up)).normalized()        # the head's own forward
    facing = hf.dot(look)
    def px(p):
        c = world_to_camera_view(scene, cam, p)
        return Vector((c.x * w, c.y * h)), c.z
    tone = skin_tone(P)
    out = {'seen': False, 'ok': True, 'ratio': None, 'facing': round(facing, 2), 'skin_tone': round(tone, 2), 'eyes': {}}
    dg = bpy.context.evaluated_depsgraph_get()
    ray = _rays(scene, cam, w, h)
    eyes_ob = [o for o in P['own'] if 'high-poly' in o.name.lower() or 'low-poly' in o.name.lower()]
    thin = [o for o in P['own'] if 'eyelash' in o.name.lower() or 'eyebrow' in o.name.lower()]      # hair cards: look through them
    cos_iris = math.cos(math.radians(35.0))
    for nm, e in (('l', el), ('r', er)):
        gaze = (mw.to_3x3() @ pb['eye_' + nm].matrix.to_3x3().col[1]).normalized()
        if gaze.dot(hf) < 0: gaze = -gaze
        front = e + hf * 0.011
        c, z = px(front); a, _ = px(front + right * 0.014); ck, _ = px(front - up * 0.035)
        r = (a - c).length
        d = {'px': 0, 'why': ''}
        out['eyes'][nm] = d
        if z <= 0 or not (2 <= c.x < w - 2 and 2 <= c.y < h - 2): d['why'] = 'outside the picture'; continue
        if facing < 0.35: d['why'] = 'faces away'; continue
        if r < 3.0: d['why'] = 'too small'; continue                  # under ~6 px across: nobody sees the eye either
        xs = range(max(0, int(c.x - r)), min(w, int(c.x + r) + 1)); ys = range(max(0, int(c.y - r)), min(h, int(c.y + r) + 1))
        step = max(1, int(math.ceil(math.sqrt(len(xs) * len(ys) / max_rays))))
        white = []; other = {}
        for y in ys[::step]:
            for x in xs[::step]:
                o, dv = ray(x, y); o = o + dv * cam.data.clip_start
                for _ in range(4):
                    hit, loc, nrm, idx, ob, mat = scene.ray_cast(dg, o, dv)
                    if not hit or ob not in thin: break
                    o = loc + dv * 1e-4
                if not hit: continue
                if ob in eyes_ob and (loc - e).length < 0.02:
                    if (loc - e).normalized().dot(gaze) < cos_iris: white.append(L[y, x])
                elif (loc - e).length < 0.03: pass                                     # lids and the skin round the eye
                else: other[ob.name] = other.get(ob.name, 0) + 1
        d['px'] = len(white) * step * step
        rr = max(r * 0.7, 1.5)
        yy, xx = np.ogrid[0:h, 0:w]
        mc = ((xx + 0.5 - ck.x) ** 2 + (yy + 0.5 - ck.y) ** 2) <= rr * rr
        if d['px'] < EYE_PX:
            d['why'] = ('behind ' + max(other, key=other.get)) if other else 'no white of the eye showing'; continue
        cheek = float(np.median(L[mc])) if mc.sum() >= 4 else 0.0
        eye = float(np.median(white))
        d['eye'] = round(eye, 3); d['cheek'] = round(cheek, 3)
        if cheek < 0.03: d['why'] = 'face in the dark'; continue      # nothing to compare with: a silhouette is a lighting choice
        d['ratio'] = round(eye / cheek * tone / SCLERA_TONE, 2)
    rs = [d['ratio'] for d in out['eyes'].values() if 'ratio' in d]
    if rs:
        out['seen'] = True; out['ratio'] = min(rs); out['ok'] = out['ratio'] >= EYE_MIN
    return out


def face_lens(P, cam, scene=None):
    """the close-up rule as a number: {'share': head height / picture height, 'lens': mm, 'above_deg': how far the lens
    is above (+) or below (-) the eye line, 'ok'}. A wide lens from above makes the forehead big and the body small
    (the "game camera" look), so a head taller than FACE_SHARE of the picture wants at least LENS_MIN mm and a camera
    within ABOVE_DEG of eye height. Smaller heads always pass. A point-of-view shot of a phone or a slip in the
    figure's own hands is a different shot: do not run it there. 'facing' = how squarely the face looks at the lens
    (1 = straight at it, 0 = profile, -1 = back of the head); under AWAY the camera sees no face to distort (an
    over-the-shoulder foreground figure), so the rule does not apply: 'away' is True and 'ok' stays True."""
    scene = scene or bpy.context.scene
    arm = P['arm']; pb = arm.pose.bones; mw = arm.matrix_world
    mid = (mw @ pb['eye_l'].head + mw @ pb['eye_r'].head) * 0.5
    up = (mw.to_3x3() @ pb['head'].matrix.to_3x3().col[1]).normalized()
    side = mw @ pb['eye_l'].head - mw @ pb['eye_r'].head                    # across the face
    fwd = side.cross(up); fwd = fwd.normalized() if fwd.length > 1e-9 else Vector((0, 0, 0))
    if fwd.dot(mid - mw @ pb['head'].head) < 0: fwd = -fwd                 # the eyes sit in front of the neck joint
    a = world_to_camera_view(scene, cam, mid + up * 0.11); b = world_to_camera_view(scene, cam, mid - up * 0.12)
    share = abs(a.y - b.y) if (a.z > 0 and b.z > 0) else 0.0
    inside = 0.0 <= (a.x + b.x) * 0.5 <= 1.0 and 0.0 <= (a.y + b.y) * 0.5 <= 1.0
    d = cam.matrix_world.translation - mid
    above = math.degrees(math.asin(max(-1.0, min(1.0, d.normalized().z)))) if d.length > 1e-6 else 0.0
    lens = cam.data.lens
    facing = fwd.dot(d.normalized()) if d.length > 1e-6 else 1.0
    away = facing < AWAY
    big = inside and share > FACE_SHARE and not away
    return {'share': round(share, 3), 'lens': round(lens, 1), 'above_deg': round(above, 1), 'facing': round(facing, 2),
            'away': away, 'ok': not (big and (lens < LENS_MIN - 0.01 or above > ABOVE_DEG))}


def cuff_poke(P, depth=0.008, cam=None, scene=None):
    """skin that human.fill_openings() shows again inside the cuffs must stay under the cloth. Returns the number of
    those skin vertices (current pose, modifiers applied) that have cloth of the figure's own garments lying beneath
    them within `depth` metres: 0 is clean. With `cam`, returns (all, seen): `seen` counts only the ones the camera has
    a clear line to, which is forearm skin showing through a sleeve in the picture; the rest sit inside the sleeve,
    where a bent wrist presses against the cuff's lining."""
    import human
    from mathutils.bvhtree import BVHTree
    o = P.get('skin')
    if o is None or not P.get('cuff_skin') or o.vertex_groups.get('afk_cuff_skin') is None: return (0, 0) if cam else 0
    gix = o.vertex_groups['afk_cuff_skin'].index; full = 0.99 / o.get('afk_cuff_skin_top', 1.0); scene = scene or bpy.context.scene
    dg = bpy.context.evaluated_depsgraph_get(); trees = []
    for g in P['own']:
        if g is o or human._kind(g) != 'garment' or g.hide_render: continue
        e = g.evaluated_get(dg); me = e.to_mesh(); mw = e.matrix_world
        trees.append(BVHTree.FromPolygons([mw @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]))
        e.to_mesh_clear()
    ev = o.evaluated_get(dg); me = ev.to_mesh(); mw = ev.matrix_world; n3 = mw.to_3x3(); n = 0; seen = 0
    eye = cam.matrix_world.translation if cam else None
    for v in me.vertices:
        if not any(g.group == gix and g.weight > full for g in v.groups): continue
        p = mw @ v.co; nr = (n3 @ v.normal).normalized()
        if not any(t.ray_cast(p + nr * 0.0003, -nr, depth)[0] is not None for t in trees): continue      # deeper hits are the far side of a thin wrist
        n += 1
        if cam:
            d = p - eye; L = d.length
            if L > 1e-6 and nr.dot(d) < 0.0:                      # faces the camera
                hit = scene.ray_cast(dg, eye, d / L, distance=L + 0.01)
                if hit[0] and (hit[1] - p).length < 0.0015: seen += 1
    ev.to_mesh_clear()
    return (n, seen) if cam else n

def layer_poke(P, cam, depth=0.03, scene=None):
    """does a shoe show through a trouser leg, or a waistband through a sweater, in the picture? Counts the vertices of an inner
    garment (well under the next one in the rest pose: human.tuck_layers' group) that lie outside it in this pose and that the
    camera sees. Returns {garment: count}, empty = clean."""
    import human
    from mathutils.bvhtree import BVHTree
    scene = scene or bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get(); gs = [o for o in P['own'] if human._kind(o) == 'garment' and not o.hide_render]
    eye = cam.matrix_world.translation; tree = {}; out = {}
    for g in gs:
        e = g.evaluated_get(dg); me = e.to_mesh(); mw = e.matrix_world
        tree[g] = BVHTree.FromPolygons([mw @ v.co for v in me.vertices], [tuple(q.vertices) for q in me.polygons]); e.to_mesh_clear()
    for g in gs:
        vg = g.vertex_groups.get('afk_tuck_pull'); over = [tree[h] for h in gs if human._layer_rank(h) > human._layer_rank(g)]
        if vg is None or not over: continue
        e = g.evaluated_get(dg); me = e.to_mesh(); mw = e.matrix_world; n3 = mw.to_3x3(); n = 0
        for v in me.vertices:
            if not any(q.group == vg.index and q.weight > 0.99 for q in v.groups): continue
            p = mw @ v.co; nr = (n3 @ v.normal).normalized(); d = p - eye; L = d.length
            if nr.dot(d) >= 0.0 or not any(t.ray_cast(p + nr * 0.0003, -nr, depth)[0] is not None for t in over): continue
            hit = scene.ray_cast(dg, eye, d / L, distance=L + 0.01)
            if hit[0] and (hit[1] - p).length < 0.0015: n += 1
        e.to_mesh_clear()
        if n: out[human._base(g.name)] = n
    return out


ARM_BONES = ('lowerarm', 'hand', 'thumb', 'index', 'middle', 'ring', 'pinky')
BODY_PART = {'thigh': 'leg', 'calf': 'leg', 'foot': 'leg', 'ball': 'leg', 'pelvis': 'body', 'spine': 'body', 'clavicle': 'body', 'neck': 'head', 'head': 'head', 'jaw': 'head',
             'upperarm': 'arm', 'lowerarm': 'arm', 'hand': 'arm', 'thumb': 'arm', 'index': 'arm', 'middle': 'arm', 'ring': 'arm', 'pinky': 'arm'}

RAYS = [Vector(v).normalized() for v in [(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)] + [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]]

def _part_of(name):
    """bone name -> (body part, side): 'thigh_l' -> ('leg', 'l')"""
    b = name.split('.')[0]; s = b[-1] if b[-2:] in ('_l', '_r') else ''
    return BODY_PART.get(b.split('_')[0]), s

def _parts(o):
    """per vertex group of a mesh: its body part (cached; the mesh does not change during a shot)"""
    return {g.index: _part_of(g.name) + (g.name.split('_')[0],) for g in o.vertex_groups}

def _own_mesh(P, dg):
    """the figure as the picture shows it: [(world vertices (n, 3), faces, part index per vertex, names)]"""
    import numpy as np
    out = []
    for o in P['own']:
        if o.type != 'MESH' or o.hide_render or not o.vertex_groups: continue
        e = o.evaluated_get(dg); me = e.to_mesh(); n = len(me.vertices)
        if n:
            co = np.empty(n * 3); me.vertices.foreach_get('co', co); mw = np.array(e.matrix_world); V = co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]
            gp = _parts(o); lab = [None] * n
            for v in me.vertices:
                w, gi = 0.0, None
                for g in v.groups:
                    if g.weight > w and gp.get(g.group, (None,))[0]: w, gi = g.weight, g.group
                lab[v.index] = gp[gi] if gi is not None else None
            out.append((V, [tuple(p.vertices) for p in me.polygons], lab, o))
        e.to_mesh_clear()
    return out

def arm_through(P, others=(), sides=('l', 'r'), deep=0.010, cache=None):
    """do the forearms or hands go through a leg, the body, the head, the other arm, another person, the dog or a thing? (Mads, 23 Dec
    2026: "arms can't go through anything".) Measured on the meshes as rendered, clothes included. others: figures (P) and mesh objects.
    -> {'mm': deepest point in mm (0 = clean), 'hits': {('l', 'leg_r'): mm, ('r', '<object>'): mm}}. What the hand holds is left out
    (human.hand_check looks at that); a hand that rests on something sinks in a few mm, so only `deep` metres and more count."""
    import numpy as np
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get(); own = _own_mesh(P, dg); hits = {}
    held = {id(o) for objs, _ in P.get('held', {}).values() for o in (objs if isinstance(objs, (list, tuple)) else [objs]) if o is not None}
    pts = {}
    for s in sides:
        c = [V[[i for i, l in enumerate(lab) if l and l[1] == s and l[2] in ARM_BONES]] for V, F, lab, o in own]
        c = np.concatenate([x for x in c if len(x)]) if any(len(x) for x in c) else np.zeros((0, 3)); pts[s] = c[::max(1, len(c) // 500)]
    def solid(sets, keep):
        """one BVH of the faces whose three or four corners all belong to the wanted part"""
        V_, F_, k = [], [], 0
        for V, F, lab, o in sets:
            ok = [bool(l) and keep(l) for l in lab]; f = [q for q in F if all(ok[i] for i in q)]
            if f: V_.append(V); F_ += [tuple(i + k for i in q) for q in f]; k += len(V)
        return BVHTree.FromPolygons([tuple(v) for v in np.concatenate(V_)], F_) if F_ else None
    def test(s, name, tree, lo=None, hi=None):
        if tree is None: return
        q = pts[s]
        if lo is not None: q = q[((q > lo) & (q < hi)).all(1)]
        d = 0.0
        for p in q:
            p = Vector(p); hit = tree.find_nearest(p, 0.12)
            if hit[0] is None: continue
            if hit[3] <= max(d, deep) or (p - hit[0]).dot(hit[1]) > 0.0: continue
            n = 0                                              # really inside: looking out in 14 directions nearly all meet the inner side first (sleeves, trouser legs and body parts are open tubes)
            for r in RAYS:
                h = tree.ray_cast(p, r, 0.6); n += h[0] is not None and h[1].dot(r) > 0.0
            if n >= 11: d = hit[3]
        if d > deep: hits[(s, name)] = max(hits.get((s, name), 0.0), round(d * 1000, 1))
    for part, side in (('leg', 'l'), ('leg', 'r'), ('body', ''), ('head', '')):
        tree = solid(own, lambda l: l[0] == part and (not side or l[1] == side))
        for s in sides: test(s, part + ('_' + side if side else ''), tree)
    for s in sides:
        o_ = 'r' if s == 'l' else 'l'; test(s, 'arm_' + o_, solid(own, lambda l: l[0] == 'arm' and l[1] == o_))
    for s, w in (P.get('_in') or {}).items():                  # a hand in its own pocket (hands.pocket) is where it should be
        if s in sides and len(pts[s]) and (np.linalg.norm(pts[s] - np.array(P['body'].matrix_world @ Vector(w)), axis=1).min() < 0.05):
            for k in ('leg_' + s, 'body'): hits.pop((s, k), None)
    allp = np.concatenate([pts[s] for s in sides]) if sides else np.zeros((0, 3))
    if not len(allp): return {'mm': 0.0, 'hits': {}}
    a, b = allp.min(0) - 0.02, allp.max(0) + 0.02
    for x in others:
        if isinstance(x, dict) and 'own' in x:
            if x is P: continue
            sets = _own_mesh(x, dg); nm = x['root'].name
            for part in ('leg', 'body', 'head', 'arm'):
                tree = solid(sets, lambda l: l[0] == part)
                for s in sides: test(s, nm + ':' + part, tree)
            continue
        if x.type != 'MESH' or x.hide_render or id(x) in held: continue
        c = np.array([x.matrix_world @ Vector(q) for q in x.bound_box])
        if (c.max(0) < a).any() or (c.min(0) > b).any(): continue
        e = x.evaluated_get(dg); me = e.to_mesh(); mw = e.matrix_world
        tree = BVHTree.FromPolygons([mw @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]) if len(me.polygons) else None
        for s in sides: test(s, x.name, tree, c.min(0), c.max(0))
        e.to_mesh_clear()
    return {'mm': max(hits.values(), default=0.0), 'hits': hits}
