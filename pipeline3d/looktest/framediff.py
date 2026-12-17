"""Frame-to-frame visual check of a finished video or a folder of frames (Mads 6 Dec 2026: "you're not comparing frames").

Every frame is compared with its neighbours, cell by cell (a 16 x 9 grid, so a glitch in one corner is not averaged away):
  BROKEN  frame n differs from both n-1 and n+1, while n-1 and n+1 agree with each other: a frame that does not belong
          (a pop, a part missing for one frame, a flash, a wrong pose)
  JUMP    the change n -> n+1 is far bigger than the changes just before and after it (a hitch / jump in motion)
  FREEZE  nothing changes n -> n+1 while the frames around keep moving (a held or doubled frame)
  BLACK   an (almost) black frame
Cuts are recognised and skipped. For each flag it writes a strip (n-2 .. n+2 side by side, with the changed cells
outlined in red) so a person (or Claude) can look at exactly those frames.

Needs only numpy and ffmpeg (Blender's bundled python works: <blender>/5.3/python/bin/python).
  python framediff.py <video.mp4 | frame folder> <out dir> [--start s] [--end s] [--w 384] [--aspect 9:16]
Writes <out>/flags.json, <out>/summary.txt and <out>/strip_<time>_<kind>.png.
"""
import json, os, subprocess, sys, zlib, struct
import numpy as np

def args():
    a = sys.argv[1:]; o = {'start': None, 'end': None, 'w': 384, 'aspect': '16:9', 'ffmpeg': os.environ.get('FFMPEG', 'ffmpeg'), 'fps': 30.0}
    pos = []
    i = 0
    while i < len(a):
        if a[i].startswith('--'): o[a[i][2:]] = a[i + 1]; i += 2
        else: pos.append(a[i]); i += 1
    o['src'], o['out'] = pos[0], pos[1]
    o['w'] = int(o['w']); o['fps'] = float(o['fps'])
    return o

def frames(o):
    """yields (index, HxWx3 uint8) at width w"""
    W = o['w']; aw, ah = (float(x) for x in str(o['aspect']).split(':')); H = int(round(W * ah / aw / 2)) * 2   # --aspect 9:16 for Reels
    src = o['src']
    if os.path.isdir(src):
        files = sorted(f for f in os.listdir(src) if f.lower().endswith(('.jpg', '.png')) and f[:5].isdigit())
        cmd = [o['ffmpeg'], '-v', 'error', '-pattern_type', 'sequence', '-start_number', files[0][:5], '-i', os.path.join(src, '%05d' + os.path.splitext(files[0])[1])]
        first = int(files[0][:5])
    else:
        cmd = [o['ffmpeg'], '-v', 'error']
        if o['start']: cmd += ['-ss', str(o['start'])]
        cmd += ['-i', src]
        if o['end']: cmd += ['-t', str(float(o['end']) - float(o['start'] or 0))]
        first = int(round(float(o['start'] or 0) * o['fps']))
    cmd += ['-vf', 'scale=%d:%d:flags=area' % (W, H), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-']
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    n = W * H * 3; i = 0
    while True:
        b = p.stdout.read(n)
        if len(b) < n: break
        yield first + i, np.frombuffer(b, np.uint8).reshape(H, W, 3); i += 1

def cells(a, b, gx=16, gy=9):
    """mean absolute difference per grid cell (0..255)"""
    d = np.abs(a.astype(np.int16) - b.astype(np.int16)).mean(axis=2)
    H, W = d.shape; ch, cw = H // gy, W // gx
    return d[:ch * gy, :cw * gx].reshape(gy, ch, gx, cw).mean(axis=(1, 3))

def png(path, img):
    h, w, _ = img.shape
    raw = b''.join(b'\x00' + img[y].tobytes() for y in range(h))
    def chunk(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw, 6)) + chunk(b'IEND', b''))

def strip(o, buf, i, kind, mask):
    """n-2 .. n+2 side by side; the flagged cells outlined in red on frame n"""
    seq = [buf.get(i + k) for k in range(-2, 3)]
    seq = [s if s is not None else np.zeros_like(buf[i]) for s in seq]
    f = seq[2].copy(); H, W, _ = f.shape; gy, gx = mask.shape; ch, cw = H // gy, W // gx
    for y, x in zip(*np.nonzero(mask)):
        y0, x0 = y * ch, x * cw
        f[y0, x0:x0 + cw] = f[min(H - 1, y0 + ch - 1), x0:x0 + cw] = (255, 40, 40)
        f[y0:y0 + ch, x0] = f[y0:y0 + ch, min(W - 1, x0 + cw - 1)] = (255, 40, 40)
    seq[2] = f
    gap = np.full((H, 4, 3), 255, np.uint8)
    row = np.concatenate(sum([[s, gap] for s in seq], [])[:-1], axis=1)
    name = 'strip_%07.2f_%s.png' % (i / o['fps'], kind)
    png(os.path.join(o['out'], name), row)
    return name

def main():
    o = args(); os.makedirs(o['out'], exist_ok=True)
    buf = {}; D = {}          # D[i] = cells(i, i+1)
    flags = []; n_frames = 0
    order = []
    for i, f in frames(o):
        buf[i] = f; order.append(i); n_frames += 1
        if i - 1 in buf: D[i - 1] = cells(buf[i - 1], f)
        if i - 1 in buf and i - 2 in buf:
            D2 = cells(buf[i - 2], f)                      # n-1 vs n+1, with n = i-1
            n = i - 1
            a, b = D[n - 1], D[n]                            # n-1 -> n, n -> n+1
            ga, gb, g2 = a.mean(), b.mean(), D2.mean()
            cut = ga > 40 or gb > 40                         # a hard cut (or a flash) next to this frame
            score = np.minimum(a, b) - D2                    # high where n is the odd one out
            m = score > 14
            if not cut and m.sum() >= 1 and score.max() > 18:
                flags.append({'t': round(n / o['fps'], 3), 'f': n, 'kind': 'BROKEN', 'score': round(float(score.max()), 1), 'cells': int(m.sum()), 'strip': strip(o, buf, n, 'BROKEN', m)})
            if buf[n].mean() < 6 and not cut:
                flags.append({'t': round(n / o['fps'], 3), 'f': n, 'kind': 'BLACK', 'score': round(float(buf[n].mean()), 1)})
        # JUMP / FREEZE on n = i-2 using D[n-1], D[n], D[n+1]
        n = i - 2
        if n - 1 in D and n in D and n + 1 in D:
            before, now, after = D[n - 1], D[n], D[n + 1]
            g = [before.mean(), now.mean(), after.mean()]
            if max(g) < 40:                                  # no cut around
                ref = np.maximum(np.minimum(before, after), 0.6)
                ratio = now / ref
                m = (ratio > 3.5) & (now > 14)
                if m.sum() >= 2:
                    flags.append({'t': round(n / o['fps'], 3), 'f': n, 'kind': 'JUMP', 'score': round(float((now - ref)[m].max()), 1), 'cells': int(m.sum()), 'strip': strip(o, buf, n, 'JUMP', m)})
                moving = (before > 3) & (after > 3)
                frz = moving & (now < 0.25)
                if frz.sum() >= 6:
                    flags.append({'t': round(n / o['fps'], 3), 'f': n, 'kind': 'FREEZE', 'cells': int(frz.sum()), 'strip': strip(o, buf, n, 'FREEZE', frz)})
        for k in [k for k in buf if k < i - 4]: del buf[k]
        for k in [k for k in D if k < i - 6]: del D[k]
    json.dump({'frames': n_frames, 'flags': flags}, open(os.path.join(o['out'], 'flags.json'), 'w'), indent=1)
    by = {}
    for fl in flags: by.setdefault(fl['kind'], []).append(fl)
    lines = ['%d frames checked' % n_frames] + ['%s: %d  %s' % (k, len(v), ' '.join('%.2f' % x['t'] for x in v[:40])) for k, v in sorted(by.items())]
    open(os.path.join(o['out'], 'summary.txt'), 'w').write('\n'.join(lines) + '\n')
    print('\n'.join(lines))

if __name__ == '__main__':
    main()
