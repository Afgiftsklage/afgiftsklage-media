# fix_id.py : make Isabella say "ID" as the two letter names in the one take (Mads, 22 Dec 2026: "ID is getting
# pronounced like idé"). Measured in vo/vo_raw.mp3: the "i" of both "ID"s is short and unstressed (0.07 s), which is
# the word "idé"; the letter name needs a long "i". eleven_v4 gave the same short "i" for "ID", "I D", "I.D." and IPA.
# It says a long "i" in "ID-kort" (vo/probe_id.mp3, same pitch and level as the take: 230 Hz) and in "ih-dé"
# (vo/vo_raw2.mp3, a second take of lines 5-7, where a breath follows the "i", so that take is not used as it is).
# So only the vowel "i" is swapped, twice: each one sits between two stop closures (..t | i | d..), so both joins
# fall in near silence. Nothing else in the take changes; everything after a swap moves by its extra length.
# Writes vo/vo_raw_id.flac + vo/align_raw_id.json (the word times of vo/align_raw.json, moved the same way).
# Usage: python3 tools/fix_id.py
import json, subprocess
import numpy as np
SR = 44100
def load(p):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()
old, take2, probe = load('vo/vo_raw.mp3'), load('vo/vo_raw2.mp3'), load('vo/probe_id.mp3')
# (old vowel from, to) <- (donor, from, to, gain dB).  Times in seconds, read off 5 ms loudness curves.
SWAPS = [
    ((11.018, 11.112), (take2, 2.472, 2.615, 0.0)),    # line 5 "... kræve ID."  : the long "i" of take 2's "kræve ih-dé" (226 Hz; the take has 215 Hz here)
    ((15.788, 15.868), (probe, 5.452, 5.585, 1.0)),    # line 7 "Dit ID og ..."  : the long "i" of "ID-kort" (230 Hz, as in the take)
]
XF = int(0.004 * SR)
up, down = np.linspace(0, 1, XF, dtype=np.float32), np.linspace(1, 0, XF, dtype=np.float32)
def join(a, b):
    """a then b, the last 4 ms of a crossfaded into the first 4 ms of b"""
    return np.concatenate([a[:-XF], a[-XF:] * down + b[:XF] * up, b[XF:]])
out = old[:int(SWAPS[0][0][0] * SR)]; shifts = []; acc = 0.0
for n, ((t0, t1), (don, d0, d1, g)) in enumerate(SWAPS):
    tok = don[int(d0 * SR) - XF:int(d1 * SR)] * 10 ** (g / 20)
    nxt = int(SWAPS[n + 1][0][0] * SR) if n + 1 < len(SWAPS) else len(old)
    out = join(join(out, tok), old[int(t1 * SR) - XF:nxt])
    acc += (d1 - d0) - (t1 - t0); shifts.append((t1, round(acc, 4)))
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-c:a', 'flac', 'vo/vo_raw_id.flac'], input=out.astype(np.float32).tobytes(), check=True)
def mv(t):
    d = 0.0
    for (t0, t1), (don, d0, d1, g) in SWAPS:
        ext = (d1 - d0) - (t1 - t0)
        if t >= t1: d += ext
        elif t > t0: d += ext * (t - t0) / (t1 - t0)
    return round(t + d, 3)
al = json.load(open('vo/align_raw.json'))
json.dump([{'w': w['w'], 's': mv(w['s']), 'e': mv(w['e'])} for w in al], open('vo/align_raw_id.json', 'w'), ensure_ascii=False, indent=0)
print('wrote vo/vo_raw_id.flac', round(len(out) / SR, 3), 's (take was', round(len(old) / SR, 3), 's); moved by', shifts)
