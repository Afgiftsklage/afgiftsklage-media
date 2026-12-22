# make_map.py : the outline of Denmark as plain coordinates, blender/dk_map.json. Run once; the result is committed.
#   python3 -I tools/make_map.py <ne_10m_admin_0_countries.geojson>
# Source: Natural Earth 1:10m countries (public domain, no credit needed), github.com/nvkelso/natural-earth-vector.
# Output: rings in a flat equal-area-ish projection (x = lon * cos 56 deg), scaled so the map is 1.0 high, origin at its
# centre; the five places as x, y (positions from the stations' coordinates, OpenStreetMap order lon/lat).
import json, math, os, sys
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'blender', 'dk_map.json')
K = math.cos(math.radians(56.0))
PLACES = {'Aalborg': (9.918, 57.042), 'Aarhus': (10.205, 56.150), 'Odense A': (10.386, 55.402), 'Odense B': (10.391, 55.4005), 'København': (12.565, 55.673)}
def area(r): return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(r, r[1:]))) / 2
def dp(p, eps):
    """Douglas-Peucker"""
    if len(p) < 3: return p
    (x0, y0), (x1, y1) = p[0], p[-1]; L = math.hypot(x1 - x0, y1 - y0) or 1e-12
    d = [abs((x1 - x0) * (y0 - y) - (x0 - x) * (y1 - y0)) / L if L > 1e-9 else math.hypot(x - x0, y - y0) for x, y in p]
    i = max(range(len(p)), key=lambda k: d[k])
    return [p[0], p[-1]] if d[i] < eps else dp(p[:i + 1], eps)[:-1] + dp(p[i:], eps)
def simp(r, eps):
    n = len(r) // 2; return dp(r[:n + 1], eps)[:-1] + dp(r[n:], eps)[:-1]
f = [f for f in json.load(open(sys.argv[1]))['features'] if f['properties'].get('ADM0_A3') == 'DNK'][0]
g = f['geometry']; polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
rings = [[(x * K, y) for x, y in p[0]] for p in polys]
rings = [simp(r, 0.012) for r in rings if area(r) > 0.004]
xs = [x for r in rings for x, y in r]; ys = [y for r in rings for x, y in r]
cx, cy, h = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, max(ys) - min(ys)
N = lambda x, y: [round((x - cx) / h, 5), round((y - cy) / h, 5)]
json.dump({'source': 'Natural Earth 1:10m (public domain)', 'w': round((max(xs) - min(xs)) / h, 4),
           'rings': [[N(*p) for p in r] for r in rings if len(r) >= 4], 'places': {k: N(a * K, b) for k, (a, b) in PLACES.items()}}, open(OUT, 'w'))
print('rings', len(rings), 'points', sum(map(len, rings)), 'width', round((max(xs) - min(xs)) / h, 3))
