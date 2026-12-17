# edit_vo.py : cut the one raw voice take into one chunk per line, set every pause by design, speed it up a touch,
# and write vo/vo.mp3 + vo/vo.wav + vo/vo.json (line and word times in the EDITED audio). The picture is built on these.
# Line edges come from the waveform (ffmpeg silencedetect -38 dB, 0.12 s); word times from ElevenLabs' own
# alignment (vo/el_words.json), which is tighter than Whisper's. Whisper (vo/heard_raw.json) was only used to check
# that every line was spoken as written.
# Usage: python3 tools/edit_vo.py
import json, subprocess, sys
import numpy as np
sys.path.insert(0, 'tools'); from script import LINES
SR = 44100
TEMPO = 1.05          # 5 % faster: Mads's pace for Reel 17 cut 3 ("that is great")
PRE, POST = 0.03, 0.06
TAIL = 1.5
# raw start, raw end (silencedetect), pause AFTER the chunk in the edit (seconds)
CUTS = [
    (0.000,  2.702, 0.15),   # 750 kr. i kontrolafgift.
    (3.232,  5.125, 0.30),   # For et rødt +1, der manglede.        (rewind in this pause)
    (5.722,  7.350, 0.12),   # I er to, der skal med metroen.
    (7.890, 10.570, 0.45),   # I går checkede du jer begge ind. Med +1.   (the swipe lands in this pause)
    (11.072, 13.507, 0.15),  # I dag swiper du bare. Appen husker det vel.
    (13.970, 16.528, 0.45),  # Men +1 nulstilles, hver gang du checker ud.  (the turn of the story)
    (16.973, 17.994, 0.12),  # Så kommer kontrollen.
    (18.406, 20.128, 0.12),  # Appen viser kun én rejsende.
    (20.525, 22.354, 0.35),  # 750 kr. til hende.
    (22.740, 25.826, 0.15),  # I klager. Metro bekræfter selv, at I var to i går.
    (26.177, 30.023, 0.20),  # Men klagenævnet siger: ...
    (30.381, 32.612, 0.35),  # Det endte 3 mod 2. Hun tabte.
    (32.989, 35.113, 0.25),  # Kig efter +1, før du swiper.
    (35.481, 37.984, TAIL),  # Send den til den, der altid checker ind for jer begge.
]
assert len(CUTS) == len(LINES)
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', 'vo/vo_raw.mp3', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
a = np.frombuffer(raw, np.float32)
el = json.load(open('vo/el_words.json'))
out = []; lines = []; words = []; t = 0.0
fade = int(0.008 * SR)
for n, ((s, e, gap), (shown, spoken)) in enumerate(zip(CUTS, LINES)):
    s0, e0 = max(0.0, s - PRE), min(len(a) / SR, e + POST)
    seg = a[int(s0 * SR):int(e0 * SR)].copy()
    seg[:fade] *= np.linspace(0, 1, fade); seg[-fade:] *= np.linspace(1, 0, fade)
    dur = len(seg) / SR / TEMPO
    hw = [w for w in el if s - 0.1 <= w['s'] < e + 0.05]
    toks = shown.split()
    # one shown token can be several spoken words: "750" = syv hundrede og halvtreds, "+1" = plus ét
    span = lambda tok: 4 if tok.startswith('750') else 2 if tok.startswith('+1') else 1
    g = []; i = 0
    for tok in toks: g.append(list(range(i, i + span(tok)))); i += span(tok)
    assert i == len(hw), (n, toks, [w['w'] for w in hw])
    assert len(g) == len(toks), (n, toks, [w['w'] for w in hw])
    for tok, gi in zip(toks, g):
        ws = max(0.0, (hw[gi[0]]['s'] - s0) / TEMPO); we = min(dur, (min(hw[gi[-1]]['e'], e) - s0) / TEMPO)
        words.append({'line': n + 1, 'w': tok, 's': round(t + ws, 3), 'e': round(t + we, 3)})
    lines.append({'n': n + 1, 'start': round(t + PRE / TEMPO, 3), 'end': round(t + dur - POST / TEMPO, 3), 'shown': shown, 'spoken': spoken})
    out.append(seg); out.append(np.zeros(int(gap * TEMPO * SR), np.float32))
    t += dur + gap
x = np.concatenate(out)
for f, extra in (('vo/vo.mp3', ['-c:a', 'libmp3lame', '-b:a', '192k']), ('vo/vo.wav', [])):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', f'atempo={TEMPO}', '-ar', '48000', *extra, f], input=x.tobytes(), check=True)
json.dump({'file': 'vo.mp3', 'voice': 'ElevenLabs Isabella gIfqD5jrnhkFu8ENVbXC, eleven_v4, one take, 3 Dec 2026', 'tempo': TEMPO, 'duration': round(t, 3),
           'note': 'Times are in the edited audio (pauses set by tools/edit_vo.py). Word times come from the ElevenLabs alignment of the raw take, mapped through the edit.',
           'lines': lines, 'words': words}, open('vo/vo.json', 'w'), ensure_ascii=False, indent=1)
for l in lines: print(f"{l['n']:2d} {l['start']:6.2f}-{l['end']:6.2f}  {l['shown']}")
print('duration', round(t, 2), 's')
