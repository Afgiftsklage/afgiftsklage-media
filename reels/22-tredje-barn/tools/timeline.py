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
    hits = [x for x in vo['words'] if x['key'] == key and x['w'].strip('.,:?').lower() == word.lower()]
    return hits[n]['s']
def we(key, word, n=0):
    hits = [x for x in vo['words'] if x['key'] == key and x['w'].strip('.,:?').lower() == word.lower()]
    return hits[n]['e']
# cut a little BEFORE the line starts, so the picture leads the voice
shots = [
    ('hook',   0.00),                 # the back bench: you and three children, the inspector, a 500 kr. slip lands in your lap
    ('board',  s('set1') - 0.12),     # rewind lands at the stop: you and the three children; the bus pulls in, you get on
    ('tap',    s('tap1') - 0.08),     # the card reader: "1 voksen"
    ('think',  s('think') - 0.08),    # the four sit down on the back bench; three "gratis" tags (what you think)
    ('ctrl',   s('ctrl') - 0.25),     # outside, same stop: the inspector steps on (a beat of quiet first)
    ('rule',   s('rule1') - 0.08),    # THE moment: the count over the four heads. 1 voksen, gratis, gratis ... the third turns red
    ('slip',   s('slip1') - 0.08),    # the slip comes out of the scanner and goes to YOU, not the child
    ('pay',    s('pay1') - 0.08),     # you hold up the card: too late
    ('klage',  s('klage') - 0.10),    # dark desk: the slip and your complaint
    ('lose',   s('lose1') - 0.08),    # the stamp: FASTHOLDT
    ('fix',    s('tip1') - 0.10),     # the same stop: at the reader you press its two-person button (+ 1 barn), then check in: 1 voksen + 1 barn
    ('send',   s('send') - 0.10),     # the bus drives off with all four; end card
]
shots = [{'id': a, 'start': round(max(0, b), 3)} for a, b in shots]
for i, sh in enumerate(shots): sh['end'] = shots[i + 1]['start'] if i + 1 < len(shots) else DUR
S = {sh['id']: sh['start'] for sh in shots}
cues = {
    'slipLand': s('hook1') + 0.02,             # 22 Dec new opening: the slip is in her hand from frame one; its signature on the first word
    'barn': w('hook2', '500'),                 # the third child's red tag pulses on "500" ("Det ender med 500 kr.")
    'rewind': e('hook2') + 0.08,
    'busIn': S['board'] + 0.05,                # the bus is already rolling in when the shot lands
    'busStop': w('set2', 'bussen') - 0.15,     # it stops at the stop on "bussen"
    'doors1': w('set2', 'bussen') - 0.05,
    'hopOn': w('set2', 'bussen') + 0.15,       # you first, then the children, one after another
    'cardTap': w('tap1', 'ind') - 0.05,        # the card meets the reader
    'oneAdult': w('tap2', 'voksen') - 0.05,    # the screen: 1 voksen
    'sitDown': S['think'] + 0.05,
    'gratis1': w('think', 'gratis') - 0.05,    # three "gratis" tags pop over the children (what you think)
    'ctrlIn': w('ctrl', 'stiger') - 0.10,      # the inspector steps on
    'doors2': e('ctrl') + 0.05,
    'cAdult': w('rule1', 'voksen') - 0.04,     # the count: you
    'cKid1': w('rule1', 'to') - 0.02,          # the first free child
    'cKid2': w('rule1', 'børn') - 0.02,        # the second
    'cKid3': w('rule2', 'tre') - 0.02,         # the third turns red
    'print': w('slip1', 'billet') - 0.25,      # the scanner prints
    'slipToYou': w('slip2', 'får') - 0.05,     # ... and the slip goes to you
    'cardUp': w('pay1', 'betale') - 0.10,      # you hold up your card
    'no': w('pay2', 'sent') - 0.15,            # the inspector shakes his head
    'letter': S['klage'] + 0.15,
    'stamp': w('lose1', 'taber') - 0.02,       # FASTHOLDT
    'addKid': w('tip2', 'tredje') - 0.10,      # her finger on the reader's two-person button: + 1 barn (Basiskort, 17 Dec 2026)
    'okScreen': w('tip2', 'selv') - 0.05,      # then her own check-in: 1 voksen + 1 barn, green
    'hopOn2': w('tip2', 'selv') + 0.30,        # all four step on right after the green screen (in the fix shot)
}
# the doors may only close once the last of the four is inside (story.tsx: child i goes at hopOn2 + 0.2 i, is in after 0.45 of 0.8 s)
cues.update({
    'doors3': max(S['send'] + 0.30, cues['hopOn2'] + 2.15), 'go': max(S['send'] + 0.55, cues['hopOn2'] + 2.40),   # the three queue 0.7 s apart (Blender build): the third is in ~2.1 s after hopOn2
    'endCard': S['send'] + 0.70,
})
cues = {k: round(v, 3) for k, v in cues.items()}
json.dump({'fps': FPS, 'duration': DUR, 'lines': vo['lines'], 'words': vo['words'], 'shots': shots, 'cues': cues},
          open('remotion/src/timeline.json', 'w'), ensure_ascii=False, indent=1)
voice = ', '.join(f"[{l['start']}, {l['end']}]" for l in vo['lines'])
open('remotion/src/voice.ts', 'w').write('/* written by tools/timeline.py: when the voice speaks (seconds). Read by pipeline3d/check-mix.py */\n'
                                          f'export const VOICE: [number, number][] = [{voice}];\n')
for sh in shots: print(f"{sh['id']:8s} {sh['start']:6.2f}-{sh['end']:6.2f}  {sh['end'] - sh['start']:.2f} s")
print('cues', cues)
