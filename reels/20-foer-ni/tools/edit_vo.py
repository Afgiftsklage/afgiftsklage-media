# edit_vo.py : cut the one raw voice take into its lines, set every pause by design, speed it up a touch, and write
# vo/vo.mp3 + vo/vo.wav + vo/vo.json (line and word times in the EDITED audio). Picture and sound are built on these
# times (tools/timeline.py).
# Word times of the raw take: vo/align_raw.json (ElevenLabs' own alignment, returned with the take). Whisper
# (tools/words.py -> vo/heard_raw.json) is only used to check what was said. Line ends: the first silence after the
# line's last word (ffmpeg silencedetect), so the long holds ElevenLabs puts after full stops are cut.
# Usage: python3 tools/edit_vo.py
import json, re, subprocess, sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from script import LINES
SR = 44100
TEMPO = 1.05              # Mads on Reel 17: 1.12 was too fast to take in, 1.0 dragged; 1.05 was "great"
PRE, POST = 0.03, 0.06    # a little air around each chunk so no consonant is clipped
# pause AFTER each line in the edit (s): directing decisions, not the script's placeholder numbers
PAUSE = {'hook1': 0.12, 'hook2': 0.42, 'board': 0.12, 'sit': 0.40, 'ctrl': 0.25, 'look': 0.30, 'rule': 0.60,
         'fine': 0.35, 'klage': 0.25, 'naevn': 0.18, 'lost': 0.45, 'tip': 0.30, 'send': 0.85}
# shown token -> spoken word indices, where they differ (numbers written as digits on screen)
GROUPS = {'ctrl': [[0], [1], [2], [3], [4], [5], [6, 7]], 'rule': [[0], [1], [2], [3], [4, 5, 6]]}

def load_take(mp3, align):
    al = json.load(open(align)); ws = [w for w in al if w.get('type', 'word') == 'word']
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', mp3, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.float32)
    det = subprocess.run(['ffmpeg', '-v', 'info', '-i', mp3, '-af', 'silencedetect=noise=-38dB:d=0.08', '-f', 'null', '-'], capture_output=True, text=True).stderr
    sil = [float(x) for x in re.findall(r'silence_start: ([0-9.]+)', det)]
    sil_end = [float(x) for x in re.findall(r'silence_end: ([0-9.]+)', det)]
    return ws, a, len(a) / SR, sil, list(zip(sil, sil_end))
words, a, total, sil, GAPS = load_take('vo/vo_raw.mp3', 'vo/align_raw.json')
# lines re-voiced later, each one new take of that line alone (Mads's yes on a card, 10 Dec 2026): line 10 said
# "Klagenævnet"; the board is Ankenævnet for Bus, Tog og Metro. The main take's words for that line are skipped.
RETAKE = {'naevn': ('vo/vo_naevn2_raw.mp3', 'vo/align_naevn2_raw.json')}
RETAKE_DB = {'naevn': 2.1}    # the retake came out 2.1 dB quieter than the old line 10 (LUFS): level it to match
INNER = 0.24              # a pause INSIDE a line (after "på.", "betalt.", "siger:") is cut down to this

# split the aligned words into the script's lines
i = 0; chunks = []
for key, shown, spoken, _ in LINES:
    n = len(spoken.split()); ws = words[i:i + n]; i += n
    src = (a, total, GAPS)
    if key in RETAKE:
        ws, a2, tot2, sil2, gaps2 = load_take(*RETAKE[key]); a2 = a2 * 10 ** (RETAKE_DB.get(key, 0) / 20)
        src = (a2, tot2, gaps2); nxt = tot2
        end = next((s for s in sil2 if ws[-1]['start'] + 0.12 < s <= nxt), min(ws[-1]['end'], nxt))
    else:
        nxt = words[i]['start'] if i < len(words) else total
        end = next((s for s in sil if ws[-1]['start'] + 0.12 < s <= nxt), min(ws[-1]['end'], nxt))
    got = ' '.join(w['text'] for w in ws); assert got.lower().replace(',', '') == spoken.lower().replace(',', ''), (key, got, spoken)
    chunks.append((key, shown, spoken, ws, ws[0]['start'], end, src))
assert i == len(words), 'take has more words than the script'

fade = int(0.008 * SR)
def stretch(x, tempo):
    p = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', f'atempo={tempo}', '-f', 'f32le', '-'], input=x.tobytes(), capture_output=True, check=True)
    return np.frombuffer(p.stdout, np.float32)
out = []; lines = []; wout = []; t = 0.0
for n, (key, shown, spoken, ws, s, e, (a, total, GAPS)) in enumerate(chunks):
    s0, e0 = max(0.0, s - PRE), min(total, e + POST)
    # cut the long pauses inside the line: keep INNER seconds of each, in the middle of the silence
    cuts = [(g0 + INNER / 2, g1 - INNER / 2) for g0, g1 in GAPS if s0 < g0 and g1 < e0 - POST and g1 - g0 > INNER + 0.04]
    keep = []; c = s0
    for c0, c1 in cuts: keep.append((c, c0)); c = c1
    keep.append((c, e0))
    parts = []
    for k0, k1 in keep:
        p_ = a[int(k0 * SR):int(k1 * SR)].copy(); f2 = min(fade, len(p_) // 2)
        p_[:f2] *= np.linspace(0, 1, f2); p_[-f2:] *= np.linspace(1, 0, f2); parts.append(p_)
    def remap(x):   # raw time -> time inside the cut chunk (before tempo)
        r = 0.0
        for k0, k1 in keep:
            if x <= k1: return r + max(0.0, x - k0)
            r += k1 - k0
        return r
    seg = stretch(np.concatenate(parts), TEMPO); dur = len(seg) / SR
    toks = shown.split(); groups = GROUPS.get(key) or [[j] for j in range(len(ws))]
    assert len(groups) == len(toks), (key, toks, groups)
    for tok, g in zip(toks, groups):
        ws_ = remap(ws[g[0]]['start']) / TEMPO; we_ = min(dur, remap(min(ws[g[-1]]['end'], e)) / TEMPO)
        wout.append({'line': n + 1, 'key': key, 'w': tok, 's': round(t + ws_, 3), 'e': round(t + we_, 3)})
    lines.append({'n': n + 1, 'key': key, 'start': round(t + PRE / TEMPO, 3), 'end': round(t + dur - POST / TEMPO, 3), 'shown': shown, 'spoken': spoken})
    out.append(seg); t += dur
    out.append(np.zeros(int(PAUSE[key] * SR), np.float32)); t += PAUSE[key]
x = np.concatenate(out)
for name, extra in (('vo/vo.mp3', ['-c:a', 'libmp3lame', '-b:a', '192k']), ('vo/vo.wav', [])):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-ar', '48000', *extra, name], input=x.tobytes(), check=True)
json.dump({'file': 'vo.mp3', 'voice': 'ElevenLabs Isabella gIfqD5jrnhkFu8ENVbXC, eleven_v4, one take 3 Dec 2026; line 10 re-voiced alone 10 Dec 2026', 'tempo': TEMPO, 'duration': round(t, 3), 'marks': {},
           'note': 'Times are in the edited audio (pauses and tempo set by tools/edit_vo.py), from the ElevenLabs alignment of the raw take.',
           'lines': lines, 'words': wout}, open('vo/vo.json', 'w'), ensure_ascii=False, indent=1)
for l in lines: print(f"{l['n']:2d} {l['key']:6s} {l['start']:6.2f}-{l['end']:6.2f}  {l['shown']}")
print('duration', round(t, 2), 's (raw take', round(total, 2), 's)')
