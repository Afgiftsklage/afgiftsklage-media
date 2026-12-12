# edit_vo.py : the voice edit for the long-form film.
# Reads vo/lines.txt (the script as SHOWN, one caption sentence per line, "# id | Chapter" starts a section,
# 750{seven hundred and fifty} = shown{spoken}), the raw voice parts (vo/raw_a.mp3, vo/raw_b.mp3) and what Whisper
# heard in them (vo/heard_a.json, vo/heard_b.json from tools/words.py). Lines every heard word up with the script,
# cuts the take into sentences, sets every pause by rule, and writes vo/vo.wav, vo/vo.mp3 and vo/vo.json
# (sections, lines and words with times in the EDITED audio). Picture and sound are built on those times.
import json, re, subprocess, difflib, sys
import numpy as np
SR = 44100
TEMPO = 1.0
PRE, POST = 0.03, 0.09
GAP, GAP_SECTION_REF, GAP_Q, GAP_NEW = 0.30, 0.50, 0.38, 1.25   # between sentences / after "Section x." / after a question / before a new chapter
TAIL = 12.0            # a clean end plate for YouTube's end screen holds this long after the last word
PARTS = [('o', None), ('a', None), ('b', 192.4), ('e', None)]   # raw parts in film order; b is cut where the old summary began (replaced in cut 3)
norm = lambda w: re.sub(r"[^a-z0-9]", "", w.lower().replace('-', ''))

sections, lines = [], []
for raw in open('vo/lines.txt'):
    raw = raw.strip()
    if not raw: continue
    if raw.startswith('#'):
        sid, title = [x.strip() for x in raw[1:].split('|')]; sections.append({'id': sid, 'title': title}); continue
    # [words in brackets] were recorded but are cut from the film (they still help line the take up with the script)
    drop = []; 
    def _cut(m): drop.extend(m.group(1).split()); return ''
    raw = re.sub(r'\[([^\]]*)\]\s*', _cut, raw)
    toks = []
    for m in re.finditer(r'(\S+?)\{([^}]*)\}|(\S+)', raw):
        shown = m.group(1) or m.group(3); spoken = (m.group(2) if m.group(1) else m.group(3)).split()
        toks.append((shown, spoken))
    # "39 %{thirty-nine percent}": the bare "39" before it is part of the same token
    fixed = []
    for shown, spoken in toks:
        if shown == '%' and fixed: fixed[-1] = (fixed[-1][0] + ' %', spoken)
        else: fixed.append((shown, spoken))
    lines.append({'section': sections[-1]['id'], 'toks': fixed, 'drop': drop})
script = [];   # every spoken word, with (line, token) it belongs to
for li, l in enumerate(lines):
    for w in l['drop']: script.append((norm(w), li, -1))
    for ti, (shown, spoken) in enumerate(l['toks']):
        for w in spoken:
            for part in re.split(r'(?<=\w)-(?=\w)', w) if False else [w]: script.append((norm(part), li, ti))
script = [s for s in script if s[0]]

# the heard words of both parts on one clock
audio, heard, off = [], [], 0.0
for part, cut in PARTS:
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f'vo/raw_{part}.mp3', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.float32)
    if cut: a = a[:int(cut * SR)]
    audio.append(a)
    for w in json.load(open(f'vo/heard_{part}.json')):
        if cut and w['s'] >= cut: continue
        if norm(w['w']): heard.append({'n': norm(w['w']), 's': w['s'] + off, 'e': w['e'] + off, 'w': w['w']})
    off += len(a) / SR
a = np.concatenate(audio); total = len(a) / SR

# line the two word lists up; words Whisper wrote differently (numbers as digits) get their times from their neighbours
sm = difflib.SequenceMatcher(None, [s[0] for s in script], [h['n'] for h in heard], autojunk=False)
ts = [None] * len(script)
for tag, i1, i2, j1, j2 in sm.get_opcodes():
    if tag == 'equal':
        for k in range(i2 - i1): ts[i1 + k] = (heard[j1 + k]['s'], heard[j1 + k]['e'])
    elif tag == 'replace' and i2 > i1 and j2 > j1:
        s0, e0 = heard[j1]['s'], heard[j2 - 1]['e']; n = i2 - i1
        for k in range(n): ts[i1 + k] = (s0 + (e0 - s0) * k / n, s0 + (e0 - s0) * (k + 1) / n)
        print('differs:', ' '.join(s[0] for s in script[i1:i2]), '<->', ' '.join(h['w'] for h in heard[j1:j2]))
    elif tag == 'delete': print('NOT HEARD:', ' '.join(s[0] for s in script[i1:i2]))
    elif tag == 'insert': print('extra heard:', ' '.join(h['w'] for h in heard[j1:j2]))
for i, x in enumerate(ts):   # anything still without a time: between its neighbours
    if x is None:
        p = next((ts[j][1] for j in range(i - 1, -1, -1) if ts[j]), 0.0); n = next((ts[j][0] for j in range(i + 1, len(ts)) if ts[j]), total)
        ts[i] = (p, min(n, p + 0.3))

silent_line = lambda l: ' '.join(tk[0] for tk in l['toks']).startswith('Section')
# per line: raw start/end and the times of each shown token
for li, l in enumerate(lines):
    idx = [i for i, s in enumerate(script) if s[1] == li and s[2] >= 0]
    if silent_line(l): idx = [i for i, s in enumerate(script) if s[1] == li]
    l['rs'], l['re'] = ts[idx[0]][0], ts[idx[-1]][1]
    l['cut_before'] = max((ts[i][1] for i, s in enumerate(script) if s[1] == li and s[2] < 0), default=None)
    l['tt'] = []
    for ti in range(len(l['toks'])):
        ii = [i for i in idx if script[i][2] == ti]
        l['tt'].append((ts[ii[0]][0], ts[ii[-1]][1]) if ii else None)
out, t = [], 0.0; fade = int(0.01 * SR); res_lines = []
# "Section x.y." lines were recorded but are NOT spoken in the film (Mads, 2 Dec 2026): they stay in the list, silent,
# so the picture can show the reference as a chip while the rule itself is being said. Line numbers stay the same.
silent = [' '.join(tk[0] for tk in l['toks']).startswith('Section') for l in lines]
def next_spoken(li): return next((j for j in range(li + 1, len(lines)) if not silent[j]), None)
for li, l in enumerate(lines):
    if silent[li]:
        prev = res_lines[-1]; at = round(prev['start'] + min(0.4, (prev['end'] - prev['start']) / 2), 3)
        res_lines.append({'n': li + 1, 'section': l['section'], 'start': at, 'end': at, 'shown': ' '.join(tk[0] for tk in l['toks']), 'words': [], 'silent': True})
        continue
    prev_e = lines[li - 1]['re'] if li else 0.0; next_s = lines[li + 1]['rs'] if li + 1 < len(lines) else total
    s0 = max(l['rs'] - PRE, (prev_e + l['rs']) / 2 if li else 0.0, 0.0) if l['cut_before'] is None else max(l['rs'] - PRE, (l['cut_before'] + l['rs']) / 2); e0 = min(l['re'] + POST, (l['re'] + next_s) / 2 if li + 1 < len(lines) else total)
    seg = a[int(s0 * SR):int(e0 * SR)].copy()
    seg[:fade] *= np.linspace(0, 1, fade); seg[-fade:] *= np.linspace(1, 0, fade)
    shown = ' '.join(tk[0] for tk in l['toks'])
    nx = next_spoken(li); new_section = nx is not None and lines[nx]['section'] != l['section']
    gap = TAIL if nx is None else GAP_NEW if new_section else GAP_SECTION_REF if (li + 1 < len(lines) and silent[li + 1]) else GAP_Q if shown.endswith('?') else GAP
    words = []
    for (tk, _), tt in zip(l['toks'], l['tt']):
        ws, we = (tt if tt else (l['rs'], l['re']))
        words.append({'w': tk, 's': round(t + max(0.0, ws - s0), 3), 'e': round(t + max(0.0, we - s0), 3)})
    res_lines.append({'n': li + 1, 'section': l['section'], 'start': round(t + (l['rs'] - s0), 3), 'end': round(t + (l['re'] - s0), 3), 'shown': shown, 'words': words})
    out.append(seg); out.append(np.zeros(int(gap * SR), np.float32)); t += len(seg) / SR + gap
x = np.concatenate(out)
for name, extra in (('vo/vo.wav', []), ('vo/vo.mp3', ['-c:a', 'libmp3lame', '-b:a', '192k'])):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-ar', '48000', *extra, name], input=x.tobytes(), check=True)
for s in sections:
    ls = [l for l in res_lines if l['section'] == s['id']]; s['start'] = ls[0]['start']; s['end'] = max(l['end'] for l in ls)
json.dump({'voice': 'ElevenLabs Isabella gIfqD5jrnhkFu8ENVbXC, eleven_v4, one take in two parts (5,000 character limit) plus one short take for the opening and ending (cut 3), 2 Dec 2026',
           'duration': round(t, 3), 'sections': sections, 'lines': res_lines}, open('vo/vo.json', 'w'), ensure_ascii=False, indent=1)
for s in sections: print(f"{s['id']:6s} {s['start']:7.2f}-{s['end']:7.2f}  {s['title']}")
print('raw', round(total, 1), 's  edited', round(t, 1), 's')
