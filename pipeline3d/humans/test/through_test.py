"""pipeline3d/humans/test/through_test.py: do arms go through legs, bodies, other people, the dog or things in the bench shots?
  ~/bpyenv/bin/python test/through_test.py <shot>[,<shot>] [step=2] [v=act] [a=<s>] [b=<s>]      one line per figure and thing, with the seconds
Exit 1 if anything goes deeper than 10 mm (checks.arm_through)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
A = dict(x.split('=') for x in sys.argv[2:] if '=' in x); step = int(A.get('step', 2)); bad = 0
import bpy, bench, checks
for shot in sys.argv[1].split(','):
    S = bench.setup(shot, A.get('v', 'act')); own = {id(o) for P in S.figs.values() for o in P['own']}
    things = [o for o in bpy.context.scene.objects if o.type == 'MESH' and id(o) not in own and not o.name.startswith(('bench_floor', 'bench_line'))]
    runs = {}
    for f in range(int(float(A.get('a', 0)) * bench.FPS), int(min(S.dur, float(A.get('b', 1e9))) * bench.FPS), step):
        S.pose(f / bench.FPS); bpy.context.view_layer.update()
        for n, P in S.figs.items():
            for (s, w), mm in checks.arm_through(P, [q for q in S.figs.values() if q is not P] + things)['hits'].items(): runs.setdefault((n, s, w), []).append((f, mm))
    for (n, s, w), r in sorted(runs.items(), key=lambda kv: -max(x[1] for x in kv[1])):
        w_ = []; [w_.append([f, f]) if not w_ or f - w_[-1][1] > 2 * step else w_[-1].__setitem__(1, f) for f, _ in r]; bad += 1
        print('THROUGH %-13s %-6s arm %s -> %-22s %5.1f mm  %3d frames  %s' % (shot, n, s, w, max(x[1] for x in r), len(r), ' '.join('%.2f-%.2f' % (a / bench.FPS, b / bench.FPS) for a, b in w_[:6])), flush=True)
    print('THROUGH', shot, 'clean' if not runs else '%d pairs' % len(runs), flush=True)
sys.exit(1 if bad else 0)
