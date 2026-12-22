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
# cut a little BEFORE the line starts, so the picture leads the voice
shots = [
    ('open',      0.00),                 # 22 Dec (Mads yes): open on the moment, the platform; the conductor whistles,
                                         # she is out with the card, not checked in; "850 kr." lands on the same shot
    ('thought',   s(3) - 0.08),          # dark stage: the conductor in a spot, a bubble that turns into "Ja?"
    ('note',      s(4) - 0.10),          # the conductor's handheld: "Notat kl. 16.44", lines blurred; rewind at the end
    ('board',     s(5) - 0.10),          # daylight, Haslev: she walks to the train and steps in
    ('remember',  s(6) - 0.08),          # in the doorway: she stops
    ('reader',    w(6, 'Kortet') - 0.08),# her card up close, the card reader out on the platform, not touched
    ('out',       s(7) - 0.08),          # she hops back out and waves the card
    ('whistle',   s(8) - 0.08),          # down the platform: the conductor whistles and shouts, a bubble you can't read
    ('hopon',     s(9) - 0.06),          # she runs to the conductor's door and jumps on
    ('scan',      w(9, 'hopper') + 0.36),         # inside: the scanner, "ikke checket ind"
    ('complaint', s(10) - 0.10),          # dark desk: her complaint, Ankenævnet
    ('split',     s(11) - 0.10),         # THE MOMENT: the same second twice. Top: her account. Bottom: the note
    ('clock',     s(12) - 0.10),         # dark: one clock, 16.37 to 16.44
    ('scale',     s(13) - 0.10),         # dark: her word against the note; it tips on "vandt"
    ('next',      s(15) - 0.10),         # daylight: same platform, this time she stays out and checks in; the train goes
    ('send',      s(16) - 0.10),         # end card over the platform
]
shots = [{'id': a, 'start': round(max(0, b), 3)} for a, b in shots]
for i, sh in enumerate(shots): sh['end'] = shots[i + 1]['start'] if i + 1 < len(shots) else DUR
S = {sh['id']: sh['start'] for sh in shots}
w2 = lambda line, word: next(x['e'] for x in vo['words'] if x['line'] == line and x['w'].strip('.,:').lower() == word.lower())
cues = {
    'openWhistle': w(1, 'fløjter'),         # the whistle in the opening (line 1)
    'amount': s(2),                         # "850 kr." caption lands on the opening shot
    'bubble': S['thought'] + 0.15, 'ja': w(3, 'ja'),
    'noteIn': S['note'] + 0.05,
    'rewind': e(4) + 0.05,
    'walk': S['board'] + 0.15, 'stepIn': w(5, 'Haslev'),
    'startle': w(6, 'husker'),
    'cardUp': S['reader'] + 0.05,
    'hopOut': w(7, 'springer'), 'wave': w(7, 'vifter'),
    'whistle': w(8, 'fløjter'), 'shout': w(8, 'råber'), 'doorsClose': w(8, 'høre'),
    'run': w(9, 'ja') - 0.05, 'jump': w(9, 'hopper'), 'closeLast': w2(9, 'på') + 0.05,
    'scanBeep': S['scan'] + 0.12,
    'letter': S['complaint'] + 0.08,
    'noteDoor': w(11, 'døren'), 'goIn': w(11, 'går'),
    'sweep': w(12, 'skrevet'),
    'ord': w(13, 'ord'), 'notat': w(13, 'notatet'), 'tip': w(14, 'vandt'),
    'depart': S['next'] + 0.35, 'tapOk': w(15, 'næste'),
    'sendIn': S['send'] + 0.1,
}
cues = {k: round(v, 3) for k, v in cues.items()}
json.dump({'fps': FPS, 'duration': DUR, 'lines': vo['lines'], 'words': vo['words'], 'shots': shots, 'cues': cues},
          open('remotion/src/timeline.json', 'w'), ensure_ascii=False, indent=1)
voice = ', '.join(f"[{l['start']}, {l['end']}]" for l in vo['lines'])
open('remotion/src/voice.ts', 'w').write('/* written by tools/timeline.py: when the voice speaks (seconds). Read by pipeline3d/check-mix.py */\n'
                                          f'export const VOICE: [number, number][] = [{voice}];\n')
for sh in shots: print(f"{sh['id']:10s} {sh['start']:6.2f}-{sh['end']:6.2f}  {sh['end'] - sh['start']:.2f} s")
print('cues', cues)
