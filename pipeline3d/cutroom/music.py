# pipeline3d/cutroom/music.py : music that follows the picture.
#
# Two ways in:
#   1. a real track (a licensed file):  its beats are found (onset envelope + autocorrelation, numpy only), then the
#      track is shifted (and stretched by at most 3 %, so it doesn't sound wrong) to put as many beats as possible on
#      the cuts and the big hits. What can't land on a beat gets an accent from sfx.py on the exact frame.
#   2. the placeholder score: made in code on a TEMPO MAP. The map is a click track that passes exactly through every
#      anchor (cuts and big hits), with the beat as close to the target tempo as the gaps allow. So every cut is on a
#      beat by construction, which is how film music is written to a locked picture.
# The score is built from "sections" in the edit file: each says what plays (hook, groove, break, tension, sparse,
# stop, resolve) from one time to the next. It is a stand-in until Mads picks a music source.
import subprocess
import numpy as np
from sfx import SR, tt, noise, lp, hp, bp, dec, fade, sweep, put

# ---------------- the tempo map ----------------
def tempo_map(anchors, end, target=0.5, lo=0.4, hi=0.64):
    """beat times that hit every anchor exactly; between two anchors the beats are evenly spaced, as close to `target`
    seconds as possible within [lo, hi]. Returns (beats, report)."""
    a = sorted(set([0.0] + [x for x in anchors if 0 < x < end] + [end]))
    beats, rep = [], []
    for x, y in zip(a, a[1:]):
        gap = y - x; n = max(1, int(round(gap / target)))
        while gap / n > hi: n += 1
        while n > 1 and gap / n < lo: n -= 1
        step = gap / n; beats += [x + i * step for i in range(n)]
        rep.append((round(x, 3), round(y, 3), n, round(60 / step, 1)))
    beats.append(end)
    return np.array(beats), rep

# ---------------- instruments ----------------
NOTE = {'C': 0, 'C#': 1, 'D': 2, 'Eb': 3, 'E': 4, 'F': 5, 'F#': 6, 'G': 7, 'Ab': 8, 'A': 9, 'Bb': 10, 'B': 11}
def hz(name, octave): return 440.0 * 2 ** ((NOTE[name] + 12 * (octave - 4) - 9) / 12)
CHORDS = {'Dm': ('D', 'F', 'A'), 'Bb': ('Bb', 'D', 'F'), 'F': ('F', 'A', 'C'), 'C': ('C', 'E', 'G'),
          'Gm': ('G', 'Bb', 'D'), 'Am': ('A', 'C', 'E')}

def kick(v=1.0): d = 0.32; return fade(sweep(d, 130, 42, 0.35) * dec(d, 0.12) * v + lp(noise(d), 300) * dec(d, 0.01) * 0.3 * v)
def hat(v=1.0, d=0.045): return fade(hp(noise(d), 7000) * dec(d, 0.012) * 0.5 * v, 0.001, 0.01)
def rim(v=1.0): d = 0.08; return fade((bp(noise(d), 1500, 4000) * 0.6 + np.sin(2 * np.pi * 820 * tt(d)) * 0.4) * dec(d, 0.015) * v)
def pluck(f, d=0.5, v=1.0, bright=2500):
    t = tt(d); x = sum(np.sin(2 * np.pi * f * k * t) / k ** 1.3 for k in range(1, 7))
    return fade(lp(x, bright) * np.exp(-t / 0.18) * 0.35 * v, 0.003, 0.05)
def bass(f, d, v=1.0):
    t = tt(d); x = np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * 2 * f * t)
    return fade(x * np.minimum(1, t / 0.01) * np.exp(-t / max(0.2, d)) * 0.5 * v, 0.003, 0.04)
def padchord(names, d, octave=3, v=1.0, cutoff=1400, attack=0.4):
    """detuned saws through a low-pass: returns (left, right) so the pad is wide"""
    t = tt(d); L = np.zeros_like(t); R = np.zeros_like(t)
    for n in names:
        f = hz(n, octave)
        for det, side in ((0.997, 0), (1.003, 1), (1.0, 2)):
            ph = (f * det * t + 0.37 * det) % 1; saw = 2 * ph - 1
            if side == 0: L += saw
            elif side == 1: R += saw
            else: L += saw * 0.5; R += saw * 0.5
    env = np.minimum(1, t / attack) * np.minimum(1, (d - t) / 0.3)
    return lp(L, cutoff) * env * 0.06 * v, lp(R, cutoff) * env * 0.06 * v

# ---------------- the placeholder score ----------------
def note_hz(n):
    """'A4', 'Bb3', 'F#5' -> Hz"""
    return hz(n[:-1], int(n[-1]))

def score(beats, sections, end, motif=None):
    """sections: list of {"from": s, "to": s, "kind": ..., "chords": ["Dm","Bb"], "v": 1.0}. Returns stereo (2, N).
    motif (video-craft, Mads 11 Dec 2026: one short motif for the whole video, re-coloured per beat, not new cues):
    a list of notes ('A4', 'D5', ...). A section with "motif": {"shift": semitones, "notes": how many (a fragment),
    "v": level, "bright": Hz, "at": beats in, "every": beats per note} plays it once, one note per beat, as a soft
    solo pluck over the bed (plain at the hook, fragmented/minor at the stake, a whole step up and warm at the end)."""
    N = int((end + 2) * SR); L = np.zeros(N); R = np.zeros(N)
    def both(x, t, g=1.0, pan=0.0):
        put(L, x, t, g * (1 - max(0, pan))); put(R, x, t, g * (1 + min(0, pan)))
    for s in sections:
        mo = s.get('motif')
        if not (motif and mo): continue
        bb = [x for x in beats if s['from'] - 1e-6 <= x < s['to'] - 1e-6]
        k0, ev = int(mo.get('at', 0)), max(1, int(mo.get('every', 1)))
        mel = mo.get('melody', motif)            # the same contour in another key (major at the end) keeps it one motif
        notes = mel[:int(mo.get('notes', len(mel)))]
        for i, n in enumerate(notes):
            j = k0 + i * ev
            if j >= len(bb): break
            f = note_hz(n) * 2 ** (mo.get('shift', 0) / 12)
            d = (bb[j + ev] - bb[j]) * 1.6 if j + ev < len(bb) else 1.2
            both(pluck(f, max(0.5, d), mo.get('v', 0.5), mo.get('bright', 1600)), bb[j], pan=0.1)
    for s in sections:
        a, b, kind, v = s['from'], s['to'], s['kind'], s.get('v', 1.0)
        chords = s.get('chords', ['Dm']); bb = [x for x in beats if a - 1e-6 <= x < b - 1e-6]
        if not bb and kind != 'stop': continue
        # one chord per bar of 4 beats (or per section when short)
        bars = [bb[i:i + 4] for i in range(0, len(bb), 4)]
        for i, bar in enumerate(bars):
            ch = CHORDS[chords[i % len(chords)]]; t0 = bar[0]
            t1 = bars[i + 1][0] if i + 1 < len(bars) else b
            if kind in ('hook', 'break', 'sparse', 'groove', 'resolve', 'tension'):
                cut = {'hook': 700, 'break': 500, 'sparse': 900, 'groove': 1600, 'resolve': 2200, 'tension': 600}[kind]
                pl, pr = padchord(ch, t1 - t0 + 0.3, 3, v * {'hook': 1.1, 'break': 0.9, 'tension': 0.7}.get(kind, 1.0), cut,
                                  0.6 if kind in ('hook', 'break') else 0.25)
                put(L, pl, t0); put(R, pr, t0)
            if kind in ('groove', 'resolve', 'tension', 'sparse', 'break'):
                root = hz(ch[0], 1 if kind != 'resolve' else 2)
                for j, x in enumerate(bar):
                    if kind == 'tension' or (kind in ('groove', 'resolve') and j % 2 == 0) or (kind in ('sparse', 'break') and j == 0):
                        both(bass(root, 0.45 if kind != 'tension' else 0.22, v * (0.9 if kind == 'tension' else 1.0)), x)
        for j, x in enumerate(bb):
            nxt = bb[j + 1] if j + 1 < len(bb) else b; half = (nxt - x) / 2; q = (nxt - x) / 4
            ch = CHORDS[chords[(j // 4) % len(chords)]]
            if kind in ('groove', 'resolve'):
                if j % 2 == 0: both(kick(0.8 * v), x)
                else: both(rim(0.35 * v), x, pan=-0.2)
                both(hat(0.5 * v), x, pan=0.3); both(hat(0.35 * v), x + half, pan=0.3)
                oct_ = 4 if kind == 'groove' else 5
                for k2, tt_ in enumerate((x, x + half)):
                    n = ch[(j * 2 + k2) % 3]
                    both(pluck(hz(n, oct_), 0.45, 0.6 * v, 2500 if kind == 'groove' else 3500), tt_, pan=-0.35 if k2 else 0.35)
            elif kind == 'tension':
                k = (x - a) / max(1e-3, b - a)        # gets busier towards the hit
                for m in range(4): both(hat((0.25 + 0.6 * k) * v, 0.03), x + m * q, pan=0.25 * (1 if m % 2 else -1))
                if j % 2 == 0: both(kick(0.55 * v), x)
            elif kind == 'sparse':
                if j % 4 == 0: both(kick(0.45 * v), x)
                if j % 2 == 1: both(pluck(hz(ch[j % 3], 4), 0.6, 0.35 * v, 1800), x, pan=0.4)
            elif kind == 'break':
                if j % 4 == 2: both(pluck(hz(ch[0], 4), 0.9, 0.3 * v, 1200), x)
        if s.get('rise_into'):                      # a riser that ends exactly on the next section's first beat
            r = s['rise_into']; d = min(1.6, b - a)
            from sfx import riser
            both(riser(d) * 0.35 * v, b - d)
    return np.vstack([L, R])

# ---------------- a real track ----------------
def load(path, sr=SR):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '2', '-ar', str(sr), '-f', 'f32le', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).T.astype(np.float64)

def beat_track(x, sr=SR, bpm_lo=70, bpm_hi=160):
    """beats of a track: onset strength (spectral flux), tempo by autocorrelation, phase by the strongest comb."""
    m = x.mean(axis=0); hop = 512; win = 2048
    frames = np.lib.stride_tricks.sliding_window_view(m, win)[::hop] * np.hanning(win)
    spec = np.abs(np.fft.rfft(frames, axis=1)); flux = np.maximum(0, np.diff(np.log1p(spec), axis=0)).sum(axis=1)
    flux = flux - np.convolve(flux, np.ones(16) / 16, 'same'); flux = np.maximum(flux, 0)
    fps = sr / hop; ac = np.correlate(flux, flux, 'full')[len(flux) - 1:]
    lags = np.arange(len(ac)); ok = (lags >= fps * 60 / bpm_hi) & (lags <= fps * 60 / bpm_lo)
    lag = lags[ok][np.argmax(ac[ok])]; period = lag / fps
    best, ph = -1, 0
    for p in np.linspace(0, period, 64, endpoint=False):
        idx = ((p + np.arange(0, len(flux) / fps - p, period)) * fps).astype(int)
        s = flux[idx[idx < len(flux)]].sum()
        if s > best: best, ph = s, p
    return np.arange(ph, len(m) / sr, period), 60 / period

def fit_track(beats, anchors, max_stretch=0.03):
    """best (offset, stretch) so the track's beats land on the anchors; returns offset (s, track time at picture 0),
    stretch, mean miss (s) and the list of misses per anchor"""
    best = None; anchors = np.array(anchors)
    for st in np.linspace(1 - max_stretch, 1 + max_stretch, 25):
        b = beats * st
        for off in np.arange(0, min(30.0, b[-1] / 2), 0.01):
            bb = b - off; bb = bb[bb > -0.6]
            miss = np.min(np.abs(anchors[:, None] - bb[None, :]), axis=1)
            sc = np.mean(np.minimum(miss, 0.25))
            if best is None or sc < best[0]: best = (sc, off, st, miss)
    return best[1], best[2], best[0], best[3]
