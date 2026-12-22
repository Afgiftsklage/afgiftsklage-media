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

# ---- the cues ---------------------------------------------------------------------------------------------
S = lambda k: SH[k]['start']; E = lambda k: SH[k]['end']
# open (22 Dec 2026): the whistle on the platform under line 1, then a boom under "850 kr." and the card tick
put(hits, whistle(0.62), CUE['openWhistle'], 0.8); put(hits, whistle(0.32), CUE['openWhistle'] + 0.78, 0.6)
put(hits, boom(44, 1.0, 0.32), CUE['amount'], 0.8)
put(hits, tick(1400), CUE['amount'] + 0.12, 0.5)
bedput(drone(E('note') + 0.3, (49.0, 73.42, 98.0)), 0.0, E('note') + 0.1, 0.5, 0.05, 0.25)
# thought: the bubble pops in, "Ja?" a small hopeful note
put(hits, tick(1900), CUE['bubble'], 0.4); put(hits, swish(0.22, 1200, 3600), CUE['bubble'] - 0.05, 0.3)
put(hits, bell(((1318.5, 0.5), (1975.5, 0.25)), 0.5, 0.15), CUE['ja'], 0.35)
# note: the handheld, a dry blip; then the rewind
put(hits, swish(0.26, 700, 3000), CUE['noteIn'] - 0.15, 0.45); put(hits, blip(880, 0.06), CUE['noteIn'] + 0.1, 0.35)
put(hits, rewind(0.36), CUE['rewind'], 0.8)
# the platform: outdoor air from board to hopon
bedput(outdoors(E('hopon') - S('board') + 0.3), S('board'), E('hopon'), 0.55, 0.15, 0.1)
for i in range(3): put(hits, step(), CUE['walk'] + i * 0.3, 0.3)
put(hits, step(), CUE['stepIn'], 0.4); put(hits, thunk(), CUE['stepIn'] + 0.05, 0.15)
put(hits, boom(70, 0.4, 0.1), CUE['startle'], 0.45)                       # the "!" moment
put(hits, swish(0.2, 1500, 4200), CUE['cardUp'], 0.3)
put(hits, step(), CUE['hopOut'], 0.45); put(hits, thunk(), CUE['hopOut'] + 0.08, 0.3)
for i in range(3): put(hits, swish(0.16, 1800, 4200), CUE['wave'] + i * 0.28, 0.25)   # the card waving
put(hits, whistle(0.62), CUE['whistle'], 0.9); put(hits, whistle(0.32), CUE['whistle'] + 0.78, 0.7)
put(hits, shout(0.8), CUE['shout'], 0.5)
for i in range(3): put(hits, blip(1900, 0.07), CUE['doorsClose'] - 0.55 + i * 0.13, 0.25)   # door chime
put(hits, hiss(0.5), CUE['doorsClose'] - 0.3, 0.35); put(hits, thunk(), CUE['doorsClose'] + 0.22, 0.45)
for i, k in enumerate(np.arange(CUE['run'], CUE['jump'] - 0.05, 0.13)): put(hits, step(), k, 0.3 + 0.1 * rng.random())
put(hits, thunk(), CUE['jump'] + 0.18, 0.55); put(hits, step(), CUE['jump'] + 0.2, 0.4)
put(hits, hiss(0.45), CUE['closeLast'] - 0.25, 0.3)
# scan: the handheld says no
put(hits, buzz(), CUE['scanBeep'], 0.55); put(hits, thunk(), CUE['closeLast'] + 0.15, 0.3)
bedput(drone(E('scan') - S('scan') + 0.3, (49.0, 73.42)), S('scan'), E('scan') + 0.1, 0.6, 0.05, 0.1)
# complaint: a quiet room, the letter slides in
bedput(air(E('complaint') - S('complaint') + 0.2, 900), S('complaint'), E('complaint'), 0.3)
put(hits, swish(0.3, 600, 2600), CUE['letter'] - 0.1, 0.5)
# split: the platform again, both versions
bedput(outdoors(E('split') - S('split') + 0.2), S('split'), E('split'), 0.45, 0.1, 0.1)
put(hits, swish(0.3, 900, 4000), S('split'), 0.35); put(hits, step(), CUE['noteDoor'], 0.3); put(hits, step(), CUE['goIn'], 0.35)
# clock: the minutes tick past, 37 to 44
bedput(drone(E('scale') - S('clock') + 0.3, (55.0, 82.41)), S('clock'), E('scale'), 0.6, 0.2, 0.3)
for i in range(8): put(hits, tick(2200 - i * 40), CUE['sweep'] + i * 0.13, 0.35)
put(hits, bell(((987.8, 0.5), (1975.5, 0.2)), 0.6, 0.18), CUE['sweep'] + 1.0, 0.3)
# scale: two weights, then the tip
put(hits, thunk(), CUE['ord'] + 0.15, 0.6); put(hits, tick(900), CUE['ord'] + 0.15, 0.3)
put(hits, thunk(), CUE['notat'] + 0.15, 0.7); put(hits, tick(800), CUE['notat'] + 0.15, 0.3)
put(hits, squeak(0.3), CUE['tip'], 0.3); put(hits, boom(44, 1.0, 0.3), CUE['tip'] + 0.2, 0.9); put(hits, slap(0.8, 1.4), CUE['tip'] + 0.2, 0.5)
# next: the platform, the train leaves without her, she checks in
bedput(outdoors(DUR - S('next') + 0.2), S('next'), DUR, 0.5, 0.15, 0.3)
put(beds, train_leave(3.2), CUE['depart'], 1.0)
put(hits, bell(((1318.5, 0.5), (1760, 0.45), (2637, 0.12)), 0.7, 0.2), CUE['tapOk'], 0.45)
# send: the next train runs in and opens its doors; a warm pad
put(beds, train_arrive(E('send') - 1.0 - S('send') + 0.1), S('send'), 0.9)
put(hits, hiss(0.5), E('send') - 0.9, 0.35)
bedput(pad(DUR - S('send') + 0.1), S('send'), DUR, 0.9, 0.5, 0.5)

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
