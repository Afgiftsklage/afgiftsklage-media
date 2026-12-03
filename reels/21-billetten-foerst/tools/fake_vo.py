# fake_vo.py : a placeholder vo/vo.json made from the script alone (no audio), so the picture can be built before
# the voice is recorded. Speed is Isabella's measured rate in Reel 16 (about 19.5 spoken characters a second after
# the edit). Replaced by tools/edit_vo.py as soon as the real take exists; nothing else changes.
import json, sys
sys.path.insert(0, 'tools')
from script import LINES
CPS = 19.5
t = 0.0; lines = []; words = []
for n, (shown, spoken, pause) in enumerate(LINES):
    dur = len(spoken) / CPS
    toks = shown.split(); w = [len(x) + 1 for x in toks]; tot = sum(w); a = t
    for tok, wl in zip(toks, w):
        d = dur * wl / tot; words.append({'line': n + 1, 'w': tok, 's': round(a, 3), 'e': round(a + d * 0.9, 3)}); a += d
    lines.append({'n': n + 1, 'start': round(t, 3), 'end': round(t + dur, 3), 'shown': shown, 'spoken': spoken})
    t += dur + pause
json.dump({'file': None, 'voice': 'PLACEHOLDER (no audio yet)', 'tempo': 1.0, 'duration': round(t, 3), 'lines': lines, 'words': words},
          open('vo/vo.json', 'w'), ensure_ascii=False, indent=1)
print('placeholder duration', round(t, 2), 's')
