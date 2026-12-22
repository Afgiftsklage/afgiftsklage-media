# edit_vo.py : cut the one raw voice take into chunks, set every pause by design, speed it up a touch,
# and write vo/vo.mp3 + vo/vo.wav + vo/vo.json (line and word times in the EDITED audio). The picture is built on these.
# Chunk edges come from ffmpeg silencedetect (-38 dB, 0.15 s) on vo/vo_raw.mp3; word starts from ElevenLabs'
# alignment of the take (vo/align_raw.json). Whisper (vo/heard_raw.json) is only the check that the words were said.
# Usage: python3 tools/edit_vo.py
import json, subprocess, sys
import numpy as np
sys.path.insert(0, 'tools')
from script import LINES
SR = 44100
TEMPO = 1.09
PRE, POST = 0.025, 0.05
TAIL = 0.6
# (line, raw start, raw end, pause AFTER this chunk). A line may be cut in two to shorten a pause inside it.
CHUNKS = [   # 22 Dec 2026 opening: line 1 = take 2's "Du skal med toget ..." ; line 2 = take 3's "Det ender med ni hundrede og halvtreds kroner."
             # (take 3's "Dit Rejsekort ligger på skrivebordet." is no longer used); lines 3-14 = take 2 (10 Dec), +0.346 s in the spliced raw
    (1, 5.435, 7.369, None),
    (2, 2.583, 4.916, None),
    (3, 8.004, 9.889, None),
    (4, 10.371, 12.044, None),
    (5, 12.546, 13.856, None),
    (6, 14.188, 16.640, None),
    (7, 17.107, 18.639, None),
    (8, 19.031, 21.524, None),
    (9, 21.979, 22.550, 0.22),  # "Du klager." | "DSB siger nej."
    (9, 22.997, 23.982, None),
    (10, 24.526, 28.137, None),
    (11, 28.607, 33.158, None),
    (12, 33.674, 35.911, 0.2),  # "... før du stiger på." | "Også når du vil betale."
    (12, 36.366, 37.519, None),
    (13, 37.977, 39.743, None),
    (14, 40.151, 43.276, None),
]
# which spoken words make up each shown token, per line (index lists into that line's spoken words); default 1:1
GROUPS = {
    2: [[0], [1], [2], [3, 4, 5, 6], [7]],                              # Det ender med 950 kr.
    8: [[0, 1, 2, 3], [4], [5], [6]],                                   # 750 kr. i kontrolafgift.
    11: [[i] for i in range(0, 8)] + [[8, 9, 10, 11], [12], [13]],     # ... lod alle 950 kr. stå.
}

raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', 'vo/vo_raw.mp3', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
a = np.frombuffer(raw, np.float32)
align = json.load(open('vo/align_raw.json'))['words']
out = []; lines = {}; words = []; t = 0.0
fade = int(0.008 * SR)
chunk_map = []   # (raw s0, raw e0, edited start) to map word times
for n, (ln, s, e, gap) in enumerate(CHUNKS):
    last_of_line = n + 1 == len(CHUNKS) or CHUNKS[n + 1][0] != ln
    if gap is None: gap = TAIL if n + 1 == len(CHUNKS) else LINES[ln - 1][2]
    s0, e0 = max(0.0, s - PRE), min(len(a) / SR, e + POST)
    seg = a[int(s0 * SR):int(e0 * SR)].copy()
    seg[:fade] *= np.linspace(0, 1, fade); seg[-fade:] *= np.linspace(1, 0, fade)
    dur = len(seg) / SR / TEMPO
    chunk_map.append((ln, s0, e0, t))
    L = lines.setdefault(ln, {'n': ln, 'start': round(t + PRE / TEMPO, 3), 'shown': LINES[ln - 1][0], 'spoken': LINES[ln - 1][1]})
    L['end'] = round(t + dur - POST / TEMPO, 3)
    out.append(seg); out.append(np.zeros(int(gap * TEMPO * SR), np.float32))
    t += dur + gap
def edited(x):
    for ln, s0, e0, t0 in chunk_map:
        if s0 - 0.05 <= x <= e0 + 0.05: return ln, t0 + max(0.0, x - s0) / TEMPO
    raise ValueError(x)
# words: spoken words in order, assigned to lines by where they fall in the take
spoken_by_line = {}
for w in align:
    if not any(s0 - 0.05 <= w['s'] <= e0 + 0.05 for _, s0, e0, _ in chunk_map): continue   # words of a chunk not used
    ln, ts = edited(w['s']); _, te = edited(min(w['e'], next(e0 for l2, s0, e0, _ in chunk_map if l2 == ln and s0 - 0.05 <= w['s'] <= e0 + 0.05)))
    spoken_by_line.setdefault(ln, []).append({'w': w['w'], 's': ts, 'e': te})
for ln in sorted(lines):
    sp = spoken_by_line[ln]; toks = lines[ln]['shown'].split()
    groups = GROUPS.get(ln) or [[i] for i in range(len(sp))]
    assert len(groups) == len(toks), (ln, toks, [x['w'] for x in sp])
    assert sum(len(g) for g in groups) == len(sp), (ln, [x['w'] for x in sp])
    for tok, g in zip(toks, groups):
        words.append({'line': ln, 'w': tok, 's': round(sp[g[0]]['s'], 3), 'e': round(sp[g[-1]]['e'], 3)})
x = np.concatenate(out)
for name, extra in (('vo/vo.mp3', ['-c:a', 'libmp3lame', '-b:a', '192k']), ('vo/vo.wav', [])):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', f'atempo={TEMPO}', '-ar', '48000', *extra, name], input=x.tobytes(), check=True)
L = [lines[k] for k in sorted(lines)]
json.dump({'file': 'vo.mp3', 'voice': 'ElevenLabs Isabella gIfqD5jrnhkFu8ENVbXC, eleven_v4, take 2 (10 Dec 2026: take 1 said Klagenævnet) + take 3 line Det ender med (16 Dec 2026); 22 Dec 2026 opening on the platform', 'tempo': TEMPO, 'duration': round(t, 3),
           'note': 'Times are in the edited audio (pauses set by tools/edit_vo.py). Word starts come from the ElevenLabs alignment of the raw take, mapped through the edit.',
           'lines': L, 'words': words}, open('vo/vo.json', 'w'), ensure_ascii=False, indent=1)
for l in L: print(f"{l['n']:2d} {l['start']:6.2f}-{l['end']:6.2f}  {l['shown']}")
print('duration', round(t, 2), 's')
