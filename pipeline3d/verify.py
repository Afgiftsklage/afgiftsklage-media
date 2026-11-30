#!/usr/bin/env python3
"""verify.py: one round of the Reel verification loop (see LOOP.md).

Claude "watches" its own render instead of assuming it is fine:
  1. length            the cut is within the target (default 28-36 s)
  2. loudness          integrated loudness about -16 LUFS, true peak at or below -1 dBTP
  3. black / frozen    no black flashes, no frozen picture longer than 1.5 s (the end card may hold)
  4. spoken script     speech-to-text of the render, lined up with the script lines in vo/vo_a.json:
                       every line must be heard, in order, and the first line must start within 0.6 s
  5. voice in front    only when stems are given (--stems voice.wav bg.wav --timeline timeline.ts): runs check-mix.py
  6. contact sheet     8 small frames with the Instagram safe zones drawn in red, for ONE look by a model
                       (text inside the lines, nothing cut off, story rules: see LOOP.md, section 3)

Usage:
  python3 pipeline3d/verify.py out/reel.mp4 --script reels/NN-name/vo/vo_a.json [--out loop/v1] [--target 28 36]
         [--no-asr] [--asr-model small] [--extra-script reels/_shared/vo/end.json] [--cut 11,12]
         [--stems out/x-stem-voice.wav out/x-stem-bg.wav --timeline remotion/src/timeline.ts]

Writes <out>/report.json, <out>/report.md and <out>/contact.jpg. Exit code 0 when every automatic check passes,
1 when one fails. Needs python3, numpy, ffmpeg; faster-whisper for check 4 (skipped with a warning if missing).
"""
import argparse, difflib, json, os, re, subprocess, sys, unicodedata

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1080, 1920
SAFE_TOP, SAFE_BOTTOM, RIGHT_X, RIGHT_Y0, RIGHT_Y1 = 250, 1520, 960, 1100, 1700


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def probe(path):
    out = run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration:stream=codec_type,width,height,r_frame_rate',
               '-of', 'json', path]).stdout
    j = json.loads(out)
    v = next((s for s in j['streams'] if s['codec_type'] == 'video'), {})
    return {'duration': float(j['format']['duration']), 'width': v.get('width'), 'height': v.get('height'),
            'has_audio': any(s['codec_type'] == 'audio' for s in j['streams'])}


def loudness(path):
    err = run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-af', 'ebur128=peak=true', '-f', 'null', '-']).stderr
    tail = err[err.rfind('Summary:'):]
    i = re.search(r'I:\s*(-?[\d.]+) LUFS', tail)
    p = re.search(r'Peak:\s*(-?[\d.]+) dBFS', tail)
    return (float(i.group(1)) if i else None), (float(p.group(1)) if p else None)


def black_and_freeze(path, duration):
    err = run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-vf',
               'blackdetect=d=0.08:pix_th=0.06,freezedetect=n=0.002:d=1.5', '-an', '-f', 'null', '-']).stderr
    blacks = [(float(a), float(b)) for a, b in re.findall(r'black_start:([\d.]+) black_end:([\d.]+)', err)]
    fs = [float(x) for x in re.findall(r'freeze_start: ([\d.]+)', err)]
    fe = [float(x) for x in re.findall(r'freeze_end: ([\d.]+)', err)]
    freezes = [(a, fe[k] if k < len(fe) else duration) for k, a in enumerate(fs)]
    # a hold at the very end (end card) is fine; a black fade in the last 0.5 s too
    freezes = [(a, b) for a, b in freezes if b < duration - 0.3]
    blacks = [(a, b) for a, b in blacks if a < duration - 0.5 and not (a < 0.05 and b < 0.2)]
    return blacks, freezes


def norm(s):
    s = unicodedata.normalize('NFKC', s.lower())
    s = re.sub(r'[^\wæøå ]+', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()


def transcribe(path, model_name):
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        return None, 'faster-whisper not installed (pip install faster-whisper); spoken-script check skipped'
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', '16000', '-f', 's16le', '-'],
                         capture_output=True, check=True).stdout
    audio = np.frombuffer(raw, np.int16).astype(np.float32) / 32768  # decode with ffmpeg: avoids PyAV quirks
    # Two passes, merged per line in main(): Whisper sometimes skips a whole stretch or misses a word on sample 0,
    # and which one happens shifts with where its 30 s windows fall. Pass 2 is padded with 0.5 s of silence.
    model = WhisperModel(model_name, compute_type='int8')
    runs = []
    for pad in (0.0, 0.5):
        x = np.concatenate([np.zeros(int(16000 * pad), np.float32), audio])
        segs, _ = model.transcribe(x, language='da', word_timestamps=True, vad_filter=False)
        words = []
        for s in segs:
            for w in s.words or []:
                words.append({'w': norm(w.word), 'start': max(0.0, w.start - pad), 'end': w.end - pad})
        runs.append([w for w in words if w['w']])
    return runs, None


def match_lines(lines, words):
    """Greedy, in order: for each script line find the best-matching window of heard words after the previous match."""
    heard = [w['w'] for w in words]
    res, pos = [], 0
    for ln in lines:
        targets = [norm(ln['spoken'])] + ([norm(ln['shown'])] if ln.get('shown') else [])  # Whisper writes numbers as digits
        n = max(1, len(targets[0].split()))
        best = (0.0, pos, pos)
        for i in range(pos, min(len(heard), pos + 60)):
            for L in (n - 2, n - 1, n, n + 1, n + 2):
                if L < 1 or i + L > len(heard):
                    continue
                h = ' '.join(heard[i:i + L])
                r = max(difflib.SequenceMatcher(None, t, h).ratio() for t in targets)
                if r > best[0]:
                    best = (r, i, i + L)
        r, i, j = best
        item = {'n': ln.get('n'), 'spoken': ln['spoken'], 'heard': ' '.join(heard[i:j]), 'ratio': round(r, 2),
                'at': round(words[i]['start'], 2) if j > i else None}
        if r >= 0.55:
            pos = j
        res.append(item)
    return res


def contact_sheet(path, duration, out_jpg, n=8):
    times = [round(duration * (k + 0.5) / n, 2) for k in range(n)]
    tw, th = 270, 480
    sx = tw / W
    lines = (f"drawbox=x=0:y={SAFE_TOP * sx:.0f}:w={tw}:h=1:color=red@0.9:t=fill,"
             f"drawbox=x=0:y={SAFE_BOTTOM * sx:.0f}:w={tw}:h=1:color=red@0.9:t=fill,"
             f"drawbox=x={RIGHT_X * sx:.0f}:y={RIGHT_Y0 * sx:.0f}:w={(W - RIGHT_X) * sx:.0f}:h={(RIGHT_Y1 - RIGHT_Y0) * sx:.0f}:color=red@0.9:t=1")
    tiles = []
    tmp = out_jpg + '.d'
    os.makedirs(tmp, exist_ok=True)
    for k, t in enumerate(times):
        f = os.path.join(tmp, f'{k}.png')
        run(['ffmpeg', '-v', 'error', '-y', '-ss', str(t), '-i', path, '-frames:v', '1', '-vf',
             f"scale={tw}:{th},{lines},drawtext=text='{t:.1f}s':x=6:y=6:fontsize=18:fontcolor=yellow:box=1:boxcolor=black@0.6",
             f])
        tiles.append(f)
    inputs = sum([['-i', f] for f in tiles], [])
    layout = '|'.join(f'{(k % 4) * tw}_{(k // 4) * th}' for k in range(len(tiles)))
    run(['ffmpeg', '-v', 'error', '-y', *inputs, '-filter_complex', f'xstack=inputs={len(tiles)}:layout={layout}',
         '-q:v', '4', out_jpg])
    for f in tiles:
        os.remove(f)
    os.rmdir(tmp)
    return times


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('video')
    ap.add_argument('--script', help='vo json with "lines": [{n, start, end, shown, spoken}]')
    ap.add_argument('--extra-script', action='append', default=[], help='more vo json appended in order (end card)')
    ap.add_argument('--cut', default='', help='script line numbers cut on purpose in the edit, e.g. 11,12')
    ap.add_argument('--out', default=None)
    ap.add_argument('--target', nargs=2, type=float, default=[28, 36])
    ap.add_argument('--lufs', type=float, default=-16.0)
    ap.add_argument('--no-asr', action='store_true')
    ap.add_argument('--asr-model', default='small')
    ap.add_argument('--stems', nargs=2)
    ap.add_argument('--timeline')
    a = ap.parse_args()

    out = a.out or os.path.join(os.path.dirname(os.path.abspath(a.video)), 'verify-' + os.path.splitext(os.path.basename(a.video))[0])
    os.makedirs(out, exist_ok=True)
    checks = []

    def add(name, ok, detail, fix=''):
        checks.append({'check': name, 'ok': None if ok is None else bool(ok), 'detail': detail, 'fix': fix})

    p = probe(a.video)
    d = p['duration']
    add('format', p['width'] == W and p['height'] == H and p['has_audio'],
        f"{p['width']}x{p['height']}, audio {'yes' if p['has_audio'] else 'NO'}", 'render 1080x1920 with sound')
    lo, hi = a.target
    add('length', lo <= d <= hi, f'{d:.1f} s (target {lo:.0f}-{hi:.0f} s)',
        'cut the lines the brief marks "can go"' if d > hi else 'too short: check nothing was dropped')

    if p['has_audio']:
        i, pk = loudness(a.video)
        ok = i is not None and abs(i - a.lufs) <= 1.5 and (pk is None or pk <= -0.9)
        add('loudness', ok, f'{i} LUFS integrated, true peak {pk} dBTP (target {a.lufs:.0f} +-1.5, peak <= -1)',
            'run level.sh (2-pass loudnorm)')

    blacks, freezes = black_and_freeze(a.video, d)
    add('black frames', not blacks, ', '.join(f'{x:.2f}-{y:.2f}s' for x, y in blacks) or 'none',
        'a shot is missing its plate or a cut lands a frame early')
    add('frozen picture', not freezes, ', '.join(f'{x:.2f}-{y:.2f}s' for x, y in freezes) or 'none',
        'a shot ran out of frames, or a hold is too long: add movement')

    if a.script and p['has_audio'] and not a.no_asr:
        lines = json.load(open(a.script))['lines']
        for e in a.extra_script:
            lines = lines + json.load(open(e))['lines']
        cut = {int(x) for x in a.cut.split(',') if x.strip()}
        lines = [ln for ln in lines if ln.get('n') not in cut]
        runs, why = transcribe(a.video, a.asr_model)
        if runs is None:
            add('spoken script', None, why)
        else:
            per_run = [match_lines(lines, w) for w in runs]
            res = [max(group, key=lambda r: r['ratio']) for group in zip(*per_run)]
            words = min(runs, key=lambda w: w[0]['start'] if w else 99)
            json.dump(res, open(os.path.join(out, 'lines.json'), 'w'), ensure_ascii=False, indent=1)
            missing = [r for r in res if r['ratio'] < 0.55]
            weak = [r for r in res if 0.55 <= r['ratio'] < 0.7]
            first = words[0]['start'] if words else None
            add('spoken script', not missing,
                f"{len(res) - len(missing)}/{len(res)} lines heard" +
                (''.join(f"\n    MISSING line {r['n']}: \"{r['spoken']}\" (heard \"{r['heard']}\", {r['ratio']})" for r in missing)) +
                (''.join(f"\n    unclear line {r['n']}: \"{r['spoken']}\" heard \"{r['heard']}\" ({r['ratio']}): listen" for r in weak)),
                'a line was cut or drowned out: check the edit and the mix')
            add('hook starts at once', first is not None and first <= 0.6, f'first word at {first:.2f} s' if first is not None else 'no speech heard',
                'start the voice on frame 1: the first 2 s decide if people stay')

    if a.stems and a.timeline:
        r = run([sys.executable, os.path.join(HERE, 'check-mix.py'), a.stems[0], a.stems[1], a.timeline])
        add('voice in front', r.returncode == 0, (r.stdout.strip().splitlines() or ['?'])[-1], 'duck beds and hits more (mix.ts)')

    sheet = os.path.join(out, 'contact.jpg')
    times = contact_sheet(a.video, d, sheet)

    auto = [c for c in checks if c['ok'] is not None]
    passed = sum(1 for c in auto if c['ok'])
    report = {'video': a.video, 'duration': d, 'passed': passed, 'total': len(auto),
              'all_ok': passed == len(auto), 'checks': checks, 'contact_sheet': sheet, 'sheet_times': times}
    json.dump(report, open(os.path.join(out, 'report.json'), 'w'), ensure_ascii=False, indent=1)
    md = [f'# verify: {os.path.basename(a.video)}', '', f'{passed}/{len(auto)} automatic checks pass. Contact sheet: contact.jpg '
          f'(frames at {", ".join(str(t) for t in times)} s; red lines = Instagram safe zones).', '']
    for c in checks:
        mark = 'PASS' if c['ok'] else ('skip' if c['ok'] is None else 'FAIL')
        md.append(f"- **{mark}** {c['check']}: {c['detail']}" + (f"  \n  fix: {c['fix']}" if c['ok'] is False and c['fix'] else ''))
    open(os.path.join(out, 'report.md'), 'w').write('\n'.join(md) + '\n')
    print('\n'.join(md))
    sys.exit(0 if report['all_ok'] else 1)


if __name__ == '__main__':
    main()
