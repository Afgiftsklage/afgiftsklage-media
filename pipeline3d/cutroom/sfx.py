# pipeline3d/cutroom/sfx.py : the shared sound library. Every sound is made in code (numpy + scipy), so there are no
# licences to track in this public repo and any sound can be re-made at any length.
# First collected from Reel 19's make_sound.py (9 Dec 2026); add new sounds here, never in a Reel folder.
#
# Every function returns a mono numpy array at SR. An edit file names them in its "sfx" list:
#   ["slap", <time or cue>, <gain dB>, {"pitch": 0.95}]     -> slap(pitch=0.95) placed at that time
# Beds (room tones, rides, drones) are used by the "places" in the edit file, see cutroom.py.
import numpy as np
from scipy import signal

SR = 48000
_rng = np.random.default_rng(19)
def seed(n): global _rng; _rng = np.random.default_rng(n)

def tt(d): return np.arange(int(d * SR)) / SR
def noise(d): return _rng.standard_normal(int(d * SR))
def bp(x, lo, hi, order=2): return signal.sosfilt(signal.butter(order, [lo, hi], 'bandpass', fs=SR, output='sos'), x)
def lp(x, f, order=2): return signal.sosfilt(signal.butter(order, f, 'lowpass', fs=SR, output='sos'), x)
def hp(x, f, order=2): return signal.sosfilt(signal.butter(order, f, 'highpass', fs=SR, output='sos'), x)
def dec(d, tau): return np.exp(-tt(d) / tau)
def fade(x, a=0.005, r=0.01):
    n = len(x); e = np.ones(n); na, nr = min(n, int(a * SR)), min(n, int(r * SR))
    if na: e[:na] = np.linspace(0, 1, na)
    if nr: e[-nr:] = np.minimum(e[-nr:], np.linspace(1, 0, nr))
    return x * e
def sweep(d, f0, f1, curve=1.0):
    k = np.linspace(0, 1, int(d * SR)) ** curve; f = f0 + (f1 - f0) * k
    return np.sin(2 * np.pi * np.cumsum(f) / SR)
def put(bus, x, t, gain=1.0):
    i = int(round(t * SR)); j0 = max(0, -i); i = max(0, i); j = min(len(bus), i + len(x) - j0)
    if j > i: bus[i:j] += x[j0:j0 + j - i] * gain
def db(g): return 10 ** (g / 20)

# ---------------- hits ----------------
def slap(pitch=1.0, body=1.0):            # a paper slip hitting the desk
    d = 0.3; x = bp(noise(d), 900, 5200) * dec(d, 0.03) * 0.9
    x += sweep(d, 120 * pitch, 52 * pitch) * dec(d, 0.07) * 0.9 * body
    return fade(x)
def boom(f=48, d=0.9, tau=0.28):          # the weight under a big number
    return fade(sweep(d, f * 1.9, f, 0.4) * dec(d, tau) + lp(noise(d), 160) * dec(d, 0.08) * 0.5)
def tick(f=1500):                          # a light card landing
    d = 0.09; return fade(bp(noise(d), 2500, 8000) * dec(d, 0.012) * 0.6 + np.sin(2 * np.pi * f * tt(d)) * dec(d, 0.02) * 0.35)
def bell(freqs=((1318.5, 0.5), (1760, 0.45), (2637, 0.12)), d=0.7, tau=0.2):
    t = tt(d); return fade(sum(np.sin(2 * np.pi * f * t) * a for f, a in freqs) * np.exp(-t / tau), 0.002, 0.05)
def ok(): return bell(((1318.5, 0.5), (1760, 0.45), (2637, 0.12)), 0.6, 0.18)
def blip(f=1000, d=0.05): t = tt(d); return fade(np.sign(np.sin(2 * np.pi * f * t)) * 0.3 + np.sin(2 * np.pi * f * t) * 0.5, 0.003, 0.012)
def swish(d=0.26, f0=700, f1=3800):        # paper sliding
    k = np.linspace(0, 1, int(d * SR)); x = noise(d); out = np.zeros_like(x)
    for a, b in ((0, 0.34), (0.33, 0.67), (0.66, 1.0)):
        fc = f0 + (f1 - f0) * (a + b) / 2
        out += bp(x, fc * 0.7, min(fc * 1.4, SR / 2 - 100)) * np.exp(-((k - (a + b) / 2) / 0.22) ** 2)
    return fade(out * np.sin(np.pi * k) ** 0.7, 0.02, 0.04)
def rewind(d=0.34):
    k = np.linspace(0, 1, int(d * SR))
    chirp = sweep(d, 500, 2600, 1.6) * (0.5 + 0.5 * np.sin(2 * np.pi * 46 * tt(d))) * 0.5
    return fade((swish(d, 500, 5000) * 0.9 + chirp) * np.sin(np.pi * k) ** 0.5, 0.01, 0.03)
def printer(d=0.36):
    t = tt(d); saw = 2 * ((150 * t) % 1) - 1
    return fade(lp(saw, 1800) * 0.4 * (0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 31 * t))) + hp(noise(d), 3000) * 0.16, 0.01, 0.03)
def step(): d = 0.08; return fade(lp(noise(d), 260) * dec(d, 0.02) * 1.6 + sweep(d, 150, 80) * dec(d, 0.02) * 0.5)
def steps(n=8, every=0.14): # a little run of footsteps, alternating weight
    out = np.zeros(int((n * every + 0.2) * SR))
    for i in range(n): put(out, step(), i * every, 0.25 + 0.1 * (i % 2))
    return out
def hiss(d=0.5): k = np.linspace(0, 1, int(d * SR)); return fade(hp(noise(d), 2500) * np.sin(np.pi * k) ** 0.6 * 0.5, 0.03, 0.08)
def thunk(): d = 0.2; return fade(sweep(d, 160, 60) * dec(d, 0.04) + bp(noise(d), 300, 1500) * dec(d, 0.02) * 0.5)
def squeak(d=0.24): k = np.linspace(0, 1, int(d * SR)); return fade(bp(noise(d), 2200, 5200) * (0.4 + 0.6 * np.sin(np.pi * k)) * 0.5, 0.02, 0.03)
def pop(f=880):                            # a badge popping on: a bright little bubble
    d = 0.16; return fade(sweep(d, f * 0.7, f * 1.6, 0.6) * dec(d, 0.05) * 0.7 + np.sin(2 * np.pi * f * 2 * tt(d)) * dec(d, 0.03) * 0.25)
def unpop(f=880):
    d = 0.3; return fade(sweep(d, f * 1.5, f * 0.4, 0.8) * dec(d, 0.1) * 0.7)
def tap(): d = 0.05; return fade(bp(noise(d), 1500, 5000) * dec(d, 0.008) * 0.8)
def zipp(d=0.24): k = np.linspace(0, 1, int(d * SR)); return fade(sweep(d, 500, 1500, 1.2) * 0.25 * np.sin(np.pi * k) + bp(noise(d), 2000, 6000) * 0.25 * np.sin(np.pi * k), 0.01, 0.02)
def ticks(n=5, every=0.12, f0=1300, df=-90):
    out = np.zeros(int((n * every + 0.2) * SR))
    for i in range(n): put(out, tick(f0 + i * df), i * every, 1.0)
    return out

# ---------------- transitions (the edit's own sounds) ----------------
def whoosh(d=0.45, up=True):               # air past the lens, for a whip; peaks at 60 % so it lands on the cut
    k = np.linspace(0, 1, int(d * SR)); env = np.where(k < 0.6, (k / 0.6) ** 2, ((1 - k) / 0.4) ** 1.5)
    x = noise(d); lo = bp(x, 200, 900) * 0.8; hi = bp(x, 1500, 7000) * 0.5
    mix_ = lo * (1 - k) + hi * k if up else lo * k + hi * (1 - k)
    return fade(mix_ * env, 0.01, 0.03)
def riser(d=1.5, f0=200, f1=2400):         # builds into a cut or a hit; ends exactly at its length
    k = np.linspace(0, 1, int(d * SR)); x = noise(d); out = np.zeros_like(x)
    for a in np.linspace(0, 1, 6)[:-1]:
        b = a + 0.2; fc = f0 * (f1 / f0) ** ((a + b) / 2); seg = np.exp(-((k - (a + b) / 2) / 0.14) ** 2)
        out += bp(x, fc * 0.7, min(fc * 1.5, SR / 2 - 100)) * seg
    tone = sweep(d, f0 / 2, f1 / 4, 1.5) * 0.15
    return fade((out + tone) * k ** 2.2, 0.05, 0.004)
def shimmer(d=0.8):                        # a soft bright swell for a light-flash cut (into a memory)
    t = tt(d); k = t / d
    x = sum(np.sin(2 * np.pi * f * t + i) * a for i, (f, a) in enumerate(((1760, .3), (2217, .25), (2637, .2), (3520, .12))))
    x = x * (0.6 + 0.4 * np.sin(2 * np.pi * 7 * t)) + hp(noise(d), 5000) * 0.15
    return fade(x * np.sin(np.pi * k) ** 1.5 * 0.5, 0.01, 0.05)
def sub_drop(d=0.8): return fade(sweep(d, 90, 32, 0.5) * dec(d, 0.3) * 1.0, 0.002, 0.1)   # under a punch-in

# ---------------- beds (room tones etc.) ----------------
def drone(d, notes=(55.0, 82.41, 110.0)):
    t = tt(d); x = sum(np.sin(2 * np.pi * f * t + i) + 0.4 * np.sin(2 * np.pi * f * 1.005 * t) for i, f in enumerate(notes))
    return lp(x, 300) * 0.2 * (0.8 + 0.2 * np.sin(2 * np.pi * 0.35 * t))
def air(d, colour=420):                    # room tone: small = 900, hall = 420-600
    return (lp(noise(d), colour) * 2.2 + np.sin(2 * np.pi * 100 * tt(d)) * 0.04) * 0.25
def hall(d):                               # a big station hall: low air, a far murmur, the odd far step
    x = air(d, 380) * 1.1 + bp(noise(d), 250, 900) * 0.06 * (0.7 + 0.3 * np.sin(2 * np.pi * 0.21 * tt(d)))
    for k in np.arange(0.4, d - 0.2, 0.83): put(x, step() * 0.18, k + 0.11 * np.sin(k * 7))
    return x
def ride(d):                               # inside a moving train or metro: rumble + rail joints
    t = tt(d); x = bp(noise(d), 45, 320) * 2.4 * (0.8 + 0.2 * np.sin(2 * np.pi * 6.5 * t))
    for k in np.arange(0.25, d - 0.2, 0.62):
        for o in (0, 0.09): put(x, thunk() * 0.35, k + o)
    return x * 0.28
def arrive(d=2.6):                         # a metro gliding in
    t = tt(d); k = t / d; f = 300 - 200 * k ** 0.7; ph = 2 * np.pi * np.cumsum(f) / SR
    whine = (np.sin(ph) + 0.5 * np.sin(2 * ph)) * 0.3; rumble = lp(noise(d), 220) * 1.1
    return fade((whine + rumble) * np.minimum(1, k / 0.35) * (1 - k) ** 0.6, 0.1, 0.2)
def train_leave(d=3.2):
    t = tt(d); k = t / d; f = 85 + 230 * k ** 1.4; ph = 2 * np.pi * np.cumsum(f) / SR
    whine = (np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.25 * np.sin(3 * ph)) * 0.35
    return fade((whine + lp(noise(d), 220) * 1.2) * np.minimum(1, k / 0.15) * (1 - k) ** 1.3, 0.05, 0.2)
def bus(d):                                # inside a city bus: diesel idle/drive hum, low road rumble, the odd body rattle (no rail joints)
    t = tt(d); x = bp(noise(d), 40, 240) * 2.0 * (0.85 + 0.15 * np.sin(2 * np.pi * 0.4 * t))
    x += (np.sin(2 * np.pi * 31 * t) + 0.5 * np.sin(2 * np.pi * 62 * t + 1) + 0.25 * np.sin(2 * np.pi * 93 * t + 2)) * 0.05
    for k in np.arange(0.7, d - 0.2, 1.9): put(x, bp(noise(0.12), 900, 3000) * dec(0.12, 0.03) * 0.12, k + 0.3 * np.sin(k * 5))
    return x * 0.3
def pad(d, notes=(174.61, 220.0, 261.63, 349.23)):
    t = tt(d); x = sum(np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 2 * f * t) for f in notes)
    return x * np.minimum(1, t / 0.5) * np.minimum(1, (d - t) / 0.5) * 0.1
def silence(d): return np.zeros(int(d * SR))

HITS = {k: v for k, v in globals().items() if k in (
    'slap boom tick bell ok blip swish rewind printer step steps hiss thunk squeak pop unpop tap zipp ticks '
    'whoosh riser shimmer sub_drop arrive train_leave').split()}
BEDS = {'drone': drone, 'air': air, 'hall': hall, 'ride': ride, 'bus': bus, 'pad': pad, 'silence': silence}

# rooms: a short impulse response per kind of place (reverb on the hits that happen there)
def room_ir(size='small'):
    d, tau, col = {'small': (0.5, 0.11, 4500), 'medium': (0.9, 0.22, 4000), 'hall': (1.8, 0.55, 3200), 'dry': (0.05, 0.01, 8000)}[size]
    ir = lp(noise(d), col) * dec(d, tau); ir[:int(0.012 * SR)] = 0
    return ir / np.sqrt(np.sum(ir ** 2))
