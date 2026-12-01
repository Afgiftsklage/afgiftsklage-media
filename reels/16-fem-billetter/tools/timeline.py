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
# cut a little BEFORE the line starts, so the picture leads the voice
shots = [
    ('hook',      0.00),          # four slips slam down, 3.000 kr.
    ('paid',      s(2) - 0.06),   # five tickets, all paid
    ('station',   s(3) - 0.10),   # rewind lands here: five figures at the ticket machine
    ('screen',    s(4) - 0.10),   # over the shoulder: 5 x voksen, 120 kr.
    ('take',      s(5) - 0.08),   # the tray: ticket 1 drops and is taken
    ('board',     s(5) + 0.80),   # "og I stiger på": seen from the machine, the group leaves for the train
    ('moment',    s(6) - 0.05),   # THE moment: the machine keeps printing, the train leaves
    ('tray',      s(7) - 0.10),   # close on the tray: tickets 3, 4, 5 with the log times
    ('kontrol',   s(8) - 0.10),   # inside the metro: the inspector enters
    ('ticket',    s(9) - 0.10),   # the one ticket: 1 voksen
    ('fines',     s(10) - 0.10),  # four slips, 4 x 750 kr.
    ('complaint', s(11) - 0.12),  # the complaint and the bank statement line
    ('alone',     s(12) - 0.10),  # the four tickets still in the tray
    ('holder',    s(12) + 1.62),  # "... gælder kun for den, der har den i hånden"
    ('verdict',   s(13) - 0.10),  # Ankenævnet: all four stand
    ('count',     s(14) - 0.12),  # count the tickets
    ('send',      s(15) - 0.12),  # the one who always buys for the whole group
]
shots = [{'id': a, 'start': round(max(0, b), 3)} for a, b in shots]
for i, sh in enumerate(shots): sh['end'] = shots[i + 1]['start'] if i + 1 < len(shots) else DUR
S = {sh['id']: sh['start'] for sh in shots}
w = lambda line, word: next(x['s'] for x in vo['words'] if x['line'] == line and x['w'].strip('.,').lower() == word.lower())
cues = {
    # hook: slip 1 is already down on frame 0
    'slam1': 0.0, 'slam2': 0.27, 'slam3': 0.53, 'slam4': 0.80,
    'paidTickets': w(2, 'alle'),          # five tickets land, 0.09 s apart
    'paidStamp': w(2, 'betalt'),
    'rewind': e(2) + 0.02,                # 0.3 s of rewind into the station
    'press1': s(4) + 0.25, 'press2': s(4) + 0.75, 'paidDing': s(4) + 1.2,
    'print1': s(4) + 1.45, 'drop1': S['take'] + 0.05,     # 18:22:40  printing starts under the screen shot, the ticket lands as the tray shot opens
    'takeUp': w(5, 'tager') + 0.25,
    'doorsOpen': S['board'] - 0.2,
    'blink': e(5) + 0.05,                 # the tray light blinks in the pause: anticipation
    'doorChime': S['moment'] + 0.25, 'doorsClose': S['moment'] + 0.5, 'depart': S['moment'] + 1.15,
    'drop2': w(6, 'færdig') + 0.18,       # 18:22:43  the reveal lands on "færdig"
    'drop3': w(7, 'printer') + 0.12,      # 18:22:47
    'drop4': w(7, 'billetter') + 0.05,    # 18:22:50
    'drop5': e(7) + 0.2,                  # 18:22:54  in the pause, at full level
    'inspector': S['kontrol'] + 0.1,
    'mark': w(9, 'én'),                   # the marker swipes over "1 VOKSEN"
    'fine1': w(10, '4') - 0.12, 'fine2': w(10, '4') + 0.12, 'fine3': w(10, '4') + 0.36, 'fine4': w(10, '4') + 0.60,
    'total': e(10) + 0.03,                # 4 x 750 = 3.000 in the pause
    'letter': S['complaint'] + 0.1, 'bank': w(11, 'viser') + 0.1, 'bankMark': w(11, 'betalt'),
    'ring': w(12, 'hånden') - 0.45,
    'stamp': w(13, 'stå') + 0.02,
    'count1': s(14) + 0.02,               # 5 pips, 0.2 s apart
    'countOk': e(14) + 0.05,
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
