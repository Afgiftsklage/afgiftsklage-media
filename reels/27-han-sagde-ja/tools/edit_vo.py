# edit_vo.py : cut the one raw voice take into sentence chunks, set every pause by design, speed it up a touch,
# and write vo/vo.mp3 + vo/vo.json (line and word times in the EDITED audio). The picture is then built on these times.
# Why: the raw take leaves pauses where the model wants them. Pauses are a directing decision, not the voice model's.
# Usage: python3 tools/edit_vo.py      (reads vo/vo_raw.mp3 + vo/heard_raw.json from tools/words.py)
import json, re, subprocess
import numpy as np
SR = 44100
TEMPO = 1.05          # 5 % faster: Mads's ceiling for a natural read (reel-pace-and-look)
PRE, POST = 0.025, 0.05   # keep a little air around each chunk so no consonant is clipped
TAIL = 0.6            # picture holds this long after the last word
# raw start, raw end (from ffmpeg silencedetect -38 dB), pause AFTER the chunk in the edit (seconds), shown text, spoken text,
# and (optional) the take: 'raw' = vo/vo_raw.mp3 (3 Dec), 'retake' = vo/vo_retake.mp3 (22 Dec, Mads yes: faster opening
# + line 8 says Ankenævnet; one Isabella take of the new lines only, ElevenLabs flow ZmpKWKSqZ7jyYgLsI3H9)
CHUNKS = [
    (0.000,  1.497, 0.10, 'Du spørger en ansat først.', None, 'retake'),
    (1.946,  2.555, 0.10, 'Han siger ja.', None, 'retake'),
    (3.009,  4.995, 0.45, '750 kr. alligevel.', 'Syv hundrede og halvtreds kroner alligevel.', 'retake'),
    (8.235, 11.210, 0.12, 'I er fire, og togene fra lufthavnen er aflyst.', None),
    (11.639, 13.678, 0.08, 'Jeres billet er en DSB Orange.', None),
    (14.103, 15.366, 0.25, 'Den gælder kun i toget.', None),
    (15.872, 16.732, 0.06, 'I spørger en ansat:', None),
    (17.192, 18.645, 0.16, 'Gælder DSB-billetter her?', None),
    (19.094, 19.934, 0.40, 'Ja, siger han.', None),
    (20.361, 22.528, 0.12, 'Samme mand tjekker jeres billet i metroen.', None),
    (22.896, 24.251, 0.12, 'Orange gælder ikke her.', None),
    (24.699, 26.943, 0.30, 'To af jer får 750 kr. hver.', 'To af jer får syv hundrede og halvtreds kroner hver.'),
    (5.573,  8.591, 0.12, 'I klager til Ankenævnet for Bus, Tog og Metro.', None, 'retake'),
    (30.691, 31.450, 0.06, '3 mod 2:', 'Tre mod to:'),
    (31.930, 33.683, 0.08, 'I skulle have sagt, at det var en Orange.', None),
    (34.043, 34.629, 0.40, 'I tabte.', None),
    (34.965, 36.270, 0.22, 'Vis billetten, når du spørger.', None),
    (36.684, 39.300, TAIL, 'Send den til den, der altid køber Orange-billetter.', None),
]
KEYS = ['hook1', 'hook2', 'hook3', 'set', 'orange', 'only', 'ask', 'q', 'yes', 'same', 'notvalid', 'two', 'klage', 'vote', 'should', 'lost', 'tip', 'send']
assert len(KEYS) == len(CHUNKS)
ALIAS = {'kr': 'kroner'}
def norm(s): return re.sub(r'[^0-9a-zæøå]', '', s.lower())
def groups_for(toks, hw):
    """Map each shown token to the run of heard words that spell it (Whisper splits 'DSB -billet', etc.)."""
    out, j = [], 0
    for tok in toks:
        target = ALIAS.get(norm(tok), norm(tok)); acc, g = '', []
        while j < len(hw) and len(acc) < len(target):
            acc += norm(hw[j]['w']); g.append(j); j += 1
        assert acc == target, (tok, acc, [w['w'] for w in hw])
        out.append(g)
    assert j == len(hw), ('left over', [w['w'] for w in hw[j:]])
    return out

def load(f): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                                                   capture_output=True, check=True).stdout, np.float32)
RETAKE_GAIN = 10 ** (0.9 / 20)   # the retake measured -31.4 LUFS vs -30.5 for the raw take
TAKES = {'raw': (load('vo/vo_raw.mp3'), json.load(open('vo/heard_raw.json')), 1.0),
         'retake': (load('vo/vo_retake.mp3'), json.load(open('vo/heard_retake.json')), RETAKE_GAIN)}
out = []; lines = []; words = []; t = 0.0
fade = int(0.008 * SR)
for n, ch in enumerate(CHUNKS):
    s, e, gap, shown, spoken = ch[:5]; a, heard, gain = TAKES[ch[5] if len(ch) > 5 else 'raw']
    spoken = spoken or shown
    s0, e0 = max(0.0, s - PRE), min(len(a) / SR, e + POST)
    seg = a[int(s0 * SR):int(e0 * SR)].copy() * gain
    seg[:fade] *= np.linspace(0, 1, fade); seg[-fade:] *= np.linspace(1, 0, fade)
    dur = len(seg) / SR / TEMPO
    hw = [w for w in heard if s - 0.2 <= (w['s'] + w['e']) / 2 < e + 0.2]   # Whisper's word edges are loose: go by the middle of the word
    toks = shown.split()
    groups = groups_for(toks, hw)
    spoken = spoken or shown
    for tok, g in zip(toks, groups):
        ws = max(0.0, (hw[g[0]]['s'] - s0) / TEMPO); we = min(dur, (hw[g[-1]]['e'] - s0) / TEMPO)
        words.append({'line': n + 1, 'key': KEYS[n], 'w': tok, 's': round(t + ws, 3), 'e': round(t + we, 3)})
    lines.append({'n': n + 1, 'key': KEYS[n], 'start': round(t + PRE / TEMPO, 3), 'end': round(t + dur - POST / TEMPO, 3), 'shown': shown, 'spoken': spoken})
    out.append(seg); out.append(np.zeros(int(gap * TEMPO * SR), np.float32))   # the pause is stretched back by the tempo step
    t += dur + gap
x = np.concatenate(out)
p = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', f'atempo={TEMPO}', '-ar', '48000', '-c:a', 'libmp3lame', '-b:a', '192k', 'vo/vo.mp3'], input=x.tobytes(), check=True)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', f'atempo={TEMPO}', '-ar', '48000', 'vo/vo.wav'], input=x.tobytes(), check=True)
json.dump({'file': 'vo.mp3', 'voice': 'ElevenLabs Isabella gIfqD5jrnhkFu8ENVbXC, eleven_v4: take 3 Dec 2026 + retake of lines 1-3 and 13 on 22 Dec 2026', 'tempo': TEMPO, 'duration': round(t, 3), 'marks': {},
           'note': 'Times are in the edited audio (pauses set by tools/edit_vo.py). Word times come from faster-whisper on the raw take, mapped through the edit.',
           'lines': lines, 'words': words}, open('vo/vo.json', 'w'), ensure_ascii=False, indent=1)
for l in lines: print(f"{l['n']:2d} {l['start']:6.2f}-{l['end']:6.2f}  {l['shown']}")
print('duration', round(t, 2), 's')
