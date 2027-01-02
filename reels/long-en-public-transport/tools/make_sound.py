# make_sound.py : the whole soundtrack, synthesised in code from the same timeline as the picture.
#   out/voice.wav  the voice alone            (stem for pipeline3d/check-mix.py)
#   out/bg.wav     everything else, as ducked (stem)
#   out/mix.wav    voice + background
# This film has no hand-placed cue list: every sound hangs on a shot cut, a chapter start or a spoken word in
# timeline.json, so the sound follows any re-edit of the voice.
# Why code and not sound files: no licences to track (this repo is public), every cue moves with the timeline,
# and anyone can rebuild it. The house mix rule is applied here: while the voice speaks, beds drop to 7 % and
# hits to 15 %, with 0.2 s ramps; between lines everything plays at full level.
# Usage: python3 tools/make_sound.py    (needs numpy + scipy)
import json, subprocess, sys
import numpy as np
from scipy import signal
SR = 48000
T = json.load(open('remotion/src/timeline.json'))
DUR = T['duration']; SHOTS = T['shots']; SH = {s['id']: s for s in SHOTS}
N = int(DUR * SR) + SR // 2
rng = np.random.default_rng(18)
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
    i = int(max(0, t) * SR); j = min(len(bus), i + len(x))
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
import re
RIDE = {'r4_batt', 'r4_crack', 'in_car', 'in_slip'}                      # inside the metro car
DAY = {'i_board', 'r1_stop', 'r1_open', 'r1_buy', 'r1_checkin', 'st_3sec', 'st_wait', 'r2_spin', 'r2_slow', 'r3_plan',
       'r6_own', 'r6_five', 'r6_kids', 'in_off', 'wk_card', 'su_plat', 'su_end'}   # outdoors
def kind(s): return 'ride' if s['id'] in RIDE else 'day' if s['id'] in DAY else 'dark'
# beds: one per run of shots with the same kind of room
i = 0
while i < len(SHOTS):
    j = i
    while j + 1 < len(SHOTS) and kind(SHOTS[j + 1]) == kind(SHOTS[i]): j += 1
    a, b, k = SHOTS[i]['start'], SHOTS[j]['end'], kind(SHOTS[i])
    # J cut on the room (video-craft): the next place's room tone arrives 0.5 s before its picture and the old one
    # hands over through a 0.8 s crossfade, so the cut itself needs no sound
    if i: a -= 0.5
    if j + 1 < len(SHOTS): b += 0.3
    d = b - a + 0.2
    if k == 'day': bedput(air(d), a, b, 0.5, 0.8, 0.8)
    elif k == 'ride': bedput(ride(d), a, b, 0.7, 0.8, 0.8)
    else: bedput(drone(d, (49.0, 73.42, 98.0)), a, b, 0.3, 0.8, 0.8); bedput(air(d, 900), a, b, 0.18, 0.8, 0.8)   # low, the music carries the dark shots
    i = j + 1
# cuts (video-craft, 11 Dec: never a whoosh on every cut, no bass hits): a plain cut is silent, the room tone carries
# it; a chapter start gets only the soft two-note bell
chap = {round(c['start'], 2) for c in T['chapters']}
for n, s in enumerate(SHOTS):
    if n == 0: continue
    if round(s['start'], 2) in chap:
        put(hits, bell(((784.0, 0.5), (1174.7, 0.4), (1568.0, 0.15)), 0.9, 0.28), s['start'] + 0.05, 0.32)
# spoken words: a weight under every amount and count, a tick on each rule reference
num = re.compile(r'^[0-9][0-9,]*')
drops = []   # where the music falls away so a big number lands in silence (council, cut 3)
for l in T['lines']:
    if l['shown'].startswith('Section'):
        put(hits, tick(1500), l['start'] - 0.05, 0.5); continue
    ws = l['words']
    for q, w in enumerate(ws):
        m = num.match(w['w'])
        if not m or m.group() in ('2025', '2026', '2027') or (q and ws[q - 1]['w'].lower() in ('zone', 'under')): continue      # zone numbers, ages and years are not amounts
        v = int(m.group().replace(',', ''))
        if v in (750, 1000, 1100, 3000, 299): drops.append(w['s'])     # the stake: subtract (bed, room and music dip), no hit
        # other numbers get nothing: a sound under every number was a hit on every line (video-craft: no bass drops)
def sig(t, k=0):    # THE PHONE'S SIGNATURE (video-craft: the case object has one soft sound, varied a little each time):
    # a short near-sine two-note chime, played every time the app confirms (checked in, ticket received)
    f = 1318.5 * (1.0, 0.985, 1.012, 0.995)[k % 4]
    put(hits, bell(((f, 0.5), (f * 1.335, 0.32), (f * 2, 0.06)), 0.6, 0.17), t, (0.36, 0.32, 0.34, 0.3)[k % 4])
def W(sec, i, word):
    l = [x for x in T['lines'] if x['section'] == sec][i]
    return next(w['s'] for w in l['words'] if w['w'].lower().strip('.,:?') == word.lower())
# a few moments of their own
put(hits, hiss(0.5), SH['i_board']['start'] + 0.6, 0.35)                                   # doors
sig(W('r1', 6, 'finished'), 0)                                                          # checked in
for k in range(3): put(hits, blip(660, 0.06), W('stat', 3, 'check-in') + k * 0.33, 0.25)   # three seconds
put(hits, thunk(), W('stat', 4, 'stood'), 0.55)
sig(W('r2', 2, 'received'), 1)                                                          # ticket received
put(hits, squeak(0.26), W('r2', 6, 'forward'), 0.4)
put(beds, train_leave(3.3), W('r6', 2, 'got') + 2.4, 0.9)
put(hits, thunk(), W('r6', 6, 'stand'), 0.6); put(hits, thunk(), W('r5', 6, 'stood'), 0.55)
for sec_i, word in ((1, 'One'), (2, 'Two'), (4, 'Three'), (6, 'Four')):
    put(hits, bell(((1046.5 + 130 * sec_i, 0.6),), 0.35, 0.1), W('steps', sec_i, word), 0.4)
put(hits, bell(((311, 0.5), (466, 0.35), (622, 0.2)), 0.9, 0.3), W('odds', 7, 'realistic'), 0.3)
# the summary: the one warm moment, five rising notes, the doors
a = SH['su_plat']['start']; bedput(pad(DUR - a + 0.1), a, DUR, 1.0, 0.6, 0.6)
for k, f in enumerate((1046.5, 1174.7, 1318.5, 1568.0, 1760.0)):
    put(hits, bell(((f, 0.6), (f * 4, 0.08)), 0.35, 0.09), a + 0.5 + k * 0.13, 0.3)      # the five ticks on the card
put(beds, train_leave(3.3), W('cold', 1, 'got') + 2.1, 0.9)
put(hits, bell(((698.5, 0.5), (1046.5, 0.35), (1396.9, 0.2)), 1.2, 0.4), SH['su_end']['start'] + 0.1, 0.3)

# ---- a little room on the hits (short reverb) ------------------------------------------------------------
ir = lp(noise(0.7), 4500) * dec(0.7, 0.16); ir[:int(0.012 * SR)] = 0; ir /= np.sqrt(np.sum(ir ** 2))
hits = hits + signal.fftconvolve(hits, ir)[:N] * 0.16

# ---- house mix: the voice in front ------------------------------------------------------------------------
voice_raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', 'vo/vo.wav', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
v = np.frombuffer(voice_raw, np.float32).astype(np.float64); voice = np.zeros(N); voice[:min(N, len(v))] = v[:N]
voice *= db(-3.0) / np.max(np.abs(voice))
BED_UNDER, HIT_UNDER, RAMP = 0.28, 0.24, 0.2   # this film talks almost without a break, so the under-voice level is what you hear
t = np.arange(N) / SR; gb = np.ones(N); gh = np.ones(N)
EDGE = json.load(open('vo/edges.json'))      # tools/soft_edges.py: some lines sound up to 0.18 s before the time in vo.json, so the music makes room earlier
for l in T['lines']:
    a, b = l['start'] - max(0, EDGE.get(str(l['n']), {}).get('start', 0)), l['end'] + max(0, EDGE.get(str(l['n']), {}).get('end', 0))
    k = np.clip(np.minimum((t - (a - RAMP)) / RAMP, ((b + RAMP) - t) / RAMP), 0, 1)   # 0 outside, 1 while speaking
    gb = np.minimum(gb, 1 - k * (1 - BED_UNDER)); gh = np.minimum(gh, 1 - k * (1 - HIT_UNDER))
dip = np.ones(N)      # the stake moments: bed, room tone and music fall away together for a breath (subtract for the hit)
for d in drops: dip = dip * (1 - 0.85 * np.clip(np.minimum((t - (d - 0.3)) / 0.15, ((d + 1.4) - t) / 0.5), 0, 1))
bg = beds * db(-21) * gb * dip + hits * db(-9) * gh
# background music (Mads, 2 Dec 2026): an instrumental bed made with ElevenLabs Music (Creator plan). The file stays out of
# this public repo: /mnt/project-files/youtube-long/music/bed-en-v1.mp3, or set MUSIC=path. It is looped with a 4 s
# crossfade, sits about 19 dB under the voice and comes up 6 dB in the pauses between chapters.
import os
MUSIC = os.environ.get('MUSIC', '/mnt/project-files/youtube-long/music/bed-en-v1.mp3')
if os.path.exists(MUSIC):
    m = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', MUSIC, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32).astype(np.float64)
    m /= np.sqrt(np.mean(m ** 2)); X = 4 * SR; mus = np.zeros(N + len(m)); pos = 0
    while pos < N:
        e = np.ones(len(m)); e[:X] = np.linspace(0, 1, X) ** 0.5 if pos else 1; e[-X:] = np.linspace(1, 0, X) ** 0.5
        mus[pos:pos + len(m)] += m * e; pos += len(m) - X
    mus = mus[:N]
    gm = db(-43) + (db(-37) - db(-43)) * (gb - BED_UNDER) / (1 - BED_UNDER)      # follows the same ducking curve as the beds
    for d in drops: gm = gm * (1 - np.clip(np.minimum((t - (d - 0.3)) / 0.15, ((d + 1.4) - t) / 0.5), 0, 1))
    print('music drops out at', [round(d, 1) for d in drops])
    bg += mus * gm * np.clip(t / 1.5, 0, 1) * np.clip((DUR - t) / 2.5, 0, 1)
else: print('NO MUSIC FILE at', MUSIC, '- mixing without music')
end = np.clip((DUR - t) / 0.35, 0, 1); bg *= end
bg = np.tanh(bg * 1.2) / 1.2          # soft ceiling so a stack of hits can't clip
mix = voice + bg
import os; os.makedirs('out', exist_ok=True)
def save(name, x):
    x = x[:int(DUR * SR)]
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f64le', '-ar', str(SR), '-ac', '1', '-i', '-', '-ac', '2', '-c:a', 'pcm_s24le', name], input=x.tobytes(), check=True)
save('out/voice.wav', voice); save('out/bg.wav', bg); save('out/mix.wav', mix)
print('wrote out/voice.wav out/bg.wav out/mix.wav', round(DUR, 2), 's; peak', round(float(np.max(np.abs(mix))), 3))
