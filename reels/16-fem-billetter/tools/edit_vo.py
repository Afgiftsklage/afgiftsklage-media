# edit_vo.py : cut the one raw voice take into sentence chunks, set every pause by design, speed it up a touch,
# and write vo/vo.mp3 + vo/vo.json (line and word times in the EDITED audio). The picture is then built on these times.
# Why: the raw take had 15 pauses of about 0.45 s (7 s of air in 36 s). Pauses are a directing decision, not the voice model's.
# Usage: python3 tools/edit_vo.py      (reads vo/vo_raw.mp3 + vo/heard_raw.json from tools/words.py)
import json, subprocess
import numpy as np
SR = 44100
TEMPO = 1.08          # 8 % faster: a brisker read, still natural, saves 2.2 s
PRE, POST = 0.025, 0.05   # keep a little air around each chunk so no consonant is clipped
TAIL = 0.5            # picture holds this long after the last word
# raw start, raw end (from ffmpeg silencedetect -38 dB), pause AFTER the chunk in the edit (seconds), shown text, spoken text
CHUNKS = [
    (0.000,  2.201, 0.12, '3.000 kr. i kontrolafgift.',                  'Tre tusind kroner i kontrolafgift.'),
    (2.651,  4.521, 0.30, 'Og alle 5 billetter var betalt.',              'Og alle fem billetter var betalt.'),
    (5.169,  6.867, 0.12, 'I er 5, der skal med metroen.',                'I er fem, der skal med metroen.'),
    (7.369,  9.119, 0.20, 'Du køber billetterne i automaten.',            'Du køber billetterne i automaten.'),
    (9.607, 11.302, 0.40, 'Du tager billetten, og I stiger på.',          'Du tager billetten, og I stiger på.'),
    (11.838, 13.702, 0.15, 'Men automaten er ikke færdig.',               'Men automaten er ikke færdig.'),
    (14.102, 15.745, 0.70, 'Den printer 4 billetter mere.',               'Den printer fire billetter mere.'),
    (16.247, 17.275, 0.15, 'Så kommer kontrollen.',                       'Så kommer kontrollen.'),
    (17.744, 18.923, 0.15, 'Billetten gælder for én.',                    'Billetten gælder for én.'),
    (19.381, 21.134, 0.40, 'Det giver 4 kontrolafgifter.',                'Det giver fire kontrolafgifter.'),
    (21.586, 23.826, 0.15, 'Du klager og viser, at du har betalt.',       'Du klager og viser, at du har betalt.'),
    (24.262, 27.714, 0.25, 'Men en billet fra automaten gælder kun for den, der har den i hånden.', 'Men en billet fra automaten gælder kun for den, der har den i hånden.'),
    (28.115, 30.493, 0.40, 'Ankenævnet lod alle 4 afgifter stå.',         'Ankenævnet lod alle fire afgifter stå.'),
    (30.980, 32.422, 0.30, 'Tæl billetterne, før du går.',                'Tæl billetterne, før du går.'),
    (32.857, 36.047, TAIL, 'Send den til den, der altid køber billetter til hele flokken.', 'Send den til den, der altid køber billetter til hele flokken.'),
]
MERGE = {0: [[0, 1], [2], [3], [4]]}   # chunk 0: Whisper heard "3" + ".000" for the shown token "3.000"

raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', 'vo/vo_raw.mp3', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
a = np.frombuffer(raw, np.float32)
heard = json.load(open('vo/heard_raw.json'))
out = []; lines = []; words = []; t = 0.0
fade = int(0.008 * SR)
for n, (s, e, gap, shown, spoken) in enumerate(CHUNKS):
    s0, e0 = max(0.0, s - PRE), min(len(a) / SR, e + POST)
    seg = a[int(s0 * SR):int(e0 * SR)].copy()
    seg[:fade] *= np.linspace(0, 1, fade); seg[-fade:] *= np.linspace(1, 0, fade)
    dur = len(seg) / SR / TEMPO
    hw = [w for w in heard if s - 0.2 <= (w['s'] + w['e']) / 2 < e + 0.2]   # Whisper's word edges are loose: go by the middle of the word
    toks = shown.split()
    groups = MERGE.get(n) or [[i] for i in range(len(hw))]
    assert len(groups) == len(toks), (n, shown, [w['w'] for w in hw])
    for tok, g in zip(toks, groups):
        ws = max(0.0, (hw[g[0]]['s'] - s0) / TEMPO); we = min(dur, (hw[g[-1]]['e'] - s0) / TEMPO)
        words.append({'line': n + 1, 'w': tok, 's': round(t + ws, 3), 'e': round(t + we, 3)})
    lines.append({'n': n + 1, 'start': round(t + PRE / TEMPO, 3), 'end': round(t + dur - POST / TEMPO, 3), 'shown': shown, 'spoken': spoken})
    out.append(seg); out.append(np.zeros(int(gap * TEMPO * SR), np.float32))   # the pause is stretched back by the tempo step
    t += dur + gap
x = np.concatenate(out)
p = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', f'atempo={TEMPO}', '-ar', '48000', '-c:a', 'libmp3lame', '-b:a', '192k', 'vo/vo.mp3'], input=x.tobytes(), check=True)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', f'atempo={TEMPO}', '-ar', '48000', 'vo/vo.wav'], input=x.tobytes(), check=True)
json.dump({'file': 'vo.mp3', 'voice': 'ElevenLabs Isabella gIfqD5jrnhkFu8ENVbXC, eleven_v4, one take, 1 Dec 2026', 'tempo': TEMPO, 'duration': round(t, 3),
           'note': 'Times are in the edited audio (pauses set by tools/edit_vo.py). Word times come from faster-whisper on the raw take, mapped through the edit.',
           'lines': lines, 'words': words}, open('vo/vo.json', 'w'), ensure_ascii=False, indent=1)
for l in lines: print(f"{l['n']:2d} {l['start']:6.2f}-{l['end']:6.2f}  {l['shown']}")
print('duration', round(t, 2), 's')
