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
    ('hook',    0.00),                 # PLATFORM, daylight: you ask the man in uniform; "Kontrolafgift 750 kr." is on screen on frame 0; JA on "ja"
    ('hookB',   s('hook2') - 0.08),    # closer on him: JA
    ('fine',    s('hook3') - 0.10),    # DARK desk: the phone with the ticket, the slip slams down on "750"; rewind
    ('hall',    s('set') - 0.14),      # rewind lands: the arrival hall, four of you, the board flips to AFLYST
    ('ticket',  s('orange') - 0.10),   # the phone: DSB Orange, 4 voksne; "Gælder kun i tog" lights up on "kun"
    ('ask',     s('ask') - 0.10),      # PLATFORM: the train waits, you ask: "DSB-billetter?"
    ('yes',     s('yes') - 0.08),      # JA. All of you step on, and so does he
    ('check',   s('same') - 0.12),     # THE MOMENT, inside the train: the same man scans the phone; red on "Orange"
    ('red',     s('notvalid') - 0.08), # close: phone and scanner go red
    ('two',     s('two') - 0.10),      # two slips, 750 kr. each; the other two get none
    ('klage',   s('klage') - 0.10),    # DARK desk: the complaint
    ('vote',    s('vote') - 0.10),     # five members: 3 uphold, 2 would drop it; stamp on "tabte"
    ('tip',     s('tip') - 0.10),      # PLATFORM again, same view as 'ask': this time the phone is shown
    ('send',    s('send') - 0.10),     # the train leaves; end card
]
shots = [{'id': a, 'start': round(max(0, b), 3)} for a, b in shots]
for i, sh in enumerate(shots): sh['end'] = shots[i + 1]['start'] if i + 1 < len(shots) else DUR
S = {sh['id']: sh['start'] for sh in shots}
cues = {
    'ja0': w('hook2', 'ja') + 0.02,          # the green JA over his head
    'slam': w('hook3', '750') + 0.02,        # the slip hits the desk
    'rewind': e('hook3') + 0.04,
    'aflyst': w('set', 'aflyst') + 0.04,     # the board flips
    'orange': w('orange', 'orange') + 0.02,  # the Orange badge pulses
    'kun': w('only', 'kun') + 0.02,          # "Gælder kun i tog" lights up
    'askQ': w('q', 'gælder') - 0.02,         # the question bubble
    'ja1': w('yes', 'ja') + 0.02,            # JA
    'board': w('yes', 'siger') - 0.05,       # the group steps on, he follows
    'samme': w('same', 'samme') + 0.02,      # "samme ansat" marker on him
    'scan': w('same', 'tjekker') + 0.05,     # he holds the scanner to your phone
    'red': w('notvalid', 'orange') + 0.02,   # everything goes red
    'slipA': w('two', '750') + 0.0, 'slipB': w('two', '750') + 0.22,
    'letter': S['klage'] + 0.12,
    'chipNaevn': w('klage', 'klagenævnet') + 0.05,
    'three': w('vote', '3') + 0.0, 'twoV': w('vote', '2') + 0.0,
    'stand': w('lost', 'tabte') + 0.03,      # stamp FASTHOLDT
    'show': w('tip', 'vis') + 0.02,          # the phone goes up
    'doors': S['send'] + 0.25, 'go': S['send'] + 0.9,
    'endCard': w('send', 'den', 1) + 0.0,
}
cues = {k: round(v, 3) for k, v in cues.items()}
json.dump({'fps': FPS, 'duration': DUR, 'lines': vo['lines'], 'words': vo['words'], 'shots': shots, 'cues': cues},
          open('remotion/src/timeline.json', 'w'), ensure_ascii=False, indent=1)
voice = ', '.join(f"[{l['start']}, {l['end']}]" for l in vo['lines'])
open('remotion/src/voice.ts', 'w').write('/* written by tools/timeline.py: when the voice speaks (seconds). Read by pipeline3d/check-mix.py */\n'
                                          f'export const VOICE: [number, number][] = [{voice}];\n')
for sh in shots: print(f"{sh['id']:8s} {sh['start']:6.2f}-{sh['end']:6.2f}  {sh['end'] - sh['start']:.2f} s")
print('cues', cues)
