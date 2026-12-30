# reels/28-et-bip/blender/albani.py: the tram stop at Albani Torv in Odense, rebuilt after photos of the real place (Mads 30 Dec 2026:
# "they don't look exactly like Odense station. Could you research how it looks and build that first?").
#   albani.build()          replaces the kit's street around shots.py's tracks; albani.reader(...) = the yellow card reader on the old post
# What the photos show (danskejernbaner.dk station page; railorama.dk 1 Nov 2020, 11 Mar and 28 May 2022; odenseletbane.dk 20 May 2026;
# the reader's pictures in decision 26-0362 p. 5-6): the whole street in sand-yellow brick with the rails flush in it; two side platforms,
# one in pale concrete under a red-brick house with a timber soffit and black window boxes, one in yellow brick with a dark granite edge, a
# black slatted railing, a black shelter, dark round masts with span wires; a grey slate house with bands of windows; St. Albani church in
# red brick at the end; the readers: dark square posts with the old blue disc and a green "Check ind" plate, and a yellow box on their side.
# Left out on purpose: the tram company's sign and logo, shop names, the real card. Sizes are read off the photos by eye, not measured.
# Axes: x along the tracks. -y = the red-brick side (platform A), +y = the slate side (platform B), the church at +x.
import math, random
import bpy
from mathutils import Matrix, Vector
import streets as st, props
from lkit import img_plane
from plan import PT, RAIL, EDGE, CROSS
srgb = st.srgb; MB = st.MB
XE = CROSS + 1.5            # the platforms end here; from here to -x the street is level with the rails and ramps up to the sides
X0, X1 = -75.0, 95.0
RAILY = 7.2                 # the railing behind platform B
RED_Y, RED_G = -6.4, -10.6  # the red house: its upper front, and the shop glass set back under it
SL_Y = 11.0                 # the slate house's front

def _ramp(nt, src, stops):
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.interpolation = 'LINEAR'; e = cr.color_ramp.elements
    e[0].position = stops[0][0]; e[0].color = (*srgb(stops[0][1]), 1); e[1].position = stops[1][0]; e[1].color = (*srgb(stops[1][1]), 1)
    for p, c in stops[2:]: k = e.new(p); k.color = (*srgb(c), 1)
    nt.links.new(src, cr.inputs[0]); return cr.outputs[0]
def bricks(name, stops, mortar, bw, rh, msize=0.004, offset=0.5, vec='bed', rough=0.8, bump=0.25, far=(18.0, 60.0), grime=0.14):
    """a bonded surface where every stone has its own colour from `stops`. vec: 'bed' = long side across the tracks,
    'along' = long side along them, 'wall' = a facade"""
    m, nt, b = st._new(name); L = nt.links.new; N = nt.nodes.new
    if vec == 'wall': uv = st._facade_uv(nt)[0]
    else:
        ge = N('ShaderNodeNewGeometry'); sp = N('ShaderNodeSeparateXYZ'); L(ge.outputs['Position'], sp.inputs[0]); cb = N('ShaderNodeCombineXYZ')
        a, c = ('Y', 'X') if vec == 'bed' else ('X', 'Y'); L(sp.outputs[a], cb.inputs['X']); L(sp.outputs[c], cb.inputs['Y']); uv = cb.outputs[0]
    br = N('ShaderNodeTexBrick'); br.offset = offset; L(uv, br.inputs['Vector'])
    for k, v in (('Scale', 1.0), ('Mortar Size', msize), ('Mortar Smooth', 0.4), ('Bias', 0.0), ('Brick Width', bw), ('Row Height', rh)): br.inputs[k].default_value = v
    br.inputs['Color1'].default_value = (0, 0, 0, 1); br.inputs['Color2'].default_value = (1, 1, 1, 1); br.inputs['Mortar'].default_value = (0.5, 0.5, 0.5, 1)
    col = _ramp(nt, br.outputs['Color'], stops); mo = N('ShaderNodeMix'); mo.data_type = 'RGBA'; L(br.outputs['Fac'], mo.inputs['Factor']); L(col, mo.inputs['A']); mo.inputs['B'].default_value = (*srgb(mortar), 1)
    mean = [sum(srgb(c)[i] for p, c in stops[:-1]) / max(1, len(stops) - 1) * 0.94 + srgb(mortar)[i] * 0.06 for i in range(3)]
    lp = N('ShaderNodeLightPath'); fd = N('ShaderNodeMapRange'); fd.inputs['From Min'].default_value = far[0]; fd.inputs['From Max'].default_value = far[1]; fd.inputs['To Max'].default_value = 0.85; L(lp.outputs['Ray Length'], fd.inputs['Value'])
    fa = N('ShaderNodeMix'); fa.data_type = 'RGBA'; L(fd.outputs[0], fa.inputs['Factor']); L(mo.outputs['Result'], fa.inputs['A']); fa.inputs['B'].default_value = (*mean, 1)
    g2 = N('ShaderNodeNewGeometry'); nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.55; nz.inputs['Detail'].default_value = 6.0; L(g2.outputs['Position'], nz.inputs['Vector'])
    mr = N('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.3; mr.inputs['From Max'].default_value = 0.7; mr.inputs['To Min'].default_value = 1.0 - grime; mr.inputs['To Max'].default_value = 1.0 + grime * 0.4; L(nz.outputs[0], mr.inputs['Value'])
    mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0; L(fa.outputs['Result'], mx.inputs['A']); L(mr.outputs[0], mx.inputs['B']); L(mx.outputs['Result'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough; bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = 0.004; bp.invert = True; L(br.outputs['Fac'], bp.inputs['Height']); L(bp.outputs[0], b.inputs['Normal'])
    return m
def ribs(name, col, pitch=0.055):
    """the guide line in the paving: ribs along x"""
    m, nt, b = st._new(name); L = nt.links.new; N = nt.nodes.new; b.inputs['Base Color'].default_value = (*srgb(col), 1); b.inputs['Roughness'].default_value = 0.6
    ge = N('ShaderNodeNewGeometry'); sp = N('ShaderNodeSeparateXYZ'); L(ge.outputs['Position'], sp.inputs[0]); mu = N('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = 2 * math.pi / pitch; L(sp.outputs['Y'], mu.inputs[0])
    si = N('ShaderNodeMath'); si.operation = 'SINE'; L(mu.outputs[0], si.inputs[0]); bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = 1.0; bp.inputs['Distance'].default_value = 0.006; L(si.outputs[0], bp.inputs['Height']); L(bp.outputs[0], b.inputs['Normal']); return m

SAND = [(0.0, '#e6c08f'), (0.3, '#dcb07c'), (0.55, '#e3b888'), (0.8, '#cf9a6b'), (0.93, '#d9a878'), (0.965, '#6d5a50')]
_M = {}
def M():
    if _M: return _M
    p = st._pbr
    _M.update(
        bed=bricks('alb_bed', SAND, '#8f7a62', 0.235, 0.062), sand=bricks('alb_sand', SAND[:5] + [(0.99, '#8a6a52')], '#957f66', 0.24, 0.115, vec='along'),
        red=bricks('alb_redbrick', [(0.0, '#7e3a2b'), (0.3, '#94482f'), (0.55, '#6c3027'), (0.8, '#a3553a'), (0.95, '#4c2622')], '#5a4a42', 0.24, 0.0667, vec='wall', rough=0.85),
        church=bricks('alb_church', [(0.0, '#8a4a38'), (0.4, '#96563f'), (0.75, '#774032'), (0.95, '#5e342a')], '#8d7a68', 0.24, 0.0667, vec='wall', rough=0.85),
        slate=bricks('alb_slate', [(0.0, '#6a6c6b'), (0.3, '#7d7f7d'), (0.6, '#5c5f60'), (0.85, '#8b8c88'), (0.97, '#4c4f51')], '#3c3e3f', 0.42, 0.62, 0.006, 0.0, 'wall', 0.6, 0.35),
        conc=p('alb_conc', srgb('#b9b5aa'), 0.8, mottle=0.12, mscale=1.6, bump=0.25), paleconc=p('alb_paleconc', srgb('#c2b9a6'), 0.85, mottle=0.14, mscale=1.1, bump=0.3), rawconc=p('alb_rawconc', srgb('#8c867b'), 0.85, mottle=0.2, mscale=0.8, bump=0.3),
        gran=p('alb_granite', srgb('#4a4846'), 0.55, mottle=0.25, mscale=40, bump=0.2), kerb=p('alb_kerb', srgb('#7e7d7a'), 0.65, mottle=0.18, mscale=30, bump=0.2), pave=bricks('alb_darkpave', [(0.0, '#5b5650'), (0.5, '#6b645c'), (0.9, '#4b4743')], '#3d3a37', 0.30, 0.15, vec='bed', rough=0.7),
        stud=st._studs('alb_stud', srgb('#8f4b38'), 0.058), rib=ribs('alb_rib', '#8f4b38'), joint=p('alb_joint', srgb('#6d6a63'), 0.9),
        black=p('alb_black', srgb('#1b1c1e'), 0.42, 0.3, coat=0.15, mottle=0.1, mscale=3), mast=p('alb_mast', srgb('#26282b'), 0.45, 0.3, coat=0.1), wire=p('alb_wire', srgb('#2a2d30'), 0.5, 0.6),
        frame=p('alb_frame', srgb('#6d6c68'), 0.5, 0.2), dark=p('alb_dark', srgb('#17191b'), 0.5), alu=p('alb_alu', srgb('#a9aaa6'), 0.35, 0.8), slat=p('alb_slat', srgb('#a08a70'), 0.7, mottle=0.2, mscale=20),
        win=p('alb_win', srgb('#2d3a42'), 0.06, 0.0, coat=1.0), winlt=p('alb_winlt', srgb('#7e8a8e'), 0.12, 0.0, coat=1.0), shop=p('alb_shop', srgb('#14181a'), 0.05, 0.0, coat=1.0),
        soffit=bricks('alb_soffit', [(0.0, '#a86d38'), (0.5, '#b97c43'), (0.95, '#8f5a2c')], '#4a2f1a', 3.2, 0.11, 0.004, 0.4, 'along', 0.55, 0.3, grime=0.05), ochre=p('alb_ochre', srgb('#b08a3c'), 0.5), rooft=st._tiles('alb_rooftile', srgb('#94523a')),
        door=p('alb_door', srgb('#7a4a24'), 0.6, mottle=0.2, mscale=8), gstone=p('alb_gstone', srgb('#a39d92'), 0.8, mottle=0.3, mscale=3, bump=0.3), white=p('alb_white', srgb('#e9e7e0'), 0.5), lamp=st._emit('alb_warm', srgb('#ffd9a0'), 2.2, 1.0),
        s1=p('alb_s1', srgb('#c9a227'), 0.45), s2=p('alb_s2', srgb('#e6e2d6'), 0.45), s3=p('alb_s3', srgb('#365b7a'), 0.45), grey=p('alb_bluegrey', srgb('#6c7680'), 0.8, mottle=0.08), redbar=p('alb_redbar', srgb('#d8412f'), 0.45))
    return _M

def hide_kit():
    """the kit's own street goes; its sun, its ground plane and its tree meshes stay"""
    trees = []
    for o in list(bpy.data.objects):
        n = o.name.split('.')[0]
        if n in ('road', 'paveN', 'paveF', 'kerbN', 'kerbF', 'trunk', 'Icosphere', 'sky', 'pole', 'stopsign', 'stopline', 'dash', 'timetable') or n.startswith('sx_'):
            if n in ('sx_tree_t', 'sx_tree_c'): trees.append((n, o.data, o.matrix_world.copy()))
            o.hide_render = True; o.hide_viewport = True
        elif o.type == 'LIGHT' and n in ('lpl', 'sh_light', 'stop_key'): o.hide_render = True; o.hide_viewport = True
        elif n == 'ground': o.location.z -= 0.6
    ts, cs = [t for t in trees if t[0] == 'sx_tree_t'], [t for t in trees if t[0] == 'sx_tree_c']
    return [(t, min(cs, key=lambda c: (c[2].translation - t[2].translation).length)) for t in ts]

def ground(m):
    """the brick street, the two platforms, the level part beyond their ends"""
    g = MB(); z = RAIL - 0.002; zp = PT
    g.face([(X0, -EDGE, z), (X1, -EDGE, z), (X1, EDGE, z), (X0, EDGE, z)], m['bed'])
    for s in (-1, 1):      # beyond the platform ends: ramps from the rails up to the pavements
        q = [(X0, s * EDGE, RAIL + 0.014), (XE, s * EDGE, RAIL + 0.014), (XE, s * 5.4, zp + 0.001), (X0, s * 5.4, zp + 0.001)]; g.face(q if s > 0 else q[::-1], m['sand'])
        q = [(X0, s * 5.4, zp), (XE, s * 5.4, zp), (XE, s * 60, zp), (X0, s * 60, zp)]; g.face(q if s > 0 else q[::-1], m['sand'])
        g.box((XE - 0.18, s * EDGE, RAIL - 0.2), (XE, s * 5.45, zp + 0.002), m['gran'])          # the platform's end stone
    # platform A: pale concrete, a granite kerb, dark paving under the house
    g.box((XE, -EDGE - 0.30, RAIL - 0.2), (X1, -EDGE, zp), m['kerb']); g.box((XE, RED_Y + 0.15, RAIL - 0.2), (X1, -EDGE - 0.30, zp), m['conc']); g.box((XE, -60, RAIL - 0.2), (X1, RED_Y + 0.15, zp - 0.001), m['pave'])
    for x in range(int(XE) + 1, 60, 3): g.box((x - 0.006, RED_Y + 0.15, zp), (x + 0.006, -EDGE - 0.30, zp + 0.0006), m['joint'])
    # platform B: yellow brick with a dark granite edge
    g.box((XE, EDGE, RAIL - 0.2), (X1, EDGE + 0.34, zp), m['gran']); g.box((XE, EDGE + 0.34, RAIL - 0.2), (X1, 60, zp - 0.001), m['sand'])
    o = g.make('alb_ground_floor'); t = MB()
    # the guide lines and the studded fields at the readers and the doors
    for x0, x1, y0, y1 in ((XE + 1.0, 40, -4.36, -4.14), (XE + 1.0, 40, 4.14, 4.36)): t.box((x0, y0, zp), (x1, y1, zp + 0.0015), m['rib'])
    for x in (-15.0, -8.36, 3.1, 14.0, 26.0): t.box((x - 0.34, -5.62, zp), (x + 0.34, -3.80, zp + 0.0018), m['stud'])
    for x in (-15.0, -4.1, 8.0, 20.0): t.box((x - 0.34, 3.86, zp), (x + 0.34, 5.62, zp + 0.0018), m['stud'])
    t.make('alb_tactile_floor'); d = MB()
    for x in (-17.0, -2.0, 11.0, 27.0):
        for y in (-1.925, 1.925): d.box((x - 0.09, y - 0.62, RAIL - 0.001), (x + 0.09, y + 0.62, RAIL + 0.001), m['gran'])
    for x in (CROSS - 1.5, XE - 0.35): d.box((x - 0.10, -EDGE, RAIL - 0.001), (x + 0.10, EDGE, RAIL + 0.0012), m['kerb'])
    d.make('alb_drain_floor')

def slate_house(m):
    """the grey house: shops under a flat canopy, four floors of window bands between dark ribs, slate on the end walls"""
    x0, x1 = -13.5, 27.0; g = MB(); F = 3.25; z0 = 4.35; n = 4; top = z0 + n * F; rn = random.Random(4); y = SL_Y; P = 2.25
    g.box((x0, y + 0.12, z0 - 0.6), (x1, y + 14, top + 0.6), m['slate']); g.box((x0 - 0.1, y - 0.12, top + 0.35), (x1 + 0.1, y + 14.1, top + 0.75), m['slate'])
    k = int(round((x1 - x0) / P)); P = (x1 - x0) / k
    for f in range(n):
        z = z0 + f * F; g.box((x0, y - 0.10, z - 0.32), (x1, y + 0.12, z), m['gran']); g.box((x0, y + 0.02, z), (x1, y + 0.12, z + 0.95), m['paleconc'])
        for i in range(k):
            a, b = x0 + i * P + 0.12, x0 + (i + 1) * P - 0.12; w = m['winlt'] if rn.random() < 0.22 else m['win']; g.box((a, y + 0.06, z + 0.98), (b, y + 0.12, z + F - 0.36), w)
            mid = a + (b - a) * 0.58
            for xx in (a, mid, b): g.box((xx - 0.035, y - 0.0, z + 0.98), (xx + 0.035, y + 0.1, z + F - 0.34), m['frame'])
            for zz in (z + 0.98, z + F - 0.38): g.box((a, y - 0.0, zz - 0.03), (b, y + 0.1, zz + 0.04), m['frame'])
            if rn.random() < 0.3: g.box((a + 0.05, y + 0.055, z + F - 0.4 - rn.uniform(0.3, 0.9)), (mid - 0.05, y + 0.061, z + F - 0.38), m['white'])
        for i in range(k + 1): xx = x0 + i * P; g.box((xx - 0.07, y - 0.16, z - 0.02), (xx + 0.07, y + 0.1, z + F - 0.30), m['gran'])
    g.box((x0 - 0.1, y - 1.7, 3.28), (x1 + 0.4, y + 0.5, 3.62), m['frame']); g.box((x0, y + 0.1, 3.6), (x1, y + 0.5, z0), m['slate'])
    shops(g, m, x0, x1, y + 0.45, 3.28, rn, 1, y - 1.72); g.make('alb_slate_house'); return x1
def shops(g, m, x0, x1, y, h, rn, s, sign_y):
    """dark shop glass with thin frames, a door here and there, a few warm lamps inside; signs are plain coloured boxes"""
    x = x0; g.box((x0, y, PT), (x1, y + s * 0.05, h), m['shop'])
    while x < x1 - 0.4:
        w = rn.uniform(1.5, 2.3); g.box((x - 0.04, y - s * 0.06, PT), (x + 0.04, y + s * 0.02, h), m['black'])
        if rn.random() < 0.25: g.box((x + 0.3, y - s * 0.05, PT), (x + 1.3, y, 2.35), m['frame']); g.box((x + 0.38, y - s * 0.056, PT + 0.1), (x + 1.22, y - s * 0.05, 2.27), m['win'])
        if rn.random() < 0.6: g.box((x + 0.3, y - s * 0.004, rn.uniform(0.9, 1.3)), (x + rn.uniform(0.8, 1.4), y, rn.uniform(1.7, 2.2)), m[rn.choice(['s1', 's2', 's2', 's3', 'soffit'])])
        x += w
    g.box((x0, y - s * 0.05, PT), (x1, y, PT + 0.16), m['black']); g.box((x0, y - s * 0.07, h - 0.14), (x1, y, h), m['black']); x = x0 + 1.0
    while sign_y is not None and x < x1 - 3: w = rn.uniform(1.6, 2.8); g.box((x, sign_y - 0.05, 3.32), (x + w, sign_y, 3.60 + 0.12), m[rn.choice(['dark', 's2', 's1'])]); g.box((x + 0.18, sign_y - 0.056, 3.46), (x + w * rn.uniform(0.5, 0.85), sign_y - 0.05, 3.56), m['s2' if rn.random() < 0.5 else 'dark']); x += w + rn.uniform(2.5, 6)
def grid_house(m):
    """the lower concrete house beside it: deep square openings"""
    g = MB(); x0, x1, y = -45.0, -15.2, SL_Y + 0.6; g.box((x0, y + 0.7, PT), (x1, y + 12, 13.4), m['rawconc']); P = (x1 - x0) / 11
    for f in range(4):
        z = 3.9 + f * 2.5; g.box((x0, y, z - 0.45), (x1, y + 0.75, z + 0.25), m['rawconc'])
        for i in range(12): xx = x0 + i * P; g.box((xx - 0.2, y, z), (xx + 0.2, y + 0.75, z + 2.2), m['rawconc'])
        g.box((x0, y + 0.66, z), (x1, y + 0.71, z + 2.1), m['win'])
    g.box((x0, y - 0.1, 13.3), (x1, y + 0.8, 14.1), m['rawconc']); g.box((x1 - 0.02, y + 0.3, PT), (x1 + 0.12, y + 12, 13.6), m['grey']); shops(g, m, x0, x1, y + 0.4, 3.45, random.Random(9), 1, None); g.make('alb_grid_house')
def red_house(m):
    """the red-brick house over platform A: glass below, a timber soffit, black window boxes in no strict order"""
    x0, x1 = -17.0, 46.0; g = MB(); s0 = 4.3; top = s0 + 4 * 3.3 + 0.6; rn = random.Random(12)
    g.box((x0, RED_Y - 16, s0 + 0.06), (x1, RED_Y, top), m['red']); g.box((x0 + 0.05, RED_G - 3, s0), (x1 - 0.05, RED_Y - 0.05, s0 + 0.07), m['soffit']); g.box((x0, RED_Y - 0.02, s0 - 0.02), (x1, RED_Y + 0.03, s0 + 0.10), m['black'])
    for f in range(4):
        z = s0 + 0.75 + f * 3.3; x = x0 + 0.9 + rn.uniform(0, 0.8)
        while x < x1 - 1.6:
            w = rn.choice([0.62, 1.15, 1.15, 1.5]); h = 2.15; box = rn.random() < 0.55; d = 0.30 if box else 0.02
            g.box((x + 0.06, RED_Y - 0.02, z + 0.06), (x + w - 0.06, RED_Y + 0.012, z + h - 0.06), m['winlt'] if rn.random() < 0.25 else m['win'])
            for a, b, c, e in ((x, x + 0.06, z, z + h), (x + w - 0.06, x + w, z, z + h), (x, x + w, z, z + 0.06), (x, x + w, z + h - 0.06, z + h)): g.box((a, RED_Y - 0.02, c), (b, RED_Y + d + 0.02, e), m['black'])
            if w > 1.3: g.box((x + w * 0.62 - 0.03, RED_Y, z), (x + w * 0.62 + 0.03, RED_Y + 0.03, z + h), m['black'])
            x += w + rn.uniform(0.9, 2.1)
    shops(g, m, x0 + 0.4, x1 - 0.4, RED_G, s0, rn, -1, None); xs = x0 + 3.0
    while xs < x1: g.box((xs - 0.2, RED_G + 0.25, PT), (xs + 0.2, RED_G + 0.65, s0), m['ochre' if rn.random() < 0.35 else 'black']); xs += 7.2
    x = x0 + 2.0
    while x < x1: g.cyl((x, RED_Y - 1.6, s0 - 0.012), (x, RED_Y - 1.6, s0 + 0.01), 0.07, m['lamp'], 16); x += 2.4
    g.make('alb_red_house'); h = MB(); h.box((-62, RED_Y - 14, PT), (-34, RED_Y - 1.5, 11), m['church']); h.make('alb_red_house2')
def church(m):
    """the red church at the end of the street: a stepped gable over a round-arched door, an orange tile roof"""
    cx, w, y = 38.5, 10.0, 7.4; g = MB(); H = 7.2; n = 7
    g.box((cx - w / 2, y + 0.5, PT), (cx + w / 2, y + 30, H), m['church']); r = [(cx - w / 2 - 0.3, H - 0.2), (cx, H + 5.4), (cx + w / 2 + 0.3, H - 0.2)]
    for a, b in ((r[0], r[1]), (r[1], r[2])): g.face([(a[0], y + 0.6, a[1]), (b[0], y + 0.6, b[1]), (b[0], y + 30.4, b[1]), (a[0], y + 30.4, a[1])], m['rooft'])
    g.box((cx - w / 2, y, PT), (cx + w / 2, y + 0.6, 1.5), m['gstone'])
    for i in range(n): a = w / 2 * (1 - i / n) + 0.15; z = H - 0.6 + i * 1.0; g.box((cx - a, y + 0.05, 1.4 if i == 0 else z), (cx + a, y + 0.6, z + 1.0), m['church']); g.box((cx - a - 0.06, y, z + 1.0), (cx + a + 0.06, y + 0.66, z + 1.1), m['gstone'])
    for k, (rr, mat_) in enumerate(((1.95, 'gstone'), (1.65, 'church'), (1.4, 'gstone'), (1.15, 'dark'))):      # the portal's arches, one inside the other
        pts = [(cx + rr * math.cos(t), y + 0.02 - 0.05 * (3 - k), 3.2 + rr * math.sin(t)) for t in [math.pi * i / 18 for i in range(19)]]; g.face([(cx + rr, pts[0][1], PT), *pts, (cx - rr, pts[0][1], PT)], m[mat_])
    g.box((cx - 0.95, y - 0.0, PT), (cx + 0.95, y + 0.03, 3.1), m['door'])
    for i in range(5): t = i - 2; g.box((cx + t * 1.25 - 0.28, y + 0.0, 7.6 + (2 - abs(t)) * 0.9), (cx + t * 1.25 + 0.28, y + 0.06, 9.0 + (2 - abs(t)) * 1.0), m['gstone' if i % 2 == 0 else 'white'])
    g.make('alb_church')
def railing(m):
    g = MB(); a, b = XE + 0.6, 30.0; x = a; z = PT
    while x < b: g.box((x - 0.018, RAILY - 0.006, z + 0.10), (x + 0.018, RAILY + 0.006, z + 1.08), m['black']); x += 0.085
    for zz in (0.09, 1.08): g.box((a - 0.03, RAILY - 0.03, z + zz - 0.012), (b, RAILY + 0.03, z + zz + 0.018), m['black'])
    x = a
    while x < b: g.box((x - 0.03, RAILY - 0.03, z), (x + 0.03, RAILY + 0.03, z + 1.10), m['black']); x += 2.0
    y = 6.0
    while y < RAILY: g.box((a - 0.006, y - 0.018, z + 0.1), (a + 0.006, y + 0.018, z + 1.08), m['black']); y += 0.085
    for zz in (0.09, 1.08): g.box((a - 0.03, 5.97, z + zz - 0.012), (a + 0.03, RAILY, z + zz + 0.018), m['black'])
    g.make('alb_railing')
def bench(g, m, x, y, s):
    """a slatted bench with a back, 1.7 m; s = the way it looks (+1 = +y)"""
    for i in range(6): d = y + s * (-0.16 + i * 0.075); g.box((x - 0.85, d - 0.028, PT + 0.43), (x + 0.85, d + 0.028, PT + 0.46), m['slat'])
    for i in range(5): z = PT + 0.52 + i * 0.075; d = y - s * (0.22 + i * 0.018); g.box((x - 0.85, d - 0.012, z), (x + 0.85, d + 0.012, z + 0.055), m['slat'])
    for dx in (-0.62, 0.62):
        g.box((x + dx - 0.03, y - 0.22, PT + 0.36), (x + dx + 0.03, y + 0.24, PT + 0.43), m['black'])
        for d in (-0.18, 0.2): g.box((x + dx - 0.025, y + d - 0.03, PT), (x + dx + 0.025, y + d + 0.03, PT + 0.4), m['black'])
        g.box((x + dx - 0.02, y - s * 0.32 - 0.02, PT + 0.4), (x + dx + 0.02, y - s * 0.22 + 0.02, PT + 0.88), m['black'])
def shelter(m, x0, s=1, yb=None):
    """the black shelter: a back that bends over into the roof, a cupboard with the timetables at one end, a bench under it"""
    yb = s * (RAILY - 0.12) if yb is None else yb; g = MB(); L = 4.6; f = -1 if yb > 0 else 1; T = 0.10
    def prof(o): r = 0.30 + o; return [(yb - f * o * 0, PT)] + [(yb + f * (0.30 - r * math.cos(a)), 2.30 + r * math.sin(a)) for a in [math.pi / 2 * i / 6 for i in range(7)]] + [(yb + f * 1.75, 2.60 + o)]
    A, B = prof(0.0), prof(T)
    B[0] = (yb - f * T, PT)
    for i in range(len(A) - 1):
        xa = x0 + 1.55 if i == 0 else x0
        for y1, y2 in ((x0, x0 + L),):
            for P_, fl in ((A, 0), (B, 1)):
                if i == 0: q = [(y1, *P_[0]), (y1 + 1.55, *P_[0]), (y1 + 1.55, *P_[1]), (y1, *P_[1])]
                else: q = [(y1, *P_[i]), (y2, *P_[i]), (y2, *P_[i + 1]), (y1, *P_[i + 1])]
                g.face(q, m['black'])
        for x in ((x0, x0 + 1.55) if i == 0 else (x0, x0 + L)): g.face([(x, *A[i]), (x, *A[i + 1]), (x, *B[i + 1]), (x, *B[i])], m['black'])
    g.face([(x0, *A[-1]), (x0 + L, *A[-1]), (x0 + L, *B[-1]), (x0, *B[-1])], m['black']); lo, hi = sorted((yb + f * 0.02, yb + f * 0.98)); g.box((x0 + 0.08, lo, PT), (x0 + 1.50, hi, 2.32), m['black'])
    lo, hi = sorted((yb + f * 0.98, yb + f * 0.99)); g.box((x0 + 0.76, lo, PT + 0.05), (x0 + 0.77, hi, 2.2), m['dark'])
    for xx in (x0 + 2.55, x0 + 3.55, x0 + L - 0.05): g.box((xx - 0.03, yb - 0.03, PT), (xx + 0.03, yb + 0.03, 2.4), m['black'])
    glass = st._glass('alb_shelter_glass', (0.80, 0.86, 0.86), band=(1.0 + PT, 1.06 + PT, 1.5 + PT, 1.56 + PT)); g.face([(x0 + 1.55, yb, PT + 0.12), (x0 + L, yb, PT + 0.12), (x0 + L, yb, 2.3), (x0 + 1.55, yb, 2.3)], glass)
    lo, hi = sorted((yb + f * 0.5, yb + f * 1.5)); g.box((x0 + 1.9, lo, 2.585), (x0 + L - 0.3, hi, 2.598), m['lamp']); bench(g, m, x0 + 3.1, yb + f * 0.45, f); g.make('alb_shelter'); rz = 0 if f < 0 else math.pi; yy = yb + f * 0.996
    cx = lambda u: x0 + u
    img_plane('alb_plan', 0.42, 0.72, 'plan', None, (cx(0.42), yy, 1.62), (math.pi / 2, 0, rz), strength=0.12); img_plane('alb_plan', 0.42, 0.72, 'plan', None, (cx(1.13), yy, 1.62), (math.pi / 2, 0, rz), strength=0.12)
    img_plane('alb_name', 1.1, 0.16, 'station', None, (cx(0.79), yy, 2.18), (math.pi / 2, 0, rz), strength=0.5)
def furniture(m, trees):
    g = MB()
    for x in (-18.4, 7.4, 30.0): g.cyl((x, 6.75, PT), (x, 6.75, 8.6), 0.15, m['mast'], 24); g.cyl((x, 6.75, PT), (x, 6.75, PT + 0.05), 0.21, m['mast'], 24)
    for x, y in ((-3.1, 6.75), (12.6, 6.75), (-9.4, -7.4), (9.2, -7.4)): g.cyl((x, y, PT), (x, y, PT + 0.92), 0.21, m['black'], 24); g.cyl((x, y, PT + 0.92), (x, y, PT + 0.99), 0.21, m['black'], 24, r1=0.17)
    bench(g, m, -1.7, 6.75, -1); bench(g, m, -13.0, 6.75, -1); bench(g, m, 14.4, 6.75, -1); bench(g, m, 12.0, -7.6, 1); g.make('alb_furniture'); w = MB()
    from tram import WIRE_Z
    for y in (-1.925, 1.925): w.cyl((X0, y, PT + WIRE_Z), (X1, y, PT + WIRE_Z), 0.009, m['wire'], 6)
    for x in (-18.4, 7.4, 30.0):      # the span wires: from the mast to the red house, with a dropper over each track
        w.cyl((x, 6.75, 7.3), (x, RED_Y, 7.0), 0.008, m['wire'], 6); w.cyl((x, 6.75, 6.0), (x, RED_Y, 6.0), 0.006, m['wire'], 6)
        for y in (-1.925, 1.925): w.cyl((x, y, 7.1), (x, y, PT + WIRE_Z), 0.006, m['wire'], 6); w.cyl((x, y - 0.5, 6.0), (x, y, PT + WIRE_Z + 0.03), 0.014, m['wire'], 6)
    w.make('alb_wires'); s = MB()      # the stop's name on a dark post: our own plain sign, no company sign
    for x, y in ((XE + 0.9, 5.2), (XE + 0.9, -5.6)): s.cyl((x, y, PT), (x, y, 3.0), 0.045, m['mast'], 16); s.box((x - 0.03, y - 0.62, 2.62), (x + 0.03, y + 0.62, 3.0), m['black']); s.box((x - 0.032, y - 0.62, 2.58), (x + 0.032, y + 0.62, 2.62), m['redbar']); img_plane('alb_name', 1.16, 0.17, 'station', None, (x - 0.034, y, 2.81), (math.pi / 2, 0, -math.pi / 2), strength=0.5)
    s.make('alb_sign')
    for x, y, k in ((-10.2, 9.0, 0.95), (20.5, 9.0, 1.05), (47.0, 6.5, 1.3), (53.0, 4.8, 1.4), (50.0, 11.0, 1.5), (57.0, -5.0, 1.4), (61, 1.0, 1.6), (64.0, 7.0, 1.7), (-52.0, 9.0, 1.4), (-58, 6.0, 1.5)):
        pair = trees[int(abs(x)) % len(trees)]; foot = Matrix.Translation(Vector((x, y, PT))) @ Matrix.Rotation(x, 4, 'Z') @ Matrix.Scale(k, 4) @ Matrix.Translation(-Vector((*pair[0][2].translation[:2], 0.15)))
        for n, data, mw in pair: o = bpy.data.objects.new('alb_tree', data); bpy.context.scene.collection.objects.link(o); o.matrix_world = foot @ mw
def far_end(m):
    """what closes the view at +x: a few old houses across the next street"""
    rn = random.Random(3); g = MB(); y = -34.0; cs = ['paleconc', 'church', 's2', 'red', 'paleconc', 'church']
    for i, c in enumerate(cs):
        w = rn.uniform(9, 13); h = rn.uniform(7, 10); x = 72.0; g.box((x, y, PT), (x + 9, y + w - 0.02, h), m[c]); g.face([(x - 0.3, y, h), (x - 0.3, y + w, h), (x + 4.5, y + w, h + 4.2), (x + 4.5, y, h + 4.2)], m['rooft'])
        for f in range(int(h / 3)):
            yy = y + 0.9
            while yy < y + w - 1.4: g.box((x - 0.03, yy, 1.2 + f * 2.9), (x + 0.02, yy + 0.95, 2.7 + f * 2.9), m['win']); g.box((x - 0.04, yy - 0.06, 1.14 + f * 2.9), (x - 0.0, yy + 1.01, 1.2 + f * 2.9), m['white']); yy += 1.9
        y += w
    g.make('alb_far')
def build():
    m = M(); trees = hide_kit(); ground(m); slate_house(m); grid_house(m); red_house(m); church(m); railing(m); shelter(m, 1.1); furniture(m, trees); far_end(m)
    F = lambda *n: [o for o in bpy.data.objects if o.name.split('.')[0] in n]
    return {'red': F('alb_red_house', 'alb_red_house2'), 'slate': F('alb_slate_house', 'alb_grid_house', 'alb_church')}

# ---------- the card reader: a yellow box on the side of the old dark post ----------
BW, BH, BD = 0.130, 0.205, 0.050; SW, SH = 0.098, 0.068; PAD_Z = 1.095; BOX_Z = PAD_Z + 0.060; SCR_DZ = 0.050      # metres above the platform
def post(name, root, y, blue, back=0.0):
    """the old check-in post: dark, square, the blue disc and the green plate"""
    grey = props.mat('post_grey', '#33363b', 0.42, coat=0.15, rvar=0.35, bump=0.06, bscale=900); w, d, h = 0.155, 0.135, 1.30; x = -d / 2 - back
    props.rbox(name + '_foot', (d + 0.08, w + 0.08, 0.012), props.materials()['steel_dark'], root, (x, y, 0), r=0.012, top=True)
    props.rbox(name + '_post', (d, w, h), grey, root, (x, y, 0.006), r=0.014, seg=4, top=True); f = -back
    props.rbox(name + '_glassy', (0.004, w * 0.86, 0.40), props.materials()['abs_black'], root, (f + 0.001, y, 1.085), r=0.012, seg=3, edge=0.001)
    disc = props.ring_mat(name + '_disc', '#2b63ff' if blue else '#1d4fa3', 1.6 if blue else 0.03); props.cyl(name + '_rim', 0.066, 0.010, props.mat('disc_rim', '#0d2036', 0.25, coat=0.6), root, (f + 0.005, y, 1.06), (0, math.pi / 2, 0), seg=48, edge=0.003)
    o = props.cyl(name + '_disc', 0.052, 0.006, disc, root, (f + 0.011, y, 1.06), (0, math.pi / 2, 0), seg=48, edge=0.002)
    img_plane(name + '_plate', 0.115, 0.092, 'checkind', root, (f + 0.0035, y, 0.835), (math.pi / 2, 0, math.pi / 2), strength=0.10); return o, disc
def reader(name, loc, face, kind='new'):
    """kind 'new' = the post with the yellow box beside it (origin = under the middle of the box, front +X); 'old' = the post alone, as it was"""
    root = props._root(name, loc, face); R = {'kind': 'stander', 'root': root}
    if kind == 'old':
        o, dm = post(name, root, 0.0, True); R.update(ring=o, pad=props.empty(name + '_pad', root, (0.014, 0, 1.06)), ring_mat=dm, ring_col=props._c('#2b63ff'), ring_es=1.6); R['scr'] = img_plane(name + '_pic', 0.105, 0.078, 'old.idle', root, (0.0036, 0, 1.205), (math.pi / 2, 0, math.pi / 2), strength=1.0); return R
    post(name, root, BW / 2 + 0.0155 + 0.0775, False, back=0.012); yel = props.mat('box_yellow', '#f2b705', 0.38, coat=0.35, rvar=0.2, bump=0.03, bscale=900); blk = props.mat('box_glass', '#08090b', 0.10, coat=1.0)
    props.rbox(name + '_arm', (0.05, 0.05, 0.12), props.materials()['steel_dark'], root, (-0.035, BW / 2 + 0.005, BOX_Z), r=0.004)
    hd = props.empty(name + '_box', root, (0, 0, BOX_Z), (0, -math.radians(3), 0)); props.rbox(name + '_shell', (BD, BW, BH), yel, hd, (0.0, 0, 0), r=0.016, seg=5, edge=0.005); f = BD / 2
    props.rbox(name + '_front', (0.004, BW - 0.014, BH - 0.014), blk, hd, (f, 0, 0), r=0.010, seg=5, edge=0.001)
    e = props.empty(name + '_scr', hd, (f + 0.0024, 0, SCR_DZ)); R['screen_e'] = e; R['scr'] = img_plane(name + '_pic', SW, SH, 'rd.idle', e, (0, 0, 0), (math.pi / 2, 0, math.pi / 2), strength=1.25)
    R['leds'] = []
    for i in range(4): lm = props.ring_mat('%s_led%d' % (name, i), '#3cff62' if i == 0 else '#4a3a30', 4.0 if i == 0 else 0.05); props.cyl(name + '_led', 0.0017, 0.0016, lm, hd, (f + 0.0022, -0.033 + i * 0.022, 0.003), (0, math.pi / 2, 0), seg=12); R['leds'].append(lm)
    R['ring'] = img_plane(name + '_mark', 0.070, 0.070, 'mark', hd, (f + 0.0023, 0, PAD_Z - BOX_Z), (math.pi / 2, 0, math.pi / 2), strength=0.22); R['pad'] = props.empty(name + '_pad', hd, (f + 0.0023, 0, PAD_Z - BOX_Z)); return R
