# placeholder_vo.py : writes vo/vo.json with ESTIMATED times (characters per second), so picture work can start before
# the voice is recorded. Replaced by tools/edit_vo.py once the real take exists. Never render a final from this.
import json, os
from chunks import CHUNKS
CPS = 15.6 * 1.05
t = 0.0; lines = []; words = []
for n, (key, shown, spoken, gap) in enumerate(CHUNKS):
    dur = len(spoken) / CPS
    toks = shown.split(); total = sum(len(w) + 1 for w in toks); pos = 0.0
    for w in toks:
        a = t + dur * pos / total; pos += len(w) + 1
        words.append({'line': n + 1, 'key': key, 'w': w, 's': round(a, 3), 'e': round(t + dur * pos / total - 0.04, 3)})
    lines.append({'n': n + 1, 'key': key, 'start': round(t, 3), 'end': round(t + dur, 3), 'shown': shown, 'spoken': spoken})
    t += dur + gap
os.makedirs('vo', exist_ok=True)
json.dump({'file': None, 'voice': 'PLACEHOLDER (estimated times, no audio)', 'duration': round(t, 3), 'marks': {}, 'lines': lines, 'words': words},
          open('vo/vo.json', 'w'), ensure_ascii=False, indent=1)
print('placeholder duration', round(t, 2))
