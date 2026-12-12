# pipeline3d/longform/test/kit_test.py: renders one still of each lkit set at 16:9 to check the kit.
#   python kit_test.py -- still 50 8 street@1.0 busin@1.0 metro@1.0 rail@1.0 stage@3.0 desk@1.2
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from lkit import *
kit.configure(dur=6.0, workdir=HERE, seed=3)
TL['shot_list'] = [(k, 0.0, 6.0) for k in ('street', 'busin', 'metro', 'rail', 'stage', 'desk')]
tex_dir(os.path.join(HERE, '..', '..', '..', 'long', '01-check-ind-da', 'blender', 'tex'))
R = {k: (k, 'main') for k, _, _ in TL['shot_list']}
STOP = Vector((2.85, -4.3, 0.15))
def build(ids, mblur):
    base16(mblur)
    S['bus'] = build_bus('Bus')
    S['you'] = figure('you', M['you'], scarf=True, phone=True)
    S['in'] = set_bus_inside()
    S['yin'] = figure('yin', M['you'], scarf=True, phone=True); S['yin']['root'].parent = S['in']['shake']
    S['m'] = set_metro(); S['r'] = set_rail()
    S['mp'] = figure('mp', M['you'], scarf=True, phone=True)
    S['st'] = set_stage({'f216': (18, 12, 216, (0, 0, 0), 1.12)})
    S['lit'] = light_wave(S['st']['f216'], 0.5, 2.0)
    S['dk'] = set_desk(); S['slip'] = slip('slip1', 'slip')
def pose(scene, *a):
    t = scene.frame_current_final / FPS; rid = CUR['id']
    env({'street': 'day', 'busin': 'inside', 'metro': 'metro', 'rail': 'rail', 'stage': 'dark', 'desk': 'dark'}.get(rid or 'street'))
    pose_bus(S['bus'], 0.0, 0.0, door=1.0)
    loc, bob, sq, u = board(t, 0.6, STOP, STOP + Vector((0, 1.9, 0)))
    pose_pawn(S['you'], loc, math.radians(90), bob, 0, 1.0, sq); pose_arm(S['you']); phone_state(S['you'], 'phone.done', 'ok', t)
    pose_pawn(S['yin'], (-0.05, -0.8, 0.45), 0.0, 0.0); pose_arm(S['yin'], reach=0.6); phone_state(S['yin'], 'phone.idleBus', None, t)
    show(S['in']['sA'], 'reader.ok')
    pose_train(S['m']['train'], 0.0, 1.0); pose_train(S['r']['train'], 0.0, 1.0)
    pose_pawn(S['mp'], MO + Vector((metro.DOORS_X[1], metro.PLAT_Y - 1.2, 0)), math.radians(90)); pose_arm(S['mp']); phone_state(S['mp'], 'phone.idleMetro', None, t)
    pose_field(S['st']['f216'], t, S['lit'])
    loc, rot, _ = drop(t, 0.8, DO + Vector((0, 0, 0.9)), DO + Vector((0, 0, 0.01)))
    S['slip'].location = loc; S['slip'].rotation_euler = rot
    cams = {
        'street': ((8.6, -10.6, 2.2), (2.2, -3.6, 1.3), 32, 2.4, (2.85, -3.4, 1.0)),
        'busin': (tuple(BO + Vector((1.4, -2.6, 1.9))), tuple(BO + Vector((-0.4, -0.6, 1.4))), 30, 2.0, tuple(BO + Vector((-0.2, -0.7, 1.4)))),
        'metro': (tuple(MO + Vector((8.4, -8.0, 2.3))), tuple(MO + Vector((2.6, -1.4, 1.4))), 30, 2.4, tuple(MO + Vector((3.4, -2.7, 1.0)))),
        'rail': (tuple(RO + Vector((8.4, -8.6, 2.3))), tuple(RO + Vector((2.6, -1.4, 1.4))), 30, 2.8, tuple(RO + Vector((3.4, -2.7, 1.0)))),
        'stage': ((CO.x + 2.0, CO.y - 9.0, 7.5), (CO.x, CO.y + 6.0, 0.4), 30, 3.2, (CO.x, CO.y + 4, 0.6)),
        'desk': (tuple(DO + Vector((0.0, -1.1, 1.3))), tuple(DO), 40, 2.8, tuple(DO)),
    }
    c = cams.get(rid or 'street')
    aim(S['cam'], c[0], c[1], c[2], c[3], c[4], t, 0.5, slam(t, [1.12]) if rid == 'desk' else None)
run_long(build, pose, R, HERE)
