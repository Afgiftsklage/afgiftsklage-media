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
def w(key, word, end=False):
    x = next(x for x in vo['words'] if x['key'] == key and x['w'].strip('.,:?').lower() == word.lower())
    return x['e'] if end else x['s']
# cut a little BEFORE the line starts, so the picture leads the voice
shots = [
    ('hook',     0.00),                  # (22 Dec, new opening) INSIDE the bus, close: the dog's head out of the bag, the inspector
                                         # comes in past the lens, the dog comes out onto the lap; "500 kr." slams in. Rewind
    ('board',    s('board') - 0.12),     # DAYLIGHT: the stop, line 400S. You step on with the bag, the dog's head out of the hole
    ('free',     s('free') - 0.08),      # inside, on the seat, the bag on your lap. The rule: small dog in a bag rides free
    ('lap',      s('lap') - 0.08),       # close: the bag on the lap, the dog looks around. Line 400S
    ('check',    s('check') - 0.10),     # the bus stops (Ishøj St.), the middle door opens, the inspector steps in
    ('uneasy',   s('uneasy') - 0.08),    # close: the bag wriggles; on "op" the flap opens and the dog comes out onto the lap
    ('photo',    s('photo') - 0.10),     # THE moment: over the inspector's shoulder, the scanner comes up, flash
    ('freeze',   s('sits') - 0.10),      # the frozen frame becomes the photo: the dog on the lap, the empty bag
    ('slip',     s('child') - 0.08),     # the slip prints and lands on the lap: child-rate ticket, 500 kr.
    ('complain', s('complain') - 0.08),  # DARK desk: the complaint ("only out during the check") next to the photo
    ('rule',     s('board2') - 0.10),    # the board: what it is, in one line (a chip), over the slip and the letter
    ('route',    s('rule') - 0.08),      # the bag counts for the whole trip, also at the check: a route bar, stop to stop
    ('lost',     s('lost') - 0.08),      # stamp FASTHOLDT on the slip, the source
    ('tip',      s('tip') - 0.10),       # DAYLIGHT: the bus at a stop, you step off with the dog still in the bag
    ('send',     s('send') - 0.08),      # the bus drives off, you walk away. End card
]
shots = [{'id': a, 'start': round(max(0, b), 3)} for a, b in shots]
for i, sh in enumerate(shots): sh['end'] = shots[i + 1]['start'] if i + 1 < len(shots) else DUR
S = {sh['id']: sh['start'] for sh in shots}
cues = {
    'hookLift': w('hook2', 'op') - 0.12,    # the hook replays the bus: the dog comes out on "op" (Blender maps hook time to 'lift')
    'hookAmount': w('hook3', '500') - 0.02, # "500 kr." slams in on the spoken amount
    'rewind': e('hook3') + 0.10,
    'hopOn': w('board', 'stiger') + 0.02,
    'doors1': e('board') - 0.05,            # doors close behind you
    'ruleChip': w('free', 'gratis') - 0.05, # the rule chip with a green tick
    'look': S['lap'] + 0.35,                # the dog turns its head to look around
    'brake': S['check'] - 0.6,              # the bus slows for the stop (begins in the lap shot)
    'stopped': S['check'] + 0.25,
    'doors2': S['check'] + 0.3,             # middle door opens
    'inspIn': w('check', 'kontrollen') - 0.05,  # the inspector hops in
    'doors2c': e('check') + 0.35,           # doors close; the bus moves on
    'wriggle': w('uneasy', 'urolig'),       # the bag shakes
    'flap': w('up', 'tager') - 0.05,        # the flap opens
    'lift': w('up', 'op') - 0.12,           # the dog comes up and out ...
    'land': w('up', 'op') + 0.30,           # ... and sits on the lap; the bag goes on the seat beside
    'raise': S['photo'] + 0.15,             # the scanner comes up
    'flash': w('photo', 'billede'),         # click: the flash, the picture freezes
    'ring1': w('sits', 'hunden') + 0.05,    # circle round the dog
    'ring2': w('notbag', 'tasken') - 0.05,  # circle round the empty bag
    'print': S['slip'] + 0.25,              # the slip comes out of the scanner
    'slipLand': w('child', 'børnebillet') - 0.15,   # ... and lands on the lap
    'amount': w('amount', '500') - 0.02,    # 500 kr. stamps onto the slip chip
    'letter': S['complain'] + 0.1,          # the letter slides in beside the photo
    'claim': w('claim', 'kun') - 0.05,      # the quote highlights
    'boardChip': w('board2', 'ankenævnet') + 0.05,
    'route': w('rule', 'hele') - 0.05,      # the route bar fills: bag all the way
    'checkpt': w('also', 'kontrollen') - 0.05,  # the check point on the route lights up
    'stand': w('lost', 'tabte') + 0.02,     # the stamp
    'doors3': S['tip'] + 0.15,              # at the stop, the doors open
    'hopOff': w('tip', 'står') - 0.25,      # you step off with the bag
    'doors3c': S['send'] + 0.10,
    'go3': S['send'] + 0.35,
    'endCard': S['send'] + 0.5,
}
cues = {k: round(v, 3) for k, v in cues.items()}
json.dump({'fps': FPS, 'duration': DUR, 'lines': vo['lines'], 'words': vo['words'], 'shots': shots, 'cues': cues},
          open('remotion/src/timeline.json', 'w'), ensure_ascii=False, indent=1)
voice = ', '.join(f"[{l['start']}, {l['end']}]" for l in vo['lines'])
open('remotion/src/voice.ts', 'w').write('/* written by tools/timeline.py: when the voice speaks (seconds). Read by pipeline3d/check-mix.py */\n'
                                          f'export const VOICE: [number, number][] = [{voice}];\n')
for sh in shots: print(f"{sh['id']:10s} {sh['start']:6.2f}-{sh['end']:6.2f}  {sh['end'] - sh['start']:.2f} s")
print('cues', cues)
