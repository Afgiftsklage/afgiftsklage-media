# tools/make_plate.py: joins the rendered shots into the picture track Remotion overlays (PLATES=true):
# remotion/public/plates/plates.mp4, 1920x1080, 30 fps, exactly as many frames as the film (12,090).
#   python tools/make_plate.py        (from reels/long-en-public-transport; needs a full ffmpeg + ffprobe on PATH or in FFMPEG/FFPROBE)
#
# PC checklist, 10 Dec 2026: ONE numbered image sequence (blender/plate_seq/00000.jpg ...) read once at -framerate 30,
# never a concat list plus fps: no dropped or doubled frames at the joins. Frames that already exist as jpgs (seq / seqmb
# renders in blender/out/<shot>/) are hard-linked, not copied; mp4 shots (anim renders, blender/out/<shot>.mp4) are written
# into the sequence by ffmpeg. A shot shorter than its slot holds its last frame. It prints N/N frames and stops if any
# frame is missing (no black fill: replaces tools/join_plates.sh for finals). Never deletes: old outputs are renamed.
import json, os, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); W = os.path.abspath(os.path.join(HERE, '..'))
tl = json.load(open(os.path.join(W, 'remotion', 'src', 'timeline.json')))
FPS = int(tl.get('fps', 30)); NF = int(round(tl['duration'] * FPS))
OUT = os.path.join(W, 'remotion', 'public', 'plates', 'plates.mp4')
SEQ = os.path.join(W, 'blender', 'plate_seq')
FF = os.environ.get('FFMPEG', 'ffmpeg'); FP = os.environ.get('FFPROBE', 'ffprobe')

def keep(p):
    """rename an existing file or folder to <name>.oldN (never delete)"""
    if not os.path.exists(p): return
    base, ext = (p, '') if os.path.isdir(p) else os.path.splitext(p)
    k = 1
    while os.path.exists('%s.old%d%s' % (base, k, ext)): k += 1
    os.rename(p, '%s.old%d%s' % (base, k, ext)); print('kept the previous one as', '%s.old%d%s' % (base, k, ext))

keep(SEQ); os.makedirs(SEQ)
def fr(i): return os.path.join(SEQ, '%05d.jpg' % i)
def link(src, dst):
    try: os.link(src, dst)
    except OSError: shutil.copyfile(src, dst)          # another drive or no hard links: copy

shots = tl['shots']
for s in shots:
    sid = s['id']; f0 = int(round(s['start'] * FPS)); f1 = int(round(s['end'] * FPS)) if s is not shots[-1] else NF
    n = f1 - f0
    mp4 = os.path.join(W, 'blender', 'out', sid + '.mp4'); sq = os.path.join(W, 'blender', 'out', sid)
    nj = len([x for x in os.listdir(sq) if x.endswith('.jpg') and not x.endswith('.part.jpg')]) if os.path.isdir(sq) else 0
    if nj:                                           # seq / seqmb frames, numbered by film frame
        have = 0
        for i in range(n):
            p = os.path.join(sq, '%05d.jpg' % (f0 + i))
            if os.path.exists(p): link(p, fr(f0 + i)); have = i + 1
            elif have: link(fr(f0 + have - 1), fr(f0 + i))
            else: sys.exit('missing first frame of %s: %s' % (sid, p))
        if have < n - 2: sys.exit('%s: only %d of %d frames rendered' % (sid, have, n))
        how = 'frames %d' % have
    elif os.path.exists(mp4):
        # never let ffmpeg write over an existing name: it would write THROUGH a hard link into a rendered frame
        if any(os.path.exists(fr(f0 + i)) for i in range(n)): sys.exit('%s overlaps frames already in the sequence' % sid)
        filt = '[0:v]trim=end_frame=%d,setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop=%d,scale=1920:1080:flags=lanczos[v]' % (n, n)
        subprocess.run([FF, '-v', 'error', '-y', '-i', mp4, '-filter_complex', filt, '-map', '[v]', '-frames:v', str(n),
                        '-q:v', '2', '-start_number', str(f0), os.path.join(SEQ, '%05d.jpg')], check=True)
        how = 'mp4'
    else:
        sys.exit('missing %s (no %s and no frames in %s)' % (sid, mp4, sq))
    print(sid, f0, n, how)
missing = [i for i in range(NF) if not os.path.exists(fr(i))]
if missing: sys.exit('sequence is missing %d frames, first %d' % (len(missing), missing[0]))
os.makedirs(os.path.dirname(OUT), exist_ok=True); keep(OUT)
subprocess.run([FF, '-v', 'error', '-y', '-framerate', str(FPS), '-start_number', '0', '-i', os.path.join(SEQ, '%05d.jpg'),
                '-frames:v', str(NF), '-c:v', 'libx264', '-crf', '12', '-preset', 'medium', '-pix_fmt', 'yuv420p', OUT], check=True)
n = int(subprocess.run([FP, '-v', 'error', '-count_packets', '-select_streams', 'v:0', '-show_entries', 'stream=nb_read_packets',
                        '-of', 'csv=p=0', OUT], capture_output=True, text=True).stdout.strip())
print('plate frames %d/%d' % (n, NF))
if n != NF: sys.exit('frame count mismatch')
