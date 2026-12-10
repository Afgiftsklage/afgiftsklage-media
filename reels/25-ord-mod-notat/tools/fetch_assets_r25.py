# Extra CC0 Poly Haven files for Reel 25's country halt (on top of pipeline3d/blender/fetch_assets.py):
# a cloudy pure-sky photo (no ground, no city) and textures for grass, track gravel, brick walls and roof tiles.
#   python3 tools/fetch_assets_r25.py <asset folder> [4k]     (cloud: /tmp/ph/dl, PC: C:\Users\madso\afk-assets)
import json, os, sys, urllib.request
UA = {'User-Agent': 'afk-look/1.0'}
HDRIS = ['kloofendal_48d_partly_cloudy_puresky']
TEXTURES = ['grass_ground', 'gravel', 'brick_wall_02', 'clay_roof_tiles']
def op(u): return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=180)
def files(a): return json.load(op('https://api.polyhaven.com/files/' + a))
def get(url, out):
    if os.path.exists(out): print('have', out); return
    tmp = out + '.part'; d = op(url).read(); open(tmp, 'wb').write(d); os.replace(tmp, out); print('got ', out, len(d))
root = sys.argv[1]; res = sys.argv[2] if len(sys.argv) > 2 else '4k'
os.makedirs(root, exist_ok=True)
for h in HDRIS: get(files(h)['hdri'][res]['hdr']['url'], os.path.join(root, h + '.hdr'))
for t in TEXTURES:
    f = files(t); d = os.path.join(root, t); os.makedirs(d, exist_ok=True)
    for key, name in (('Diffuse', 'diff'), ('nor_gl', 'nor'), ('Rough', 'rough')):
        fm = f[key]['2k']; ff = fm.get('jpg') or fm.get('png'); get(ff['url'], os.path.join(d, name + '.jpg'))
need = [h + '.hdr' for h in HDRIS] + [os.path.join(t, n + '.jpg') for t in TEXTURES for n in ('diff', 'nor', 'rough')]
miss = [n for n in need if not os.path.exists(os.path.join(root, n))]
print('MISSING', miss) if miss else print('ALL', len(need), 'R25 FILES OK in', root)
