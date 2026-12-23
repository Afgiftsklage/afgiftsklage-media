# pipeline3d/humans/test/cuff_test.py: skin inside the cuffs (human.fill_openings) and its check (checks.cuff_poke)
#   AFK_HUMANS=<humans.blend> python pipeline3d/humans/test/cuff_test.py        (bpy as a module, or blender -b --python)
# For every cast member in the rest pose: forearm skin is shown again on the long-sleeved ones, none of it has cloth
# beneath it, and the check does see it when that skin is pushed 40 mm outwards through the sleeve.
import bpy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..')); sys.path.insert(0, os.path.join(HERE, '..', '..', 'blender'))
bpy.ops.wm.read_factory_settings(use_empty=True)
import human, checks
fails = []; rows = []
for ch in sorted(human.EYES):
    P = human.build(ch, ch, 'real'); n = human.fill_openings(P); bpy.context.view_layer.update(); clean = checks.cuff_poke(P)
    pushed = 0
    if n:
        md = P['skin'].modifiers['afk_cuff_skin']; md.strength *= -10.0; bpy.context.view_layer.update(); pushed = checks.cuff_poke(P, depth=0.05)
    rows.append('%s %d/%d/%d' % (ch, n, clean, pushed))
    if clean: fails.append('%s: %d shown skin points have cloth beneath them in the rest pose' % (ch, clean))
    if n and not pushed: fails.append('%s: the check did not see skin pushed out through the sleeve' % ch)
print('shown again / cloth beneath / seen when pushed out:', ', '.join(rows))
print('CUFF TEST', 'FAIL' if fails else 'OK', fails)
sys.exit(1 if fails else 0)
