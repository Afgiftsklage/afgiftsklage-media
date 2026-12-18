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
    ('hook',      0.00),                 # dark desk: the reminder on a phone, 750 + 100 = 850 kr.
    ('thought',   s(2) - 0.08),          # dark stage: the conductor in a spot, a bubble that turns into "Ja?"
    ('note',      s(3) - 0.10),          # the conductor's handheld: "Notat kl. 16.44", lines blurred; rewind at the end
    ('board',     s(4) - 0.10),          # daylight, Haslev: she walks to the train and steps in
    ('remember',  s(5) - 0.08),          # in the doorway: she stops
    ('reader',    w(5, 'Kortet') - 0.08),# her card up close, the card reader out on the platform, not touched
    ('out',       s(6) - 0.08),          # she hops back out and waves the card
    ('whistle',   s(7) - 0.08),          # down the platform: the conductor whistles and shouts, a bubble you can't read
    ('hopon',     s(8) - 0.06),          # she runs to the conductor's door and jumps on
    ('scan',      w(8, 'hopper') + 0.36),         # inside: the scanner, "ikke checket ind"
    ('complaint', s(9) - 0.10),          # dark desk: her complaint, Ankenævnet
    ('split',     s(10) - 0.10),         # THE MOMENT: the same second twice. Top: her account. Bottom: the note
    ('clock',     s(11) - 0.10),         # dark: one clock, 16.37 to 16.44
    ('scale',     s(12) - 0.10),         # dark: her word against the note; it tips on "vandt"
    ('next',      s(14) - 0.10),         # daylight: same platform, this time she stays out and checks in; the train goes
    ('send',      s(15) - 0.10),         # end card over the platform
]
shots = [{'id': a, 'start': round(max(0, b), 3)} for a, b in shots]
for i, sh in enumerate(shots): sh['end'] = shots[i + 1]['start'] if i + 1 < len(shots) else DUR
S = {sh['id']: sh['start'] for sh in shots}
w2 = lambda line, word: next(x['e'] for x in vo['words'] if x['line'] == line and x['w'].strip('.,:').lower() == word.lower())
cues = {
    'total': 0.55,                          # the total row on the phone flashes once
    'bubble': S['thought'] + 0.15, 'ja': w(2, 'ja'),
    'noteIn': S['note'] + 0.05,
    'rewind': e(3) + 0.05,
    'walk': S['board'] + 0.15, 'stepIn': w(4, 'Haslev'),
    'startle': w(5, 'husker'),
    'cardUp': S['reader'] + 0.05,
    'hopOut': w(6, 'springer'), 'wave': w(6, 'vifter'),
    'whistle': w(7, 'fløjter'), 'shout': w(7, 'råber'), 'doorsClose': w(7, 'høre'),
    'run': w(8, 'ja') - 0.05, 'jump': w(8, 'hopper'), 'closeLast': w2(8, 'på') + 0.05,
    'scanBeep': S['scan'] + 0.12,
    'letter': S['complaint'] + 0.08,
    'noteDoor': w(10, 'døren'), 'goIn': w(10, 'går'),
    'sweep': w(11, 'skrevet'),
    'ord': w(12, 'ord'), 'notat': w(12, 'notatet'), 'tip': w(13, 'vandt'),
    'depart': S['next'] + 0.35, 'tapOk': w(14, 'næste'),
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
