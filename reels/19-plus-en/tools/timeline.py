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
def w(line, word, k=0, end=False):
    hits = [x for x in vo['words'] if x['line'] == line and x['w'].strip('.,:').lower() == word.lower()]
    return hits[k]['e' if end else 's']
# cut a little BEFORE the line starts, so the picture leads the voice
shots = [
    ('hook',      0.00),          # DARK desk: the slip (Metro, 750 kr.) is down on frame 0, the phone beside it
    ('missing',   s(2) - 0.08),   # DARK: close on the phone, a dashed red ring where "+1" should be; rewind
    ('platform',  s(3) - 0.10),   # DAY: the metro platform, two figures walk in. Chip: lørdag 28. juni kl. 10.25
    ('yesterday', s(4) - 0.10),   # DAY, warm: the phone, yesterday: tap, +1 pops on, swipe
    ('today',     s(5) - 0.10),   # DAY: over the shoulder: today he just swipes. No badge
    ('reset',     s(6) - 0.10),   # DAY, warm: yesterday's check-out: the +1 badge pops off the phone
    ('kontrol',   s(7) - 0.10),   # inside the metro: the inspector steps in
    ('scan',      s(8) - 0.10),   # the phone at the scanner: 1 voksen
    ('fine',      s(9) - 0.10),   # her slip lands, 750 kr.
    ('complaint', s(10) - 0.10),  # DARK desk: complaint + Metro's log, yesterday marked as two
    ('board',     s(11) - 0.10),  # DARK: the phone, the missing +1 circled. Chip: Ankenævnet
    ('verdict',   s(12) - 0.10),  # DARK: 3 against 2, stamp
    ('tip',       s(13) - 0.10),  # DAY: the phone: tap, +1 on, then swipe
    ('send',      s(14) - 0.10),  # DAY: the platform, both board. End card
]
shots = [{'id': a, 'start': round(max(0, b), 3)} for a, b in shots]
for i, sh in enumerate(shots): sh['end'] = shots[i + 1]['start'] if i + 1 < len(shots) else DUR
S = {sh['id']: sh['start'] for sh in shots}
cues = {
    'slam': 0.0,                                 # the slip is already down on frame 0; it settles
    'phoneIn': 0.55,                              # the phone slides in beside it
    'ghost': w(2, 'rødt'),                        # the dashed ring blinks on "rødt"
    'ghost2': w(2, 'manglede'),
    'rewind': e(2) + 0.02,
    'walk': S['platform'] + 0.15,
    'tapIcon': w(4, 'checkede'),                  # yesterday: tap the icon
    'sheetUp': w(4, 'checkede') + 0.12,
    'tapPlus': w(4, 'jer'),
    'sheetDown': w(4, 'ind', end=True) - 0.1,
    'badgeOn': w(4, '+1') - 0.04,                # the badge pops on with "plus ét"
    'swipeY': w(4, '+1') + 0.25,                       # swipe in the pause after the line
    'swipeT': w(5, 'swiper'),                     # today: the swipe on "swiper"
    'nod': w(5, 'husker'),
    'outSwipe': S['reset'] + 0.2,                 # yesterday's check-out
    'badgeOff': w(6, 'nulstilles'),               # the badge flies off on "nulstilles"
    'inspector': S['kontrol'] + 0.1,
    'scanBeep': w(8, 'viser'),
    'one': w(8, 'én'),
    'fine': w(9, '750') - 0.05,
    'letter': S['complaint'] + 0.1,
    'log': w(10, 'Metro'),
    'mark1': w(10, 'to'), 'mark2': w(10, 'to') + 0.25,
    'circle': w(11, 'røde'),
    'vote': w(12, '3'),
    'stamp': w(12, 'tabte'),
    'tapTip': w(13, 'efter'),
    'badgeTip': w(13, '+1'),
    'swipeTip': w(13, 'før'),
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
