"""reels/20-foer-ni/blender/redo_frames.py: before a partial re-render, MOVE (never delete) the rendered frames that must
be redone from out/<id>/ to out_v1/<id>/, so `shots.py -- seqmb ...` renders only those again (it skips frames on disk).
    python redo_frames.py look:453 rule fine sit klage naevn lost      (id:first_frame moves only frames >= first_frame)
Prints how many frames it moved per id. Run it ONCE. A second run stops without moving anything if any file it would move is already in out_v1."""
import os, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
# Codex review 17 Dec 2026: a second run (e.g. after a half-finished re-render) must never move new frames over the
# v1 backups. So: plan every move first, and stop without moving anything if any target in out_v1 already exists.
IDS = {'hook', 'paid', 'board', 'sit', 'ctrl', 'look', 'rule', 'fine', 'klage', 'naevn', 'lost', 'tip', 'send'}
plan = []
for arg in sys.argv[1:]:
    rid, _, f0 = arg.partition(':'); f0 = int(f0 or 0)
    if rid not in IDS: sys.exit('STOP: unknown shot id %r (nothing moved)' % rid)
    src = os.path.join(HERE, 'out', rid); dst = os.path.join(HERE, 'out_v1', rid)
    if not os.path.isdir(src): continue
    for fn in sorted(os.listdir(src)):
        stem, ext = os.path.splitext(fn)
        if ext.lower() == '.jpg' and stem.isdigit() and int(stem) >= f0: plan.append((rid, os.path.join(src, fn), os.path.join(dst, fn)))
clash = [d for _, _, d in plan if os.path.exists(d)]
if clash: sys.exit('STOP: %d target(s) already in out_v1 (e.g. %s): this was run before. Nothing moved. Resume the render with seqmb instead.' % (len(clash), clash[0]))
n = {}
for rid, src, dst in plan:
    os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.move(src, dst); n[rid] = n.get(rid, 0) + 1
for rid in [a.partition(':')[0] for a in sys.argv[1:]]: print('MOVED', rid, n.get(rid, 0))
print('MOVED TOTAL', sum(n.values()))
