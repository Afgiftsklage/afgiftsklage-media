# make_sound.py : the whole soundtrack, built on the same timeline as the picture.
#   out/voice.wav  the voice alone            (stem for pipeline3d/check-mix.py)
#   out/bg.wav     everything else, as ducked (stem)
#   out/mix.wav    voice + background
# Every sound is synthesised here (no sound files, nothing to credit).
# The house mix rule is applied here: while the voice speaks, beds drop to 7 % and hits to 15 %, with 0.2 s ramps;
# between lines everything plays at full level.
# Usage: python3 tools/make_sound.py    (needs numpy + scipy)
import json, os, subprocess, sys
import numpy as np
from scipy import signal
SR = 48000
T = json.load(open('remotion/src/timeline.json'))
DUR = T['duration']; CUE = T['cues']; SH = {s['id']: s for s in T['shots']}
N = int(DUR * SR) + SR // 2
rng = np.random.default_rng(27)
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

# ---- Reel 27 uses synthesised sounds only (no files, nothing to credit) ------------------------------------
def stamp(t, g=1.0, low=52): put(hits, slap(0.8, 1.6), t, g); put(hits, boom(low, 0.6, 0.16), t, 0.55 * g)
def steps(a, b, n, g=0.3):
    for i in range(n): put(hits, step(), a + (b - a) * (i + 1) / n, g)
def chime(t, g=0.5, freqs=((1318.5, 0.5), (1760, 0.45), (2637, 0.12))): put(hits, bell(freqs, 0.7, 0.2), t, g)
def buzz(t, g=0.5, d=0.32):                 # the scanner says no: a low square buzz, twice
    for o in (0, d * 0.55):
        x = blip(220, d * 0.42) + blip(330, d * 0.42) * 0.5; put(hits, lp(x, 2500), t + o, g)
def flap(t, g=0.35, n=6):                    # the departures board flips to AFLYST
    for i in range(n): put(hits, tick(900 + 120 * i), t - 0.03 * (n - i), g * (0.6 + 0.4 * i / n))
def hall_air(d): return air(d, 600) * 0.8 + bp(noise(d), 500, 2400) * 0.05
def platform(a, b, g=0.9): bedput(air(b - a + 0.2, 380), a, b, g, 0.15, 0.2)
def inside(a, b, g=1.2): bedput(ride(b - a + 0.2), a, b, g, 0.15, 0.2)

S = lambda k: SH[k]['start']; E = lambda k: SH[k]['end']
# hook: on the platform. The question, the "ja" (a soft green chime), then the slip slams onto the desk
platform(0.0, E('hookB'), 1.0)
chime(CUE['ja0'], 0.4, ((1046.5, 0.5), (1568, 0.35)))
bedput(drone(E('fine') - S('fine') + 0.3, (55.0, 82.41)), S('fine'), E('fine'), 0.8, 0.05, 0.25)
put(hits, slap(0.9, 1.5), CUE['slam'], 0.9); put(hits, boom(46, 1.0, 0.3), CUE['slam'], 0.7)
put(hits, rewind(0.38), CUE['rewind'], 0.8)
# the airport hall: the board, then AFLYST
bedput(hall_air(E('hall') - S('hall') + 0.3), S('hall'), E('hall'), 1.0, 0.2, 0.2)
flap(CUE['aflyst'], 0.4); put(hits, boom(50, 0.7, 0.2), CUE['aflyst'], 0.4)
# the ticket on the phone: DSB Orange, then the footer goes red on "kun"
bedput(drone(E('ticket') - S('ticket') + 0.3, (61.74, 92.5)), S('ticket'), E('ticket'), 0.6, 0.2, 0.2)
put(hits, swish(0.26, 900, 3400), S('ticket') + 0.02, 0.3)
put(hits, tick(1700), CUE['orange'], 0.35)
put(hits, blip(440, 0.06), CUE['kun'], 0.25)
# on the platform: the question, the yes, the boarding
platform(S('ask'), E('yes'), 0.9)
put(hits, tick(1400), CUE['askQ'], 0.25)
chime(CUE['ja1'], 0.45, ((1046.5, 0.5), (1568, 0.35)))
steps(CUE['board'] - 0.1, CUE['board'] + 0.7, 5, 0.35)
# inside: the same man checks the ticket. Scan, then the error buzz
inside(S('check'), E('two'), 1.2)
put(hits, blip(1800, 0.05), CUE['scan'], 0.3)
buzz(CUE['red'], 0.45)
# two fines: two slips
for k in ('slipA', 'slipB'): put(hits, slap(1.0, 1.1), CUE[k], 0.7)
# the complaint, the board, the vote and the stamp
bedput(drone(E('vote') - S('klage') + 0.2, (49.0, 73.42)), S('klage'), E('vote'), 0.7, 0.2, 0.3)
put(hits, swish(0.3, 800, 3000), CUE['letter'], 0.35)
put(hits, tick(1300), CUE['chipNaevn'], 0.25)
for i in range(3): put(hits, thunk(), CUE['three'] + i * 0.08, 0.35)
for i in range(2): put(hits, tick(2000), CUE['twoV'] + i * 0.08, 0.3)
stamp(CUE['stand'], 0.4, 42)   # it lands under "I tabte": kept low so the voice stays in front
# the tip: show the ticket when you ask. Then the doors close and the train leaves without them
platform(S('tip'), DUR, 0.9); bedput(pad(DUR - S('tip') + 0.1), S('tip'), DUR, 0.8, 0.5, 0.5)
put(hits, swish(0.22, 1200, 3600), CUE['show'], 0.25)
put(hits, np.concatenate([hiss(0.6), thunk()]), CUE['doors'] - 0.6, 0.55)
put(hits, train_leave(3.0), CUE['go'] - 0.05, 0.6)

# ---- a little room on the hits (short reverb) ------------------------------------------------------------
ir = lp(noise(0.7), 4500) * dec(0.7, 0.16); ir[:int(0.012 * SR)] = 0; ir /= np.sqrt(np.sum(ir ** 2))
hits = hits + signal.fftconvolve(hits, ir)[:N] * 0.16

# ---- music: a calm bed under the whole Reel (house rule, Mads 10 Dec 2026: always calm music that fits) ----
# Synthesised here: soft electric-piano chords + a slow pad + a few high notes. A minor, 72 bpm, Am-F-C-G.
def keys(f, d, vel=1.0):                   # one soft e-piano note: sine + a little 2nd/3rd harmonic, slow decay
    t = tt(d); env = (1 - np.exp(-t / 0.01)) * np.exp(-t / 1.1)
    x = np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t / 0.35) + 0.08 * np.sin(2 * np.pi * 3 * f * t) * np.exp(-t / 0.2)
    return fade(x * env * vel, 0.003, 0.3)
def score(d):
    out = np.zeros(int(d * SR) + SR * 4); beat = 60 / 72; bar = 4 * beat
    prog = [(110.0, (220.0, 261.63, 329.63)), (87.31, (174.61, 220.0, 261.63)), (130.81, (196.0, 261.63, 329.63)), (98.0, (196.0, 246.94, 293.66))]
    tops = [659.25, 523.25, 587.33, 493.88]
    i = 0; t0 = 0.0
    while t0 < d:
        root, ch = prog[i % 4]
        put(out, keys(root, bar * 1.6, 0.55), t0)                        # bass note, held
        for j, f in enumerate(ch): put(out, keys(f, bar * 1.4, 0.32), t0 + j * 0.06)   # a gently rolled chord
        put(out, keys(ch[1], bar, 0.18), t0 + 2 * beat)                   # a soft repeat on beat 3
        if i % 2 == 1: put(out, keys(tops[i % 4], bar, 0.14), t0 + 3 * beat)   # a high note every other bar
        tp = tt(bar); pad = sum(np.sin(2 * np.pi * f * 0.5 * tp + k) for k, f in enumerate(ch)) * 0.12
        put(out, lp(pad, 900) * np.sin(np.pi * np.linspace(0, 1, len(tp))) ** 0.8, t0)
        i += 1; t0 += bar
    return lp(out[:int(d * SR)], 5000)
music = np.zeros(N); m = score(DUR + 0.5); music[:len(m)] = m[:N]
music *= 1 / (np.max(np.abs(music)) + 1e-9)
music[:int(0.6 * SR)] *= np.linspace(0, 1, int(0.6 * SR))

# ---- house mix: the voice in front ------------------------------------------------------------------------
voice_raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', 'vo/vo.wav', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
v = np.frombuffer(voice_raw, np.float32).astype(np.float64); voice = np.zeros(N); voice[:min(N, len(v))] = v[:N]
voice *= db(-3.0) / np.max(np.abs(voice))
BED_UNDER, HIT_UNDER, MUS_UNDER, RAMP = 0.07, 0.15, 0.32, 0.2   # music ducks less (0.32): at 0.07 it pumps in short gaps
t = np.arange(N) / SR; gb = np.ones(N); gh = np.ones(N); gm = np.ones(N)
for l in T['lines']:
    a, b = l['start'], l['end']
    k = np.clip(np.minimum((t - (a - RAMP)) / RAMP, ((b + RAMP) - t) / RAMP), 0, 1)   # 0 outside, 1 while speaking
    gb = np.minimum(gb, 1 - k * (1 - BED_UNDER)); gh = np.minimum(gh, 1 - k * (1 - HIT_UNDER)); gm = np.minimum(gm, 1 - k * (1 - MUS_UNDER))
bg = beds * db(-21) * gb + hits * db(-6.5) * gh + music * db(-18) * gm
end = np.clip((DUR - t) / 0.35, 0, 1); bg *= end
bg = np.tanh(bg * 1.2) / 1.2          # soft ceiling so a stack of hits can't clip
mix = voice + bg
os.makedirs('out', exist_ok=True)
def save(name, x):
    x = x[:int(DUR * SR)]
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f64le', '-ar', str(SR), '-ac', '1', '-i', '-', '-ac', '2', '-c:a', 'pcm_s24le', name], input=x.tobytes(), check=True)
save('out/voice.wav', voice); save('out/bg.wav', bg); save('out/mix.wav', mix)
print('wrote out/voice.wav out/bg.wav out/mix.wav', round(DUR, 2), 's; peak', round(float(np.max(np.abs(mix))), 3))
