"""test/quick.py: a fast look at a bench shot while building it (not the final check: that is bench.py clip).

    AFK_HUMANS=... ~/bpyenv/bin/python -I test/quick.py <shot> <variant> [step=5] [yaw=50] [dist=3.2] [fig=her] [a=0] [b=end]
        [z=0.9] [lens=45] [cam=stage] [score=1] [fps=24]
Follows one figure (cam=stage: the stage's own camera), draws every <step>-th frame at 300x400 into one sheet
/tmp/bench/quick/<shot>_<variant>[_tag].jpg and prints only the scores that fail (score=1 poses every frame, no pictures).
"""
import sys, os, math, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bench, bpy, motion_score
from mathutils import Vector

def main(argv):
    shot, var = argv[:2]; o = dict(step='5', yaw='50', dist='3.2', fig='', a='0', b='', z='0.9', lens='45', cam='', score='1', tag='', cols='8', w='300', h='400', mesh='0')
    o.update(a.split('=', 1) for a in argv[2:])
    S = bench.setup(shot, var); fps = bench.FPS; sc = bpy.context.scene; n = int(round(S.dur * fps))
    a = int(float(o['a']) * fps); b = min(n, int(float(o['b']) * fps)) if o['b'] else n
    if o['score'] == '1':
        rec = motion_score.Recorder(S.figs, fps, props=S.props, mesh=o['mesh'] == '1', ground=getattr(S, 'ground', None))
        for f in range(a, b): S.pose(f / fps); bpy.context.view_layer.update(); rec.add(f / fps)
        r = rec.report(); print('SCORE', shot, var, 'fails:', ', '.join('%s=%s' % (k, _v(r, k)) for k in r['fail']) or 'none')
    out = os.path.join(bench.OUT, 'quick'); os.makedirs(out, exist_ok=True); tmp = os.path.join(out, 'f_%s_%s%s' % (shot, var, o['tag'])); os.makedirs(tmp, exist_ok=True)
    for f in glob.glob(tmp + '/*.jpg'): os.remove(f)
    sc.render.resolution_x, sc.render.resolution_y = int(o['w']), int(o['h']); step = int(o['step'])
    if step <= 0: return
    P = S.figs[o['fig']] if o['fig'] else list(S.figs.values())[0]; y = math.radians(float(o['yaw'])); D = float(o['dist']); fs = []
    for f in range(a, b, step):
        S.pose(f / fps); bpy.context.view_layer.update()
        if o['cam'] == 'stage': bench._cam(S, f / fps)
        else:
            c = P['root'].location; L = Vector((c.x, c.y, float(o['z']))); cam = sc.camera; cam.data.lens = float(o['lens'])
            cam.location = L + Vector((math.cos(y) * D, math.sin(y) * D, 0.35)); cam.rotation_euler = (L - cam.location).to_track_quat('-Z', 'Y').to_euler()
        p = os.path.join(tmp, 'f%04d.jpg' % f); sc.render.filepath = p; bpy.ops.render.render(write_still=True); fs.append((f, p))
    from PIL import Image, ImageDraw
    w, h = int(o['w']), int(o['h']); cols = int(o['cols']); im = Image.new('RGB', (w * cols, h * ((len(fs) - 1) // cols + 1)), 'white'); d = ImageDraw.Draw(im)
    for i, (f, p) in enumerate(fs):
        x, yy = i % cols * w, i // cols * h; im.paste(Image.open(p), (x, yy)); d.text((x + 4, yy + 3), '%.2f' % (f / fps), fill='black')
    p = os.path.join(out, '%s_%s%s.jpg' % (shot, var, o['tag'])); im.save(p, quality=88); print('SHEET', p)

def _v(r, k):
    try:
        f, m = k.split('.', 1); x = r['figs'][f]['metrics'][m] if 'figs' in r else r['metrics'][f][m]
        return x['value'] if isinstance(x, dict) else x
    except Exception: return '?'

if __name__ == '__main__': main(sys.argv[1:])
