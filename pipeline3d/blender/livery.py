# pipeline3d/blender/livery.py: the real colours of the Danish transport companies for the kit's vehicles (26 Dec 2026).
#
#   import livery; livery.use('lokaltog')        # BEFORE the vehicle is built; nothing imports this module by itself
#   T = train.build_train('RTrain', origin)      # 'train' sets need train.py
#   livery.use('movia');  B = kit.build_bus('Bus')            # 'bus' sets need look=1 glbbus=1 busx=1
#   livery.use('metro');  T = metro.build_train('MTrain')     # 'metro' sets need metrox=1
#   livery.use(None)                             # back to the neutral colours of the kit
#   livery.for_company('Lokaltog', '2025-03-01') # the set names for a company as the case sheet writes it, on that date
#
# Colours only. No logo, name, number, lettering or copied pattern, and our own generic vehicle shapes: a colour may be
# used by anyone as a rule, a logo and a drawn design may not. Use a set only when the case is about that company.
# Sources, the reasons and what is NOT checked: LIVERY.md.
SETS = {
    # ---- trains (train.py)
    'dsb': ('train', dict(body='#c8161d', door='#dcdfe0', stripe='#c8161d', nose='#c8161d', band='#121416', skirt='#33373b', roof='#5c6165'),
            'DSB red with light grey doors and a black window band (IC5 from 2027, double-deckers, locomotives)'),
    'dsb_stog': ('train', dict(body='#c8161d', door='#eceeee', stripe='#c8161d', nose='#c8161d', band='#16181b', skirt='#33373b', roof='#5c6165'),
                 'S-train: red with white doors'),
    'dsb_ic3': ('train', dict(body='#b4babe', door='#a9b0b5', stripe='#b4babe', band='#1d3557', nose='#17181a', skirt='#33373b', roof='#7b8286'),
                'IC3: silver grey, blue window band, black rubber front'),
    'lokaltog': ('train', dict(body='#eceeed', door='#dfe2e2', stripe='#eceeed', band='#15181b', nose='#f5c400', skirt='#7d8387', roof='#9aa0a3'),
                 'Lokaltog, the look on its own site: white with a yellow cab'),
    'lokaltog_roed': ('train', dict(body='#e3e6e7', door='#d3d7d9', stripe='#e3e6e7', band='#15181b', nose='#c3202c', skirt='#5b6165', roof='#8b9195'),
                      'Lokaltog, some trains on Zealand: white and grey with a red cab'),
    'gocollective': ('train', dict(body='#1b8598', door='#1b8598', stripe='#1b8598', band='#101a1f', nose='#eeecdf', skirt='#33373b', roof='#8b9195'),
                     'GoCollective (before that Arriva), cases before 1 Sept 2026: turquoise with a cream cab'),
    'vorestog': ('train', dict(body='#eceef0', door='#eceef0', stripe='#eceef0', band='#1b2545', skirt='#5b6165', roof='#8b9195'),
                 'DSB Vores Tog, from 1 Sept 2026: white with a dark blue window band'),
    # ---- metro (metrotrain.py)
    'metro': ('metro', dict(body='#e9eae7', door='#dcdedc', stripe='#c3c7c8', band='#0b0d10', skirt='#3a3f44', roof='#c3c6c6'),
              'Copenhagen metro: white with dark windows'),
    # ---- buses (busx.py). RAL codes from the companies' own documents
    'movia': ('bus', dict(body='#ffab00', pod='#ffab00'), 'Movia: RAL 1028 melon yellow, all buses'),
    'midttrafik_by': ('bus', dict(body='#c89f04', pod='#c89f04'), 'Midttrafik city buses: RAL 1005 honey yellow'),
    'midttrafik_regional': ('bus', dict(body='#3481b8', pod='#3481b8'), 'Midttrafik regional buses: RAL 5012 light blue'),
    'fynbus': ('bus', dict(body='#5fbf2a', pod='#5fbf2a', zones=[('x', 4.80, 9.0, '#f1f3f0'), ('x', -9.0, -4.70, '#f1f3f0')]),
               'FynBus: bright green with a white front and rear'),
    'sydtrafik_by': ('bus', dict(body='#f6b000', pod='#f6b000'), 'Sydtrafik city buses: yellow'),
    'sydtrafik_regional': ('bus', dict(body='#16407c', pod='#16407c'), 'Sydtrafik regional buses: dark blue'),
    'nt': ('bus', dict(body='#eceadd', pod='#8fcfe6', zones=[('z', 1.05, 1.15, '#e6dc3c'), ('x', 4.80, 9.0, '#eceadd'), ('z', 2.52, 9.0, '#8fcfe6')]),
           'NT (North Jutland): off-white, light blue roof, a thin yellow line under the windows'),
}
# light rail: colours only, the kit has no tram (body, second colour)
TRAMS = {'hovedstadens_letbane': ('#3fc878', '#17191b'), 'odense_letbane': ('#f1f3f3', '#101214'), 'aarhus_letbane': ('#e4e9ec', '#8d2230')}

# company as the case sheet writes it -> [(first date the set is right, set names)], oldest first
COMPANY = {
    'dsb': [('', ['dsb', 'dsb_stog', 'dsb_ic3'])],
    'dsb fjern- og regionaltog': [('', ['dsb', 'dsb_ic3'])],
    'lokaltog': [('', ['lokaltog', 'lokaltog_roed'])],
    'gocollective': [('', ['gocollective']), ('2026-09-01', ['vorestog'])],
    'arriva': [('', ['gocollective']), ('2026-09-01', ['vorestog'])],
    'dsb vores tog': [('', ['vorestog'])],
    'metro service': [('', ['metro'])], 'metro': [('', ['metro'])], 'metroselskabet': [('', ['metro'])],
    'movia': [('', ['movia'])],
    'midttrafik': [('', ['midttrafik_by', 'midttrafik_regional'])],
    'fynbus': [('', ['fynbus'])],
    'sydtrafik': [('', ['sydtrafik_by', 'sydtrafik_regional'])],
    'nt': [('', ['nt'])], 'nordjyllands trafikselskab': [('', ['nt'])],
}
_KEPT = {}

def _module(kind):
    if kind == 'train': import train as m
    elif kind == 'metro': import metrotrain as m
    else: import busx as m
    return m

def use(name):
    """put a company's colours in the STYLE of its vehicle module (the vehicles built after this call get them);
    None takes every set off again. Returns 'train', 'metro' or 'bus': which kind of vehicle the set dresses."""
    if name is not None and name not in SETS: raise KeyError('livery: no set %r (there are: %s)' % (name, ', '.join(SETS)))
    if name is None:
        for kind, old in _KEPT.items(): m = _module(kind); m.STYLE.clear(); m.STYLE.update(old)
        return None
    kind, style, _ = SETS[name]; m = _module(kind)
    old = _KEPT.setdefault(kind, dict(m.STYLE))
    unknown = [k for k in style if k not in old]
    if unknown: raise KeyError('livery: %s has no style key %s' % (m.__name__, unknown))
    m.STYLE.clear(); m.STYLE.update(old); m.STYLE.update(style)
    print('LIVERY', name, '->', kind); return kind

def for_company(company, date='9999'):
    """the set names that fit a company on a date (YYYY-MM-DD), the most common one first; [] when we have none"""
    out = []
    for first, names in COMPANY.get(company.strip().lower(), []):
        if date >= first: out = names
    return list(out)
