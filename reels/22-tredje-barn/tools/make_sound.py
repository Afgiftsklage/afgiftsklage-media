# make_sound.py : the whole soundtrack, built on the same timeline as the picture.
#   out/voice.wav  the voice alone            (stem for pipeline3d/check-mix.py)
#   out/bg.wav     everything else, as ducked (stem)
#   out/mix.wav    voice + background
# The effects that should sound real (the bus, the doors, the stamp, the stopwatch, the check-in chime, street and bus
# ambience) are ElevenLabs sound effects in sfx/ (not in the repo: see README, "Sound"). If a file is missing, a
# synthesised stand-in is used, so the Reel can still be rebuilt. Small things (steps, ticks, booms) are made in code.
# The house mix rule is applied here: while the voice speaks, beds drop to 7 % and hits to 15 %, with 0.2 s ramps;
# between lines everything plays at full level. The 4-second count has no voice, so the stopwatch is heard in full.
# Pro-look rebuild (10 Dec 2026): the picture is now the Blender plate (blender/shots.py), cut on its camera timeline
# (PLACES below); the sound follows those cuts. MUSIC (Mads 10 Dec 2026: every video has a calm music bed, "no music is
# worse"): a quiet code-made score from pipeline3d/cutroom/music.py on a tempo map through every cut, ducked to 32 %
# under the voice (house rule), with a beat of nothing before the stamp. check-mix.py must still pass.
# VIDEO CRAFT pass (11 Dec 2026, Mads's skill video-craft): no booms or bass drops (the hook, the count, the stamp);
# the stake ("Ikke tre", cKid3) is a DIP: bed, room tone and music fall away for a moment instead of a hit; the slip
# has ONE soft signature sound (paper + a near-sine tone, slightly varied each time) wherever it comes back; room tone
# crosses each place change 0.6 s early (J); one 6-note motif, plain at the hook, broken at the check, warm and a whole
# step up under the end line.
# Usage: python3 tools/make_sound.py    (needs numpy + scipy; run from the Reel folder)
import json, subprocess, sys
import numpy as np
from scipy import signal
SR = 48000
T = json.load(open('remotion/src/timeline.json'))
DUR = T['duration']; CUE = T['cues']; SH = {s['id']: s for s in T['shots']}
N = int(DUR * SR) + SR // 2
rng = np.random.default_rng(22)
hits = np.zeros(N); beds = np.zeros(N)
# the plate's camera cuts (blender/shots.py SEGT): hook bench | stop | reader | bench | stop | bench | night | stop
CUTS = [CUE['rewind'] + 0.11, 7.095, 9.79, 12.97, 15.81, 26.03, 32.18]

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
STREET = smp('street', peak=0.5, standin=lambda: air(10)); INSIDE = smp('bus_inside', peak=0.5, standin=lambda: ride(10))
def slipsig(t, k=0, g=0.5):                   # the slip's one signature sound (video-craft 4.8): soft paper + near-sine
    var = [1.0, 1.03, 0.97, 1.02][k % 4]; d = 0.42; x = bp(noise(d), 1200, 5200) * dec(d, 0.05) * 0.5
    x += np.sin(2 * np.pi * 784 * var * tt(d)) * dec(d, 0.16) * 0.22 + np.sin(2 * np.pi * 1176 * var * tt(d)) * dec(d, 0.09) * 0.06
    put(hits, fade(x, 0.004, 0.08), t, g * [1.0, 0.9, 1.05, 0.85][k % 4])
def stamp(t, g=1.0, low=52): put(hits, STAMP, t - 0.2, g)    # no boom under it (video-craft: no bass drops)
def ratchet(a, b, n, f0=1500, f1=2300, g=0.3):    # the dial running: one tick per number
    for i in range(n): put(hits, tick(f0 + (f1 - f0) * i / max(1, n - 1)), a + (b - a) * i / max(1, n - 1), g)
def steps(a, b, n, g=0.3):
    for i in range(n): put(hits, step(), a + (b - a) * (i + 1) / n, g)
def street(a, b, g=0.9): bedput(loop(STREET, b - a + 0.1), a, b, g, 0.15, 0.2)
def inside(a, b, g=1.3): bedput(loop(INSIDE, b - a + 0.1), a, b, g, 0.15, 0.2)

# ---- the cues ---------------------------------------------------------------------------------------------
S = lambda k: SH[k]['start']; E = lambda k: SH[k]['end']
OPEN = smp('doors_open', peak=0.55, standin=lambda: hiss(0.7))
def buzz(d=0.32):                          # the wrong answer: a low, short buzzer
    t = tt(d); x = np.sign(np.sin(2 * np.pi * 110 * t)) * 0.5 + np.sin(2 * np.pi * 220 * t) * 0.3
    return fade(lp(x, 1400) * np.minimum(1, (d - t) / 0.06), 0.004, 0.03)
def kidsteps(a, b, n, g=0.25):             # lighter, quicker steps
    for i in range(n): put(hits, step() * 0.8, a + (b - a) * (i + 0.5) / n, g); put(hits, tick(2200), a + (b - a) * (i + 0.5) / n, g * 0.3)
# hook, inside the bus: the slip lands in your hand on "500"
inside(0.0, CUTS[0] - 0.02, 1.1)
slipsig(CUE['slipLand'], 0, 0.6)     # the slip in her hand from frame one: its signature, no boom
put(hits, bell(((659.3, 0.4), (987.8, 0.2)), 0.5, 0.16), CUE['barn'], 0.22)            # the camera finds the third child
put(hits, rewind(0.38), CUE['rewind'], 0.8)
# the stop: the bus rolls in, brakes, the doors open, the four of you step on
street(CUTS[0] - 0.1, CUTS[1] + 0.1)
x = LEAVE[::-1].copy(); x = fade(x[-int(2.6 * SR):], 0.4, 0.05); put(hits, x, CUE['busStop'] - 2.6, 0.55)   # the pull-away, backwards: arriving
put(hits, hiss(0.5), CUE['busStop'] - 0.05, 0.35)
put(hits, OPEN, CUE['doors1'] - 0.05, 0.6)
steps(CUE['hopOn'] - 0.2, CUE['hopOn'] + 0.55, 3, 0.4); kidsteps(CUE['hopOn'] + 0.25, CUE['hopOn'] + 0.9, 4, 0.22)   # she steps on, the children shuffle up to the door
# the card on the reader: one beep, one adult
inside(CUTS[1] - 0.6, CUTS[2], 1.2)     # J: the cabin is heard 0.6 s before we see it
put(hits, CHIME, CUE['cardTap'], 0.6); put(hits, tick(1800), CUE['cardTap'] - 0.02, 0.4)
kidsteps(CUE['oneAdult'] + 0.3, CUTS[2], 5, 0.24)   # the children step on after her check-in
# you sit down; three soft "gratis" pops (what you think)
inside(CUTS[2], CUTS[3], 1.0)
for i in range(4): put(hits, thunk() * 0.6, CUTS[2] + 0.15 + 0.12 * i, 0.35)   # they land on the seats (shots.py seated(settle_t))
for i in range(3): put(hits, bell(((1046.5 * 2 ** (i * 2 / 12), 0.4), (2093 * 2 ** (i * 2 / 12), 0.1)), 0.3, 0.08), CUE['gratis1'] + i * 0.12, 0.3)
# the same stop: the inspector steps on, the doors close. A beat of quiet first.
street(CUTS[3] - 0.6, CUTS[4], 0.7)
steps(CUE['ctrlIn'] - 1.4, CUE['ctrlIn'] + 0.5, 6, 0.42)
put(hits, DOORS, CUE['doors2'] - 0.6, 0.7)
# THE moment: the count. Three bright notes, then the buzzer on the third child
inside(CUTS[4] - 0.6, CUTS[5], 1.0)
bedput(drone(E('pay') - S('rule') + 0.2, (55.0, 82.41)), S('rule'), E('pay'), 0.55, 0.4, 0.3)
put(hits, bell(((880, 0.5), (1760, 0.2)), 0.35, 0.1), CUE['cAdult'], 0.45)
put(hits, bell(((1174.7, 0.5), (2349, 0.2)), 0.35, 0.1), CUE['cKid1'], 0.45)
put(hits, bell(((1318.5, 0.5), (2637, 0.2)), 0.35, 0.1), CUE['cKid2'], 0.45)
# the third child, the red tag: no buzzer, no boom; the weight is the DIP below (everything falls away under "Ikke tre")
# the slip: printed, and handed to you
put(hits, printer(0.42), CUE['print'], 0.5); slipsig(CUE['print'] + 0.45, 1, 0.45); slipsig(CUE['slipToYou'] + 0.1, 2, 0.5)
# you hold up the card: too late
put(hits, swish(0.22, 1200, 3600), CUE['cardUp'], 0.3); put(hits, buzz(0.22), CUE['no'] + 0.05, 0.22)
# that evening, the empty bench: your complaint, then the stamp on the red tag
bedput(drone(E('lose') - S('klage') + 0.2, (49.0, 73.42)), S('klage'), E('lose'), 0.7, 0.2, 0.3)
slipsig(CUTS[5] + 0.25, 3, 0.35); put(hits, swish(0.35, 700, 2600), CUE['letter'], 0.45); put(hits, slap(1.0, 0.7), CUE['letter'] + 0.42, 0.55)
stamp(CUE['stamp'], 0.55, 42)   # lands on "taber", under the voice: at 1.1 it came within 9 dB of her (check-mix)
# the fix: the same stop. You press the reader's two-person button (a soft tick), check in (one beep), all four on board, the bus leaves
street(CUTS[6] - 0.6, DUR, 0.9); bedput(pad(DUR - CUTS[6] + 0.1), CUTS[6], DUR, 0.6, 0.5, 0.5)
put(hits, tick(1900), CUE['addKid'], 0.35); put(hits, CHIME, CUE['okScreen'], 0.6); put(hits, bell(((698.5, 0.5), (1046.5, 0.35), (1396.9, 0.2)), 1.0, 0.35), CUE['okScreen'] + 0.05, 0.3)
steps(CUE['hopOn2'] - 0.1, CUE['hopOn2'] + 0.6, 3, 0.4); kidsteps(CUE['hopOn2'] + 0.15, CUE['hopOn2'] + 1.0, 7, 0.3)
put(hits, DOORS, CUE['doors3'] - 0.6, 0.6)
put(hits, LEAVE, CUE['go'] - 0.05, 0.75)

# ---- a little room on the hits (short reverb) ------------------------------------------------------------
ir = lp(noise(0.7), 4500) * dec(0.7, 0.16); ir[:int(0.012 * SR)] = 0; ir /= np.sqrt(np.sum(ir ** 2))
hits = hits + signal.fftconvolve(hits, ir)[:N] * 0.16

# ---- the calm music bed (cutroom's code-made score on a tempo map through the cuts) ------------------------
sys.path.insert(0, os.path.join('..', '..', 'pipeline3d', 'cutroom'))
import music as MU
beats, rep = MU.tempo_map(CUTS + [CUE['cKid3'], CUE['stamp'], CUE['okScreen']], DUR, target=0.62, lo=0.52, hi=0.76)
SECS = [dict(**{'from': 0.0, 'to': CUTS[0], 'kind': 'break', 'chords': ['Dm'], 'v': 0.6}),
        dict(**{'from': CUTS[0], 'to': CUTS[3], 'kind': 'sparse', 'chords': ['F', 'C', 'Dm', 'Bb'], 'v': 0.6}),
        dict(**{'from': CUTS[3], 'to': CUTS[5], 'kind': 'break', 'chords': ['Dm', 'Bb', 'Gm', 'Dm'], 'v': 0.65}),
        dict(**{'from': CUTS[5], 'to': CUE['stamp'] - 0.4, 'kind': 'break', 'chords': ['Dm', 'Bb'], 'v': 0.55}),
        dict(**{'from': CUE['stamp'], 'to': CUTS[6], 'kind': 'break', 'chords': ['Dm'], 'v': 0.5}),
        dict(**{'from': CUTS[6], 'to': DUR, 'kind': 'sparse', 'chords': ['F', 'C', 'Bb', 'F'], 'v': 0.7})]
sc = MU.score(beats, SECS, DUR); mus = (sc[0] + sc[1])[:N] * 0.5
mus = np.pad(mus, (0, max(0, N - len(mus))))[:N]
mus *= db(-16) / max(1e-9, np.sqrt(np.mean(mus ** 2)) / 0.1)       # level by RMS, like cutroom (gain_db)

# ---- one motif (video-craft 5.1-5.4): 6 notes, plain at the hook, broken at the check, warm + a step up at the end
def mnote(f, d=0.9, v=0.5):
    t = tt(d); x = (np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * 2 * f * t)) * np.exp(-t / 0.45)
    return fade(lp(x, 2400) * v, 0.01, 0.15)
MOTIF = [0, 3, 7, 5, 3, 2]                      # D F A G F E (minor contour); semitones from the root
def motif(t0, root, step=0.36, notes=range(6), major=False, v=0.5):
    for i in notes:
        n = MOTIF[i] + (1 if major and MOTIF[i] == 3 else 0)       # minor 3rd -> major 3rd when it resolves
        put(motf, mnote(root * 2 ** (n / 12), v=v), t0 + i * step)
motf = np.zeros(N)
motif(0.15, 293.66)                                              # the hook: plain, with the slip
motif(CUE['print'] + 0.3, 293.66, 0.5, notes=(0, 1, 2), v=0.4)   # the slip printed: broken off after three notes
motif(CUTS[6] + 3.2, 329.63, 0.4, major=True, v=0.45)            # the end line: a whole step up, major, resolved
mus = mus + lp(motf, 3000) * db(-12) * (np.sqrt(np.mean(mus ** 2)) / max(1e-9, np.sqrt(np.mean(motf[motf != 0] ** 2))) if np.any(motf) else 0)
# ---- the stake: a dip, not a riser (video-craft 4.7) ----------------------------------------------------------
t_ = np.arange(N) / SR; DIP = np.ones(N); a0 = next(l['start'] for l in T['lines'] if l['key'] == 'rule2') - 0.05            # just before "Ikke tre" and the tag turning red (cKid3); follows the voice (17 Dec splice moved it)
DIP -= 0.9 * np.clip(np.minimum((t_ - a0) / 0.08, (a0 + 1.05 - t_) / 0.4), 0, 1)
beds *= DIP; mus *= DIP; hits *= np.maximum(DIP, 0.35)

# ---- house mix: the voice in front ------------------------------------------------------------------------
voice_raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', 'vo/vo.wav', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
v = np.frombuffer(voice_raw, np.float32).astype(np.float64); voice = np.zeros(N); voice[:min(N, len(v))] = v[:N]
voice *= db(-3.0) / np.max(np.abs(voice))
BED_UNDER, HIT_UNDER, MUS_UNDER, RAMP = 0.07, 0.15, 0.32, 0.2
t = np.arange(N) / SR; gb = np.ones(N); gh = np.ones(N); gm = np.ones(N)
for l in T['lines']:
    a, b = l['start'], l['end']
    k = np.clip(np.minimum((t - (a - RAMP)) / RAMP, ((b + RAMP) - t) / RAMP), 0, 1)   # 0 outside, 1 while speaking
    gb = np.minimum(gb, 1 - k * (1 - BED_UNDER)); gh = np.minimum(gh, 1 - k * (1 - HIT_UNDER)); gm = np.minimum(gm, 1 - k * (1 - MUS_UNDER))
bg = beds * db(-21) * gb + hits * db(-6.5) * gh + mus * gm
end = np.clip((DUR - t) / 0.35, 0, 1); bg *= end
bg = np.tanh(bg * 1.2) / 1.2          # soft ceiling so a stack of hits can't clip
mix = voice + bg
os.makedirs('out', exist_ok=True)
def save(name, x):
    x = x[:int(DUR * SR)]
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f64le', '-ar', str(SR), '-ac', '1', '-i', '-', '-ac', '2', '-c:a', 'pcm_s24le', name], input=x.tobytes(), check=True)
save('out/voice.wav', voice); save('out/bg.wav', bg); save('out/mix.wav', mix)
print('wrote out/voice.wav out/bg.wav out/mix.wav', round(DUR, 2), 's; peak', round(float(np.max(np.abs(mix))), 3))
