# pipeline3d/looktest/megascans/prep.py: turns Megascans downloads (Fab, Standard License: private use in our videos, never
# share the files on their own, never commit them) into the folders look.py reads with mega=1.
#   blender -b --python prep.py -- <downloads folder> <afk-assets folder>
#   e.g. "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --python prep.py -- C:\Users\madso\Downloads C:\Users\madso\afk-assets
# Writes <afk-assets>\megascans\<slot>\diff.jpg nor.jpg rough.jpg (+ size.txt = scan size in metres when the zip says),
# the same set with the normal map's green channel flipped in <slot>_flip\ (the still job renders both to see which way
# the scan's normals point), copies every other Megascans download into megascans\raw\ unchanged, and writes
# megascans\PREP-REPORT.txt. Only copies: never moves or deletes anything. Needs no Pillow (Blender's own image code).
import bpy, json, os, re, shutil, sys, zipfile
import numpy as np

SLOTS = {'road': 'asphalt_road_tiggcjdo_4k.zip', 'pave': 'square_concrete_pavers_ulglecvg_4k.zip',
         'tactile': 'sidewalk_tactile_tile_sbytdxp_4k.zip'}
RAW = ['asphalt_road_tiggcjdo_4k_ue_high.zip', 'urban_street_cobblestone_granite__xk0nfeqqx_high.glb',
       'modular_granite_curb_thsnah1hx_high.glb', 'road_marking_line_vh2neie_4k.zip', 'metal_manhole_cover_wdlmdgebw_high.glb',
       'railway_track_modular_kit_ufekaffdw_high.glb', 'terrazzo_floor_ujbnaf2fw_4k.zip', 'rubber_flooring_ub1mbbmcw_4k.zip',
       'furniture_fabric_sjfvce3c_4k.zip', 'autumn_leaves_scatter_sj2n22l_4k.zip']
MAPS = [('diff', r'(basecolor|base_color|albedo|diffuse)'), ('nor', r'normal(?!.*bump)'), ('rough', r'roughness'), ('gloss', r'gloss')]
IMG = ('.jpg', '.jpeg', '.png', '.exr', '.tga', '.tif', '.tiff')
REP = []
def say(*a):
    s = ' '.join(str(x) for x in a); print(s); REP.append(s)

def find(src, name):
    """the download, also when the browser renamed a second copy to 'name (1).zip'"""
    base, ext = os.path.splitext(name)
    rx = re.compile('^' + re.escape(base) + r'( \(\d+\))?' + re.escape(ext) + '$')
    hits = sorted(f for f in os.listdir(src) if rx.match(f))
    return os.path.join(src, hits[0]) if hits else None

def save_jpg(img, path):
    img.filepath_raw = path; img.file_format = 'JPEG'; img.save()

def load(path, color):
    img = bpy.data.images.load(path, check_existing=False)
    img.colorspace_settings.name = 'sRGB' if color else 'Non-Color'
    img.pixels[0]                       # images load lazily: touch the pixels so save() has data
    return img

def write_map(path_in, path_out, color, flip_g=False, invert=False):
    ext = os.path.splitext(path_in)[1].lower()
    if ext in ('.jpg', '.jpeg') and not flip_g and not invert:
        shutil.copyfile(path_in, path_out); return
    img = load(path_in, color)
    if flip_g or invert:
        w, h = img.size; px = np.empty(w * h * 4, dtype=np.float32); img.pixels.foreach_get(px); px = px.reshape(-1, 4)
        if flip_g: px[:, 1] = 1.0 - px[:, 1]
        if invert: px[:, :3] = 1.0 - px[:, :3]
        img.pixels.foreach_set(px.ravel()); img.update()
    save_jpg(img, path_out); bpy.data.images.remove(img)

def scan_size(meta_texts):
    """metres per texture repeat from the zip's json, if it says (Megascans meta lists the scan area, e.g. 2x2 m)"""
    for t in meta_texts:
        for pat in (r'"(?:physicalSize|scanArea|scan_area|size)"\s*:\s*"?\s*(\d+(?:\.\d+)?)\s*[xX×]\s*(\d+(?:\.\d+)?)',
                    r'(\d+(?:\.\d+)?)\s*[xX×]\s*(\d+(?:\.\d+)?)\s*m\b'):
            m = re.search(pat, t)
            if m: return float(m.group(1))
    return None

def prep_slot(slot, zpath, dst, tmp):
    say('\n== %s <- %s' % (slot, os.path.basename(zpath)))
    zf = zipfile.ZipFile(zpath); names = zf.namelist()
    for n in names: say('   ', n, zf.getinfo(n).file_size)
    metas = [zf.read(n).decode('utf-8', 'ignore') for n in names if n.lower().endswith('.json')]
    for t in metas: say('   json:', t[:1500].replace('\n', ' '))
    pick = {}
    for key, pat in MAPS:
        c = [n for n in names if n.lower().endswith(IMG) and re.search(pat, os.path.basename(n).lower())]
        c.sort(key=lambda n: (not n.lower().endswith(('.jpg', '.jpeg', '.png')), len(n)))
        if c: pick[key] = c[0]
    say('   picked:', json.dumps(pick))
    if 'diff' not in pick or 'nor' not in pick or ('rough' not in pick and 'gloss' not in pick):
        say('   SKIP %s: missing maps' % slot); return False
    ex = os.path.join(tmp, slot); os.makedirs(ex, exist_ok=True)
    for k, n in pick.items(): zf.extract(n, ex)
    P = {k: os.path.join(ex, n) for k, n in pick.items()}
    size = scan_size(metas)
    for sub, flip in ((slot, False), (slot + '_flip', True)):
        o = os.path.join(dst, sub); os.makedirs(o, exist_ok=True)
        write_map(P['diff'], os.path.join(o, 'diff.jpg'), True)
        write_map(P['nor'], os.path.join(o, 'nor.jpg'), False, flip_g=flip)
        if 'rough' in P: write_map(P['rough'], os.path.join(o, 'rough.jpg'), False)
        else: write_map(P['gloss'], os.path.join(o, 'rough.jpg'), False, invert=True)
        if size: open(os.path.join(o, 'size.txt'), 'w').write('%g\n' % size)
        say('   wrote', o, '(scan size %s m)' % size if size else '(scan size unknown: look.py uses the mt_%s default)' % slot)
    return True

def main(src, root):
    dst = os.path.join(root, 'megascans'); tmp = os.path.join(dst, '_unzip'); os.makedirs(tmp, exist_ok=True)
    raw = os.path.join(dst, 'raw'); os.makedirs(raw, exist_ok=True)
    ok, miss = [], []
    for slot, name in SLOTS.items():
        p = find(src, name)
        if not p: miss.append(name); continue
        shutil.copyfile(p, os.path.join(raw, name))
        if prep_slot(slot, p, dst, tmp): ok.append(slot)
    for name in RAW:
        p = find(src, name)
        if not p: miss.append(name); continue
        shutil.copyfile(p, os.path.join(raw, name)); say('raw copy', name, os.path.getsize(p))
    say('\nSLOTS OK:', ok); say('MISSING DOWNLOADS:', miss if miss else 'none')
    say('PREP DONE' if len(ok) >= 2 else 'PREP INCOMPLETE')
    open(os.path.join(dst, 'PREP-REPORT.txt'), 'w', encoding='utf-8').write('\n'.join(REP) + '\n')

if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    main(a[0], a[1])
