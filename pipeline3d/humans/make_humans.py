"""pipeline3d/humans/make_humans.py: build the cast of real people for the Reels into one library file (cloud only).

Uses MPFB 2 (the MakeHuman plugin for Blender, GPL code; it only runs here, nothing of it ships) and MakeHuman asset
packs that are all CC0 (body, skins, hair, clothes, eyes, eyebrows: free for commercial use, no credit needed).
Output: humans.blend with one collection H_<name> per character (rigged with MPFB's game-engine rig, textures packed).
The PC never runs this: it gets the finished humans.blend in afk-assets/humans/ and human.py appends from it.

Setup (cloud, once; see HUMANS.md for the exact URLs and checksums):
    bash setup_humans.sh                     # MPFB 2.0.18 from extensions.blender.org + the CC0 packs
    ~/bpyenv/bin/python -I make_humans.py -- /tmp/hum/humans.blend
Character recipes live in CAST below (MakeHuman phenotype sliders 0..1, asset names as in the packs).
"""
import bpy, sys, os, json, importlib, traceback
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = argv[0] if argv else '/tmp/hum/humans.blend'
SKIN = argv[1] if len(argv) > 1 else 'ENHANCED_SSS'
import addon_utils
m = addon_utils.enable('bl_ext.user_default.mpfb', default_set=True)
if m is None:
    bpy.ops.extensions.package_install_files(filepath=os.environ.get('MPFB_ZIP', '/tmp/dl/mpfb/mpfb.zip'), repo='user_default', enable_on_install=True)
from bl_ext.user_default.mpfb.services.humanservice import HumanService
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
CAST = CH = {
 'pax_f': dict(ph=dict(gender=0.0, age=0.40, muscle=0.5, weight=0.45, height=0.5, proportions=0.6, cupsize=0.5, firmness=0.5,
               race=dict(asian=0.1, caucasian=0.8, african=0.1)),
               hair='rehmanpolanski_hair_bun_brown/rehmanpolanski_hair_bun_brown.mhclo', eyebrows='eyebrow001/eyebrow001.mhclo',
               clothes=['toigo_wool_pants/toigo_wool_pants.mhclo', 'toigo_fisherman_sweater/toigo_fisherman_sweater.mhclo', 'toigo_ankle_boots_female/toigo_ankle_boots_female.mhclo'],
               skin='young_caucasian_female/young_caucasian_female.mhmat'),
 'pax_m': dict(ph=dict(gender=1.0, age=0.5, muscle=0.5, weight=0.5, height=0.55, proportions=0.6, cupsize=0.5, firmness=0.5,
               race=dict(asian=0.1, caucasian=0.8, african=0.1)),
               hair='short02/short02.mhclo', eyebrows='eyebrow002/eyebrow002.mhclo', clothes=['male_casualsuit05/male_casualsuit05.mhclo', 'shoes03/shoes03.mhclo'],
               skin='young_caucasian_male/young_caucasian_male.mhmat'),
 'insp': dict(ph=dict(gender=1.0, age=0.6, muscle=0.55, weight=0.58, height=0.6, proportions=0.6, cupsize=0.5, firmness=0.5,
               race=dict(asian=0.1, caucasian=0.6, african=0.3)),
               hair='short04/short04.mhclo', eyebrows='eyebrow003/eyebrow003.mhclo', clothes=['toigo_male_suit_3/toigo_male_suit_3.mhclo', 'shoes04/shoes04.mhclo'],
               skin='middleage_african_male/middleage_african_male.mhmat'),
 'old_f': dict(ph=dict(gender=0.0, age=0.9, muscle=0.4, weight=0.55, height=0.4, proportions=0.5, cupsize=0.5, firmness=0.3,
               race=dict(asian=0.05, caucasian=0.9, african=0.05)),
               hair='bob02/bob02.mhclo', eyebrows='eyebrow004/eyebrow004.mhclo', clothes=['toigo_female_suit/toigo_female_suit.mhclo', 'toigo_flats/toigo_flats.mhclo'],
               skin='old_caucasian_female/old_caucasian_female.mhmat'),
}
def hide_under_clothes(bm, reach=0.045):
    # body skin that pokes through clothes: hide every body vertex whose outward normal hits a garment within reach
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get()
    cl = [o for o in bm.parent.children if o.type == 'MESH' and o != bm and not any(k in o.name for k in ('high-poly', 'eyebrow', 'eyelash', 'teeth', 'tongue'))
          and o.name.split('.')[-1] not in HAIRS]
    trees = []
    for o in cl:
        e = o.evaluated_get(dg); me = e.to_mesh()
        trees.append(BVHTree.FromPolygons([o.matrix_world @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]))
        e.to_mesh_clear()
    vg = bm.vertex_groups.new(name='Delete.auto'); idx = []
    mw = bm.matrix_world; n3 = mw.to_3x3()
    saved = [(m, m.show_viewport) for m in bm.modifiers]
    for m, _ in saved: m.show_viewport = False
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    eb = bm.evaluated_get(dg); bme = eb.to_mesh()          # shape keys applied (the macro body), no modifiers
    assert len(bme.vertices) == len(bm.data.vertices)
    for v in bme.vertices:
        p = mw @ v.co; n = (n3 @ v.normal).normalized()
        for t in trees:
            hit = t.ray_cast(p - n * 0.002, n, reach)             # skin just under a garment
            back = t.ray_cast(p + n * 0.002, -n, 0.025)          # skin poking out through a garment
            if hit[0] is not None or back[0] is not None: idx.append(v.index); break
    eb.to_mesh_clear()
    for m, sv in saved: m.show_viewport = sv
    vg.add(idx, 1.0, 'REPLACE')
    m = bm.modifiers.new('Delete.auto', 'MASK'); m.vertex_group = 'Delete.auto'; m.invert_vertex_group = True
    # keep the mask before the subdivision
    while bm.modifiers.find('Delete.auto') > 1: bpy.ops.object.modifier_move_up({'object': bm}, modifier='Delete.auto') if False else bm.modifiers.move(bm.modifiers.find('Delete.auto'), 1)
    print('hidden', len(idx), 'of', len(bm.data.vertices))
def _tree(o, dg):
    from mathutils.bvhtree import BVHTree
    e = o.evaluated_get(dg); me = e.to_mesh()
    t = BVHTree.FromPolygons([o.matrix_world @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); e.to_mesh_clear()
    return t
def hide_garment_layers(bm, clothes, reach=0.03, poke=0.012):
    # clothes are listed inner first: hide the parts of an inner garment that show through an outer one (a waistband
    # poking out of a sweater). Shoes and boots are left alone.
    kids = {o.name.split('.', 1)[-1]: o for o in bm.parent.children if o.type == 'MESH'}
    names = [c_.split('/')[0] for c_ in clothes]
    names = [n for n in names if n in kids and not any(w in n for w in ('shoes', 'boots', 'flats'))]
    dg = bpy.context.evaluated_depsgraph_get()
    for i, n in enumerate(names[:-1]):
        inner = kids[n]; outer = [_tree(kids[m], dg) for m in names[i + 1:]]
        saved = [(m, m.show_viewport) for m in inner.modifiers]
        for m, _ in saved: m.show_viewport = False
        dg.update(); e = inner.evaluated_get(dg); me = e.to_mesh()
        mw = inner.matrix_world; n3 = mw.to_3x3(); idx = []
        for v in me.vertices:
            p = mw @ v.co; nn = (n3 @ v.normal).normalized()
            for t in outer:
                if t.ray_cast(p + nn * 0.002, -nn, poke)[0] is not None: idx.append(v.index); break
        e.to_mesh_clear()
        for m, sv in saved: m.show_viewport = sv
        if idx:
            vg = inner.vertex_groups.new(name='Delete.layer'); vg.add(idx, 1.0, 'REPLACE')
            md = inner.modifiers.new('Delete.layer', 'MASK'); md.vertex_group = 'Delete.layer'; md.invert_vertex_group = True
            inner.modifiers.move(inner.modifiers.find('Delete.layer'), 1 if len(inner.modifiers) > 1 else 0)
        print('layer', n, 'hidden', len(idx))
    for n in names[1:]:       # outer layers sit a few millimetres out, so an inner hem never shows through
        o = kids[n]; d = o.modifiers.new('Layer.out', 'DISPLACE'); d.strength = 0.007; d.mid_level = 0.0
        o.modifiers.move(o.modifiers.find('Layer.out'), 1 if len(o.modifiers) > 1 else 0)
HAIRS = set()
only = argv[2].split(',') if len(argv) > 2 else list(CH)
x = 0
for name in only:
    c = CH[name]
    hi = HumanService._create_default_human_info_dict()
    hi['name'] = name; hi['phenotype'] = c['ph']; hi['rig'] = 'game_engine'
    hi['eyes'] = 'high-poly/high-poly.mhclo'; hi['eyebrows'] = c['eyebrows']; hi['eyelashes'] = 'eyelashes01/eyelashes01.mhclo'
    hi['hair'] = c['hair']; HAIRS.add(c['hair'].split('/')[0]); hi['clothes'] = c['clothes']
    hi['skin_mhmat'] = c['skin']; hi['skin_material_type'] = SKIN
    hi['eyes_material_type'] = 'PROCEDURAL_EYES'
    st = HumanService.get_default_deserialization_settings()
    try:
        bm = HumanService.deserialize_from_dict(hi, st)
    except Exception:
        traceback.print_exc(); continue
    hide_under_clothes(bm)
    hide_garment_layers(bm, c['clothes'])
    rig = bm.parent if bm.parent else None
    root = rig or bm
    root.location.x = x; x += 1.2
    col = bpy.data.collections.new('H_' + name); bpy.context.scene.collection.children.link(col)
    def grab(o):
        for c_ in list(o.users_collection): c_.objects.unlink(o)
        col.objects.link(o)
        for ch in o.children: grab(ch)
    grab(root)
    print('MADE', name, root.name, root.type, [ch.name for ch in root.children_recursive][:20])
try: bpy.ops.file.pack_all()
except Exception as e: print('pack failed', e)
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
print('SAVED', OUT)
