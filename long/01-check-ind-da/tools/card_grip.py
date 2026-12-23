"""A real pinch for the Basiskort: thumb on the print side, fingers behind it (23 Dec 2026).

The kit's card hold (human.hold_card, grip 'show') leaves the thumb about 3 cm off the card. This tool starts from a kept card
grip in grips.json, tries thumb turns and a small slide of the card between the fingers, and keeps the best one: the thumb's
last joint lies on the card, none of its skin goes through, the joints stay in their range. The fingers get the kit's last step
(grasp.settle), so nothing crosses the card.

  AFK_HUMANS=... python3 tools/card_grip.py figure:person ...      e.g. in_you:pax_f in_man:pax_m st_teen:teen_m m_you:pax_f

It writes '<figure> r card' and '<figure> r tap.<figure>_card' to the grip file ($DA_GRIPFILE, else blender/grips.json). Those
kept grips are used as they are in every shot. Needs about 25 s a figure and 1 GB: no sets are built.
"""
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', '..', 'pipeline3d', 'humans'))
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
import grasp
import human

GRIPS = os.environ.get('DA_GRIPFILE') or os.path.join(HERE, '..', 'blender', 'grips.json')
STARTS = ((-30, -38, 4, 6), (-10, 10, 20, 20), (10, 40, 20, 20), (-40, 40, 20, 30), (30, 0, 20, 20), (-20, 60, 30, 30))
THUMB = ['thumb_0%d_r' % j for j in (1, 2, 3)]


def past(v, lo, hi, soft):
    """how far v is outside lo..hi, in units of soft"""
    return max(0.0, lo - v, v - hi) / soft


def fit(name, person, kept):
    P = human.build(name, person, 'real')
    human.add_card(P, 'r')
    human.pose(P, (0, 0, 0), 0.0, 0.0)
    human.hold_card(P, 1.0, aim=0.0)
    pb = P['arm'].pose.bones
    card = P['card']
    rest = Vector(kept['loc'])
    turn = card.rotation_euler.to_matrix()
    for n, q in kept['q'].items():
        pb[n].rotation_mode = 'QUATERNION'
        pb[n].rotation_quaternion = Quaternion(q)
    bones, W, Lc, _ = grasp._rest_samples(P, 'r', THUMB)
    last = W[:, bones.index(THUMB[2])] > 0.5
    hx, hy, hz = (s / 2 for s in human.CARD)

    def thumb_skin():
        """the thumb's skin in the card's frame (z: out of the print)"""
        bpy.context.view_layer.update()
        hand = pb['hand_r'].matrix
        frames = {b: hand.inverted() @ pb[b].matrix for b in bones}
        V = grasp._np_blend(bones, W, Lc, frames, Matrix.Identity(4))
        M = np.array(card.matrix_world.inverted() @ P['arm'].matrix_world @ hand)
        return V @ M[:3, :3].T + M[:3, 3]

    def score(x):
        swing, flat, j2, j3, up, along = x
        card.location = rest + turn @ Vector((along, up, 0))
        human._thumb_set(P, 'r', dict(swing=swing, flat=flat, j2=j2, j3=j3))
        V = thumb_skin()
        z = V[:, 2] - hz
        over = (np.abs(V[:, 0]) < hx + 0.001) & (np.abs(V[:, 1]) < hy + 0.001) & (z > -0.03)
        inside = np.where(over, np.maximum(0, 0.0006 - z), 0).max()
        mid = V[last].mean(0)
        off = max(0, abs(mid[0]) - (hx - 0.008)) + max(0, abs(mid[1]) - (hy - 0.010))
        gap = abs(z[last].min() - 0.0008)
        joints = (past(swing, -55, 55, 20) + past(flat, -70, 70, 20) + past(j2, -12, 55, 12) + past(j3, -15, 60, 12)
                  + past(up, 0.0, 0.016, 0.003) + past(along, -0.010, 0.010, 0.003))
        return (3000 * inside + 2000 * gap + 1500 * off + 8 * joints
                + 0.02 * (abs(j2 - 20) + abs(j3 - 20)) + 120 * abs(up) + 100 * abs(along))

    rnd = random.Random(3)
    best = None
    for s in STARTS:
        x = list(s) + [0.008, 0.0]
        e = score(x)
        step = [18, 18, 12, 12, 0.005, 0.004]
        for n in range(300):
            y = [p + rnd.gauss(0, 1) * q for p, q in zip(x, step)]
            ey = score(y)
            if ey < e:
                x, e = y, ey
            if n % 50 == 49:
                step = [q * 0.6 for q in step]
        if best is None or e < best[0]:
            best = (e, x)
    score(best[1])
    grasp.settle(P, 'r', grasp._meshes([card]))
    hits = grasp.check(P, [card], 'r')['hits']
    print('CARD GRIP %s score %.1f, thumb %s, card moved %s mm, skin through the card: %d' % (
        name, best[0], [round(q) for q in best[1][:4]], [round(1000 * q, 1) for q in best[1][4:]], hits), flush=True)
    return dict(prop=name + '_card', loc=[round(v, 6) for v in card.location],
                q={b: [round(v, 6) for v in pb[b].rotation_quaternion] for b in kept['q']})


if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    human.ALIVE = 0.0
    with open(GRIPS) as fh:
        store = json.load(fh)
    for a in sys.argv[1:]:
        name, person = a.split(':')
        keys = ('%s r tap.%s_card' % (name, name), '%s r card' % name)
        kept = next(store[k] for k in keys if k in store)
        g = fit(name, person, kept)
        for k in keys:
            store[k] = g
        with open(GRIPS, 'w') as fh:
            json.dump(store, fh, indent=0, sort_keys=True)
