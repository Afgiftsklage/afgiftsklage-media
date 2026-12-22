# edit_vo.py : cut the one raw voice take into sentence chunks, set every pause by design, speed it up a touch,
# and write vo/vo.mp3 + vo/vo.json (line and word times in the EDITED audio). The picture is then built on these times.
# Word times come from ElevenLabs' own alignment of the script (vo/el_words.json), not from Whisper: Whisper heard
# "850" as "150" and "notatet" as "notalet", so it is used only as a check (vo/heard_raw.json).
# Usage: python3 tools/edit_vo.py
import json, subprocess
import numpy as np
SR = 44100
TEMPO = 1.04          # 4 % faster: brisk, still natural
PRE, POST = 0.025, 0.05   # keep a little air around each chunk so no consonant is clipped
TAIL = 0.6            # picture holds this long after the last word
# raw start, raw end (ffmpeg silencedetect -38 dB), pause AFTER the chunk in the edit (seconds), shown text, spoken text
CHUNKS = [
    (0.000,  2.676, 0.30, 'Toget fløjter. Du er ikke checket ind.',    'Toget fløjter. Du er ikke checket ind.', 'line0'),
    (0.000,  1.637, 0.10, '850 kr.',                                   'Otte hundrede og halvtreds kroner.'),
    (2.281,  4.335, 0.28, 'Fordi du troede, kontrolløren sagde ja.',   'Fordi du troede, kontrolløren sagde ja.'),
    (4.853,  6.321, 0.42, 'Kontrolløren skrev noget andet.',           'Kontrolløren skrev noget andet.'),
    (6.856,  8.370, 0.14, 'Du stiger på toget i Haslev.',              'Du stiger på toget i Haslev.'),
    (8.727, 11.237, 0.16, 'Så husker du: Kortet er ikke checket ind.', 'Så husker du: Kortet er ikke checket ind.'),
    (11.734, 13.757, 0.14, 'Du springer ud igen og vifter med kortet.', 'Du springer ud igen og vifter med kortet.'),
    (14.132, 16.737, 0.14, 'Kontrolløren fløjter og råber noget, du ikke kan høre.', 'Kontrolløren fløjter og råber noget, du ikke kan høre.'),
    (17.173, 18.819, 0.62, 'Du tror, det er et ja, og hopper på.',      'Du tror, det er et ja, og hopper på.'),
    (0.094,  3.213, 0.30, 'Du klager til Ankenævnet for Bus, Tog og Metro.', 'Du klager til Ankenævnet for Bus, Tog og Metro.', 'line9'),
    (22.603, 25.050, 0.24, 'Men i notatet står du i døren og går ind.', 'Men i notatet står du i døren og går ind.'),
    (25.587, 27.061, 0.30, 'Det blev skrevet minutter efter.',          'Det blev skrevet minutter efter.'),
    (27.522, 28.806, 0.16, 'Dit ord mod notatet.',                      'Dit ord mod notatet.'),
    (29.253, 30.955, 0.36, 'I den her sag vandt notatet.',              'I den her sag vandt notatet.'),
    (0.116,  2.515, 0.30, 'Hørte du ikke et ja? Så tag næste tog.',    'Hørte du ikke et ja? Så tag næste tog.', 'line12'),
    (33.811, 36.859, TAIL, 'Send den til den, der altid når toget i sidste sekund.', 'Send den til den, der altid når toget i sidste sekund.'),
]
MERGE = {1: [[0, 1, 2, 3], [4]]}   # chunk 1: "Otte hundrede og halvtreds" is shown as "850"

# Line 12 was rewritten on 8 Dec 2026 (Mads: "Hørte du ikke et ja? Så tag næste tog.", so the end answers the hook).
# It is ONE new take of that line alone (vo/vo_line12.mp3, same voice and model), levelled to the main take.
# Line 9 got the same treatment on 10 Dec 2026: the board's real name is "Ankenævnet for Bus, Tog og Metro" (the main
# take said "klagenævnet"); one new take, vo/vo_line9.mp3.
# A new FIRST line on 22 Dec 2026 (Mads, "yes to all changes" on the 22 Dec review): "Toget fløjter. Du er ikke checket
# ind." opens on the moment instead of the bare amount; one take, vo/vo_line0.mp3 (Whisper: word for word).
def load(f, gain_db=0.0):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(r, np.float32) * np.float32(10 ** (gain_db / 20))
SRC = {'raw': (load('vo/vo_raw.mp3'), json.load(open('vo/el_words.json'))),
       'line0': (load('vo/vo_line0.mp3'), json.load(open('vo/el_words_line0.json'))),             # -29.5 LUFS, as the main take
       'line12': (load('vo/vo_line12.mp3', -0.7), json.load(open('vo/el_words_line12.json'))),   # -0.7 dB: -28.3 -> -29.0 LUFS, as the old line 12
       'line9': (load('vo/vo_line9.mp3', 1.9), json.load(open('vo/el_words_line9.json')))}       # +1.9 dB: -31.4 -> -29.5 LUFS, as the old line 9
out = []; lines = []; words = []; t = 0.0
fade = int(0.008 * SR)
for n, (s, e, gap, shown, spoken, *src) in enumerate(CHUNKS):
    a, heard = SRC[src[0] if src else 'raw']
    s0, e0 = max(0.0, s - PRE), min(len(a) / SR, e + POST)
    seg = a[int(s0 * SR):int(e0 * SR)].copy()
    seg[:fade] *= np.linspace(0, 1, fade); seg[-fade:] *= np.linspace(1, 0, fade)
    dur = len(seg) / SR / TEMPO
    hw = [w for w in heard if s - 0.15 <= w['s'] < e + 0.05]   # by word START: ElevenLabs' word ends run long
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
json.dump({'file': 'vo.mp3', 'voice': 'ElevenLabs Isabella gIfqD5jrnhkFu8ENVbXC, eleven_v4, one take 3 Dec 2026; line 12 one new take 8 Dec 2026; line 9 one new take 10 Dec 2026 (Ankenævnet); new first line one take 22 Dec 2026', 'tempo': TEMPO, 'duration': round(t, 3),
           'note': 'Times are in the edited audio (pauses set by tools/edit_vo.py). Word times come from the ElevenLabs alignment of the raw take, mapped through the edit.',
           'lines': lines, 'words': words}, open('vo/vo.json', 'w'), ensure_ascii=False, indent=1)
for l in lines: print(f"{l['n']:2d} {l['start']:6.2f}-{l['end']:6.2f}  {l['shown']}")
print('duration', round(t, 2), 's')
