# fetch_props.py : the Poly Haven files only this Reel uses (kitchen textures + drawer clutter), once per computer.
#   python -I fetch_props.py <asset folder>      e.g. C:\Users\madso\afk-assets  (same folder as pipeline3d/blender/fetch_assets.py)
# All CC0 (no account, commercial use, no credit needed). Written to <folder>/skuffe/. Skips files already there.
import json, os, sys, urllib.request
UA = {'User-Agent': 'afk-look/1.0'}
TEXTURES = ['oak_veneer_01', 'white_oak_veneer', 'plastered_wall_04']
MODELS = ['medical_tape', 'small_plastic_torch', 'measuring_tape_01', 'vintage_lighter', 'stationery_supplies', 'screwdriver',
          'potted_plant_04', 'pot_enamel_01', 'wooden_cutting_board', 'food_apple_01', 'wooden_spoon', 'yellow_onion', 'food_lime_01']
def op(u): return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=120)
def files(a): return json.load(op('https://api.polyhaven.com/files/' + a))
def get(url, out):
    if os.path.exists(out) and os.path.getsize(out) > 0: return
    os.makedirs(os.path.dirname(out), exist_ok=True)
    tmp = out + '.part'; d = op(url).read(); open(tmp, 'wb').write(d); os.replace(tmp, out)
def main(root):
    root = os.path.join(root, 'skuffe'); need = []
    for t in TEXTURES:
        f = files(t)
        for key, name in (('Diffuse', 'diff'), ('nor_gl', 'nor'), ('Rough', 'rough')):
            fm = f[key]['2k']; ff = fm.get('jpg') or fm.get('png'); p = os.path.join(root, t, name + '.jpg'); get(ff['url'], p); need.append(p)
    for m in MODELS:
        g = files(m)['gltf']['1k']['gltf']; p = os.path.join(root, m, m + '.gltf'); get(g['url'], p); need.append(p)
        for rel, inc in g.get('include', {}).items():
            q = os.path.normpath(os.path.join(root, m, rel))
            if not q.startswith(os.path.normpath(os.path.join(root, m))): raise SystemExit('odd path ' + rel)
            get(inc['url'], q); need.append(q)
    miss = [n for n in need if not os.path.exists(n)]
    print('MISSING', miss) if miss else print('ALL', len(need), 'FILES OK in', root)
if __name__ == '__main__': main(sys.argv[1])
