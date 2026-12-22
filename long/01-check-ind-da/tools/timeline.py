# timeline.py : the ONE place where times live. Reads vo/vo.json (the edited voice) and writes
#   remotion/src/timeline.json  (picture: shots, cues, captions; sound: the same cues, read by tools/make_sound.py)
#   remotion/src/voice.ts       (VOICE array for pipeline3d/check-mix.py)
# A shot starts a little BEFORE its first sentence, so the picture leads the voice.
import json
vo = json.load(open('vo/vo.json'))
L = {l['key']: l for l in vo['lines']}
FPS = 30
DUR = round((L['c11_7']['end'] + 13.0) * FPS) / FPS      # a clean plate for YouTube's end screen after the last word
s = lambda k: L[k]['start']
e = lambda k: L[k]['end']
def w(key, word, nth=0):
    hits = [x['s'] for x in vo['words'] if x['key'] == key and x['w'].strip('.,:?"').lower() == word.strip('.,:?"').lower()]
    assert hits, (key, word)
    return hits[nth]
# (shot id, layout, start). layout: main = one picture, tri = three panels (bus | tog | metro), cmp = two columns
P = 0.12
SH = [
    ('hook', 'main', 0.0),                 # bus: you step on, THEN check in; the slip: Movia, 1.000 kr.
    ('case1', 'main', s('c1_3b') - P),     # the 4-second case as the opening story (25-0411)
    ('tr1', 'main', s('c1_4') - P),        # the same moment at a train ...
    ('me1', 'main', s('c1_4') + 1.25),     # ... and in the metro
    ('tri1', 'tri', s('c1_4') + 2.45),     # all three side by side under the rule; then the agenda
    ('card2', 'main', e('c1_5') + 0.45),
    ('rule2', 'main', s('c2_2') - 0.3),    # the rule text, pkt. 2.4.3
    ('no2a', 'main', s('c2_3') - P),       # not when you have sat down
    ('no2b', 'main', s('c2_4') - P),       # not while the bus drives
    ('yes2', 'main', s('c2_5') - P),       # before
    ('log2', 'main', s('c2_6') - P),       # three clocks
    ('card3', 'main', e('c2_10') + 0.45),
    ('slips3', 'main', s('c3_1') - 0.3),   # four slips: Movia, bus, 1.000 kr.
    ('caseA', 'main', s('c3_4') - P),      # 41 s, 25-0294
    ('caseB', 'main', s('c3_7') - P),      # 8 s, 25-0352
    ('caseC', 'main', s('c3_9') - P),      # 4 s, 25-0411
    ('caseD', 'main', s('c3_12') - P),     # 4 s after the inspector boarded, 26-0192
    ('why3', 'main', s('c3_16') - P),      # the board's reasoning
    ('field3', 'main', s('c3_18') - P),    # 72 of 253, 69 stood, by company (re-check 22 Dec)
    ('slow3', 'main', s('c3_23') - P),     # "the app was slow"
    ('card4', 'main', e('c3_24') + 0.45),
    ('kort4', 'main', s('c4_1') - 0.3),    # the card
    ('cmp4', 'cmp', s('c4_2') - P),        # reader in the bus | reader on the platform
    ('late4', 'main', s('c4_4') - P),      # not when you have put the luggage down
    ('field4', 'main', s('c4_6') - P),     # 12
    ('won4', 'main', s('c4_8') - P),       # 26-0012: reader failed, cancelled
    ('lost4', 'main', s('c4_13') - P),     # 25-0081: "Starter", stood
    ('tips4', 'main', s('c4_16') - P),     # what to do
    ('card5', 'main', e('c4_16') + 0.45),
    ('buy5', 'main', s('c5_1') - 0.3),     # buying a ticket on the phone
    ('tri5', 'tri', s('c5_2') - P),        # received before boarding: everywhere
    ('land5', 'main', s('c5_3') - P),      # pressed buy ... lands
    ('field5', 'main', s('c5_7') - P),     # 33
    ('card6', 'main', e('c5_8') + 0.45),
    ('dead6', 'main', s('c6_1') - 0.3),    # the phone dies
    ('tri6', 'tri', w('c6_2', 'får') - 0.1),   # ... you get a fine too: everywhere
    ('after6', 'main', s('c6_4') - P),     # showing it afterwards does not help
    ('fyn6', 'main', s('c6_6') - P),       # 25-0405 FynBus: 1.000 -> 125
    ('field6', 'main', s('c6_10') - P),    # 17, 2 reduced, 0 cancelled
    ('card7', 'main', e('c6_12') + 0.45),
    ('zone7', 'main', s('c7_1') - 0.3),    # the zone map
    ('tri7', 'tri', e('c7_3') + 0.12),     # pkt. 2.4.1: everywhere
    ('add7', 'main', s('c7_5') - P),       # buy the add-on while the ticket is valid
    ('field7', 'main', s('c7_6') - P),     # 18
    ('card8', 'main', e('c7_7') + 0.45),
    ('pend8', 'main', s('c8_1') - 0.3),    # the pendlerkort: 125 kr. within 14 days
    ('tri8', 'tri', w('c8_2', 'hvis') - 0.1),     # pkt. 2.7.5: every company
    ('cal8', 'main', s('c8_4') - P),       # 14 days from the day of the fine
    ('glemt8', 'main', s('c8_6') - P),     # Glemt Kort: only DSB
    ('exp8', 'main', s('c8_8') - P),       # expired / not activated
    ('field8', 'main', s('c8_10') - P),    # 23
    ('card9', 'main', e('c8_10') + 0.45),
    ('price9', 'main', s('c9_1') - 0.3),   # 1.000 | 1.100 | 750, by company (2027)
    ('card10', 'main', e('c9_4') + 0.45),
    ('route10', 'main', s('c10_1') - 0.3), # company first, then Ankenævnet
    ('tri10', 'tri', s('c10_3') - P),      # the same route everywhere
    ('site10', 'main', s('c10_3b') - P),   # afgiftsklage.dk: read more about complaining
    ('form10', 'main', s('c10_4') - P),    # the company's form, quickly
    ('write10', 'main', s('c10_7') - P),   # what to write and attach
    ('reason10', 'main', s('c10_9') - P),  # a good reason, with proof
    ('movia10', 'main', s('c10_10') - P),  # Movia 39 %
    ('dsb10', 'main', s('c10_12') - P),    # DSB 64 %
    ('not10', 'main', s('c10_14') - P),    # not your chance
    ('fee10', 'main', s('c10_16') - P),    # Ankenævnet, 160 kr.
    ('field10', 'main', s('c10_18') - P),  # 5 of 216
    ('gaeld10', 'main', s('c10_21') - P),  # Gældsstyrelsen
    ('card11', 'main', e('c10_21') + 0.45),
    ('tri11', 'tri', s('c11_1') - 0.3),    # check in on the platform or at the stop, wait, then board
    ('bus11', 'main', s('c11_5') - P),     # ten seconds, 1.000 kr. (the bus alone)
    ('end', 'main', s('c11_6') - P),       # afgiftsklage.dk, sources
]
shots = [{'id': a, 'layout': b, 'start': round(max(0, c), 3)} for a, b, c in SH]
for i, sh in enumerate(shots):
    sh['end'] = shots[i + 1]['start'] if i + 1 < len(shots) else DUR
    assert sh['end'] > sh['start'], sh
S = {sh['id']: sh['start'] for sh in shots}
# the tri signatures are short: they end where the next sentence's own picture is needed
cues = {
    # ch1
    'hopOn': w('c1_1', 'stiger') + 0.05, 'swipe1': w('c1_2', 'checker') + 0.25, 'slip1': w('c1_3', 'kontrolafgift') - 0.05,
    'hRun': s('c1_3b') - P, 'hGo': w('c1_3b', 'checkede') + 0.1, 'hStop': w('c1_3b', '4') + 0.3, 'hStamp': s('c1_3c') + 0.55, 'send11': s('c11_7') - 0.1, 'plate': e('c11_7') + 0.8,
    'triSwipe': S['tri1'] + 0.35, 'triOk': S['tri1'] + 0.85, 'triHop': w('c1_4', 'stiger') - 0.05, 'agenda': s('c1_5') - 0.05,
    'ag2': w('c1_5', 'de') - 0.02, 'ag3': w('c1_5', 'hvad') - 0.02,
    # ch2
    'x2a': e('c2_3') - 0.25, 'x2b': e('c2_4') - 0.3, 'ok2': s('c2_5') + 0.02,
    'log1': s('c2_7'), 'log2': s('c2_8'), 'log3': s('c2_9'), 'logLine': s('c2_10') + 0.5,
    # ch3 (case A: 41 s; B: 8 s; C: 4 s from when the bus left; D: 4 s from when the inspector boarded)
    'aOn': w('c3_4', 'steg') - 0.1, 'aGo': s('c3_5') + 0.25, 'aStop': w('c3_5', '41') + 0.45, 'aStamp': s('c3_6') + 0.55,
    'bGo': s('c3_7') + 1.3, 'bStop': w('c3_7', '8') + 0.3, 'bStamp': s('c3_8') + 0.55,
    'cRun': s('c3_9') + 0.2, 'cGo': s('c3_10') - 0.15, 'cStop': w('c3_10', '4') + 0.3, 'cStamp': s('c3_11') + 0.55,
    'dOn': w('c3_12', 'kontrolløren') + 0.2, 'dStop': w('c3_13', '4') + 0.3, 'dStamp': s('c3_15') + 0.55,
    'f63': w('c3_19', '72') + 0.02, 'f62': w('c3_20', '69') + 0.02, 'fAlso': s('c3_21'), 'fMetro': w('c3_22', '12') + 0.02,
    'x3': s('c3_24') + 0.4,
    # ch4
    'tap4a': w('c4_2', 'samme') - 0.1, 'tap4b': w('c4_3', 'dér,') - 0.1, 'x4a': e('c4_4') - 0.2, 'x4b': e('c4_5') - 0.2,
    'f11': w('c4_6', '8') + 0.02, 'f11red': s('c4_7') + 0.5,
    'err4': s('c4_10') + 0.9, 'app4': w('c4_10', 'checkede') + 0.3, 'doc4': s('c4_11') + 0.3, 'stamp4': w('c4_12', 'annulleret.') + 0.05,
    'start4': w('c4_13', '"Starter".') - 0.05, 'logOk4': w('c4_14', 'fordøren') + 0.1, 'stamp4b': s('c4_15') + 0.6,
    'tip1': w('c4_16', 'Prøv'), 'tip2': w('c4_16', 'sig'), 'tip3': w('c4_16', 'skriv'),
    # ch5
    'buy5': w('c5_1', 'køber'), 'press5': s('c5_3') + 0.2, 'rule5': e('c5_3'), 'land5': w('c5_5', 'lander') + 0.05, 'x5': s('c5_6') + 0.3,
    'f29': w('c5_7', '33') + 0.02, 'f29red': s('c5_8') + 0.4,
    # ch6
    'die6': w('c6_1', 'dør?') - 0.05, 'x6': w('c6_4', 'hjælper') + 0.1, 'fyn6': s('c6_7'), 'paid6': w('c6_8', 'betalt') + 0.1,
    'drop6': w('c6_9', '125') - 0.1, 'f15': w('c6_11', '14') + 0.02, 'f2': w('c6_11', '2.') + 0.02, 'f0': s('c6_12') + 0.3,
    # ch7
    'zones7': w('c7_2', 'alle') - 0.05, 'far7': s('c7_3') + 0.1, 'add7': w('c7_5', 'tilkøbet,') - 0.1, 'f14': w('c7_6', '19') + 0.02, 'f14red': s('c7_7') + 0.5,
    # ch8
    'card8': w('c8_2', 'pendlerkort,') - 0.1, 'tag8': w('c8_2', '125') - 0.1, 'send8': w('c8_2', 'sender') - 0.05, 'days8': w('c8_2', '14') - 0.05,
    'cal8': s('c8_4') + 0.1, 'cal0': s('c8_5') + 0.3, 'glemt8': w('c8_6', 'Glemt') - 0.05, 'six8': w('c8_7', '6') - 0.05,
    'valid8': w('c8_8', 'gyldigt') - 0.05, 'exp8': w('c8_9', 'udløbet,') - 0.05, 'act8': w('c8_9', 'aktiveret') - 0.05, 'x8': w('c8_9', 'hjælper') + 0.1,
    'f22': w('c8_10', '22') + 0.02, 'f22red': w('c8_10', 'stående') + 0.1,
    # ch9
    'p1000': s('c9_3') + 0.02, 'p1100': w('c9_3', '1.100') + 0.02, 'p750': s('c9_4') + 0.02,   # 2027: 1.000 | 1.100 (Vestdanmark) | 750; c9_5 (children) cut 22 Dec
    # ch10
    'yes10': s('c10_2'), 'step1': w('c10_3', 'selskabet,') - 0.1, 'step2': w('c10_3', 'Ankenævnet.') - 0.1,
    'form10': s('c10_5') + 0.1, 'fast10': w('c10_5', 'hurtigt.') - 0.05,
    'wr1': w('c10_7', 'dato,'), 'wr2': w('c10_7', 'klokkeslæt,'), 'wr3': w('c10_7', 'linje,'), 'wr4': w('c10_7', 'stoppested,'), 'wr5': w('c10_7', 'hvad'),
    'at1': w('c10_8', 'skærmbilleder,'), 'at2': w('c10_8', 'kvitteringer'), 'at3': w('c10_8', 'rejsehistorikken'),
    'proof10': w('c10_9', 'dokumentation') - 0.1,
    'm39': w('c10_11', '39') - 0.05, 'm39b': w('c10_11', 'annullering') - 0.05, 'd64': w('c10_12', '64') - 0.05, 'd64b': s('c10_13'),
    'not10': s('c10_15') + 0.05, 'fee160': w('c10_17', '160') - 0.05, 'back160': w('c10_17', 'tilbage,') - 0.05,
    'f5': w('c10_19', '6') + 0.02, 'f63b': s('c10_20') + 0.3, 'gaeld': w('c10_21', 'Gældsstyrelsen') - 0.05, 'gebyr': w('c10_21', 'ekstra') - 0.05,
    # ch11
    'endSwipe': w('c11_2', 'Check') + 0.25, 'endOk': w('c11_3', 'viser,') + 0.2, 'endHop': s('c11_4') + 0.1, 'endGo': s('c11_5') + 0.2, 'endCard': S['end'] + 0.15,
}
cues = {k: round(v, 3) for k, v in cues.items()}
chapters = []
for l in vo['lines']:
    if not chapters or chapters[-1]['n'] != l['ch']: chapters.append({'n': l['ch'], 'title': l['title'], 'start': l['start'], 'end': l['end']})
    chapters[-1]['end'] = l['end']
for c in chapters: c['card'] = S.get(f"card{c['n']}", 0)
json.dump({'fps': FPS, 'duration': DUR, 'lines': vo['lines'], 'words': vo['words'], 'shots': shots, 'cues': cues, 'chapters': chapters},
          open('remotion/src/timeline.json', 'w'), ensure_ascii=False, indent=1)
voice = ', '.join(f"[{l['start']}, {l['end']}]" for l in vo['lines'])
open('remotion/src/voice.ts', 'w').write('/* written by tools/timeline.py: when the voice speaks (seconds). Read by pipeline3d/check-mix.py */\n'
                                          f'export const VOICE: [number, number][] = [{voice}];\n')
for sh in shots: print(f"{sh['id']:9s} {sh['layout']:4s} {sh['start']:7.2f}-{sh['end']:7.2f}  {sh['end'] - sh['start']:5.2f} s")
print('duration', DUR, 'frames', round(DUR * FPS))
print('YouTube chapters:'); [print(f"{int(c['card'] // 60)}:{int(c['card'] % 60):02d} {c['title']}") for c in chapters]
