# pipeline3d/longform/bake.py: solve the animation once, store it, and let every later run replay it.
#
# Why: posing the people (grip fit, living fingers, joint limits) is Python that runs on one CPU core for every
# sub-frame of the motion blur. On the PC that was 25-55 s of a 65-300 s frame while the graphics card sat idle, and
# the same pose solved twice is not exactly the same pose, so a finger could be steady in the check and flip in the
# final. A bake holds, for every frame of a render id, the scene at the frame and at the end of its shutter. A replay
# puts that state back in a fraction of a second, in any order, on any machine that builds the same scene. The check,
# the preview and the final frames then all show the one pose that was solved.
#
# What a snapshot holds (everything a pose function is known to touch; `bakecheck` is the net for the rest):
#   objects: matrix_basis, matrix_parent_inverse, color, hide_render, parent / parent type / parent bone, slot materials
#   pose bones: matrix_basis (constraints stay live: Blender's own IK is fast, the slow part was the Python solver),
#   constraints on objects and bones: influence, mute, pole angle, target names
#   lights, cameras, shape keys, unlinked node inputs and image nodes of every material, world and node group,
#   the scene camera, exposure and gamma
# Only what differs from the freshly built scene is written, so a bake of a Reel is a few MB.
#
# Use (through the runner, see RUNNER.md):   shots.py -- bake 10 1 all          writes <video>/blender/bake/<id>.npz
#                                            shots.py -- bakecheck 25 8 all     a few frames solved and replayed, compared
#                                            LKIT_REPLAY=1 shots.py -- seqmb ...   (or steady, check, clip, sentinel, seq)
import bpy, json, os, hashlib, math
import numpy as np
from mathutils import Matrix

F32 = np.float32

JUMP_M = 0.5; JUMP_DEG = 60.0      # more than this inside one shutter is a jump (a swap, a parked prop), not travel
def _m(v): return Matrix(np.asarray(v, dtype=float).reshape(4, 4).tolist())

class Scene:
    """the index of everything that can change, fixed once the scene is built; num() and disc() read it, put() writes it"""
    def __init__(self):
        sc = bpy.context.scene; self.sc = sc
        self.obs = sorted(bpy.data.objects, key=lambda o: o.name); self.items = []; self.ditems = []; n = 0
        def add(kind, ref, size):
            nonlocal n; self.items.append((kind, ref, n, n + size)); n += size
        for o in self.obs: add('ob_mb', o, 16)
        for o in self.obs: add('ob_pi', o, 16)
        for o in self.obs: add('ob_col', o, 4)
        self.arms = [o for o in self.obs if o.type == 'ARMATURE']
        for a in self.arms:
            for pb in a.pose.bones: add('pb', pb, 16)
        self.cons = [(c, o.name) for o in self.obs for c in o.constraints] + [(c, a.name + '/' + pb.name) for a in self.arms for pb in a.pose.bones for c in pb.constraints]
        for c, _ in self.cons: add('con', c, 2)
        self.lights = sorted(bpy.data.lights, key=lambda l: l.name)
        for l in self.lights: add('light', l, 7)
        self.cams = sorted(bpy.data.cameras, key=lambda c: c.name)
        for c in self.cams: add('cam', c, 7)
        self.keys = [kb for k in sorted(bpy.data.shape_keys, key=lambda k: k.name) for kb in k.key_blocks]
        for kb in self.keys: add('key', kb, 1)
        self.trees = [('M:' + m.name, m.node_tree) for m in sorted(bpy.data.materials, key=lambda m: m.name) if m.node_tree] + \
                     [('W:' + w.name, w.node_tree) for w in sorted(bpy.data.worlds, key=lambda w: w.name) if w.node_tree] + \
                     [('G:' + g.name, g) for g in sorted(bpy.data.node_groups, key=lambda g: g.name)]
        self.inputs = []; self.imgs = []
        for tn, nt in self.trees:
            for nd in sorted(nt.nodes, key=lambda x: x.name):
                if nd.type == 'TEX_IMAGE': self.imgs.append(nd)
                for i, inp in enumerate(nd.inputs):
                    if inp.is_linked or not hasattr(inp, 'default_value'): continue
                    try: v = inp.default_value; size = 1 if isinstance(v, (int, float)) else len(v)
                    except Exception: continue
                    if isinstance(v, str): continue
                    self.inputs.append((inp, size)); add('inp', inp, size)
        add('scene', sc, 2)
        self.n = n; self.starts = np.array([it[2] for it in self.items])
        # discrete state: one python value per entry
        for o in self.obs: self.ditems.append(('ob_d', o))
        for c, _ in self.cons: self.ditems.append(('con_d', c))
        for nd in self.imgs: self.ditems.append(('img', nd))
        for c in self.cams: self.ditems.append(('cam_d', c))
        self.ditems.append(('scene_d', sc))
        self.names = [o.name for o in self.obs] + [nm for _, nm in self.cons] + [tn for tn, _ in self.trees] + ['%s:%d' % (a.name, len(a.pose.bones)) for a in self.arms]

    def num(self):
        v = np.empty(self.n, dtype=F32); N = len(self.obs); k = 0
        v[k:k + N * 16] = np.array([o.matrix_basis for o in self.obs], dtype=F32).ravel(); k += N * 16
        v[k:k + N * 16] = np.array([o.matrix_parent_inverse for o in self.obs], dtype=F32).ravel(); k += N * 16
        v[k:k + N * 4] = np.array([o.color[:] for o in self.obs], dtype=F32).ravel(); k += N * 4
        for arm in self.arms:
            nb = len(arm.pose.bones)
            if nb: v[k:k + nb * 16] = np.array([pb.matrix_basis for pb in arm.pose.bones], dtype=F32).ravel(); k += nb * 16
        for c, _ in self.cons: v[k] = c.influence; v[k + 1] = getattr(c, 'pole_angle', 0.0); k += 2
        for l in self.lights:
            v[k:k + 7] = (l.energy, l.color[0], l.color[1], l.color[2], getattr(l, 'shadow_soft_size', 0.0), getattr(l, 'size', 0.0), getattr(l, 'spot_size', 0.0)); k += 7
        for c in self.cams:
            v[k:k + 7] = (c.lens, c.dof.focus_distance, c.dof.aperture_fstop, c.shift_x, c.shift_y, c.clip_start, c.clip_end); k += 7
        for kb in self.keys: v[k] = kb.value; k += 1
        for inp, size in self.inputs:
            dv = inp.default_value
            if size == 1: v[k] = dv
            else: v[k:k + size] = dv[:]
            k += size
        v[k] = self.sc.view_settings.exposure; v[k + 1] = self.sc.view_settings.gamma
        return v

    def disc(self):
        d = []
        for kind, r in self.ditems:
            if kind == 'ob_d': d.append([r.hide_render, r.parent.name if r.parent else '', r.parent_type, r.parent_bone, [s.material.name if s.material else '' for s in r.material_slots]])
            elif kind == 'con_d':
                t = getattr(r, 'target', None); p = getattr(r, 'pole_target', None)
                d.append([r.mute, t.name if t else '', getattr(r, 'subtarget', ''), p.name if p else '', getattr(r, 'chain_count', 0)])
            elif kind == 'img': d.append(r.image.name if r.image else '')
            elif kind == 'cam_d': d.append([r.dof.use_dof, r.dof.focus_object.name if r.dof.focus_object else ''])
            else: d.append(r.camera.name if r.camera else '')
        return d

    def put(self, i, va, vb=None, u=0.0):
        """write numeric item i: va at the frame, blended towards vb (the shutter end) by u"""
        kind, r, a, b = self.items[i]; x = va[a:b]; y = None if vb is None or u <= 0.0 else vb[a:b]
        if kind in ('ob_mb', 'pb'):
            M = _m(x) if y is None else _m(x).lerp(_m(y), u)
            r.matrix_basis = M
        elif kind == 'ob_pi': r.matrix_parent_inverse = _m(x)
        else:
            z = x if y is None else x + (y - x) * u
            if kind == 'ob_col': r.color = z.tolist()
            elif kind == 'con':
                r.influence = float(z[0])
                if hasattr(r, 'pole_angle'): r.pole_angle = float(z[1])
            elif kind == 'light':
                r.energy = float(z[0]); r.color = z[1:4].tolist()
                for nm, q in (('shadow_soft_size', z[4]), ('size', z[5]), ('spot_size', z[6])):
                    if hasattr(r, nm) and abs(getattr(r, nm) - float(q)) > 1e-7: setattr(r, nm, float(q))
            elif kind == 'cam':
                r.lens = float(z[0]); r.dof.focus_distance = float(z[1]); r.dof.aperture_fstop = float(z[2]); r.shift_x = float(z[3]); r.shift_y = float(z[4])
                r.clip_start = float(z[5]); r.clip_end = float(z[6])
            elif kind == 'key': r.value = float(z[0])
            elif kind == 'inp': r.default_value = float(z[0]) if b - a == 1 else z.tolist()
            else: r.view_settings.exposure = float(z[0]); r.view_settings.gamma = float(z[1])

    def putd(self, j, val):
        kind, r = self.ditems[j]
        if kind == 'ob_d':
            hr, par, pt, pbn, mats = val
            if r.hide_render != hr: r.hide_render = hr
            if (r.parent.name if r.parent else '') != par: r.parent = bpy.data.objects.get(par) if par else None
            if r.parent_type != pt: r.parent_type = pt
            if r.parent_bone != pbn: r.parent_bone = pbn
            for s, mn in zip(r.material_slots, mats):
                if (s.material.name if s.material else '') != mn: s.material = bpy.data.materials.get(mn) if mn else None
        elif kind == 'con_d':
            r.mute = val[0]
            if hasattr(r, 'target'): r.target = bpy.data.objects.get(val[1]) if val[1] else None
            if hasattr(r, 'subtarget'): r.subtarget = val[2]
            if hasattr(r, 'pole_target'): r.pole_target = bpy.data.objects.get(val[3]) if val[3] else None
            if hasattr(r, 'chain_count'): r.chain_count = val[4]
        elif kind == 'img': r.image = bpy.data.images.get(val) if val else None
        elif kind == 'cam_d': r.dof.use_dof = val[0]; r.dof.focus_object = bpy.data.objects.get(val[1]) if val[1] else None
        else: r.camera = bpy.data.objects.get(val) if val else r.camera

    def items_of(self, idx):
        """the numeric items a set of flat indices falls in"""
        return np.unique(np.searchsorted(self.starts, idx, side='right') - 1)

    def print_of(self, v0):
        h = hashlib.sha256('|'.join(self.names).encode()); h.update(np.round(v0.astype(np.float64), 3).tobytes()); return h.hexdigest()[:12]


class Baker:
    """bake mode: add(rid, frame, 0|1) after each solved state, save(rid) at the end of a render id"""
    def __init__(self, workdir, meta):
        self.S = Scene(); self.v0 = self.S.num(); self.d0 = self.S.disc(); self.dir = os.path.join(workdir, 'bake'); os.makedirs(self.dir, exist_ok=True)
        self.meta = dict(meta, print=self.S.print_of(self.v0), n=int(self.S.n)); self.rows = {}
    def add(self, frame, end):
        v = self.S.num(); idx = np.nonzero(v != self.v0)[0].astype(np.int32); d = self.S.disc()
        self.rows[(frame, end)] = (idx, v[idx], {j: x for j, x in enumerate(d) if x != self.d0[j]})
    def save(self, rid):
        frames = sorted({f for f, _ in self.rows}); union = np.unique(np.concatenate([r[0] for r in self.rows.values()] + [np.empty(0, np.int32)]))
        pos = {int(i): k for k, i in enumerate(union)}; A = np.tile(self.v0[union], (len(frames), 1)); B = A.copy(); dj = {}
        for (f, end), (idx, vals, dd) in self.rows.items():
            (B if end else A)[frames.index(f), [pos[int(i)] for i in idx]] = vals
            if dd: dj['%d:%d' % (f, end)] = {str(j): x for j, x in dd.items()}
        p = os.path.join(self.dir, rid + '.npz')
        np.savez_compressed(p, idx=union.astype(np.int32), frames=np.array(frames, np.int32), A=A, B=B, disc=json.dumps(dj), meta=json.dumps(self.meta))
        self.rows = {}; return {'frames': len(frames), 'channels': int(len(union)), 'kb': round(os.path.getsize(p) / 1024.0, 1)}


class Replay:
    """the pose function of a replayed run: Replay(workdir, cur, shutter)(scene)"""
    def __init__(self, workdir, cur, sh, strict=True):
        self.S = Scene(); self.v0 = self.S.num(); self.d0 = self.S.disc(); self.dir = os.path.join(workdir, 'bake'); self.cur = cur; self.sh = sh
        self.files = {}; self.prev = np.empty(0, np.int64); self.prevd = set(); self.print = self.S.print_of(self.v0); self.strict = strict; self.solver = None
        self.motion = False; self.held = {}
    @staticmethod
    def meta(workdir):
        ms = [json.loads(str(np.load(os.path.join(workdir, 'bake', f))['meta'])) for f in sorted(os.listdir(os.path.join(workdir, 'bake'))) if f.endswith('.npz')] if os.path.isdir(os.path.join(workdir, 'bake')) else []
        if not ms: raise RuntimeError('LKIT_REPLAY is set but %s holds no bake: run `shots.py -- bake 10 1 all` first' % os.path.join(workdir, 'bake'))
        return ms[0]
    def load(self, rid):
        if rid not in self.files:
            p = os.path.join(self.dir, rid + '.npz')
            if not os.path.isfile(p): raise RuntimeError('no bake for render id %s (%s)' % (rid, p))
            z = np.load(p); m = json.loads(str(z['meta']))
            if m['print'] != self.print or m['n'] != self.S.n:
                raise RuntimeError('the bake of %s was made on a different scene (bake %s / %d values, this scene %s / %d): same kit commit, same people library, and build the ids the bake names (%s)'
                                   % (rid, m['print'], m['n'], self.print, self.S.n, ' '.join(m.get('ids', []))))
            self.files[rid] = dict(idx=z['idx'].astype(np.int64), frames={int(f): k for k, f in enumerate(z['frames'])}, A=z['A'], B=z['B'], disc=json.loads(str(z['disc'])))
            self.files[rid]['items'] = self.S.items_of(self.files[rid]['idx'])
        return self.files[rid]
    def has(self, rid, f):
        try: return f in self.load(rid)['frames']
        except RuntimeError: return False
    def movers(self, rid, f):
        """the items Cycles' own motion blur may move inside the shutter of frame f: object and bone transforms that
        travel, not jump. A plane scaled to nothing for a screen swap, a prop parked far away or a figure that turns up
        in one step would render as a streak, so those hold their frame value (the count is kept in self.held)."""
        F = self.load(rid); key = (rid, f)
        if key not in F.setdefault('movers', {}):
            k = F['frames'][f]; va = self.v0.copy(); va[F['idx']] = F['A'][k]; vb = self.v0.copy(); vb[F['idx']] = F['B'][k]; mv = []; held = 0
            for i in F['items']:
                kind, r, a, b = self.S.items[int(i)]
                if kind not in ('ob_mb', 'pb') or np.array_equal(va[a:b], vb[a:b]): continue
                A = _m(va[a:b]); B = _m(vb[a:b]); sa = A.to_scale(); sb = B.to_scale()
                jump = (A.translation - B.translation).length > JUMP_M or min(min(sa), min(sb)) < 1e-3 or max(max(sa[j], sb[j]) / max(min(sa[j], sb[j]), 1e-9) for j in range(3)) > 1.5 \
                    or A.to_quaternion().rotation_difference(B.to_quaternion()).angle > math.radians(JUMP_DEG)
                if jump: held += 1
                else: mv.append(int(i))
            F['movers'][key] = (mv, va, vb); self.held['%s:%d' % key] = held
        return F['movers'][key]
    def __call__(self, sc, *_):
        rid = self.cur['id']; f = sc.frame_current; sub = sc.frame_subframe; F = self.load(rid)
        if self.motion:      # called by Cycles at the motion steps of a blurred render: move the travelling transforms only
            mv, va, vb = self.movers(rid, f); u = min(1.0, max(0.0, sub / self.sh))
            if os.environ.get('BAKE_TRACE'): print('MOTION STEP', rid, f, round(sub, 4), 'u', round(u, 3), 'movers', len(mv), 'held', self.held.get('%s:%d' % (rid, f)))
            for i in mv: self.S.put(i, va, vb, u)
            return
        if f not in F['frames']:
            if self.solver is not None and not self.strict: self.dirty = True; return self.solver(sc)
            raise RuntimeError('frame %d of %s is not in the bake' % (f, rid))
        if getattr(self, 'dirty', False):      # the solver ran in between (bakecheck, a still off the bake): find what it left
            self.prev = self.S.items_of(np.nonzero(self.S.num() != self.v0)[0]); d = self.S.disc(); self.prevd = {j for j, x in enumerate(d) if x != self.d0[j]}; self.dirty = False
        k = F['frames'][f]; va = self.v0.copy(); va[F['idx']] = F['A'][k]; vb = None; u = 0.0
        if sub > 1e-6: vb = self.v0.copy(); vb[F['idx']] = F['B'][k]; u = min(1.0, sub / self.sh)
        for i in np.setdiff1d(self.prev, F['items']): self.S.put(int(i), self.v0)          # what another id left behind
        for i in F['items']: self.S.put(int(i), va, vb, u)
        self.prev = F['items']
        # discrete state follows the frame; it takes the shutter-end value only at the very end of the shutter
        dd = dict(F['disc'].get('%d:0' % f, {}))
        if u >= 1.0: dd = dict(F['disc'].get('%d:1' % f, dd))
        now = {int(j) for j in dd}
        for j in self.prevd - now: self.S.putd(j, self.d0[j])
        for j, x in dd.items(): self.S.putd(int(j), x)
        self.prevd = now


def compare(S, v1, v2):
    """two numeric snapshots: the largest difference per kind of thing, and the worst items by name"""
    out = {}; worst = []
    for i, (kind, r, a, b) in enumerate(S.items):
        d = float(np.abs(v1[a:b] - v2[a:b]).max()) if b > a else 0.0
        if d > out.get(kind, 0.0): out[kind] = round(d, 5)
        if d > 1e-3: worst.append((round(d, 4), kind, getattr(r, 'name', '?')))
    return out, sorted(worst, reverse=True)[:6]
