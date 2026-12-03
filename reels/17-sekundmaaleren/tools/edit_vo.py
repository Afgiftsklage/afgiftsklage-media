# edit_vo.py : cut the one raw voice take into chunks, put them in film order, set every pause by design, speed each
# chunk up a touch, and write vo/vo.mp3 + vo/vo.wav + vo/vo.json (line and word times in the EDITED audio).
# The picture and the sound are then built on these times (tools/timeline.py).
# New against Reel 16: chunks can be re-ordered and dropped, each chunk has its own tempo, and one pause is computed
# so that the word "fire" lands exactly 4.0 s after the bus leaves (the 4-second case plays in real time).
# Usage: python3 tools/edit_vo.py      (reads vo/vo_raw.mp3 + vo/heard_raw.json from tools/words.py)
import json, subprocess
import numpy as np
SR = 44100
TEMPO = 1.05              # Mads on the pace: 1.12 with short pauses (33 s) was too fast to take in, 1.0 with long pauses (45 s) dragged. This is the cut between them: about 40 s.
PRE, POST = 0.025, 0.05   # a little air around each chunk so no consonant is clipped
TAIL = 0.75               # picture holds this long after the last word
RUN_LEAD = 1.1            # "Han løb ..." starts this long BEFORE the bus leaves (T0): he runs while she says it
FIRE_AT = 3.87            # the chunk "4." starts this long after T0, so the word sits on the fourth tick (T0 + 4.0)
# key, raw start, raw end (ffmpeg silencedetect -38 dB), pause AFTER the chunk in the edit (s), shown text, spoken text, word groups (heard -> shown)
RAW = {
    'hook1': (0.000,  1.700, 0.15, '41 sekunder for sent.',            'Enogfyrre sekunder for sent.', None),
    'hook2': (2.193,  4.114, 0.28, '1.000 kr. i kontrolafgift.',       'Tusind kroner i kontrolafgift.', None),
    'ask':   (4.668,  6.062, 0.38, 'Hvor få sekunder skal der til?',   'Hvor få sekunder skal der til?', None),
    'board': (6.754,  7.665, 0.35, 'Du stiger på bussen.',             'Du stiger på bussen.', None),
    'leave': (8.293,  8.980, 0.35, 'Bussen kører.',                    'Bussen kører.', None),
    'swipe': (9.488, 11.247, 0.45, 'Først nu checker du ind i appen.', 'Først nu checker du ind i appen.', None),
    'n41':   (11.751, 12.395, 0.15, '41:',                             'Enogfyrre.', None),
    'r41':   (12.832, 14.444, 0.50, 'Han talte i telefon med sin mor.', 'Han talte i telefon med sin mor.', None),
    'n13':   (14.933, 15.326, 0.22, '13:',                             'Tretten.', None),
    'r13':   (15.706, 16.996, 0.50, 'Hun mente, hun havde nået det.',  'Hun mente, hun havde nået det.', None),
    'n8':    (17.424, 17.760, 0.22, '8:',                              'Otte.', None),
    'r8':    (18.148, 19.046, 0.50, 'En 16-årig.',                     'En sekstenårig.', [[0], [1, 2]]),
    'n6':    (19.481, 20.066, 0.22, '6:',                              'Seks.', None),
    'r6':    (20.399, 21.303, 0.50, 'Appen var langsom.',              'Appen var langsom.', None),
    'n4':    (21.805, 22.188, 0.50, '4.',                              'Fire.', None),
    'r4':    (22.477, 23.767, None, 'Han løb for at nå bussen.',       'Han løb for at nå bussen.', None),
    'five':  (24.217, 25.213, 0.20, '5 forklaringer.',                 'Fem forklaringer.', None),
    'stand': (25.607, 27.940, 0.45, 'Ankenævnet lod alle 5 afgifter stå.', 'Ankenævnet lod alle fem afgifter stå.', [[0, 1], [2], [3], [4], [5], [6]]),
    'field': (28.439, 32.613, 0.45, '63 af 216 sager i Ankenævnet handler om det samme.', 'Treogtres af to hundrede og seksten sager i Ankenævnet handler om det samme.', [[0], [1], [2], [3], [4], [5, 6], [7], [8], [9], [10]]),
    'tip':   (33.009, 34.974, 0.35, 'Check ind i appen, før du stiger på.', 'Check ind i appen, før du stiger på.', None),
    'send':  (35.450, 38.194, TAIL, 'Send den til en, der først checker ind, når bussen kører.', 'Send den til en, der først checker ind, når bussen kører.', None),
}
# film order. Every chunk of the take is used.
# 'r4' comes BEFORE 'n4': she says why he was late while he runs, then the dial counts 1, 2, 3 in silence and she says "fire" on the fourth tick.
ORDER = ['hook1', 'hook2', 'ask', 'board', 'leave', 'swipe', 'n41', 'r41', 'n13', 'r13', 'n8', 'r8', 'n6', 'r6', 'r4', 'n4', 'five', 'stand', 'field', 'tip', 'send']
TEMPI = {'field': 1.08}   # the longest line was read slowest

raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', 'vo/vo_raw.mp3', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
a = np.frombuffer(raw, np.float32)
heard = json.load(open('vo/heard_raw.json'))
fade = int(0.008 * SR)
def stretch(x, tempo):
    p = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', f'atempo={tempo}', '-f', 'f32le', '-'], input=x.tobytes(), capture_output=True, check=True)
    return np.frombuffer(p.stdout, np.float32)

out = []; lines = []; words = []; t = 0.0; marks = {}
for n, key in enumerate(ORDER):
    s, e, gap, shown, spoken, groups = RAW[key]
    tempo = TEMPI.get(key, TEMPO)
    s0, e0 = max(0.0, s - PRE), min(len(a) / SR, e + POST)
    seg = a[int(s0 * SR):int(e0 * SR)].copy()
    seg[:fade] *= np.linspace(0, 1, fade); seg[-fade:] *= np.linspace(1, 0, fade)
    seg = stretch(seg, tempo); dur = len(seg) / SR
    if key == 'n4':                                   # place "fire" on the fourth tick
        want = marks['T0'] + FIRE_AT
        assert want >= t, ('the run line is too long for the count', want, t)
        out.append(np.zeros(int((want - t) * SR), np.float32)); t = want
    hw = [w for w in heard if s - 0.2 <= (w['s'] + w['e']) / 2 < e + 0.2]   # Whisper's word edges are loose: go by the middle of the word
    toks = shown.split()
    groups = groups or [[i] for i in range(len(hw))]
    assert len(groups) == len(toks), (key, shown, [w['w'] for w in hw])
    for tok, g in zip(toks, groups):
        ws = max(0.0, (hw[g[0]]['s'] - s0) / tempo); we = min(dur, (hw[g[-1]]['e'] - s0) / tempo)
        words.append({'line': n + 1, 'key': key, 'w': tok, 's': round(t + ws, 3), 'e': round(t + we, 3)})
    lines.append({'n': n + 1, 'key': key, 'start': round(t + PRE / tempo, 3), 'end': round(t + dur - POST / tempo, 3), 'shown': shown, 'spoken': spoken})
    if key == 'r4': marks['T0'] = round(t + RUN_LEAD, 3)
    out.append(seg); t += dur
    if gap is not None: out.append(np.zeros(int(gap * SR), np.float32)); t += gap
x = np.concatenate(out)
for name, extra in (('vo/vo.mp3', ['-c:a', 'libmp3lame', '-b:a', '192k']), ('vo/vo.wav', [])):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-ar', '48000', *extra, name], input=x.tobytes(), check=True)
json.dump({'file': 'vo.mp3', 'voice': 'ElevenLabs Isabella gIfqD5jrnhkFu8ENVbXC, eleven_v4, one take, 1 Dec 2026', 'tempo': TEMPO, 'duration': round(t, 3), 'marks': marks,
           'note': 'Times are in the edited audio (order, pauses and tempo set by tools/edit_vo.py). Word times come from faster-whisper on the raw take, mapped through the edit.',
           'lines': lines, 'words': words}, open('vo/vo.json', 'w'), ensure_ascii=False, indent=1)
for l in lines: print(f"{l['n']:2d} {l['key']:6s} {l['start']:6.2f}-{l['end']:6.2f}  {l['shown']}")
print('T0', marks['T0'], 'duration', round(t, 2), 's')
