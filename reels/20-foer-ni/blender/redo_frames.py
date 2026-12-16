"""reels/20-foer-ni/blender/redo_frames.py: before a partial re-render, MOVE (never delete) the rendered frames that must
be redone from out/<id>/ to out_v1/<id>/, so `shots.py -- seqmb ...` renders only those again (it skips frames on disk).
    python redo_frames.py look:453 rule fine sit klage naevn lost      (id:first_frame moves only frames >= first_frame)
Prints how many frames it moved per id. Run it once; a second run moves nothing (the frames are already gone)."""
import os, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
for arg in sys.argv[1:]:
    rid, _, f0 = arg.partition(':'); f0 = int(f0 or 0)
    src = os.path.join(HERE, 'out', rid); dst = os.path.join(HERE, 'out_v1', rid); n = 0
    if not os.path.isdir(src): print('MOVED', rid, 0, '(no folder)'); continue
    os.makedirs(dst, exist_ok=True)
    for fn in sorted(os.listdir(src)):
        stem, ext = os.path.splitext(fn)
        if ext.lower() == '.jpg' and stem.isdigit() and int(stem) >= f0:
            shutil.move(os.path.join(src, fn), os.path.join(dst, fn)); n += 1
    print('MOVED', rid, n)
