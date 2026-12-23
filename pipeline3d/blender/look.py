# pipeline3d/blender/look.py: the "pro look" for every Blender Reel and long video (approved by Mads 7 Dec 2026).
# Proven on the look-test clip (pipeline3d/looktest/, OneDrive Video/look-test-clip): Cycles with real bounce light,
# physically based surfaces instead of glowing ones, vinyl-toy figures, a wet street, a real (CC0) city photo as the
# sky and the light, mist, bloom and a vignette. It works on the scenes kit.py, lkit.py, metro.py and rail.py already
# build: nothing moves, only the surfaces, the lights, the world and the renderer change.
#
# Turn it on with look=1 on the command line (any kit Reel or long video), e.g.
#   blender -b --python reels/19-x/shots.py -- still 50 64 3.2 look=1
#   blender -b --python long/01-check-ind-da/blender/shots.py -- seq 100 256 all look=1
# The <samples> argument then means Cycles samples (finals: 256; tests: 32-64).
# Hooks (no API change for shots.py or lkit.py): kit.build_base() calls enable(), kit.setup_glare() (which kit.run and
# lkit.run_long both call after building and setting the samples) calls finish().
# The world follows whatever the shot sets on the world's 'Background' node (kit night street, lkit env('day'/'metro'/
# 'dark'/...)): a bright sky colour = day city photo, a dark colour with strength >= 1.5 = night city photo, otherwise a
# plain dark world (stage, desk, metro). Force one with pworld=1 (night), 2 (day), 3 (dark), or look.force_world('day').
# Never import PIL here: Blender's own Python on the PC has no Pillow.
import bpy, math, os, sys
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
# CC0 Poly Haven files (fetch once with fetch_assets.py; see LOOK.md). AFK_ASSETS wins; else a folder next to the repo.
ASSET_DIRS = [os.environ.get('AFK_ASSETS', ''), os.path.join(REPO, '..', 'afk-assets'), '/tmp/ph/dl']
HDRI = {'night': 'hansaplatz_4k.hdr', 'day': 'buikslotermeerplein_4k.hdr'}

# look tunables (any key=value on the command line overrides one; kit.K holds them)
D = dict(look=0, gpu=1, pworld=0,
         hdri=0.35, hdri_bg=0.55, bgclamp=1.2, hdri_rot=270,           # night city photo: light / backdrop / rotation
         dhdri=0.9, dhdri_bg=1.0, dbgclamp=6.0, dhdri_rot=0, dsun=0.55,  # day photo; dsun scales the kit sun by day
         wet=0.55, mist=0.22, dmist=0.10, pbloom=0.6, pbth=2.5, vign=0.62,
         xnight=0.0, xday=0.0, xdark=0.0,                                # exposure offsets per world
         city=1, glow=0.6, lglossy=1, scr=0.3,                          # city=1 hides the kit sky card (photo behind)
         mega=0, mega_road=0, mflip=0, mt_road=2.0, mt_pave=2.0, mt_kerb=1.0,   # mega=1: Megascans paving (afk-assets/megascans/<slot>/, Fab licence, private)
         ms_road=1.0, ms_pave=1.6, ms_kerb=1.0, mev=0.45)                   # ms_*: slab scale (pave 1.6: ~30 cm scan slabs -> ~50 cm fliser), mev: evens out the light/dark slab tones
# Megascans (Mads 9 Dec 2026, after the look test): mega=1 swaps only the pavement (road with mega_road=1); mflip=1 flipped normals (looked the same).
# mt_* on the command line = metres per repeat outright; otherwise scan size from prep.py's size.txt x ms_*.
MT_SET = {a.split('=')[0] for a in sys.argv if a.startswith('mt_') and '=' in a}
LOG = {}

def K():
    import kit
    for k, v in D.items(): kit.K.setdefault(k, float(v))
    return kit.K
def on():
    try:
        import kit
        return kit.K.get('look', 0) >= 1
    except Exception: return False
def asset(rel):
    for d in ASSET_DIRS:
        if d and os.path.exists(os.path.join(d, rel)): return os.path.join(d, rel)
    return None

# ================================================================ materials
def _fresh(m):
    """clear a material to output + a Principled BSDF that keeps the name 'Principled BSDF' (kit helpers look it up)"""
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new('ShaderNodeOutputMaterial'); b = nt.nodes.new('ShaderNodeBsdfPrincipled'); b.name = 'Principled BSDF'
    nt.links.new(b.outputs[0], o.inputs[0]); return nt, b
def _img(nt, path, color=True):
    n = nt.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(path, check_existing=True)
    if not color: n.image.colorspace_settings.name = 'Non-Color'
    return n
def ground(m, folder, tile, tint, even=0.0, wet=0.0, box=False, bump=1.0, puddle=0.35, fallback=(0.05, 0.055, 0.065), frough=0.4):
    """scanned surface (Poly Haven), mapped in metres by object position, with puddles where it is wet"""
    T = {k: asset(os.path.join(folder, k + '.jpg')) for k in ('diff', 'nor', 'rough')}
    nt, b = _fresh(m)
    if not all(T.values()):
        LOG.setdefault('missing', []).append(folder)
        b.inputs['Base Color'].default_value = (*fallback, 1); b.inputs['Roughness'].default_value = frough; return m
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1 / tile,) * 3; nt.links.new(tc.outputs['Object'], mp.inputs[0])
    di = _img(nt, T['diff']); ro = _img(nt, T['rough'], False); no = _img(nt, T['nor'], False)
    for n in (di, ro, no):
        if box: n.projection = 'BOX'; n.projection_blend = 0.2
        nt.links.new(mp.outputs[0], n.inputs[0])
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = bump; nt.links.new(no.outputs[0], nm.inputs['Color'])
    tn = nt.nodes.new('ShaderNodeMix'); tn.data_type = 'RGBA'; tn.blend_type = 'MULTIPLY'; tn.inputs['Factor'].default_value = 1.0
    src = di.outputs[0]
    if even > 0:   # Megascans paving: desaturate and pull every slab towards one grey, so slabs read even (grain stays in normal/roughness)
        bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(di.outputs[0], bw.inputs[0])
        ds = nt.nodes.new('ShaderNodeMix'); ds.data_type = 'RGBA'; ds.inputs['Factor'].default_value = 0.6
        nt.links.new(di.outputs[0], ds.inputs['A']); nt.links.new(bw.outputs[0], ds.inputs['B'])
        ev = nt.nodes.new('ShaderNodeMix'); ev.data_type = 'RGBA'; ev.inputs['Factor'].default_value = even
        nt.links.new(ds.outputs['Result'], ev.inputs['A']); ev.inputs['B'].default_value = (0.30, 0.30, 0.31, 1); src = ev.outputs['Result']
    nt.links.new(src, tn.inputs['A']); tn.inputs['B'].default_value = (*tint, 1)
    if wet > 0:
        nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = puddle; nz.inputs['Detail'].default_value = 6; nz.inputs['Roughness'].default_value = 0.62
        nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
        cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = 0.46; cr.color_ramp.elements[1].position = 0.56
        nt.links.new(nz.outputs['Fac'], cr.inputs[0])
        w1 = nt.nodes.new('ShaderNodeMath'); w1.operation = 'MAXIMUM'; w1.inputs[1].default_value = wet * 0.5; nt.links.new(cr.outputs[0], w1.inputs[0])
        w2 = nt.nodes.new('ShaderNodeMath'); w2.operation = 'MULTIPLY'; w2.inputs[1].default_value = min(1.0, wet * 1.6); nt.links.new(w1.outputs[0], w2.inputs[0])
        r2 = nt.nodes.new('ShaderNodeMix'); r2.data_type = 'FLOAT'; nt.links.new(w2.outputs[0], r2.inputs['Factor'])
        nt.links.new(ro.outputs[0], r2.inputs['A']); r2.inputs['B'].default_value = 0.03; nt.links.new(r2.outputs['Result'], b.inputs['Roughness'])
        dk = nt.nodes.new('ShaderNodeMix'); dk.data_type = 'RGBA'; dk.blend_type = 'MULTIPLY'; nt.links.new(w2.outputs[0], dk.inputs['Factor'])
        nt.links.new(tn.outputs['Result'], dk.inputs['A']); dk.inputs['B'].default_value = (0.42, 0.42, 0.45, 1); nt.links.new(dk.outputs['Result'], b.inputs['Base Color'])
        ns = nt.nodes.new('ShaderNodeMath'); ns.operation = 'SUBTRACT'; ns.inputs[0].default_value = bump; nt.links.new(w2.outputs[0], ns.inputs[1])
        nt.links.new(ns.outputs[0], nm.inputs['Strength'])
    else:
        nt.links.new(ro.outputs[0], b.inputs['Roughness']); nt.links.new(tn.outputs['Result'], b.inputs['Base Color'])
    nt.links.new(nm.outputs[0], b.inputs['Normal'])
    return m
def knit(m, col):
    """knitted wool in the brand colour: the scan's light and shade, greyscale, lifted, times the colour"""
    ground(m, 'knitted_fleece', 0.12, (1, 1, 1), box=True, bump=1.5, fallback=col, frough=0.8)
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Sheen Weight'].default_value = 1.0
    di = [n for n in nt.nodes if n.type == 'TEX_IMAGE' and 'diff' in (n.image.filepath if n.image else '')]
    if not di: return m
    bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(di[0].outputs[0], bw.inputs[0])
    lv = nt.nodes.new('ShaderNodeMapRange'); lv.inputs['From Max'].default_value = 0.6; lv.inputs['To Min'].default_value = 0.72; lv.inputs['To Max'].default_value = 1.15
    nt.links.new(bw.outputs[0], lv.inputs['Value'])
    mu = nt.nodes.new('ShaderNodeMix'); mu.data_type = 'RGBA'; mu.blend_type = 'MULTIPLY'; mu.inputs['Factor'].default_value = 1.0
    nt.links.new(lv.outputs[0], mu.inputs['A']); mu.inputs['B'].default_value = (*col[:3], 1); nt.links.new(mu.outputs['Result'], b.inputs['Base Color'])
    return m
def grime(m, strength=0.4, z0=0.35, z1=1.3):
    """road dirt rising from the bottom of a painted body"""
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; base = b.inputs['Base Color']
    src = base.links[0].from_socket if base.is_linked else None; col = tuple(base.default_value)
    ge = nt.nodes.new('ShaderNodeNewGeometry'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(ge.outputs['Position'], sp.inputs[0])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = z1; mr.inputs['From Max'].default_value = z0; nt.links.new(sp.outputs['Z'], mr.inputs['Value'])
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 7; nz.inputs['Detail'].default_value = 8; nt.links.new(ge.outputs['Position'], nz.inputs['Vector'])
    mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; nt.links.new(mr.outputs[0], mu.inputs[0]); nt.links.new(nz.outputs['Fac'], mu.inputs[1])
    m2 = nt.nodes.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; m2.inputs[1].default_value = strength * 2; nt.links.new(mu.outputs[0], m2.inputs[0])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.clamp_factor = True; nt.links.new(m2.outputs[0], mx.inputs['Factor'])
    if src: nt.links.new(src, mx.inputs['A'])
    else: mx.inputs['A'].default_value = col
    mx.inputs['B'].default_value = (0.05, 0.045, 0.035, 1); nt.links.new(mx.outputs['Result'], base)
    rr = nt.nodes.new('ShaderNodeMix'); rr.data_type = 'FLOAT'; nt.links.new(m2.outputs[0], rr.inputs['Factor'])
    rr.inputs['A'].default_value = b.inputs['Roughness'].default_value; rr.inputs['B'].default_value = 0.8; nt.links.new(rr.outputs['Result'], b.inputs['Roughness'])

def _set(b, **kw):
    names = dict(col='Base Color', rough='Roughness', metal='Metallic', coat='Coat Weight', sss='Subsurface Weight',
                 trans='Transmission Weight', ior='IOR', sheen='Sheen Weight', es='Emission Strength', alpha='Alpha')
    for k, v in kw.items():
        s = b.inputs[names[k]]
        s.default_value = (*v[:3], 1) if k == 'col' else v
    if 'coat' in kw: b.inputs['Coat Roughness'].default_value = 0.04
    if 'sss' in kw: b.inputs['Subsurface Radius'].default_value = (0.06, 0.04, 0.03); b.inputs['Subsurface Scale'].default_value = 0.05
def _bsdf(m):
    if not m.use_nodes or not m.node_tree: return None
    b = m.node_tree.nodes.get('Principled BSDF')
    return b if b and b.type == 'BSDF_PRINCIPLED' else None
def _col(b): return tuple(b.inputs['Base Color'].default_value)[:3]

def _surf(slot, ph, tile, tint):
    """(folder, tile, tint) for road/pave/kerb: Megascans when mega=1 and afk-assets/megascans/<slot>/ has diff/nor/rough.jpg
    (made by pipeline3d/looktest/megascans/prep.py; tile = the scan's real size in metres, untinted), else Poly Haven"""
    k = K(); f = os.path.join('megascans', slot + ('_flip' if k.get('mflip', 0) >= 1 else ''))
    if k.get('mega', 0) >= 1 and (slot != 'road' or k.get('mega_road', 0) >= 1):
        if all(asset(os.path.join(f, n + '.jpg')) for n in ('diff', 'nor', 'rough')):
            t = k['mt_' + slot]; sz = asset(os.path.join(f, 'size.txt'))
            if ('mt_' + slot) not in MT_SET:
                if sz:
                    try: t = float(open(sz).read().strip())
                    except ValueError: pass
                t *= k['ms_' + slot]
            LOG.setdefault('mega', []).append('%s:%s@%gm' % (slot, f, t)); return f, t, (1.0, 1.0, 1.0), k['mev'] if slot == 'pave' else 0.0
        LOG.setdefault('mega_polyhaven', []).append(slot)                 # no Megascans scan for this slot (e.g. kerb): Poly Haven
    return ph, tile, tint, 0.0
VINYL = {'you', 'pB', 'pC', 'pD', 'pE', 'redp', 'skin'}
LIGHTS = {'amber', 'headl', 'tail', 'lampm', 'strip', 'screen', 'token', 'rdot', 'winA', 'winB', 'doorglow'}
def upgrade_materials():
    """every kit-made material becomes a physically based one; real lights and screens keep their glow"""
    k = K(); done = []
    for m in list(bpy.data.materials):
        if m.get('afk_pro'): continue
        b = _bsdf(m)
        if b is None: continue
        n = m.name.split('.')[0]; col = _col(b); es = b.inputs['Emission Strength'].default_value
        lit = b.inputs['Emission Color'].is_linked or b.inputs['Emission Strength'].is_linked
        if n == 'road': ground(m, *_surf('road', 'asphalt_04', 3.0, (0.62, 0.64, 0.7)), wet=k['wet'], bump=0.8, fallback=(0.03, 0.035, 0.045), frough=0.3)
        elif n == 'pave': ground(m, *_surf('pave', 'granite_tile', 1.6, (0.75, 0.77, 0.8)), wet=k['wet'] * 0.8, puddle=0.5, fallback=(0.12, 0.13, 0.15), frough=0.45)
        elif n == 'kerb': ground(m, *_surf('kerb', 'concrete_pavement', 1.2, (0.8, 0.8, 0.82)), wet=k['wet'] * 0.5, box=True, bump=0.6, fallback=(0.2, 0.2, 0.21), frough=0.5)
        elif n == 'bus':
            _set(b, rough=0.32, coat=1.0, es=0.0); grime(m)
        elif n in ('busroof', 'sign', 'pole', 'band'): _set(b, rough=0.4, coat=0.6, es=0.25 if n == 'sign' else 0.0)
        elif n == 'dash': _set(b, col=(0.75, 0.75, 0.72), rough=0.45)
        elif n == 'hub': _set(b, col=(0.7, 0.72, 0.74), rough=0.28, metal=1.0)
        elif n == 'metal': _set(b, rough=0.35, metal=0.6, coat=0.4)
        elif n == 'dark': _set(b, rough=0.45, coat=0.3)
        elif n == 'tyre': _set(b, col=(0.012, 0.012, 0.012), rough=0.82)
        elif n == 'phone': _set(b, rough=0.25, metal=0.8, coat=0.6)
        elif n == 'winoff': _set(b, coat=1.0)
        elif n == 'sglass': _set(b, col=(0.9, 0.95, 1.0), rough=0.02, trans=1.0, ior=1.5, alpha=1.0)
        elif n in ('glass', 'glass2', 'door'):   # bus windows: a lit cabin behind glass (the kit bus has no full interior)
            _set(b, rough=0.05, coat=1.0, es=es * k['glow'])
        elif n in VINYL: _set(b, rough=0.34, coat=0.35, sss=0.25, es=0.0)
        elif n == 'scarf': knit(m, col)
        elif n in ('uni', 'cap', 'seat'): _set(b, rough=0.8, sheen=0.6, es=0.0)
        elif n == 'paper': _set(b, rough=0.6, sheen=0.2, es=min(es, 0.12))
        elif n.startswith('bld'): _set(b, rough=0.85, es=0.0)
        elif n == 'screen':   # the kit phone's flat screen (colour from o.color): EEVEE strength blows out in Cycles
            for nd in m.node_tree.nodes:
                if nd.type == 'MATH' and nd.operation == 'MULTIPLY': nd.inputs[1].default_value *= k['scr']
            _set(b, col=(0.01, 0.01, 0.012), rough=0.15, coat=1.0)   # a display is black glass: its own light only
        elif n in LIGHTS or lit or es >= 2.5: pass                         # real lights, screens, figures lit by colour
        elif n == 'sky': pass                                             # hidden in city mode; lkit daylight() edits it
        else: _set(b, es=0.0)                                             # anything else: no fake glow
        m['afk_pro'] = 1; done.append(n)
    LOG['materials'] = len(done)

# ================================================================ world: city photos + plain dark, chosen per shot
W = {'mode': None, 'force': None, 'xlast': None, 'slast': None}
def force_world(name):
    """'night' | 'day' | 'dark' | None (None = follow the shot's world colour)"""
    W['force'] = name; sync(bpy.context.scene)
def _build_world(sc):
    w = sc.world or bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True; nt = w.node_tree
    for n in list(nt.nodes):
        if n.type == 'PRINCIPLED_VOLUME' or n.type == 'VOLUME_SCATTER': nt.nodes.remove(n)   # mist pass instead (cheap in Cycles)
    ctrl = nt.nodes.get('Background')
    if ctrl is None: ctrl = nt.nodes.new('ShaderNodeBackground'); ctrl.name = 'Background'
    out = [n for n in nt.nodes if n.type == 'OUTPUT_WORLD'][0]
    env = nt.nodes.new('ShaderNodeTexEnvironment'); env.name = 'pro_env'
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.name = 'pro_rot'
    nt.links.new(tc.outputs['Generated'], mp.inputs[0]); nt.links.new(mp.outputs[0], env.inputs[0])
    hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.name = 'pro_sat'; nt.links.new(env.outputs[0], hs.inputs['Color'])
    tint = nt.nodes.new('ShaderNodeMix'); tint.name = 'pro_tint'; tint.data_type = 'RGBA'; tint.blend_type = 'MULTIPLY'
    nt.links.new(hs.outputs[0], tint.inputs['A'])
    # below the horizon the photo is replaced by a plain ground colour: no photographed pavement, people or graffiti
    # ever shows in a reflection (our own ground covers it for the camera anyway)
    sz = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sz.inputs[0])
    hz = nt.nodes.new('ShaderNodeMapRange'); hz.inputs['From Min'].default_value = -0.04; hz.inputs['From Max'].default_value = 0.0
    hz.inputs['To Min'].default_value = 1.0; hz.inputs['To Max'].default_value = 0.0; nt.links.new(sz.outputs['Z'], hz.inputs['Value'])
    gm = nt.nodes.new('ShaderNodeMix'); gm.name = 'pro_ground'; gm.data_type = 'RGBA'; gm.clamp_factor = True
    nt.links.new(hz.outputs[0], gm.inputs['Factor']); nt.links.new(tint.outputs['Result'], gm.inputs['A'])
    gm.inputs['B'].default_value = (0.02, 0.022, 0.026, 1)
    tint = gm   # everything below uses the masked photo
    lp = nt.nodes.new('ShaderNodeLightPath')
    bl = nt.nodes.new('ShaderNodeBackground'); bl.name = 'pro_light'; nt.links.new(tint.outputs['Result'], bl.inputs['Color'])
    # the backdrop the camera sees is clamped, so the photo's lamps glow instead of blooming over the figures
    sp = nt.nodes.new('ShaderNodeSeparateColor'); cb = nt.nodes.new('ShaderNodeCombineColor'); nt.links.new(tint.outputs['Result'], sp.inputs[0])
    for ch in ('Red', 'Green', 'Blue'):
        mn = nt.nodes.new('ShaderNodeMath'); mn.operation = 'MINIMUM'; mn.name = 'pro_clamp_' + ch
        nt.links.new(sp.outputs[ch], mn.inputs[0]); nt.links.new(mn.outputs[0], cb.inputs[ch])
    bc = nt.nodes.new('ShaderNodeBackground'); bc.name = 'pro_back'; nt.links.new(cb.outputs[0], bc.inputs['Color'])
    mx = nt.nodes.new('ShaderNodeMixShader'); mx.name = 'pro_mix'; nt.links.new(lp.outputs['Is Camera Ray'], mx.inputs[0])
    nt.links.new(bl.outputs[0], mx.inputs[1]); nt.links.new(bc.outputs[0], mx.inputs[2])
    w.mist_settings.start = 6; w.mist_settings.depth = 70; w.mist_settings.falloff = 'QUADRATIC'
    return w
def _classify(sc):
    k = K()
    if W['force']: return W['force']
    if k['pworld'] >= 1: return {1: 'night', 2: 'day', 3: 'dark'}[int(k['pworld'])]
    ctrl = sc.world.node_tree.nodes.get('Background')
    c = ctrl.inputs[0].default_value; s = ctrl.inputs[1].default_value
    lum = 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    if lum > 0.2: return 'day'
    return 'night' if s >= 1.5 else 'dark'
CITY = []
def _city_objs():
    if not CITY:
        for o in bpy.data.objects:
            if o.type != 'MESH' or not o.material_slots or o.material_slots[0].material is None: continue
            mn = o.material_slots[0].material.name.split('.')[0]
            far = o.matrix_world.translation.y > 3.0 and o.matrix_world.translation.z > -20
            if mn == 'sky' or (far and (mn.startswith('bld') or mn in ('winA', 'winB', 'winoff', 'tree', 'trunk'))): CITY.append(o)
    return CITY
def sync(sc, *args):
    """match the world, sun, mist and exposure to the shot (called after every pose; changes only on a switch)"""
    if sc.world is None or sc.world.node_tree.nodes.get('pro_env') is None: return
    k = K(); mode = _classify(sc); nt = sc.world.node_tree; out = [n for n in nt.nodes if n.type == 'OUTPUT_WORLD'][0]
    if mode != W['mode']:
        W['mode'] = mode; env = nt.nodes['pro_env']
        f = asset(HDRI.get(mode, '')) if mode in HDRI else None
        if f:
            env.image = bpy.data.images.load(f, check_existing=True)
            day = mode == 'day'
            nt.nodes['pro_rot'].inputs['Rotation'].default_value = (0, 0, math.radians(k['dhdri_rot'] if day else k['hdri_rot']))
            nt.nodes['pro_sat'].inputs['Saturation'].default_value = 0.9 if day else 0.55
            tint = nt.nodes['pro_tint']; tint.inputs['Factor'].default_value = 0.25 if day else 0.8; tint.inputs['B'].default_value = (0.55, 0.7, 1.0, 1)
            nt.nodes['pro_ground'].inputs['B'].default_value = (0.16, 0.16, 0.17, 1) if day else (0.02, 0.022, 0.026, 1)
            nt.nodes['pro_light'].inputs['Strength'].default_value = k['dhdri'] if day else k['hdri']
            nt.nodes['pro_back'].inputs['Strength'].default_value = k['dhdri_bg'] if day else k['hdri_bg']
            for ch in ('Red', 'Green', 'Blue'): nt.nodes['pro_clamp_' + ch].inputs[1].default_value = k['dbgclamp'] if day else k['bgclamp']
            nt.links.new(nt.nodes['pro_mix'].outputs[0], out.inputs['Surface'])
        else:
            if mode in HDRI: LOG.setdefault('missing', []).append(HDRI[mode])
            nt.links.new(nt.nodes['Background'].outputs[0], out.inputs['Surface'])   # the shot's own plain world
        for o in _city_objs():          # the photo is the city: the kit's sky card, far-side blocks and trees step aside
            o.hide_render = bool(f) and k['city'] >= 1
        g = bpy.data.node_groups.get('ProComp')
        if g:
            g.nodes['pro_mistf'].inputs[1].default_value = {'night': k['mist'], 'day': k['dmist']}.get(mode, 0.0)
            g.nodes['pro_mixmist'].inputs['B'].default_value = (0.62, 0.7, 0.8, 1) if mode == 'day' else (0.09, 0.13, 0.22, 1)
        LOG.setdefault('worlds', []).append(mode)
    # exposure offset and day sun: applied once on top of what the shot set (the shot may set them every frame)
    x = k['x' + mode]; vs = sc.view_settings
    if W['xlast'] is None or abs(vs.exposure - W['xlast']) > 1e-6: vs.exposure = vs.exposure + x; W['xlast'] = vs.exposure
    if mode == 'day':
        for o in bpy.data.objects:
            if o.type == 'LIGHT' and o.data.type == 'SUN':
                last = o.get('afk_sun_w')
                if last is None or abs(o.data.energy - last) > 1e-6:
                    o.data.energy = o.data.energy * k['dsun']; o['afk_sun_w'] = o.data.energy

# ================================================================ renderer, lights, compositor
def gpu(sc):
    cy = sc.cycles; cy.device = 'CPU'
    if K()['gpu'] < 1: return 'CPU'
    try:
        pr = bpy.context.preferences.addons['cycles'].preferences
    except Exception: return 'CPU'
    for kind in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI', 'METAL'):
        try:
            pr.compute_device_type = kind; pr.get_devices()
            devs = [d for d in pr.devices if d.type == kind]
            if devs:
                for d in pr.devices: d.use = d.type == kind
                cy.device = 'GPU'; print('GPU', kind, [d.name for d in devs]); return kind
        except Exception: pass
    print('look: no GPU found, rendering on the CPU'); return 'CPU'
def enable(sc):
    """called at the end of kit.build_base(): Cycles + the world"""
    k = K(); sc.render.engine = 'CYCLES'; cy = sc.cycles
    LOG['device'] = gpu(sc)
    cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.02; cy.use_denoising = True
    try: cy.denoiser = 'OPENIMAGEDENOISE'
    except Exception: pass
    cy.max_bounces = 8; cy.glossy_bounces = 4; cy.transmission_bounces = 8; cy.diffuse_bounces = 3
    cy.sample_clamp_indirect = 8.0; cy.blur_glossy = 0.6; cy.caustics_reflective = False; cy.caustics_refractive = False
    try: sc.render.use_persistent_data = True     # keeps the scene on the GPU between frames
    except Exception: pass
    _build_world(sc)
    sc.view_layers[0].use_pass_mist = True
    if sync not in bpy.app.handlers.frame_change_post: bpy.app.handlers.frame_change_post.append(sync)
def _lights():
    for o in bpy.data.objects:
        if o.type == 'LIGHT':
            o.visible_camera = False          # lights light the scene; the camera only sees the lamp heads we model
            o.visible_transmission = False    # area lights would show through glass
            # glossy stays on: product shots need the key and rim in the reflections (look-test used lglossy=0 for its lamps)
            if K()['lglossy'] < 1: o.visible_glossy = False
def _comp(sc):
    k = K()
    ng = bpy.data.node_groups.new('ProComp', 'CompositorNodeTree')
    ng.interface.new_socket(name='Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    rl = ng.nodes.new('CompositorNodeRLayers'); go = ng.nodes.new('NodeGroupOutput')
    mixn = ng.nodes.new('ShaderNodeMix'); mixn.name = 'pro_mixmist'; mixn.data_type = 'RGBA'; mixn.blend_type = 'SCREEN'
    mf = ng.nodes.new('ShaderNodeMath'); mf.name = 'pro_mistf'; mf.operation = 'MULTIPLY'; mf.inputs[1].default_value = k['mist']
    ng.links.new(rl.outputs['Mist'], mf.inputs[0]); ng.links.new(mf.outputs[0], mixn.inputs['Factor'])
    ng.links.new(rl.outputs['Image'], mixn.inputs['A']); mixn.inputs['B'].default_value = (0.09, 0.13, 0.22, 1)
    gl = ng.nodes.new('CompositorNodeGlare')
    for name, val in (('Type', 'Bloom'), ('Quality', 'High'), ('Threshold', k['pbth']), ('Strength', k['pbloom']), ('Size', 0.5)):
        try: gl.inputs[name].default_value = val
        except Exception as e: LOG.setdefault('glare_err', []).append(f'{name}: {e}')
    ng.links.new(mixn.outputs['Result'], gl.inputs[0])
    em = ng.nodes.new('CompositorNodeEllipseMask')
    try: em.inputs['Size'].default_value = (0.95, 0.9)
    except Exception:
        try: em.width = 0.95; em.height = 0.9
        except Exception: pass
    bl = ng.nodes.new('CompositorNodeBlur')
    try: bl.inputs['Size'].default_value = (220, 220)
    except Exception: bl.size_x = bl.size_y = 220
    ng.links.new(em.outputs[0], bl.inputs[0])
    vg = ng.nodes.new('ShaderNodeMapRange'); vg.inputs['To Min'].default_value = k['vign']; ng.links.new(bl.outputs[0], vg.inputs['Value'])
    mv = ng.nodes.new('ShaderNodeMix'); mv.data_type = 'RGBA'; mv.blend_type = 'MULTIPLY'; mv.inputs['Factor'].default_value = 1.0
    ng.links.new(gl.outputs[0], mv.inputs['A']); ng.links.new(vg.outputs[0], mv.inputs['B']); ng.links.new(mv.outputs['Result'], go.inputs[0])
    sc.compositing_node_group = ng
    try: sc.render.use_compositing = True
    except Exception: pass
def _speed_env(sc):
    """speed-pass levers from env vars; none set = the settings above, unchanged. Logged in LOG['speed']."""
    cy = sc.cycles; e = os.environ; s = {}
    def put(obj, attr, val):
        try: setattr(obj, attr, val); s[attr] = val
        except Exception as ex: s[attr] = 'ERR ' + str(ex)
    if e.get('SPEED_DENOISE_GPU'): put(cy, 'denoising_use_gpu', e['SPEED_DENOISE_GPU'] == '1')
    if e.get('SPEED_DENOISER'): put(cy, 'denoiser', e['SPEED_DENOISER'])
    if e.get('SPEED_ADAPT'): put(cy, 'adaptive_threshold', float(e['SPEED_ADAPT']))
    if e.get('SPEED_TBOUNCE'): put(cy, 'transmission_bounces', int(e['SPEED_TBOUNCE']))
    if e.get('SPEED_MAXBOUNCE'): put(cy, 'max_bounces', int(e['SPEED_MAXBOUNCE']))
    if e.get('SPEED_LIGHTTREE'): put(cy, 'use_light_tree', e['SPEED_LIGHTTREE'] == '1')
    if e.get('SPEED_PERSIST'): put(sc.render, 'use_persistent_data', e['SPEED_PERSIST'] == '1')
    for a in ('denoising_use_gpu', 'denoiser', 'adaptive_threshold', 'transmission_bounces', 'max_bounces', 'use_light_tree'):
        try: s.setdefault('now_' + a, getattr(cy, a))
        except Exception: pass
    s['now_persistent'] = sc.render.use_persistent_data
    LOG['speed'] = s
def finish(sc=None):
    """called from kit.setup_glare(): after the build, with the samples already set by the runner"""
    sc = sc or bpy.context.scene
    if sc.render.engine != 'CYCLES': enable(sc)
    sc.cycles.samples = max(1, int(sc.eevee.taa_render_samples))
    _speed_env(sc)
    upgrade_materials(); _lights(); _comp(sc)
    W['mode'] = None; sync(sc)
    import kit; kit.LOG['look'] = dict(LOG)

# ================================================================ helpers a shot can use
def hero_light(target, key=420, rim=900, side=1, name='hero'):
    """product-shot key (warm spot, front side) + rim (cool disc, behind) on a hero object or figure at `target`"""
    import kit
    t = Vector(target)
    k_ = kit.light(name + '_key', 'SPOT', tuple(t + Vector((2.6 * side, -2.2, 4.45))), key, (1.0, 0.82, 0.58), spot_size=math.radians(38), spot_blend=0.85, shadow_soft_size=0.6)
    kit.aim(k_, tuple(t + Vector((0, 0, 0.75))))
    r_ = kit.light(name + '_rim', 'AREA', tuple(t + Vector((-1.6 * side, 1.4, 2.45))), rim, (0.5, 0.66, 1.0), shape='DISK', size=1.4)
    kit.aim(r_, tuple(t + Vector((0, 0, 0.95))))
    for o in (k_, r_): o.visible_camera = False; o.visible_transmission = False
    return k_, r_

# ================================================================ our GLB kit models (bus, stop) for Reels: glbbus=1, glbstop=1
# The look-test clip used these (pipeline3d/assets/public/kit/*.glb): a real cabin behind real glass, folding doors,
# the BUS plate and timetable. kit.build_bus()/pose_bus() and build_street() switch to them when the flags are on;
# shots keep calling the same functions. Long videos keep the kit bus (their boarding and cut doors are built on it).
KITGLB = os.path.join(REPO, 'pipeline3d', 'assets', 'public', 'kit')
TEX = os.path.join(HERE, 'tex')              # pre-drawn sign images (no Pillow on the PC); redraw: looktest/bake_textures.py
GLB_FRONT = 4.15                             # front door centre in the GLB bus; kit's front door is at x = 2.85
def import_glb(name):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(KITGLB, name + '.glb'))
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:      # glTF uses quaternions; the kit poses with euler angles
        if o.rotation_mode == 'QUATERNION':
            e = o.rotation_quaternion.to_euler('XYZ'); o.rotation_mode = 'XYZ'; o.rotation_euler = e
    root = [o for o in new if o.parent is None][0]
    return root, {o.name.split('.')[0]: o for o in new}, new
def _kit_colour(m):
    mx = [n for n in m.node_tree.nodes if n.type == 'MIX'] if m.node_tree else []
    if mx:
        b = [i for i in mx[0].inputs if i.name == 'B' and i.type == 'RGBA']
        if b: return tuple(b[0].default_value)
    b = m.node_tree.nodes.get('Principled BSDF') if m.node_tree else None
    return tuple(b.inputs['Base Color'].default_value) if b else (0.5, 0.5, 0.5, 1)
def _kit_ao(m):
    t = [n for n in m.node_tree.nodes if n.type == 'TEX_IMAGE'] if m.node_tree else []
    return t[0].image if t and t[0].image and t[0].image.name.endswith('_ao') else None
def plain(name, col, rough=0.5, metal=0.0, coat=0.0, emit=None, es=0.0, sss=0.0, trans=0.0, ior=1.45, sheen=0.0, ao=None):
    m = bpy.data.materials.new(name); nt, b = _fresh(m); m['afk_pro'] = 1
    _set(b, col=col, rough=rough, metal=metal, coat=coat)
    if sss: _set(b, sss=sss)
    if trans: _set(b, trans=trans, ior=ior)
    if sheen: _set(b, sheen=sheen)
    if emit: b.inputs['Emission Color'].default_value = (*emit[:3], 1); b.inputs['Emission Strength'].default_value = es
    if ao is not None:   # keep the kit's baked ambient occlusion as a multiplier on the colour
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = ao
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 0.85
        nt.links.new(t.outputs[0], mx.inputs['B']); mx.inputs['A'].default_value = (*col[:3], 1); nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
    return m
def see_through(m, tint=(0.78, 0.82, 0.82)):
    """let lamp, sun and sky light pass a glass material. enable() turns refractive caustics off (fireflies), and then a
    transmission surface stops every shadow ray and diffuse ray: a cabin behind glass gets no light from outside at
    all (22 Dec 2026: bus interiors were lit by the ceiling panel alone). Shadow and diffuse rays now see a tinted
    Transparent shader; the camera and reflections still see the real glass."""
    nt = m.node_tree
    if nt is None or m.get('afk_see_through'): return m
    out = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None)
    if out is None or not out.inputs['Surface'].links: return m
    src = out.inputs['Surface'].links[0].from_socket
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); tr.inputs['Color'].default_value = (*tint[:3], 1)
    lp = nt.nodes.new('ShaderNodeLightPath'); mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'
    nt.links.new(lp.outputs['Is Shadow Ray'], mx.inputs[0]); nt.links.new(lp.outputs['Is Diffuse Ray'], mx.inputs[1])
    ms = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(mx.outputs[0], ms.inputs[0]); nt.links.new(src, ms.inputs[1]); nt.links.new(tr.outputs[0], ms.inputs[2])
    nt.links.new(ms.outputs[0], out.inputs['Surface'])
    m['afk_see_through'] = 1
    return m
def resurface(objs, overrides, default_rough=0.5):
    done = {}
    for o in objs:
        if o.type != 'MESH': continue
        for slot in o.material_slots:
            m = slot.material
            if m is None or m.get('afk_pro'): continue
            if m.name not in done:
                key = m.name.split('.')[0]; col, ao = _kit_colour(m), _kit_ao(m); f = overrides.get(key)
                done[m.name] = f(col, ao) if f else plain(key + '_pbr', col, default_rough, ao=ao)
            slot.material = done[m.name]
def uv_flips(o):
    """which way a panel's UVs run, so an image reads correctly from the side its face normal points to"""
    me = o.data; uvl = me.uv_layers.active.data; mw = o.matrix_world
    p = me.polygons[0]; li = list(p.loop_indices)[:3]
    P = [mw @ me.vertices[me.loops[i].vertex_index].co for i in li]; U = [uvl[i].uv for i in li]
    e1, e2 = P[1] - P[0], P[2] - P[0]; d1, d2 = U[1] - U[0], U[2] - U[0]
    det = d1.x * d2.y - d2.x * d1.y
    if abs(det) < 1e-9: return False, False, False
    dPdu = (e1 * d2.y - e2 * d1.y) / det; dPdv = (e2 * d1.x - e1 * d2.x) / det
    n = (mw.to_3x3() @ p.normal).normalized(); up = Vector((0, 0, 1)); right = (-n).cross(up)
    if right.length < 1e-6: right = Vector((1, 0, 0))
    if abs(dPdu.normalized().dot(up)) > 0.7: return dPdv.dot(right) < 0, dPdu.dot(up) < 0, True
    return dPdu.dot(right) < 0, dPdv.dot(up) < 0, False
def display(name, o, image_name, strength):
    """a lit sign or screen showing tex/<image_name>.png, oriented from the panel's UVs, glass in front"""
    fu, fv, sw = uv_flips(o)
    m = bpy.data.materials.new(name); nt, b = _fresh(m); m['afk_pro'] = 1
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(TEX, image_name + '.png'), check_existing=True)
    if fu or fv or sw:
        uv = nt.nodes.new('ShaderNodeUVMap'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); cb = nt.nodes.new('ShaderNodeCombineXYZ')
        nt.links.new(uv.outputs['UV'], sp.inputs[0])
        def axis(src, flip):
            if not flip: return sp.outputs[src]
            mn = nt.nodes.new('ShaderNodeMath'); mn.operation = 'SUBTRACT'; mn.inputs[0].default_value = 1.0
            nt.links.new(sp.outputs[src], mn.inputs[1]); return mn.outputs[0]
        u, v = (axis('Y', fu), axis('X', fv)) if sw else (axis('X', fu), axis('Y', fv))
        nt.links.new(u, cb.inputs['X']); nt.links.new(v, cb.inputs['Y']); nt.links.new(cb.outputs[0], t.inputs['Vector'])
    _set(b, col=(0, 0, 0), rough=0.15, coat=1.0); nt.links.new(t.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = strength
    return m

def glb_bus(name):
    """the kit's B dict (root, body, wheels, doors) around our GLB bus, front door at x = 2.85 like the kit bus"""
    import kit
    B = {'glb': True}
    root = kit.empty(name, (0, kit.LANE_Y, 0)); body = kit.empty(name + '_body', (0, 0, 0), root); B['root'], B['body'] = root, body
    g, parts, objs = import_glb('bus'); g.parent = body; g.location = (2.85 - GLB_FRONT, 0, 0)
    glass = see_through(plain('bus_glass', (0.02, 0.025, 0.03), 0.0, trans=1.0, ior=1.5))
    resurface(objs, {
        'paint': lambda c, ao: plain('bus_paint', c, 0.32, coat=1.0, ao=ao),
        'band': lambda c, ao: plain('bus_band', c, 0.4, coat=0.6, ao=ao),
        'trim_black': lambda c, ao: plain('trim_black', (0.01, 0.011, 0.012), 0.35, coat=0.5, ao=ao),
        'trim_dark': lambda c, ao: plain('trim_dark', (0.02, 0.022, 0.025), 0.55, ao=ao),
        'rubber': lambda c, ao: plain('rubber', (0.01, 0.01, 0.01), 0.85, ao=ao),
        'tyre': lambda c, ao: plain('tyre_pbr', (0.012, 0.012, 0.012), 0.82, ao=ao),
        'rim': lambda c, ao: plain('rim', (0.7, 0.72, 0.74), 0.28, metal=1.0, ao=ao),
        'glass': lambda c, ao: glass,
        'light_head': lambda c, ao: plain('light_head', (1, 1, 1), 0.1, emit=(1.0, 0.94, 0.82), es=40),
        'light_tail': lambda c, ao: plain('light_tail', (0.5, 0.02, 0.02), 0.2, emit=(1.0, 0.05, 0.03), es=12),
        'light_ind': lambda c, ao: plain('light_ind', (0.6, 0.2, 0.0), 0.2, emit=(1.0, 0.45, 0.05), es=0.5),
        'light_cabin': lambda c, ao: plain('light_cabin', (1, 1, 1), 0.3, emit=(1.0, 0.9, 0.74), es=7.0),
        'seat': lambda c, ao: plain('bus_seat', c, 0.9, sheen=0.6, ao=ao),
        'pole': lambda c, ao: plain('bus_pole', c, 0.3, coat=0.8, ao=ao),
    })
    grime(bpy.data.materials['bus_paint'])
    bpy.context.view_layer.update()
    for n, o in parts.items():
        if n.startswith('sign_'): o.data.materials.clear(); o.data.materials.append(display('bus_' + n, o, 'sign7a', 6.0))
        if n == 'shadow': o.hide_render = True; o.hide_viewport = True
    B['wheels'] = [(parts[n], parts[n].rotation_euler.copy()) for n in ('wheel_fl', 'wheel_fr', 'wheel_rl', 'wheel_rr') if n in parts]
    off = 2.85 - GLB_FRONT; B['doors'] = []
    for a_, b_, cx, w in (('door_front_a', 'door_front_b', GLB_FRONT + off, 1.18), ('door_mid_a', 'door_mid_b', -0.23 + off, 1.34)):
        la, lb = parts[a_], parts[b_]
        dl = kit.light('d_light', 'SPOT', (cx, -1.35, 2.45), 0, (1.0, 0.78, 0.48), body, rot=(math.radians(-50), 0, 0), spot_size=1.7, spot_blend=0.9, shadow_soft_size=0.3)
        B['doors'].append((la, lb, dl, cx, w)); la['e0'] = list(la.rotation_euler); lb['e0'] = list(lb.rotation_euler)
    for sy in (-0.85, 0.85):
        kit.light('b_spot', 'SPOT', (5.35 + off, sy, 0.95), kit.K['spot'] * 0.65, (1.0, 0.92, 0.78), body, rot=(0, math.radians(-95), 0), spot_size=math.radians(55), spot_blend=0.6, shadow_soft_size=0.08)
    # cabin light. 'strips' (default from 22 Dec 2026): the two modelled ceiling strips are the lamps, so seats and people
    # get a direction and a shadow, and daylight through the glass does the rest. cabin=0 is the old 900 W, 9 x 1.6 m
    # ceiling wash (about six times the day sun on the seats: flat, shadowless).
    if float(kit.K.get('cabin', 1)) < 0.5:
        kit.light('bus_cabin', 'AREA', (off, 0, 2.55), 900, (1.0, 0.88, 0.7), body, shape='RECTANGLE', size=9.0, size_y=1.6)
    else:
        w = float(kit.K.get('cabin_w', 300))
        for sy in (-0.62, 0.62):
            kit.light('bus_strip', 'AREA', (-0.4 + off, sy, 2.90), w, (1.0, 0.93, 0.82), body, shape='RECTANGLE', size=8.6, size_y=0.10)
        lc = bpy.data.materials.get('light_cabin')
        if lc: lc.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 14.0
    B['parts'] = parts
    if float(kit.K.get('seats', 0)) >= 1:      # the modelled seats, moquette and worn surfaces (cabin.py); off by default
        import cabin; B['cabin'] = cabin.upgrade(B, rich=float(kit.K['seats']) >= 2)
    if float(kit.K.get('busx', 0)) >= 1:       # the better exterior: doors, glazing, lamps, wheels, roof (busx.py); off by default
        import busx; busx.upgrade(B)
    return B
def pose_glb_bus(B, x, wheel_dist, pitch=0.0, dz=0.0, door=0.0, door2=None):
    import kit
    B['root'].location = (x, kit.LANE_Y, 0)
    B['body'].rotation_euler = (0, pitch, 0); B['body'].location = (0, 0, dz)
    for o, e0 in B['wheels']: o.rotation_euler = (e0.x, e0.y + wheel_dist / 0.48, e0.z)
    for i, (la, lb, dl, cx, w) in enumerate(B['doors']):
        d = door if (i == 0 or door2 is None) else door2
        for lf in (la, lb):
            e0 = lf['e0']; lf.rotation_euler = (e0[0], e0[1], e0[2] + lf['open_rot'] * d)
        dl.data.energy = kit.K['dlight'] * d
    if B.get('busx'):                          # busx.py's gliding leaves and the kneel follow the same door values
        import busx; busx.pose(B, door, door2)

def glb_stop():
    """our GLB stop (pole, BUS plate, timetable, shelter) where the kit's stop pole and shelter stand"""
    import kit
    for o in list(bpy.data.objects):
        if o.name.split('.')[0] in ('pole', 'stopsign', 'sh_roof', 'sh_strip', 'sh_post', 'sh_glass', 'sh_bench'): o.hide_render = True; o.hide_viewport = True
    g, parts, objs = import_glb('stop'); g.location = (4.6 - 5.14, -4.0 + 0.62, 0.01)
    resurface(objs, {
        'steel': lambda c, ao: plain('stop_steel', (0.05, 0.06, 0.07), 0.35, metal=0.6, coat=0.4, ao=ao),
        'shelter_roof': lambda c, ao: plain('shelter_roof', (0.03, 0.035, 0.04), 0.4, metal=0.5, ao=ao),
        'glass': lambda c, ao: see_through(plain('shelter_glass', (0.9, 0.95, 1.0), 0.02, trans=1.0, ior=1.5), (0.9, 0.95, 1.0)),
        'wood': lambda c, ao: plain('wood', c, 0.6, coat=0.2, ao=ao),
        'bin': lambda c, ao: plain('bin', c, 0.45, coat=0.4, ao=ao),
        'poster': lambda c, ao: plain('poster_lit', (0.85, 0.87, 0.9), 0.3, emit=(0.85, 0.9, 1.0), es=2.2),
    })
    bpy.context.view_layer.update()
    for o in objs:
        n = o.name.split('.')[0]
        if n in ('pavement', 'pavement_top', 'tree', 'bin') or n.startswith('shadow'): o.hide_render = True; o.hide_viewport = True
        if n.startswith('sign_front') or n == 'sign_back': o.data.materials.clear(); o.data.materials.append(display('stop_' + o.name, o, 'busplate', 0.8))
        if n == 'timetable': o.data.materials.clear(); o.data.materials.append(display('tt_' + o.name, o, 'timetable', 0.5))
    kit.light('shelter_led', 'AREA', (-2.6, -5.9, 2.4), 160, (1.0, 0.9, 0.78), shape='RECTANGLE', size=3.6, size_y=0.3)
    return parts
