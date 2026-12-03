# edit_vo.py : cut the one raw voice take into its 12 lines, set every pause by design (the pause column of
# tools/script.py), speed the voice up a touch, and write vo/vo.mp3 + vo/vo.wav + vo/vo.json (line and word times in
# the EDITED audio). The picture and the sound are then built on these times (tools/timeline.py).
# Usage: python3 tools/edit_vo.py      (reads vo/vo_raw.mp3 + vo/heard_raw.json from tools/words.py)
import json, subprocess, sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from script import LINES
SR = 44100
TEMPO = 1.03              # Mads: at most about 5 % faster. The take is already tight (36.3 s raw), so only a touch.
PRE, POST = 0.025, 0.05   # a little air around each chunk so no consonant is clipped
# raw start, raw end of each line in the take (ffmpeg silencedetect -38 dB, d 0.1). Pauses INSIDE a line (the full stop
# in 'expired', 'days', 'fixed') stay as she read them.
RAW = {
    'hook1':    (0.000,  1.881),
    'hook2':    (2.260,  4.207),
    'board':    (4.921,  6.420),
    'expired':  (7.023, 10.243),
    'control':  (10.746, 12.615),
    'plastic':  (13.062, 15.388),
    'days':     (15.771, 18.971),
    'complain': (19.436, 22.289),
    'fixed':    (22.716, 25.876),
    'rule':     (26.319, 30.027),
    'tip':      (30.526, 32.890),
    'send':     (33.401, 36.126),
}
# heard words -> shown words, where Whisper splits differently ("7 .40" is one shown word, "7.40")
GROUPS = {'control': [[0], [1, 2], [3], [4]]}
# a pause INSIDE a line set by design: key -> (raw silence start, raw silence end, new length). 'days' is the moment:
# the envelope hops through the dark days while she pauses between "14 dage." and "Det gælder først ...".
INNER = {'days': (16.874, 17.2215, 0.75)}
TEMPI = {'days': 1.0}     # the moment line at her own pace

raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', 'vo/vo_raw.mp3', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
a = np.frombuffer(raw, np.float32)
heard = json.load(open('vo/heard_raw.json'))
fade = int(0.008 * SR)
def stretch(x, tempo):
    if abs(tempo - 1) < 1e-6: return x
    p = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', f'atempo={tempo}', '-f', 'f32le', '-'], input=x.tobytes(), capture_output=True, check=True)
    return np.frombuffer(p.stdout, np.float32)

out = []; lines = []; words = []; t = 0.0
for n, (key, shown, spoken, gap) in enumerate(LINES):
    s, e = RAW[key]
    s0, e0 = max(0.0, s - PRE), min(len(a) / SR, e + POST)
    tempo = TEMPI.get(key, TEMPO)
    seg = a[int(s0 * SR):int(e0 * SR)].copy()
    tmap = lambda r: (r - s0) / tempo                     # raw time -> seconds into the edited chunk
    if key in INNER:
        a1, b1, g1 = INNER[key]
        seg = np.concatenate([a[int(s0 * SR):int(a1 * SR)], np.zeros(int(g1 * tempo * SR), np.float32), a[int(b1 * SR):int(e0 * SR)]])
        tmap = lambda r, a1=a1, b1=b1, g1=g1: ((r - s0) if r < a1 else (a1 - s0) + g1 * tempo + (r - b1)) / tempo
    seg[:fade] *= np.linspace(0, 1, fade); seg[-fade:] *= np.linspace(1, 0, fade)
    seg = stretch(seg, tempo); dur = len(seg) / SR
    hw = [w for w in heard if s - 0.2 <= (w['s'] + w['e']) / 2 < e + 0.2]   # Whisper's word edges are loose: go by the middle of the word
    toks = shown.split()
    groups = GROUPS.get(key) or [[i] for i in range(len(hw))]
    assert len(groups) == len(toks), (key, shown, [w['w'] for w in hw])
    for tok, g in zip(toks, groups):
        ws = max(0.0, tmap(hw[g[0]]['s'])); we = min(dur, tmap(hw[g[-1]]['e']))
        words.append({'line': n + 1, 'key': key, 'w': tok, 's': round(t + ws, 3), 'e': round(t + we, 3)})
    lines.append({'n': n + 1, 'key': key, 'start': round(t + PRE / tempo, 3), 'end': round(t + dur - POST / tempo, 3), 'shown': shown, 'spoken': spoken})
    out.append(seg); t += dur
    out.append(np.zeros(int(gap * SR), np.float32)); t += gap
x = np.concatenate(out)
for name, extra in (('vo/vo.mp3', ['-c:a', 'libmp3lame', '-b:a', '192k']), ('vo/vo.wav', [])):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-ar', '48000', *extra, name], input=x.tobytes(), check=True)
json.dump({'file': 'vo.mp3', 'voice': 'ElevenLabs Isabella gIfqD5jrnhkFu8ENVbXC, eleven_v4, one take, 3 Dec 2026', 'tempo': TEMPO, 'duration': round(t, 3), 'marks': {},
           'note': 'Times are in the edited audio (pauses and tempo set by tools/edit_vo.py). Word times come from faster-whisper on the raw take, mapped through the edit.',
           'lines': lines, 'words': words}, open('vo/vo.json', 'w'), ensure_ascii=False, indent=1)
for l in lines: print(f"{l['n']:2d} {l['key']:8s} {l['start']:6.2f}-{l['end']:6.2f}  {l['shown']}")
print('duration', round(t, 2), 's')
