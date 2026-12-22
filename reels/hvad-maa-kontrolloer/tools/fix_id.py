# fix_id.py : put the weight of "ID" on the "i" in the one take (Mads, 22 Dec 2026: "ID is getting pronounced like
# idé", then, after a first repair that only made the "i" longer: "Still too much emphasis on the D", and "try Id, but
# just emphazise the i only, not the d").
# Measured in vo/vo_raw.mp3: in both "ID"s the "i" is short and weak (0.08 s; -31 and -26 dB) and the "dé" is long, 5 to 8 dB
# louder and higher (250 to 290 Hz against 220 to 230 Hz), with a stød: that is the word "idé". eleven_v4 gave the same for
# "ID", "I D", "I.D.", IPA and "ih-dé".
# So the two syllables are reshaped in the take itself, with Praat's overlap-add (parselmouth): the "i" longer and louder,
# the "dé" shorter, quieter and a little lower. Each syllable sits between stop closures, so nothing else is touched;
# the reshaped stretch is put back between two silent points.
# Writes vo/vo_raw_id.flac + vo/align_raw_id.json (the word times of vo/align_raw.json, moved the same way).
# Usage: python3 tools/fix_id.py            (FIX_ID=B: the stronger version)      needs: pip install praat-parselmouth
import json, os, subprocess
import numpy as np
import parselmouth
from parselmouth.praat import call
SR = 44100
def load(p):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).astype(np.float64)
old = load('vo/vo_raw.mp3')
V = os.environ.get('FIX_ID', 'C')
#            "i": length x, gain dB (line 5, line 7)      "dé": length x, pitch x, gain dB
SET = {'A': dict(i_len=1.7, i_gain=(6.0, 3.0), d_len=0.65, d_pitch=0.93, d_gain=-4.0, burst=False),   # Mads 23 Dec 00:09: "you removed any d sound"
       'B': dict(i_len=1.9, i_gain=(7.0, 4.0), d_len=0.50, d_pitch=0.93, d_gain=-7.0, burst=False),   # (the same)
       # C and D leave the "d" itself (closure, burst, first 15 ms of the vowel) exactly as in the take and only ease the vowel after it
       'C': dict(i_len=1.7, i_gain=(6.0, 3.0), d_len=0.80, d_pitch=0.95, d_gain=-2.5, burst=True),
       'D': dict(i_len=1.7, i_gain=(6.0, 3.0), d_len=0.92, d_pitch=0.97, d_gain=-1.0, burst=True)}[V]
# stretch put back (from, to: silent points), then the two syllables (from, to) in take seconds, read off 10 ms loudness curves
JOBS = [
    dict(span=(10.995, 11.450), i=(11.015, 11.108), d=(11.205, 11.380), v=(11.240, 11.380), n=0),    # line 5 "... kræve ID."   (v: the vowel of "dé" without the d)
    dict(span=(15.590, 16.310), i=(15.775, 15.866), d=(15.925, 16.192), v=(15.970, 16.192), n=1),    # line 7 "Dit ID og ..." (the stretch holds "Dit" and "og", untouched)
]
EPS = 0.004
def quiet(t, r=0.012):
    """the quietest sample point within r of t"""
    i0, i1 = int((t - r) * SR), int((t + r) * SR); w = int(0.004 * SR)
    env = np.convolve(np.abs(old[i0 - w:i1 + w]), np.ones(w) / w, 'same')[w:-w]
    return (i0 + int(np.argmin(env))) / SR
def reshape(job):
    a, b = quiet(job['span'][0]), quiet(job['span'][1])
    x = old[int(a * SR):int(b * SR)]
    snd = parselmouth.Sound(x, sampling_frequency=SR)
    man = call(snd, 'To Manipulation', 0.005, 120, 400)
    segs = [(job['i'][0] - a, job['i'][1] - a, SET['i_len'], 1.0, SET['i_gain'][job['n']]),
            (job['v' if SET['burst'] else 'd'][0] - a, job['d'][1] - a, SET['d_len'], SET['d_pitch'], SET['d_gain'])]
    dt = call(man, 'Extract duration tier'); pts = [(0.0, 1.0)]
    for s, e, k, p, g in segs: pts += [(s - EPS, 1.0), (s, k), (e, k), (e + EPS, 1.0)]
    pts.append((len(x) / SR, 1.0))
    for t, v in pts: call(dt, 'Add point', t, v)
    call([dt, man], 'Replace duration tier')
    pt = call(man, 'Extract pitch tier')
    for s, e, k, p, g in segs:
        if p != 1.0: call(pt, 'Multiply frequencies', s, e, p)
    call([pt, man], 'Replace pitch tier')
    y = call(man, 'Get resynthesis (overlap-add)').values[0].copy()
    # where a take time lands in the reshaped stretch: the integral of the length factor
    tt = np.array([t for t, v in pts]); vv = np.array([v for t, v in pts])
    grid = np.linspace(0, len(x) / SR, 4001); fac = np.interp(grid, tt, vv); new = np.concatenate([[0], np.cumsum((fac[1:] + fac[:-1]) / 2 * np.diff(grid))])
    warp = lambda t: float(np.interp(t, grid, new))
    gain = np.ones(len(y)); r = int(0.006 * SR)
    for s, e, k, p, g in segs:
        i0, i1 = int(warp(s) * SR), min(len(y), int(warp(e) * SR)); gg = 10 ** (g / 20)
        gain[i0:i1] = gg
        gain[max(0, i0 - r):i0] = np.linspace(1, gg, i0 - max(0, i0 - r)); gain[i1:i1 + r] = np.linspace(gg, 1, len(gain[i1:i1 + r]))
    return a, b, y * gain, warp
XF = int(0.004 * SR)
up, down = np.linspace(0, 1, XF), np.linspace(1, 0, XF)
def join(p, q):
    return np.concatenate([p[:-XF], p[-XF:] * down + q[:XF] * up, q[XF:]])
out = old[:0]; pos = 0; maps = []
for job in JOBS:
    a, b, y, warp = reshape(job)
    out = np.concatenate([out, old[pos:int(a * SR)]]) if len(out) == 0 else join(out, old[pos - XF:int(a * SR)])
    start = len(out) / SR
    out = join(out, np.concatenate([old[int(a * SR) - XF:int(a * SR)], y]))
    pos = int(b * SR); maps.append((a, b, start, warp, len(y) / SR))
out = join(out, old[pos - XF:])
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-c:a', 'flac', 'vo/vo_raw_id.flac'], input=out.astype(np.float32).tobytes(), check=True)
def mv(t):
    d = 0.0
    for a, b, start, warp, ylen in maps:
        if t >= b: d = (start + ylen) - b
        elif t > a: return round(start + warp(t - a), 3)
    return round(t + d, 3)
al = json.load(open('vo/align_raw.json'))
json.dump([{'w': w['w'], 's': mv(w['s']), 'e': mv(w['e'])} for w in al], open('vo/align_raw_id.json', 'w'), ensure_ascii=False, indent=0)
json.dump({'version': V, 'syllables': [{'i': [mv(j['i'][0]), mv(j['i'][1])], 'd': [mv(j['d'][0]), mv(j['d'][1])]} for j in JOBS]}, open('/tmp/idfix/syll_%s.json' % V, 'w'))
print('version', V, 'wrote vo/vo_raw_id.flac', round(len(out) / SR, 3), 's (take was', round(len(old) / SR, 3), 's); after the two stretches the take moves by',
      [round(start + ylen - b, 3) for a, b, start, warp, ylen in maps])
