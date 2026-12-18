"""pipeline3d/humans/sheet.py: three-angle check sheet for a figure's move (18 Dec 2026).

Numbers (limits.check, hand_check) can't see a stiff stance or a robotic wave. Before a move goes to Mads, render it
from the front, 3/4 and the side at its key frames and look at the sheet: weight on one leg, arm arcs, palm facing,
wrist line, fingers, head. Also measures planted-foot slide (a foot near the floor that moves sideways).

    import sheet
    sheet.render(P, pose_fn, times=[0.0, 0.6, 1.2, 1.8], out='/tmp/x/wave_sheet.png', label='mx_wave pax_f')
pose_fn(t) poses the frame (human.clip / pose / actions); P['root'] should sit at the origin facing +x.
Workbench (fast, textures on) is enough to judge a pose; the shot's own lighting is checked in its stills.
"""
import os, math
import bpy
from mathutils import Vector

ANGLES = (('front', 0.0), ('3/4', 45.0), ('side', 90.0))

def _cam(sc):
    cam = sc.camera
    if cam is None or cam.name != 'sheet_cam':
        cam = bpy.data.objects.new('sheet_cam', bpy.data.cameras.new('sheet_cam')); sc.collection.objects.link(cam)
    return cam

def setup(res=(540, 900)):
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'TEXTURE'
    sc.display.shading.show_shadows = True; sc.display.shading.show_cavity = True
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.film_transparent = False
    sc.display.shading.background_type = 'VIEWPORT'; sc.display.shading.background_color = (0.62, 0.64, 0.67)
    if sc.world is None: sc.world = bpy.data.worlds.new('sheet_world')
    sc.world.color = (0.62, 0.64, 0.67)
    if 'sheet_floor' not in bpy.data.objects:
        bpy.ops.mesh.primitive_plane_add(size=6.0, location=(0, 0, 0)); bpy.context.active_object.name = 'sheet_floor'
    sc.camera = _cam(sc)
    return sc

def feet(P):
    """world position of each foot's ball and heel (for slide)"""
    pb = P['arm'].pose.bones; mw = P['arm'].matrix_world
    return {s: (mw @ pb['ball_' + s].head, mw @ pb['foot_' + s].head) for s in ('l', 'r')}

def render(P, pose_fn, times, out, label='', height=1.0, dist=3.0, lens=40, check_dt=1 / 24.0, t_end=None):
    import limits
    from PIL import Image, ImageDraw, ImageFont
    try: font = ImageFont.load_default(size=22)
    except TypeError: font = ImageFont.load_default()
    sc = setup(); cam = sc.camera; cam.data.lens = lens
    d = os.path.dirname(out); os.makedirs(d, exist_ok=True)
    tiles = []
    for t in times:
        pose_fn(t); bpy.context.view_layer.update()
        row = []
        for nm, yaw in ANGLES:
            a = math.radians(yaw)
            cam.location = Vector((math.cos(a) * dist, math.sin(a) * dist, height))
            cam.rotation_euler = (Vector((0, 0, height * 0.95)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
            p = os.path.join(d, '_tile.png'); sc.render.filepath = p
            bpy.ops.render.render(write_still=True)
            row.append((nm, Image.open(p).convert('RGB').copy()))
        tiles.append((t, row))
    # numbers over the whole move: joints over range and planted-foot slide
    t0 = min(times); t1 = max(times) if t_end is None else t_end
    over = 0; worst = {}; slide = 0.0; prev = None; n = 0
    t = t0
    while t <= t1 + 1e-6:
        pose_fn(t); bpy.context.view_layer.update()
        c = limits.check(P); over += 1 if c['over'] else 0
        for j, w in c['joints'].items(): worst[j] = w
        f = feet(P)
        if prev:
            for s in ('l', 'r'):
                for q, q0 in zip(f[s], prev[s]):
                    if q.z < 0.06 and q0.z < 0.06:
                        slide = max(slide, (Vector((q.x, q.y)) - Vector((q0.x, q0.y))).length / check_dt)
        prev = f; n += 1; t += check_dt
    w0, h0 = tiles[0][1][0][1].size
    W = w0 * 3; H = h0 * len(tiles) + 60
    sheet = Image.new('RGB', (W, H), (245, 245, 245)); dr = ImageDraw.Draw(sheet)
    txt = '%s   frames over joint range: %d of %d   planted-foot slide max %.0f mm/s' % (label, over, n, slide * 1000)
    dr.text((12, 8), txt, fill=(20, 20, 20), font=font)
    if worst: dr.text((12, 32), 'over: ' + ', '.join('%s %s' % kv for kv in list(worst.items())[:4]), fill=(170, 30, 30), font=font)
    for r, (t, row) in enumerate(tiles):
        for c_, (nm, im) in enumerate(row):
            sheet.paste(im, (c_ * w0, 60 + r * h0))
            dr.text((c_ * w0 + 10, 60 + r * h0 + 8), '%s  t=%.2f s' % (nm, t), fill=(20, 20, 20), font=font)
    sheet.save(out)
    return dict(over_frames=over, frames=n, slide_mm_s=slide * 1000, worst=worst, out=out)
