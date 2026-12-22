# edit_vo.py : cut the one raw voice take into its 16 lines, set every pause by design, speed the take up a touch,
# and write vo/vo.mp3 + vo/vo.wav + vo/vo.json (line and word times in the EDITED audio).
# Line edges are the take's silences (ffmpeg silencedetect -38 dB). Word times are ElevenLabs' own alignment of the
# take (vo/heard_raw.json), with sentence-final words clipped to where the silence starts.
# Usage: python3 tools/edit_vo.py
import json, subprocess, sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(__file__)); from lines import LINES
SR = 44100
TEMPO = 1.00              # natural speed (pro-look rebuild 10 Dec 2026: Mads finds 33 s too fast, a dense Reel ~36-40 s; Reel 19 runs 36.6 s)
PRE, POST = 0.025, 0.05
TAIL = 0.8
# key -> raw start, raw end, pause AFTER the line in the edit (s)[, source]. Source 'b' = the second take
# (22 Dec 2026, Mads's yes to the review: new opening + "Ankenævnet for Bus, Tog og Metro"), same voice and model.
RAW = {
    'hook1': (0.000, 1.670, 0.22, 'b'), 'hook2': (2.177, 2.914, 0.25, 'b'), 'hook3': (3.413, 4.716, 0.36, 'b'),
    'board': (5.287, 7.112, 0.16), 'driver': (7.646, 9.256, 0.12),
    'ticket': (9.762, 10.795, 0.30), 'change': (11.337, 12.174, 0.16), 'check': (12.631, 14.827, 0.24), 'adult': (15.480, 17.328, 0.42),
    'late': (17.832, 20.150, 0.12), 'gone': (20.650, 22.069, 0.40), 'naevn': (5.325, 8.556, 0.18, 'b'), 'two': (26.131, 29.039, 0.24),
    'three': (29.392, 31.854, 0.16), 'lose': (32.282, 32.830, 0.45), 'tip': (33.299, 35.011, 0.24), 'send': (35.401, 38.004, TAIL),
}
GAIN_B = 10 ** (-0.9 / 20)    # take b is 0.9 LU louder (-29.9 vs -30.8 LUFS integrated)
def load(f): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32)
SRC = {'a': (load('vo/vo_raw.mp3'), json.load(open('vo/heard_raw.json')), 1.0),
       'b': (load('vo/vo_raw2.mp3') * GAIN_B, json.load(open('vo/heard_raw2.json')), 1.0)}
fade = int(0.008 * SR)
def stretch(x, tempo):
    p = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', f'atempo={tempo}', '-f', 'f32le', '-'], input=x.tobytes(), capture_output=True, check=True)
    return np.frombuffer(p.stdout, np.float32)
out = []; lines = []; words = []; t = 0.0
for n, (key, shown, spoken, _) in enumerate(LINES):
    s, e, gap, src = (RAW[key] + ('a',))[:4]
    a, heard, _ = SRC[src]
    s0, e0 = max(0.0, s - PRE), min(len(a) / SR, e + POST)
    seg = a[int(s0 * SR):int(e0 * SR)].copy()
    seg[:fade] *= np.linspace(0, 1, fade); seg[-fade:] *= np.linspace(1, 0, fade)
    seg = stretch(seg, TEMPO); dur = len(seg) / SR
    hw = [w for w in heard if s - 0.1 <= w['s'] < e + 0.05]
    toks = shown.split()
    assert len(hw) == len(toks), (key, toks, [w['w'] for w in hw])
    for tok, h in zip(toks, hw):
        words.append({'line': n + 1, 'key': key, 'w': tok, 's': round(t + max(0, h['s'] - s0) / TEMPO, 3), 'e': round(t + min(e0, h['e']) - s0 if False else t + (min(e0, h['e']) - s0) / TEMPO, 3)})
    lines.append({'n': n + 1, 'key': key, 'start': round(t + PRE / TEMPO, 3), 'end': round(t + dur - POST / TEMPO, 3), 'shown': shown, 'spoken': spoken})
    out.append(seg); t += dur
    out.append(np.zeros(int(gap * SR), np.float32)); t += gap
x = np.concatenate(out)
for name, extra in (('vo/vo.mp3', ['-c:a', 'libmp3lame', '-b:a', '192k']), ('vo/vo.wav', [])):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-ar', '48000', *extra, name], input=x.tobytes(), check=True)
json.dump({'file': 'vo.mp3', 'voice': 'ElevenLabs Isabella gIfqD5jrnhkFu8ENVbXC, eleven_v4, take a 3 Dec 2026 + take b 22 Dec 2026 (hook1-3, naevn)', 'tempo': TEMPO, 'duration': round(t, 3), 'marks': {},
           'note': 'Times are in the edited audio (pauses and tempo set by tools/edit_vo.py). Word times come from the ElevenLabs alignment of the raw take, mapped through the edit.',
           'lines': lines, 'words': words}, open('vo/vo.json', 'w'), ensure_ascii=False, indent=1)
for l in lines: print(f"{l['n']:2d} {l['key']:6s} {l['start']:6.2f}-{l['end']:6.2f}  {l['shown']}")
print('duration', round(t, 2), 's')
