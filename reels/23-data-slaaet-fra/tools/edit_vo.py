# edit_vo.py : cut the one raw voice take into its 15 sentences, set every pause by design, speed the voice up a touch,
# and write vo/vo.mp3 + vo/vo.wav + vo/vo.json (line and word times in the EDITED audio).
# The picture and the sound are then built on these times (tools/timeline.py).
# Usage: python3 tools/edit_vo.py   (reads vo/vo_raw.mp3 and vo/words_el.json)
# Word times come from the ElevenLabs alignment of the take (vo/words_el.json, one entry per spoken word, in script order).
# faster-whisper (tools/words.py -> vo/heard_raw.json) was run as the check that every line was read as written.
import json, subprocess
import numpy as np
from lines import LINES
SR = 44100
TEMPO = 1.05              # house pace (Reel 17): a touch faster, pitch kept
PRE, POST = 0.025, 0.05   # a little air around each chunk so no consonant is clipped
TAIL = 0.75               # the picture holds this long after the last word (end card)
# Two takes (22 Dec 2026): take 1 (3 Dec, vo/vo_raw.mp3, vo/words_el.json) for lines 2-10 and 12-15; take 2 (22 Dec,
# vo/take2_raw.mp3, vo/words_take2.json) for the new line 1 and line 11 (Ankenævnet), one request, Mads's yes 22 Dec.
# key: source take, chunks (raw start, raw end, pause AFTER the chunk; ffmpeg silencedetect -38 dB, d 0.12), word groups (spoken -> shown)
# The last chunk's pause is the pause after the line.
RAW = {
    'hook1': ('t2', [(0.000, 0.895, 0.20),    # "Lavt batteri."
                     (1.526, 2.836, 0.30),    # "Du slår mobildata fra." | a beat, then the stake
                     (3.379, 4.937, 0.15)],   # "Syv hundrede og halvtreds kroner." (same pause as before into line 2)
              [[0], [1], [2], [3], [4], [5], [6, 7, 8, 9], [10]]),   # "Syv hundrede og halvtreds kroner" -> "750 kr."
    'hook2': ('t1', [(3.612,  4.713, 0.42)], None),   # the rewind plays in this pause
    'crew':  ('t1', [(5.381,  7.461, 0.22)], None),
    'batt':  ('t1', [(7.948,  8.904, 0.22)], None),
    'swipe': ('t1', [(9.373, 11.256, 0.30)], None),
    'off':   ('t1', [(11.692, 13.484, 0.28)], None),
    'popup': ('t1', [(13.980, 16.817, 0.32)], None),
    'lost':  ('t1', [(17.251, 19.006, 0.30)], None),   # the route line stops; give it a beat before the moment
    'out':   ('t1', [(19.369, 21.372, 0.45)], None),   # THE moment: the longest pause, the silence after "Uden besked"
    'check': ('t1', [(21.800, 23.491, 0.38)], None),
    'klage': ('t2', [(5.530,  8.475, 0.22)], None),
    'terms': ('t1', [(27.233, 30.472, 0.25)], None),
    'lose':  ('t1', [(30.945, 31.467, 0.45)], None),   # let "Du taber." land
    'tip':   ('t1', [(31.939, 35.113, 0.30)], None),
    'send':  ('t1', [(35.490, 38.370, TAIL)], None),
}
# words of take 1 that the edit no longer uses (the old line 1 and line 11), skipped in its alignment
T1_OLD = {'hook1': 'Syv hundrede og halvtreds kroner for at slå mobildata fra.', 'klage': 'Du klager til klagenævnet for bus, tog og metro.'}
def load(f): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32)
AUD = {'t1': load('vo/vo_raw.mp3'), 't2': load('vo/take2_raw.mp3')}
EL = {'t1': json.load(open('vo/words_el.json')), 't2': json.load(open('vo/words_take2.json'))['words']}
WI = {'t1': 0, 't2': 0}
fade = int(0.008 * SR)
def stretch(x, tempo):
    p = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', f'atempo={tempo}', '-f', 'f32le', '-'], input=x.tobytes(), capture_output=True, check=True)
    return np.frombuffer(p.stdout, np.float32)

out = []; lines = []; words = []; t = 0.0; wi = 0
for n, (key, shown, spoken) in enumerate(LINES):
    src, chunks, groups = RAW[key]; a = AUD[src]; el = EL[src]
    if src == 't2' and key in T1_OLD: WI['t1'] += len(T1_OLD[key].split())   # skip the replaced words of take 1
    nsp = len(spoken.split())
    hw = el[WI[src]:WI[src] + nsp]; WI[src] += nsp
    assert [x['w'].strip('.,:?').lower() for x in hw] == [x.strip('.,:?').lower() for x in spoken.split()], (key, [x['w'] for x in hw])
    l_start = None; wt = []   # edited (start, end) per spoken word
    for c, (s, e, gap) in enumerate(chunks):
        s0, e0 = max(0.0, s - PRE), min(len(a) / SR, e + POST)
        seg = a[int(s0 * SR):int(e0 * SR)].copy()
        seg[:fade] *= np.linspace(0, 1, fade); seg[-fade:] *= np.linspace(1, 0, fade)
        seg = stretch(seg, TEMPO); dur = len(seg) / SR
        if l_start is None: l_start = t + PRE / TEMPO
        for x in hw:
            if s0 - 0.1 <= x['s'] <= e0 + 0.05:   # alignment starts can sit a hair before the silence edge
                wt.append((t + max(0.0, (x['s'] - s0) / TEMPO), t + min(dur, (min(x['e'], e) - s0) / TEMPO)))
        l_end = t + dur - POST / TEMPO
        out.append(seg); t += dur
        out.append(np.zeros(int(gap * SR), np.float32)); t += gap
    assert len(wt) == nsp, (key, len(wt), nsp)
    toks = shown.split()
    groups = groups or [[i] for i in range(nsp)]
    assert len(groups) == len(toks), (key, shown)
    for tok, g in zip(toks, groups):
        words.append({'line': n + 1, 'key': key, 'w': tok, 's': round(wt[g[0]][0], 3), 'e': round(wt[g[-1]][1], 3)})
    lines.append({'n': n + 1, 'key': key, 'start': round(l_start, 3), 'end': round(l_end, 3), 'shown': shown, 'spoken': spoken})
assert WI['t1'] == len(EL['t1']) and WI['t2'] == len(EL['t2']), WI
x = np.concatenate(out)
for name, extra in (('vo/vo.mp3', ['-c:a', 'libmp3lame', '-b:a', '192k']), ('vo/vo.wav', [])):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-ar', '48000', *extra, name], input=x.tobytes(), check=True)
json.dump({'file': 'vo.mp3', 'voice': 'ElevenLabs Isabella gIfqD5jrnhkFu8ENVbXC, eleven_v4: take 1 (3 Dec 2026) + take 2 (22 Dec 2026: new line 1, line 11 with Ankenævnet)', 'tempo': TEMPO, 'duration': round(t, 3), 'marks': {},
           'note': 'Times are in the edited audio (pauses and tempo set by tools/edit_vo.py). Word times come from the ElevenLabs alignment of the raw take, mapped through the edit.',
           'lines': lines, 'words': words}, open('vo/vo.json', 'w'), ensure_ascii=False, indent=1)
for l in lines: print(f"{l['n']:2d} {l['key']:6s} {l['start']:6.2f}-{l['end']:6.2f}  {l['shown']}")
print('duration', round(t, 2), 's')
