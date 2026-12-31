# splice_vo.py : single-line voice changes after edit_vo.py, without moving any other line (22 Dec 2026, Mads "yes to
# all changes": 2027 fines and the 253-decision counts). Run after tools/edit_vo.py, before tools/timeline.py.
# Each replaced line is cut from one new Isabella take (vo/raw_f.mp3, ElevenLabs eleven_v4, word times from its
# alignment in vo/raw_f.words.json), level-matched to the line it replaces, and placed at that line's start (or `at`).
# The old line's audio is silenced; a dropped line is silenced and removed from vo.json. Every other line keeps its
# samples and times, so picture, camera plan and sound stay where they were.
import json, subprocess
import numpy as np
SR = 48000
PRE, POST = 0.03, 0.09
# line n -> (shown tokens with their spoken word count, first and last take word index, start time or None = old start)
NEW = {
    19: ([('In', 1), ('90', 1), ('of', 1), ('the', 1), ('299', 4), ('decisions', 1), ('we', 1), ('went', 1), ('through,', 1), ('the', 1),
          ('passenger', 1), ('checked', 1), ('in', 1), ('too', 1), ('late', 1), ('in', 1), ('the', 1), ('app.', 1)], 0, 20, None, 'raw_h'),
    77: ([('750', 4), ('kroner', 1), ('on', 1), ('DSB', 1), ('trains,', 1), ('and', 1), ('on', 1), ("Copenhagen's", 1), ('metro', 1),
          ('and', 1), ('light', 1), ('rail.', 1)], 21, 35, 251.26, 'raw_h'),       # "the light rail" alone was wrong from 2027: Aarhus and Odense are 1,100
    78: ([('1,000', 2), ('kroner', 1), ('on', 1), ('Movia', 1), ('buses,', 1), ('and', 1), ('1,100', 2), ('on', 1), ('buses', 1), ('in', 1),
          ('Jutland', 1), ('and', 1), ('on', 1), ('Funen.', 1)], 21, 36, 256.76),        # 0.15 s later: line 77 got a little longer
    110: ([('But', 1), ('be', 1), ('realistic:', 1), ('the', 1), ('passenger', 1), ('won', 1), ('in', 1), ('6', 1), ('of', 1), ('299', 4),
           ('cases', 1), ('at', 1), ('the', 1), ('board.', 1)], 36, 52, None, 'raw_h'),     # must end about 1.0 s before the summary chapter (rule 1.25; the picture keeps its cut)
}
DROP = [79]          # "For children, it's half.": the 2027 child rates are not confirmed
SHOWN = {19: 'In 90 of the 299 decisions we went through, the passenger checked in too late in the app.',
         77: "750 kroner on DSB trains, and on Copenhagen's metro and light rail.",
         78: '1,000 kroner on Movia buses, and 1,100 on buses in Jutland and on Funen.',
         110: 'But be realistic: the passenger won in 6 of 299 cases at the board.'}

def load(p):
    return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                                        capture_output=True, check=True).stdout, dtype=np.float32).copy()
def rms(x): return float(np.sqrt(np.mean(x.astype(np.float64) ** 2)) + 1e-9)
def edge(x, t, d):
    """move a word edge t (s) out to where the take is quiet (10 ms frames under -45 dBFS), at most 0.15 s"""
    fr = int(0.01 * SR)
    for k in range(16):
        a = int((t + d * k * 0.01) * SR)
        if a < 0: return 0.0
        if a + fr > len(x): return len(x) / SR
        if 20 * np.log10(rms(x[a:a + fr])) < -45: return t + d * k * 0.01
    return t + d * 0.15

vo = json.load(open('vo/vo.json'))
if vo.get('spliced'): raise SystemExit('vo.json is already spliced: run tools/edit_vo.py first')
wav = load('vo/vo.wav')
TAKES = {}
def take_of(name):      # raw_f: the 22 Dec take; raw_h: lines 19, 77, 110 on 31 Dec, after 15 missed + 31 new decisions (299 in all, 90 late app check-ins)
    if name not in TAKES: TAKES[name] = (load('vo/%s.mp3' % name), json.load(open('vo/%s.words.json' % name)))
    return TAKES[name]
by = {l['n']: l for l in vo['lines']}
for n in DROP + list(NEW):
    l = by[n]; wav[int((l['start'] - PRE) * SR):int((l['end'] + POST) * SR)] = 0.0
for n, (toks, i0, i1, at, *src) in NEW.items():
    take, W = take_of(src[0] if src else 'raw_f')
    l = by[n]; old_rms = rms(load('vo/vo.wav')[int(l['start'] * SR):int(l['end'] * SR)])
    s0 = max(0.0, edge(take, W[i0][1], -1) - PRE); s1 = min(len(take) / SR, edge(take, W[i1][2], 1) + POST)
    clip = take[int(s0 * SR):int(s1 * SR)].copy()
    clip *= old_rms / rms(take[int(W[i0][1] * SR):int(W[i1][2] * SR)])
    fade = int(0.008 * SR); clip[:fade] *= np.linspace(0, 1, fade); clip[-fade:] *= np.linspace(1, 0, fade)
    t0 = (at if at is not None else l['start']) - (W[i0][1] - s0)
    a = int(t0 * SR); wav[a:a + len(clip)] = clip
    off = t0 - s0; words = []; k = i0
    for shown, cnt in toks:
        words.append({'w': shown, 's': round(W[k][1] + off, 3), 'e': round(W[k + cnt - 1][2] + off, 3)}); k += cnt
    assert k == i1 + 1, (n, k, i1)
    l['words'] = words; l['start'] = words[0]['s']; l['end'] = words[-1]['e']; l['shown'] = SHOWN[n]
    print('line %d: %.2f-%.2f (%.2f s)' % (n, l['start'], l['end'], l['end'] - l['start']))
vo['lines'] = [l for l in vo['lines'] if l['n'] not in DROP]
touched = {by[n]['section'] for n in DROP + list(NEW)}
for s in vo['sections']:
    ls_ = [l for l in vo['lines'] if l['section'] == s['id']]
    if s['id'] in touched and ls_: s['start'], s['end'] = min(l['start'] for l in ls_), max(l['end'] for l in ls_)
L = sorted([l for l in vo['lines'] if l['end'] > l['start']], key=lambda l: l['start'])     # silent "Section x." lines have no length
for p, q in zip(L, L[1:]):
    if p['n'] in NEW or q['n'] in NEW:
        assert q['start'] - p['end'] >= 0.2, ('lines too close', p['n'], q['n'], p['end'], q['start'])
vo['spliced'] = {'take': 'vo/raw_f.mp3 (lines 19, 77, 110: vo/raw_h.mp3)', 'lines': list(NEW), 'dropped': DROP}
vo['voice'] += '; 22 Dec 2026: lines 19, 78, 110 from one new Isabella take (eleven_v4), line 79 dropped (splice_vo.py); 31 Dec 2026: lines 19, 77, 110 from a new take (90 and 6 of 299 decisions, light rail in Copenhagen)'
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-c:a', 'pcm_s16le', 'vo/vo.wav'],
               input=np.clip(wav, -1, 1).astype(np.float32).tobytes(), check=True)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', 'vo/vo.wav', '-c:a', 'libmp3lame', '-q:a', '2', 'vo/vo.mp3'], check=True)
json.dump(vo, open('vo/vo.json', 'w'), ensure_ascii=False, indent=1)
