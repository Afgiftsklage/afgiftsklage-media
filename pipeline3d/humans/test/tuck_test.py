# pipeline3d/humans/test/tuck_test.py: clothes under clothes (human.tuck_layers / tuck_show) on every cast member
#   AFK_HUMANS=<humans.blend> python pipeline3d/humans/test/tuck_test.py        (bpy as a module, or blender -b --python)
# Switched off, every garment must be exactly as before the call; switched on with the walking setting (waist=0.10), the
# trousers must still reach at least 5 cm up under the top, so a lifted hem shows cloth and not the background.
import bpy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..')); sys.path.insert(0, os.path.join(HERE, '..', '..', 'blender'))
bpy.ops.wm.read_factory_settings(use_empty=True)
import human

def shape(P):
    """world vertices of every garment as it renders"""
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); out = {}
    for g in P['own']:
        if human._kind(g) != 'garment' or g.hide_render: continue
        e = g.evaluated_get(dg); me = e.to_mesh(); out[g] = [e.matrix_world @ v.co for v in me.vertices]; e.to_mesh_clear()
    return out
same = lambda a, b: all(len(a[g]) == len(b[g]) and all((p - q).length < 1e-5 for p, q in zip(a[g], b[g])) for g in a)

fails = []; rows = []
for ch in sorted(human.EYES):
    P = human.build(ch, ch, 'real'); before = shape(P)
    n = human.tuck_layers(P, waist=0.10, waist_pull=0.012); on = shape(P)
    human.tuck_show(P, False); off = shape(P)
    if not same(before, off): fails.append('%s: switched off, the clothes differ from before' % ch)
    tops = [g for g in on if human._layer_rank(g) == 2 and on[g]]; legs = [g for g in on if human._layer_rank(g) == 1 and on[g]]
    lap = None
    if tops and legs:
        lap = max(p.z for g in legs for p in on[g]) - min(p.z for g in tops for p in on[g])
        was = max(p.z for g in legs for p in before[g]) - min(p.z for g in tops for p in before[g])
        if lap < min(0.05, was - 0.005): fails.append('%s: trousers reach only %.0f mm under the top (%.0f before)' % (ch, lap * 1000, was * 1000))
    rows.append('%s %s%s' % (ch, sum(n.values()) if n else 0, '' if lap is None else ' lap %.0f mm' % (lap * 1000)))
print('hidden vertices, overlap of trousers and top:', ', '.join(rows))
print('TUCK TEST', 'FAIL' if fails else 'OK', fails)
sys.exit(1 if fails else 0)
