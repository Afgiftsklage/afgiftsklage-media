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
rng = np.random.default_rng(24)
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
DOORO = smp('doors_open', peak=0.6, standin=lambda: hiss(0.8))
LEAVE = smp('bus_leave', 0.1, peak=0.6, standin=lambda: train_leave(3.3))
STREET = smp('street', peak=0.5, standin=lambda: air(10)); INSIDE = smp('bus_inside', peak=0.5, standin=lambda: ride(10))
# made for this Reel (ElevenLabs sound effects, 3 Dec 2026)
WHINE = smp('dog', 1.0, 2.35, peak=0.5, standin=lambda: bp(noise(1.2), 700, 1600) * 0.3)                          # two soft whines
YIP = smp('dog', 2.9, 3.2, peak=0.5, standin=lambda: blip(1100, 0.08))                                           # one small yip
SHUTTER = smp('shutter', 0.0, 0.6, peak=0.7, standin=lambda: np.concatenate([np.zeros(int(0.155 * SR)), tick(2400)]))  # the click is 0.155 s in
PRINT = smp('printer', 0.0, 2.75, peak=0.5, standin=lambda: printer(0.9))
ZIP = smp('bagout', 0.82, 1.4, peak=0.5, standin=lambda: swish(0.4, 1500, 5000))
HOP = smp('bagout', 2.7, 3.5, peak=0.5, standin=lambda: thunk())
def stamp(t, g=1.0, low=52): put(hits, STAMP, t - 0.2, g)     # no boom under it (video-craft 11 Dec: no hits or bass drops)
def slip_sig(t, pitch=1.0, g=0.6): put(hits, slap(pitch, 0.7), t, g)   # the slip's one soft signature sound, a little different each time
DIPS = []                                                       # the stake: bed, rooms and music dip for a moment (subtract, no riser)
def dip(t, pre=0.35, post=0.45): DIPS.append((t - pre, t + post))
def steps(a, b, n, g=0.3):
    for i in range(n): put(hits, step(), a + (b - a) * (i + 1) / n, g)
def street(a, b, g=0.9): bedput(loop(STREET, b - a + 0.1), a, b, g, 0.15, 0.2)
def inside(a, b, g=1.3): bedput(loop(INSIDE, b - a + 0.1), a, b, g, 0.15, 0.2)

# ---- the cues ---------------------------------------------------------------------------------------------
S = lambda k: SH[k]['start']; E = lambda k: SH[k]['end']
# hook (new opening, 22 Dec 2026): the bus at the check, replayed (blender/shots.py hook_time: story time = hook time
# + HOFF until the dog sits on his lap). Inside the bus, the inspector's steps, the whine, the zip, the hop; on "500 kr."
# everything dips for a moment (the stake: subtract, no riser); then the rewind to the stop
HOFF = CUE['lift'] - CUE['hookLift']
inside(0.0, E('hook') + 0.05, 1.2)
steps(max(0.0, CUE['inspIn'] + 0.75 - HOFF - 0.6), max(0.3, CUE['inspIn'] + 1.35 - HOFF), 2, 0.35)
put(hits, WHINE, max(0.0, CUE['wriggle'] - 0.05 - HOFF), 0.6)
put(hits, ZIP, CUE['flap'] - 0.05 - HOFF, 0.55)
put(hits, HOP, CUE['land'] - 0.15 - HOFF, 0.55); put(hits, thunk(), CUE['land'] - HOFF, 0.22)
dip(CUE['hookAmount'], 0.3, 0.5)
put(hits, rewind(0.38), CUE['rewind'], 0.8)
# you board the bus with the dog in its bag; the doors close
street(S('board'), E('board') + 0.1)
steps(CUE['hopOn'] - 0.3, CUE['hopOn'] + 0.5, 3, 0.4)
put(hits, DOORS, CUE['doors1'] - 0.65, 0.7)
# inside: the bus drives, brakes for Ishøj St., the middle doors open, the inspector steps in, the doors close, on again
inside(S('free'), CUE['stopped'] + 0.2, 1.3)
bedput(loop(INSIDE, 1.5) * 0.5, CUE['stopped'], CUE['doors2c'] + 0.3, 0.6, 0.2, 0.2)      # standing: the engine idles
street(CUE['doors2'], CUE['doors2c'] + 0.3, 0.6)                                          # the street comes in through the open door
inside(CUE['doors2c'] + 0.1, E('slip'), 1.2)
put(hits, tick(1800), CUE['ruleChip'], 0.3)
put(hits, hiss(0.7), CUE['brake'] + 0.3, 0.35); put(hits, thunk(), CUE['stopped'], 0.3)
put(hits, DOORO, CUE['doors2'] - 0.05, 0.6)
steps(CUE['inspIn'], CUE['inspIn'] + 0.75, 3, 0.4)
put(hits, DOORS, CUE['doors2c'] - 0.65, 0.6)
# the dog gets restless; the flap opens; up it comes and onto your lap
put(hits, WHINE, CUE['wriggle'] - 0.05, 0.75)
put(hits, ZIP, CUE['flap'] - 0.05, 0.6)
put(hits, HOP, CUE['land'] - 0.15, 0.6); put(hits, thunk(), CUE['land'], 0.25)
# the scanner comes up; click and flash; the picture holds
put(hits, blip(1400, 0.05), CUE['raise'] + 0.35, 0.2)
put(hits, SHUTTER, CUE['flash'] - 0.155, 1.0); put(hits, swish(0.5, 5000, 1500), CUE['flash'], 0.25)
bedput(drone(E('freeze') - CUE['flash'] + 0.2, (49.0, 73.42)), CUE['flash'], E('freeze'), 0.6, 0.3, 0.3)
put(hits, bell(((880, 0.5), (1320, 0.2)), 0.4, 0.1), CUE['ring1'], 0.35)
put(hits, bell(((622.3, 0.5), (933.4, 0.2)), 0.4, 0.1), CUE['ring2'], 0.35)
# the machine prints the slip; it lands; 500 kr.
put(hits, PRINT[:int((CUE['slipLand'] - CUE['print'] + 0.15) * SR)], CUE['print'], 0.6)
slip_sig(CUE['slipLand'], 1.05, 0.55)
stamp(CUE['amount'], 0.9, 50); dip(CUE['amount'])
# the complaint, the board's answer, the route bar, "Du tabte"
bedput(drone(E('lost') - S('complain') + 0.2, (55.0, 82.41)), S('complain'), E('lost'), 0.7, 0.3, 0.3)
put(hits, swish(0.3, 900, 3200), CUE['letter'] - 0.1, 0.35)     # the letter slides in (the slap is the slip's sound only)
put(hits, tick(1500), CUE['claim'], 0.3)
put(hits, swish(0.26, 800, 3000), S('rule'), 0.3); put(hits, tick(1700), CUE['boardChip'], 0.3)
put(hits, swish(0.6, 700, 2600), CUE['route'], 0.3)
for i, f in enumerate((880, 1046.5, 1318.5)): put(hits, bell(((f, 0.5), (f * 2, 0.1)), 0.25, 0.06), CUE['route'] + 0.2 + i * 0.35, 0.25)
put(hits, bell(((587.3, 0.5), (880, 0.25)), 0.5, 0.15), CUE['checkpt'], 0.35)
stamp(CUE['stand'], 1.1, 42); dip(CUE['stand'], 0.4, 0.6)
# the tip: another stop, you step off with the dog still in its bag; the bus leaves
street(S('tip'), DUR, 0.9); bedput(pad(DUR - S('tip') + 0.1), S('tip'), DUR, 0.8, 0.5, 0.5)
put(hits, DOORO, CUE['doors3'] - 0.05, 0.6)
steps(CUE['hopOff'] - 0.35, CUE['hopOff'] + 0.45, 3, 0.4)
put(hits, DOORS, CUE['doors3c'] - 0.65, 0.6)
put(hits, LEAVE, CUE['go3'] - 0.05, 0.75)
put(hits, CHIME, CUE['endCard'], 0.4)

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
gd = np.ones(N)
for a, b in DIPS:                                   # down to 25 % over 0.12 s, back up over the rest
    k = np.clip((t - a) / 0.12, 0, 1) * np.clip((b - t) / max(0.12, (b - a) * 0.6), 0, 1)
    gd = np.minimum(gd, 1 - 0.75 * k)
bg = beds * db(-21) * gb * gd + hits * db(-6.5) * gh
# ---- the calm music bed (Mads 10 Dec 2026: every video has calm music; "no music is worse") ---------------
# made by Cutroom: python3 pipeline3d/cutroom/cutroom.py pipeline3d/cutroom/jobs/reel-24-music.json sound
# -> out/cutroom-music/music-raw.wav (not ducked). Under the voice it drops to 32 % (house rule since 9 Dec 2026).
MUSIC = 'out/cutroom-music/music-raw.wav'
if not os.path.exists(MUSIC): sys.exit('no music bed: run the Cutroom job first (see the comment above)')
mraw = subprocess.run(['ffmpeg', '-v', 'error', '-i', MUSIC, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
mus = np.frombuffer(mraw, np.float32).astype(np.float64).reshape(-1, 2).T; M = np.zeros((2, N)); M[:, :min(N, mus.shape[1])] = mus[:, :N]
gm = np.ones(N)
for l in T['lines']:
    a, b = l['start'], l['end']
    k = np.clip(np.minimum((t - (a - RAMP)) / RAMP, ((b + RAMP) - t) / RAMP), 0, 1)
    gm = np.minimum(gm, 1 - k * (1 - 0.32))
gm = gm * gd
end = np.clip((DUR - t) / 0.35, 0, 1)
bgL = (bg + M[0] * gm) * end; bgR = (bg + M[1] * gm) * end
bgL = np.tanh(bgL * 1.2) / 1.2; bgR = np.tanh(bgR * 1.2) / 1.2      # soft ceiling so a stack of hits can't clip
os.makedirs('out', exist_ok=True)
def save(name, L, R=None):
    R = L if R is None else R; n = int(DUR * SR)
    x = np.stack([L[:n], R[:n]], axis=1).astype(np.float64)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f64le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'pcm_s24le', name], input=x.tobytes(), check=True)
save('out/voice.wav', voice); save('out/bg.wav', bgL, bgR); save('out/mix.wav', voice + bgL, voice + bgR)
mix = voice + np.maximum(np.abs(bgL), np.abs(bgR))
print('wrote out/voice.wav out/bg.wav out/mix.wav', round(DUR, 2), 's; peak', round(float(np.max(np.abs(mix))), 3))
