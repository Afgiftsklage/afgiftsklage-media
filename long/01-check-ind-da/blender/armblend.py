"""armblend.py: act.set_arm of the pinned kit (pipeline3d/humans/act.py, media main 3f5b588) with one thing added: a hand and a
forearm that turn from a hanging arm to a flat card on a reader never whip round.

Between two poses almost half a turn apart "the short way round" flips from one frame to the next: at 2:59 (178.97 s), as she
takes her card back from the reader and walks on, her forearm and hand spun 113 degrees in one frame. The wrist hardly moved, so
no check of joint positions saw it (tools/turnaudit.py does). There they now go the way a forearm and a wrist can turn, which has only one
answer. The hand's part is the kit's own later fix (4eb33f5); the forearm's part is new. Below 115 degrees apart nothing changes."""
import math
FAR = [0.0]          # the most any arm needed of it since this was last set to 0 (tools/turnaudit.py)

def install(act):
    import bpy
    from mathutils import Matrix, Vector
    _bs, _swivel, _keep_wrist, ss = act._bs, act._swivel, act._keep_wrist, act.ss
    deg = lambda a, b: math.degrees(2 * math.acos(min(1.0, abs(a.dot(b)))))
    def carry(r, x): return r.col[1].normalized().rotation_difference(x).to_matrix() @ r      # r swung the shortest way until it points along x
    def set_arm(P, A, B, k, kf=None, lift=0.0, elbow=None):
        s = A['side']; pb = P['arm'].pose.bones; kf = k if kf is None else kf
        pb['lowerarm_' + s].constraints['IK'].influence = 0.0; pb['hand_' + s].constraints['Copy Rotation'].influence = 0.0
        def mixr(a, b, x): return a.to_quaternion().slerp(b.to_quaternion(), x).to_matrix()
        c = mixr(A['clavicle'], B['clavicle'], k); ch = A['clavicle'].translation
        Mc = Matrix.Translation(ch) @ c.to_4x4()
        So = (A['clavicle'].inverted() @ A['upperarm'].translation); S = Mc @ So
        wa, wb = A['hand'].translation, B['hand'].translation
        W = wa.lerp(wb, k); W.z += lift * math.sin(math.pi * k) if 0 < k < 1 else 0.0
        l1 = (A['lowerarm'].translation - A['upperarm'].translation).length; l2 = (A['hand'].translation - A['lowerarm'].translation).length
        ea = _swivel(A['upperarm'].translation, A['lowerarm'].translation, wa); eb = _swivel(B['upperarm'].translation, B['lowerarm'].translation, wb)
        for e, o in ((ea, eb), (eb, ea)):
            if e.length < 0.04: e += (o.normalized() if o.length > 1e-6 else Vector((-1, 0, -0.3))) * 0.02 * (1 - e.length / 0.04)
        e = ea.normalized().lerp(eb.normalized(), k)
        if elbow is not None: e = e + Vector(elbow) * math.sin(math.pi * k)
        v = W - S; d = min(v.length, (l1 + l2) * 0.9995); u = v.normalized(); e = e - u * e.dot(u); e.normalize()
        ca = max(-1.0, min(1.0, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))); E = S + (u * ca + e * math.sqrt(1 - ca * ca)) * l1; W = S + u * d
        def limb(x, a, b): return mixr(carry(a.to_3x3(), x), carry(b.to_3x3(), x), k)
        Mu = Matrix.Translation(S) @ limb((E - S).normalized(), A['upperarm'], B['upperarm']).to_4x4()
        M0 = P['M0']; x = (W - E).normalized(); rl = limb(x, A['lowerarm'], B['lowerarm'])
        fl = float(ss((deg(carry(A['lowerarm'].to_3x3(), x).to_quaternion(), carry(B['lowerarm'].to_3x3(), x).to_quaternion()) - 115.0) / 40.0))
        if fl > 0.0:            # the forearm's twist against the upper arm, from the one pose's to the other's
            rel = (M0['upperarm_' + s].inverted() @ M0['lowerarm_' + s]).to_3x3()
            def twist(up, lo):
                y = lo.col[1].normalized(); r = carry(up @ rel, y); a, b = r.col[0], lo.col[0]
                return math.atan2(a.cross(b).dot(y), a.dot(b))
            ta, tb = (twist(X['upperarm'].to_3x3(), X['lowerarm'].to_3x3()) for X in (A, B))
            an = Matrix.Rotation(ta + (tb - ta) * k, 3, x) @ carry(Mu.to_3x3() @ rel, x); rl = mixr(rl, an, fl)
        Ml = Matrix.Translation(E) @ rl.to_4x4()
        qa, qb = A['hand'].to_quaternion(), B['hand'].to_quaternion(); fh = max(fl, float(ss((deg(qa, qb) - 115.0) / 40.0))); qh = qa.slerp(qb, k)
        if fh > 0.0:
            ra, rb = (X['lowerarm'].to_quaternion().inverted() @ X['hand'].to_quaternion() for X in (A, B)); qh = qh.slerp(Ml.to_quaternion() @ ra.slerp(rb, k), fh)
        FAR[0] = max(FAR[0], fl, fh)
        Mh = Matrix.Translation(W) @ qh.to_matrix().to_4x4()
        par = P['par']; prev = P['_M'][par['clavicle_' + s]]; pn = par['clavicle_' + s]
        for b, m in (('clavicle_' + s, Mc), ('upperarm_' + s, Mu), ('lowerarm_' + s, Ml), ('hand_' + s, Mh)):
            pb[b].matrix_basis = (M0[pn].inverted() @ M0[b]).inverted() @ prev.inverted() @ m
            prev = m; pn = b; P['_M'][b] = m
        for n, q in B['fing'].items():
            pb[n].rotation_mode = 'QUATERNION'; pb[n].rotation_quaternion = A['fing'][n].slerp(q, kf)
        bpy.context.view_layer.update(); _keep_wrist(P, s)
    act.set_arm = set_arm
