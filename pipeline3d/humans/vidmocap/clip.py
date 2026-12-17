"""Landmarks (extract.py) -> a motion clip our figures can play (play.py). numpy only, no Blender.

  python -I clip.py <landmarks.json> <clip.json> [--sigma 1.5] [--hand-sigma 2.0] [--head-zero t]

Per frame the clip holds, all in the actor's CHEST frame (x forward, y the actor's left, z up; the pelvis frame turned
by the torso bend), so they fit any figure:
  bend           forward lean of the upper body (radians, + = forward), for pose(bend=) / sit()
  head           [pitch, yaw] for look() (pitch + = down, yaw + = to the figure's left)
  l / r          wrist and elbow as offsets from the shoulder, divided by the actor's arm length (the player multiplies
                 by the figure's arm length); r3 = hand rotation (columns x, y = towards the fingers, z = out of the palm);
                 curl = {finger: [j1, j2, j3]} flex angles from a straight finger (radians, + = towards the palm),
                 thumb = [j2, j3]. A hand MediaPipe lost for more than --max-gap frames is null (player: relaxed hand).
Assumes the phone stands upright and still (its 'up' is the world's up); the actor's pelvis is the figure's root.
"""
import argparse, json, math
import numpy as np

LS, RS, LE, RE, LW, RW, LH, RH, NOSE, LEAR, REAR = 11, 12, 13, 14, 15, 16, 23, 24, 0, 7, 8
FINGERS = (('index', 5), ('middle', 9), ('ring', 13), ('pinky', 17))
HEAD_PITCH0 = 0.0   # nose-below-ear offset for a level head; set from the round trip (see README)

def cam2up(a):
    """MediaPipe camera axes (x right, y down, z away) -> right-handed z-up camera axes (x right, y away, z up)"""
    a = np.asarray(a, float)
    return np.stack([a[..., 0], a[..., 2], -a[..., 1]], -1)

def fill(arr, ok, max_gap):
    """linear fill of missing frames (ok False) inside gaps of <= max_gap frames; returns arr, new ok"""
    n = len(arr); ok = ok.copy(); out = arr.copy()
    idx = np.flatnonzero(ok)
    if len(idx) == 0: return out, ok
    for a, b in zip(idx[:-1], idx[1:]):
        if 1 < b - a <= max_gap + 1:
            for i in range(a + 1, b):
                u = (i - a) / (b - a); out[i] = out[a] * (1 - u) + out[b] * u; ok[i] = True
    return out, ok

def smooth(arr, ok, sigma):
    """gaussian smoothing over time, only across valid frames (runs of ok)"""
    if sigma <= 0: return arr
    r = int(3 * sigma + 0.5); k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    out = arr.copy(); n = len(arr)
    for i in range(n):
        if not ok[i]: continue
        acc = 0; w = 0
        for j in range(-r, r + 1):
            m = i + j
            if 0 <= m < n and ok[m]: acc = acc + k[j + r] * arr[m]; w += k[j + r]
        out[i] = acc / w
    return out

def unit(v):
    n = np.linalg.norm(v, axis=-1, keepdims=True); return v / np.maximum(n, 1e-9)

def roty(b):
    c, s = math.cos(b), math.sin(b); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])

def signed(a, b, n):
    """angle a->b, + when b turns towards n (the palm side)"""
    a = unit(a); b = unit(b)
    ang = math.acos(max(-1.0, min(1.0, float(a @ b))))
    return ang if (b - a) @ n >= 0 else -ang

def hand_frame(h, side):
    """hand landmarks (21x3, z-up camera axes) -> 3x3 columns x, y (wrist -> middle knuckle), z (out of the palm)"""
    y = unit(h[9] - h[0])
    n = np.cross(h[5] - h[0], h[17] - h[0])          # index x pinky knuckles
    z = unit(-n if side == 'l' else n)
    z = unit(z - y * (z @ y)); x = np.cross(y, z)
    return np.stack([x, y, z], 1)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('src'); ap.add_argument('out')
    ap.add_argument('--sigma', type=float, default=1.5); ap.add_argument('--hand-sigma', type=float, default=2.0)
    ap.add_argument('--max-gap', type=int, default=12)
    ap.add_argument('--flip-margin', type=float, default=0.6)
    ap.add_argument('--no-fix-depth', dest='fix_depth', action='store_false')
    ap.add_argument('--facing', choices=('fixed', 'track'), default='fixed', help='body turn: one for the take, or tracked')
    ap.add_argument('--head-zero', type=float, default=None, help='time (s) where the actor looks straight ahead')
    a = ap.parse_args()
    D = json.load(open(a.src)); F = D['frames']; n = len(F)
    body = np.zeros((n, 33, 3)); bok = np.zeros(n, bool)
    hands = {s: np.zeros((n, 21, 3)) for s in 'lr'}; hok = {s: np.zeros(n, bool) for s in 'lr'}; flips = {'l': 0, 'r': 0}
    facev = np.zeros((n, 3)); fok = np.zeros(n, bool)
    for i, f in enumerate(F):
        if f.get('pose'): body[i] = cam2up(np.array(f['pose'])[:, :3]); bok[i] = True
        for s in 'lr':
            h = (f.get('hands') or {}).get(s)
            if h:
                h = np.array(h); chi = (f.get('chi') or {}).get(s, 0.0)
                c3 = np.cross(h[5] - h[0], h[17] - h[0]); c3 = c3[2] / max(1e-9, np.linalg.norm(h[5] - h[0]) * np.linalg.norm(h[17] - h[0]))
                if abs(chi) > 0.15 and c3 * chi < 0: h[:, 2] = -h[:, 2]; flips[s] += 1   # depth came out mirrored
                hands[s][i] = cam2up(h); hok[s][i] = True
        if f.get('face'):
            M = np.array(f['face'])[:3, :3]; v = M[:, 2]               # face forward, OpenGL camera axes (x right, y up, z to viewer)
            facev[i] = np.array([v[0], -v[2], v[1]]); fok[i] = True
    body, bok = fill(body, bok, a.max_gap); body = smooth(body, bok, a.sigma)
    facev, fok = fill(facev, fok, a.max_gap); facev = smooth(facev, fok, a.sigma)
    for s in 'lr':
        hands[s], hok[s] = fill(hands[s], hok[s], a.max_gap); hands[s] = smooth(hands[s], hok[s], a.hand_sigma)
    # bone lengths: depth from one camera comes out short, so take a high percentile, the same for both sides
    seg = lambda A, B: np.linalg.norm(body[bok, B] - body[bok, A], axis=1)
    Lu = float(np.percentile(np.r_[seg(LS, LE), seg(RS, RE)], 90)) if bok.any() else 0.28
    Lf = float(np.percentile(np.r_[seg(LE, LW), seg(RE, RW)], 90)) if bok.any() else 0.26
    if a.fix_depth:          # keep image-plane offsets (reliable), set each bone's depth so it has its full length
        for S, E, W in ((LS, LE, LW), (RS, RE, RW)):
            for A, Bn, L in ((S, E, Lu), (E, W, Lf)):
                d = body[:, Bn] - body[:, A]; pl = d[:, 0] ** 2 + d[:, 2] ** 2
                dep = np.sqrt(np.maximum(0.0, L * L - pl)); sg = np.where(d[:, 1] >= 0, 1.0, -1.0)
                # trust the full-length depth only as far as MediaPipe's own depth agrees on a direction
                w = np.clip(np.abs(d[:, 1]) / np.maximum(dep, 1e-6) * 2.0, 0.0, 1.0)
                d[:, 1] = sg * (w * dep + (1 - w) * np.abs(d[:, 1]))
                shift = d - (body[:, Bn] - body[:, A])
                body[:, Bn] += shift
                if Bn == E: body[:, W] += shift              # the wrist rides on the moved elbow
    alen = {'l': Lu + Lf, 'r': Lu + Lf}
    # which way the body faces: hip and shoulder lines together (each alone swings 15-25 deg with depth noise), then
    # one value for the whole take (--facing fixed, default: the actor keeps the feet planted) or slowly tracked
    yaws = np.zeros(n)
    for i in range(n):
        if bok[i]:
            B = body[i]; v = unit((B[LH] - B[RH]) * [1, 1, 0]) + unit((B[LS] - B[RS]) * [1, 1, 0])
            yaws[i] = math.atan2(v[1], v[0])
    if bok.any():
        yaws = np.unwrap(yaws)
        if a.facing == 'fixed': yaws[:] = float(np.median(yaws[bok]))
        else: yaws = smooth(yaws, bok, 8.0)
    out = []; up = np.array([0.0, 0.0, 1.0]); turned = {'l': 0, 'r': 0}
    for i in range(n):
        fr = {'t': F[i]['t']}
        if not bok[i]: out.append(fr | {'body': False}); continue
        B = body[i]
        hip = 0.5 * (B[LH] + B[RH]); left = np.array([math.cos(yaws[i]), math.sin(yaws[i]), 0.0])
        fwd = np.cross(left, up)
        Rp = np.stack([fwd, left, up], 1)                # pelvis frame (columns) in camera-up axes
        P = (B - hip) @ Rp                               # all landmarks in the pelvis frame
        sh = 0.5 * (P[LS] + P[RS]); bend = math.atan2(sh[0], sh[2])
        Rc = roty(bend)                                  # chest frame = pelvis frame turned by the bend about y
        C = P @ Rc                                       # landmarks in the chest frame (row vectors: v @ R = R^T v)
        fr['bend'] = round(bend, 4)
        if fok[i]: fv = facev[i] @ Rp @ Rc               # the face's own forward (face landmarker)
        else: fv = (C[NOSE] - 0.5 * (C[LEAR] + C[REAR]))  # fallback: nose ahead of the ears
        yaw = math.atan2(fv[1], fv[0]); pitch = math.atan2(-fv[2], math.hypot(fv[0], fv[1])) - (0.0 if fok[i] else HEAD_PITCH0)
        fr['head'] = [round(pitch, 4), round(yaw, 4)]
        Rpc = Rp @ Rc                                    # chest frame axes in camera-up coordinates
        for s, (S, E, W) in (('l', (LS, LE, LW)), ('r', (RS, RE, RW))):
            arm = {'wrist': [round(float(v), 4) for v in (C[W] - C[S]) / alen[s]],
                   'elbow': [round(float(v), 4) for v in (C[E] - C[S]) / alen[s]]}
            if hok[s][i]:
                h = hands[s][i]; R = hand_frame(h, s)
                # an edge-on palm's depth can come out mirrored, turning the palm normal round. The forearm only rolls
                # about 90 deg either way from 'thumb up', so a palm facing the forbidden half gets turned back
                u_ = B[E] - B[S]; f_ = B[W] - B[E]; ax_ = np.cross(u_, f_)
                if np.linalg.norm(ax_) > 0.25 * np.linalg.norm(u_) * np.linalg.norm(f_):
                    n0 = unit(ax_) * (1.0 if s == 'l' else -1.0)
                    if R[:, 2] @ n0 < -a.flip_margin: R = R * np.array([-1.0, 1.0, -1.0]); turned[s] += 1
                z = R[:, 2]
                arm['r3'] = [[round(float(v), 4) for v in row] for row in Rpc.T @ R]
                curl = {}
                for name, b in FINGERS:
                    p = h[b:b + 4]; y0 = h[b] - h[0]
                    curl[name] = [round(signed(y0, p[1] - p[0], z), 4), round(abs(signed(p[1] - p[0], p[2] - p[1], z)), 4),
                                  round(abs(signed(p[2] - p[1], p[3] - p[2], z)), 4)]     # middle + end joints don't bend back
                arm['curl'] = curl
                t = h[1:5]
                arm['thumb'] = [round(abs(signed(t[1] - t[0], t[2] - t[1], z)), 4), round(abs(signed(t[2] - t[1], t[3] - t[2], z)), 4)]
            else:
                arm['r3'] = None
            fr[s] = arm
        out.append(fr)
    # the palm can't turn over between two frames: walk out from the frame where the palm faced the camera most
    # squarely (MediaPipe surest) and turn back any hand whose palm normal swapped sides from the frame before
    for s in 'lr':
        idx = [i for i, fr in enumerate(out) if fr.get(s) and fr[s].get('r3')]
        if not idx: continue
        conf = [abs((F[i].get('chi') or {}).get(s, 0.0)) for i in idx]
        k0 = int(np.argmax(conf))
        for order in (idx[k0 + 1:], idx[:k0][::-1]):
            prev = np.array(out[idx[k0]][s]['r3'])[:, 2]
            for i in order:
                R = np.array(out[i][s]['r3'])
                if R[:, 2] @ prev < 0:
                    R = R * np.array([-1.0, 1.0, -1.0]); out[i][s]['r3'] = [[round(float(v), 4) for v in row] for row in R]
                    for name in out[i][s]['curl']: out[i][s]['curl'][name][0] *= -1
                    turned[s] += 1
                prev = R[:, 2]
    if a.head_zero is not None:
        k = min(range(n), key=lambda i: abs(F[i]['t'] - a.head_zero))
        if 'head' in out[k]:
            p0, y0 = out[k]['head']
            for fr in out:
                if 'head' in fr: fr['head'] = [round(fr['head'][0] - p0, 4), round(fr['head'][1] - y0, 4)]
    json.dump({'fps': D['fps'], 'src': D.get('src'), 'arm_len': alen, 'frames': out}, open(a.out, 'w'))
    print('CLIP %s: %d frames, body %d, face %d, hands l %d r %d (depth flips %d/%d, palms turned %d/%d), arm %.2f m' % (
        a.out, n, bok.sum(), fok.sum(), hok['l'].sum(), hok['r'].sum(), flips['l'], flips['r'], turned['l'], turned['r'], alen['l']))

if __name__ == '__main__':
    main()
