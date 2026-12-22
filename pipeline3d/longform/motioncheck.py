# pipeline3d/longform/motioncheck.py: reads the dry-run tracks from `shots.py -- motion ...` (motion/<id>.json) and
# flags motion that will look broken on screen, before anything is rendered:
#   POP     a one-frame jump: the screen step is big and 4x bigger than the steps around it
#   KINK    a sudden change of speed (snap start/stop) that the neighbours don't have
#   JITTER  back-and-forth on screen at frame rate (sign of the step flips 4+ times in a row, above half a pixel)
#   BLINK   something on screen vanishes for 1-2 frames and comes back
#   CAMPOP / CAMKINK the same for the camera position (metres) and aim
# usage: python motioncheck.py <motion dir> [id ...]      -> prints flags and writes <motion dir>/flags.txt
import json, math, os, sys
from statistics import median

def steps(seq):
    return [(seq[i][0] - seq[i - 1][0], seq[i][1] - seq[i - 1][1]) for i in range(1, len(seq))]

def check_track(name, tr, n, out, rid, fr0, scale=1.0, unit='px', pop_min=6.0, kink_min=8.0, cut=frozenset()):
    idx = sorted(int(k) for k in tr)
    # BLINK: on screen, gone 1-2 frames, back (only for things that are on screen most of the shot)
    if len(idx) > 10:
        for a, b in zip(idx, idx[1:]):
            if 1 < b - a <= 3 and not any(k in cut for k in range(a, b + 1)): out.append((rid, fr0 + a + 1, 'BLINK', name, '%d frame(s) missing' % (b - a - 1)))
    runs, cur = [], [idx[0]] if idx else []
    for a, b in zip(idx, idx[1:]):
        if b == a + 1: cur.append(b)
        else: runs.append(cur); cur = [b]
    if cur: runs.append(cur)
    for run in runs:
        if len(run) < 6: continue
        p = [(tr[str(i)][0] * scale, tr[str(i)][1] * scale) for i in run]
        st = steps(p); mag = [math.hypot(*s) for s in st]
        for j in range(len(mag)):
            nb = [mag[k] for k in range(max(0, j - 3), min(len(mag), j + 4)) if k != j]
            if not nb: continue
            m = median(nb)
            if mag[j] > pop_min and mag[j] > 4 * max(m, 0.5):
                out.append((rid, fr0 + run[j + 1], 'POP', name, '%.1f %s step (around %.1f)' % (mag[j], unit, m)))
        acc = [math.hypot(st[j][0] - st[j - 1][0], st[j][1] - st[j - 1][1]) for j in range(1, len(st))]
        for j in range(len(acc)):
            nb = [acc[k] for k in range(max(0, j - 4), min(len(acc), j + 5)) if abs(k - j) > 1]
            if not nb: continue
            m = median(nb)
            if acc[j] > kink_min and acc[j] > 4 * max(m, 0.4):
                out.append((rid, fr0 + run[j + 1], 'KINK', name, 'speed change %.1f %s/frame (around %.1f)' % (acc[j], unit, m)))
        # JITTER: alternating direction along the main axis, 4+ flips in a row, each step > 0.5 px
        for ax in (0, 1):
            flips = 0
            for j in range(1, len(st)):
                a_, b_ = st[j - 1][ax], st[j][ax]
                if a_ * b_ < 0 and abs(a_) > 0.5 * scale ** 0 and abs(b_) > 0.5: flips += 1
                else:
                    if flips >= 4: out.append((rid, fr0 + run[j], 'JITTER', name, '%d flips on %s' % (flips, 'xy'[ax])))
                    flips = 0
            if flips >= 4: out.append((rid, fr0 + run[-1], 'JITTER', name, '%d flips on %s' % (flips, 'xy'[ax])))

def main():
    d = sys.argv[1]; ids = sys.argv[2:] or sorted(f[:-5] for f in os.listdir(d) if f.endswith('.json'))
    out = []
    for rid in ids:
        fp = os.path.join(d, rid + '.json')
        if not os.path.exists(fp): continue
        rec = json.load(open(fp)); fr0 = rec['fr'][0] if rec['fr'] else 0; n = len(rec['fr'])
        # skip the deliberate whole-frame changes: hard cuts inside a shot show up as a camera jump > 1.5 m in a frame
        cams = rec['cam']
        cut = set()
        for i in range(1, n):
            dp = math.dist(cams[i][:3], cams[i - 1][:3])
            if dp > 1.5: cut.add(i)
        for name, tr in rec['obj'].items():
            tr2 = {k: v for k, v in tr.items() if int(k) not in cut}
            if len(tr2) > 5: check_track(name, tr2, n, out, rid, fr0, cut=cut)
        # camera: position in cm, aim in 1/1000 rad (so the same thresholds mean "visible")
        pos = {str(i): (cams[i][0] * 100, cams[i][1] * 100) for i in range(n) if i not in cut}
        posz = {str(i): (cams[i][2] * 100, 0.0) for i in range(n) if i not in cut}
        aim = {str(i): (math.atan2(cams[i][4], cams[i][3]) * 1000, math.asin(max(-1, min(1, cams[i][5]))) * 1000) for i in range(n) if i not in cut}
        for nm, tr in (('CAM.pos', pos), ('CAM.z', posz), ('CAM.aim', aim)):
            before = len(out); check_track(nm, tr, n, out, rid, fr0, unit='cm' if 'pos' in nm or nm == 'CAM.z' else 'mrad', pop_min=3.0, kink_min=2.0)
            for k in range(before, len(out)): out[k] = (out[k][0], out[k][1], 'CAM' + out[k][2], out[k][3], out[k][4])
    out = [o for o in out if o[2] != 'CAMBLINK']
    lines = ['%s f%d (%.2f s) %s %s: %s' % (r, f, f / 30.0, kind, nm, msg) for (r, f, kind, nm, msg) in out]
    open(os.path.join(d, 'flags.txt'), 'w').write('\n'.join(lines) + '\n')
    # one line per moment: flags within 2 frames of each other in the same shot are one event; when the camera itself
    # pops or kinks there, the whole picture moves (CAMERA), otherwise it names the things that move wrongly
    from collections import Counter, defaultdict
    ev = []
    for o in sorted(out, key=lambda o: (o[0], o[1])):
        if ev and ev[-1]['rid'] == o[0] and o[1] - ev[-1]['f1'] <= 2: e = ev[-1]; e['f1'] = o[1]
        else: e = {'rid': o[0], 'f0': o[1], 'f1': o[1], 'items': []}; ev.append(e)
        e['items'].append(o)
    summ = []
    for e in ev:
        kinds = Counter(o[2] for o in e['items']); names = sorted({o[3] for o in e['items']})
        cam = any(k.startswith('CAM') for k in kinds)
        who = 'CAMERA' if cam else ', '.join(sorted({n.split('.')[0] for n in names})[:6])
        summ.append('%s %.2f-%.2f s (f%d-%d) %s [%s] %d things: %s' % (e['rid'], e['f0'] / 30.0, e['f1'] / 30.0, e['f0'], e['f1'],
                    '/'.join(sorted(kinds)), 'camera' if cam else 'objects', len(names), who))
    open(os.path.join(d, 'events.txt'), 'w').write('\n'.join(summ) + '\n')
    print('\n'.join(summ)); print('EVENTS', len(summ), 'FLAGS', len(out), dict(Counter(k for (_, _, k, _, _) in out)))

if __name__ == '__main__':
    main()
