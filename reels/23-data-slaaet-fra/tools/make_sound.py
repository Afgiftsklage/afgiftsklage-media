# make_sound.py : the whole soundtrack, built on the same timeline as the picture.
#   out/voice.wav  the voice alone            (stem for pipeline3d/check-mix.py)
#   out/bg.wav     everything else, as ducked (stem)
#   out/mix.wav    voice + background
# The effects that should sound real (metro doors, the train leaving, the station and the car, the stamp, the check-in
# chime) are ElevenLabs sound effects in sfx/ (not in the repo: see README, "Sound"). If a file is missing, a
# synthesised stand-in is used, so the Reel can still be rebuilt. Small things (taps, steps, blips, booms) are made in code.
# The house mix rule is applied here: while the voice speaks, beds drop to 7 % and hits to 15 %, with 0.2 s ramps;
# between lines everything plays at full level.
# THE moment ('out') is told by what you do NOT hear: the ride drops away and no notification sound comes.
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
DOORS = smp('metro_doors', peak=0.6, standin=lambda: np.concatenate([hiss(0.6), thunk()]))
LEAVE = smp('metro_leave', peak=0.6, standin=lambda: train_leave(3.3))
STATION = smp('metro_station', peak=0.5, standin=lambda: air(10, 600)); INSIDE = smp('metro_inside', peak=0.5, standin=lambda: ride(10))
def pitched(x, k):                                # the same sound a hair higher (k > 1) or lower: no two uses identical
    return np.interp(np.arange(0, len(x) - 1, k), np.arange(len(x)), x)
# THE PHONE'S SIGNATURE (video-craft skill, Mads 11 Dec 2026): the case object is his phone, and its one soft sound is
# the check-in chime. It comes back each time the check-in is there (app in, swipe, the fix on the platform), a little
# different in pitch and level each time, and its absence is THE moment ('out': no ping).
def sig(t, k=1.0, g=0.45): put(hits, pitched(CHIME, k), t, g)
def stamp(t, g=1.0, low=52): put(hits, STAMP, t - 0.2, g); put(hits, boom(low, 0.6, 0.16), t, 0.55 * g)
def steps(a, b, n, g=0.3):
    for i in range(n): put(hits, step(), a + (b - a) * (i + 1) / n, g)
def station(a, b, g=0.9): bedput(loop(STATION, b - a + 0.1), a, b, g, 0.15, 0.2)
def inside(a, b, g=1.2): bedput(loop(INSIDE, b - a + 0.1), a, b, g, 0.15, 0.2)
def tap(t, g=0.35): put(hits, tick(1900), t, g); put(hits, thunk(), t, g * 0.4)
def off_blip(t, g=0.3): put(hits, bell(((880, 0.5), (1760, 0.12)), 0.16, 0.05), t, g); put(hits, bell(((587, 0.5), (1174, 0.12)), 0.2, 0.06), t + 0.08, g)
def on_blip(t, g=0.3): put(hits, bell(((587, 0.5), (1174, 0.12)), 0.16, 0.05), t, g); put(hits, bell(((880, 0.5), (1760, 0.12)), 0.22, 0.07), t + 0.08, g)

# ---- the cues ---------------------------------------------------------------------------------------------
S = lambda k: SH[k]['start']; E = lambda k: SH[k]['end']
# hook (22 Dec 2026: on the platform, new line 1): station air low under his phone, the battery's low tone on
# "Lavt batteri", Mobildata goes off on its word, and the weight of 750 kr. lands on its word (the music dips just before)
station(0.0, E('para'), 0.55)
bedput(drone(E('para') + 0.2, (55.0, 82.41)), 0.0, E('para'), 0.5, 0.03, 0.3)
put(hits, bell(((587, 0.5), (440, 0.4)), 0.35, 0.1), CUE['battLow'], 0.22)   # a softer, lower cousin of the batt shot's tone
tap(CUE['dataOff0']); off_blip(CUE['dataOff0'] + 0.03, 0.35)
put(hits, boom(46, 1.0, 0.3), CUE['stake'], 0.8)
# para: the green check-in, then the rewind
sig(CUE['appIn'], 1.0, 0.45)
put(hits, rewind(0.38), CUE['rewind'], 0.8)
# the platform: station air, they walk up
station(S('crew'), E('popup'))
steps(CUE['walk'], CUE['walk'] + 1.3, 6, 0.35)
put(hits, bell(((659, 0.5), (523, 0.4)), 0.35, 0.1), CUE['battPulse'], 0.3); put(hits, bell(((523, 0.5), (392, 0.4)), 0.4, 0.12), CUE['battPulse'] + 0.18, 0.3)
put(hits, swish(0.22, 900, 2800), CUE['swipeDone'] - 0.4, 0.2); sig(CUE['swipeDone'], 0.985, 0.55)
tap(CUE['dataOff']); off_blip(CUE['dataOff'] + 0.03); tap(CUE['gpsOff']); off_blip(CUE['gpsOff'] + 0.03)
put(hits, swish(0.2, 1200, 3400), CUE['popup'], 0.25); put(hits, blip(1300, 0.04), CUE['popup'] + 0.1, 0.12)
put(hits, squeak(0.3), CUE['better'], 0.15)
# the train leaves; on the map the app's line stops
station(S('lost'), E('lost'), 0.8)
put(hits, DOORS, CUE['doors'] - 0.2, 0.7)
put(hits, LEAVE[:int(3.0 * SR)], CUE['go'] - 0.05, 0.8)
put(hits, bell(((392, 0.5), (370, 0.4)), 0.5, 0.15), CUE['trackStop'], 0.35)
# THE moment: inside the car the ride falls away to almost nothing. Green turns into nothing. No ping.
inside(S('out') - 0.3, CUE['quiet'] + 0.2, 1.2)
bedput(lp(loop(INSIDE, E('out') - CUE['quiet'] + 0.2), 400), CUE['quiet'], E('out'), 0.35, 0.4, 0.2)
bedput(drone(E('out') - CUE['quiet'] + 0.2, (49.0, 73.42)), CUE['quiet'], E('out'), 0.6, 0.6, 0.2)
# the check: the ride is back, the inspector steps in, the slip
inside(S('check'), E('check'), 1.2)
steps(CUE['inspector'], CUE['inspector'] + 0.9, 4, 0.35)
put(hits, swish(0.2, 1500, 3500), CUE['show'], 0.2)
put(hits, slap(0.9, 1.4), CUE['slip'], 0.85); put(hits, boom(46, 0.9, 0.28), CUE['slip'], 0.7)
# the desk: complaint, terms, stamp
bedput(drone(E('lose') - S('klage') + 0.2, (49.0, 73.42)), S('klage'), E('lose'), 0.75, 0.2, 0.3)
put(hits, swish(0.3, 700, 2600), CUE['letter'] - 0.1, 0.35); put(hits, slap(1.1, 0.6), CUE['letter'] + 0.3, 0.4)
put(hits, swish(0.3, 700, 2600), S('terms') - 0.05, 0.35)
put(hits, squeak(0.35), CUE['mark'], 0.3); put(hits, squeak(0.35), CUE['mark'] + 0.3, 0.3)
stamp(CUE['stamp'], 1.1, 42)
# the fix: on the platform, both stay on; they board, the train leaves
station(S('tip'), DUR, 0.85); bedput(pad(DUR - S('tip') + 0.1), S('tip'), DUR, 0.9, 0.5, 0.5)
sig(CUE['tipOk'], 1.015, 0.4)   # the fix: the check-in holds, and its chime is back
steps(CUE['board'], CUE['board'] + 1.1, 6, 0.35)
put(hits, DOORS, CUE['go2'] - 0.55, 0.6)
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
