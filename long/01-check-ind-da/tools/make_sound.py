# make_sound.py : the whole soundtrack, synthesised in code from the same timeline as the picture.
#   out/voice.wav  the voice alone            (stem for pipeline3d/check-mix.py)
#   out/bg.wav     everything else, as ducked (stem)
#   out/mix.wav    voice + background
# Why code and not sound files: no licences to track (this repo is public), every cue moves with the timeline,
# and anyone can rebuild it. The house mix rule is applied here: while the voice speaks, beds drop to 7 % and
# hits to 15 %, with 0.2 s ramps; between lines everything plays at full level.
# Usage: python3 tools/make_sound.py    (needs numpy + scipy)
import os, json, subprocess, sys
import numpy as np
from scipy import signal
SR = 48000
T = json.load(open('remotion/src/timeline.json'))
DUR = T['duration']; CUE = T['cues']; SH = {s['id']: s for s in T['shots']}
N = int(DUR * SR) + SR // 2
rng = np.random.default_rng(101)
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

# ---- recorded effects (sfx/, made with ElevenLabs sound effects, commercial licence) ----------------------
def clip(name):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f'sfx/{name}.mp3', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32).astype(np.float64); return x / max(1e-6, np.max(np.abs(x)))
def loop(x, d):                            # a bed of any length from a short recording, crossfaded
    n = int(d * SR); xf = SR // 2; out = np.zeros(n + len(x)); i = 0
    w = np.ones(len(x)); w[:xf] = np.linspace(0, 1, xf); w[-xf:] = np.linspace(1, 0, xf)
    while i < n: out[i:i + len(x)] += x * w; i += len(x) - xf
    return out[:n]
STREET, INSIDE, LEAVE, CHIME, STAMP, SW, DOPEN, DCLOSE = (clip(k) for k in ('street', 'bus_inside', 'bus_leave', 'chime', 'stamp', 'stopwatch', 'doors_open', 'doors_close'))

# ---- the cues: every sound follows the timeline ----------------------------------------------------------
S = lambda k: SH[k]['start']; E = lambda k: SH[k]['end']
SHOTS = T['shots']
DARK = {'site10', 'rule2', 'log2', 'slips3', 'why3', 'slow3', 'kort4', 'buy5', 'land5', 'dead6', 'after6', 'fyn6', 'zone7', 'add7', 'pend8', 'cal8', 'exp8', 'price9', 'route10', 'form10', 'write10', 'reason10', 'movia10', 'dsb10', 'not10', 'fee10', 'gaeld10', 'end'}
# video-craft (Mads's skill, 11 Dec): room tone is the 'sound camera'. One continuous bed per place (consecutive shots
# in the same kind of place share it, so nothing restarts at a cut inside one place), and a new place's bed comes in
# 0.6 s BEFORE its picture (J-cut) while the old one fades under it. No whoosh on every cut (only chapter cards keep one).
def bed_kind(i):
    if i.startswith('card'): return None
    if i.startswith('field'): return 'field'
    if i in DARK: return 'dark'
    if i == 'me1': return 'hall'
    return 'street'
spans = []
for s in SHOTS:
    k = bed_kind(s['id'])
    if spans and spans[-1][0] == k and abs(spans[-1][2] - s['start']) < 0.05: spans[-1][2] = s['end']
    else: spans.append([k, s['start'], s['end']])
JCUT = 0.6
for n, (k, a, b) in enumerate(spans):
    if k is None or b - a < 0.6: continue
    a0 = a - JCUT if n else a; d = b - a0
    if k == 'field': x, g = drone(d + 0.2, (55.0, 82.41)), 0.7
    elif k == 'dark': x, g = drone(d + 0.2, (49.0, 73.42, 98.0)), 0.45
    elif k == 'hall': x, g = air(d + 0.2, 300), 0.9            # the underground hall
    else: x, g = loop(STREET, d + 0.2), 0.8                     # outdoors: bus stop, station, the three panels
    bedput(x, a0, b, g, JCUT if n else 0.25, 0.35)
for s in SHOTS:
    i, a, b = s['id'], s['start'], s['end']
    if b - a < 0.6: continue
    if i.startswith('card'):                                   # chapter card: a soft swish in, a low note
        put(hits, swish(0.3, 500, 2600), a, 0.35); put(hits, bell(((196, 0.5), (294, 0.3), (392, 0.2)), 1.4, 0.5), a + 0.12, 0.35)
    if i.startswith('tri') or i == 'cmp4': put(hits, swish(0.3, 700, 4200), a - 0.05, 0.4); put(hits, tick(1500), a + 0.05, 0.4); put(hits, tick(1700), a + 0.13, 0.4); put(hits, tick(1900), a + 0.21, 0.4)
def has(k): return k in CUE
for k in ('swipe1', 'triSwipe', 'endSwipe', 'press5', 'tap4a', 'tap4b'):
    if has(k): put(hits, blip(1150), CUE[k], 0.4)
for k in ('triOk', 'ok2', 'endOk', 'land5', 'paid6', 'app4'):
    if has(k): put(hits, CHIME, CUE[k], 0.6)
for k in ('hopOn', 'triHop', 'endHop'):
    if has(k):
        for n in range(3): put(hits, step(), CUE[k] + n * 0.13, 0.35)
# the case object (the kontrolafgift slip) has ONE soft signature sound: a paper breath + a near-sine tone, slightly
# different in pitch and level every time it comes back (video-craft 4.8). No bass booms anywhere (4.11).
SIG_P = (1.0, 0.985, 1.02, 0.99, 1.015, 0.98, 1.01, 0.995); SIG_G = (0.0, -1.5, -0.5, -2.0, -1.0, 0.5, -1.5, -0.5)
def signature(n):
    d = 0.9; t_ = tt(d); f = 784.0 * SIG_P[n % 8]
    tone = (np.sin(2 * np.pi * f * t_) + 0.12 * np.sin(2 * np.pi * 2 * f * t_)) * np.minimum(1, t_ / 0.012) * dec(d, 0.32)
    paper = bp(noise(d), 1800, 6000) * np.sin(np.pi * np.minimum(1, t_ / 0.28)) ** 2 * (t_ < 0.28) * 0.35
    return fade(tone * 0.5 + paper, 0.004, 0.2) * db(SIG_G[n % 8])
put(hits, slap(0.9, 1.3), CUE['slip1'], 0.8); put(hits, signature(0), CUE['slip1'] + 0.05, 0.5)
for n, k in enumerate(('hStamp', 'aStamp', 'bStamp', 'cStamp', 'dStamp', 'stamp4', 'stamp4b')):
    put(hits, STAMP, CUE[k], 0.75); put(hits, signature(n + 1), CUE[k] + 0.06, 0.4)
for g, st in (('hGo', 'hStop'), ('aGo', 'aStop'), ('bGo', 'bStop'), ('cGo', 'cStop'), ('dOn', 'dStop')):       # the stopwatch runs, then one click
    sh = 0.75 if g == 'hGo' else 0.0          # case 1: the Blender plate holds the bus 0.75 s longer (shots.py go1), the overlay stopwatch too
    a, b = CUE[g] + sh, CUE[st] + sh
    for n, k in enumerate(np.arange(a, b, 0.125)): put(hits, tick(2200 if n % 2 else 1800), k, 0.3)
    put(hits, thunk(), b, 0.5); put(hits, bell(((1760, 0.5), (2637, 0.2)), 0.5, 0.15), b, 0.35)
STAKES = ('slip1', 'f62', 'f5')        # the stake beats: everything but the voice steps back (subtract for the hit, 4.7)
for k in ('f63', 'f11', 'f29', 'f15', 'f14', 'f22', 'p1000', 'p750', 'm39', 'd64', 'not10', 'fee160'):
    if has(k): put(hits, tick(1100), CUE[k], 0.45)
for k in ('f62', 'f11red', 'f29red', 'f14red', 'f22red', 'f63b', 'x2a', 'x2b', 'x3', 'x4a', 'x4b', 'x5', 'x6', 'x8', 'err4', 'die6', 'exp8', 'gaeld', 'gebyr'):
    if has(k): put(hits, bell(((233, 0.5), (311, 0.35), (466, 0.15)), 0.6, 0.2), CUE[k], 0.4); put(hits, thunk(), CUE[k], 0.3)
for k in ('ag2', 'ag3', 'agenda', 'log1', 'log2', 'log3', 'tip1', 'tip2', 'tip3', 'step1', 'step2', 'wr1', 'wr2', 'wr3', 'wr4', 'wr5', 'at1', 'at2', 'at3', 'zones7', 'far7', 'add7', 'tag8', 'send8', 'days8', 'six8', 'valid8', 'act8', 'half9', 'form10', 'fast10', 'proof10', 'doc4', 'logOk4', 'start4', 'rule5', 'fyn6', 'card8', 'glemt8', 'm39b', 'd64b', 'back160', 'f2', 'f0', 'fAlso', 'fMetro'):
    if has(k): put(hits, tick(1500), CUE[k], 0.5)
for n, k in enumerate(np.arange(CUE['cal8'], CUE['cal0'], (CUE['cal0'] - CUE['cal8']) / 14)): put(hits, tick(1300 + n * 40), k, 0.4)
put(hits, bell(((311, 0.5), (466, 0.3)), 0.8, 0.3), CUE['cal0'], 0.4)
put(hits, swish(0.4, 1200, 300), CUE['drop6'], 0.5)
put(beds, LEAVE[:int(3.0 * SR)] * np.linspace(1, 0, int(3.0 * SR)), CUE['endGo'], 2.0)
bedput(pad(DUR - CUE['endCard'] + 0.1), CUE['endCard'], DUR, 1.0, 0.5, 1.5)
put(hits, bell(((698.5, 0.5), (1046.5, 0.35), (1396.9, 0.2)), 1.2, 0.4), CUE['endCard'], 0.35)

# ---- a little room on the hits (short reverb) ------------------------------------------------------------
ir = lp(noise(0.7), 4500) * dec(0.7, 0.16); ir[:int(0.012 * SR)] = 0; ir /= np.sqrt(np.sum(ir ** 2))
hits = hits + signal.fftconvolve(hits, ir)[:N] * 0.16

# ---- house mix: the voice in front ------------------------------------------------------------------------
voice_raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', 'vo/vo.wav', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
v = np.frombuffer(voice_raw, np.float32).astype(np.float64); voice = np.zeros(N); voice[:min(N, len(v))] = v[:N]
# light voice chain (video-craft 4.4): HPF 50 Hz, then ~2:1 above the speech level, 50 ms attack, 75 % wet. No top boost.
voice = hp(voice, 50)
env = np.sqrt(signal.lfilter([1 - np.exp(-1 / (0.05 * SR))], [1, -np.exp(-1 / (0.05 * SR))], voice ** 2))
thr = np.sqrt(np.mean(voice[np.abs(voice) > 0.02 * np.max(np.abs(voice))] ** 2))
gr = np.where(env > thr, (thr / np.maximum(env, 1e-9)) ** 0.5, 1.0)
voice = 0.25 * voice + 0.75 * voice * gr
voice *= db(-3.0) / np.max(np.abs(voice))
BED_UNDER, HIT_UNDER, RAMP = 0.07, 0.15, 0.2
t = np.arange(N) / SR; gb = np.ones(N); gh = np.ones(N)
for l in T['lines']:
    a, b = l['start'], l['end']
    k = np.clip(np.minimum((t - (a - RAMP)) / RAMP, ((b + RAMP) - t) / RAMP), 0, 1)   # 0 outside, 1 while speaking
    gb = np.minimum(gb, 1 - k * (1 - BED_UNDER)); gh = np.minimum(gh, 1 - k * (1 - HIT_UNDER))
def dipcurve(c, pre=0.5, hold=2.2, depth=0.85):   # 0 -> depth -> 0 around a cue: a short hole where the hit would be
    return depth * np.clip(np.minimum((t - (c - pre)) / 0.35, (c + hold - t) / 0.9), 0, 1)
gs = np.ones(N)
for k in STAKES:
    if k in CUE: gs *= 1 - dipcurve(CUE[k])
bg = beds * db(-21) * gb * gs + hits * db(-9) * gh
# ---- one motif (video-craft 5.1-5.4): 6 notes over a 4-note bass in F, re-coloured per beat, never new cues:
# plain at the hook's slip, minor where the fine looks unfair (62 of 63 kept), a minor fragment at '5 of 216', warm and
# resolved under the end line. While it plays, the music bed steps back so only the motif owns the moment.
def note(f, d, k=1.0):
    t_ = tt(d); x = np.sin(2 * np.pi * f * t_) + 0.25 * np.sin(2 * np.pi * 2 * f * t_) * dec(d, 0.3) + 0.06 * np.sin(2 * np.pi * 3 * f * t_) * dec(d, 0.15)
    return fade(x * np.minimum(1, t_ / 0.02) * dec(d, 0.55 * k), 0.005, 0.25)
def motif(mel, bass, step=0.42):
    d = step * len(mel) + 1.8; out = np.zeros(int(d * SR))
    for n, f in enumerate(mel): x = note(f, 1.6, 1.0 if n < len(mel) - 1 else 2.2); i = int(n * step * SR); out[i:i + len(x)] += x[:len(out) - i] * 0.5
    bs = step * len(mel) / len(bass)
    for n, f in enumerate(bass): x = note(f, bs + 0.9, 2.5); i = int(n * bs * SR); out[i:i + len(x)] += x[:len(out) - i] * 0.35
    return out
A4, C5, D5, G4, F4, Ab4, Db5 = 440.0, 523.25, 587.33, 392.0, 349.23, 415.30, 554.37
F2, D2, Bb1, C2, Db2 = 87.31, 73.42, 58.27, 65.41, 69.30
MOTIF = []
if 'slip1' in CUE: MOTIF.append((CUE['slip1'] + 0.5, motif((A4, C5, D5, C5, A4, G4), (F2, D2, Bb1, C2))))                 # plain, open end
if 'f62' in CUE: MOTIF.append((CUE['f62'] + 0.3, motif((Ab4, C5, Db5, C5, Ab4, G4), (F2, Db2, Bb1, C2))))                 # minor
if 'f5' in CUE: MOTIF.append((CUE['f5'] + 0.3, motif((Ab4, C5, Db5), (F2, Db2), 0.55)))                                    # fragment
if 'endCard' in CUE: MOTIF.append((CUE['endCard'] + 0.4, motif((A4, C5, D5, C5, A4, F4), (F2, D2, Bb1, C2, F2), 0.5)))    # resolved
mot = np.zeros(N); gmo = np.ones(N)
for c, x in MOTIF:
    put(mot, x, c); d = len(x) / SR
    gmo *= 1 - 0.8 * np.clip(np.minimum((t - (c - 0.6)) / 0.5, (c + d - 0.5 - t) / 1.0), 0, 1)
# music bed (ElevenLabs Music, instrumental; kept outside the repo): about 20 dB under the voice while it speaks (as in the English
# video; at -23 it read as 'only drones'), +5 dB in the gaps. Mads 10 Dec: every video gets a calm bed, 'No music is worse'.
MUSIC_DB = float(os.environ.get('MUSIC_DB', '-20'))
MUSIC = os.environ.get('MUSIC', '/mnt/project-files/youtube-long/music/bed-en-v1.mp3')
if not os.path.exists(MUSIC): raise SystemExit('music bed missing: ' + MUSIC + ' (every video gets one; set MUSIC=)')
if True:
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', MUSIC, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    m = np.frombuffer(raw, np.float32).astype(np.float64); xf = SR * 3; mus = np.zeros(N + len(m)); w = np.ones(len(m)); w[:xf] = np.linspace(0, 1, xf); w[-xf:] = np.linspace(1, 0, xf); i = 0
    while i < N: mus[i:i + len(m)] += m * w; i += len(m) - xf
    mus = mus[:N]; mus[:SR] *= np.linspace(0, 1, SR)
    vr = np.sqrt(np.mean(voice[np.abs(voice) > 0.02] ** 2)); mus *= vr * db(MUSIC_DB) / np.sqrt(np.mean(mus ** 2))
    gm = 1 + (gb - BED_UNDER) / (1 - BED_UNDER) * (db(5) - 1)
    gm *= gs * gmo                                               # the bed steps back at the stakes and under the motif
    bg = bg + mus * gm
    mot *= vr * db(MUSIC_DB - 1) / np.sqrt(np.mean(mot[np.abs(mot) > 1e-4] ** 2))
    bg = bg + mot * (1 + (gb - BED_UNDER) / (1 - BED_UNDER) * (db(3) - 1))
    # mute test (video-craft 5.7 / 4.9): without the music, the effects + room tone must leave no silent holes
    sfx = beds * db(-21) * gb * gs + hits * db(-9) * gh; w = SR // 2
    holes = [round(i / SR, 1) for i in range(SR, int((DUR - 1) * SR), w) if np.min(gb[i:i + w]) > 0.99 and np.sqrt(np.mean(sfx[i:i + w] ** 2)) < db(-60)]
    print('mute test: %d half-second gaps between lines that go silent without music%s' % (len(holes), (' at ' + ', '.join(map(str, holes[:20]))) if holes else ''))
    print('music under voice:', MUSIC_DB, 'dB, +5 dB in gaps')
end = np.clip((DUR - t) / 0.35, 0, 1); bg *= end
bg = np.tanh(bg * 1.2) / 1.2          # soft ceiling so a stack of hits can't clip
mix = voice + bg
os.makedirs('out', exist_ok=True)
def save(name, x):
    x = x[:int(DUR * SR)]
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f64le', '-ar', str(SR), '-ac', '1', '-i', '-', '-ac', '2', '-c:a', 'pcm_s24le', name], input=x.tobytes(), check=True)
save('out/voice.wav', voice); save('out/bg.wav', bg); save('out/mix.wav', mix)
print('wrote out/voice.wav out/bg.wav out/mix.wav', round(DUR, 2), 's; peak', round(float(np.max(np.abs(mix))), 3))
