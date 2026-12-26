# timeline.py : the ONE place where times live. Reads vo/vo.json (the edited voice) and writes
#   remotion/src/timeline.json  (picture: shots, cues, captions; sound: the same cues)
#   remotion/src/voice.ts       (VOICE array for pipeline3d/check-mix.py)
# Change a time here, re-run, and picture and sound move together.  python3 tools/timeline.py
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
fc = lambda x: round(round(x * FPS) / FPS - 0.005, 3)    # a cut lands 5 ms before a frame
# the camera shots = the places and times (a cut only for a new place or time)
shots = [
    ('hook',   0.00),                   # a Midttrafik bus, June 2025: the inspector's terminal with the empty name field; the man with his card
    ('reader', fc(s('saldo') - 0.10)),  # a few minutes earlier, at the front door: his card on the reader, red
    ('rules',  fc(s('id') - 0.10)),     # the empty bus (no case, the rules): the terminal alone; ID card, CPR search, photo, phone, the rule sheet
    ('argue',  fc(s('afgift') - 0.10)), # back in the case: he argues, phone in hand; the amount lands on the terminal
    ('table',  fc(s('anke') - 0.10)),   # months later, a table at home: the decision letter; then the phone, a complaint being written
    ('uncle',  fc(s('send') - 0.10)),   # the bus again, another day: the uncle with a raised finger; the terminal with the empty name field (the loop)
]
shots = [{'id': a, 'start': max(0.0, b)} for a, b in shots]
for i, sh in enumerate(shots): sh['end'] = shots[i + 1]['start'] if i + 1 < len(shots) else DUR
S = {sh['id']: sh['start'] for sh in shots}
cues = {
    'toFace': s('polit') - 0.25,                 # the camera hands over from the terminal to the man
    'atFace': w('polit', 'fik') - 0.05,          # ...and has him by "fik en mand at vide"
    'lookUp': s('maa') - 0.15,                   # the other passengers look up
    'tap': s('saldo') + 0.30,                    # his card meets the reader
    'red': w('saldo', 'penge') - 0.05,           # the reader turns red
    'idIn': s('id') + 0.25,                      # the ID card glides in beside the terminal
    'idTick': w('id', 'ID') - 0.05,              # symbol 1 lights
    'nameType': s('cpr') + 0.15,                 # the name field fills
    'search': w('cpr', 'tjekke') - 0.05,         # the search line runs
    'cprTick': w('cpr', 'CPR-registret') + 0.25, # symbol 2 lights
    'ticketIn': s('foto') + 0.10,                # the ticket joins the ID card
    'frame': w('foto', 'billet') - 0.05,         # the photo frame closes on them
    'flash': w('foto', 'fotografere') + 0.10,    # the flash, symbol 3 lights
    'phoneUp': s('ring') + 0.15,                 # a phone comes up beside the terminal, dark
    'phoneLit': w('ring', 'ringe') - 0.05,       # it lights up, symbol 4 lights
    'sheet': s('ja') + 0.05,                     # the rule sheet unfolds behind
    'allFour': w('ja', 'rejsereglerne') - 0.05,  # the four symbols pulse together
    'gesture': s('afgift') + 0.05,               # he argues
    'amount': w('afgift', '1.000') - 0.06,       # the amount lands on the terminal
    'verdict': w('anke', 'Midttrafik') - 0.05,   # the tick by Midttrafik
    'toPhone': s('klage') - 0.25,                # the camera hands over from the letter to the phone
    'typeStart': s('klage') + 0.30,              # the complaint is being written
    'finger': s('send') + 0.25,                  # the uncle's finger goes up
    'toTerm': w('send', 'altid') - 0.10,         # the camera pushes to the terminal (the loop frame)
    'endCard': e('send') + 0.25,
}
cues = {k: round(v, 3) for k, v in cues.items()}
# The picture is built, checked and approved on the cues in tools/cues_locked.json (Mads, 22 Dec 2026: story, pace and
# camera OK). A voice repair that moves a word by a frame or two must not move the picture: while every cue stays
# within LOCK_TOL of its locked time, the locked times are used. A bigger move stops here: retime on purpose
# (delete the lock file, re-run, then re-run the Blender checks and the preview).
import os
LOCK, LOCK_TOL = 'tools/cues_locked.json', 0.08
if os.path.isfile(LOCK):
    lock = json.load(open(LOCK)); off = {k: round(cues[k] - lock['cues'][k], 3) for k in cues if abs(cues[k] - lock['cues'][k]) > 0.0005}
    bad = {k: v for k, v in off.items() if abs(v) > LOCK_TOL}
    if bad or [sh for sh, lk in zip(shots, lock['shots']) if abs(sh['start'] - lk['start']) > 0.0005] or abs(DUR - lock['duration']) > 0.0005:
        raise SystemExit(f'timeline: the voice moved more than the lock allows (cues {bad}, shots or length changed). See the note above.')
    if off: print('cues kept at their locked times; the voice is off them by (s):', off)
    cues = dict(lock['cues'])
json.dump({'fps': FPS, 'duration': DUR, 'draft': bool(vo.get('draft')), 'lines': vo['lines'], 'words': vo['words'], 'shots': shots, 'cues': cues},
          open('remotion/src/timeline.json', 'w'), ensure_ascii=False, indent=1)
voice = ', '.join(f"[{l['start']}, {l['end']}]" for l in vo['lines'])
open('remotion/src/voice.ts', 'w').write('/* written by tools/timeline.py: when the voice speaks (seconds). Read by pipeline3d/check-mix.py */\n'
                                          f'export const VOICE: [number, number][] = [{voice}];\n')
for sh in shots: print(f"{sh['id']:6s} {sh['start']:6.2f}-{sh['end']:6.2f}  {sh['end'] - sh['start']:.2f} s")
print('cues', cues)
