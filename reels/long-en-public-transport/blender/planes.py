"""Parts that lie in exactly the same plane as the part behind them flip colour from frame to frame (26 Dec 2026: the bus doorway floor and
the houses in the Danish video). part() grows or shrinks one material of an object by a millimetre or two, so one of the two always wins.
Called once, after the sets are built. No random numbers, nothing else moves. EN_PLANES=0 turns it off.
Find such pairs with /mnt/project-files/pc-queue/tools/same-plane-seen.py. The bigger ones are repaired where they are built
(streets.py: rooms behind shop windows; metro_en.py: the walls beside the stairs)."""
import os, re
import bpy
from mathutils import Vector

#        object            material                         metres    axes
PARTS = ((r'mtr_shell',     r'mtr_trim',                     0.0015,  'xyz'),    # door seals over paint and lining
         (r'mtr_underframe', r'mtr_under',                  -0.003,   'xyz'),    # behind the skirt
         (r'mtr_floor',     r'mtr_floorvinyl',              -0.002,   'x'),      # the floor's edge behind the door sill (its top stays: feet)
         (r'mx_end[AB]',    r'mx_dark',                      0.0015,  'xyz'),    # the tunnel mouth's lining
         (r'busx_trim',     r'busx_(plastic|rubber)',        0.0012,  'xyz'),    # wheel arch lips and window seals over the bus body
         (r'sx_front_\w+',  r'sx_fr_\w+',                   -0.002,   'xyz'),    # shop and window frames behind the wall's face
         (r'sx_car',        r'sx_carglass',                  0.0015,  'xyz'))    # car windows

def part(me, mats, d, axes):
    """move every point that belongs only to these materials outwards by d along each side it touches; returns how many"""
    want = {i for i, m in enumerate(me.materials) if m and re.fullmatch(mats, re.sub(r'\.\d+$', '', m.name))}
    if not want: return 0
    sides, other = {}, set()
    for p in me.polygons:
        if p.material_index in want:
            for v in p.vertices:
                L = sides.setdefault(v, [])
                if all(p.normal.dot(n) < 0.9 for n in L): L.append(p.normal.copy())
        else: other.update(p.vertices)
    n = 0
    for v, L in sides.items():
        if v in other: continue
        s = sum(L, Vector())
        if s.length < 1e-6: continue
        if max(a.dot(b) for a in L for b in L if a is not b or len(L) == 1) > 0.3: s = s.normalized()              # round parts: once, not once per facet
        me.vertices[v].co += Vector([d * s[i] if 'xyz'[i] in axes else 0.0 for i in range(3)]); n += 1
    me.update(); return n

def apart():
    if os.environ.get('EN_PLANES', '1') == '0': print('PLANES off', flush=True); return
    done, out = set(), {}
    for o in sorted(bpy.data.objects, key=lambda o: o.name):
        if o.type != 'MESH': continue
        nm = re.sub(r'\.\d+$', '', o.name)
        for ob, mats, d, axes in PARTS:
            if re.fullmatch(ob, nm) and (o.data.name, mats) not in done:
                done.add((o.data.name, mats)); out[ob] = out.get(ob, 0) + part(o.data, mats, d, axes)
    print('PLANES apart: ' + (', '.join('%s %d' % (k.replace('\\w+', '*'), v) for k, v in out.items()) or 'nothing here'), flush=True)
