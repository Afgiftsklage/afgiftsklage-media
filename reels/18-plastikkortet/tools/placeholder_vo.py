# placeholder_vo.py : a stand-in vo/vo.json with ESTIMATED times (no audio), so the picture can be built before the
# voice take exists. Words are spread evenly over each line. Replaced by tools/edit_vo.py once the real take is in.
import json
from script import LINES
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
CPS = 15.0     # Isabella reads about 15.6 characters a second; a little slower here to be safe
t = 0.05; lines = []; words = []
for n, (key, shown, spoken, gap) in enumerate(LINES):
    dur = len(spoken) / CPS
    lines.append({'n': n + 1, 'key': key, 'start': round(t, 3), 'end': round(t + dur, 3), 'shown': shown, 'spoken': spoken})
    toks = shown.split(); w = [len(x) + 2 for x in toks]; tot = sum(w); a = t
    for tok, ww in zip(toks, w):
        d = dur * ww / tot; words.append({'line': n + 1, 'key': key, 'w': tok, 's': round(a, 3), 'e': round(a + d * 0.9, 3)}); a += d
    t += dur + gap
json.dump({'file': None, 'voice': 'PLACEHOLDER: estimated times, no audio yet', 'duration': round(t, 3), 'marks': {},
           'lines': lines, 'words': words}, open('vo/vo.json', 'w'), ensure_ascii=False, indent=1)
for l in lines: print(f"{l['n']:2d} {l['key']:8s} {l['start']:6.2f}-{l['end']:6.2f}  {l['shown']}")
print('duration', round(t, 2))
