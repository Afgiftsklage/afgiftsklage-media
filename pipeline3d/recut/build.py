#!/usr/bin/env python3
"""build.py <job.json>   One finished Reel in, one improved Reel out.
job: {src, out, end_from (s where the old end voice starts) or asr (word times of the finished Reel, to find it), send {wav, words, hi, dur},
      cut_lines (optional, whole spoken lines to remove: [[frame0, frame1, sound0 s, sound1 s, (fade s)], ...], same length in picture and sound),
      no_trim (frames of cuts to leave alone), cap_top, cap_size, lead, tail, gain_db, patches, work}
Steps: find dead air at shot changes (analyze.py), find where the old end voice starts, render the caption (remotion/frames.mjs), run recut.py."""
import json, os, subprocess, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze as A
HERE = os.path.dirname(os.path.abspath(__file__))
FPS = 30

def quietest(path, t0, t1, win=0.06):
    a, sr = A.audio(path)
    best, bt = 1e9, t0
    for i in range(int(t0 * sr), int(t1 * sr), int(sr * 0.005)):
        e = float(np.mean(a[i:i + int(win * sr)] ** 2))
        if e < best: best, bt = e, i / sr
    return round(bt + win / 2, 3)

def main():
    job = json.load(open(sys.argv[1])); base = os.path.dirname(os.path.abspath(sys.argv[1]))
    P = lambda p: p if os.path.isabs(p) else os.path.join(base, p)
    src = P(job['src']); name = os.path.splitext(os.path.basename(job['out']))[0]
    work = P(job.get('work', 'work')); os.makedirs(work, exist_ok=True)
    spans, th, dur = A.quiet_spans(src); cuts = A.shot_cuts(src)
    t_e = job.get('end_from')
    if not t_e:                                                  # where the old end voice ("Læs mere på afgiftsklage.dk") starts, from the transcript
        asr = json.load(open(P(job['asr'])))
        endseg = [s for s in asr if 'afgiftsklage' in s['text'].lower() or 'klej' in s['text'].lower()][-1]
        w0 = [w for w in endseg['words'] if w['w'].strip().lower().startswith('læs')][-1]['s']
        t_e = quietest(src, w0 - 0.45, w0 + 0.12)
    tr = [t for t in A.trims(spans, cuts) if t['cut'] not in job.get('no_trim', []) and t['remove'][1] / FPS < t_e - 0.2]
    trims = [[t['remove'][0], t['remove'][1], t['sound'][0], t['sound'][1]] for t in tr]
    for c in job.get('cut_lines', []):                           # a whole line out: [frame0, frame1, sound0 s, sound1 s]
        trims = [t for t in trims if t[1] <= c[0] or t[0] >= c[1]] + [c]
    trims.sort(key=lambda t: t[0])
    send = job['send']; lead = job.get('lead', 0.10); tail = job.get('tail', 0.5)
    props = {'words': [[w, round(t + 0.0, 2)] for w, t in send['words']], 'hi': send['hi'], 'dur': send['dur'] + tail + 0.1, 'top': job.get('cap_top', 900), 'size': job.get('cap_size', 74), 'shade': job.get('shade', True)}
    pf = os.path.join(work, name + '.props.json'); json.dump(props, open(pf, 'w'), ensure_ascii=False)
    capdir = os.path.join(work, name + '_cap')
    r = subprocess.run(['node', 'frames.mjs', 'SendCap', pf, capdir], cwd=os.path.join(HERE, 'remotion'), capture_output=True, text=True, env={**os.environ, 'BUNDLE': os.path.join(work, '_bundle')})
    if not os.path.exists(os.path.join(capdir, 'f0000.png')): sys.exit(r.stdout[-2000:] + r.stderr[-2000:])
    edl = {'src': src, 'out': P(job['out']), 'trims': trims, 'end': {'from': t_e, 'send': P(send['wav']), 'lead': lead, 'tail': tail, 'overlay': capdir}}
    if job.get('patches'): edl['patches'] = job['patches']
    if job.get('gain_db'): edl['end']['gain_db'] = job['gain_db']
    ef = os.path.join(work, name + '.edl.json'); json.dump(edl, open(ef, 'w'), indent=1)
    print(f'{name}: source {dur:.2f} s, end voice from {t_e:.2f} s, {len(trims)} trims = {sum(t[1] - t[0] for t in trims) / FPS:.2f} s')
    for t in trims: print('   frames', t[0], '-', t[1], f'({(t[1] - t[0]) / FPS:.2f} s)')
    subprocess.run([sys.executable, os.path.join(HERE, 'recut.py'), ef], check=True)

if __name__ == '__main__':
    main()
