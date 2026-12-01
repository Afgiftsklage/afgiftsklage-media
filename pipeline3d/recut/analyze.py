#!/usr/bin/env python3
"""analyze.py <video.mp4> [--json out.json]
Finds what a finished Reel can lose without touching a spoken word:
  - quiet stretches in the sound (no voice, no effect),
  - shot changes in the picture,
  - and where the two meet: dead air that can be trimmed at a cut without a visible jump.
Prints a table and (optionally) writes it as JSON for recut.py."""
import json, subprocess, sys, re
import numpy as np

FPS = 30

def audio(path, sr=16000):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(sr), '-f', 's16le', '-'], capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768, sr

def rms_db(a, sr, hop=0.01, win=0.03):
    h, w = int(sr * hop), int(sr * win)
    n = max(1, (len(a) - w) // h)
    return np.array([20 * np.log10(np.sqrt(np.mean(a[i * h:i * h + w] ** 2)) + 1e-9) for i in range(n)]), hop

def quiet_spans(path, thresh=None, min_len=0.22):
    a, sr = audio(path)
    db, hop = rms_db(a, sr)
    loud = np.percentile(db, 90)
    th = thresh if thresh is not None else loud - 20          # 20 dB under the voice = no voice, no effect
    q = db < th
    spans, i = [], 0
    while i < len(q):
        if q[i]:
            j = i
            while j < len(q) and q[j]: j += 1
            if (j - i) * hop >= min_len: spans.append((round(i * hop, 2), round(j * hop + 0.02, 2)))
            i = j
        else: i += 1
    return spans, round(float(th), 1), len(a) / sr

def shot_cuts(path, score=0.22):
    out = subprocess.run(['ffmpeg', '-v', 'info', '-i', path, '-vf', f"select='gt(scene,{score})',showinfo", '-an', '-f', 'null', '-'], capture_output=True, text=True).stderr
    return [round(float(m.group(1)) * FPS) for m in re.finditer(r'pts_time:([0-9.]+)', out)]

def trims(spans, cuts, keep_before=0.10, keep_after=0.12, min_gain=4, late=4):
    """For each quiet span that holds (or ends just before) a shot change: frames that can go.
    Picture frames are taken from the end of the outgoing shot (and the start of the next one when the quiet runs past the cut),
    so no shot gets a jump in it. The sound loses the same length from inside the quiet span.
    When the next line starts a few frames BEFORE the cut ('late' frames at most), picture and sound are cut a little apart;
    the only effect is that the first caption word of that line shows up to 0.13 s after it is heard."""
    res = []
    for a, b in spans:
        fa, fb = int(np.ceil(a * FPS)), int(np.floor(b * FPS))
        for c in cuts:
            if fa < c <= fb + late:
                q0 = fa + round(keep_before * FPS)                 # keep a breath after the last word
                q1 = fb - round(keep_after * FPS)                  # and a short lead-in before the next
                n = q1 - q0
                if n < min_gain: break
                if c >= q1:   v0, v1 = c - n, c                    # the cut is at or after the end of the quiet: take the shot's last frames
                elif c <= q0: v0, v1 = c, c + n
                else:         v0, v1 = q0, q1                      # the cut is inside the quiet: remove around it
                res.append({'cut': c, 'remove': [v0, v1], 'sound': [round(q0 / FPS, 4), round(q1 / FPS, 4)], 'frames': n, 'quiet': [a, b]})
                break
    return res

if __name__ == '__main__':
    p = sys.argv[1]
    spans, th, dur = quiet_spans(p)
    cuts = shot_cuts(p)
    tr = trims(spans, cuts)
    print(f'{p}: {dur:.2f} s, quiet under {th} dB')
    print('shot changes (s):', ' '.join(f'{c / FPS:.2f}' for c in cuts))
    print('quiet spans:', ' '.join(f'{a:.2f}-{b:.2f}' for a, b in spans))
    for t in tr: print(f"  trim frames {t['remove'][0]}-{t['remove'][1]} ({t['frames'] / FPS:.2f} s) at the cut {t['cut'] / FPS:.2f} s (frame {t['cut']}), sound {t['sound'][0]:.2f}-{t['sound'][1]:.2f}, quiet {t['quiet'][0]}-{t['quiet'][1]}")
    print(f"total trim: {sum(t['frames'] for t in tr) / FPS:.2f} s")
    if '--json' in sys.argv:
        json.dump({'duration': dur, 'threshold_db': th, 'cuts': cuts, 'quiet': spans, 'trims': tr}, open(sys.argv[sys.argv.index('--json') + 1], 'w'), indent=1)
