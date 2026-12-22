# edit_vo.py (copied from Reel 22 by way of "Klag selv"): cut the one raw voice take into the chunks of tools/chunks.py, set every pause by design, speed each
# chunk up a touch, and write vo/vo.mp3 + vo/vo.wav + vo/vo.json (line and word times in the EDITED audio).
# The picture and the sound are then built on these times (tools/timeline.py).
# Chunk edges come from faster-whisper's words (tools/words.py), aligned to the script word by word, then
# snapped to the quietest point near each edge so no consonant is clipped.
# Usage: python3 tools/fix_id.py && python3 tools/edit_vo.py      (reads vo/vo_raw_id.flac + vo/align_raw_id.json)
import json, subprocess, difflib, re, sys
import numpy as np
sys.path.insert(0, 'tools')
from chunks import CHUNKS, TAKE1_TEXT
SR = 44100
TEMPO = 1.0               # Isabella read this take briskly (38 s raw); at 1.05 the cut was 34 s, which Mads called too fast on Reel 17. Pace comes from the pauses in chunks.py instead
PRE, POST = 0.03, 0.06    # a little air around each chunk
TEMPI = {}                # per-chunk tempo, if one line was read slow
# shown token -> spoken token groups where the caption writes digits ("500 kr." = "Fem hundrede kroner")
GROUPS = {}   # none here: "1.000 kr." is spoken "tusind kroner", two tokens each
TAKE_DATE = '22 Dec 2026'

norm = lambda w: re.sub(r'[^a-zæøå0-9]', '', w.lower())
# 17 Dec 2026 (Basiskort fix, Mads yes): chunks with a 5th field come from a second take (SOURCES); each take is
# aligned and cut on its own, then all chunks are joined in film order with the pauses of chunks.py.
SOURCES = {1: ('vo/vo_raw_id.flac', 'vo/align_raw_id.json')}   # the one take with both "ID"s reshaped so the weight is on the "i" (tools/fix_id.py, Mads 22 Dec 2026); the untouched take is vo/vo_raw.mp3 + vo/align_raw.json.   # word times from ElevenLabs's own alignment of this take (exact script words); vo/heard_raw.json = what Whisper HEARD, kept as the check
src_of = lambda c: c[4] if len(c) > 4 else 1
fade = int(0.008 * SR)
def cut_source(src):
    """align one take to its chunks and return {chunk index: (audio array, s, e, word times, lo, hi)} in that take"""
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', SOURCES[src][0], '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.float32)
    heard = json.load(open(SOURCES[src][1]))
    cis = [ci for ci, c in enumerate(CHUNKS) if src_of(c) == src or (src == 1 and c[0] in TAKE1_TEXT)]
    text = lambda ci: TAKE1_TEXT[CHUNKS[ci][0]] if src == 1 and src_of(CHUNKS[ci]) != 1 else CHUNKS[ci][2]
    script = [(ci, norm(w)) for ci in cis for w in text(ci).split()]
    hw = [norm(w['w']) for w in heard]
    sm = difflib.SequenceMatcher(a=[t for _, t in script], b=hw, autojunk=False)
    tok_time = [None] * len(script)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == 'equal' or (tag == 'replace' and i2 - i1 == j2 - j1):
            for k in range(i2 - i1): tok_time[i1 + k] = (heard[j1 + k]['s'], heard[j1 + k]['e'])
        elif tag == 'replace':
            s_, e_ = heard[j1]['s'], heard[j2 - 1]['e']
            for k in range(i2 - i1): tok_time[i1 + k] = (s_ + (e_ - s_) * k / (i2 - i1), s_ + (e_ - s_) * (k + 1) / (i2 - i1))
    missing = [script[i] for i, t in enumerate(tok_time) if t is None]
    for i, t in enumerate(tok_time):
        if t is None:
            prev = next((tok_time[j] for j in range(i - 1, -1, -1) if tok_time[j]), (0, 0))
            nxt = next((tok_time[j] for j in range(i + 1, len(tok_time)) if tok_time[j]), (prev[1], prev[1]))
            tok_time[i] = (prev[1], nxt[0])
    if missing: print('take', src, 'Whisper missed, interpolated:', missing)
    env = np.convolve(np.abs(a), np.ones(int(0.01 * SR)) / int(0.01 * SR), 'same')
    QTHR = 10 ** (-50 / 20)
    def quiet(t0, t1):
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
    for ci in cis:
        ts = [tok_time[i] for i, (c, _) in enumerate(script) if c == ci]
        spans.append([ts[0][0], ts[-1][1], ts])
    for n in range(len(spans) - 1):
        e, s_next = spans[n][1], spans[n + 1][0]
        cut = quiet(e - 0.05, s_next + 0.05)
        spans[n][1] = min(max(e, cut - 0.02), cut)
        spans[n + 1][0] = max(cut, min(s_next, cut + 0.02))
        spans[n][3:] = [cut]
    THR = 10 ** (-50 / 20)
    for n in range(len(spans)):
        lo = spans[n - 1][3] if n > 0 else 0.0
        hi = spans[n][3] if n < len(spans) - 1 else len(a) / SR
        i0, i1 = int(lo * SR), int(hi * SR)
        loud = np.nonzero(env[i0:i1] > THR)[0]
        if len(loud):
            spans[n][0] = (i0 + loud[0]) / SR
            spans[n][1] = (i0 + loud[-1]) / SR
    out = {}
    for n, ci in enumerate(cis):
        if src_of(CHUNKS[ci]) != src: continue
        lo = spans[n - 1][3] if n > 0 else 0.0
        hi = spans[n][3] if n < len(spans) - 1 else len(a) / SR
        out[ci] = (a, spans[n][0], spans[n][1], spans[n][2], lo, hi)
    return out
CUT = {}
for src in sorted({src_of(c) for c in CHUNKS}): CUT.update(cut_source(src))
def stretch(x, tempo):
    p = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', f'atempo={tempo}', '-f', 'f32le', '-'], input=x.tobytes(), capture_output=True, check=True)
    return np.frombuffer(p.stdout, np.float32)

out = []; lines = []; words = []; t = 0.0
for n, ch in enumerate(CHUNKS):
    key, shown, spoken, gap = ch[:4]
    a, s, e, ts, lo, hi = CUT[n]
    tempo = TEMPI.get(key, TEMPO)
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
json.dump({'file': 'vo.mp3', 'voice': 'ElevenLabs Isabella gIfqD5jrnhkFu8ENVbXC, eleven_v4, one take ' + TAKE_DATE, 'tempo': TEMPO, 'duration': round(t, 3),
           'note': 'Times are in the edited audio (pauses and tempo set by tools/edit_vo.py from tools/chunks.py). Word times come from the ElevenLabs alignment of the raw take (vo/align_raw.json), mapped through the edit.',
           'lines': lines, 'words': words}, open('vo/vo.json', 'w'), ensure_ascii=False, indent=1)
for l in lines: print(f"{l['n']:2d} {l['key']:6s} {l['start']:6.2f}-{l['end']:6.2f}  {l['shown']}")
print('duration', round(t, 2), 's')
