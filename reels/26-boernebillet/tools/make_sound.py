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
def sig(k=1.0, d=0.34):                   # the ticket's own soft sound (video-craft 4.8): a short dry paper rustle,
    t = tt(d); x = bp(noise(d), 1700 * k, 6200 * k, 2)        # two small bursts like thin paper bending; k shifts it a little each time
    env = np.exp(-((t - 0.05) / 0.035) ** 2) + 0.6 * np.exp(-((t - 0.17) / 0.05) ** 2)
    return fade(x * env * 0.6, 0.004, 0.06)
def note(f, d, tau=0.55):                  # a soft felt-piano-like tone for the motif
    t = tt(d); x = np.sin(2 * np.pi * f * t) + 0.22 * np.sin(4 * np.pi * f * t) + 0.06 * np.sin(6 * np.pi * f * t)
    return fade(lp(x * np.exp(-t / tau) * np.minimum(1, t / 0.008), 3200), 0.002, 0.08)
def motif(freqs, step=0.3, last=1.4):      # the one motif (video-craft 5.1-5.4): six notes, re-coloured, never a new cue
    out = np.zeros(int((step * (len(freqs) - 1) + last) * SR))
    for i, f in enumerate(freqs):
        x = note(f, last if i == len(freqs) - 1 else step * 1.8, 0.9 if i == len(freqs) - 1 else 0.45)
        a = int(i * step * SR); out[a:a + len(x)] += x[:len(out) - a]
    return out * 0.16
M_PLAIN = (440.0, 587.33, 523.25, 440.0, 349.23, 392.0)      # D minor, open on G: the question (hook, the ticket comes up)
M_WARM = (523.25, 698.46, 659.26, 523.25, 440.0, 349.23)     # the same shape in F major, home on F: the answer (BARN -> VOKSEN)
def coin(): d = 0.25; t = tt(d); return fade(sum(np.sin(2 * np.pi * f * t) * a for f, a in ((3150, 0.5), (4720, 0.3), (6200, 0.2))) * np.exp(-t / 0.05) + bp(noise(d), 4000, 9000) * dec(d, 0.01) * 0.4)
# hook (22 Dec 2026): the check in the second bus, a flash-forward. The bus is heard from frame one; the ticket comes
# up (its rustle); on "1.000" it turns red (a small blip, and the room dips for a moment: no boom); the slip in her
# hand; rewind
inside(0.0, E('hook'), 1.2)
put(hits, sig(1.0), CUE['hShow'] + 0.05, 0.4)
put(hits, blip(620, 0.12), CUE['hAmount'], 0.25); put(hits, sig(0.9), CUE['hAmount'] + 0.15, 0.3)
put(hits, rewind(0.38), CUE['rewind'], 0.8)
# the stop: you board the first bus
street(S('board') - 0.4, E('board'))          # J: the street is heard just before we see it
steps(CUE['hopOn'] - 0.3, CUE['hopOn'] + 0.45, 3, 0.4)
# the cab: coins on the tray, the printer, the ticket taken
inside(S('driver') - 0.4, E('ticket'), 1.0)
for i in range(3): put(hits, coin(), CUE['coins'] + i * 0.12, 0.45)
put(hits, printer(0.7), CUE['print'], 0.6)
put(hits, sig(1.06), CUE['pocket'], 0.38)
# the second bus (Blender cut: we see it from inside): its middle door opens, you step up and in, it closes;
# the first bus leaves outside, far off
inside(S('change') - 0.4, E('adult'), 1.2)
put(hits, smp('doors_open', peak=0.5, standin=lambda: hiss(0.5)), S('change') - 0.15, 0.5)
steps(CUE['off1'], CUE['off1'] + 0.84, 2, 0.4)
put(hits, DOORS, CUE['on2'] + 0.15 - 0.65, 0.45)
put(hits, LEAVE[:int(2.2 * SR)], CUE['go1'] - 0.05, 0.3)
# the clock runs 27 minutes; the inspector comes down the aisle from the front
ratchet(CUE['clock'], CUE['clockDone'], 27, 1300, 2000, 0.2)
steps(CUE['insp'] - 0.75, CUE['insp'] + 0.75, 5, 0.4)
# the ticket held up: "1 BARN" turns red; the slip
put(hits, sig(1.03), CUE['show'] - 0.3, 0.36)
put(hits, blip(620, 0.12), CUE['red'], 0.25)      # no boom: the dip is the hit (review 22 Dec, B9)
put(hits, printer(0.4), CUE['slip'] - 0.4, 0.45); put(hits, slap(1.1, 0.8), CUE['slip'] + 0.25, 0.5)
# 25 days: one tick a tile, lower once past the 14-day line
bedput(drone(E('gone') - S('late') + 0.2, (49.0, 73.42)), S('late'), E('gone'), 0.7, 0.2, 0.3)   # the desk, both shots
for i in range(25):
    at = CUE['days'] + (i / 25) * (CUE['days25'] - CUE['days'])
    put(hits, bell(((1320 if i < 14 else 660, 0.5), (2640 if i < 14 else 990, 0.15)), 0.16, 0.04), at, 0.18)
put(hits, boom(44, 0.8, 0.25), CUE['days25'], 0.3)      # softer (review 22 Dec, B9)
# still the desk (Blender cut): the driver's little figure fades and sinks; a bus pulls away, far off
put(hits, LEAVE, CUE['drive'] - 0.05, 0.4)
# the board: a low room, two soft notes for the two, three hard ones for the three, the stamp
bedput(drone(E('vote') - S('naevn') + 0.2, (46.25, 69.3)), S('naevn'), E('vote'), 0.75, 0.3, 0.3)
put(hits, swish(0.4, 500, 1800), CUE['panel'], 0.3)
for i in range(2): put(hits, bell(((784, 0.5), (1175, 0.25)), 0.5, 0.15), CUE['two'] + i * 0.12, 0.4)
for i in range(3): put(hits, thunk(), CUE['three'] + i * 0.12, 0.35)      # thunks only; the stamp keeps the one boom (review 22 Dec, B9)
stamp(CUE['stamp'], 1.1, 42)
# the fix: at the cab again; the ticket comes up to your eye; BARN -> VOKSEN; then the bus leaves
inside(S('tip') - 0.4, E('tip'), 1.0); street(S('send') - 0.4, DUR, 0.9)
bedput(pad(DUR - S('tip') + 0.1), S('tip'), DUR, 0.9, 0.5, 0.5)
put(hits, sig(0.95), CUE['read'] - 0.05, 0.4)
put(hits, CHIME, CUE['swap'], 0.55)
put(hits, DOORS, S('send') + 0.26 - 0.65, 0.55)
put(hits, LEAVE, CUE['go2'] - 0.05, 0.75)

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
gd = dip(CUE['hAmount']) * dip(CUE['red']) * dip(CUE['stamp'], 0.35)
gdh = np.where((t > CUE['red'] - 0.4) & (t < CUE['red'] - 0.02), 0.2, 1.0)          # hits too, except the hit itself
bg = beds * db(-21) * gb * gd + hits * db(-6.5) * gh * np.minimum(1, gdh + (gd > 0.99))

# ---- a calm music bed (Mads 10 Dec 2026: every video has calm music; no music is worse) -------------------------------
# The code-made score from Cutroom (pipeline3d/cutroom/music.py): soft pads and a little bass on a tempo map that passes
# through every change of place and the stamp. Under the voice it drops to 32 % (Cutroom's house mix), between lines full.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'pipeline3d', 'cutroom'))
import sfx as _sfx, music as _music
_sfx.seed(26)
cuts = [S(k) for k in ('board', 'driver', 'change', 'late', 'naevn', 'tip', 'send')]
beats, _rep = _music.tempo_map(cuts + [CUE['stamp']], DUR, 0.55)
SEC = [dict(zip(('from', 'to', 'kind', 'chords', 'v'), x)) for x in (
    (0.0, S('board'), 'sparse', ['Dm'], 0.7),
    (S('board'), S('late'), 'sparse', ['Dm', 'Bb', 'F', 'C'], 0.75),
    (S('late'), S('naevn'), 'break', ['Bb', 'Dm'], 0.65),
    (S('naevn'), CUE['stamp'], 'sparse', ['Dm', 'Bb', 'Gm', 'Dm'], 0.7),
    (CUE['stamp'], S('tip'), 'sparse', ['Dm'], 0.55),
    (S('tip'), DUR, 'resolve', ['F', 'C', 'Bb', 'F'], 0.75))]
mus = _music.score(beats, SEC, DUR)[:, :N]
if mus.shape[1] < N: mus = np.pad(mus, ((0, 0), (0, N - mus.shape[1])))
mus *= db(-10) / max(1e-9, np.sqrt(np.mean(mus ** 2)) / 0.1)           # level by RMS, calm
i0, i1 = int((CUE['stamp'] - 0.35) * SR), int(CUE['stamp'] * SR); mus[:, i0:i1] = 0  # a breath of nothing before the stamp
mot = np.zeros(N); put(mot, motif(M_PLAIN), CUE['hShow'] + 0.1, 1.0); put(mot, motif(M_WARM, 0.32, 1.8), CUE['swap'], 1.0)
mus = mus * (dip(CUE['hAmount']) * dip(CUE['red']))[None, :] + mot[None, :] * (np.sqrt(np.mean(mus ** 2)) / 0.03) * 0.35   # the motif rides with the bed
gm = np.ones(N)
for l in T['lines']:
    a_, b_ = l['start'], l['end']
    k = np.clip(np.minimum((t - (a_ - RAMP)) / RAMP, ((b_ + RAMP) - t) / RAMP), 0, 1); gm = np.minimum(gm, 1 - k * (1 - 0.32))
# the last chord falls on "seksten", where the voice is at its softest: it stood level with the word (sound check 29 Dec 2026)
_e = T['lines'][-1]['end']; gm *= 1 - 0.68 * np.clip(np.minimum((t - (_e - 0.5)) / 0.08, (_e + 0.12 - t) / 0.12), 0, 1)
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
open('out/voice-segments.ts', 'w').write('export const VOICE: [number, number][] = ' + json.dumps([[round(l['start'], 3), round(l['end'], 3)] for l in T['lines']]) + ';\n')
print('wrote out/voice.wav out/bg.wav out/music.wav out/mix.wav', round(DUR, 2), 's; peak', round(float(max(np.max(np.abs(voice + bgL)), np.max(np.abs(voice + bgR)))), 3))
