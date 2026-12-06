# timeline.py : reads vo/vo.json (the edited voice) and writes remotion/src/timeline.json (sections, lines, words, shots)
# and remotion/src/voice.ts (when the voice speaks, for pipeline3d/check-mix.py). Shots start on a line of a section.
import json
vo = json.load(open('vo/vo.json'))
FPS = 30
DUR = round(vo['duration'] * FPS) / FPS
by = {}
for l in vo['lines']: by.setdefault(l['section'], []).append(l)
# (shot id, section, line index in the section). The first shot of a new chapter starts in the pause before it.
SHOTS = [
    ('c_five', 'cold', 0), ('c_why', 'cold', 3),
    ('i_board', 'intro', 0), ('i_slips', 'intro', 1), ('i_rules', 'intro', 2),
    ('r1_stop', 'r1', 0), ('r1_open', 'r1', 1), ('r1_buy', 'r1', 4), ('r1_checkin', 'r1', 6),
    ('st_field', 'stat', 0), ('st_3sec', 'stat', 2), ('st_wait', 'stat', 5),
    ('r2_spin', 'r2', 0), ('r2_slow', 'r2', 4), ('r2_fwd', 'r2', 5),
    ('r3_map', 'r3', 0), ('r3_air', 'r3', 4), ('r3_plan', 'r3', 9),
    ('r4_batt', 'r4', 0), ('r4_crack', 'r4', 4),
    ('r5_later', 'r5', 0), ('r5_copies', 'r5', 3), ('r5_pass', 'r5', 4),
    ('r6_own', 'r6', 0), ('r6_five', 'r6', 1), ('r6_kids', 'r6', 7),
    ('in_car', 'insp', 0), ('in_off', 'insp', 2), ('in_id', 'insp', 4), ('in_slip', 'insp', 7),
    ('co_board', 'cost', 0),
    ('np_remind', 'nopay', 0), ('np_home', 'nopay', 5),
    ('sp_list', 'steps', 0),
    ('wk_kinds', 'works', 0), ('wk_card', 'works', 4), ('wk_never', 'works', 7),
    ('od_first', 'odds', 0), ('od_board', 'odds', 5), ('od_field', 'odds', 7),
    ('su_plat', 'sum', 0), ('su_end', 'sum', 1),
]
titles = {s['id']: s['title'] for s in vo['sections']}
shots = []; prev_title = None
for sid, sec, i in SHOTS:
    st = by[sec][i]['start']
    lead = 0.95 if (i == 0 and titles[sec] != prev_title and shots) else 0.12
    if i == 0: prev_title = titles[sec]
    shots.append({'id': sid, 'section': sec, 'start': round(max(0, st - lead), 3)})
for i, sh in enumerate(shots): sh['end'] = shots[i + 1]['start'] if i + 1 < len(shots) else DUR
# chapters: one per distinct title, in order
chapters = []
for s in vo['sections']:
    if not chapters or chapters[-1]['title'] != s['title']: chapters.append({'title': s['title'], 'start': next(x['start'] for x in shots if x['section'] == s['id']), 'first': s['start']})
for i, c in enumerate(chapters): c['end'] = chapters[i + 1]['start'] if i + 1 < len(chapters) else DUR
json.dump({'fps': FPS, 'duration': DUR, 'sections': vo['sections'], 'chapters': chapters, 'lines': vo['lines'], 'shots': shots},
          open('remotion/src/timeline.json', 'w'), ensure_ascii=False, indent=0)
voice = ', '.join(f"[{l['start']}, {l['end']}]" for l in vo['lines'] if l['words'])
open('remotion/src/voice.ts', 'w').write('/* written by tools/timeline.py: when the voice speaks (seconds). Read by pipeline3d/check-mix.py */\n'
                                          f'export const VOICE: [number, number][] = [{voice}];\n')
for sh in shots: print(f"{sh['id']:11s} {sh['start']:7.2f}-{sh['end']:7.2f}  {sh['end'] - sh['start']:5.2f} s")
print('chapters for YouTube:'); 
for c in chapters: print(f"{int(c['start'] // 60)}:{int(c['start'] % 60):02d} {c['title']}")
