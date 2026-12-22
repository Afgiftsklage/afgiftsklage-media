"""pipeline3d/humans/test/grip_keep_test.py: proof run for human.kept_grip (22 Dec 2026).
A phone hold with living fingers over 40 frames, three ways:
  live       no grip file: the fit runs every frame (as before)
  kept       GRIP_FILE set: fitted once on the first frame, written to the file, put on every frame after
  again      as a new process would see it (caches gone, phone back where it was built), frames in REVERSE order:
             the fingers on every frame must be the same as in the kept pass, with no fit and nothing through the phone
Prints GRIP KEEP TEST OK or exits 1.
  AFK_HUMANS=/path/humans.blend ~/bpyenv/bin/python grip_keep_test.py"""
import bpy, sys, os, time, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..')); sys.path.insert(0, os.path.join(HERE, '..', '..', 'blender'))
bpy.ops.wm.read_factory_settings(use_empty=True)
import human, checks, grasp
P = human.build('her', 'pax_f', 'real', {'sweater': '#3f6f7a', 'pants': '#283040'})
human.tune_poles(P); human.add_phone(P, 'r')
ph = P['ph']; loc0 = ph.location.copy(); names = grasp._bones('r')[1:]; pb = P['arm'].pose.bones
N = 40
def frame(f):
    t = f / 30.0
    human.pose(P, (0, 0, 0), 0.0, t=t, walk_k=0.0, arms='still')
    with human.kept_grip(P, 'r', 'phone'): human.hold_phone(P, lift=0.2 + 0.4 * f / N, reach=0.1, side='r')
    bpy.context.view_layer.update()
def fresh():        # what a new process starts with
    for k in ('grasp_cache', 'grasp_placed', 'grasp_variant', 'tt_cache', 'thumb_rest', 'still'): P.pop(k, None)
    for k in [k for k in P if 'cache' in str(k)]: P.pop(k, None)
    ph.location = loc0; human._GRIPS.clear(); bpy.context.view_layer.update()
def run(order):
    st = checks.Steady(); fing = {}; hits = 0; t0 = time.time()
    for f in order:
        frame(f); st.add(P, f); hits += human.hand_check(P)['hits']
        fing[f] = [tuple(pb[n].rotation_quaternion) for n in names] + [tuple(ph.location)]
    r = st.report()
    return {'hits': r['hits'], 'max_mm': r['max_mm'][('her', 'r')], 'through': hits, 's': round(time.time() - t0, 1), 'fing': fing}
res = {}
res['live'] = run(range(N))
d = tempfile.mkdtemp(); human.GRIP_FILE = os.path.join(d, 'grips.json'); fresh()
res['kept'] = run(range(N)); gid = human.grips_id(); on_file = os.path.exists(human.GRIP_FILE)
fresh()
res['again'] = run(range(N - 1, -1, -1)); gid2 = human.grips_id()
worst = max(abs(a - b) for f in range(N) for qa, qb in zip(res['kept']['fing'][f], res['again']['fing'][f]) for a, b in zip(qa, qb))
for k, r in res.items(): print('GRIP', k, {x: r[x] for x in ('hits', 'max_mm', 'through', 's')})
print('GRIP file', on_file, 'grips=', gid, gid2, '| kept vs again, largest difference in any finger rotation or the phone place:', '%.2e' % worst)
good = (res['live']['hits'] == 0 and res['kept']['hits'] == 0 and res['again']['hits'] == 0 and res['kept']['through'] == 0
        and res['again']['through'] == 0 and res['again']['max_mm'] < 0.05 and on_file and gid == gid2 and gid not in ('-', '0') and worst < 2e-5)
print('GRIP KEEP TEST OK' if good else 'GRIP KEEP TEST FAILED')
if not good: sys.exit(1)
