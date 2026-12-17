# pipeline3d/cutroom/pics.py : the picture side of Cutroom. Frames stream through numpy one at a time
# (ffmpeg decodes, ffmpeg encodes), so a 40 s 1080x1920 Reel needs no big disk or memory.
#
# Transitions sit ON a cut (frame `at` is the first frame of the new shot) and only use frames that exist on each side,
# so they work on a finished plate without handles:
#   cut      nothing (the default; most cuts should stay plain)
#   whip     the last frames smear and slide out, the new shot slides in from the other side (one per Reel at most)
#   flash    a short warm light bloom over the cut (into or out of a memory)
#   punch    the new shot starts 6-8 % too close and settles back (weight on a hard line)
#   dip      a quick dip towards black and back (a change of time: the story is over, now the complaint)
import subprocess
import numpy as np

def ease_out(u): return 1 - (1 - u) ** 3
def ease_io(u): return 3 * u * u - 2 * u ** 3

def _box_x(img, w):
    """horizontal box blur of width w px (float32 HxWx3), by cumulative sums"""
    w = int(w)
    if w < 2: return img
    c = np.cumsum(np.pad(img, ((0, 0), (w // 2 + 1, w - w // 2), (0, 0)), mode='edge'), axis=1, dtype=np.float32)
    return (c[:, w:w + img.shape[1]] - c[:, :img.shape[1]]) / w

def _shift_x(img, dx):
    dx = int(round(dx))
    if dx == 0: return img
    out = np.empty_like(img)
    if dx > 0: out[:, dx:] = img[:, :-dx]; out[:, :dx] = img[:, :1]
    else: out[:, :dx] = img[:, -dx:]; out[:, dx:] = img[:, -1:]
    return out

def _zoom(img, s):
    """scale about the centre by s >= 1 (bilinear)"""
    if s <= 1.0001: return img
    H, W = img.shape[:2]
    ys = (np.arange(H) - H / 2 + 0.5) / s + H / 2 - 0.5; xs = (np.arange(W) - W / 2 + 0.5) / s + W / 2 - 0.5
    y0 = np.clip(np.floor(ys).astype(int), 0, H - 2); x0 = np.clip(np.floor(xs).astype(int), 0, W - 2)
    fy = (ys - y0)[:, None, None].astype(np.float32); fx = (xs - x0)[None, :, None].astype(np.float32)
    a = img[y0][:, x0]; b = img[y0][:, x0 + 1]; c = img[y0 + 1][:, x0]; d = img[y0 + 1][:, x0 + 1]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy

# frames each transition touches, relative to the cut: (first, last) inclusive
SPAN = {'whip': lambda n: (-(n // 2), n - n // 2 - 1), 'flash': lambda n: (-2, n), 'punch': lambda n: (0, n - 1),
        'dip': lambda n: (-(n // 2), n - n // 2 - 1)}
DEFAULT_N = {'whip': 8, 'flash': 7, 'punch': 9, 'dip': 6}

def apply(img, kind, k, n, p):
    """img float32 0..255; k = frame index relative to the cut (0 = first frame of the new shot)"""
    W = img.shape[1]
    if kind == 'whip':
        half = n / 2; side = -1 if k < 0 else 1
        s = ease_io(1 - (abs(k + 0.5) - 0.5) / half)            # 1 right at the cut, 0 at the edges
        d = p.get('dir', 1)                                      # 1 = the picture moves to the left (camera whips right)
        img = _shift_x(img, side * d * W * 0.22 * s)             # old shot leaves one way, new one arrives from the other
        return _box_x(img, W * 0.16 * s)
    if kind == 'flash':
        amt = p.get('amount', 0.75); col = np.array(p.get('color', [255, 236, 200]), np.float32)
        a = {-2: 0.25, -1: 0.6}.get(k, None)
        if a is None: a = np.exp(-k / max(1.0, n / 3.0))
        a *= amt
        return 255 - (255 - img) * (1 - a * col / 255)            # screen blend towards the warm colour
    if kind == 'punch':
        amt = p.get('amount', 0.07); u = ease_out(min(1.0, (k + 1) / n))
        return _zoom(img, 1 + amt * (1 - u))
    if kind == 'dip':
        half = n / 2; s = ease_io(1 - (abs(k + 0.5) - 0.5) / half)
        return img * (1 - p.get('depth', 0.85) * s)
    return img

def grade(img, g):
    """one look for the whole video: lift/gamma/gain per channel, saturation, a soft vignette"""
    if not g: return img
    x = img / 255.0
    lift = np.array(g.get('lift', [0, 0, 0]), np.float32); gain = np.array(g.get('gain', [1, 1, 1]), np.float32)
    gamma = np.array(g.get('gamma', [1, 1, 1]), np.float32)
    x = np.clip(x * gain + lift * (1 - x), 0, 1) ** (1 / gamma)
    if 'sat' in g:
        y = (x * np.array([0.2126, 0.7152, 0.0722], np.float32)).sum(axis=2, keepdims=True); x = y + (x - y) * g['sat']
    if g.get('vignette'):
        H, W = x.shape[:2]; yy, xx = np.mgrid[0:H, 0:W]; r = np.hypot((xx - W / 2) / (W / 2), (yy - H / 2) / (H / 2))
        x = x * (1 - g['vignette'] * np.clip(r - 0.6, 0, 1)[..., None] ** 2)
    return np.clip(x * 255, 0, 255)

def render(src, out, nframes, size, fps, cuts, g=None, crf=12):
    """src: one picture file (the plate). cuts: [{"at": frame, "t": kind, "n": frames, ...params}]"""
    W, H = size
    touch = {}
    for c in cuts:
        kind = c.get('t', 'cut')
        if kind == 'cut': continue
        n = c.get('n', DEFAULT_N[kind]); a, b = SPAN[kind](n)
        for k in range(a, b + 1): touch.setdefault(c['at'] + k, []).append((kind, k, n, c))
    rd = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', src, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    wr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(fps), '-i', '-',
                           '-c:v', 'libx264', '-crf', str(crf), '-preset', 'medium', '-pix_fmt', 'yuv420p', '-frames:v', str(nframes), out],
                          stdin=subprocess.PIPE)
    fb = W * H * 3; n = 0
    while n < nframes:
        buf = rd.stdout.read(fb)
        if len(buf) < fb: break
        if n in touch or g:
            img = np.frombuffer(buf, np.uint8).reshape(H, W, 3).astype(np.float32)
            for kind, k, nn, c in touch.get(n, []): img = apply(img, kind, k, nn, c)
            img = grade(img, g)
            buf = np.clip(img + 0.5, 0, 255).astype(np.uint8).tobytes()
        wr.stdin.write(buf); n += 1
    rd.stdout.close(); rd.wait(); wr.stdin.close(); wr.wait()
    if n != nframes: raise SystemExit(f'picture: read {n} frames, expected {nframes}')
    return n

def find_cuts(src, size=(90, 160), thresh=40.0, ratio=4.0):
    """hard cuts in a finished picture: frames whose difference to the previous frame is big and far above the
    neighbours'. Returns [(frame, strength)]; frame = first frame of the new shot."""
    w, h = size
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', src, '-vf', f'scale={w}:{h}', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'],
                         capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(np.float32)
    d = np.abs(np.diff(a, axis=0)).mean(axis=(1, 2)); out = []
    for i, x in enumerate(d):
        loc = np.median(d[max(0, i - 5):i + 6])
        if x > thresh and x > ratio * max(loc, 0.5): out.append((i + 1, round(float(x), 1)))
    return out, len(a)
