# check-mix.py <voice stem> <background stem> <timeline.ts> [--min 10] [--median 14]
# Is the voice in front? For every spoken segment (VOICE in timeline.ts) it compares the loudness (RMS, dB) of the
# voice-only stem with the background stem (everything else, as ducked in the mix). Fails when the voice is less than
# --min dB (default 10) above the background in any segment longer than 0.5 s, or less than --median dB (default 14) in the median.
# Also fails when a spoken segment lies after the end of a stem, or when there is nothing to measure (so it never says OK by accident).
# Make the stems with: AUDIO=1 CONC=1 node render.mjs <Id>-stem-voice <Id>-stem-bg
import re, subprocess, sys
import numpy as np
def opt(name, default):
    return float(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default
MIN, MED = opt('--min', 10.0), opt('--median', 14.0)
args = [a for i, a in enumerate(sys.argv[1:], 1) if not a.startswith('--') and sys.argv[i - 1] not in ('--min', '--median')]
vf, bf, tl = args[:3]
SR = 16000
def load(f):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32)
src = open(tl).read()
m = re.search(r'VOICE[^=]*=\s*(\[\s*\[.*?\]\s*\])\s*;', src, re.S)
if not m: sys.exit('no VOICE array in ' + tl)
segs = [tuple(map(float, p)) for p in re.findall(r'\[\s*([\d.]+)\s*,\s*([\d.]+)\s*\]', m.group(1))]
v, b = load(vf), load(bf)
def db(x): return 20 * np.log10(np.sqrt(np.mean(x * x)) + 1e-9)
bad = []; diffs = []; outside = []
print(' segment          voice dB   background dB   difference')
for a, e in segs:
    if e - a < 0.5: continue
    i, j = int(a * SR), int(e * SR)
    # A segment after the end of a stem can't be measured. Skipping it quietly could print OK for the wrong files.
    if j > len(v) or j > len(b): outside.append((a, e)); continue
    d = db(v[i:j]) - db(b[i:j]); diffs.append(d)
    flag = '  <-- too low' if d < MIN else ''
    print(f' {a:6.2f}-{e:6.2f}   {db(v[i:j]):8.1f}   {db(b[i:j]):13.1f}   {d:10.1f}{flag}')
    if d < MIN: bad.append((a, e, round(d, 1)))
if outside:
    print(f'FAIL: {len(outside)} spoken segments end after a stem does (voice {len(v) / SR:.2f} s, background {len(b) / SR:.2f} s, '
          f'first one {outside[0][0]:.2f}-{outside[0][1]:.2f}). Wrong stems, or stems from an older timeline?'); sys.exit(1)
if not diffs: sys.exit('FAIL: no spoken segment of 0.5 s or more in ' + tl + ', nothing was measured')
if not np.all(np.isfinite(diffs)): sys.exit('FAIL: a segment could not be measured (not a number)')
med = float(np.median(diffs))
print(f'median difference {med:.1f} dB (required {MED:.0f}), lowest {min(diffs):.1f} dB (required {MIN:.0f})')
if bad or med < MED: print('FAIL: voice not in front' + (f' in {len(bad)} segments' if bad else ' (median too low)')); sys.exit(1)
print('OK: the voice is in front')
