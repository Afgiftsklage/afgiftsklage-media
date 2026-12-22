# edit_vo.py : cut the one raw voice take into its 22 chunks, set every pause by design, speed the take up a touch,
# and write vo/vo.mp3 + vo/vo.wav + vo/vo.json (line and word times in the EDITED audio).
# The picture and the sound are then built on these times (tools/timeline.py). Same tool as Reel 17, without the
# real-time count. Usage: python3 tools/edit_vo.py   (reads vo/vo_raw.mp3 + vo/heard_raw.json from tools/words.py)
import json, subprocess
import numpy as np
SR = 44100
TEMPO = 1.00             # as recorded (Mads 22 Dec 2026: "yes to all changes" in the video review; was 1.08, the pickup 1.12)
PRE, POST = 0.025, 0.05   # a little air around each chunk so no consonant is clipped
TAIL = 1.05               # picture holds this long after the last word (the end card needs a moment)
# key, raw start, raw end (ffmpeg silencedetect -38 dB), pause AFTER the chunk in the edit (s), shown text, spoken text, word groups (heard -> shown)
RAW = {
    # the new hook (Mads 22 Dec 2026, review A1): one new take of the three sentences, vo/hook_take.mp3 (see PICKUP);
    # it replaces "500 kr. i kontrolafgift. For en lille hund. Og den havde sin egen taske med."
    'hook1':    (0.0,    0.956, 0.30, 'Kontrollen kommer.',                     'Kontrollen kommer.', None),
    'hook2':    (1.475,  2.742, 0.30, 'Du tager hunden op af tasken.',          'Du tager hunden op af tasken.', None),
    'hook3':    (3.402,  5.034, 0.40, '500 kr. i kontrolafgift.',               'Fem hundrede kroner i kontrolafgift.', None),
    'board':    (6.035,  8.072, 0.22, 'Du stiger på bussen med hunden i tasken.', 'Du stiger på bussen med hunden i tasken.', None),
    'free':     (8.527, 10.557, 0.24, 'Små hunde i taske kører gratis.',        'Små hunde i taske kører gratis.', None),
    'lap':      (11.036, 12.376, 0.30, 'Tasken ligger på dit skød.',            'Tasken ligger på dit skød.', None),
    'check':    (12.852, 13.888, 0.50, 'Så kommer kontrollen.',                 'Så kommer kontrollen.', None),
    'uneasy':   (14.401, 15.323, 0.12, 'Hunden bliver urolig.',                 'Hunden bliver urolig.', None),
    'up':       (15.710, 16.215, 0.32, 'Du tager den op.',                      'Du tager den op.', None),
    'photo':    (16.721, 18.154, 0.42, 'Kontrolløren tager et billede.',        'Kontrolløren tager et billede.', None),
    'sits':     (18.640, 19.905, 0.12, 'Hunden sidder på dit skød.',            'Hunden sidder på dit skød.', None),
    'notbag':   (20.245, 21.103, 0.36, 'Ikke i tasken.',                        'Ikke i tasken.', None),
    'child':    (21.534, 23.506, 0.14, 'Uden taske skal hunden have børnebillet.', 'Uden taske skal hunden have børnebillet.', None),
    'amount':   (23.992, 24.807, 0.42, '500 kr.',                               'Fem hundrede kroner.', None),
    'complain': (25.219, 25.770, 0.10, 'Du klager:',                            'Du klager:', None),
    'claim':    (26.102, 27.832, 0.40, 'Den var kun ude under kontrollen.',     'Den var kun ude under kontrollen.', None),
    'board2':   (0.0,     2.661, 0.12, 'Ankenævnet for bus, tog og metro:',     'Ankenævnet for bus, tog og metro:', None),   # from the pickup, see PICKUP
    'rule':     (30.769, 32.340, 0.12, 'Tasken gælder hele turen.',             'Tasken gælder hele turen.', None),
    'also':     (32.665, 33.757, 0.32, 'Også under kontrollen.',                'Også under kontrollen.', None),
    'lost':     (34.164, 34.716, 0.40, 'Du tabte.',                             'Du tabte.', None),
    'tip':      (35.160, 36.812, 0.30, 'Hunden bliver i tasken, til I står af.', 'Hunden bliver i tasken, til I står af.', None),
    'send':     (37.312, 39.771, TAIL, 'Send den til en, der altid har hunden med i bussen.', 'Send den til en, der altid har hunden med i bussen.', None),
}
ORDER = list(RAW)          # film order = script order; every chunk of the take is used
TEMPI = {}
# Pickups: a line replaced by a later single take (raw times above are then in the pickup file).
# board2: the take said "Klagenævnet"; the board is "Ankenævnet for Bus, Tog og Metro" (Mads chose a new take of
# this one line, 10 Dec 2026). The pickup is slower than the take, so the pause after "bus," is shortened
# (cut = raw span removed), it runs at 1.12, and it is levelled to the old chunk's loudness. Later lines move ~0.25 s.
PICKUP = {'board2': {'file': 'vo/pickup_board2.mp3', 'words': 'vo/pickup_board2.json', 'cut': (1.45, 1.575), 'tempo': 1.04,
                     'match': (28.240, 30.418)}}       # 1.04 (22 Dec: at most 4 % faster, Mads); was 1.12
# the hook take (22 Dec 2026): no cut, as recorded, levelled to the old hook chunk's loudness
for k_ in ('hook1', 'hook2', 'hook3'):
    PICKUP[k_] = {'file': 'vo/hook_take.mp3', 'words': 'vo/hook_take.json', 'cut': (0.0, 0.0), 'tempo': TEMPO, 'match': (0.146, 2.058)}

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
    src, hrd = a, heard
    if key in PICKUP:
        pk = PICKUP[key]; tempo = pk['tempo']
        pr = subprocess.run(['ffmpeg', '-v', 'error', '-i', pk['file'], '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
        src = np.frombuffer(pr, np.float32).copy(); c0, c1 = pk['cut']
        src = np.concatenate([src[:int(c0 * SR)], src[int(c1 * SR):]])
        cl = c1 - c0; mv = lambda x: x if x <= c0 else (c0 if x < c1 else x - cl)
        wj = json.load(open(pk['words'])); wj = wj['words'] if isinstance(wj, dict) else wj
        hrd = [{'w': w['w'], 's': mv(w['s']), 'e': mv(w['e'])} for w in wj]
        e = mv(e)
        m0, m1 = pk['match']; old = a[int(m0 * SR):int(m1 * SR)]
        rms = lambda x: float(np.sqrt(np.mean(x.astype(np.float64) ** 2)))
        src = src * (rms(old) / max(1e-9, rms(src[:int(e * SR)])))
    s0, e0 = max(0.0, s - PRE), min(len(src) / SR, e + POST)
    seg = src[int(s0 * SR):int(e0 * SR)].copy()
    seg[:fade] *= np.linspace(0, 1, fade); seg[-fade:] *= np.linspace(1, 0, fade)
    seg = stretch(seg, tempo); dur = len(seg) / SR
    hw = [w for w in hrd if s - 0.2 <= (w['s'] + w['e']) / 2 < e + 0.2]   # Whisper's word edges are loose: go by the middle of the word
    toks = shown.split()
    groups = groups or [[i] for i in range(len(hw))]
    assert len(groups) == len(toks), (key, shown, [w['w'] for w in hw])
    for tok, g in zip(toks, groups):
        ws = max(0.0, (hw[g[0]]['s'] - s0) / tempo); we = min(dur, (hw[g[-1]]['e'] - s0) / tempo)
        words.append({'line': n + 1, 'key': key, 'w': tok, 's': round(t + ws, 3), 'e': round(t + we, 3)})
    lines.append({'n': n + 1, 'key': key, 'start': round(t + PRE / tempo, 3), 'end': round(t + dur - POST / tempo, 3), 'shown': shown, 'spoken': spoken})
    out.append(seg); t += dur
    if gap is not None: out.append(np.zeros(int(gap * SR), np.float32)); t += gap
x = np.concatenate(out)
for name, extra in (('vo/vo.mp3', ['-c:a', 'libmp3lame', '-b:a', '192k']), ('vo/vo.wav', [])):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-ar', '48000', *extra, name], input=x.tobytes(), check=True)
json.dump({'file': 'vo.mp3', 'voice': 'ElevenLabs Isabella gIfqD5jrnhkFu8ENVbXC, eleven_v4, one take 3 Dec 2026 + pickup for line board2 10 Dec 2026 + new hook take 22 Dec 2026', 'tempo': TEMPO, 'duration': round(t, 3), 'marks': marks,
           'note': 'Times are in the edited audio (order, pauses and tempo set by tools/edit_vo.py). Word times come from faster-whisper on the raw take, mapped through the edit.',
           'lines': lines, 'words': words}, open('vo/vo.json', 'w'), ensure_ascii=False, indent=1)
for l in lines: print(f"{l['n']:2d} {l['key']:6s} {l['start']:6.2f}-{l['end']:6.2f}  {l['shown']}")
print('duration', round(t, 2), 's')
