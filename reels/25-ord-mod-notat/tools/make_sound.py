# make_sound.py : the whole soundtrack, synthesised in code from the same timeline as the picture.
#   out/voice.wav  the voice alone            (stem for pipeline3d/check-mix.py)
#   out/bg.wav     everything else, as ducked (stem)
#   out/mix.wav    voice + background
# The doors, the check-in chime and the street air are ElevenLabs sound effects in sfx/ (git-ignored, this repo is public;
# copies in /mnt/project-files/social/case-meter/sfx/). If a file is missing a synthesised stand-in is used, so the Reel can
# still be rebuilt. The whistle, steps, train and the handheld are made in code; the calm music bed is Cutroom's own score.
# House mix: while the voice speaks, beds drop to 10 %, hits to 15 % and music to 32 %, with 0.2 s ramps.
# The finished mix is kept in sound/mix.flac (what tools/finish.sh and the full-length preview use).
# Usage: python3 tools/make_sound.py    (needs numpy + scipy)
import json, subprocess, sys
import numpy as np
from scipy import signal
SR = 48000
T = json.load(open('remotion/src/timeline.json'))
DUR = T['duration']; CUE = T['cues']; SH = {s['id']: s for s in T['shots']}
N = int(DUR * SR) + SR // 2
rng = np.random.default_rng(25)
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

def whistle(d=0.62):                       # a pea whistle: two close tones with the ball's trill
    t = tt(d); trill = 1 + 0.035 * np.sin(2 * np.pi * 34 * t)
    ph1 = 2 * np.pi * np.cumsum(2900 * trill) / SR; ph2 = 2 * np.pi * np.cumsum(3080 * trill) / SR
    x = (np.sin(ph1) + 0.7 * np.sin(ph2)) * (0.75 + 0.25 * np.sign(np.sin(2 * np.pi * 34 * t))) + bp(noise(d), 2500, 4000) * 0.25
    env = np.minimum(1, t / 0.03) * np.minimum(1, (d - t) / 0.08)
    return fade(x * env * 0.5, 0.005, 0.03)
def shout(d=0.75):                         # a far voice through the noise: formant-ish noise, no words
    t = tt(d); src = 2 * ((165 * (1 + 0.06 * np.sin(2 * np.pi * 3 * t)) * t) % 1) - 1
    x = bp(src, 500, 900) * 0.7 + bp(src, 1100, 1700) * 0.4 + bp(noise(d), 600, 1500) * 0.15
    env = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 0.6 * (0.7 + 0.3 * np.sin(2 * np.pi * 4.5 * t))
    return fade(lp(x, 1800) * env * 0.6, 0.03, 0.08)
def buzz(f=180, d=0.34):                   # the handheld's "no": two short low buzzes
    t = tt(d); sq = np.sign(np.sin(2 * np.pi * f * t)) * 0.35
    gate = ((t % 0.17) < 0.12).astype(float)
    return fade(lp(sq, 2500) * gate, 0.003, 0.02)
def train_arrive(d=2.8):                   # the leave sound backwards: in, braking, still
    x = train_leave(d)[::-1].copy(); k = np.linspace(0, 1, len(x))
    x += bp(noise(d), 2400, 5200) * np.clip((k - 0.55) / 0.3, 0, 1) * (1 - k) * 0.25   # a soft brake squeal
    return fade(x, 0.2, 0.15)
def chirp_birds(d):                        # a few far birds: the platform is outdoors
    x = np.zeros(int(d * SR))
    for k in np.arange(0.4, d - 0.4, 1.7):
        for j in range(3): put(x, bell(((3200 + 400 * j + rng.random() * 300, 0.5),), 0.08, 0.02), k + j * 0.11 + rng.random() * 0.2, 0.25)
    return x
def outdoors(d): return air(d, 700) * 0.8 + lp(noise(d), 120) * 0.25 + chirp_birds(d)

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
DOORS = smp('doors_close', 0.6, peak=0.6, standin=lambda: np.concatenate([hiss(0.6), thunk()]))     # hiss, then the thud 0.65 s in
CHIME = smp('chime', peak=0.5, standin=lambda: bell(((1318.5, 0.5), (1760, 0.45), (2637, 0.12)), 0.7, 0.2))
STREET = smp('street', peak=0.5, standin=lambda: air(10))
def note(f, d, tau=0.55):                  # a soft felt-piano-like tone for the motif
    t = tt(d); x = np.sin(2 * np.pi * f * t) + 0.22 * np.sin(4 * np.pi * f * t) + 0.06 * np.sin(6 * np.pi * f * t)
    return fade(lp(x * np.exp(-t / tau) * np.minimum(1, t / 0.008), 3200), 0.002, 0.08)
def motif(freqs, step=0.3, last=1.4):      # the one motif (video-craft 5.1-5.4): six notes, re-coloured, never a new cue
    out = np.zeros(int((step * (len(freqs) - 1) + last) * SR))
    for i, f in enumerate(freqs):
        x = note(f, last if i == len(freqs) - 1 else step * 1.8, 0.9 if i == len(freqs) - 1 else 0.45)
        a = int(i * step * SR); out[a:a + len(x)] += x[:len(out) - a]
    return out * 0.16
M_PLAIN = (440.0, 587.33, 523.25, 440.0, 349.23, 392.0)      # D minor, open on G: the note is held up
M_LOW = (440.0, 415.3, 349.23)                               # its first notes, falling: the scale tips
M_WARM = (523.25, 698.46, 659.26, 523.25, 440.0, 349.23)     # the same shape home in F major: the check-in that works
def handheld(k=1.0):                       # the note's one soft signature sound: the handheld's two-tone chirp
    return np.concatenate([fade(np.sin(2 * np.pi * f * k * tt(d)) + 0.18 * np.sin(4 * np.pi * f * k * tt(d)), 0.004, 0.03) * 0.42 for f, d in ((784, 0.07), (1046.5, 0.12))])
def steps(a, b, n, g=0.3):
    for i in range(n): put(hits, step(), a + (b - a) * i / max(1, n - 1), g * (0.85 + 0.3 * rng.random()))
def platform(a, b, g=0.55, idle=True):     # outdoors at a small station: air, a few birds, the train ticking over
    x = outdoors(b - a + 0.1) + loop(STREET, b - a + 0.1)[:int((b - a + 0.1) * SR)] * 0.25
    if idle: x += lp(noise(b - a + 0.1), 95) * 0.8 * (0.85 + 0.15 * np.sin(2 * np.pi * 7.5 * tt(b - a + 0.1)))
    bedput(x, a, b, g, 0.15, 0.2)

# ---- the cues ---------------------------------------------------------------------------------------------
S = lambda k: SH[k]['start']; E = lambda k: SH[k]['end']
J = 0.25                                   # a place is heard this long before it is seen
# open: the whistle is the first thing heard; everything dips under "850 kr." (subtract for the hit, no boom)
platform(0.0, E('open') + 0.15, 0.7)
put(hits, whistle(0.62), 0.0, 1.0); put(hits, whistle(0.3), CUE['openWhistle'] + 0.3, 0.6)
put(hits, shout(0.8), CUE['bubble'] - 0.05, 0.35); put(hits, tick(1900), CUE['bubble'], 0.3)
put(hits, bell(((1318.5, 0.5), (1975.5, 0.2)), 0.5, 0.15), CUE['ja'], 0.25)
# note: the handheld comes up and chirps; the rewind
bedput(air(E('note') - S('note') + 0.4, 900), S('note'), E('note') + 0.1, 0.5, 0.1, 0.1)
put(hits, swish(0.26, 700, 3000), CUE['noteIn'] - 0.15, 0.3); put(hits, handheld(), CUE['noteIn'] + 0.12, 0.6)
put(hits, rewind(0.36), CUE['rewind'], 0.7)
# the platform, one long take: in, the thought, out again, the wave, whistle and shout, the doors, the run and the jump
platform(S('board') - J, E('board') + 0.1, 0.7)
steps(CUE['walk'], CUE['stepIn'] - 0.15, 4, 0.35); put(hits, thunk(), CUE['stepIn'], 0.22); steps(CUE['stepIn'] + 0.3, CUE['stepIn'] + 0.6, 2, 0.25)
put(hits, squeak(0.12), CUE['startle'], 0.18); put(hits, swish(0.2, 1500, 4200), CUE['cardUp'], 0.25)
steps(CUE['hopOut'] - 0.3, CUE['hopOut'], 2, 0.35); put(hits, thunk(), CUE['hopOut'] + 0.12, 0.35); steps(CUE['hopOut'] + 0.4, CUE['wave'] - 0.1, 2, 0.35)
for i in range(4): put(hits, swish(0.16, 1800 + 150 * (i % 2), 4200), CUE['wave'] + i * 0.36, 0.16)
put(hits, whistle(0.62), CUE['whistle'], 1.0); put(hits, whistle(0.3), CUE['whistle'] + 0.76, 0.6)
put(hits, shout(0.9), CUE['shout'], 0.6)
for i in range(3): put(hits, blip(1900, 0.07), CUE['doorsClose'] - 0.55 + i * 0.13, 0.2)
put(hits, DOORS, CUE['doorsClose'] - 0.5, 0.6)
steps(CUE['run'], CUE['jump'] - 0.08, 7, 0.45); put(hits, thunk(), CUE['jump'] + 0.18, 0.5); put(hits, step(), CUE['jump'] + 0.24, 0.4)
put(hits, DOORS, CUE['closeLast'] - 0.65, 0.45)
# scan: inside, the handheld says no (its chirp turned round, low)
bedput(ride(E('scan') - S('scan') + 0.6), S('scan') - 0.1, E('scan') + 0.2, 0.8, 0.1, 0.2)
put(hits, buzz(150), CUE['scanBeep'], 0.42)
# complaint: a quiet room, the reminder on the phone, then the letter slides in and lands
bedput(air(E('complaint') - S('complaint') + 0.5, 900), S('complaint') - J, E('complaint') + 0.1, 0.55)
put(hits, swish(0.3, 600, 2600), CUE['letter'] - 0.25, 0.4); put(hits, slap(1.0, 0.6), CUE['letter'] + 0.05, 0.35)
# split: both accounts at once: the platform, the shout above, the handheld below, then two steps in
platform(S('split') - J, E('split') + 0.1, 0.6)
put(hits, shout(0.7), S('split') + 0.35, 0.3); put(hits, handheld(1.0), S('split') + 0.12, 0.5)
steps(CUE['goIn'], CUE['goIn'] + 0.3, 2, 0.35)
# the clock runs from 37 to 44, then the scale: her word, the note (its chirp), the tip
bedput(air(E('scale') - S('scale') + 0.5, 500), S('scale') - J, E('scale') + 0.1, 0.6)
for i in range(7): put(hits, tick(2100 - i * 50), CUE['sweep'] + (CUE['sweepEnd'] - CUE['sweep']) * i / 6, 0.4)
put(hits, thunk(), CUE['ord'] + 0.12, 0.35)
put(hits, handheld(0.94), CUE['notat'] + 0.02, 0.5); put(hits, thunk(), CUE['notat'] + 0.15, 0.45)
put(hits, squeak(0.35), CUE['tip'], 0.22); put(hits, thunk(), CUE['tip'] + 0.4, 0.5)
# next: she lets it go; the train leaves; the reader says yes; somebody comes running too late
platform(S('next') - J, DUR, 0.65, idle=False)
put(beds, train_leave(3.4), CUE['depart'] - 0.1, 0.9)
put(hits, CHIME, CUE['tapOk'], 0.55)
steps(CUE['late'] - 1.3, CUE['late'] - 0.05, 8, 0.4)

# ---- a little room on the hits (short reverb) ------------------------------------------------------------
ir = lp(noise(0.7), 4500) * dec(0.7, 0.16); ir[:int(0.012 * SR)] = 0; ir /= np.sqrt(np.sum(ir ** 2))
hits = hits + signal.fftconvolve(hits, ir)[:N] * 0.16

# ---- house mix: the voice in front ------------------------------------------------------------------------
voice_raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', 'vo/vo.wav', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
v = np.frombuffer(voice_raw, np.float32).astype(np.float64); voice = np.zeros(N); voice[:min(N, len(v))] = v[:N]
voice *= db(-3.0) / np.max(np.abs(voice))
BED_UNDER, HIT_UNDER, RAMP = 0.1, 0.15, 0.2      # room tone floor 10 % so a pause inside a line is never a hole
t = np.arange(N) / SR; gb = np.ones(N); gh = np.ones(N)
for l in T['lines']:
    a, b = l['start'], l['end']
    k = np.clip(np.minimum((t - (a - RAMP)) / RAMP, ((b + RAMP) - t) / RAMP), 0, 1)   # 0 outside, 1 while speaking
    gb = np.minimum(gb, 1 - k * (1 - BED_UNDER)); gh = np.minimum(gh, 1 - k * (1 - HIT_UNDER))
def dip(at, pre=0.4, depth=0.08, rel=0.25):   # video-craft 4.7: subtract for the hit, no riser
    return 1 - (1 - depth) * np.clip(np.minimum((t - (at - pre)) / 0.12, (at + rel - t) / rel), 0, 1) * (t < at + rel)
gd = dip(CUE['amount'], 0.35, 0.12, 0.5) * dip(CUE['tip'] + 0.4, 0.3, 0.25, 0.2)       # the stake, and the scale landing
bg = beds * db(-21) * gb * gd + hits * db(-6.5) * gh * np.maximum(gd, 0.5)

# ---- a calm music bed (Mads 10 Dec 2026: every video has calm music; no music is worse) -------------------------------
# The code-made score from Cutroom (pipeline3d/cutroom/music.py): soft pads and a little bass on a tempo map that passes
# through every change of place and the tip of the scale. Under the voice it drops to 32 % (Cutroom's house mix), between lines full.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'pipeline3d', 'cutroom'))
import sfx as _sfx, music as _music
_sfx.seed(25)
cuts = [S(k) for k in ('note', 'board', 'complaint', 'split', 'scale', 'next')]
beats, _rep = _music.tempo_map(cuts + [CUE['tip']], DUR, 0.55)
SEC = [dict(zip(('from', 'to', 'kind', 'chords', 'v'), x)) for x in (
    (0.0, S('board'), 'sparse', ['Dm', 'Bb'], 0.7),
    (S('board'), S('complaint'), 'sparse', ['Dm', 'Bb', 'F', 'C'], 0.75),
    (S('complaint'), S('scale'), 'break', ['Bb', 'Dm'], 0.65),
    (S('scale'), CUE['tip'], 'sparse', ['Dm', 'Gm'], 0.65),
    (CUE['tip'], S('next'), 'sparse', ['Dm'], 0.55),
    (S('next'), DUR, 'resolve', ['F', 'C', 'Bb', 'F'], 0.75))]
mus = _music.score(beats, SEC, DUR)[:, :N]
if mus.shape[1] < N: mus = np.pad(mus, ((0, 0), (0, N - mus.shape[1])))
mus *= db(-10) / max(1e-9, np.sqrt(np.mean(mus ** 2)) / 0.1)           # level by RMS, calm
mot = np.zeros(N); put(mot, motif(M_PLAIN, 0.27, 1.2), CUE['noteIn'] + 0.2, 1.0); put(mot, motif(M_LOW, 0.3, 1.0), CUE['tip'] + 0.35, 1.0); put(mot, motif(M_WARM, 0.32, 1.8), CUE['tapOk'] + 0.45, 1.0)
mus = mus * gd[None, :] + mot[None, :] * (np.sqrt(np.mean(mus ** 2)) / 0.03) * 0.35   # the motif rides with the bed
gm = np.ones(N)
for l in T['lines']:
    a_, b_ = l['start'], l['end']
    k = np.clip(np.minimum((t - (a_ - RAMP)) / RAMP, ((b_ + RAMP) - t) / RAMP), 0, 1); gm = np.minimum(gm, 1 - k * (1 - 0.32))
bgL, bgR = bg + mus[0] * gm, bg + mus[1] * gm
end = np.clip((DUR - t) / 0.6, 0, 1); bgL *= end; bgR *= end
bgL, bgR = np.tanh(bgL * 1.2) / 1.2, np.tanh(bgR * 1.2) / 1.2          # soft ceiling so a stack of hits can't clip
os.makedirs('out', exist_ok=True)
# mute test (video-craft 4.9): with the music off, the effects + room tone must leave no silent holes
w = int(0.25 * SR); holes = [round(i * 0.25, 2) for i in range(int(DUR / 0.25)) if np.sqrt(np.mean((bg + voice)[i * w:(i + 1) * w] ** 2)) < 10 ** (-50 / 20)]   # voice + effects, music muted
print('MUTE TEST holes (s):', holes)
def save(name, L, R=None):
    R = L if R is None else R; n = int(DUR * SR); x = np.stack([L[:n], R[:n]], axis=1).astype(np.float64)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f64le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'pcm_s24le', name], input=x.tobytes(), check=True)
save('out/voice.wav', voice); save('out/bg.wav', bgL, bgR); save('out/music.wav', mus[0] * gm * end, mus[1] * gm * end)
save('out/mix.wav', voice + bgL, voice + bgR)
os.makedirs('sound', exist_ok=True)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', 'out/mix.wav', '-c:a', 'flac', '-compression_level', '8', 'sound/mix.flac'], check=True)
print('wrote out/voice.wav out/bg.wav out/music.wav out/mix.wav', round(DUR, 2), 's; peak', round(float(max(np.max(np.abs(voice + bgL)), np.max(np.abs(voice + bgR)))), 3))
