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
def w(line, word, k=0):
    hits = [x for x in vo['words'] if x['line'] == line and x['w'].strip('.,').lower() == word.lower()]
    return hits[k]['s']
def we(line, word, k=0):
    hits = [x for x in vo['words'] if x['line'] == line and x['w'].strip('.,').lower() == word.lower()]
    return hits[k]['e']
# the rewind (Mads 16 Dec 2026): close on the card, one quick smooth pull out, and she walks past the desk and out
# the door without it; the platform starts as she goes through the door (line 2 runs over her leaving: a J-cut)
HOME_SPEED = 1.8                      # brisk: she's late (m/s); her path in shots.py HOME_PATH: 3.67 m to the doorway
pull_out = e(1) + 0.05
home_walk = pull_out + 0.15                # she enters once the camera is well back (it pulls out through her path)
home_out = home_walk + 3.67 / HOME_SPEED + 0.05
# Mads 16 Dec 15:46: "quickly zoom back in as she leaves, making it clear she forgot it": as she reaches the door the
# camera pushes straight back in to the card (0.6 s), holds it sharp, then soft focus to the platform
push_back = home_out - 0.30
home_end = push_back + 0.60 + 0.35 + 0.45
# cut a little BEFORE the line starts, so the picture leads the voice
shots = [
    ('hook',      0.00),                 # home, morning: the blue card left on the desk; 950 kr. on its word (~2.8 s)
    ('platform',  max(s(2) - 0.10, home_end)),   # she goes out the door, the camera pushes back to the card; soft focus: Aalborg St., you hurry to the train
    ('wallet',    s(3) - 0.10),          # the wallet opens: the youth card, not renewed for July
    ('desk2',     s(4) - 0.10),          # back home: the right card on the desk, nobody there
    ('queue',     s(5) - 0.10),          # the ticket machine, two people in front of you
    ('board',     s(6) - 0.10),          # you hop on, the doors close behind you
    ('app',       w(6, 'købe') - 0.12),  # the phone: the app, no ticket yet
    ('kontrol',   s(7) - 0.10),          # inside the train: the conductor comes down the aisle
    ('fine',      s(8) - 0.10),          # dark: the slip slams down, 750 kr.
    ('complaint', s(9) - 0.10),          # two complaints, two answers: fastholdt
    ('reminders', w(10, 'så') - 0.10),   # two reminders, 100 kr. each: 750 -> 850 -> 950
    ('verdict',   s(11) - 0.10),         # klagenævnet: all 950 kr. stand
    ('rule',      s(12) - 0.10),         # the train door: the ticket has to be there before the threshold
    ('first',     s(13) - 0.10),         # bookend: ticket first (green), then the train
    ('send',      s(14) - 0.10),         # the one who always makes the train at the last second
]
shots = [{'id': a, 'start': round(max(0, b), 3)} for a, b in shots]
for i, sh in enumerate(shots): sh['end'] = shots[i + 1]['start'] if i + 1 < len(shots) else DUR
S = {sh['id']: sh['start'] for sh in shots}
cues = {
    'boom': 0.0,
    'stake': w(1, '950') - 0.03,              # new opening (Mads 16 Dec 2026): the desk first, 950 kr. lands on its word
    'rewind': e(1) + 0.02,                    # a short rewind flicker as the camera pulls out
    'pullOut': pull_out, 'homeWalk': home_walk, 'homeOut': home_out, 'pushBack': push_back, 'homeEnd': home_end,
    'walletOpen': S['wallet'] + 0.12,
    'cardOut': w(3, 'forkerte') - 0.05,       # the youth card slides up out of its slot
    'deskGlint': w(4, 'skrivebordet') - 0.1,
    'queueStep': S['queue'] + 0.5,
    'hopIn': w(6, 'stiger') - 0.05,           # you hop through the door
    'doorsClose': w(6, 'på') + 0.12,
    'appTap': w(6, 'appen') + 0.05,
    'inspector': S['kontrol'] + 0.08,
    'slam': s(8) + 0.02,                       # the slip hits the desk on "750"
    'letter1': S['complaint'] + 0.06, 'letter2': S['complaint'] + 0.22,
    'reply1': w(9, 'dsb') - 0.05, 'reply2': w(9, 'nej') - 0.12,
    'deadline': w(10, 'venter') - 0.05,        # the second answer's 10-day deadline lights up
    'rem1': w(10, '2') - 0.05, 'rem2': w(10, '100') - 0.05,
    'stamp': w(11, '950') - 0.03,             # FASTHOLDT lands on "950": readable ~1.3 s before the soft focus out
    'redLine': w(12, 'før') - 0.05,            # the threshold lights red: no ticket yet
    'buyOk': w(13, 'billetten') + 0.25,        # the phone: ticket received, the line turns green
    'hopIn2': w(13, 'toget') - 0.05,
    'sendIn': S['send'] + 0.1,
    'depart': S['send'] + 1.3,
}
cues = {k: round(v, 3) for k, v in cues.items()}
json.dump({'fps': FPS, 'duration': DUR, 'lines': vo['lines'], 'words': vo['words'], 'shots': shots, 'cues': cues},
          open('remotion/src/timeline.json', 'w'), ensure_ascii=False, indent=1)
voice = ', '.join(f"[{l['start']}, {l['end']}]" for l in vo['lines'])
open('remotion/src/voice.ts', 'w').write('/* written by tools/timeline.py: when the voice speaks (seconds). Read by pipeline3d/check-mix.py */\n'
                                          f'export const VOICE: [number, number][] = [{voice}];\n')
for sh in shots: print(f"{sh['id']:10s} {sh['start']:6.2f}-{sh['end']:6.2f}  {sh['end'] - sh['start']:.2f} s")
print('cues', cues)
