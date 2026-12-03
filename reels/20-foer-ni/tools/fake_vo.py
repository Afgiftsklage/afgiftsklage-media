# fake_vo.py : a PLACEHOLDER vo/vo.json from the script, so the picture can be built before the voice take exists.
# Speech rate from Reel 16/17 (see CPS). Replaced by tools/edit_vo.py.
# Run from the Reel folder: python3 tools/fake_vo.py
import json, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from script import LINES
CPS = 18.5   # Isabella reads longer lines at about 17-19 characters a second (Reel 17 take), x 1.05 tempo
t = 0.05; lines = []; words = []
for n, (key, shown, spoken, gap) in enumerate(LINES):
    dur = len(spoken) / CPS
    toks = shown.split()
    w = [len(x) + 1 for x in toks]; tot = sum(w); c = t
    for tok, ww in zip(toks, w):
        d = dur * ww / tot; words.append({'line': n + 1, 'key': key, 'w': tok, 's': round(c, 3), 'e': round(c + d * 0.9, 3)}); c += d
    lines.append({'n': n + 1, 'key': key, 'start': round(t, 3), 'end': round(t + dur, 3), 'shown': shown, 'spoken': spoken})
    t += dur + gap
json.dump({'file': None, 'voice': 'PLACEHOLDER timing, no audio', 'duration': round(t, 3), 'marks': {}, 'lines': lines, 'words': words}, open('vo/vo.json', 'w'), ensure_ascii=False, indent=1)
for l in lines: print(f"{l['n']:2d} {l['key']:6s} {l['start']:6.2f}-{l['end']:6.2f}  {l['shown']}")
print('duration', round(t, 2))
