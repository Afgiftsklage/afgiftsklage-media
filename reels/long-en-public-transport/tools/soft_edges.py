# soft_edges.py : gives the spoken lines their soft first and last sounds back (2 Jan 2027).
# edit_vo.py cuts a sentence 0.03 s before and 0.09 s after Whisper's word times, and Whisper is up to 0.18 s late at
# a start: "Screenshots" had lost its S, "A group" its A, "Rule five" the R. This lays the missing piece of the same raw
# take INTO the pause in front of (or after) the line. Nothing moves: every sample between the cuts and every time in
# vo.json stays as it was, so picture, captions and sound cues stay too. Where a cut had caught a piece of the
# NEXT sentence (the S of a dropped "Section ...", the Th of "Three"), that piece is taken out.
# Measured 2 Jan 2027: 10 ms levels past each of the 206 cuts in the raw takes, then each place checked on a spectrogram.
# Run after tools/splice_vo.py, before tools/make_sound.py. Writes vo/vo.wav, vo/vo.mp3 and vo/edges.json (for the ducking).
import json, subprocess
import numpy as np
SR = 48000
# line, edge, take, cut in the raw take (sample), the same cut in vo.wav (sample), gain, ms to lay in, ms to take out
EDGES = [
    (3, 'start', 'o', 303840, 300000, 1.0000, 60, 0),
    (7, 'start', 'a', 234719, 843840, 1.0000, 110, 0),
    (10, 'start', 'a', 993119, 1651680, 1.0000, 110, 0),
    (11, 'start', 'a', 1185119, 1839840, 1.0000, 40, 0),
    (12, 'end', 'a', 1385279, 2048640, 0.9999, 20, 0),
    (13, 'start', 'a', 1385278, 2063039, 0.9999, 0, 20),
    (14, 'start', 'a', 1614238, 2301600, 0.9995, 40, 0),
    (15, 'start', 'a', 1888798, 2578080, 0.9997, 50, 0),
    (16, 'start', 'a', 2003038, 2697120, 0.9997, 30, 0),
    (18, 'start', 'a', 2452318, 3071040, 0.9997, 110, 0),
    (20, 'start', 'a', 3085917, 3720000, 0.9978, 30, 0),
    (25, 'start', 'a', 3943197, 4630560, 0.9996, 40, 0),
    (26, 'start', 'a', 4200477, 4885920, 0.9991, 130, 0),
    (27, 'start', 'a', 4297437, 4988640, 0.9960, 30, 0),
    (29, 'start', 'a', 4544157, 5136480, 0.9969, 90, 0),
    (33, 'start', 'a', 5153756, 5804160, 0.9996, 50, 0),
    (34, 'start', 'a', 5256476, 5904960, 0.9975, 20, 0),
    (34, 'end', 'a', 5348204, 5996688, 0.9969, 60, 0),
    (35, 'start', 'a', 5348156, 6011040, 0.9991, 0, 60),
    (35, 'end', 'a', 5604044, 6266928, 0.9939, 0, 70),
    (37, 'start', 'a', 5721116, 6290880, 0.9983, 140, 0),
    (38, 'start', 'a', 5777756, 6355200, 0.9996, 110, 0),
    (43, 'start', 'a', 6611033, 7240800, 0.9994, 40, 0),
    (45, 'end', 'a', 7057481, 7708368, 0.9845, 0, 110),
    (47, 'start', 'a', 7170712, 7732320, 0.9950, 100, 0),
    (48, 'start', 'a', 7363672, 7975680, 0.9993, 140, 0),
    (51, 'start', 'a', 7902232, 8403840, 0.9989, 180, 0),
    (54, 'start', 'a', 8492633, 8999040, 0.9860, 70, 0),
    (56, 'start', 'b', 245273, 9282720, 0.9992, 120, 0),
    (57, 'start', 'b', 420953, 9454560, 0.9969, 40, 0),
    (58, 'start', 'b', 533273, 9566880, 0.9986, 30, 0),
    (60, 'start', 'b', 841433, 9877920, 0.9986, 170, 0),
    (63, 'end', 'b', 1380521, 10416048, 0.9991, 20, 0),
    (64, 'start', 'b', 1380473, 10430400, 0.9992, 0, 20),
    (66, 'start', 'b', 1784153, 10728000, 0.9973, 150, 0),
    (67, 'start', 'b', 1904153, 10849920, 0.9940, 110, 0),
    (70, 'start', 'b', 2363993, 11236800, 0.9984, 100, 0),
    (73, 'start', 'b', 2820953, 11604000, 0.9941, 20, 0),
    (75, 'start', 'b', 3198233, 11909760, 0.9983, 90, 0),
    (81, 'end', 'b', 4044477, 12814079, 0.9998, 40, 0),
    (82, 'start', 'b', 4044478, 12828480, 0.9997, 0, 40),
    (85, 'start', 'b', 4608480, 13283040, 1.0000, 140, 0),
    (88, 'start', 'b', 4940641, 13691040, 1.0000, 30, 0),
    (90, 'end', 'b', 5503202, 14261280, 0.9995, 0, 30),
    (91, 'start', 'b', 5503154, 14275632, 0.9997, 50, 0),
    (92, 'start', 'b', 5597235, 14370672, 0.9932, 40, 0),
    (94, 'start', 'b', 5930357, 14715312, 0.9989, 20, 0),
    (96, 'start', 'b', 6160760, 14998992, 0.9984, 20, 0),
    (101, 'end', 'b', 7086250, 15970560, 0.9998, 130, 0),
    (102, 'start', 'b', 7105403, 15984912, 0.9999, 30, 0),
    (112, 'start', 'e', 275007, 18475152, 0.9998, 30, 0),
    (113, 'start', 'e', 390207, 18589392, 0.9992, 40, 0),
    (114, 'start', 'e', 477567, 18670992, 0.9994, 80, 0),
]
FADE = int(0.012 * SR)
def load(p):
    return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                                        capture_output=True, check=True).stdout, np.float32).astype(np.float64)
vo = load('vo/vo.wav'); new = vo.copy(); RAW = {k: load('vo/raw_%s.mp3' % k) for k in sorted({e[2] for e in EDGES})}
out = {}
for n, edge, k, r, v, g, add, drop in EDGES:
    x = RAW[k] * g; A = int(add * SR / 1000); D = int(drop * SR / 1000); d = 1 if edge == 'start' else -1
    # the same place in both files? (half a second inside the line; the cuts were made at 44.1 kHz, so up to half a sample apart)
    p = slice(v + D + 960, v + D + 24960) if d > 0 else slice(v - D - 24960, v - D - 960); q = slice(p.start + r - v, p.stop + r - v)
    err = np.sqrt(np.mean((vo[p] - x[q]) ** 2)) / (np.sqrt(np.mean(vo[p] ** 2)) + 1e-4)
    assert err < 0.35, ('not the same place', n, edge, err)
    ramp = np.linspace(0, 1, FADE)
    if A:
        w = slice(v - A, v + FADE) if d > 0 else slice(v - FADE, v + A)
        pause = vo[v - A - 480:v - 24] if d > 0 else vo[v + 24:v + A + 480]
        assert np.abs(pause).max() < 1e-4, ('the pause is not empty: done already?', n, edge)
        piece = x[w.start + r - v:w.stop + r - v].copy()
        if d > 0: piece[:FADE] *= ramp; mixk = np.ones(len(piece)); mixk[-FADE // 2:] = np.linspace(1, 0, FADE // 2)
        else: piece[-FADE:] *= ramp[::-1]; mixk = np.ones(len(piece)); mixk[:FADE // 2] = np.linspace(0, 1, FADE // 2)
        new[w] = piece * mixk + vo[w] * (1 - mixk)
    if D:
        if d > 0: new[v - 480:v + D] = 0; new[v + D:v + D + FADE] *= ramp
        else: new[v - D:v + 480] = 0; new[v - D - FADE:v - D] *= ramp[::-1]
    out.setdefault(str(n), {})[edge] = (add - drop) / 1000
json.dump(out, open('vo/edges.json', 'w'), indent=0)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-c:a', 'pcm_s16le', 'vo/vo.wav'],
               input=np.clip(new, -1, 1).astype(np.float32).tobytes(), check=True)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', 'vo/vo.wav', '-c:a', 'libmp3lame', '-q:a', '2', 'vo/vo.mp3'], check=True)
print(sum(e[6] > 0 for e in EDGES), 'edges laid back in,', sum(e[7] > 0 for e in EDGES), 'strays taken out,', round(len(new) / SR, 3), 's as before')
