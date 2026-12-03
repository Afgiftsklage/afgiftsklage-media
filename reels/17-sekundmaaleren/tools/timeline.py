# timeline.py : the ONE place where times live. Reads vo/vo.json (the edited voice) and writes
#   remotion/src/timeline.json  (picture: shots, cues, captions; sound: the same cues, read by tools/make_sound.py)
#   remotion/src/voice.ts       (VOICE array for pipeline3d/check-mix.py)
# Change a time here, re-run, and picture and sound move together.
import json
vo = json.load(open('vo/vo.json'))
L = {l['key']: l for l in vo['lines']}
FPS = 30
DUR = round(vo['duration'] * FPS) / FPS
T0 = vo['marks']['T0']            # the bus of the 4-second case leaves; the count 1, 2, 3, 4 runs in real time from here
s = lambda k: L[k]['start']
e = lambda k: L[k]['end']
w = lambda key, word: next(x['s'] for x in vo['words'] if x['key'] == key and x['w'].strip('.,:?').lower() == word.lower())
# cut a little BEFORE the line starts, so the picture leads the voice
shots = [
    ('hook',    0.00),               # a bus pulls away, the dial slams to 41, then the stamp: Movia, 1.000 kr.
    ('ask',     s('ask') - 0.08),    # the question; the dial winds back; rewind
    ('board',   s('board') - 0.12),  # rewind lands here: you step onto the bus
    ('leave',   s('leave') - 0.06),  # doors close, the bus leaves, the dial starts
    ('swipe',   s('swipe') - 0.08),  # phone: only now you swipe. The dial stops at 41
    ('r41',     s('n41') - 0.10),    # case 1: 41 s, line 7A
    ('r13',     s('n13') - 0.10),    # case 2: 13 s, line 202A
    ('r8',      s('n8') - 0.08),     # case 3: 8 s, line 600S
    ('r6',      s('n6') - 0.08),     # case 4: 6 s, line 350S
    ('run',     s('r4') - 0.10),     # case 5: he runs for the bus (line 2A); it leaves at T0
    ('count',   T0 + 1.45),          # THE moment: phone out, 2, 3, 4 in real time, swipe
    ('verdict', s('five') - 0.10),  # five slips, all five stand
    ('field',   s('field') - 0.10),  # 216 decisions, 63 about this
    ('fix',     s('tip') - 0.10),    # same stop, right order: swipe, then board
    ('send',    s('send') - 0.10),   # the bus drives off, end card
]
shots = [{'id': a, 'start': round(max(0, b), 3)} for a, b in shots]
for i, sh in enumerate(shots): sh['end'] = shots[i + 1]['start'] if i + 1 < len(shots) else DUR
S = {sh['id']: sh['start'] for sh in shots}
cues = {
    'slam': 0.0,                          # the dial is on 41 on frame 0
    'stamp0': w('hook2', '1.000') + 0.05, # "1.000 kr." stamps onto the dial
    'spin': S['ask'] + 0.05,              # the dial winds back
    'rewind': e('ask') + 0.02,
    'hopOn': w('board', 'stiger') + 0.05,
    'doors1': S['leave'] + 0.02, 'go1': w('leave', 'kører') - 0.02,   # doors close, then the bus moves and the dial starts
    'swipe41': w('swipe', 'ind') + 0.02,  # the thumb lands the swipe: the dial stops at 41
    'stamp41': e('r41') + 0.12,
    'n13': s('n13') + 0.04, 'stamp13': e('r13') + 0.12,
    'n8': s('n8') + 0.04, 'stamp8': e('r8') + 0.12,
    'n6': s('n6') + 0.04, 'stamp6': e('r6') + 0.12,
    'runGo': S['run'] + 0.05, 'runIn': T0 - 0.38, 'doors4': T0 - 0.30,
    'T0': T0, 'tick1': T0 + 1, 'tick2': T0 + 2, 'tick3': T0 + 3, 'tick4': T0 + 4,
    'wake': T0 + 2.05,                    # the phone screen lights up
    'stamp4': T0 + 4.14,
    'slip1': S['verdict'] + 0.06,         # five slips, 0.11 s apart
    'stand': w('stand', 'stå') + 0.03,    # the stamp
    'light63': w('field', '63') + 0.02,   # 63 of the 216 light up
    'split': w('field', 'handler') + 0.30,  # 62 turn red, 1 stays white
    'swipeOk': w('tip', 'appen') + 0.05,  # checked in at the stop
    'hopOn2': w('tip', 'stiger') + 0.02,
    'go2': S['send'] + 0.35,
    'endCard': S['send'] + 0.55,
}
cues = {k: round(v, 3) for k, v in cues.items()}
json.dump({'fps': FPS, 'duration': DUR, 'lines': vo['lines'], 'words': vo['words'], 'shots': shots, 'cues': cues},
          open('remotion/src/timeline.json', 'w'), ensure_ascii=False, indent=1)
voice = ', '.join(f"[{l['start']}, {l['end']}]" for l in vo['lines'])
open('remotion/src/voice.ts', 'w').write('/* written by tools/timeline.py: when the voice speaks (seconds). Read by pipeline3d/check-mix.py */\n'
                                          f'export const VOICE: [number, number][] = [{voice}];\n')
for sh in shots: print(f"{sh['id']:10s} {sh['start']:6.2f}-{sh['end']:6.2f}  {sh['end'] - sh['start']:.2f} s")
print('cues', cues)
