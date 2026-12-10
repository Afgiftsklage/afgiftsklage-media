# timeline.py : the ONE place where times live. Reads vo/vo.json (the edited voice, or the placeholder from fake_vo.py)
# and writes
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
def w(key, word, end=False):
    for x in vo['words']:
        if x['key'] == key and x['w'].strip('.,:?').lower() == word.lower(): return x['e' if end else 's']
    raise KeyError((key, word))
# cut a little BEFORE the line starts, so the picture leads the voice
shots = [
    ('hook',  0.00),               # DAYLIGHT, 08:25: the yellow bus pulls in to a stop. 1.000 kr. on frame 0
    ('paid',  s('hook2') - 0.08),  # inside: her card, "betalt" in green. Then the rewind
    ('board', s('board') - 0.12),  # rewind lands here: the stop before, she steps on with her bag
    ('sit',   s('sit') - 0.08),    # inside: down the aisle, the card, she sits
    ('ctrl',  s('ctrl') - 0.10),   # next stop: the doors open, the inspector steps in. 08:25
    ('look',  s('look') - 0.08),   # the card, close. Push down to the small print
    ('rule',  s('rule') - 0.10),   # DARK. THE moment: the small print becomes a clock, 7 to 9 in red, the hand lands on 8:25
    ('fine',  s('fine') - 0.06),   # the slip slams down beside the card
    ('klage', s('klage') - 0.08),  # her complaint slides in
    ('naevn', s('naevn') - 0.08),  # the board
    ('lost',  s('lost') - 0.06),   # the stamp: TABT
    ('tip',   s('tip') - 0.10),    # DAYLIGHT. The same stop: a ticket first, then on board
    ('send',  s('send') - 0.10),   # the bus drives off, end card
]
shots = [{'id': a, 'start': round(max(0, b), 3)} for a, b in shots]
for i, sh in enumerate(shots): sh['end'] = shots[i + 1]['start'] if i + 1 < len(shots) else DUR
S = {sh['id']: sh['start'] for sh in shots}
cues = {
    'brake': 0.55,                          # the bus comes to a stop (it is moving on frame 0)
    'paidOk': w('hook2', 'betalt') + 0.02,  # the green tick
    'rewind': e('hook2') + 0.04,
    'doors1': S['board'] + 0.02,            # the bus is already in when the rewind lands; the doors fold open at once
    'hopOn': max(w('board', 'stiger') + 0.1, S['board'] + 0.4),   # she steps on
    'card': w('sit', 'pensionistkort') + 0.02,   # the card comes up
    'sitDown': w('sit', 'sætter') + 0.05,   # she lands on the seat
    'doors2': S['ctrl'] + 0.15,             # the doors at the next stop
    'inspIn': w('ctrl', 'stiger') - 0.02,   # the inspector steps in
    'clock': w('ctrl', '08:25'),            # 08:25 on screen
    'push': w('look', 'se') - 0.05,         # the camera starts down to the small print
    'mark': w('look', 'nederst') + 0.05,    # the line is marked
    'lift': S['rule'] + 0.02,               # the line lifts off the card and becomes the clock face
    'wedge': w('rule', 'kl'),              # 7 to 9 goes red as she says it
    'sweep': e('rule') - 0.55,              # the hands sweep from 7:00 to 8:25
    'land': e('rule') + 0.15,               # ...and land inside the red. Slam
    'slip': w('fine', '1.000') - 0.04,      # the slip slams down
    'letter': S['klage'] + 0.12,            # her complaint slides in
    'argNy': w('klage', 'ny'),              # her two points light up on the letter
    'argStop': w('klage', 'kun'),
    'naevnChip': w('naevn', 'Ankenævnet') + 0.15,
    'aendrer': w('naevn', 'ændrer'),
    'stamp': w('lost', 'tabte') + 0.02,     # TABT
    'ticket': w('tip', 'billet') - 0.05,    # the ticket comes up, green
    'hopOn2': e('tip') - 0.15,
    'doors3': S['send'] + 0.30, 'go': S['send'] + 0.70,
    'endCard': S['send'] + 0.55,
}
# Blender pro-look rebuild (10 Dec 2026): the action in blender/shots.py runs on these. The hook is now INSIDE the bus
# (the card held out at 08:25), so the street action starts after the rewind: bus 4A is already at the stop with its
# doors open when the picture lands there; she walks up and steps on with two steps; the doors close; it pulls away.
cues.update({
    'arrive1': S['board'] - 0.53, 'doors1': S['board'] - 0.43,       # (under the rewind: not heard)
    'hopOn': 4.23, 'close1': 5.20, 'go1': 5.50,
    'card': w('sit', 'pensionistkort') - 0.13,                        # she turns the card out to show it
    'arrive2': S['ctrl'] + 0.09, 'doors2': S['ctrl'] + 0.19,          # the next stop: the bus rolls in, doors open
    'inspIn': 9.60, 'close2': 10.40, 'go2': 10.95,                    # the inspector's two steps up; doors; it leaves
    'arrive3': S['tip'] + 1.96, 'doors3o': S['tip'] + 2.06,           # the morning stop: the bus comes in behind the phone
    'hopOn2': S['tip'] + 3.66, 'doors3': S['tip'] + 4.71, 'go': S['tip'] + 5.16,   # she steps on; doors close; it leaves
})
cues = {k: round(v, 3) for k, v in cues.items()}
json.dump({'fps': FPS, 'duration': DUR, 'lines': vo['lines'], 'words': vo['words'], 'shots': shots, 'cues': cues},
          open('remotion/src/timeline.json', 'w'), ensure_ascii=False, indent=1)
voice = ', '.join(f"[{l['start']}, {l['end']}]" for l in vo['lines'])
open('remotion/src/voice.ts', 'w').write('/* written by tools/timeline.py: when the voice speaks (seconds). Read by pipeline3d/check-mix.py */\n'
                                          f'export const VOICE: [number, number][] = [{voice}];\n')
for sh in shots: print(f"{sh['id']:6s} {sh['start']:6.2f}-{sh['end']:6.2f}  {sh['end'] - sh['start']:.2f} s")
print('cues', cues)
