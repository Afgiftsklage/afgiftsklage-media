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
    ('scan',  0.00),                  # the rear bench of a Movia bus: the scanner reads her card, beeps red, prints; the slip to her hand; she reads it
    ('form',  fc(s('jo') - 0.12)),    # a moment later, over her shoulder: a plain complaint form on her phone (free, she could write it herself)
    ('grid',  fc(s('grid') - 0.10)),  # a dark space: her slip, then the 253 decisions; 6 light up
    ('site',  fc(s('what') - 0.10)),  # back on her phone: the empty field, cursor blinking; she opens afgiftsklage.dk and taps "Tjek min sag gratis"
    ('match', fc(s('site2') - 0.10)), # the grid again: her slip glides past the 253; the cases like hers light up
    ('flow',  fc(s('free') - 0.10)),  # her phone: "Din vurdering: Værd at prøve", the 49 kr. letter button, the letter, "Kopiér brevet"
    ('end',   fc(s('send') - 0.10)),  # the bus: she sits back, slip on her lap; end card
]
shots = [{'id': a, 'start': max(0.0, b)} for a, b in shots]
for i, sh in enumerate(shots): sh['end'] = shots[i + 1]['start'] if i + 1 < len(shots) else DUR
S = {sh['id']: sh['start'] for sh in shots}
cues = {
    'red': w('hook1', 'rødt') - 0.06,           # the scanner flashes red on "rødt"
    'print': w('hook2', '1.000') - 0.05,        # it prints on "Tusind"
    'slipToYou': e('hook2') + 0.10,             # the slip goes to her hand
    'read': s('ask') - 0.15,                    # she reads it
    'formTap': s('jo') + 0.55,                  # she taps into the empty field (cursor)
    'six': w('grid', '6') - 0.04,               # 6 of 253 light up
    'all253': w('grid', '253') - 0.10,
    'tabTap': s('site1') - 0.22,                # she taps the afgiftsklage.dk tab
    'frontTap': e('site1') - 0.25,              # "Tjek min sag gratis"
    'glide': S['match'] + 0.15,                 # her slip glides along the grid
    'near': w('site2', 'dem') - 0.05,           # the cases like hers glow
    'scroll1': e('free') - 0.35,                # the verdict scrolls to the letter button (49 kr.)
    'buyTap': w('buy', '49') + 0.55,            # "Skriv mit klagebrev til Movia"
    'scroll2': s('rules') + 0.30,               # the letter scrolls to the henstand line and "Kopiér brevet"
    'copyTap': w('rules', 'formularen') + 0.05,
    'endCard': S['end'] + 1.40,
}
cues = {k: round(v, 3) for k, v in cues.items()}
json.dump({'fps': FPS, 'duration': DUR, 'lines': vo['lines'], 'words': vo['words'], 'shots': shots, 'cues': cues},
          open('remotion/src/timeline.json', 'w'), ensure_ascii=False, indent=1)
voice = ', '.join(f"[{l['start']}, {l['end']}]" for l in vo['lines'])
open('remotion/src/voice.ts', 'w').write('/* written by tools/timeline.py: when the voice speaks (seconds). Read by pipeline3d/check-mix.py */\n'
                                          f'export const VOICE: [number, number][] = [{voice}];\n')
for sh in shots: print(f"{sh['id']:6s} {sh['start']:6.2f}-{sh['end']:6.2f}  {sh['end'] - sh['start']:.2f} s")
print('cues', cues)
