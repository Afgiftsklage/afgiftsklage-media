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
    hits = [x['s'] for x in vo['words'] if x['key'] == key and x['w'].strip('.,:?').lower() == word.lower()]
    return hits[n]
# cut a little BEFORE the line starts, so the picture leads the voice
shots = [
    ('hook',    0.00),               # the second bus, the check (a flash-forward, 22 Dec 2026): you show the ticket, she has the slip; push in on "1 BARN"; rewind
    ('board',   s('board') - 0.12),  # DAYLIGHT: the stop, you hop on the first bus
    ('driver',  s('driver') - 0.08), # inside, at the cab: coins on the tray, the driver does not ask
    ('ticket',  s('ticket') - 0.08), # the ticket prints "1 BARN", you pocket it without a look
    ('change',  s('change') - 0.10), # the street: off the first bus, onto the second
    ('check',   s('check') - 0.08),  # inside the second bus: the clock runs 14:13 -> 14:40, the inspector comes
    ('adult',   s('adult') - 0.10),  # close: the ticket held up, "1 BARN" turns red, the slip
    ('late',    s('late') - 0.10),   # DARK desk: 25 day tiles, the 14-day line
    ('gone',    s('gone') - 0.08),   # DAYLIGHT: the first bus drives away from the stop, the driver with it
    ('naevn',   s('naevn') - 0.10),  # DARK: five figures at a long table
    ('vote',    s('two') - 0.08),    # two light up, then three; the stamp
    ('tip',     s('tip') - 0.10),    # DAYLIGHT: at the cab again, this time you read the ticket
    ('send',    s('send') - 0.10),   # the bus drives off, end card
]
shots = [{'id': a, 'start': round(max(0, b), 3)} for a, b in shots]
for i, sh in enumerate(shots): sh['end'] = shots[i + 1]['start'] if i + 1 < len(shots) else DUR
S = {sh['id']: sh['start'] for sh in shots}
cues = {
    'hShow': w('hook1', 'viser') - 0.05,       # hook (the check, flash-forward): the ticket comes up to her as he says "viser"
    'hAmount': w('hook2', '1.000'),            # "1.000 kr.": the ticket turns red, the slip comes up in her hand
    'hDriver': w('hook3', 'chaufføren'),       # "Chaufføren solgte dig den selv": the camera leans in to "1 BARN"
    'rewind': e('hook3') + 0.05,
    'hopOn': w('board', 'stiger') + 0.02,
    'coins': S['driver'] + 0.35,               # coins on the tray
    'noAsk': w('driver', 'ikke'),              # the driver stays still (a small shake of nothing): no question
    'print': S['ticket'] + 0.12,               # the printer pushes the ticket out
    'printed': w('ticket', 'børnebillet') + 0.05,
    'pocket': e('ticket') + 0.10,              # you take it and turn away, no look
    'off1': S['change'] + 0.10,                # off the first bus
    'go1': w('change', 'bus') - 0.1,           # the first bus leaves
    'on2': e('change') + 0.05,                 # onto the second
    'clock': S['check'] + 0.15,                # 14:13 -> 14:40
    'clockDone': w('check', 'senere') + 0.05,
    'insp': w('check', 'kontrol') - 0.15,      # the inspector steps in
    'show': S['adult'] + 0.10,                 # the ticket held up to the scanner
    'red': w('adult', '16') + 0.0,             # "1 BARN" turns red on "16"
    'slip': w('adult', 'voksenbillet') + 0.05, # the slip prints
    'days': S['late'] + 0.15,                  # 25 tiles, one by one
    'days25': w('late', '25') + 0.10,
    'drive': S['gone'] + 0.2,                  # the first bus leaves the stop
    'panel': w('naevn', 'ankenævnet') - 0.05, # the five light up softly
    'two': w('two', 'to') + 0.02,              # two light up
    'three': w('three', 'tre') + 0.02,         # three light up
    'stamp': w('three', 'billetten') + 0.20,   # FASTHOLDT 3-2
    'lose': s('lose'),
    'read': w('tip', 'læs') + 0.02,            # the ticket comes up to your eye
    'swap': w('tip', 'før') + 0.05,            # 1 BARN -> 1 VOKSEN
    'go2': S['send'] + 0.30,
    'endCard': S['send'] + 0.50,
}
cues = {k: round(v, 3) for k, v in cues.items()}
json.dump({'fps': FPS, 'duration': DUR, 'lines': vo['lines'], 'words': vo['words'], 'shots': shots, 'cues': cues},
          open('remotion/src/timeline.json', 'w'), ensure_ascii=False, indent=1)
voice = ', '.join(f"[{l['start']}, {l['end']}]" for l in vo['lines'])
open('remotion/src/voice.ts', 'w').write('/* written by tools/timeline.py: when the voice speaks (seconds). Read by pipeline3d/check-mix.py */\n'
                                          f'export const VOICE: [number, number][] = [{voice}];\n')
for sh in shots: print(f"{sh['id']:8s} {sh['start']:6.2f}-{sh['end']:6.2f}  {sh['end'] - sh['start']:.2f} s")
print('cues', cues)
