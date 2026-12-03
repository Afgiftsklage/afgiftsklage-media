# fake_vo.py : a stand-in vo/vo.json with estimated times (15.6 chars/s, Isabella's pace in Reel 16, x1.05),
# so the picture can be built before the voice take exists. Replaced by tools/edit_vo.py once the take is in.
import json, sys
sys.path.insert(0, 'tools'); from script import LINES
CPS = 19.5; GAP = 0.3
t = 0.0; lines = []; words = []
for n, (shown, spoken) in enumerate(LINES):
    dur = len(spoken) / CPS
    toks = shown.split(); total = sum(len(x) for x in toks); w0 = t
    for tok in toks:
        d = dur * len(tok) / total
        words.append({'line': n + 1, 'w': tok, 's': round(w0, 3), 'e': round(w0 + d, 3)}); w0 += d
    lines.append({'n': n + 1, 'start': round(t, 3), 'end': round(t + dur, 3), 'shown': shown, 'spoken': spoken})
    t += dur + GAP
t += 0.5 - GAP
json.dump({'file': None, 'fake': True, 'duration': round(t, 3), 'lines': lines, 'words': words}, open('vo/vo.json', 'w'), ensure_ascii=False, indent=1)
for l in lines: print(f"{l['n']:2d} {l['start']:6.2f}-{l['end']:6.2f}  {l['shown']}")
print('duration', round(t, 2))
