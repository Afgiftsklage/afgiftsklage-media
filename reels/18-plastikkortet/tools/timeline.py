# timeline.py : the ONE place where times live. Reads vo/vo.json (the edited voice) and writes
#   remotion/src/timeline.json  (picture: shots, cues, captions; sound: the same cues, read by tools/make_sound.py)
#   remotion/src/voice.ts       (VOICE array for pipeline3d/check-mix.py)
# Change a time here, re-run, and picture and sound move together.
import json
vo = json.load(open('vo/vo.json'))
L = {l['key']: l for l in vo['lines']}
FPS = 30
DUR = round(vo['duration'] * FPS) / FPS
s = lambda k: L[k]['start']
e = lambda k: L[k]['end']
def w(key, word, n=0, end=False):
    hits = [x for x in vo['words'] if x['key'] == key and x['w'].strip('.,:?').lower() == word.strip('.,:?').lower()]
    return hits[n]['e' if end else 's']
# cut a little BEFORE the line starts, so the picture leads the voice
shots = [
    ('hook',     0.00),                    # DARK desk: the slip (Lokaltog, 1.000 kr.) on frame 0; the phone slides in: "Bestilt"; rewind
    ('board',    s('board') - 0.12),       # dark December morning, Maribo: the train in, you step on, doors close, it leaves
    ('expired',  s('expired') - 0.08),     # inside the train, over the phone: the old card UDLØBET, the new one BESTILT
    ('control',  s('control') - 0.08),     # the aisle: the inspector comes. 07.40
    ('scan',     e('control') - 0.25),     # POV: your phone held up, the inspector beyond it: no valid card (the long pause is the turn)
    ('plastic',  w('plastic', 'bestilt') - 0.12),   # the order as it went through: Plastikkort, 14 dage, 20.12. An envelope.
    ('days',     s('days') - 0.08),        # THE MOMENT: December as a calendar. The envelope crawls from the 6th to the 20th; the 8th is the train
    ('complain', s('complain') - 0.08),    # DARK desk: the complaint to the board
    ('fixed',    s('fixed') - 0.08),       # the calendar again: corrected on the 9th; the stamp on the 8th: AFGIFTEN STÅR
    ('rule',     s('rule') - 0.10),        # DAYLIGHT, another day: the platform, phone first: the card is there and valid
    ('tip',      s('tip') - 0.08),         # BESTILT is not GYLDIGT; you step on
    ('send',     s('send') - 0.10),        # the train leaves; end card
]
shots = [{'id': a, 'start': round(max(0, b), 3)} for a, b in shots]
for i, sh in enumerate(shots): sh['end'] = shots[i + 1]['start'] if i + 1 < len(shots) else DUR
S = {sh['id']: sh['start'] for sh in shots}
cues = {
    'slam': 0.0,                                   # the slip is down on frame 0
    'phoneIn': w('hook2', 'ungdomskort') - 0.15,   # the phone slides in beside it
    'bestilt': w('hook2', 'bestilt') + 0.04,       # its green tick pops
    'rewind': e('hook2') + 0.06,
    'trainIn': S['board'] + 0.0,                   # the train is braking into the station as the shot opens
    'doorsOpen': S['board'] + 0.35,
    'hopOn': w('board', 'toget') - 0.05,            # you step on as she says "toget" (the doors are already open)
    'doorsShut': w('board', 'Maribo') + 0.05,
    'go1': w('board', 'Maribo', end=True) + 0.05,
    'udloebet': w('expired', 'udløbet.') + 0.02,   # the old card goes red
    'nyt': w('expired', 'nyt.') - 0.05,            # the new card's row slides in: Bestilt
    'inspIn': S['control'] + 0.1,
    'clock': w('control', '7.40') + 0.02,
    'scanUp': S['scan'] + 0.05,                    # the scanner comes up; the phone shows no valid card
    'noCard': S['scan'] + 0.30,
    'flip': w('plastic', 'plastikkort.') + 0.02,   # the delivery switch flips to Plastikkort
    'envelope': e('plastic') + 0.02,
    'calIn': S['days'] + 0.0,
    'walk0': w('days', 'tager'),                   # the envelope starts on the 6th
    'walk1': w('days', 'gælder') + 0.05,           # ... and is on the 20th at "20. december"
    'arrive': w('days', '20.') + 0.02,
    'letter': S['complain'] + 0.1,
    'rettet': w('fixed', 'rettet') + 0.02,         # a tag on the 9th
    'staar': w('fixed', 'står.') + 0.02,           # the stamp on the 8th
    'trainIn2': S['rule'] + 0.0,
    'okCard': w('rule', 'gælder,') + 0.02,         # the phone shows the valid card
    'hopOn2': w('tip', 'gyldigt.') + 0.10,
    'go2': S['send'] + 0.45,
    'endCard': S['send'] + 0.60,
}
cues = {k: round(v, 3) for k, v in cues.items()}
json.dump({'fps': FPS, 'duration': DUR, 'lines': vo['lines'], 'words': vo['words'], 'shots': shots, 'cues': cues},
          open('remotion/src/timeline.json', 'w'), ensure_ascii=False, indent=1)
voice = ', '.join(f"[{l['start']}, {l['end']}]" for l in vo['lines'])
open('remotion/src/voice.ts', 'w').write('/* written by tools/timeline.py: when the voice speaks (seconds). Read by pipeline3d/check-mix.py */\n'
                                          f'export const VOICE: [number, number][] = [{voice}];\n')
for sh in shots: print(f"{sh['id']:10s} {sh['start']:6.2f}-{sh['end']:6.2f}  {sh['end'] - sh['start']:.2f} s")
print('cues', cues)
