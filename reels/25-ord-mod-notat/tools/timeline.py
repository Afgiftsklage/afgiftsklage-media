# timeline.py : the ONE place where times live. Reads vo/vo.json (the edited voice) and writes
#   remotion/src/timeline.json  (picture: shots, cues, captions; sound: the same cues, read by tools/make_sound.py)
#   remotion/src/voice.ts       (VOICE array for pipeline3d/check-mix.py)
# Change a time here, re-run, and picture and sound move together.
import json
vo = json.load(open('vo/vo.json'))
L = {l['n']: l for l in vo['lines']}
FPS = 30
DUR = round(vo['duration'] * FPS) / FPS
s = lambda n: L[n]['start']
e = lambda n: L[n]['end']
w = lambda line, word: next(x['s'] for x in vo['words'] if x['line'] == line and x['w'].strip('.,:').lower() == word.lower())
w2 = lambda line, word: next(x['e'] for x in vo['words'] if x['line'] == line and x['w'].strip('.,:').lower() == word.lower())
# a cut lands 5 ms before a frame, so the picture's frame spans and the camera agree on every frame
snap = lambda x: round(round(x * FPS) / FPS - 0.005, 3)
# one entry per camera shot (22 Dec 2026, the full Blender build): the same place is one camera move, never a cut.
# Cuts land a little BEFORE the line starts, so the picture leads the voice.
REWIND = e(4) + 0.05                     # the one whip: from the handheld back to the start of the day
shots = [
    ('open',      0.00),                 # the platform (lines 1-3): the conductor whistles, she is out with the card;
                                         # "850 kr."; the camera comes round to her face, "Ja?" over the conductor
    ('note',      s(4) - 0.10),          # inside the train, later: the conductor's handheld, NOTAT kl. 16:44
    ('board',     REWIND + 0.07),        # rewind (lines 5-9): she steps in, remembers, jumps out, waves, whistle, runs on
    ('scan',      w2(9, 'på') - 0.02),   # the doors are shut: the handheld, IKKE CHECKET IND kl. 16:37 (over line 10's start)
    ('complaint', w(10, 'Ankenævnet') - 0.04),   # dark desk: the reminder, and her complaint lands on it
    ('split',     s(11) - 0.10),         # THE MOMENT: the same second twice. Top: her account. Bottom: the note
    ('scale',     s(12) - 0.10),         # dark stage (lines 12-14): the clock 16:37 to 16:44, down to the scale; it tips
    ('next',      s(15) - 0.10),         # another day (lines 15-16): she stays out and checks in; the train goes; end card
]
shots = [{'id': a, 'start': snap(b) if b else 0.0} for a, b in shots]
for i, sh in enumerate(shots): sh['end'] = shots[i + 1]['start'] if i + 1 < len(shots) else DUR
S = {sh['id']: sh['start'] for sh in shots}
cues = {
    'openWhistle': w(1, 'fløjter'),         # the whistle in the opening (line 1)
    'amount': s(2),                         # "850 kr." lands on the opening shot
    'round': s(3) - 1.25,                   # the camera starts round to her face
    'bubble': w(3, 'kontrolløren') - 0.05, 'ja': w(3, 'ja'),
    'noteIn': S['note'] + 0.05,
    'rewind': REWIND,
    'walk': S['board'], 'stepIn': w(5, 'i'),
    'startle': w(6, 'husker'),
    'cardUp': w(6, 'Kortet') - 0.03,
    'hopOut': w(7, 'springer'), 'wave': w(7, 'vifter'),
    'whistle': w(8, 'fløjter'), 'shout': w(8, 'råber'), 'doorsClose': w(8, 'høre'),
    'run': w(9, 'Du') + 0.02, 'jump': w(9, 'hopper') + 0.10, 'closeLast': S['scan'] + 0.06,
    'scanBeep': S['scan'] + 0.35,
    'letter': w(10, 'for'),                 # the complaint lands on the desk
    'noteDoor': w(11, 'døren'), 'goIn': w(11, 'går'),
    'sweep': w(12, 'skrevet'), 'sweepEnd': w(12, 'efter'),
    'ord': w(13, 'ord'), 'notat': w(13, 'notatet'), 'tip': w(14, 'vandt'),
    'depart': S['next'] + 0.35, 'tapOk': w(15, 'næste'),
    'sendIn': s(16), 'late': w(16, 'når'),  # a passenger comes running for the train that has gone
}
cues = {k: round(v, 3) for k, v in cues.items()}
json.dump({'fps': FPS, 'duration': DUR, 'lines': vo['lines'], 'words': vo['words'], 'shots': shots, 'cues': cues},
          open('remotion/src/timeline.json', 'w'), ensure_ascii=False, indent=1)
voice = ', '.join(f"[{l['start']}, {l['end']}]" for l in vo['lines'])
open('remotion/src/voice.ts', 'w').write('/* written by tools/timeline.py: when the voice speaks (seconds). Read by pipeline3d/check-mix.py */\n'
                                          f'export const VOICE: [number, number][] = [{voice}];\n')
for sh in shots: print(f"{sh['id']:10s} {sh['start']:6.2f}-{sh['end']:6.2f}  {sh['end'] - sh['start']:.2f} s")
print('cues', cues)
