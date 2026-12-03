# fake_vo.py : a stand-in vo.json with estimated times (15.6 spoken characters a second) so the picture can be built
# before the real take exists. Replaced by tools/edit_vo.py once the voice is recorded. Writes silence as vo/vo.mp3.
import json, subprocess
import sys, os; sys.path.insert(0, os.path.dirname(__file__)); from lines import LINES
CPS = 15.6 * 1.05
t = 0.0; lines = []; words = []
for n, (key, shown, spoken, gap) in enumerate(LINES):
    dur = len(spoken) / CPS
    toks = shown.split(); w = dur / len(toks)
    for i, tok in enumerate(toks): words.append({'line': n + 1, 'key': key, 'w': tok, 's': round(t + i * w, 3), 'e': round(t + (i + 1) * w - 0.03, 3)})
    lines.append({'n': n + 1, 'key': key, 'start': round(t, 3), 'end': round(t + dur, 3), 'shown': shown, 'spoken': spoken})
    t += dur + gap
json.dump({'file': 'vo.mp3', 'voice': 'PLACEHOLDER (estimated times, no voice yet)', 'duration': round(t, 3), 'marks': {}, 'lines': lines, 'words': words}, open('vo/vo.json', 'w'), ensure_ascii=False, indent=1)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=mono', '-t', str(t), 'vo/vo.mp3'], check=True)
for l in lines: print(f"{l['n']:2d} {l['key']:6s} {l['start']:6.2f}-{l['end']:6.2f}  {l['shown']}")
print('duration', round(t, 2))
