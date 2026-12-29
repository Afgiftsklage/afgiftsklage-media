# long/01-check-ind-da/blender/details.py: small repairs on finished sets (26 Dec 2026). A shot that needs none of them stays
# exactly as it was rendered.
#   every shot with the street bus: the floor and the low wall in its doorways (see doorway()).
#   every shot inside the bus: the houses outside (see houses()).
#   seven street shots (WHO): the passengers' outlines end at the glass's lower edge (see outlines()).
#   tri1.metro (0:24): the kit's metro train is a tube without ends. When it leaves you looked straight into the empty
#                      carriage, so the rear gets a wall, a dark window and two tail lamps.
#   tri7.bus, tri11.bus: the man in the bus door has all-white sneakers that look like bare feet in the warm bus light,
#                      so they are navy with a white sole there.
#   cmp4.L, cmp4.R, late4, tips4: the travel card stays in the hand on the walks too (see held()).
#   why3: the houses behind the bus slide on until they are out of the picture (see slide_on()).
#   end: the lamp that plays the low sun is no longer mirrored in the window in front of the front passenger (see no_mirror()).
# DA_DETAILS=0 turns them all off (to compare). Nothing here uses the shared random series (kit.py) and nothing you see in a set moves.
import os
import bpy
from kit import box, cyl, mat, M
import math

REAR = ('tri1.metro',)
SHOES = ('tri7.bus', 'tri11.bus')
NAVY = (0.055, 0.085, 0.17, 1.0)
SOLE_Z = 0.026          # rest height of the shoe mesh up to which it is sole (the lowest point is -0.015)

def rear(T):
    """close the rear end (x = -14 in the train's own frame) of longform/lf.py's metro train"""
    root = T['root']; body = next(o for o in root.children if o.name.startswith('tr_panelHi')).material_slots[0].material
    x, yc = -14.0, -1.6
    new = [box('tr_rear', (0.10, 2.78, 3.02), (x + 0.03, yc, 1.56), body, root, bevel=0.03),
           box('tr_rearwin', (0.02, 1.9, 0.95), (x - 0.025, yc, 1.95), M['black'], root, bevel=0.008),
           box('tr_rearstripe', (0.02, 2.7, 0.07), (x - 0.022, yc, 1.12), M['trainstripe'], root)]
    lamp = mat('da_tail', (0.6, 0.02, 0.015), 0.3, emit=(1.0, 0.05, 0.03), es=2.5)
    for sy in (-1, 1): new.append(cyl('tr_rearlamp', 0.07, 0.03, (x - 0.03, yc + sy * 1.08, 0.82), lamp, root, rot=(0, math.pi / 2, 0)))
    # seen and mirrored, but no part of the light: the carriage is lit exactly as in the frames before it comes into view
    for o in new: o.visible_diffuse = o.visible_shadow = False

def shoes(P):
    """navy uppers on the figure's own shoes; the sole keeps the shoe's white"""
    for o in P['root'].children_recursive:
        if o.type != 'MESH' or '.shoes' not in o.name: continue
        o.data = o.data.copy(); old = o.data.materials[0]; new = old.copy(); new.name = 'da_navyshoe'
        nt = new.node_tree; b = nt.nodes['Principled BSDF']; src = b.inputs['Base Color'].links[0].from_socket
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
        mx.inputs[0].default_value = 1.0; mx.inputs[7].default_value = NAVY
        nt.links.new(src, mx.inputs[6]); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
        o.data.materials.append(new); v = o.data.vertices
        for p in o.data.polygons:
            if max(v[i].co.z for i in p.vertices) > SOLE_Z: p.material_index = 1

def doorway():
    """the street bus's doorways, two pairs of surfaces that lay in one plane, so rounding chose per frame (or per door) what was seen.
    The floor: the box that cuts the doorway ended at exactly the height of the floor laid in there (0.47 m), and in tri1, tri5, tri8,
    tri10 and tri11 the bus's black inside flashed light and dark. Cut 3 mm deeper, the grey floor with its yellow edge always wins.
    The wall at 0.70-0.87 m: the yellow shell and the black skirt were cut by the same box (one door dark, the other orange, 0:07). The
    skirt and the window strip get a cut 3 mm wider on each side, so the shell always covers them, as on the outside of the bus."""
    cuts = [o for o in bpy.data.objects if o.name.split('.')[0] == 'vcut']; wide = {}
    for o in cuts:
        o.location.z -= 0.003
        n = o.copy(); n.name = 'vcutw'; n.data = o.data; o.users_collection[0].objects.link(n)
        n.scale.x *= (o.dimensions.x + 0.006) / o.dimensions.x; wide[o] = n
    for o in bpy.data.objects:
        if not o.name.startswith(('b_skirt', 'b_win')): continue
        for m in o.modifiers:
            if m.type == 'BOOLEAN' and m.object in wide: m.object = wide[m.object]
    return bool(cuts)

def houses():
    """the five houses that slide past the bus windows (lkit.set_bus_inside) share one front plane and overlap at random places: a house
    turned from grey to blue in one frame (bus11, 6:52). Each stands 3 mm behind the one before it."""
    H = sorted((o for o in bpy.data.objects if o.name.startswith('in_bld')), key=lambda o: o.name)
    for i, o in enumerate(H): o.location.y += 0.003 * i
    return bool(H)

WHO = ('hook', 'case1', 'caseA', 'caseB', 'caseC', 'rule2', 'land5')
def outlines():
    """the passengers' outlines in the street bus's windows (people.window_people) ended 5 cm below the glass, over the yellow side
    (1:08): cut off at the glass's lower edge (1.725 m). Only in shots rendered again from cut to cut; tri1, no2b and log2 keep it"""
    H = [o for o in bpy.data.objects if o.name.split('.')[0] == 'b_who']
    for o in H:
        for v in o.data.vertices: v.co.z = max(v.co.z, 1.728 - o.location.z)
    return bool(H)

# the travel card stays in the hand from the start of the shot (27 Dec 2026). The shots show the card only at the reader, because a
# card fitted anew every frame of a walk made the fingers flip; on the walks the hand held the phone, and the black phone turned into
# the white card in one frame, in view (2:14 to 2:21). Here the hand keeps the card, and the fingers the kept grip they have at the
# reader (grips.json), in every frame: nothing is fitted, so nothing can flip, and the fingers don't change between walk and reader
# either. Arm and body stay as they are. The number is the first frame with the phone again: one where the hand can't be seen.
CARD_TO = {'cmp4.L': {'in_you': 4110, 'in_man': 99999}, 'cmp4.R': {'m_you': 4278}, 'late4': {'in_you': 99999}, 'tips4': {'in_you': 5404}}
def held(pose, rid, S, store):
    """wraps the finished pose (it comes after jitter.steady)"""
    if os.environ.get('DA_DETAILS') == '0' or os.environ.get('DA_HELD') == '0': return pose
    from mathutils import Quaternion
    print('HELD on: the card stays in the hand in', *CARD_TO)
    def held_pose(scene, *a):
        r = pose(scene, *a)
        for k, to in CARD_TO.get(rid(), {}).items():
            if scene.frame_current >= to: continue
            P = S[k]; g = store()['%s r tap.%s' % (P['root'].name, P['card'].name)]
            for b, q in g['q'].items():
                pb = P['arm'].pose.bones[b]; pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = Quaternion(q)
            P['card'].location = g['loc']
            if not P.get('_card'):
                P['card'].scale = (1, 1, 1); P['ph'].scale = (1e-4, 1e-4, 1e-4); P['plight'].data.energy = 0
        return r
    return held_pose

# the houses outside the bus slide past in a 48 m loop and jump from 24 m behind the bus to 24 m in front of it (lkit.pose_bus_inside).
# why3's camera looks back along the bus and still sees them there: a house vanished from the window behind the seated man in one frame
# (1:36, 1:37 and 1:40, frames 2877, 2901 and 2985). There a house goes on for this many metres behind the bus first; by then the window frame has covered it,
# and the front end of the loop isn't in the picture. Every other shot was measured: none of them sees the jump.
SLIDE_ON = {'why3': (10.0, 7.0)}      # metres, and the shot's speed in m/s: a house already in front when the shot starts stays there
def slide_on(pose, rid, S, shot):
    """wraps the finished pose"""
    if os.environ.get('DA_DETAILS') == '0' or os.environ.get('DA_SLIDE') == '0': return pose
    print('SLIDE on: the houses slide out of the picture in', *SLIDE_ON)
    def slide_pose(scene, *a):
        r = pose(scene, *a)
        if rid() in SLIDE_ON:
            m, v = SLIDE_ON[rid()]; m = min(m, v * (scene.frame_current_final / 30.0 - shot(rid())[0]))      # what it has driven since the cut
            for o in S['in']['pass']:
                if o.name.startswith('in_bld') and o.location.x > 24.0 - m: o.location.x -= 48.0
        return r
    return slide_pose

def no_mirror():
    """the last shot's low sun is a square lamp of 1 m beside the bus's middle. From 6:59 on the camera is so far back that
    the far window mirrors it: a sharp beige plate in front of the front passenger. Only that window's glass leaves the
    lamp out (light linking), so everything the lamp lights stays as it was"""
    lamp = bpy.data.objects.get('in_endsun'); glass = [o for o in bpy.data.objects if o.name.startswith('in_wF_gl')]
    if lamp is None or not glass: return False
    col = bpy.data.collections.new('da_endsun_not')
    for o in glass: col.objects.link(o)
    for c in col.collection_objects: c.light_linking.link_state = 'EXCLUDE'
    lamp.light_linking.receiver_collection = col
    return True

def apply(ids, figs, train):
    if os.environ.get('DA_DETAILS') == '0': return
    done = ['doorway'] if doorway() else []
    if houses(): done.append('houses')
    if len(ids) == 1 and ids[0] in REAR and train: rear(train); done.append('rear')
    if len(ids) == 1 and ids[0] in SHOES:
        for P in figs:
            if P['root'].name == 'st_teen': shoes(P); done.append('shoes')
    if len(ids) == 1 and ids[0] in WHO and outlines(): done.append('outlines')
    if list(ids) == ['end'] and os.environ.get('DA_MIRROR') != '0' and no_mirror(): done.append('mirror')
    if done: print('DETAILS on:', ids[0], *done)
