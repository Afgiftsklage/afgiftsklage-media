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
               hair='short02/short02.mhclo', eyebrows='eyebrow002/eyebrow002.mhclo', clothes=['male_casualsuit03/male_casualsuit03.mhclo', 'shoes03/shoes03.mhclo'],
               skin='young_caucasian_male/young_caucasian_male.mhmat'),
 'insp': dict(ph=dict(gender=1.0, age=0.6, muscle=0.55, weight=0.58, height=0.6, proportions=0.6, cupsize=0.5, firmness=0.5,
               race=dict(asian=0.1, caucasian=0.6, african=0.3)),
               hair='short04/short04.mhclo', eyebrows='eyebrow003/eyebrow003.mhclo', clothes=['toigo_male_suit_3/toigo_male_suit_3.mhclo', 'shoes04/shoes04.mhclo'],
               skin='middleage_african_male/middleage_african_male.mhmat', recolour='suit_3'),   # red patterned tie -> navy (DSB staff wear navy ties)
 # female train inspector (Reel 25: the DSB conductor in case 25-0462 is a woman), about 45: the women's trouser suit in the
 # men's navy suit colours (same texture layout: navy jacket + trousers, light-blue shirt), navy tie; cap via dress_inspector.
 'insp_f': dict(ph=dict(gender=0.0, age=0.654, muscle=0.5, weight=0.52, height=0.55, proportions=0.6, cupsize=0.5, firmness=0.45,
               race=dict(asian=0.05, caucasian=0.9, african=0.05)),
               hair='ponytail01/ponytail01.mhclo', eyebrows='eyebrow003/eyebrow003.mhclo',
               clothes=['toigo_female_suit_2/toigo_female_suit_2.mhclo', 'shoes04/shoes04.mhclo'],     # hair tied back under the cap, black shoes
               skin='middleage_caucasian_female/middleage_caucasian_female.mhmat', recolour='suit_2', recolour_fn='train_f'),
 # bus / metro inspector (Movia and Metro staff wear black: padded jacket, black trousers, light-blue shirt; no cap).
 # The quilted jacket outfit is recoloured below (RECOLOUR): jacket and jeans to black, the striped shirt to light blue.
 'insp_b': dict(ph=dict(gender=1.0, age=0.45, muscle=0.55, weight=0.55, height=0.58, proportions=0.6, cupsize=0.5, firmness=0.5,
               race=dict(asian=0.15, caucasian=0.75, african=0.1)),
               hair='short01/short01.mhclo', eyebrows='eyebrow001/eyebrow001.mhclo', clothes=['male_casualsuit05/male_casualsuit05.mhclo', 'shoes04/shoes04.mhclo'],
               skin='middleage_caucasian_male/middleage_caucasian_male.mhmat', recolour='casualsuit05'),
 # --- added 10 Dec 2026 evening for Reels 22, 23, 26 and the long videos (MakeHuman age slider: 0.1875 = 11 y, 0.5 = 25 y,
 #     1.0 = 90 y; linear between). Plain garments, tint them per Reel (white tees and the grey polo need a tint).
 'kid_10': dict(ph=dict(gender=0.0, age=0.169, muscle=0.5, weight=0.45, height=0.55, proportions=0.5, cupsize=0.0, firmness=0.5,
               race=dict(asian=0.1, caucasian=0.8, african=0.1)),
               hair='ponytail01/ponytail01.mhclo', eyebrows='eyebrow001/eyebrow001.mhclo',
               clothes=['toigo_wool_pants/toigo_wool_pants.mhclo', 'toigo_fisherman_sweater/toigo_fisherman_sweater.mhclo', 'shoes05/shoes05.mhclo'],
               skin='young_caucasian_female/young_caucasian_female.mhmat'),
 'kid_7': dict(ph=dict(gender=1.0, age=0.1125, muscle=0.5, weight=0.5, height=0.5, proportions=0.5, cupsize=0.0, firmness=0.5,
               race=dict(asian=0.1, caucasian=0.8, african=0.1)),
               hair='short02/short02.mhclo', eyebrows='eyebrow002/eyebrow002.mhclo',
               clothes=['cortu_cargo_pants/cortu_cargo_pants.mhclo', 'namuhekam_male_polo_shirt/namuhekam_male_polo_shirt.mhclo', 'shoes06/shoes06.mhclo'],
               skin='young_caucasian_male/young_caucasian_male.mhmat'),
 'kid_5': dict(ph=dict(gender=0.0, age=0.075, muscle=0.5, weight=0.55, height=0.5, proportions=0.5, cupsize=0.0, firmness=0.5,
               race=dict(asian=0.1, caucasian=0.8, african=0.1)),
               hair='bob01/bob01.mhclo', eyebrows='eyebrow001/eyebrow001.mhclo',
               clothes=['toigo_wool_pants/toigo_wool_pants.mhclo', 'joepal_crude_t-shirt_female/joepal_crude_t-shirt_female.mhclo', 'shoes05/shoes05.mhclo'],
               skin='young_caucasian_female/young_caucasian_female.mhmat'),
 'teen_m': dict(ph=dict(gender=1.0, age=0.299, muscle=0.45, weight=0.4, height=0.48, proportions=0.55, cupsize=0.0, firmness=0.5,
               race=dict(asian=0.1, caucasian=0.8, african=0.1)),
               hair='cortu_short_messy_hair/cortu_short_messy_hair.mhclo', eyebrows='eyebrow002/eyebrow002.mhclo',
               clothes=['male_casualsuit01/male_casualsuit01.mhclo', 'shoes05/shoes05.mhclo'],
               skin='young_caucasian_male/young_caucasian_male.mhmat'),
 'teen_f': dict(ph=dict(gender=0.0, age=0.277, muscle=0.45, weight=0.45, height=0.5, proportions=0.55, cupsize=0.35, firmness=0.5,
               race=dict(asian=0.3, caucasian=0.6, african=0.1)),
               hair='ponytail01/ponytail01.mhclo', eyebrows='eyebrow004/eyebrow004.mhclo',
               clothes=['cortu_cargo_pants/cortu_cargo_pants.mhclo', 'joepal_crude_t-shirt_female/joepal_crude_t-shirt_female.mhclo', 'shoes06/shoes06.mhclo'],
               skin='young_asian_female/young_asian_female.mhmat'),
 'com_f': dict(ph=dict(gender=0.0, age=0.63, muscle=0.45, weight=0.5, height=0.55, proportions=0.6, cupsize=0.5, firmness=0.5,
               race=dict(asian=0.1, caucasian=0.8, african=0.1)),
               hair='toigo_inverted_bob/toigo_inverted_bob.mhclo', eyebrows='eyebrow003/eyebrow003.mhclo',
               clothes=['toigo_female_double-breasted_suit/toigo_female_double-breasted_suit.mhclo', 'toigo_ankle_boots_female/toigo_ankle_boots_female.mhclo'],
               skin='middleage_caucasian_female/middleage_caucasian_female.mhmat'),
 'com_m': dict(ph=dict(gender=1.0, age=0.54, muscle=0.55, weight=0.5, height=0.6, proportions=0.6, cupsize=0.5, firmness=0.5,
               race=dict(asian=0.1, caucasian=0.3, african=0.6)),
               hair='short03/short03.mhclo', eyebrows='eyebrow003/eyebrow003.mhclo',
               clothes=['male_elegantsuit01/male_elegantsuit01.mhclo', 'shoes01/shoes01.mhclo'],
               skin='young_african_male/young_african_male.mhmat'),
 'driver': dict(ph=dict(gender=1.0, age=0.68, muscle=0.5, weight=0.62, height=0.55, proportions=0.5, cupsize=0.5, firmness=0.5,
               race=dict(asian=0.5, caucasian=0.45, african=0.05)),
               hair='short04/short04.mhclo', eyebrows='eyebrow002/eyebrow002.mhclo',
               clothes=['cortu_cargo_pants/cortu_cargo_pants.mhclo', 'namuhekam_male_polo_shirt/namuhekam_male_polo_shirt.mhclo', 'shoes04/shoes04.mhclo'],
               skin='middleage_asian_male/middleage_asian_male.mhmat'),
 'pax_f2': dict(ph=dict(gender=0.0, age=0.45, muscle=0.5, weight=0.5, height=0.52, proportions=0.6, cupsize=0.5, firmness=0.5,
               race=dict(asian=0.05, caucasian=0.25, african=0.7)),
               hair='afro01/afro01.mhclo', eyebrows='eyebrow001/eyebrow001.mhclo',
               clothes=['cortu_cargo_pants/cortu_cargo_pants.mhclo', 'toigo_basic_tucked_t-shirt/toigo_basic_tucked_t-shirt.mhclo', 'toigo_ankle_boots_female/toigo_ankle_boots_female.mhclo'],
               skin='young_african_female/young_african_female.mhmat'),
 'pax_m2': dict(ph=dict(gender=1.0, age=0.42, muscle=0.5, weight=0.45, height=0.5, proportions=0.6, cupsize=0.5, firmness=0.5,
               race=dict(asian=0.7, caucasian=0.25, african=0.05)),
               hair='short01/short01.mhclo', eyebrows='eyebrow002/eyebrow002.mhclo',
               clothes=['toigo_wool_pants/toigo_wool_pants.mhclo', 'elvs_crude_t-shirt_male/elvs_crude_t-shirt_male.mhclo', 'shoes02/shoes02.mhclo'],
               skin='young_asian_male/young_asian_male.mhmat'),
 'old_f': dict(ph=dict(gender=0.0, age=0.9, muscle=0.4, weight=0.55, height=0.4, proportions=0.5, cupsize=0.5, firmness=0.3,
               race=dict(asian=0.05, caucasian=0.9, african=0.05)),
               hair='bob02/bob02.mhclo', eyebrows='eyebrow004/eyebrow004.mhclo', clothes=['toigo_female_suit_2/toigo_female_suit_2.mhclo', 'toigo_flats/toigo_flats.mhclo'],
               skin='old_caucasian_female/old_caucasian_female.mhmat', recolour='suit_2'),   # trouser suit (a skirt tears when she sits)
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
def recolour_casualsuit05(o):
    """the quilted jacket outfit as a bus inspector's: jacket and jeans black (folds and quilting kept), shirt light blue"""
    import numpy as np, colorsys
    for sl in o.material_slots:
        m = sl.material
        if not m or not m.use_nodes: continue
        tex = next((n for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image and 'diffuse' in n.image.name.lower()), None)
        if tex is None: continue
        im = tex.image; w, h = im.size
        px = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(px); px = px.reshape(h, w, 4)
        rgb = px[..., :3]; L = rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32)
        mx = rgb.max(-1); mn = rgb.min(-1); sat = np.where(mx > 1e-4, (mx - mn) / np.maximum(mx, 1e-4), 0)
        v = (np.arange(h)[:, None] + 0.5) / h; u = (np.arange(w)[None, :] + 0.5) / w
        jeans = (u < 0.6) & (v < 0.42)
        reddish = (rgb[..., 0] > rgb[..., 2] * 1.15) & (sat > 0.3)
        r = 14                                                  # grow the red stripes over the dark gaps between them
        c = np.pad(reddish.astype(np.float32), r).cumsum(0).cumsum(1)
        box = c[2 * r:, 2 * r:] - c[:-2 * r, 2 * r:] - c[2 * r:, :-2 * r] + c[:-2 * r, :-2 * r]
        box = np.pad(box, ((0, h - box.shape[0]), (0, w - box.shape[1])))
        shirt = ~jeans & (box > 0.04 * (2 * r) ** 2)      # incl. the black stripes (unused UV space may turn blue: harmless)
        cloth = L > 0.004                                      # the black background stays black
        def detail(mask, lo, hi):
            mean = max(float(L[mask & cloth].mean()), 1e-3) if (mask & cloth).any() else 0.2
            return np.clip(lo + (hi - lo) * (L / mean), 0, 2.0)
        def lin(hx):
            c = [int(hx[i:i + 2], 16) / 255 for i in (1, 3, 5)]
            return np.array([((a + 0.055) / 1.055) ** 2.4 if a > 0.04045 else a / 12.92 for a in c], np.float32)
        jk, tr, sh = lin('#1b1d22'), lin('#202126'), lin('#a9c2df')
        jacket = cloth & ~jeans & ~shirt
        out = rgb.copy()
        out[jacket] = (jk * detail(jacket, 0.55, 0.45)[..., None])[jacket]
        out[jeans & cloth] = (tr * detail(jeans, 0.6, 0.4)[..., None])[jeans & cloth]
        out[shirt] = (sh * detail(shirt, 0.88, 0.12)[..., None])[shirt]
        px[..., :3] = out
        new = bpy.data.images.new(im.name + '_insp', w, h, alpha=True)
        new.pixels.foreach_set(px.ravel()); new.pack()
        tex.image = new
        print('recoloured', o.name, m.name, 'jacket', int(jacket.sum()), 'jeans', int((jeans & cloth).sum()), 'shirt', int(shirt.sum()))
def recolour_suit_2(o, hexcol='#5d6b7e'):
    """the magenta trouser suit as a calm slate blue-grey (the white shirt and tie stay)"""
    import numpy as np
    for sl in o.material_slots:
        m = sl.material
        if not m or not m.use_nodes: continue
        tex = next((n for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image and 'norm' not in n.image.name.lower() and 'spec' not in n.image.name.lower()), None)
        if tex is None: continue
        im = tex.image; w, h = im.size
        px = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(px); px = px.reshape(h, w, 4)
        rgb = px[..., :3]; L = rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32)
        mx = rgb.max(-1); mn = rgb.min(-1); sat = np.where(mx > 1e-4, (mx - mn) / np.maximum(mx, 1e-4), 0)
        mag = (sat > 0.3) & (rgb[..., 0] > rgb[..., 1] * 1.3) & (rgb[..., 2] > rgb[..., 1] * 1.2)
        c = [int(hexcol[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        c = np.array([((a + 0.055) / 1.055) ** 2.4 if a > 0.04045 else a / 12.92 for a in c], np.float32)
        mean = max(float(L[mag].mean()), 1e-3) if mag.any() else 0.3
        out = rgb.copy(); out[mag] = (c * np.clip(0.55 + 0.45 * L / mean, 0, 2)[..., None])[mag]
        px[..., :3] = out
        new = bpy.data.images.new(im.name + '_slate', w, h, alpha=True); new.pixels.foreach_set(px.ravel()); new.pack()
        tex.image = new
        print('recoloured', o.name, int(mag.sum()))
def _tie_navy(px, hexcol='#1d2638'):
    """the tie strip of the toigo suit atlas (top right): saturated pattern pixels -> navy, keeping a faint pattern"""
    import numpy as np
    h, w = px.shape[:2]
    # Blender pixel rows run bottom-up: the tie sits at x 1749-1906, y 77-528 from the top of the 2048 atlas
    x0, x1 = int(w * 1740 / 2048), int(w * 1915 / 2048); y0, y1 = h - int(h * 540 / 2048), h - int(h * 70 / 2048)
    reg = px[y0:y1, x0:x1, :3]
    mx = reg.max(-1); mn = reg.min(-1); sat = np.where(mx > 1e-4, (mx - mn) / np.maximum(mx, 1e-4), 0)
    m = (reg[..., 0] > reg[..., 2] * 1.15) | (mn > 0.45)            # the red / light tie pattern, not the navy cloth
    c = np.array([int(hexcol[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)      # byte images hold sRGB values
    L = reg @ np.array([0.2126, 0.7152, 0.0722], np.float32); mean = max(float(L[m].mean()), 1e-3) if m.any() else 0.2
    out = reg.copy(); out[m] = (c * np.clip(0.8 + 0.2 * L / mean, 0.5, 1.4)[..., None])[m]
    px[y0:y1, x0:x1, :3] = out
    return int(m.sum())
def _atlas(o, fn, suffix, src=None):
    import numpy as np
    for sl in o.material_slots:
        m = sl.material
        if not m or not m.use_nodes: continue
        tex = next((n for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image and 'norm' not in n.image.name.lower() and 'spec' not in n.image.name.lower()), None)
        if tex is None: continue
        im = bpy.data.images.load(src) if src else tex.image
        w, h = im.size
        px = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(px); px = px.reshape(h, w, 4)
        n = fn(px)
        new = bpy.data.images.new(tex.image.name + suffix, w, h, alpha=True); new.pixels.foreach_set(px.ravel()); new.pack()
        tex.image = new
        print('recoloured', o.name, suffix, n)
def recolour_suit_3(o):
    _atlas(o, _tie_navy, '_navytie')
def recolour_train_f(o):
    """women's suit 2 shares the men's suit 3 atlas layout: take the men's navy suit image, navy tie"""
    src = os.path.join(os.path.expanduser('~/.config/blender/5.3/extensions/.user/user_default/mpfb/data/clothes'), 'toigo_male_suit_3', 'NewSuit3.png')
    _atlas(o, _tie_navy, '_trainnavy', src)
RECOLOUR = {'casualsuit05': recolour_casualsuit05, 'suit_2': recolour_suit_2, 'suit_3': recolour_suit_3, 'train_f': recolour_train_f}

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
    if c.get('recolour'):
        for o in (bm.parent.children if bm.parent else bm.children):
            if c['recolour'] in o.name.lower(): RECOLOUR[c.get('recolour_fn', c['recolour'])](o)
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
