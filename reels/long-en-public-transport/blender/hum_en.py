"""English long video: real people instead of the vinyl pawns (Mads 10 Dec 2026: option A, real people, for all videos).

The shared cast lives in pipeline3d/humans (human.py, HUMANS.md; library humans.blend in afk-assets/humans or AFK_HUMANS).
This file swaps them in under the calls the shots already make, so every shot keeps its staging:
  kit.pose_pawn(P, ...)            -> human.pose(standing, arms hanging); bob / squash / tilt are pawn tricks and are ignored
  lf.pose_walker(P, w)             -> human.pose(motion-capture walk, phase = distance walked, so the planted foot stays put)
  lf.pose_close_phone(who, ...)    -> the person standing at <who> holds the phone in her own right hand, turned to the
                                      camera with a slight natural tilt (Mads 10 Dec); the camera rig is re-measured for a
                                      real person's eye height (lf.close_rig)
  pose_arm / phone_state / show_phone_parts (the wide-shot phone of F['you'] and F['tour']) -> her hand, her phone
humans=0 on the command line keeps the pawns.
"""
import os, sys, math, json, bpy
from mathutils import Vector, Matrix, Quaternion
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', '..', 'pipeline3d', 'humans'))
import kit, lf, lkit
ACT = os.environ.get('EN_ACT', '1') == '1' and kit.K.get('humans', 1) >= 1      # 23 Dec 2026: walks and waits from motion capture (act_en.py, ACT.md)
AE = None               # act_en, once install() has run

def acting(P):
    """a captured performance poses this figure on this frame"""
    return ACT and P.get('act') is not None

def on():
    return kit.K.get('humans', 1) >= 1

# who is who (tints: part of the garment's name -> colour; 'real' style keeps the weave). Her colour stays the travelling
# yellow of the film. The cast has five people; repeats get other clothes and never stand next to their twin for long.
HER = ('pax_f', {'sweater': '#f6c419', 'pants': '#283040', 'boots': '#2a2420'})
PASS = [HER,
        ('pax_m', {}),
        ('old_f', {}),
        ('pax_m2', {'t-shirt': '#5b7fa6', 'wool_pants': '#2e2e33'}),
        ('pax_f2', {'t-shirt': '#c75b4a', 'cargo': '#3b3f36', 'boots': '#2b2d33'})]
TOUR = ('com_f', {'double-breasted': '#a8814f', 'boots': '#3a2618'})          # the visitor: camel coat
KIDS_CAST = [('kid_7', {'polo': '#8fc3ea'}), ('kid_5', {'t-shirt': '#f2c14e', 'shoes': '#7a3a30'}), ('kid_10', {'sweater': '#ff7a5c', 'shoes': '#27324d'})]       # shoes: the white ones looked like bare feet (26 Dec)
HUM = []
UV_TURN = 0

def _dedupe_images():
    """every build appends the character's textures again: point the copies at the first one (same picture, less memory)"""
    first = {}; dup = []
    for img in bpy.data.images:
        if not img.packed_file: continue        # only the people's packed textures (never the film's own images)
        base = img.name
        if len(base) > 4 and base[-4] == '.' and base[-3:].isdigit(): base = base[:-4]
        key = (base, tuple(img.size))
        if key in first and first[key] is not img: img.user_remap(first[key]); dup.append(img)
        else: first.setdefault(key, img)
    for img in dup: bpy.data.images.remove(img)

WAIST_PULL = {'pax_m2': 0.028}      # his trousers came through the back of the T-shirt with the kit's 12 mm (seen walking, 6:30)
SKEL = {'pelvis', 'spine_01', 'spine_02', 'spine_03', 'thigh_l', 'thigh_r', 'upperarm_l', 'upperarm_r', 'lowerarm_l', 'lowerarm_r', 'hand_l', 'hand_r'}
def tuck_in(P, rings=((0.004, 0.5), (0.05, 1.0)), inside=0.017):
    """a T-shirt made to be tucked in (the library's *_tucked_*) that ends above the trousers: a strip you could look
    through, right into them (pax_f2 in the first shot: 1 to 6 cm). Its hem goes on down along the inside of the trousers
    and moves with them there. rings: (metres below the waistband's lowest point, how much it follows the trousers);
    inside: metres off their inner face (the kit pushes a top 7 mm out). Call it after tuck_layers. Returns the gap in cm."""
    import bmesh, human
    from mathutils.bvhtree import BVHTree
    gs = [o for o in P['own'] if o.type == 'MESH']; top = next((o for o in gs if '_tucked_' in o.name), None)
    low = next((o for o in gs if o is not top and human._kind(o) == 'garment' and human._layer_rank(o) == 1), None)
    if top is None or low is None: return 0.0
    def rim(bm, zmid):              # the open edge that runs round the waist: the one nearest zmid
        es = {e for e in bm.edges if e.is_boundary}; out = []
        while es:
            st = [es.pop()]; part = list(st)
            while st:
                for v in st.pop().verts:
                    for f in [x for x in v.link_edges if x in es]: es.discard(f); st.append(f); part.append(f)
            vs = {v for e in part for v in e.verts}; out.append((abs(sum(v.co.z for v in vs) / len(vs) - zmid), part, vs))
        return min(out, key=lambda x: x[0])[1:]
    b2 = bmesh.new(); b2.from_mesh(low.data); b2.normal_update(); _, wb = rim(b2, max(v.co.z for v in b2.verts)); d2 = b2.verts.layers.deform.active; tree = BVHTree.FromBMesh(b2)
    names = {g.index: g.name for g in low.vertex_groups if not g.name.startswith('afk_')}
    band = [(v.co.copy(), {names[i]: w for i, w in v[d2].items() if i in names}) for v in wb]; zt = min(c.z for c, _ in band)
    if top.data.users > 1: top.data = top.data.copy()
    bm = bmesh.new(); bm.from_mesh(top.data); dl = bm.verts.layers.deform.verify(); edges, hem = rim(bm, zt); gap = max(v.co.z for v in hem) - zt
    mid = sum((v.co for v in hem), Vector()) / len(hem); gi = lambda n: (top.vertex_groups.get(n) or top.vertex_groups.new(name=n)).index
    col = {}                                                        # hem vertex -> itself and the new ones below it
    for v in hem:
        col[v] = [v]; out = Vector((v.co.x - mid.x, v.co.y - mid.y, 0.0)); far = out.length; out.normalize()
        near = min(band, key=lambda q: (q[0].xy - v.co.xy).length_squared)[1]; own = dict(v[dl].items())
        for dz, k in rings:
            hit = tree.ray_cast(Vector((mid.x, mid.y, zt - dz)), out)[0]; r = (hit.xy - mid.xy).length - inside if hit else far
            n = bm.verts.new((mid.x + out.x * r, mid.y + out.y * r, zt - dz)); mix = {i: x * (1 - k) for i, x in own.items()}
            for g, x in near.items(): mix[gi(g)] = mix.get(gi(g), 0.0) + x * k
            for i, x in mix.items():
                if x > 1e-4: n[dl][i] = x
            col[v].append(n)
    for e in edges:
        F = e.link_faces[0]; la = next(l for l in F.loops if l.edge is e); lb = la.link_loop_next; a, b = la.vert, lb.vert
        for j in range(len(rings)):
            q = bm.faces.new((col[b][j], col[a][j], col[a][j + 1], col[b][j + 1])); q.smooth = F.smooth; q.material_index = F.material_index
            for uv in bm.loops.layers.uv.values():                  # the cloth just above the hem: past the hem the picture has none
                ua, ub = la.link_loop_prev[uv].uv.copy(), lb.link_loop_next[uv].uv.copy()
                for l, (u, c) in zip(q.loops, ((ub, j), (ua, j), (ua, j + 1), (ub, j + 1))): l[uv].uv = u.lerp((la if u is ua else lb)[uv].uv, 0.5 * (c == 1))
    hz = max(v.co.z for v in hem); c0 = mid.xy.copy(); bm.to_mesh(top.data); top.data.update(); bm.free(); b2.free()
    skin = next((o for o in gs if human._kind(o) == 'skin'), None); mk = skin and next((m for m in skin.modifiers if m.type == 'MASK' and m.name == 'Delete.auto'), None)
    if mk:                          # the small of her back came through the cloth: no skin is needed under the shirt there
        vg = skin.vertex_groups[mk.vertex_group]; body = {g.index for g in skin.vertex_groups if g.name.startswith(('pelvis', 'spine', 'thigh'))}
        vg.add([v.index for v in skin.data.vertices if zt - 0.08 < v.co.z < hz + 0.05 and (v.co.xy - c0).length < 0.25 and v.groups and max(v.groups, key=lambda q: q.weight if skin.vertex_groups[q.group].name in SKEL else 0.0).group in body], 1.0, 'REPLACE')
    m = low.modifiers.get('afk_tuck_pull')
    if m: m.strength = 0.0              # that one draws trousers in under a loose top; here the top is the inner layer
    return round(gap * 100, 1)

def hang_card(P, out=0.0045, swing=5.0, turn=9.0):
    """from Reel 26: the kit hangs the ID card by its middle, so its lower corner sank into the jacket and looked torn off (2:37 up close). `out` metres
    away from the chest, its foot `swing` degrees out, `turn` degrees along the chest (fitted to this jacket, male_casualsuit05)"""
    c = P.get('idcard')
    if c is None or os.environ.get('EN_CARD', '1') != '1': return
    from mathutils import Matrix
    c.matrix_basis = c.matrix_basis @ Matrix.Translation((out, 0, 0)) @ Matrix.Rotation(math.radians(turn), 4, 'Z') @ Matrix.Rotation(math.radians(-swing), 4, 'Y')

def build(name, spec, phone=False, kid=False, inspector=None):
    import human
    char, tints = spec
    P = human.build(name, char, 'real', tints=dict(tints))
    human.tune_poles(P)
    if inspector:
        human.dress_inspector(P, inspector); human.add_scanner(P)
        hang_card(P)
        if props_on():
            import props; props.upgrade_scanner(P)      # the detailed rugged handheld on the plain one's bone
            english_scanner(P['props_scanner'])
            P['scanner'].hide_viewport = False         # still evaluated (not rendered) so grasp fits the fingers to its shell
    if phone:
        human.add_phone(P)          # the kit seats it by hand size (fingertips round the far edge, grasp fit)
        # the film's screen pictures are portrait with their top at the phone's top: turn the plane's UVs a quarter turn
        me = P['screen'].data; uv = me.uv_layers.active.data
        if UV_TURN:
            for l in uv: u, v = l.uv; l.uv = (v, 1.0 - u) if UV_TURN > 0 else (1.0 - v, u)
        m = lf.PH['mat'].copy(); m.name = name + '_scrm'; P['scrm'] = m
        P['screen'].data.materials[0] = m
        P['ph'].hide_render = P['screen'].hide_render = True
    if os.environ.get('EN_NECK', '1') == '1' and hasattr(human, 'fill_neck'): human.fill_neck(P)        # skin inside the collar, not a black gap round the neck
    if os.environ.get('EN_SLEEVES', '1') == '1' and hasattr(human, 'fill_openings') and human.CUFFS and not P.get('cuff_skin'): human.fill_openings(P, 0.09, 0.004, ('upperarm_l', 'upperarm_r'), 'afk_sleeve_skin')      # short sleeves: the arm's skin ended in a zigzag just below the hem (pax_m2 up close, 1:59; also pax_f2, kid_7, kid_5)
    if os.environ.get('EN_TUCK', '1') == '1' and hasattr(human, 'tuck_layers'): human.tuck_layers(P, waist=0.10, waist_pull=WAIST_PULL.get(name, 0.012))   # shoe shafts and waistbands came through the clothes over them (found on Reel 22)
    if os.environ.get('EN_TUCK', '1') == '1' and hasattr(human, 'tuck_layers'): P['tuck_in'] = tuck_in(P)
    P['kid'] = kid
    P['scale'] = 1.0
    P['holding'] = False
    HUM.append(P); _dedupe_images()
    if P not in lkit.FIGURES: lkit.FIGURES.append(P)      # the shared runner's steady mode and still-mode eye check read this
    for o in P['mesh']: lkit.CLIP_OWNERS[o.name] = P['arm'].name     # clip check: the figure's meshes are one actor
    return P

def is_h(P): return isinstance(P, dict) and P.get('human')

def eye_z(P):
    import human
    if acting(P): return human.eye_world(P).z - P['en_loc'].z     # the captured body carries its height itself
    return human.eye(P).z * P['scale']

# ---------------------------------------------------------------- posing under the pawn calls
_pose_pawn0 = kit.pose_pawn
def pose_pawn(P, loc, face=0.0, bob=0.0, tilt=0.0, vis=1.0, squash=0.0):
    if not is_h(P): return _pose_pawn0(P, loc, face=face, bob=bob, tilt=tilt, vis=vis, squash=squash)
    if Vector(loc).z < -50:          # parked out of sight: no posing needed
        P['root'].location = loc; _phone_off(P); return
    import human
    P.pop('ground', None)
    if AE is not None and AE.stand_here(P, loc, face, _now()):
        _phone_off(P); _scanner(P); return
    human.pose(P, Vector(loc), face, _now(), 0.0, vis=vis * P['scale'], arms='keep_r' if 'scanner' in P else 'still')
    _hips(P)                         # the standing stance (PR 42: legs on IK, feet turned out) can roll a hip past range
    human.look(P, 0.0, 0.0)
    _phone_off(P); _scanner(P)

def _scanner(P):
    if 'scanner' in P:
        import human
        human.hold_scanner(P, P.get('scan_raise', 0.0))
        hand_check(P, bpy.context.scene.frame_current / 30.0)

_pose_walker0 = lf.pose_walker
def _now():
    """the frame's time: human.pose stores it as P['t'], which drives breathing and the living fingers (PR 28)"""
    return bpy.context.scene.frame_current / 30.0

ANKLE_MAX = (46.0, 27.0)    # swing / twist deg, inside limits.CONE['foot'] (50 / 30)
def _ankles(P):
    """feet on steps (ground=): the IK foot keeps the flat walk's foot angle, which can bend the ankle far past what a
    person does going down stairs. Blend the foot back towards the shin until the ankle is inside its range."""
    import limits
    pb = P['arm'].pose.bones; upd = False
    for s in ('l', 'r'):
        c = pb['foot_' + s].constraints.get('Copy Rotation')
        if c is None or c.influence < 0.05: continue
        if not upd: bpy.context.view_layer.update(); upd = True
        def over():
            sw, tw = limits.swing_twist(limits.deviation(P['arm'], 'foot_' + s))
            a = math.degrees(sw.angle); a = 360 - a if a > 180 else a
            return a > ANKLE_MAX[0] or abs(math.degrees(tw)) > ANKLE_MAX[1]
        if not over(): continue
        lo, hi = 0.0, c.influence
        for _ in range(7):
            c.influence = (lo + hi) / 2; bpy.context.view_layer.update()
            if over(): hi = c.influence
            else: lo = c.influence
        c.influence = lo; bpy.context.view_layer.update()
    _hips(P)

HIP_MAX = 43.0      # thigh twist deg, inside limits.CONE['thigh'] (45)
def _hips(P):
    """a turn on the steps can roll the thigh past its range (the knee pole stays straight ahead while the foot turns):
    turn the knee pole round the hip-foot line until the hip is inside its range (the foot stays where it is)"""
    import limits
    T = P['T']; arm = P['arm']; pb = arm.pose.bones
    bpy.context.view_layer.update()      # the pose was just set: read the solved IK, not last frame's
    def tw(s):
        _, t_ = limits.swing_twist(limits.deviation(arm, 'thigh_' + s)); return abs(math.degrees(t_))
    for s in ('l', 'r'):
        if os.environ.get('KNEEDBG'): print('HIPDBG', P['arm'].name, s, round(tw(s), 1), pb['calf_' + s].constraints['IK'].influence, [c.name for c in pb['calf_' + s].constraints])
        if pb['calf_' + s].constraints['IK'].influence < 0.5 or tw(s) <= HIP_MAX: continue
        kn = T['kn_' + s]; k0 = kn.location.copy()
        hip = P['rest']['thigh_' + s] if 'thigh_' + s in P['rest'] else arm.data.bones['thigh_' + s].head_local
        ax = (T['ft_' + s].location - P['body'].location - Vector(hip));     # foot targets live under root, the pole under body ax = ax.normalized() if ax.length > 1e-6 else Vector((0, 0, 1))
        best = (tw(s), 0.0)
        for a in (-40, -30, -20, -10, 10, 20, 30, 40):
            kn.location = Vector(hip) + Quaternion(ax, math.radians(a)) @ (k0 - Vector(hip)); bpy.context.view_layer.update()
            v = tw(s)
            if v < best[0] - 0.1 or (v <= HIP_MAX and best[0] <= HIP_MAX and abs(a) < abs(best[1])): best = (v, float(a))
        kn.location = Vector(hip) + Quaternion(ax, math.radians(best[1])) @ (k0 - Vector(hip)); bpy.context.view_layer.update()
        if os.environ.get('KNEEDBG'): print('HIPDBG after', P['arm'].name, s, best, round(tw(s), 1))
    _knees(P)

KNEE_MAX = 147.0    # knee bend deg, inside limits.CONE['calf'] (150)
def _knees(P):
    """a deep step on the stairs can fold the knee past its range (foot target too close to the hip): slide that foot
    target straight away from the hip, up to 8 cm, until the knee is inside its range"""
    import limits
    T = P['T']; arm = P['arm']; pb = arm.pose.bones
    def bend(s):
        sw, _ = limits.swing_twist(limits.deviation(arm, 'calf_' + s)); a = math.degrees(sw.angle); return 360 - a if a > 180 else a
    for s in ('l', 'r'):
        if os.environ.get('KNEEDBG'): print('KNEEDBG', P['arm'].name, s, round(bend(s), 1), pb['calf_' + s].constraints['IK'].influence)
        kit = pb['calf_' + s].constraints['IK'].influence < 0.5          # kit 06b4e83+: standing on steps = its own two-bone solve
        if (kit and not P.get('_kdir')) or bend(s) <= KNEE_MAX: continue
        def solve():
            if kit:
                import human; human._solve_legs(P)
            bpy.context.view_layer.update()
        ft = T['ft_' + s]; f0 = ft.location.copy()
        hip = P['body'].location + Vector(P['rest']['thigh_' + s])          # root space, like the foot target
        fw = (f0 - hip); fw = fw.normalized() if fw.length > 1e-6 else Vector((0, 0, -1))   # straight away from the hip
        lo, hi = 0.0, 0.08
        ft.location = f0 + fw * hi; solve()
        if bend(s) > KNEE_MAX:                                # can't help: leave it as the kit put it
            ft.location = f0; solve(); continue
        for _ in range(6):
            m = (lo + hi) / 2; ft.location = f0 + fw * m; solve()
            if bend(s) > KNEE_MAX: lo = m
            else: hi = m
        ft.location = f0 + fw * hi; solve()

def pose_walker(P, w, offset=(0, 0, 0), vis=1.0):
    if not is_h(P): return _pose_walker0(P, w, offset=offset, vis=vis)
    import human
    if AE is not None and AE.walk_pose(P, w, offset):
        if P.get('carry'): human.carry(P, P['carry'])
        _phone_off(P); _scanner(P); return
    wk = lf.eio(min(1.0, w.get('ramp', 1.0 if w['moving'] else 0.0) * 1.0)) if w['moving'] else 0.0
    arms = 'keep_r' if 'scanner' in P else ('carry_' + P['carry'] if P.get('carry') else 'swing')
    human.pose(P, w['loc'] + Vector(offset), w['face'], _now(), wk, vis=vis * P['scale'], arms=arms,
               dist=w.get('dist', 0.0) / P['scale'], ground=P.pop('ground', None))
    if P.get('carry'): human.carry(P, P['carry'])
    _ankles(P)
    human.look(P, 0.0, 0.0)
    _phone_off(P); _scanner(P)

# ---------------------------------------------------------------- a wheeled suitcase pulled by its handle
# the case hangs off an empty on the floor behind her (its wheels) that aims at her closed hand (Damped Track on
# human.grip_point), so the handle meets the hand on every frame whatever the arm does
CASE_LEN = 1.15    # wheels to handle top (case 0.6 + handle 0.55 out of its top)
def pull_rig(P, case, side='l'):
    import human
    A = bpy.data.objects.new('case_pull', None); bpy.context.scene.collection.objects.link(A)
    case.parent = A; case.matrix_parent_inverse = Matrix(); case.location = (0, 0, 0.3); case.rotation_euler = (0, 0, 0)
    for h in case.children:        # the telescopic handle pulled out further, so the wheels trail 0.8 m behind her
        if h.name.startswith('case_h'): h.scale.z = 0.55 / 0.4; h.location.z = 0.575
    c = A.constraints.new('DAMPED_TRACK'); c.target = human.grip_point(P, side); c.track_axis = 'TRACK_Z'
    A.location = (0, 0, -100)
    return A

def pull_case(A, w, side='l', hand_z=0.80, lat=0.34):
    """wheels behind her on the side of the pulling hand; the case leans forward up to the hand"""
    f = w['face']; fw = Vector((math.cos(f), math.sin(f), 0)); rt = Vector((math.sin(f), -math.cos(f), 0))
    back = math.sqrt(max(0.05, CASE_LEN ** 2 - hand_z ** 2))
    sgn = -1.0 if side == 'l' else 1.0
    base = Vector(w['loc']); base.z = w['loc'].z
    A.location = base + rt * (sgn * lat) - fw * back
    A.rotation_euler = (0, 0, f)        # its narrow side towards her: 0.34 m out, it clears her coat and boots (clip check)
    A.constraints[0].influence = 1.0

def stand_case(A, loc, face):
    """let go: the case stands upright on its wheels"""
    A.constraints[0].influence = 0.0; A.location = Vector(loc); A.rotation_euler = (0, 0, face)

def _phone_off(P):
    if 'ph' in P:
        P['ph'].hide_render = P['screen'].hide_render = True
        P['ph'].hide_viewport = P['screen'].hide_viewport = True
    P['holding'] = False

def _phone_on(P):
    P['ph'].hide_render = P['screen'].hide_render = False
    P['ph'].hide_viewport = P['screen'].hide_viewport = False
    P['holding'] = True

def find_at(loc, tol=0.05):
    """the person standing at <loc> this frame (her root was placed there by the shot just before)"""
    if loc is None: return None
    L = Vector(loc)
    if L.z < -50: return None
    best = None
    for P in HUM:
        r = P['en_loc'] if acting(P) and P['root'].location.z > -50 else P['root'].location
        d = math.hypot(r.x - L.x, r.y - L.y)
        if d < tol and 'ph' in P and (best is None or d < best[0]): best = (d, P)
    return best[1] if best else None

# ---------------------------------------------------------------- the close-up phone: her own hand
# rig relative to her eyes (fw = where she faces, rt = her right): the phone where people hold it to read, the camera
# just over her right shoulder; numbers set on stills (the screen big enough to read, her head and shoulder clear)
PH_FW, PH_RT, PH_DN = 0.24, 0.07, 0.33
CAM_FW, CAM_RT, CAM_UP = -0.30, 0.46, 0.26
TG_FW, TG_RT, TG_DN = 0.06, -0.06, 0.02
PH_TOP = 1.0
GRIP_LOW = 0.035
FINGER_CURL = float(os.environ.get("FINGER_CURL", "0.9"))      # fingers along the back, the tips just round the far edge
GRIP_ACROSS = 0.028    # the phone sits further into the fingers (bone space +y): their tips came 2-3 cm onto the picture

def rig_h(P, who_loc, face, side=1.0):
    fw = Vector((math.cos(face), math.sin(face), 0)); rt = Vector((math.sin(face), -math.cos(face), 0)) * side
    head = Vector(who_loc) + Vector((0, 0, eye_z(P)))
    eye = head + rt * CAM_RT + fw * CAM_FW + Vector((0, 0, CAM_UP))
    phone = head + fw * PH_FW + rt * PH_RT - Vector((0, 0, PH_DN))
    target = phone + fw * TG_FW + rt * TG_RT - Vector((0, 0, TG_DN))
    return eye, target, phone, head

_close_rig0 = lf.close_rig
def close_rig(who_loc, face, side=1.0):
    P = find_at(who_loc) if on() else None
    if P is None: return _close_rig0(who_loc, face, side)
    return rig_h(P, who_loc, face, side)

WRIST_SPIN = 12.0    # deg the phone may turn in its own plane so her wrist stays in range

class _Null:
    def __enter__(self): return self
    def __exit__(self, *a): return False
KEPT = os.environ.get('EN_KEPT', '1') == '1'      # EN_KEPT=0: fit the phone grip on every frame (before 22 Dec)

# a performed arm at the close-up phone: the elbow hangs (as the kit's own hold has it) instead of taking the most
# comfortable swivel, which lifts it 6 cm, into the camera's line to the screen (elbow hint in body space, +- degrees)
EL_LOW, EL_SWING = (-0.22, 0.5, -0.57), 32.0
LOW_TILT, LOW_AT = 15.0, (-0.012, 0.046, 0.0)     # the low grip: the hand turned this many degrees (forearm more from below), the phone further out in the fingers and higher in the hand (m). Any deeper in the hand and the thumb folds past its limit over the lowest button
def _seat(P, side, low):
    """the phone's place in the hand: the kit's grip across its middle, or the low one that people tap with (the thumb gets to the buttons in the lower
    half). The phone itself stays where it is in the picture, only the hand goes lower. Returns the tag of the kept grip"""
    import human
    ph = P['ph']; tag = 'phone low' if low else 'phone'
    if tag == P.get('ph_seat', 'phone'): return tag
    if low: P['ph_seat0'] = (ph.location.copy(), ph.rotation_euler.copy(), P.get('ph_z0'))
    r = Matrix.Rotation(math.radians(LOW_TILT - 90.0), 3, 'Z'); l0, r0, z0 = P['ph_seat0']; kept = human._grip_store() or {}
    g, gm = (kept.get('%s %s %s' % (P['root'].name, side, k)) for k in (tag, 'phone')); ph.rotation_euler = r.to_euler() if low else r0
    ph.location = Vector(g['loc']) if g else (Vector(gm['loc']) if gm else l0) + r @ Vector(LOW_AT) if low else l0      # not fitted yet: down along the hand from the grip across the middle
    if low: P['ph_z0'] = ph.location.z
    elif z0 is None: P.pop('ph_z0', None)
    else: P['ph_z0'] = z0
    P.get('grasp_placed', set()).discard(ph.name); P['ph_seat'] = tag; return tag

def hold_at(P, phone_w, look_w, up=1.0, side='r', top=(0, 0, 1), low=False):
    """put her right hand where the phone centre lands on phone_w, screen facing look_w; up 0..1 blends from her hanging
    arm (phone away) to holding it; top = where the phone's top end points (world), as far as the screen's direction allows"""
    import human, arms_en
    arms_en.pin(P, side, min(1.0, max(0.0, up - 0.6) / 0.3))       # the camera aims at a raised phone: only the elbow may give way; on its way down the arm is free
    rest, T = P['rest'], P['T']; sgn = -1 if side == 'r' else 1
    Mb = P['body'].matrix_world.inverted()
    bpy.context.view_layer.update(); Mb = P['body'].matrix_world.inverted()
    C = Mb @ Vector(phone_w); e = Mb @ Vector(look_w)
    z = (e - C).normalized()
    # the phone stands upright for whoever looks at it (portrait in the camera, top up), the fingers then run across
    # the body to her left (right hand)
    wup = (Mb.to_3x3() @ Vector(top)).normalized()
    x = (wup - z * wup.dot(z)).normalized() * PH_TOP
    y = z.cross(x)
    M3 = Matrix((x, y, z)).transposed()
    hd = T['hd_' + side]
    tag = _seat(P, side, low)
    if 'ph_z0' in P: P['ph'].location.z = P['ph_z0']   # _unpress's ease-out never carries over to the next frame (same pose whatever frame renders first)
    off = human._phone_off(P, side)     # where the kit seated the phone in this hand (follows grasp.place)
    if low: M3 = M3 @ Matrix.Rotation(math.radians(-LOW_TILT), 3, 'Z')
    hd.location = C - M3 @ off - x * GRIP_LOW     # as human.hold_phone; the hand holds the lower part: the screen stays clear
    hd.rotation_euler = M3.to_euler()
    pb = P['arm'].pose.bones
    if acting(P):
        # a captured body: act's own arm solver takes the hand there; as the phone goes down (up 1 -> 0) the arm swings
        # back into the walk with the phone still in the hand (it used to vanish when it reached her side)
        def hold():
            sw = AE.act.SWIVEL; AE.act.SWIVEL = sw[abs(sw) <= math.radians(EL_SWING) + 1e-6]
            try: human._arm_to(P, side, hd.location.copy(), M3, Vector((EL_LOW[0], sgn * EL_LOW[1], rest['upperarm_' + side].z + EL_LOW[2])), free=(tuple(z), tuple(C), WRIST_SPIN))
            finally: AE.act.SWIVEL = sw
            with (human.kept_grip(P, side, tag) if KEPT else _Null()):
                human.grip(P, side, FINGER_CURL); _phone_on(P); human._fit(P, side, P['ph'], 'phone')
                if not os.environ.get('NOWRAP'): human._wrap_thumb(P, side, P['ph'], human.PHONE, human.PHONE_T)
            _unpress(P, side)
        AE.arm_part(P, side, hold, up); return
    k = 1.0 if up > 0.001 else 0.0      # she keeps hold all the way: pose_close_phone raises and lowers the phone itself
    pb['lowerarm_' + side].constraints['IK'].influence = k
    pb['hand_' + side].constraints['Copy Rotation'].influence = k
    T['el_' + side].location = Vector((-0.25, sgn * 0.55, rest['upperarm_' + side].z - 0.5))
    if k > 0.35:
        # joints stay human (limits.py, PR 27): elbow round the shoulder-wrist line and forearm roll first; the phone may
        # turn a little in its own plane (slight natural tilt is fine) but never moves: the close-up camera aims at it
        import limits
        for b in ('upperarm_', 'lowerarm_', 'hand_'): pb[b + side].matrix_basis = Matrix.Identity(4)   # no roll left from the last frame
        limits.fix_wrist(P, side, free=(tuple(z), tuple(C), WRIST_SPIN, 0.0))
    if k > 0.35:
        # one kept grip per figure and hand (human.kept_grip, main PR 77): fitted once, stored in blender/grips.json,
        # then put on as is on every frame and every machine (no flip between two answers, no per-frame fit)
        with (human.kept_grip(P, side, tag) if KEPT else _Null()):
            human.grip(P, side, k * FINGER_CURL)
            _phone_on(P)
            human._fit(P, side, P['ph'], 'phone')     # grasp.py: the fingers close until they touch the phone, never through
            if not os.environ.get('NOWRAP'): human._wrap_thumb(P, side, P['ph'], human.PHONE, human.PHONE_T)   # PR 30: thumb over the near edge, pad on the glass
        _unpress(P, side)
    else:
        human.grip(P, side, k * FINGER_CURL); _phone_off(P)

PH_OUT_MAX = 0.008     # m the phone may sit further out of the palm than the kit seated it
def _unpress(P, side):
    """after grip + fit + thumb wrap: if any finger, thumb or the palm still crosses the phone (it can on a frame where the
    thumb state carried over from earlier frames), let grasp settle the fingers, and if the palm itself is in the
    phone ease the phone out of the palm 2 mm at a time (screen side, at most PH_OUT_MAX)"""
    import grasp
    ph = P['ph']; objs = [o for o in grasp._meshes([ph]) if not o.hide_render]
    if not objs: return
    z0 = P.setdefault('ph_z0', ph.location.z)
    for _ in range(4):
        bpy.context.view_layer.update()
        r = grasp.check(P, objs, side)
        if not r['hits']: return
        grasp.settle(P, side, objs, max_iter=12)
        bpy.context.view_layer.update()
        if not grasp.check(P, objs, side)['hits']: return
        if ph.location.z - z0 >= PH_OUT_MAX - 1e-6: return
        ph.location.z = min(z0 + PH_OUT_MAX, ph.location.z + 0.002)

HUSH = False            # True during the throw-away first pose of a frame that is posed twice (shots._pose)
def hand_check(P, t):
    """HANDCHECK=1: human.hand_check after every held frame; hits are printed (HANDHIT) and counted in kit.LOG"""
    if HUSH: return
    if not os.environ.get('HANDCHECK'): return
    import human
    r = human.hand_check(P)
    # only what is rendered counts: the plain scanner box under the detailed one is evaluated (for grasp) but never seen
    per = {k: n for k, n in r['per'].items() if n and k in bpy.data.objects and not bpy.data.objects[k].hide_render}
    if per:
        kit.LOG['hand_hits'] = kit.LOG.get('hand_hits', 0) + 1
        extra = ''
        if os.environ.get('HANDWHERE'):
            import grasp
            for sd_, (objs, _) in P.get('held', {}).items():
                rr = grasp.check(P, [o for o in grasp._meshes(objs) if not o.hide_render], sd_, where=True)
                extra += ' %s bones %s depth %.1f mm' % (sd_, rr['bones'], rr['depth'] * 1000)
        print('HANDHIT %.2f %s %d %s%s' % (t, P['arm'].name, sum(per.values()), per, extra))

def joint_check(rid, t):
    """JOINTCHECK=1 (check mode, every posed frame): limits.check on every figure in the scene; joints past human range
    are printed (JOINTOVER) and counted in kit.LOG['joint_over'] (want 0)"""
    if not os.environ.get('JOINTCHECK'): return
    import limits
    bpy.context.view_layer.update()
    for P in HUM:
        if P['root'].scale.x < 0.05 or P['root'].matrix_world.translation.z < -40: continue   # parked / shrunk away
        r = limits.check(P)
        if r['over']:
            kit.LOG['joint_over'] = kit.LOG.get('joint_over', 0) + 1
            print('JOINTOVER %s %.2f %s %d %s' % (rid, t, P['arm'].name, r['over'], r['joints']))

def layer_check(rid, t):
    """JOINTCHECK=1: does a shoe show through a trouser leg or a waistband through a sweater in this picture? 3 or more seen
    points are printed (CLOTHES) and counted in kit.LOG['clothes'] (want 0)"""
    if not os.environ.get('JOINTCHECK'): return
    import checks
    for P in HUM:
        if 'tuck' not in P or P['root'].scale.x < 0.05 or P['root'].matrix_world.translation.z < -40: continue
        bad = {k: n for k, n in checks.layer_poke(P, bpy.context.scene.camera).items() if n >= 3}
        if bad:
            kit.LOG['clothes'] = kit.LOG.get('clothes', 0) + 1
            print('CLOTHES %s %.2f %s %s' % (rid, t, P['arm'].name, bad))

TAP_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'taps_en.json')      # the fitted thumbs; COMMIT it (delete a key to fit it again)
TAP_LIFT = 0.014
TAP_AT = dict(app=(0.80, 0.34), paying=(0.80, 0.34), planner=(0.76, 0.83), checkin=(0.78, 0.62), wait=(0.78, 0.62), slow=(0.72, 0.66), ticket=(0.72, 0.66),
              batt=(0.68, 0.56), off=(0.68, 0.56))      # what is tapped on each screen (u from the left, v from the top); the screen after a tap keeps its place
TAP_LOW = dict(planner=(0.85, 0.80), buy=(0.85, 0.80), slow=(0.85, 0.80), checkin=(0.88, 0.66), checkin_m=(0.88, 0.66), wait=(0.88, 0.66), ok=(0.88, 0.66), off=(0.80, 0.66))     # the same from the low grip: the right end of the button
def tap_at(P, screen, low=False): return (TAP_LOW if low else TAP_AT).get(screen, (0.88, 0.66) if low else (0.72, 0.66))
_TAPS = {}
def _tap_poses(P, uv, side):
    """the thumb over the button and on it ([3 quaternions], [3 quaternions]): fitted once per figure (named as in grips.json) and place, then kept in TAP_FILE"""
    import human, grasp
    if not _TAPS and os.path.exists(TAP_FILE): _TAPS.update(json.load(open(TAP_FILE)))
    key = '%s %s %.2f %.2f' % (P['root'].name, side, *uv)
    if key not in _TAPS:
        arm = P['arm']; pb = arm.pose.bones; names = ['thumb_0%d_%s' % (j, side) for j in (1, 2, 3)]; rest = [pb[n].rotation_quaternion.copy() for n in names]
        r = grasp.thumb_at(P, side, P['ph'], human.PHONE, uv, base=[q.copy() for q in rest]); touch = [pb[n].rotation_quaternion.copy() for n in names]
        # over the button: the same thumb, swung up at its base until its tip is TAP_LIFT off the glass
        W = arm.matrix_world; d = W @ pb[names[2]].tail - W @ pb[names[0]].head; n = (P['ph'].matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
        L = (W @ pb[names[0]].matrix).to_quaternion() @ touch[0].inverted(); hover = [L.inverted() @ Quaternion(d.cross(n).normalized(), math.asin(TAP_LIFT / d.length)) @ L @ touch[0]] + touch[1:]
        for nm, q in zip(names, rest): pb[nm].rotation_quaternion = q
        print('TAP fitted', key, 'off by %.1f mm, %d hits' % (1000 * r['err'], r['hits']), flush=True)
        _TAPS[key] = [[[round(c, 6) for c in q] for q in qs] for qs in (hover, touch)]
        both = {**(json.load(open(TAP_FILE)) if os.path.exists(TAP_FILE) else {}), **_TAPS}
        with open(TAP_FILE, 'w') as fh: json.dump(both, fh, indent=0, sort_keys=True)
    return [[Quaternion(q) for q in qs] for qs in _TAPS[key]]

def thumb_tap(P, over, down, uv, side='r'):
    """the thumb of the kept grip goes from its place at the edge to above the button at uv (over 0..1) and onto the glass (down 0..1)"""
    if over <= 1e-4 or P.get('ph') is None or P['ph'].hide_render: return
    hover, touch = _tap_poses(P, uv, side); pb = P['arm'].pose.bones
    for j, (h, d) in enumerate(zip(hover, touch), 1):
        b = pb['thumb_0%d_%s' % (j, side)]; q0 = b.rotation_quaternion.copy(); h = h.copy(); d = d.copy()
        if h.dot(d) < 0: d.negate()
        q1 = h.slerp(d, down)
        if q0.dot(q1) < 0: q1.negate()
        b.rotation_quaternion = q0.slerp(q1, over)

def thumb_press(P, press, uv=(0.72, 0.66), side='r'):
    """one tap (press 0..1, about 0.85 s): over the button, a short touch in the middle, back to the edge.
    (Until 26 Dec 2026 human.thumb's tap was put on here. It is a pose for the plain grip: on the kept grip the thumb turned
    163 degrees in one frame, away from the screen, and back 13 frames later.)"""
    s = lambda a, b: lkit.eio5((press - a) / (b - a))
    thumb_tap(P, s(0.0, 0.42) * (1 - s(0.58, 1.0)), s(0.34, 0.47) * (1 - s(0.53, 0.66)), uv, side)

_pcp0 = lf.pose_close_phone
def pose_close_phone(who_loc, face, up, t, screen=None, side=1.0, press=0.0, press_at=(0.03, -0.03), square=0.75, low=False):
    P = find_at(who_loc) if on() else None
    if P is None:
        if on() and who_loc is not None and Vector(who_loc).z > -50:
            kit.LOG.setdefault('close_phone_nofig', []).append(round(t, 2))
        return _pcp0(who_loc, face, up, t, screen, side, press, press_at, square)
    lf.PH['root'].location = (0, 0, -50); lf.PH['arm'].location = (0, 0, -50)     # the old floating hand stays away
    eye, target, phone, head = rig_h(P, who_loc, face, side)
    if screen: lf.set_image(P['scrm'], lf.PH['screens'][screen])
    if up <= 0.001 and not acting(P):
        _phone_off(P); return eye, target, phone
    raise_ = (1 - lf.eo(max(0.0, min(1.0, up)))) * (0.0 if acting(P) else 0.22)
    p = phone + Vector((math.sin(t * 1.3) * 0.003, 0, math.sin(t * 1.7 + 1) * 0.003 - raise_))
    look = (head + Vector((0, 0, 0.02))).lerp(eye, float(square))
    hold_at(P, p, look, up, low=low)
    if 0 < press < 1: thumb_press(P, press, tap_at(P, screen, low))
    import human, face
    rd = human._ss(max(0.0, min(1.0, (up - 0.2) / 0.65))) if acting(P) else 1.0      # as the phone goes down her head comes up with it (at one fixed height it snapped up 25 degrees in a frame: 0:46)
    if rd > 0.001: human.look(P, math.radians(28) * rd, 0.0)          # she reads it
    if rd < 0.5: hand_check(P, t); return eye, target, phone      # the phone is down: she looks where she goes
    bpy.context.view_layer.update()
    face.life(P, t, look_at=P['ph'].matrix_world.translation.copy(), reading=True)   # PR 42: both eyes on the screen, fewer blinks
    hand_check(P, t)
    return eye, target, phone

# ---------------------------------------------------------------- the wide-shot phone of F['you'] / F['tour']
def pose_arm(P, reach=0.0, lift=0.0, side=-1, ear=False):
    import human
    if not is_h(P): return lkit.pose_arm(P, reach, lift, side, ear)
    _phone_on(P)                  # shown first: grasp skips a hidden phone
    human.hold_phone(P, lift=min(1.0, 0.25 + lift), reach=max(0.0, reach))
    human.look(P, math.radians(25), 0.0)
    import face
    bpy.context.view_layer.update()
    face.life(P, _now(), look_at=P['ph'].matrix_world.translation.copy(), reading=True)   # eyes on the phone (PR 42)
    hand_check(P, bpy.context.scene.frame_current / 30.0)

def _img(key):
    m = lkit.tex_mat(key)
    for nd in m.node_tree.nodes:
        if nd.type == 'TEX_IMAGE' and nd.image: return nd.image
    return None

def phone_state(P, key, glow=None, t=0.0):
    if not is_h(P): return False
    img = _img(key)
    if img is not None: lf.set_image(P['scrm'], img)
    return True

def show_phone_parts(P, on_):
    if not is_h(P): return False
    if not on_: _phone_off(P)
    return True

def install():
    """route the pawn calls through here (only when humans are on)"""
    if not on(): return
    # steady fingers (from Reel 21, 18 Dec 2026): hand-set finger shapes with no living drift, so each grip is fitted
    # once and cached (posing a held-phone frame ~25 s -> ~7 s of Python) and no finger can flip between two fits
    # (the twitch Mads saw in Reel 20). Eyes, breath and the standing weight shift stay alive. EN_STEADY=0 = old.
    import human
    if os.environ.get('EN_STEADY', '1') == '1': human.ALIVE = 0.0
    # 22 Dec 2026 (Mads: the long videos get every improvement so far): forearm skin inside the cuffs (main PR 75; her
    # phone close-ups look along a raised forearm) and one kept phone grip per figure in blender/grips.json (PR 77)
    human.CUFFS = os.environ.get('EN_CUFFS', '1') == '1'
    if KEPT: human.GRIP_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'grips.json')
    kit.pose_pawn = pose_pawn
    if joint_check not in lkit.FRAME_CHECKS: lkit.FRAME_CHECKS.append(joint_check)
    if layer_check not in lkit.FRAME_CHECKS: lkit.FRAME_CHECKS.append(layer_check)
    lf.pose_walker = pose_walker
    lf.pose_close_phone = pose_close_phone
    lf.close_rig = close_rig
    if ACT:
        global AE
        import act_en; AE = act_en; act_en.install()

# ---------------------------------------------------------------- stairs: feet on the steps
def stair_ground(LS, step_y0=8.82, tread=0.36, rise=0.2, n=12, x0=-1.0, half_w=1.6):
    """f(x, y) -> world z of the step under (x, y) (the station's 12 stairs: treads 0.36 m, risers 0.2 m)"""
    def f(x, y):
        lx, ly = x - LS.x, y - LS.y
        if abs(lx - x0) > half_w or ly < step_y0: return LS.z
        i = min(n - 1, int((ly - step_y0) / tread))
        return LS.z + rise * (i + 1)
    return f

# ================================================================ real machines (pipeline3d/props, Mads yes 10 Dec 2026)
# props=0 on the command line keeps the old boxes. The props stand at the old machines' places; the shots keep their
# calls (lf.pose_machine, machine screens, the bus reader) and their close-ups are re-framed through remap(): a camera
# point near the old screen moves with the screen and comes closer by the size ratio, so the framing stays the same.
sys.path.insert(0, os.path.join(HERE, '..', '..', '..', 'pipeline3d', 'props'))
TEXEN = os.path.join(HERE, 'tex')
MAP = {}          # key -> (old point, new point, scale) in the frame the shot code uses
RD = {}           # bus reader dicts by letter

def props_on():
    return kit.K.get('props', 1) >= 1

def remap(key, p):
    if key not in MAP: return Vector(p)
    old, new, k = MAP[key]
    return new + (Vector(p) - old) * k

def mk(key):
    return MAP[key][2] if key in MAP else 1.0

def _hide(o):
    o.hide_render = True; o.hide_viewport = True

def real_machine(pos, face):
    """the props ticket machine in place of lf.build_machine's box (lf: front +y; props: front +x). lf's tickets, tray
    lamp and screen light stay (pose_machine drives them); the screen material becomes the props screen, and an open
    steel tray under the slot takes the five tickets (the props machine has a closed one)."""
    import props
    MC = lf.MC; keep = set(MC['tickets'])
    for o in MC['root'].children_recursive:
        if o.type == 'MESH' and o not in keep: _hide(o)
    R = props.ticket_machine(pos, face + math.pi / 2, name='tmach'); MC['props'] = R
    sm = R['screen_mat']; sm['tex_node'] = 'img'; MC['scr_mat'] = sm
    M = props.materials(); FX = 0.56 / 2 + 0.006; rt = R['root']
    props.rbox('tmach_otray', (0.20, 0.42, 0.012), M['steel'], rt, (FX + 0.10, -0.02, 0.649), r=0.006, edge=0.002, top=True)
    for sy in (-0.205, 0.165):
        props.rbox('tmach_otside', (0.20, 0.01, 0.05), M['steel'], rt, (FX + 0.10, sy, 0.649), r=0.0, edge=0.002, top=True)
    props.rbox('tmach_otlip', (0.012, 0.42, 0.045), M['steel'], rt, (FX + 0.194, -0.02, 0.649), r=0.004, edge=0.002, top=True)
    # lf local (x along the front, y out of it) = props local (-y, x)
    lf.SLOT = Vector((0.02, FX + 0.018, 0.735)); lf.TRAY = Vector((0.02, FX + 0.10, 0.663))
    for tk in MC['tickets']: tk.scale = (0.6, 0.6, 0.6)
    def ticket_rest(i):
        import random as _r; r = _r.Random(i * 7 + 3)
        return (Vector((lf.TRAY.x - 0.10 + i * 0.05 + (r.random() - 0.5) * 0.012, lf.TRAY.y + (r.random() - 0.5) * 0.03,
                        lf.TRAY.z + 0.003 + i * 0.0035)), (r.random() - 0.5) * 0.5 + (i - 2) * 0.08)
    lf.ticket_rest = ticket_rest
    MAP['scr'] = (Vector((0, 0.31, 1.36)), Vector((0, FX + 0.072, 1.32)), 0.85)     # 0.74 by size cut the title off
    MAP['tray'] = (Vector((0, 0.45, 0.78)), Vector((0.02, FX + 0.10, 0.70)), 0.7)
    return R

def real_readers(I, floor=0.45):
    """the props bus reader (yellow grab pole, grey housing) in place of lkit.build_reader's box on its pole; its screen
    shows the film's English words (tex/reader_en_*.png, drawn like props/bake_tex.py)"""
    import props
    sh = I['shake']
    for L in ('A', 'B'):
        hb = I['r' + L]
        for o in [hb] + list(hb.children_recursive):
            if o.type == 'MESH': _hide(o)
        name = hb.name
        for o in sh.children:
            if o.name.startswith(name + '_pole'): _hide(o)
        f = hb.rotation_euler.z
        foot = hb.location - Vector((0.075 * math.cos(f), 0.075 * math.sin(f), 0)); foot.z = floor
        R = props.pole_reader((0, 0, 0), f, z=1.20, pole_h=2.78 - floor, name='rd' + L + '_pro')
        R['root'].parent = sh; R['root'].location = foot
        props.screen(R, os.path.join(TEXEN, 'reader_en_idle.png'))
        RD[L] = R
    hbA = I['rA']; f = hbA.rotation_euler.z
    old = hbA.location + Vector((0.0505 * math.cos(f), 0.0505 * math.sin(f), 0.075))
    rr = 0.0175 + 0.025 + 0.0785
    new = hbA.location - Vector((0.075 * math.cos(f), 0.075 * math.sin(f), 0)) + Vector((rr * math.cos(f), rr * math.sin(f), 0))
    new.z = floor + 1.20 + 0.072
    MAP['rd'] = (old, new, 0.086 / 0.19)

def reader_show(I, L, key):
    """key 'idle' | 'fejl' (the film's names); True when the props reader took it"""
    if L not in RD: return False
    import props
    props.screen(RD[L], os.path.join(TEXEN, 'reader_en_error.png' if key == 'fejl' else 'reader_en_idle.png'))
    return True

def english_scanner(R):
    """the inspector's reader speaks the film's language (2:44 said "Ikke gyldig"); tex/scanner_en_*.png, drawn with props/bake_tex.py's own functions"""
    import props
    R['states'] = {k: os.path.join(TEXEN, 'scanner_en_%s.png' % v) for k, v in (('idle', 'scan'), ('ok', 'ok'), ('bad', 'bad'))}
    props.screen(R, 'idle')

def real_scanner(sc, hide_names=('scan_b', 'scan_w')):
    """the desk scenes' handheld (an empty with a box): the props scanner at the same size, window at -y like the box"""
    import props
    for o in sc.children:
        if o.type == 'MESH' and o.name.split('.')[0] in hide_names: _hide(o)
    R = props.scanner('desk_scanner', parent=sc, size=(0.14, 0.34, 0.06))
    english_scanner(R)
    for o in sc.children:          # its red flash comes out of the window end (+y, where the light already points)
        if o.type == 'LIGHT' and o.name.startswith('scan_l'): o.location.y = 0.19
    return R
