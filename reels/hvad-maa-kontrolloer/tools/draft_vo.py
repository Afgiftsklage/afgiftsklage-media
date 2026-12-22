# draft_vo.py : ESTIMATED voice times (3.0 words a second, Isabella) so the picture can be built before the take
# exists. Writes vo/vo.json in the format of edit_vo.py, marked as a draft; edit_vo.py replaces it with the real times.
import json, sys
sys.path.insert(0, 'tools')
from chunks import CHUNKS
RATE = 3.0
t = 0.0; lines = []; words = []
for n, (key, shown, spoken, gap) in enumerate(CHUNKS):
    sp = spoken.split(); sh = shown.split(); d = len(sp) / RATE
    assert len(sp) == len(sh), key
    for i, tok in enumerate(sh):
        words.append({'line': n + 1, 'key': key, 'w': tok, 's': round(t + d * i / len(sh), 3), 'e': round(t + d * (i + 1) / len(sh), 3)})
    lines.append({'n': n + 1, 'key': key, 'start': round(t, 3), 'end': round(t + d, 3), 'shown': shown, 'spoken': spoken})
    t += d + gap
json.dump({'file': None, 'voice': 'DRAFT: estimated times, no take yet', 'tempo': 1.0, 'duration': round(t, 3), 'draft': True,
           'note': 'Estimated at 3.0 words a second by tools/draft_vo.py. tools/edit_vo.py replaces this file.', 'lines': lines, 'words': words},
          open('vo/vo.json', 'w'), ensure_ascii=False, indent=1)
print('draft duration', round(t, 2))
