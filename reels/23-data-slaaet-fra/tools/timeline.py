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
def w(key, word, n=0):
    hits = [x for x in vo['words'] if x['key'] == key and x['w'].strip('.,:?"').lower() == word.lower()]
    return hits[n]['s']
def we(key, word, n=0):
    hits = [x for x in vo['words'] if x['key'] == key and x['w'].strip('.,:?"').lower() == word.lower()]
    return hits[n]['e']
# cut a little BEFORE the line starts, so the picture leads the voice
shots = [
    ('hook',   0.00),                 # his phone on the platform (22 Dec, was the dark set), battery red: Mobildata flicks off. 750 kr. lands on its word
    ('para',   s('hook2') - 0.08),    # the same phone: the green "Checket ind". Rewind at the end
    ('crew',   s('crew') - 0.12),     # the underground platform: you and two colleagues walk up
    ('batt',   s('batt') - 0.08),     # over the shoulder: the battery is low
    ('swipe',  s('swipe') - 0.08),    # the swipe, the colleagues lean in, green
    ('off',    s('off') - 0.08),      # quick settings: Mobildata off, then Placering off
    ('popup',  s('popup') - 0.08),    # the phone's own pop-up: "For a better experience"
    ('lost',   s('lost') - 0.10),     # the train leaves; the map: the route line stops, the train goes on
    ('out',    s('out') - 0.10),      # THE moment: inside the car, the phone on the knee, green turns into nothing
    ('check',  s('check') - 0.10),    # the inspector steps in; the screen shows no check-in; the slip
    ('klage',  s('klage') - 0.10),    # DARK desk: the complaint goes to the board
    ('terms',  s('terms') - 0.10),    # the app's terms, one line marked
    ('lose',   s('lose') - 0.06),     # stamp TABT
    ('tip',    s('tip') - 0.10),      # back on the platform: toggles stay on, the route line follows
    ('send',   s('send') - 0.10),     # same platform view as 'crew': they board, the train leaves, end card
]
shots = [{'id': a, 'start': round(max(0, b), 3)} for a, b in shots]
for i, sh in enumerate(shots): sh['end'] = shots[i + 1]['start'] if i + 1 < len(shots) else DUR
S = {sh['id']: sh['start'] for sh in shots}
cues = {
    'dataOff0': w('hook1', 'mobildata') + 0.05,     # hook: the Mobildata tile flips off on its word
    'battLow': w('hook1', 'batteri') - 0.05,        # hook: the red battery pulses on 'Lavt batteri'
    'stake': w('hook1', '750'),                     # hook: 750 kr. lands on its word (22 Dec new line 1)
    'appIn': w('hook2', 'checket') - 0.15,          # the green check-in comes up on "checket"
    'rewind': e('hook2') + 0.05,
    'walk': S['crew'] + 0.25,                       # the three walk up to the platform edge
    'battPulse': w('batt', 'lavt') + 0.02,
    'swipeDone': w('swipe', 'ind') + 0.02,          # the thumb lands the swipe
    'see': w('swipe', 'ser') - 0.05,                # the colleagues lean in
    'dataOff': w('off', 'data') + 0.03,             # the Mobildata tile
    'gpsOff': w('off', 'gps') + 0.03,               # the Placering tile
    'popup': S['popup'] + 0.25,                     # the dialog slides up
    'better': w('popup', 'bedre') - 0.05,           # the words are marked
    'doors': S['lost'] + 0.05, 'go': S['lost'] + 0.55,   # doors close, the train leaves
    'trackStop': w('lost', 'følge') + 0.05,         # the map: the route line stops here, the train dot goes on
    'quiet': S['out'] + 0.05,                       # the sound drops out
    'flip': w('out', 'ud') + 0.05,                  # green -> the empty check-in screen. No banner, no ping
    'noMsg': w('out', 'besked') - 0.05,
    'inspector': S['check'] + 0.15,
    'show': w('check', 'ikke') - 0.1,               # the screen turned to the inspector
    'slip': we('check', 'ind') + 0.1,               # the slip, 750 kr.
    'letter': S['klage'] + 0.1,
    'mark': w('terms', 'gps') - 0.05,               # the highlighter sweeps the line
    'stamp': w('lose', 'taber') + 0.08,
    'tipOk': w('tip', 'tændt') + 0.02,              # both toggles glow green
    'board': S['send'] + 0.1, 'go2': S['send'] + 2.75,   # Blender rebuild: real walking pace to the door, so the doors close later
    'endCard': S['send'] + 1.3,
}
cues = {k: round(v, 3) for k, v in cues.items()}
json.dump({'fps': FPS, 'duration': DUR, 'lines': vo['lines'], 'words': vo['words'], 'shots': shots, 'cues': cues},
          open('remotion/src/timeline.json', 'w'), ensure_ascii=False, indent=1)
voice = ', '.join(f"[{l['start']}, {l['end']}]" for l in vo['lines'])
open('remotion/src/voice.ts', 'w').write('/* written by tools/timeline.py: when the voice speaks (seconds). Read by pipeline3d/check-mix.py */\n'
                                          f'export const VOICE: [number, number][] = [{voice}];\n')
for sh in shots: print(f"{sh['id']:8s} {sh['start']:6.2f}-{sh['end']:6.2f}  {sh['end'] - sh['start']:.2f} s")
print('cues', cues)
