# fake_vo.py : a stand-in vo/vo.json with estimated times (15.6 characters a second, 0.3 s pauses), so the picture
# can be built before the voice take exists. Replaced by tools/edit_vo.py once the real take is in.
import json
from lines import LINES
CPS, GAP = 15.6 * 1.05, 0.3
t = 0.0; lines = []; words = []
for n, (key, shown, spoken) in enumerate(LINES):
    dur = len(spoken) / CPS
    toks = shown.split(); total = sum(len(w) + 1 for w in toks); c = t
    for w in toks:
        d = dur * (len(w) + 1) / total
        words.append({'line': n + 1, 'key': key, 'w': w, 's': round(c, 3), 'e': round(c + d * 0.9, 3)}); c += d
    lines.append({'n': n + 1, 'key': key, 'start': round(t, 3), 'end': round(t + dur, 3), 'shown': shown, 'spoken': spoken})
    t += dur + (0.75 if key == 'send' else GAP)
json.dump({'file': None, 'voice': 'FAKE (estimated times)', 'duration': round(t, 3), 'marks': {}, 'lines': lines, 'words': words},
          open('vo/vo.json', 'w'), ensure_ascii=False, indent=1)
for l in lines: print(f"{l['n']:2d} {l['key']:6s} {l['start']:6.2f}-{l['end']:6.2f}  {l['shown']}")
print('duration', round(t, 2))
