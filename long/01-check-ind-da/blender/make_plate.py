# long/01-check-ind-da/blender/make_plate.py: joins the rendered shots into one picture track for Remotion:
# remotion/public/plate.mp4, 1920x1080, 30 fps, exactly as many frames as the video. Triptych shots are put side by side
# (636 + 6 + 636 + 6 + 636), two-column shots likewise (957 + 6 + 957), with the dark gap of the old layout.
#   python make_plate.py            (needs a full ffmpeg; run after render_all.mjs)
#
# Since 10 Dec 2026 (PC checklist): ONE numbered image sequence (blender/plate_seq/00000.jpg ...), read once at
# -framerate 30 -> no concat list, no fps guessing, no dropped or doubled frames at the joins. Frames that already
# exist as jpgs (seq / seqmb renders, main layout) are hard-linked, not copied; mp4 shots and the composited
# triptych / two-column shots are written into the sequence by ffmpeg. A shot shorter than its slot holds its last
# frame (hard links again). It prints N/N frames and stops if any frame is missing.
import json, os, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
tl = json.load(open(os.path.join(HERE, '..', 'remotion', 'src', 'timeline.json')))
FPS = tl['fps']; NF = int(round(tl['duration'] * FPS))
OUT = os.path.join(HERE, '..', 'remotion', 'public', 'plate.mp4')
SEQ = os.path.join(HERE, 'plate_seq')
GAP = '0x06090c'
FF = os.environ.get('FFMPEG', 'ffmpeg')    # needs a full ffmpeg (Remotion's bundled one lacks tpad/pad/hstack); PC: C:\Users\madso\tools\ffmpeg\bin
FP = os.environ.get('FFPROBE', 'ffprobe')
if os.path.isdir(SEQ):                      # never delete: keep the last sequence under a new name
    k = 1
    while os.path.exists(SEQ + '.old%d' % k): k += 1
    os.rename(SEQ, SEQ + '.old%d' % k); print('kept the previous sequence as', SEQ + '.old%d' % k)
os.makedirs(SEQ)
def fr(i): return os.path.join(SEQ, '%05d.jpg' % i)
def link(src, dst):
    try: os.link(src, dst)
    except OSError: shutil.copyfile(src, dst)          # another drive or no hard links: copy
for s in tl['shots']:
    sid, lay = s['id'], s['layout']
    f0 = int(round(s['start'] * FPS)); f1 = int(round(s['end'] * FPS)) if s is not tl['shots'][-1] else NF
    n = f1 - f0
    names = [None] if lay == 'main' else (('bus', 'train', 'metro') if lay == 'tri' else ('L', 'R'))
    src = [os.path.join(HERE, 'out', sid + ('' if m is None else '.' + m) + '.mp4') for m in names]
    seqs = [p[:-4] for p in src]               # `shots.py -- seq/seqmb` writes out/<render id>/<frame>.jpg
    if lay == 'main' and os.path.isdir(seqs[0]):
        have = 0
        for i in range(n):
            p = os.path.join(seqs[0], '%05d.jpg' % (f0 + i))
            if os.path.exists(p): link(p, fr(f0 + i)); have = i + 1
            elif have: link(fr(f0 + have - 1), fr(f0 + i))       # a short shot holds its last frame
            else: sys.exit('missing first frame of %s: %s' % (sid, p))
    else:
        inp = []
        for p, q in zip(src, seqs):
            if os.path.isdir(q): inp += ['-framerate', str(FPS), '-start_number', str(f0), '-i', q + '/%05d.jpg']
            elif os.path.exists(p): inp += ['-i', p]
            else: sys.exit('missing ' + p)
        k = len(src)
        if k == 1: filt = '[0:v]trim=end_frame=%d,setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop=%d[v]' % (n, n)
        else:
            legs = ''.join('[%d:v]trim=end_frame=%d,setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop=%d,format=yuv444p,pad=iw+%d:ih:0:0:color=%s[p%d];' % (i, n, n, 6 if i < k - 1 else 0, GAP, i) for i in range(k))
            filt = legs + ''.join('[p%d]' % i for i in range(k)) + 'hstack=inputs=%d,scale=1920:1080:flags=lanczos[v]' % k
        # never let ffmpeg write over an existing name: it would write THROUGH a hard link into a rendered frame
        if any(os.path.exists(fr(f0 + i)) for i in range(n)): sys.exit('%s overlaps frames already in the sequence' % sid)
        subprocess.run([FF, '-v', 'error', '-y'] + inp + ['-filter_complex', filt, '-map', '[v]', '-frames:v', str(n),
                        '-q:v', '2', '-start_number', str(f0), os.path.join(SEQ, '%05d.jpg')], check=True)
    print(sid, f0, n)
missing = [i for i in range(NF) if not os.path.exists(fr(i))]
if missing: sys.exit('sequence is missing %d frames, first %d' % (len(missing), missing[0]))
if os.path.exists(OUT):
    k = 1
    while os.path.exists(OUT[:-4] + '.old%d.mp4' % k): k += 1
    os.rename(OUT, OUT[:-4] + '.old%d.mp4' % k)
subprocess.run([FF, '-v', 'error', '-y', '-framerate', str(FPS), '-start_number', '0', '-i', os.path.join(SEQ, '%05d.jpg'),
                '-frames:v', str(NF), '-c:v', 'libx264', '-crf', '12', '-preset', 'medium', '-pix_fmt', 'yuv420p', OUT], check=True)
n = int(subprocess.run([FP, '-v', 'error', '-count_packets', '-select_streams', 'v:0', '-show_entries', 'stream=nb_read_packets', '-of', 'csv=p=0', OUT], capture_output=True, text=True).stdout.strip())
print('plate frames %d/%d' % (n, NF))
if n != NF: sys.exit('frame count mismatch')
