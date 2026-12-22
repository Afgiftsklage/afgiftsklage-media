# timeline.py : the ONE place where times live (same idea as Reel 22). Reads vo/vo.json (the edited voice) and writes
#   remotion/src/timeline.json  (picture: shots, cues, captions; sound: the same cues, read by tools/make_sound.py)
#   remotion/src/voice.ts       (VOICE array for pipeline3d/check-mix.py)
# Change a time here, re-run, and picture and sound move together.  python3 tools/timeline.py
import json
vo = json.load(open('vo/vo.json'))
L = {l['key']: l for l in vo['lines']}
FPS = 30
DUR = round(vo['duration'] * FPS) / FPS
s = lambda k: L[k]['start']
e = lambda k: L[k]['end']
def w(key, word, n=0):
    hits = [x for x in vo['words'] if x['key'] == key and x['w'].strip('.,:?').lower() == word.lower()]
    return hits[n]['s']
fc = lambda x: round(round(x * FPS) / FPS - 0.005, 3)    # a cut lands 5 ms before a frame
# the camera shots = the places (a cut only for a new place or time)
shots = [
    ('drawer', 0.00),                    # the kitchen: the messy drawer slides open, the blue card in it; it is picked up, turned (the map), held up by the calendar
    ('field',  fc(s('mio') - 0.12)),     # a dark space: that card, then thousands of them
    ('cal',    fc(s('frist') - 0.12)),   # the kitchen wall: the calendar flips from December to June, the 29th gets its ring
    ('bus',    fc(s('ellers') - 0.12)),  # the street: the cards fly in through the bus's front door
    ('bin',    fc(s('smidt') - 0.12)),   # the kitchen bin: the card falls in, the lid closes over it
    ('phone',  fc(s('endnu') - 0.12)),   # the worktop: the card beside a phone with a plain form
    ('map',    fc(s('med') - 0.12)),     # the back of the card, huge: five lamps light up on the map
    ('end',    fc(s('send') - 0.12)),    # the kitchen: the messy drawer slides shut; end card
]
shots = [{'id': a, 'start': max(0.0, b)} for a, b in shots]
for i, sh in enumerate(shots): sh['end'] = shots[i + 1]['start'] if i + 1 < len(shots) else DUR
S = {sh['id']: sh['start'] for sh in shots}
cues = {
    'open': 0.0,                                # the drawer is already moving in frame one
    'opened': 1.10,
    'reach': s('vend') - 0.95,                  # the hand comes in on "der være penge på det"
    'grab': s('vend') - 0.12,                   # it has the card on "Vend"
    'turn': w('vend', 'om') + 0.05,             # it turns after "om"
    'turned': s('kort') + 0.20,                 # the map faces us on "Er der et"
    'up': s('anonym') + 0.55,                   # the card goes up in front of the wall calendar (December 2026)
    'count': w('mio', '128') - 0.35,            # the counter runs (overlay) and stops on "millioner"
    'counted': w('mio', 'millioner') + 0.10,
    'flip': s('frist') + 0.25,                  # January ... June 2027
    'june': w('frist', '29') - 0.05,
    'ring': w('frist', '29') + 0.10,            # the red ring round the 29th
    'stream': S['bus'] - 0.60,                  # the cards are already flying when we cut
    'doors': e('ellers') - 0.15,                # the doors close behind them
    'fall': s('smidt') + 0.10,
    'land': w('smidt', 'ud') + 0.02,            # it lands on "ud"
    'lid': s('faa') + 0.10,
    'lidShut': w('faa', 'dem') + 0.12,
    'type': s('endnu') + 0.15,                  # the form fills in
    'send': w('net', 'søg') + 0.12,             # the button
    'pins': w('med', 'fem') - 0.10,             # five lamps, one after the other
    'shut': w('send', 'rydder') - 0.05,         # the drawer goes in
    'shutEnd': w('send', 'skuffen') + 0.45,     # it is shut just after "skuffen"
    'endCard': e('send') + 0.10,
}
cues = {k: round(v, 3) for k, v in cues.items()}
json.dump({'fps': FPS, 'duration': DUR, 'lines': vo['lines'], 'words': vo['words'], 'shots': shots, 'cues': cues},
          open('remotion/src/timeline.json', 'w'), ensure_ascii=False, indent=1)
voice = ', '.join(f"[{l['start']}, {l['end']}]" for l in vo['lines'])
open('remotion/src/voice.ts', 'w').write('/* written by tools/timeline.py: when the voice speaks (seconds). Read by pipeline3d/check-mix.py */\n'
                                          f'export const VOICE: [number, number][] = [{voice}];\n')
for sh in shots: print(f"{sh['id']:6s} {sh['start']:6.2f}-{sh['end']:6.2f}  {sh['end'] - sh['start']:.2f} s")
print('cues', cues)
