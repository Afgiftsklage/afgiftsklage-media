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
# key: raw start, raw end (ffmpeg silencedetect -38 dB, d 0.12), pause AFTER the line in the edit (s), word groups (spoken -> shown)
RAW = {
    'hook1': (0.000,  3.147, 0.15, [[0, 1, 2, 3], [4], [5], [6], [7], [8], [9]]),   # "Syv hundrede og halvtreds kroner" -> "750 kr."
    'hook2': (3.612,  4.713, 0.42, None),   # the rewind plays in this pause
    'crew':  (5.381,  7.461, 0.22, None),
    'batt':  (7.948,  8.904, 0.22, None),
    'swipe': (9.373, 11.256, 0.30, None),
    'off':   (11.692, 13.484, 0.28, None),
    'popup': (13.980, 16.817, 0.32, None),
    'lost':  (17.251, 19.006, 0.30, None),   # the route line stops; give it a beat before the moment
    'out':   (19.369, 21.372, 0.45, None),   # THE moment: the longest pause, the silence after "Uden besked"
    'check': (21.800, 23.491, 0.38, None),
    'klage': (23.989, 26.858, 0.22, None),
    'terms': (27.233, 30.472, 0.25, None),
    'lose':  (30.945, 31.467, 0.45, None),   # let "Du taber." land
    'tip':   (31.939, 35.113, 0.30, None),
    'send':  (35.490, 38.370, TAIL, None),
}
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', 'vo/vo_raw.mp3', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
a = np.frombuffer(raw, np.float32)
el = json.load(open('vo/words_el.json'))
fade = int(0.008 * SR)
def stretch(x, tempo):
    p = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', f'atempo={tempo}', '-f', 'f32le', '-'], input=x.tobytes(), capture_output=True, check=True)
    return np.frombuffer(p.stdout, np.float32)

out = []; lines = []; words = []; t = 0.0; wi = 0
for n, (key, shown, spoken) in enumerate(LINES):
    s, e, gap, groups = RAW[key]
    s0, e0 = max(0.0, s - PRE), min(len(a) / SR, e + POST)
    seg = a[int(s0 * SR):int(e0 * SR)].copy()
    seg[:fade] *= np.linspace(0, 1, fade); seg[-fade:] *= np.linspace(1, 0, fade)
    seg = stretch(seg, TEMPO); dur = len(seg) / SR
    nsp = len(spoken.split())
    hw = el[wi:wi + nsp]; wi += nsp
    assert [x['w'].strip('.,:?').lower() for x in hw] == [x.strip('.,:?').lower() for x in spoken.split()], (key, [x['w'] for x in hw])
    toks = shown.split()
    groups = groups or [[i] for i in range(nsp)]
    assert len(groups) == len(toks), (key, shown)
    for tok, g in zip(toks, groups):
        ws = max(0.0, (hw[g[0]]['s'] - s0) / TEMPO); we = min(dur, (min(hw[g[-1]]['e'], e) - s0) / TEMPO)
        words.append({'line': n + 1, 'key': key, 'w': tok, 's': round(t + ws, 3), 'e': round(t + we, 3)})
    lines.append({'n': n + 1, 'key': key, 'start': round(t + PRE / TEMPO, 3), 'end': round(t + dur - POST / TEMPO, 3), 'shown': shown, 'spoken': spoken})
    out.append(seg); t += dur
    out.append(np.zeros(int(gap * SR), np.float32)); t += gap
assert wi == len(el)
x = np.concatenate(out)
for name, extra in (('vo/vo.mp3', ['-c:a', 'libmp3lame', '-b:a', '192k']), ('vo/vo.wav', [])):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-ar', '48000', *extra, name], input=x.tobytes(), check=True)
json.dump({'file': 'vo.mp3', 'voice': 'ElevenLabs Isabella gIfqD5jrnhkFu8ENVbXC, eleven_v4, one take, 3 Dec 2026', 'tempo': TEMPO, 'duration': round(t, 3), 'marks': {},
           'note': 'Times are in the edited audio (pauses and tempo set by tools/edit_vo.py). Word times come from the ElevenLabs alignment of the raw take, mapped through the edit.',
           'lines': lines, 'words': words}, open('vo/vo.json', 'w'), ensure_ascii=False, indent=1)
for l in lines: print(f"{l['n']:2d} {l['key']:6s} {l['start']:6.2f}-{l['end']:6.2f}  {l['shown']}")
print('duration', round(t, 2), 's')
