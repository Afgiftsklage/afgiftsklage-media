# edit_vo.py : cut the three raw voice takes (part A = chapters 1-4, part B = chapters 5-11, INS = one extra line for
# chapter 4) into sentences, set every pause by design, and write vo/vo.mp3 + vo/vo.wav + vo/vo.json (sentence and
# word times in the EDITED audio). Picture and sound are then built on these times (tools/timeline.py).
# Sentences are found by matching what Whisper HEARD (tools/words.py) against the script (vo/lines.json);
# each cut is then moved into the nearest silence so no word is clipped.
# Usage: python3 tools/edit_vo.py
import json, re, subprocess, difflib, sys
import numpy as np
SR = 44100
TEMPO = 1.0
PAUSE = {'sent': 0.30, 'line': 0.50, 'chapter': 2.6, 'last': 13.0}   # chapter: room for the chapter card; last: the end card holds
EXTRA = {'c7_3': 1.7, 'c8_2': 0.5}                                                          # key -> extra pause after that sentence (set by the picture)
PRE, POST = 0.03, 0.06
INS_KEY = 'c4_3'
norm = lambda w: re.sub(r'[^a-zæøå0-9]', '', w.lower())
def load(f):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32)
L = json.load(open('vo/lines.json'))
LT = json.load(open('vo/lines_take.json'))   # the script as the 2 Dec takes said it (parts a, b, ins, ins2 are cut on this)
# INS3 (22 Dec 2026, Mads yes to the review): one Frederik take of 13 lines: counts from the 253-decision sheet and the
# 2027 fines (1.100 kr. in Vestdanmark, Midttrafik 16 Nov 2026). Its cut replaces the old cut of the same key.
INS3 = ('c3_19', 'c3_20', 'c3_22', 'c4_6', 'c4_7', 'c5_7', 'c6_11', 'c7_6', 'c7_7', 'c8_10', 'c9_3', 'c9_4', 'c10_19')
# INS4 (22 Dec 2026, later the same night): the re-check of every decision against its full PDF regrouped some of them
# (late app check-in 81 -> 72 with 3 won, card 12 -> 8, could not show 17 -> 14, zones 18 -> 19, expired 23 -> 22, all
# inside the same 253). One Frederik take of the 9 lines; ins3 is cut on the text it was recorded with (lines_ins3.json).
LI3 = json.load(open('vo/lines_ins3.json'))
INS4 = ('c3_19', 'c3_20', 'c3_22', 'c4_6', 'c4_7', 'c6_11', 'c7_6', 'c7_7', 'c8_10')
INS = 'c10_3b'                       # one extra line recorded later: the site at "Kan du klage?"
DROP = {'c2_1', 'c5_4', 'c6_3', 'c6_5', 'c7_4', 'c8_3', 'c10_6', 'c10_22', 'c9_5'}   # the spoken "punkt 2.4.3" lines: Mads 2 Dec, they break the flow (shown as a small tag instead); c9_5 "Børn betaler det halve.": the 2027 child rate is not confirmed (22 Dec)
INS2 = ('c1_3b', 'c1_3c', 'c11_7')   # council 2 Dec: the 4-second case in the opening, the send line at the end (one take)
parts = {'a': [l for l in LT if l['ch'] <= 4 and l['key'] not in INS2], 'b': [l for l in LT if l['ch'] >= 5 and l['key'] != INS and l['key'] not in INS2], 'ins': [l for l in LT if l['key'] == INS], 'ins2': [l for l in LT if l['key'] in INS2],
         'ins3': [l for l in LI3 if l['key'] in INS3], 'ins4': [l for l in L if l['key'] in INS4]}   # later takes last: their cuts overwrite the old ones   # the Frederik take has the chapter 4 line in place
cut = {}; problems = []; found = []
for name, sents in parts.items():
    a = load(f'vo/vo_{name}.mp3'); heard = [w for w in json.load(open(f'vo/heard_{name}.json')) if norm(w['w'])]
    # loudness envelope for the silence search (10 ms steps)
    hop = SR // 100; env = np.sqrt(np.convolve(a ** 2, np.ones(hop) / hop, 'same'))[::hop]; quiet = env < 0.006
    stoks = []                                     # (sentence index, token)
    for i, s in enumerate(sents):
        for w in s['spoken'].split():
            if norm(w): stoks.append((i, norm(w)))
    A = [x[1] for x in stoks]; B = [norm(w['w']) for w in heard]
    sm = difflib.SequenceMatcher(None, A, B, autojunk=False)
    m = [None] * len(A); lost = set()
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == 'equal':
            for k in range(i2 - i1): m[i1 + k] = j1 + k
        elif tag == 'replace':
            problems.append((name, ' '.join(A[i1:i2]), '->', ' '.join(B[j1:j2])))
            for k in range(i2 - i1): m[i1 + k] = min(j2 - 1, j1 + round(k * (j2 - j1) / max(1, i2 - i1)))
        elif tag == 'delete': problems.append((name, 'NOT HEARD', ' '.join(A[i1:i2]))); lost.update(range(i1, i2))
        elif tag == 'insert': problems.append((name, 'EXTRA', ' '.join(B[j1:j2])))
    # fill tokens without a match from their neighbours
    for k in range(len(m)):
        if m[k] is None: m[k] = next((m[j] for j in range(k - 1, -1, -1) if m[j] is not None), 0)
    span = []
    for i, s in enumerate(sents):
        idx = [k for k, x in enumerate(stoks) if x[0] == i]
        ws, we = heard[m[idx[0]]]['s'], heard[m[idx[-1]]]['e']
        if all(k in lost for k in idx):
            # Whisper skipped the whole sentence (short "Punkt 2.7.1." lines): it is the loud island between its neighbours
            a0 = heard[m[idx[0]]]['e'] + 0.15; a1 = (heard[m[idx[-1] + 1]]['s'] if idx[-1] + 1 < len(m) else len(a) / SR) - 0.15
            loud = [f for f in range(int(a0 * 100), int(a1 * 100)) if not quiet[f]]
            assert loud, ('lost sentence not found', s['spoken'])
            ws, we = loud[0] / 100, (loud[-1] + 1) / 100
            n_t = len(idx)
            for q, k in enumerate(idx): heard.append({'w': stoks[k][1], 's': ws + (we - ws) * q / n_t, 'e': ws + (we - ws) * (q + 1) / n_t}); m[k] = len(heard) - 1
            found.append((s['spoken'], round(ws, 2), round(we, 2)))
        span.append((ws, we, idx))
    # each boundary = the longest silence near where one sentence ends and the next starts (Whisper's word edges are loose)
    def runs(f0, f1):
        out = []; st = None
        for f in range(max(0, f0), min(len(quiet), f1)):
            if quiet[f] and st is None: st = f
            if not quiet[f] and st is not None: out.append((st, f)); st = None
        if st is not None: out.append((st, min(len(quiet), f1)))
        return out
    bounds = []
    for i in range(len(sents) - 1):
        r = runs(int((span[i][1] - 0.45) * 100), int((span[i + 1][0] + 0.45) * 100))
        assert r, ('no silence between', sents[i]['spoken'], sents[i + 1]['spoken'])
        bounds.append(max(r, key=lambda x: x[1] - x[0]))
    first = next(f for f in range(len(quiet)) if not quiet[f]); last = max(f for f in range(len(quiet)) if not quiet[f]) + 1
    for i, s in enumerate(sents):
        s0 = max(0, (bounds[i - 1][1] if i else first) / 100 - PRE); e0 = min(len(a) / SR, (bounds[i][0] if i < len(sents) - 1 else last) / 100 + POST)
        toks = [(min(max(heard[m[k]]['s'], s0), e0), min(max(heard[m[k]]['e'], s0), e0), stoks[k][1]) for k in span[i][2]]
        cut[s['key']] = {'part': name, 'raw_s': s0, 'raw_e': e0, 'toks': toks, 'audio': a, 'sil': (bounds[i][1] - bounds[i][0]) / 100 if i < len(sents) - 1 else 9}
fade = int(0.006 * SR)
# The cut looks for silence under 0.006 (-44 dB), but soft line ends ("påstigNING", "sekunder eftER") and soft first sounds
# ("Før") lie under that and were cut off (found 2 Jan 2027: 60-180 ms at 29 line ends). Each sentence now also gets its soft
# edge, until it stays under -62 dB for 40 ms. It is laid INTO the pause, so no time in vo.json, picture or sound moves.
SOFT = []                                                    # (place in the edit, samples), added after the cuts are joined
def soft_edges(a, s0, e0):
    def n10(x0, x1, rev):                                    # how many 10 ms steps the sound goes on past the edge
        h = SR // 100; y = a[max(0, int(x0 * SR)):int(x1 * SR)]; y = y[:len(y) // h * h].reshape(-1, h)
        q = np.sqrt((y ** 2).mean(1)) < 10 ** (-62 / 20); q = q[::-1] if rev else q
        return next((j for j in range(len(q) - 3) if q[j:j + 4].all()), 0)
    return n10(s0 - 0.3, s0, True) / 100, n10(e0, e0 + 0.34, False) / 100
out = []; lines = []; words = []; t = 0.6          # a breath of picture before the first word
out.append(np.zeros(int(t * SR), np.float32))
def shown_times(shown, spoken_toks):
    """times for the tokens as SHOWN (digits) from the tokens as spoken (number words)"""
    sh = shown.split(); A = [norm(w) for w in sh]; B = [x[2] for x in spoken_toks]
    res = [None] * len(sh)
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, A, B, autojunk=False).get_opcodes():
        if tag == 'equal':
            for k in range(i2 - i1): res[i1 + k] = (spoken_toks[j1 + k][0], spoken_toks[j1 + k][1])
        elif tag == 'replace':                      # "216" <-> "to hundrede og seksten": share the span
            a0, a1 = spoken_toks[j1][0], spoken_toks[j2 - 1][1]
            for k in range(i2 - i1): res[i1 + k] = (a0 + (a1 - a0) * k / (i2 - i1), a0 + (a1 - a0) * (k + 1) / (i2 - i1))
    for k in range(len(res)):
        if res[k] is None:
            p = next((res[j] for j in range(k - 1, -1, -1) if res[j]), None); res[k] = (p[1], p[1] + 0.1) if p else (spoken_toks[0][0], spoken_toks[0][0] + 0.1)
    return list(zip(sh, res))
RANK = {'sent': 0, 'line': 1, 'chapter': 2, 'last': 3}
KEEP = [dict(l) for l in L if l['key'] not in DROP]
for i, l in enumerate(L):                                    # a dropped line hands its pause to the sentence before it
    if l['key'] in DROP:
        prev = next(k for k in reversed(KEEP) if [x['key'] for x in L].index(k['key']) < i)
        if RANK[l['end']] > RANK[prev['end']]: prev['end'] = l['end']
for n, l in enumerate(KEEP):
    c = cut[l['key']]; a = c['audio']
    seg = a[int(c['raw_s'] * SR):int(c['raw_e'] * SR)].copy()
    hd, tl = soft_edges(a, c['raw_s'], c['raw_e'])
    i0, i1, nh, nt = int(c['raw_s'] * SR), int(c['raw_e'] * SR), int(hd * SR), int(tl * SR); pos = sum(map(len, out))
    if nh: SOFT.append((pos - nh, np.r_[a[i0 - nh:i0] * np.clip(np.arange(nh) / (0.02 * SR), 0, 1), a[i0:i0 + fade] * np.linspace(1, 0, fade)]))
    if nt: y = a[i1:i1 + nt]; nt = len(y); SOFT.append((pos + len(seg) - fade, np.r_[a[i1 - fade:i1] * np.linspace(0, 1, fade), y * np.clip(np.arange(nt)[::-1] / (0.02 * SR), 0, 1)]))
    seg[:fade] *= np.linspace(0, 1, fade); seg[-fade:] *= np.linspace(1, 0, fade)
    dur = len(seg) / SR
    for tok, (ws, we) in shown_times(l['shown'], c['toks']):
        words.append({'key': l['key'], 'w': tok, 's': round(t + max(0, ws - c['raw_s']), 3), 'e': round(t + min(dur, we - c['raw_s']), 3)})
    lines.append({'n': n + 1, 'key': l['key'], 'ch': l['ch'], 'title': l['title'], 'start': round(t + PRE, 3), 'end': round(t + dur - POST, 3), 'shown': l['shown'], 'spoken': l['spoken']})
    out.append(seg); t += dur
    gap = PAUSE[l['end']] + EXTRA.get(l['key'], 0)
    out.append(np.zeros(int(gap * SR), np.float32)); t += gap
x = np.concatenate(out)
for p0, y in SOFT: y = y[:len(x) - p0]; x[p0:p0 + len(y)] += y
t = len(x) / SR
print('soft edges kept:', len(SOFT))
for name, extra in (('vo/vo.mp3', ['-c:a', 'libmp3lame', '-b:a', '192k']), ('vo/vo.wav', [])):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-ar', '48000', *extra, name], input=x.tobytes(), check=True)
json.dump({'file': 'vo.mp3', 'voice': 'ElevenLabs library voice "Frederik" d9playZ0yiaUkVYk3Y0c, eleven_v4, one take per part (A, B), 2 Dec 2026 (the first cut used the Mads clone: vo/mads/); INS3 take 22 Dec 2026 (13 lines: 253 counts, 2027 fines), INS4 take 22 Dec 2026 (9 lines: counts after the full-PDF re-check)', 'tempo': TEMPO, 'duration': round(t, 3),
           'note': 'Times are in the edited audio. Word times come from faster-whisper on the raw takes, mapped through the edit.',
           'lines': lines, 'words': words}, open('vo/vo.json', 'w'), ensure_ascii=False, indent=1)
print('found by loudness:', found)
print('WHISPER DIFFERENCES (check by ear: Whisper mishears too):')
for p in problems: print('  ', *p)
for l in lines: print(f"{l['key']:6s} {l['start']:7.2f}-{l['end']:7.2f}  {l['shown'][:80]}")
print('duration', round(t, 2), 's =', f'{int(t // 60)}:{int(t % 60):02d}')
