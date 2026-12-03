# make_sound.py : the whole soundtrack, built on the same timeline as the picture.
#   out/voice.wav  the voice alone            (stem for pipeline3d/check-mix.py)
#   out/bg.wav     everything else, as ducked (stem)
#   out/mix.wav    voice + background
# The effects that should sound real (the bus, the doors, the stamp, the stopwatch, the check-in chime, street and bus
# ambience) are ElevenLabs sound effects in sfx/ (not in the repo: see README, "Sound"). If a file is missing, a
# synthesised stand-in is used, so the Reel can still be rebuilt. Small things (steps, ticks, booms) are made in code.
# The house mix rule is applied here: while the voice speaks, beds drop to 7 % and hits to 15 %, with 0.2 s ramps;
# between lines everything plays at full level. The 4-second count has no voice, so the stopwatch is heard in full.
# Usage: python3 tools/make_sound.py    (needs numpy + scipy)
import json, subprocess, sys
import numpy as np
from scipy import signal
SR = 48000
T = json.load(open('remotion/src/timeline.json'))
DUR = T['duration']; CUE = T['cues']; SH = {s['id']: s for s in T['shots']}
N = int(DUR * SR) + SR // 2
rng = np.random.default_rng(17)
hits = np.zeros(N); beds = np.zeros(N)

def tt(d): return np.arange(int(d * SR)) / SR
def noise(d): return rng.standard_normal(int(d * SR))
def bp(x, lo, hi, order=2): return signal.sosfilt(signal.butter(order, [lo, hi], 'bandpass', fs=SR, output='sos'), x)
def lp(x, f, order=2): return signal.sosfilt(signal.butter(order, f, 'lowpass', fs=SR, output='sos'), x)
def hp(x, f, order=2): return signal.sosfilt(signal.butter(order, f, 'highpass', fs=SR, output='sos'), x)
def dec(d, tau): return np.exp(-tt(d) / tau)
def fade(x, a=0.005, r=0.01):
    n = len(x); e = np.ones(n); na, nr = int(a * SR), int(r * SR)
    e[:na] = np.linspace(0, 1, na); e[-nr:] = np.linspace(1, 0, nr); return x * e
def sweep(d, f0, f1, curve=1.0):
    k = np.linspace(0, 1, int(d * SR)) ** curve; f = f0 + (f1 - f0) * k
    return np.sin(2 * np.pi * np.cumsum(f) / SR)
def put(bus, x, t, gain=1.0):
    i = int(max(0, t) * SR); j = min(N, i + len(x))
    if j > i: bus[i:j] += x[:j - i] * gain
def db(g): return 10 ** (g / 20)

# ---- the sounds -------------------------------------------------------------------------------------------
def slap(pitch=1.0, body=1.0):            # a paper slip hitting the desk
    d = 0.3; x = bp(noise(d), 900, 5200) * dec(d, 0.03) * 0.9
    x += sweep(d, 120 * pitch, 52 * pitch) * dec(d, 0.07) * 0.9 * body
    return fade(x)
def boom(f=48, d=0.9, tau=0.28):          # the weight under a big number
    return fade(sweep(d, f * 1.9, f, 0.4) * dec(d, tau) + lp(noise(d), 160) * dec(d, 0.08) * 0.5)
def tick(f=1500):                          # a light card landing
    d = 0.09; return fade(bp(noise(d), 2500, 8000) * dec(d, 0.012) * 0.6 + np.sin(2 * np.pi * f * tt(d)) * dec(d, 0.02) * 0.35)
def bell(freqs, d=0.7, tau=0.2):
    t = tt(d); return fade(sum(np.sin(2 * np.pi * f * t) * a for f, a in freqs) * np.exp(-t / tau), 0.002, 0.05)
def blip(f=1000, d=0.05): t = tt(d); return fade(np.sign(np.sin(2 * np.pi * f * t)) * 0.3 + np.sin(2 * np.pi * f * t) * 0.5, 0.003, 0.012)
def swish(d=0.26, f0=700, f1=3800):        # paper sliding, or the rewind when longer and with a chirp
    k = np.linspace(0, 1, int(d * SR)); x = noise(d); out = np.zeros_like(x)
    for a, b in ((0, 0.34), (0.33, 0.67), (0.66, 1.0)):   # three band steps: a moving filter without a moving filter
        seg = (k >= a) & (k <= b); fc = f0 + (f1 - f0) * (a + b) / 2
        out += bp(x, fc * 0.7, fc * 1.4) * np.exp(-((k - (a + b) / 2) / 0.22) ** 2)
    return fade(out * np.sin(np.pi * k) ** 0.7, 0.02, 0.04)
def rewind(d=0.34):
    k = np.linspace(0, 1, int(d * SR))
    chirp = sweep(d, 500, 2600, 1.6) * (0.5 + 0.5 * np.sin(2 * np.pi * 46 * tt(d))) * 0.5
    return fade((swish(d, 500, 5000) * 0.9 + chirp) * np.sin(np.pi * k) ** 0.5, 0.01, 0.03)
def printer(d=0.36):                       # a small thermal printer: buzz + feed
    t = tt(d); saw = 2 * ((150 * t) % 1) - 1
    x = lp(saw, 1800) * 0.4 * (0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 31 * t))) + hp(noise(d), 3000) * 0.16
    return fade(x, 0.01, 0.03)
def step(): d = 0.08; return fade(lp(noise(d), 260) * dec(d, 0.02) * 1.6 + sweep(d, 150, 80) * dec(d, 0.02) * 0.5)
def hiss(d=0.5): k = np.linspace(0, 1, int(d * SR)); return fade(hp(noise(d), 2500) * np.sin(np.pi * k) ** 0.6 * 0.5, 0.03, 0.08)
def thunk(): d = 0.2; return fade(sweep(d, 160, 60) * dec(d, 0.04) + bp(noise(d), 300, 1500) * dec(d, 0.02) * 0.5)
def squeak(d=0.24): k = np.linspace(0, 1, int(d * SR)); return fade(bp(noise(d), 2200, 5200) * (0.4 + 0.6 * np.sin(np.pi * k)) * 0.5, 0.02, 0.03)
def train_leave(d=3.2):                    # the motor winds up and the sound moves away
    t = tt(d); k = t / d
    f = 85 + 230 * k ** 1.4; ph = 2 * np.pi * np.cumsum(f) / SR
    whine = (np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.25 * np.sin(3 * ph)) * 0.35
    rumble = lp(noise(d), 220) * 1.2
    env = np.minimum(1, k / 0.15) * (1 - k) ** 1.3
    return fade((whine + rumble) * env, 0.05, 0.2)
def drone(d, notes=(55.0, 82.41, 110.0)):  # low and still: the room holds its breath
    t = tt(d); x = sum(np.sin(2 * np.pi * f * t + i) + 0.4 * np.sin(2 * np.pi * f * 1.005 * t) for i, f in enumerate(notes))
    return lp(x, 300) * 0.2 * (0.8 + 0.2 * np.sin(2 * np.pi * 0.35 * t))
def air(d, colour=420):                    # room tone
    x = lp(noise(d), colour) * 2.2 + np.sin(2 * np.pi * 100 * tt(d)) * 0.04
    return x * 0.25
def ride(d):                               # inside the moving train: rumble + rail joints
    t = tt(d); x = bp(noise(d), 45, 320) * 2.4 * (0.8 + 0.2 * np.sin(2 * np.pi * 6.5 * t))
    for k in np.arange(0.25, d - 0.2, 0.62):
        for o in (0, 0.09): put(x, thunk() * 0.35, k + o)
    return x * 0.28
def pad(d, notes=(174.61, 220.0, 261.63, 349.23)):   # F major: the one warm moment
    t = tt(d); x = sum(np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 2 * f * t) for f in notes)
    env = np.minimum(1, t / 0.5) * np.minimum(1, (d - t) / 0.5)
    return x * env * 0.1
def bedput(x, a, b, gain, fi=0.25, fo=0.25):
    n = int((b - a) * SR); x = x[:n] * 1.0
    na, nb = int(fi * SR), int(fo * SR); x[:na] *= np.linspace(0, 1, na); x[-nb:] *= np.linspace(1, 0, nb)
    put(beds, x, a, gain)

# ---- sound files (ElevenLabs), with a stand-in when a file is missing --------------------------------------
import os
def smp(name, a=0.0, b=None, peak=0.5, standin=None):
    f = f'sfx/{name}.mp3'
    if not os.path.exists(f):
        print('  (no', f, ': using a synthesised stand-in)'); return standin() if standin else np.zeros(1)
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32).astype(np.float64)[int(a * SR):(int(b * SR) if b else None)]
    return fade(x * (peak / (np.max(np.abs(x)) + 1e-9)), 0.01, 0.05)
def loop(x, d):                                   # a bed of any length from a short file, cross-faded at the seam
    n = int(d * SR); xf = int(0.5 * SR)
    if len(x) < 2 * xf: return np.zeros(n)
    out = np.zeros(n + len(x)); i = 0
    while i < n:
        seg = x.copy(); seg[:xf] *= np.linspace(0, 1, xf); seg[-xf:] *= np.linspace(1, 0, xf)
        out[i:i + len(seg)] += seg; i += len(x) - xf
    return out[:n]
STAMP = smp('stamp', peak=0.9, standin=lambda: np.concatenate([np.zeros(int(0.2 * SR)), slap(0.8, 1.6)]))      # the thud is 0.2 s in
CHIME = smp('chime', peak=0.5, standin=lambda: bell(((1318.5, 0.5), (1760, 0.45), (2637, 0.12)), 0.7, 0.2))
DOORS = smp('doors_close', 0.6, peak=0.6, standin=lambda: np.concatenate([hiss(0.6), thunk()]))                 # hiss, then the thud 0.65 s in
LEAVE = smp('bus_leave', 0.1, peak=0.6, standin=lambda: train_leave(3.3))
WATCH = smp('stopwatch', peak=0.5)                                                                               # 8 ticks a second, the 8th on the second
STREET = smp('street', peak=0.5, standin=lambda: air(10)); INSIDE = smp('bus_inside', peak=0.5, standin=lambda: ride(10))
def stamp(t, g=1.0, low=52): put(hits, STAMP, t - 0.2, g); put(hits, boom(low, 0.6, 0.16), t, 0.55 * g)
def ratchet(a, b, n, f0=1500, f1=2300, g=0.3):    # the dial running: one tick per number
    for i in range(n): put(hits, tick(f0 + (f1 - f0) * i / max(1, n - 1)), a + (b - a) * i / max(1, n - 1), g)
def steps(a, b, n, g=0.3):
    for i in range(n): put(hits, step(), a + (b - a) * (i + 1) / n, g)
def street(a, b, g=0.9): bedput(loop(STREET, b - a + 0.1), a, b, g, 0.15, 0.2)
def inside(a, b, g=1.3): bedput(loop(INSIDE, b - a + 0.1), a, b, g, 0.15, 0.2)

# ---- the cues ---------------------------------------------------------------------------------------------
S = lambda k: SH[k]['start']; E = lambda k: SH[k]['end']
T0 = CUE['T0']
# hook, in the dark: the slip is on the desk, the dial glows on 41, the phone slides in; then the stamp: Movia, 1.000 kr.
bedput(drone(E('ask') + 0.2, (55.0, 82.41)), 0.0, E('ask'), 0.8, 0.03, 0.3)
put(hits, slap(0.9, 1.5), CUE['slam'], 0.9); put(hits, boom(46, 1.0, 0.3), CUE['slam'], 0.7)
put(hits, swish(0.3, 900, 3200), 0.03, 0.3); put(hits, CHIME, 0.34, 0.3)
stamp(CUE['stamp0'], 1.0, 46)
# the question: the dial winds back; rewind
ratchet(CUE['spin'], CUE['spin'] + 0.3, 14, 2400, 1300, 0.34); put(hits, swish(0.3, 3000, 900), CUE['spin'], 0.3)
put(hits, rewind(0.38), CUE['rewind'], 0.8)
# you board: three hops, the doors, the bus leaves and the dial runs
street(S('board'), E('leave'))
steps(CUE['hopOn'] - 0.3, CUE['hopOn'] + 0.45, 3, 0.4)
put(hits, DOORS, CUE['doors1'] - 0.4, 0.7)
put(hits, LEAVE[:int(2.6 * SR)], CUE['go1'] - 0.05, 0.75)
ratchet(CUE['go1'], CUE['swipe41'], 41, 1400, 1900, 0.22)
inside(S('swipe'), E('swipe'))
put(hits, CHIME, CUE['swipe41'], 0.55); put(hits, thunk(), CUE['swipe41'], 0.35)
# the ladder: 41, 13, 8, 6. The dial rolls down to each number, then the stamp
street(S('r41'), E('r6'), 0.7); inside(S('r41'), E('r6'), 0.6)
for key, n, steps_ in (('r41', 41, 0), ('r13', 13, 9), ('r8', 8, 5), ('r6', 6, 3)):
    if steps_: ratchet(S(key), CUE['n' + str(n)] + 0.08, steps_, 2200, 1500, 0.3)
    put(hits, swish(0.2, 900, 3600), S(key) - 0.1, 0.28)
    stamp(CUE['stamp' + str(n)], 0.85, 52)
# he runs for the bus; it leaves at T0
street(S('run'), E('run'))
steps(CUE['runGo'] - 0.05, CUE['runIn'] + 0.25, 7, 0.42)
put(hits, DOORS, CUE['doors4'] - 0.4, 0.7)
put(hits, LEAVE[:int(2.4 * SR)], T0 - 0.05, 0.8)
# THE moment: four seconds on the stopwatch, in real time, with nothing said until "fire"
inside(S('count') - 0.5, E('count'), 1.5)
w = WATCH[:int(4.02 * SR)].copy(); w[:int(0.3 * SR)] *= np.linspace(0, 1, int(0.3 * SR)); put(hits, fade(w, 0.002, 0.02), T0 - 0.005, 1.5)
for i in range(1, 5): put(hits, bell(((880 if i < 4 else 660, 0.5), (1760 if i < 4 else 1320, 0.2)), 0.3, 0.07), CUE['tick' + str(i)], 0.6); put(hits, thunk(), CUE['tick' + str(i)], 0.45)
put(hits, blip(1500, 0.04), CUE['wake'], 0.25)
put(hits, CHIME, CUE['tick4'] + 0.02, 0.55)
stamp(CUE['stamp4'], 1.0, 46)
# the verdict: five slips, one stamp
bedput(drone(E('field') - S('verdict') + 0.2, (49.0, 73.42)), S('verdict'), E('field'), 0.7, 0.2, 0.3)
for i in range(5): put(hits, slap(1.0 - i * 0.06, 1 + i * 0.12), CUE['slip1'] + i * 0.11, 0.7)
stamp(CUE['stand'], 1.1, 42)
# the 216: a wave of 63 small notes, then the split: 62 go red, 1 stays
for i in range(63):
    f = 880 * 2 ** ((i % 7) * 2 / 12 + (i // 21) * 0.25); put(hits, bell(((f, 0.5), (f * 2, 0.12)), 0.18, 0.05), CUE['light63'] + i * 0.011, 0.16)
put(hits, boom(44, 0.9, 0.3), CUE['split'], 0.8); put(hits, swish(0.4, 3200, 700), CUE['split'], 0.35)
put(hits, bell(((1568, 0.5), (2349, 0.3)), 0.7, 0.22), CUE['split'] + 0.3, 0.35)
# the fix: same stop, the phone first. Then on board, and the bus leaves
street(S('fix'), DUR, 0.9); bedput(pad(DUR - S('fix') + 0.1), S('fix'), DUR, 0.9, 0.5, 0.5)
put(hits, CHIME, CUE['swipeOk'], 0.6); put(hits, bell(((698.5, 0.5), (1046.5, 0.35), (1396.9, 0.2)), 1.0, 0.35), CUE['swipeOk'] + 0.05, 0.3)
steps(CUE['hopOn2'] - 0.28, CUE['hopOn2'] + 0.47, 3, 0.4)
put(hits, DOORS, S('send') + 0.31 - 0.65, 0.6)
put(hits, LEAVE, CUE['go2'] - 0.05, 0.75)

# ---- a little room on the hits (short reverb) ------------------------------------------------------------
ir = lp(noise(0.7), 4500) * dec(0.7, 0.16); ir[:int(0.012 * SR)] = 0; ir /= np.sqrt(np.sum(ir ** 2))
hits = hits + signal.fftconvolve(hits, ir)[:N] * 0.16

# ---- house mix: the voice in front ------------------------------------------------------------------------
voice_raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', 'vo/vo.wav', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
v = np.frombuffer(voice_raw, np.float32).astype(np.float64); voice = np.zeros(N); voice[:min(N, len(v))] = v[:N]
voice *= db(-3.0) / np.max(np.abs(voice))
BED_UNDER, HIT_UNDER, RAMP = 0.07, 0.15, 0.2
t = np.arange(N) / SR; gb = np.ones(N); gh = np.ones(N)
for l in T['lines']:
    a, b = l['start'], l['end']
    k = np.clip(np.minimum((t - (a - RAMP)) / RAMP, ((b + RAMP) - t) / RAMP), 0, 1)   # 0 outside, 1 while speaking
    gb = np.minimum(gb, 1 - k * (1 - BED_UNDER)); gh = np.minimum(gh, 1 - k * (1 - HIT_UNDER))
bg = beds * db(-21) * gb + hits * db(-6.5) * gh
end = np.clip((DUR - t) / 0.35, 0, 1); bg *= end
bg = np.tanh(bg * 1.2) / 1.2          # soft ceiling so a stack of hits can't clip
mix = voice + bg
os.makedirs('out', exist_ok=True)
def save(name, x):
    x = x[:int(DUR * SR)]
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f64le', '-ar', str(SR), '-ac', '1', '-i', '-', '-ac', '2', '-c:a', 'pcm_s24le', name], input=x.tobytes(), check=True)
save('out/voice.wav', voice); save('out/bg.wav', bg); save('out/mix.wav', mix)
print('wrote out/voice.wav out/bg.wav out/mix.wav', round(DUR, 2), 's; peak', round(float(np.max(np.abs(mix))), 3))
