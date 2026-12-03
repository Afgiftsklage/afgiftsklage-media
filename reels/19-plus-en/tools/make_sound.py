# make_sound.py : the whole soundtrack, synthesised in code from the same timeline as the picture.
#   out/voice.wav  the voice alone            (stem for pipeline3d/check-mix.py)
#   out/bg.wav     everything else, as ducked (stem)
#   out/mix.wav    voice + background
# Why code and not sound files: no licences to track (this repo is public), every cue moves with the timeline,
# and anyone can rebuild it. The house mix rule is applied here: while the voice speaks, beds drop to 7 % and
# hits to 15 %, with 0.2 s ramps; between lines everything plays at full level.
# Usage: python3 tools/make_sound.py    (needs numpy + scipy)
import json, subprocess, sys
import numpy as np
from scipy import signal
SR = 48000
T = json.load(open('remotion/src/timeline.json'))
DUR = T['duration']; CUE = T['cues']; SH = {s['id']: s for s in T['shots']}
N = int(DUR * SR) + SR // 2
rng = np.random.default_rng(19)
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

# ---- the cues ---------------------------------------------------------------------------------------------
S = lambda k: SH[k]['start']; E = lambda k: SH[k]['end']
def pop(f=880):                            # the "+1" badge popping on: a bright little bubble
    d = 0.16; return fade(sweep(d, f * 0.7, f * 1.6, 0.6) * dec(d, 0.05) * 0.7 + np.sin(2 * np.pi * f * 2 * tt(d)) * dec(d, 0.03) * 0.25)
def unpop(f=880):                          # ... and popping off: the same, falling
    d = 0.3; return fade(sweep(d, f * 1.5, f * 0.4, 0.8) * dec(d, 0.1) * 0.7)
def tap(): d = 0.05; return fade(bp(noise(d), 1500, 5000) * dec(d, 0.008) * 0.8)
def zipp(d=0.24): k = np.linspace(0, 1, int(d * SR)); return fade(sweep(d, 500, 1500, 1.2) * 0.25 * np.sin(np.pi * k) + bp(noise(d), 2000, 6000) * 0.25 * np.sin(np.pi * k), 0.01, 0.02)
def ok(): return bell(((1318.5, 0.5), (1760, 0.45), (2637, 0.12)), 0.6, 0.18)
def arrive(d=2.6):                         # a metro gliding in: the whine winds DOWN, rumble fades in and settles
    t = tt(d); k = t / d; f = 300 - 200 * k ** 0.7; ph = 2 * np.pi * np.cumsum(f) / SR
    whine = (np.sin(ph) + 0.5 * np.sin(2 * ph)) * 0.3; rumble = lp(noise(d), 220) * 1.1
    return fade((whine + rumble) * np.minimum(1, k / 0.35) * (1 - k) ** 0.6, 0.1, 0.2)
# hook: the slip hits the desk on frame 0 with a boom; the phone slides in
put(hits, boom(46, 1.0, 0.3), 0.0, 0.85); put(hits, slap(0.95, 1.2), 0.0, 0.8)
put(hits, swish(0.26, 900, 3600), CUE['phoneIn'] - 0.05, 0.45); put(hits, tick(1200), CUE['phoneIn'] + 0.3, 0.5)
bedput(drone(E('missing') + 0.2, (49.0, 73.42, 98.0)), 0.0, E('missing'), 0.55, 0.05, 0.3)
for k in ('ghost', 'ghost2'): put(hits, blip(520, 0.09), CUE[k], 0.35)
put(hits, rewind(0.36), CUE['rewind'], 0.8)
# the platform: room tone of a big hall, footsteps hopping in
bedput(air(E('today') - S('platform') + 0.2, 600), S('platform'), E('today'), 0.55)
for i, k in enumerate(np.arange(CUE['walk'] + 0.12, CUE['walk'] + 1.4, 0.14)): put(hits, step(), k, 0.25 + 0.1 * (i % 2))
# yesterday: taps, the sheet, the +1 pops on, swipe, the check-in chime
bedput(air(E('yesterday') - S('yesterday') + 0.2, 900), S('yesterday'), E('yesterday'), 0.3)
put(hits, tap(), CUE['tapIcon'], 0.5); put(hits, swish(0.22, 1200, 3000), CUE['sheetUp'], 0.3)
put(hits, tap(), CUE['tapPlus'], 0.5); put(hits, swish(0.2, 3000, 1200), CUE['sheetDown'], 0.25)
put(hits, pop(880), CUE['badgeOn'], 0.7)
put(hits, zipp(0.26), CUE['swipeY'], 0.45); put(hits, ok(), CUE['swipeY'] + 0.27, 0.45)
# today: just the swipe; the train arrives behind
put(hits, zipp(0.4), CUE['swipeT'], 0.45); put(hits, ok(), CUE['swipeT'] + 0.42, 0.45)
put(beds, arrive(2.4), S('today') + 0.05, 0.9)
# reset: the check-out swipe, then the badge pops OFF on "nulstilles", and a low tone under the empty spot
bedput(air(E('reset') - S('reset') + 0.2, 900), S('reset'), E('reset'), 0.3)
put(hits, zipp(0.4), CUE['outSwipe'], 0.4); put(hits, bell(((987.8, 0.5), (1318.5, 0.3)), 0.5, 0.15), CUE['outSwipe'] + 0.42, 0.35)
put(hits, unpop(900), CUE['badgeOff'], 0.8); put(hits, boom(58, 0.6, 0.18), CUE['badgeOff'] + 0.1, 0.45)
bedput(drone(E('reset') - CUE['badgeOff'] + 0.2), CUE['badgeOff'] + 0.1, E('reset'), 0.7, 0.4, 0.1)
# the inspection: the ride, the inspector's arrival, the scanner, her slip
bedput(ride(E('fine') - S('kontrol') + 0.2), S('kontrol'), E('fine'), 0.75, 0.04, 0.2)
put(hits, boom(62, 0.5, 0.14), CUE['inspector'], 0.7); put(hits, boom(52, 0.7, 0.2), CUE['inspector'] + 0.3, 0.8)
put(hits, blip(1800, 0.08), CUE['scanBeep'], 0.4); put(hits, blip(1800, 0.08), CUE['scanBeep'] + 0.12, 0.4)
put(hits, blip(420, 0.16), CUE['one'] + 0.15, 0.45)
put(hits, slap(1.0, 1.4), CUE['fine'], 0.9); put(hits, boom(44, 1.1, 0.34), CUE['fine'], 0.9)
# the complaint: paper, then the log, two marker strokes
bedput(air(E('complaint') - S('complaint') + 0.2, 900), S('complaint'), E('complaint'), 0.25)
put(hits, swish(0.26, 600, 2600), CUE['letter'] - 0.2, 0.5); put(hits, swish(0.26, 900, 3600), CUE['log'] - 0.25, 0.5)
put(hits, squeak(0.22), CUE['mark1'], 0.4); put(hits, squeak(0.22), CUE['mark2'], 0.4)
# the board: the missing +1 is circled
bedput(drone(E('board') - S('board') + 0.2, (49.0, 73.42)), S('board'), E('board'), 0.6, 0.3, 0.2)
put(hits, squeak(0.34), CUE['circle'] - 0.1, 0.45)
# the verdict: five tokens, then one heavy stamp
bedput(drone(E('verdict') - S('verdict') + 0.2, (49.0, 73.42)), S('verdict'), E('verdict'), 0.7, 0.2, 0.3)
for i in range(5): put(hits, tick(1300 - i * 90), CUE['vote'] + i * 0.12, 0.55)
put(hits, boom(42, 1.2, 0.36), CUE['stamp'], 1.0); put(hits, slap(0.8, 1.6), CUE['stamp'], 0.9)
# the tip: tap, +1 on (brighter), swipe, chime
bedput(air(DUR - S('tip') + 0.2, 700), S('tip'), DUR, 0.4)
put(hits, tap(), CUE['tapTip'], 0.5); put(hits, pop(1046.5), CUE['badgeTip'], 0.75)
put(hits, zipp(0.32), CUE['swipeTip'], 0.45); put(hits, ok(), CUE['swipeTip'] + 0.34, 0.45)
# send: the warm pad, the +1 above her, the doors, two pairs of hops
bedput(pad(DUR - S('send') + 0.1), S('send'), DUR, 1.0, 0.4, 0.5)
put(hits, pop(1174.7), CUE['sendIn'], 0.5); put(hits, hiss(0.5), S('send') - 0.15, 0.35)
for k in np.arange(CUE['sendIn'] + 0.6, CUE['sendIn'] + 1.8, 0.13): put(hits, step(), k, 0.26)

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
bg = beds * db(-21) * gb + hits * db(-9) * gh
end = np.clip((DUR - t) / 0.35, 0, 1); bg *= end
bg = np.tanh(bg * 1.2) / 1.2          # soft ceiling so a stack of hits can't clip
mix = voice + bg
import os; os.makedirs('out', exist_ok=True)
def save(name, x):
    x = x[:int(DUR * SR)]
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f64le', '-ar', str(SR), '-ac', '1', '-i', '-', '-ac', '2', '-c:a', 'pcm_s24le', name], input=x.tobytes(), check=True)
save('out/voice.wav', voice); save('out/bg.wav', bg); save('out/mix.wav', mix)
print('wrote out/voice.wav out/bg.wav out/mix.wav', round(DUR, 2), 's; peak', round(float(np.max(np.abs(mix))), 3))
