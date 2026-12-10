# pipeline3d/blender/fetch_assets.py: downloads the CC0 Poly Haven files the pro look (look.py) uses, once per computer.
#   python fetch_assets.py <folder>          e.g. C:\Users\madso\afk-assets  (Blender's own python.exe works; no Pillow needed)
# Skips files already there, so it is safe to run again. All files are CC0 (no account, commercial use, no credit needed);
# authors are listed in ASSETS.md. Point look.py at another folder with the AFK_ASSETS environment variable.
import json, os, sys, urllib.request
UA = {'User-Agent': 'afk-look/1.0'}
HDRIS = ['hansaplatz', 'buikslotermeerplein']                                # night city, day city
TEXTURES = ['asphalt_04', 'granite_tile', 'concrete_pavement', 'knitted_fleece']
def op(u): return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=120)
def files(a): return json.load(op('https://api.polyhaven.com/files/' + a))
def get(url, out):
    if os.path.exists(out) and os.path.getsize(out) > 0: print('have', out); return
    tmp = out + '.part'; d = op(url).read(); open(tmp, 'wb').write(d); os.replace(tmp, out); print('got ', out, len(d))
def main(root):
    os.makedirs(root, exist_ok=True)
    for h in HDRIS: get(files(h)['hdri']['4k']['hdr']['url'], os.path.join(root, h + '_4k.hdr'))
    for t in TEXTURES:
        f = files(t); d = os.path.join(root, t); os.makedirs(d, exist_ok=True)
        for key, name in (('Diffuse', 'diff'), ('nor_gl', 'nor'), ('Rough', 'rough')):
            fm = f[key]['2k']; ff = fm.get('jpg') or fm.get('png')
            get(ff['url'], os.path.join(d, name + '.jpg'))
    need = [h + '_4k.hdr' for h in HDRIS] + [os.path.join(t, n + '.jpg') for t in TEXTURES for n in ('diff', 'nor', 'rough')]
    miss = [n for n in need if not os.path.exists(os.path.join(root, n))]
    print('MISSING', miss) if miss else print('ALL', len(need), 'FILES OK in', root)
if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'afk-assets'))
