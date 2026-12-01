#!/usr/bin/env python3
"""recut.py <edl.json>
Re-edits a FINISHED Reel (picture and sound already baked together) without its source project:
  1. removes frame ranges (dead air at shot changes, or a whole line) from picture and sound together,
  2. replaces the spoken end line with a new one (the "send den til ..." line), on a bed of the Reel's own room tone,
  3. lays a caption (PNG frames with alpha, from remotion/) over the end card,
  4. encodes once.
EDL keys: src, out, trims [[f0, f1], ...] (frames, f1 not included; optional third/fourth value = sound range in s, fifth = fade length in s),
          end {from: s in the SOURCE where the old end voice starts, send: wav, lead, tail, overlay: dir of PNGs},
          patches (optional): extra ffmpeg overlay inputs, see README."""
import json, subprocess, sys, os, re, tempfile
import numpy as np

FPS, SR = 30, 48000

def sh(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, **kw)
    if r.returncode: sys.exit((r.stderr if isinstance(r.stderr, str) else r.stderr.decode())[-3000:])
    return r

def read_audio(path):
    raw = sh(['ffmpeg', '-v', 'error', '-i', path, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-']).stdout
    return np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).copy()

def write_wav(path, a):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'pcm_s24le', path], stdin=subprocess.PIPE)
    p.communicate(a.astype(np.float32).tobytes())

def lufs(path, t0=None, t1=None):
    cmd = ['ffmpeg', '-nostats', '-v', 'info']
    if t0 is not None: cmd += ['-ss', str(t0)]
    if t1 is not None: cmd += ['-to', str(t1)]
    out = subprocess.run(cmd + ['-i', path, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
    i = re.findall(r'I:\s+(-?[0-9.]+) LUFS', out); pk = re.findall(r'Peak:\s+(-?[0-9.]+) dBFS', out)
    return float(i[-1]), float(pk[-1])

def room_tone(a, length, seed=0.6):
    """The quietest stretch of the Reel, looped with crossfades, so the new ending sits on the same air as the rest."""
    w = int(SR * seed); hop = int(SR * 0.05)
    best, bi = 1e9, 0
    for i in range(int(SR * 1.0), len(a) - w - int(SR * 0.3), hop):
        e = float(np.mean(a[i:i + w] ** 2))
        if e < best: best, bi = e, i
    piece = a[bi:bi + w]
    xf = int(SR * 0.08); out = np.zeros((length + w, 2), dtype=np.float32); pos = 0
    ramp = np.linspace(0, 1, xf)[:, None]
    while pos < length:
        seg = piece.copy(); seg[:xf] *= ramp; seg[-xf:] *= ramp[::-1]
        out[pos:pos + w] += seg; pos += w - xf
    return out[:length], 10 * np.log10(best + 1e-12)

def main():
    edl = json.load(open(sys.argv[1])); base = os.path.dirname(os.path.abspath(sys.argv[1]))
    P = lambda p: p if os.path.isabs(p) else os.path.join(base, p)
    src, out = P(edl['src']), P(edl['out'])
    a = read_audio(src)
    nfr = int(sh(['ffprobe', '-v', 'error', '-count_packets', '-select_streams', 'v', '-show_entries', 'stream=nb_read_packets', '-of', 'csv=p=0', src], text=True).stdout.strip().strip(','))
    trims = sorted(edl.get('trims', []), key=lambda t: t[0])
    end = edl.get('end')
    total_fr = nfr
    cap_start_src = None
    if end:
        t_e = end['from']; lead = end.get('lead', 0.0); tail = end.get('tail', 0.55)
        send = read_audio(P(end['send']))
        write_wav('/tmp/_send.wav', send)
        i_src, _ = lufs(src, 0, t_e); i_send, _ = lufs('/tmp/_send.wav')
        gain = 10 ** ((i_src - i_send + end.get('gain_db', 0.0)) / 20)
        n_e = int(t_e * SR); new_len = n_e + int((lead + tail) * SR) + len(send)
        new_fr = int(np.ceil(new_len / SR * FPS))
        tone, tone_db = room_tone(a, new_len - n_e + int(0.05 * SR))
        b = np.zeros((new_len, 2), dtype=np.float32)
        b[:n_e] = a[:n_e]
        fo = int(SR * 0.04); b[n_e - fo:n_e] *= np.linspace(1, 0, fo)[:, None]          # old sound out
        t = tone[:new_len - n_e + fo].copy(); t[:fo] *= np.linspace(0, 1, fo)[:, None]    # room tone in
        b[n_e - fo:] += t[:len(b) - n_e + fo]
        s0 = n_e + int(lead * SR); b[s0:s0 + len(send)] += send * gain
        fe = int(SR * 0.12); b[-fe:] *= np.linspace(1, 0, fe)[:, None]
        a = b; total_fr = new_fr; cap_start_src = t_e + lead
        print(f'end: old voice out at {t_e:.2f} s, send line {len(send) / SR:.2f} s, gain {20 * np.log10(gain):+.1f} dB, room tone {tone_db:.0f} dB, source length now {new_len / SR:.2f} s ({new_fr} frames, was {nfr})')
    # sound: remove the trimmed ranges, short crossfade at each join
    keep, pos = [], 0
    for t in trims:
        a0, a1 = (t[2], t[3]) if len(t) >= 4 else (t[0] / FPS, t[1] / FPS)
        keep.append((pos, int(a0 * SR))); pos = int(a1 * SR)
    keep.append((pos, len(a)))
    fades = [int(SR * (t[4] if len(t) >= 5 else 0.012)) for t in trims]    # optional fifth value: fade length in s at that join
    parts = []
    for i, (x, y) in enumerate(keep):
        seg = a[x:y].copy()
        if i > 0: xf = min(fades[i - 1], len(seg)); seg[:xf] *= np.linspace(0, 1, xf)[:, None]
        if i < len(keep) - 1: xf = min(fades[i], len(seg)); seg[-xf:] *= np.linspace(1, 0, xf)[:, None]
        parts.append(seg)
    a2 = np.concatenate(parts)
    write_wav('/tmp/_recut.wav', a2)
    # picture
    removed = lambda f: sum(min(f, t[1]) - t[0] for t in trims if t[0] < f)
    drop = '+'.join(f'between(n,{t[0]},{t[1] - 1})' for t in trims) or '0'
    extra = max(0, total_fr - nfr)
    vf = f"[0:v]tpad=stop_mode=clone:stop_duration={extra / FPS + 0.5:.3f},select='not({drop})*lt(n,{total_fr})',setpts=N/{FPS}/TB[v0]"
    inputs = ['-i', src]; last = 'v0'; idx = 1
    for p in edl.get('patches', []):                 # {"dir": png frames, "from": source frame, "n": count}
        f0 = p['from'] - removed(p['from'])
        inputs += ['-thread_queue_size', '64', '-framerate', str(FPS), '-start_number', '0', '-i', os.path.join(P(p['dir']), 'f%04d.png')]
        vf += f";[{idx}:v]setpts=PTS+{f0 / FPS:.5f}/TB[p{idx}];[{last}][p{idx}]overlay=0:0:eof_action=pass[v{idx}]"
        last = f'v{idx}'; idx += 1
    if end and end.get('overlay'):
        f0 = round(cap_start_src * FPS); f0 -= removed(f0)
        inputs += ['-thread_queue_size', '64', '-framerate', str(FPS), '-start_number', '0', '-i', os.path.join(P(end['overlay']), 'f%04d.png')]
        vf += f";[{idx}:v]setpts=PTS+{f0 / FPS:.5f}/TB[p{idx}];[{last}][p{idx}]overlay=0:0:eof_action=repeat[v{idx}]"
        last = f'v{idx}'; idx += 1
    out_fr = total_fr - sum(t[1] - t[0] for t in trims)
    tmp = out + '.tmp.mp4'
    sh(['ffmpeg', '-v', 'error', '-y'] + inputs + ['-i', '/tmp/_recut.wav', '-filter_complex', vf, '-map', f'[{last}]', '-map', f'{idx}:a',
        '-frames:v', str(out_fr), '-r', str(FPS), '-c:v', 'libx264', '-preset', 'slow', '-crf', str(edl.get('crf', 17)), '-pix_fmt', 'yuv420p',
        '-profile:v', 'high', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709',
        '-af', 'alimiter=limit=0.84:attack=3:release=40:level=disabled', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-shortest', '-movflags', '+faststart', tmp])
    os.replace(tmp, out)
    i, pk = lufs(out)
    dur = float(sh(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', out], text=True).stdout)
    print(f'wrote {out}: {dur:.2f} s (was {nfr / FPS:.2f}), {i:.1f} LUFS, peak {pk:.1f} dBFS, {os.path.getsize(out) / 1e6:.1f} MB')

if __name__ == '__main__':
    main()
