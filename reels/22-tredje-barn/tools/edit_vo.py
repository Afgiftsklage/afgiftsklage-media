# edit_vo.py : cut the one raw voice take into the chunks of tools/chunks.py, set every pause by design, speed each
# chunk up a touch, and write vo/vo.mp3 + vo/vo.wav + vo/vo.json (line and word times in the EDITED audio).
# The picture and the sound are then built on these times (tools/timeline.py).
# Chunk edges come from faster-whisper's words (tools/words.py), aligned to the script word by word, then
# snapped to the quietest point near each edge so no consonant is clipped.
# Usage: python3 tools/edit_vo.py      (reads vo/vo_raw.mp3 + vo/heard_raw.json)
import json, subprocess, difflib, re, sys
import numpy as np
sys.path.insert(0, 'tools')
from chunks import CHUNKS
SR = 44100
TEMPO = 1.0               # Isabella read this take briskly (38 s raw); at 1.05 the cut was 34 s, which Mads called too fast on Reel 17. Pace comes from the pauses in chunks.py instead
PRE, POST = 0.03, 0.06    # a little air around each chunk
TEMPI = {}                # per-chunk tempo, if one line was read slow
# shown token -> spoken token groups where the caption writes digits ("500 kr." = "Fem hundrede kroner")
GROUPS = {'hook1': [[0, 1], [2], [3], [4]]}

norm = lambda w: re.sub(r'[^a-zæøå0-9]', '', w.lower())
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', 'vo/vo_raw.mp3', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
a = np.frombuffer(raw, np.float32)
heard = json.load(open('vo/heard_raw.json'))
# script tokens with their chunk index
script = [(ci, norm(w)) for ci, c in enumerate(CHUNKS) for w in c[2].split()]
hw = [norm(w['w']) for w in heard]
sm = difflib.SequenceMatcher(a=[t for _, t in script], b=hw, autojunk=False)
tok_time = [None] * len(script)            # (s, e) in raw for each script token
for tag, i1, i2, j1, j2 in sm.get_opcodes():
    if tag == 'equal' or (tag == 'replace' and i2 - i1 == j2 - j1):
        for k in range(i2 - i1): tok_time[i1 + k] = (heard[j1 + k]['s'], heard[j1 + k]['e'])
    elif tag == 'replace':                 # uneven: spread the heard span over the script tokens
        s, e = heard[j1]['s'], heard[j2 - 1]['e']
        for k in range(i2 - i1): tok_time[i1 + k] = (s + (e - s) * k / (i2 - i1), s + (e - s) * (k + 1) / (i2 - i1))
missing = [script[i] for i, t in enumerate(tok_time) if t is None]
for i, t in enumerate(tok_time):           # tokens Whisper missed: borrow the neighbours' edges
    if t is None:
        prev = next((tok_time[j] for j in range(i - 1, -1, -1) if tok_time[j]), (0, 0))
        nxt = next((tok_time[j] for j in range(i + 1, len(tok_time)) if tok_time[j]), (prev[1], prev[1]))
        tok_time[i] = (prev[1], nxt[0])
if missing: print('Whisper missed, interpolated:', missing)

env = np.convolve(np.abs(a), np.ones(int(0.01 * SR)) / int(0.01 * SR), 'same')
QTHR = 10 ** (-50 / 20)
def quiet(t0, t1):                         # middle of the longest silent run between t0 and t1 (raw seconds), so a cut never sits on a word's attack
    i0, i1 = int(max(0, t0) * SR), int(min(len(a) / SR, t1) * SR)
    if i1 <= i0: return t0
    q = env[i0:i1] < QTHR
    best, run, start = (0, 0), 0, 0
    for k, v in enumerate(q):
        if v:
            if run == 0: start = k
            run += 1
            if run > best[1]: best = (start, run)
        else: run = 0
    if best[1] == 0: return (i0 + int(np.argmin(env[i0:i1]))) / SR
    return (i0 + best[0] + best[1] // 2) / SR
spans = []
for ci in range(len(CHUNKS)):
    ts = [tok_time[i] for i, (c, _) in enumerate(script) if c == ci]
    spans.append([ts[0][0], ts[-1][1], ts])
for ci in range(len(spans) - 1):           # snap each boundary to the silence between the chunks
    e, s_next = spans[ci][1], spans[ci + 1][0]
    cut = quiet(e - 0.05, s_next + 0.05)
    spans[ci][1] = min(max(e, cut - 0.02), cut)  # end no later than the quiet point
    spans[ci + 1][0] = max(cut, min(s_next, cut + 0.02))
    spans[ci][3:] = [cut]
THR = 10 ** (-50 / 20)                     # -50 dB: the room floor of this take is about -57 dB; final t/s bursts sit near -47
for ci in range(len(spans)):               # tighten each chunk to where the voice really is (Whisper's edges carry silence)
    lo = spans[ci - 1][3] if ci > 0 else 0.0
    hi = spans[ci][3] if ci < len(spans) - 1 else len(a) / SR
    i0, i1 = int(lo * SR), int(hi * SR)
    loud = np.nonzero(env[i0:i1] > THR)[0]
    if len(loud):
        spans[ci][0] = (i0 + loud[0]) / SR
        spans[ci][1] = (i0 + loud[-1]) / SR
fade = int(0.008 * SR)
def stretch(x, tempo):
    p = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', f'atempo={tempo}', '-f', 'f32le', '-'], input=x.tobytes(), capture_output=True, check=True)
    return np.frombuffer(p.stdout, np.float32)

out = []; lines = []; words = []; t = 0.0
for n, (key, shown, spoken, gap) in enumerate(CHUNKS):
    s, e, ts = spans[n][:3]
    tempo = TEMPI.get(key, TEMPO)
    lo = spans[n - 1][3] if n > 0 else 0.0
    hi = spans[n][3] if n < len(spans) - 1 else len(a) / SR
    s0, e0 = max(lo, s - PRE), min(hi, e + POST)
    seg = a[int(s0 * SR):int(e0 * SR)].copy()
    seg[:fade] *= np.linspace(0, 1, fade); seg[-fade:] *= np.linspace(1, 0, fade)
    seg = stretch(seg, tempo); dur = len(seg) / SR
    toks = shown.split()
    groups = GROUPS.get(key) or [[i] for i in range(len(ts))]
    assert len(groups) == len(toks) and groups[-1][-1] == len(ts) - 1, (key, shown, len(ts))
    for tok, g in zip(toks, groups):
        ws = min(dur, max(0.0, (ts[g[0]][0] - s0) / tempo)); we = max(ws, min(dur, (ts[g[-1]][1] - s0) / tempo))
        words.append({'line': n + 1, 'key': key, 'w': tok, 's': round(t + ws, 3), 'e': round(t + we, 3)})
    lines.append({'n': n + 1, 'key': key, 'start': round(t + max(0, s - s0) / tempo, 3), 'end': round(t + (e - s0) / tempo, 3), 'shown': shown, 'spoken': spoken})
    out.append(seg); t += dur
    out.append(np.zeros(int(gap * SR), np.float32)); t += gap
x = np.concatenate(out)
for name, extra in (('vo/vo.mp3', ['-c:a', 'libmp3lame', '-b:a', '192k']), ('vo/vo.wav', [])):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-ar', '48000', *extra, name], input=x.tobytes(), check=True)
json.dump({'file': 'vo.mp3', 'voice': 'ElevenLabs Isabella gIfqD5jrnhkFu8ENVbXC, eleven_v4, one take, 3 Dec 2026', 'tempo': TEMPO, 'duration': round(t, 3),
           'note': 'Times are in the edited audio (pauses and tempo set by tools/edit_vo.py from tools/chunks.py). Word times come from faster-whisper on the raw take, mapped through the edit.',
           'lines': lines, 'words': words}, open('vo/vo.json', 'w'), ensure_ascii=False, indent=1)
for l in lines: print(f"{l['n']:2d} {l['key']:6s} {l['start']:6.2f}-{l['end']:6.2f}  {l['shown']}")
print('duration', round(t, 2), 's')
