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
rng = np.random.default_rng(16)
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
# hook: four slips, each a little lower and heavier; a boom under the amount on frame 0
put(hits, boom(46, 1.0, 0.3), 0.0, 0.8)
for i, k in enumerate(('slam1', 'slam2', 'slam3', 'slam4')): put(hits, slap(1.0 - i * 0.07, 1 + i * 0.15), CUE[k], 0.75 + i * 0.05)
bedput(drone(E('paid') + 0.3, (49.0, 73.42, 98.0)), 0.0, E('paid') + 0.2, 0.55, 0.05, 0.3)
for i in range(5): put(hits, tick(1300 + i * 170), CUE['paidTickets'] + i * 0.09, 0.6)
put(hits, thunk(), CUE['paidStamp'], 0.55); put(hits, bell(((1568, 0.5), (2093, 0.35), (3136, 0.12)), 0.8, 0.22), CUE['paidStamp'] + 0.02, 0.4)
put(hits, rewind(0.36), CUE['rewind'], 0.8)
# the station
bedput(air(E('tray') - S('station') + 0.2), S('station'), E('tray'), 0.5)
put(hits, blip(1050), CUE['press1'], 0.45); put(hits, blip(1250), CUE['press2'], 0.45)
put(hits, bell(((1318.5, 0.5), (1760, 0.45), (2637, 0.12)), 0.7, 0.2), CUE['paidDing'], 0.45)
drops = [CUE['drop1'], CUE['drop2'], CUE['drop3'], CUE['drop4'], CUE['drop5']]
put(hits, printer(CUE['drop1'] - CUE['print1']), CUE['print1'], 0.5); put(hits, tick(1700), drops[0], 0.7)
put(hits, swish(0.22, 1500, 4000), CUE['takeUp'], 0.35)
put(hits, hiss(0.5), CUE['doorsOpen'], 0.4)
# footsteps while the doors are open (from the cues, so they move with the timeline; same 16 steps as before)
for i, k in enumerate(np.arange(CUE['doorsOpen'] + 0.04, CUE['doorsClose'] - 0.07, 0.115)): put(hits, step(), k + (rng.random() - 0.5) * 0.03, 0.28 + 0.12 * rng.random())
# the moment: the machine's own beep with the blinking light, the doors, the train leaving, and four more tickets
for k in np.arange(CUE['blink'], CUE['drop5'] + 0.25, 1 / 3.1): put(hits, blip(660, 0.06), k, 0.2)
for i in range(3): put(hits, blip(1900, 0.07), CUE['doorChime'] + i * 0.13, 0.3)
put(hits, hiss(0.55), CUE['doorsClose'], 0.4); put(hits, thunk(), CUE['doorsClose'] + 0.52, 0.5)
put(beds, train_leave(3.3), CUE['depart'], 1.0)
bedput(drone(E('tray') - S('moment') + 0.2), S('moment'), E('tray'), 0.9, 0.6, 0.12)
for i in range(1, 5):
    put(hits, printer(0.34), drops[i] - 0.36, 0.55); put(hits, tick(1700 - i * 60), drops[i], 0.85); put(hits, thunk(), drops[i], 0.2)
# the inspection
bedput(ride(E('fines') - S('kontrol') + 0.2), S('kontrol'), E('fines'), 0.75, 0.04, 0.2)
put(hits, boom(62, 0.5, 0.14), CUE['inspector'], 0.7); put(hits, boom(52, 0.7, 0.2), CUE['inspector'] + 0.3, 0.8)
put(hits, squeak(0.26), CUE['mark'], 0.45)
for i, k in enumerate(('fine1', 'fine2', 'fine3', 'fine4')): put(hits, slap(1.05 - i * 0.08, 1.1 + i * 0.2), CUE[k], 0.85)
put(hits, boom(44, 1.1, 0.34), CUE['total'], 1.0); put(hits, bell(((311, 0.5), (466, 0.35), (622, 0.2)), 0.9, 0.3), CUE['total'], 0.3)
# the complaint
bedput(air(E('complaint') - S('complaint') + 0.2, 900), S('complaint'), E('complaint'), 0.25)
put(hits, swish(0.26, 600, 2600), CUE['letter'] - 0.2, 0.5); put(hits, swish(0.26, 900, 3600), CUE['bank'] - 0.25, 0.5); put(hits, squeak(0.24), CUE['bankMark'], 0.4)
# alone / holder
bedput(air(E('alone') - S('alone') + 0.2), S('alone'), E('alone'), 0.55); bedput(drone(E('holder') - S('alone') + 0.2), S('alone'), E('holder'), 0.7, 0.3, 0.3)
bedput(ride(E('holder') - S('holder') + 0.2), S('holder'), E('holder'), 0.6, 0.04, 0.15)
put(hits, bell(((1318.5, 0.5), (1975.5, 0.3)), 0.6, 0.18), CUE['ring'], 0.35)
# the verdict: one heavy stamp, then quiet
bedput(drone(E('verdict') - S('verdict') + 0.2, (49.0, 73.42)), S('verdict'), E('verdict'), 0.7, 0.2, 0.3)
st = boom(42, 1.2, 0.36) * 1.0; put(hits, st, CUE['stamp'], 1.0); put(hits, slap(0.8, 1.6), CUE['stamp'], 0.9)
# count: five rising notes, then a small chord
bedput(air(E('send') - S('count') + 0.2), S('count'), E('send'), 0.4)
for i, f in enumerate((1046.5, 1174.7, 1318.5, 1568.0, 1760.0)): put(hits, bell(((f, 0.6), (f * 4, 0.08)), 0.35, 0.09), CUE['count1'] + i * 0.2, 0.42)
for i, f in enumerate((1046.5, 1318.5, 1568.0, 2093.0)): put(hits, bell(((f, 0.5),), 0.6, 0.2), CUE['countOk'] + i * 0.035, 0.26)
put(hits, swish(0.3, 1200, 4200), CUE['countOk'], 0.3)
# send: the warm pad, happy hops, the doors
bedput(pad(DUR - S('send') + 0.1), S('send'), DUR, 1.0, 0.4, 0.5)
for i in range(5): put(hits, step(), CUE['sendIn'] + i * 0.09 + 0.4, 0.3)
for k in np.arange(CUE['sendIn'] + 1.75, DUR - 0.25, 0.12): put(hits, step(), k, 0.24)
put(hits, bell(((698.5, 0.5), (1046.5, 0.35), (1396.9, 0.2)), 1.2, 0.4), CUE['sendIn'] + 0.1, 0.3)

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
