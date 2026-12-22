#!/usr/bin/env python3
# pipeline3d/cutroom/cutroom.py : the edit stage. One edit file in, a finished, mixed, checked video out.
#
#   python3 cutroom.py <edit.json> analyze     find the hard cuts in the picture, and where each one sits against
#                                              the nearest word and the music grid (prints + writes <out>/analysis.json)
#   python3 cutroom.py <edit.json> picture     transitions (+ optional grade) on the plate -> <out>/picture.mp4
#   python3 cutroom.py <edit.json> sound       voice + places (J/L-cuts) + effects + music, house mix -> stems + mix
#   python3 cutroom.py <edit.json> finish      picture (or the overlay render) + mix -> final mp4 at -16 LUFS, checks
#   python3 cutroom.py <edit.json> otio        the edit as an OpenTimelineIO file (opens in DaVinci Resolve, free)
#   python3 cutroom.py <edit.json> all         picture, sound, finish, otio
#
# Paths in the edit file are relative to the edit file. Times: seconds (number), or a cue: "@fine" (a cue from the
# cue table), "S:kontrol" / "E:kontrol" (start / end of a shot), "F:458" (a frame), each with an optional "+0.3"/"-0.2".
# Needs ffmpeg, numpy, scipy (and opentimelineio for `otio`). Read README.md for the edit file.
import json, os, re, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import sfx, music, pics
from scipy.signal import fftconvolve
from sfx import SR, put, db

# ---------------- the edit file ----------------
class Edit:
    def __init__(self, path):
        self.path = os.path.abspath(path); self.dir = os.path.dirname(self.path)
        self.e = json.load(open(self.path)); e = self.e
        self.fps = e.get('fps', 30); self.size = tuple(e.get('size', [1080, 1920]))
        self.out = self.p(e.get('out', 'out')); os.makedirs(self.out, exist_ok=True)
        self.cues, self.shots = {}, {}
        if 'timeline' in e:                                   # a Reel's timeline.json: shots + cues
            tl = json.load(open(self.p(e['timeline'])))
            self.cues.update(tl.get('cues', {}))
            for s in tl.get('shots', []): self.shots[s['id']] = (s['start'], s['end'])
            self.dur = tl.get('duration')
        self.cues.update(e.get('cues', {}))
        self.dur = e.get('duration', getattr(self, 'dur', None))
        v = e.get('voice', {})
        self.vo = json.load(open(self.p(v['json']))) if v.get('json') else {'lines': []}
        self.lines = [(l['start'] + v.get('offset', 0), l['end'] + v.get('offset', 0)) for l in self.vo['lines']]
        self.words = [(w.get('start', w.get('s', w.get('t', 0))) + v.get('offset', 0), w.get('word', w.get('w', ''))) for w in self.vo.get('words', [])]
        self.nframes = int(round(self.dur * self.fps))
    def p(self, rel): return rel if os.path.isabs(rel) else os.path.normpath(os.path.join(self.dir, rel))
    def t(self, x):
        if isinstance(x, (int, float)): return float(x)
        m = re.fullmatch(r'\s*(@[\w-]+|[SEF]:[\w-]+)\s*([+-]\s*[\d.]+)?\s*', x)
        if not m: raise SystemExit(f'bad time: {x!r}')
        ref, off = m.group(1), float(m.group(2).replace(' ', '')) if m.group(2) else 0.0
        if ref[0] == '@': base = self.cues[ref[1:]]
        elif ref[0] == 'S': base = self.shots[ref[2:]][0]
        elif ref[0] == 'E': base = self.shots[ref[2:]][1]
        else: base = int(ref[2:]) / self.fps
        return base + off
    def cuts(self):
        return [dict(c, at=int(round(self.t(c['at']) * self.fps)) if not isinstance(c['at'], int) else c['at'])
                for c in self.e.get('cuts', [])]

# ---------------- analyze ----------------
def analyze(E):
    src = E.p(E.e['picture'])
    found, n = pics.find_cuts(src)
    anchors = [f / E.fps for f, _ in found] + [E.t(x) for x in E.e.get('music', {}).get('hits', [])]
    beats, rep = music.tempo_map(anchors, E.dur, E.e.get('music', {}).get('beat', 0.5))
    print(f'{n} frames, {len(found)} hard cuts (frame = first frame of the new shot)')
    rows = []
    for f, s in found:
        t = f / E.fps
        wn = min(E.words, key=lambda w: abs(w[0] - t)) if E.words else (t, '')
        ln = [i for i, (a, b) in enumerate(E.lines) if a - 0.05 <= t <= b + 0.05]
        rows.append({'frame': f, 'time': round(t, 3), 'strength': s, 'nearest_word': wn[1], 'word_offset_frames': round((wn[0] - t) * E.fps, 1),
                     'inside_line': (ln[0] + 1) if ln else None})
        print(f'  F:{f:<5d} {t:7.3f}s  strength {s:5.1f}   nearest word "{wn[1]}" {rows[-1]["word_offset_frames"]:+.1f} fr'
              f'{"   (mid-line " + str(ln[0] + 1) + ")" if ln else ""}')
    print('tempo map (from, to, beats, bpm):'); [print('  ', r) for r in rep]
    json.dump({'cuts': rows, 'tempo_map': rep, 'beats': [round(b, 4) for b in beats]}, open(os.path.join(E.out, 'analysis.json'), 'w'), indent=1)

# ---------------- picture ----------------
def picture(E):
    out = os.path.join(E.out, 'picture.mp4')
    n = pics.render(E.p(E.e['picture']), out, E.nframes, E.size, E.fps, E.cuts(), E.e.get('grade'))
    print('picture:', out, n, 'frames'); return out

# ---------------- sound ----------------
TRANS_SFX = {   # the sound each transition brings, placed relative to the cut: (sound, seconds before the cut, gain dB)
    'whip': lambda c: ('whoosh', 0.27, -4, {'d': 0.45}),
    'flash': lambda c: ('shimmer', 0.12, -10, {'d': 0.8}),
    'punch': lambda c: ('sub_drop', 0.0, -6, {}),
    'dip': lambda c: ('swish', 0.15, -12, {'d': 0.3, 'f0': 300, 'f1': 1200}),
}

def mono(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).astype(np.float64)

def sound(E):
    e = E.e; D = E.dur; N = int((D + 0.5) * SR); t = np.arange(N) / SR
    sfx.seed(e.get('seed', 19))
    # --- voice (centre) ---
    voice = np.zeros(N); v = e['voice']
    if v.get('file'):
        x = mono(E.p(v['file'])); put(voice, x, v.get('offset', 0)); voice *= db(v.get('peak_db', -3.0)) / max(1e-9, np.max(np.abs(voice)))
    # --- places: one bed per place, crossfaded with J/L-cuts, plus the room the hits sound in ---
    bedL, bedR = np.zeros(N), np.zeros(N); room = []
    for pl in e.get('places', []):
        a, b = E.t(pl['from']), E.t(pl['to'])
        j = pl.get('j', e.get('j_lead', 0.25)) if a > 0 else 0.0       # J-cut: this place is heard before we see it
        l = pl.get('l', e.get('l_tail', 0.2)) if b < D - 0.01 else 0.0  # L-cut: and heard a moment after we leave
        s0, s1 = max(0, a - j), min(D, b + l); dd = s1 - s0
        for k, layer in enumerate(pl.get('beds', [])):
            name, gain = layer[0], layer[1]; kw = layer[2] if len(layer) > 2 else {}
            fn = sfx.BEDS[name]
            xl = fn(dd + 0.1, **kw)[:int(dd * SR)]; sfx.seed(e.get('seed', 19) + 101 + k); xr = fn(dd + 0.1, **kw)[:int(dd * SR)]
            if name in ('drone', 'pad'): xr = xl                       # tonal beds stay centred
            env = np.ones(len(xl)); nj, nl = int(max(j, 0.05) * SR), int(max(l, 0.05) * SR)
            env[:nj] = np.linspace(0, 1, nj) ** 0.7; env[-nl:] = np.minimum(env[-nl:], np.linspace(1, 0, nl) ** 0.7)
            put(bedL, xl * env, s0, db(gain)); put(bedR, xr * env, s0, db(gain))
        room.append((a, b, pl.get('room', 'small')))
    # --- hits: the edit file's effects + the transitions' own sounds ---
    hitsL, hitsR = np.zeros(N), np.zeros(N)
    def place_hit(name, at, gain, kw=None, pan=0.0):
        x = sfx.HITS[name](**(kw or {}))
        put(hitsL, x, at, db(gain) * (1 - max(0.0, pan))); put(hitsR, x, at, db(gain) * (1 + min(0.0, pan)))
    for h in e.get('sfx', []):
        name, at, gain = h[0], E.t(h[1]), h[2]; kw = h[3] if len(h) > 3 else {}; pan = kw.pop('pan', 0.0) if kw else 0.0
        place_hit(name, at, gain, kw, pan)
    for c in E.cuts():
        kind = c.get('t', 'cut')
        if kind in TRANS_SFX and c.get('sound', True):
            name, before, gain, kw = TRANS_SFX[kind](c); place_hit(name, c['at'] / E.fps - before, gain + c.get('sound_db', 0), kw)
    # reverb per place: the room each hit happens in
    for bus in (hitsL, hitsR):
        wet = np.zeros(N)
        for a, b, size in room:
            ir = sfx.room_ir(size); m = np.zeros(N); i, k = int(a * SR), int(b * SR); m[i:k] = 1
            m = fftconvolve(m, np.ones(int(0.05 * SR)) / int(0.05 * SR), 'same')     # soft edges
            wet += fftconvolve(bus * m, ir)[:N] * {'small': 0.16, 'medium': 0.22, 'hall': 0.3, 'dry': 0.0}[size]
        bus += wet
    # --- music ---
    mus = np.zeros((2, N)); m = e.get('music', {})
    if m:
        hits_ = [E.t(x) for x in m.get('hits', [])]
        anchors = [c['at'] / E.fps for c in E.cuts()] + hits_
        if m.get('file'):
            tr = music.load(E.p(m['file'])); bt, bpm = music.beat_track(tr)
            off, st, miss, per = music.fit_track(bt, anchors, m.get('max_stretch', 0.03))
            print(f'music: {bpm:.1f} bpm, offset {off:.2f} s, stretch {st:.3f}, mean miss {miss * 1000:.0f} ms')
            if abs(st - 1) > 1e-3:
                tr = np.vstack([np.interp(np.arange(int(tr.shape[1] * st)) / st, np.arange(tr.shape[1]), ch) for ch in tr])
            i0 = int(off * st * SR); seg = tr[:, i0:i0 + N]; mus[:, :seg.shape[1]] = seg
            for a_, mm in zip(anchors, per):                  # an anchor that missed the beat gets its own accent
                if mm > 0.05: put(hitsL, sfx.thunk(), a_, db(-14)); put(hitsR, sfx.thunk(), a_, db(-14))
        else:
            beats, rep = music.tempo_map(anchors, D, m.get('beat', 0.5))
            secs = [dict(s, **{'from': E.t(s['from']), 'to': E.t(s['to'])}) for s in m.get('sections', [])]
            sc = music.score(beats, secs, D, m.get('motif')); mus[:, :] = sc[:, :N]
            json.dump({'tempo_map': rep, 'beats': [round(b, 4) for b in beats]}, open(os.path.join(E.out, 'beats.json'), 'w'), indent=1)
        mus *= db(m.get('gain_db', -12)) / max(1e-9, np.sqrt(np.mean(mus ** 2)) / 0.1)    # music level set by its RMS
        for x in m.get('stops', []):                           # hard silence windows (a beat of nothing before a hit)
            a_, b_ = E.t(x[0]), E.t(x[1]); i, k = int(a_ * SR), int(b_ * SR); r = int(0.02 * SR)
            env = np.ones(N); env[i:k] = 0; env[max(0, i - r):i] = np.linspace(1, 0, min(r, i)); mus *= env
    # dips (video-craft: subtract for the hit): music AND the room/ambience beds drop out together just before a stake
    # hit, instead of a riser; the hit itself (sfx) still lands on its frame
    for x in e.get('music', {}).get('dips', []):
        a_, b_ = E.t(x[0]), E.t(x[1]); depth = db(x[2]) if len(x) > 2 else 0.0
        i, k = int(a_ * SR), int(b_ * SR); r = int(0.08 * SR); env = np.ones(N)
        env[i:k] = depth; env[max(0, i - r):i] = np.linspace(1, depth, min(r, i))
        bedL *= env; bedR *= env; mus *= env
    # --- house mix: the voice in front (MIX in pipeline3d/remotion/mix.ts) ---
    hm = e.get('mix', {}); BED, HIT, MUS, RAMP = hm.get('bed_under', 0.07), hm.get('hit_under', 0.15), hm.get('music_under', 0.07), hm.get('ramp', 0.2)
    gb, gh, gm = np.ones(N), np.ones(N), np.ones(N)
    for a, b in E.lines:
        k = np.clip(np.minimum((t - (a - RAMP)) / RAMP, ((b + RAMP) - t) / RAMP), 0, 1)
        gb = np.minimum(gb, 1 - k * (1 - BED)); gh = np.minimum(gh, 1 - k * (1 - HIT)); gm = np.minimum(gm, 1 - k * (1 - MUS))
    bgL = bedL * db(hm.get('beds_db', -21)) * gb + hitsL * db(hm.get('hits_db', -9)) * gh + mus[0] * gm
    bgR = bedR * db(hm.get('beds_db', -21)) * gb + hitsR * db(hm.get('hits_db', -9)) * gh + mus[1] * gm
    endf = np.clip((D - t) / hm.get('end_fade', 0.6), 0, 1); bgL *= endf; bgR *= endf
    bgL, bgR = np.tanh(bgL * 1.2) / 1.2, np.tanh(bgR * 1.2) / 1.2
    musL, musR = mus[0] * gm * endf, mus[1] * gm * endf
    n = int(D * SR)
    def save(name, L, R):
        x = np.stack([L[:n], R[:n]], axis=1).astype(np.float64)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f64le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'pcm_s24le',
                        os.path.join(E.out, name)], input=x.tobytes(), check=True)
    save('voice.wav', voice, voice); save('bg.wav', bgL, bgR); save('music.wav', musL, musR)
    save('music-raw.wav', mus[0] * endf, mus[1] * endf)          # not ducked: for a mix done elsewhere
    save('fx.wav', bgL - musL, bgR - musR); save('mix.wav', voice + bgL, voice + bgR)
    # check-mix reads VOICE from a .ts file
    open(os.path.join(E.out, 'voice-segments.ts'), 'w').write('export const VOICE: [number, number][] = ' + json.dumps([[round(a, 3), round(b, 3)] for a, b in E.lines]) + ';\n')
    r = subprocess.run([sys.executable, os.path.join(HERE, '..', 'check-mix.py'), os.path.join(E.out, 'voice.wav'), os.path.join(E.out, 'bg.wav'),
                        os.path.join(E.out, 'voice-segments.ts')], capture_output=True, text=True)
    print(r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr)
    open(os.path.join(E.out, 'check-mix.txt'), 'w').write(r.stdout + r.stderr)
    if r.returncode: raise SystemExit('check-mix FAILED: the voice is not in front (see check-mix.txt)')

# ---------------- finish ----------------
def finish(E):
    f = E.e.get('finish', {}); pic = E.p(f['picture']) if f.get('picture') else os.path.join(E.out, 'picture.mp4')
    mix = os.path.join(E.out, 'mix.wav'); out = E.p(f.get('out', os.path.join(E.out, 'final.mp4')))
    lufs = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', mix, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
    I = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', lufs)[-1]); gain = round(f.get('lufs', -16.0) - I, 2)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', pic, '-i', mix, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'slow',
                    '-crf', str(f.get('crf', 21)), '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-color_primaries', 'bt709', '-color_trc', 'bt709',
                    '-colorspace', 'bt709', '-af', f'volume={gain}dB,alimiter=limit=0.89:attack=3:release=60:level=disabled',
                    '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-movflags', '+faststart', '-shortest', out], check=True)
    chk = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', out, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
    I2 = re.findall(r'I:\s+(-?[\d.]+) LUFS', chk)[-1]; pk = re.findall(r'Peak:\s+(-?[\d.]+) dBFS', chk)[-1]
    print(f'finish: {out}  loudness {I2} LUFS, true peak {pk} dBFS (mix was {I} LUFS, gain {gain} dB)')
    return out

# ---------------- otio ----------------
def otio(E):
    import opentimelineio as ot
    R = lambda s, d: ot.opentime.TimeRange(ot.opentime.RationalTime(round(s * E.fps), E.fps), ot.opentime.RationalTime(round(d * E.fps), E.fps))
    tl = ot.schema.Timeline(name=E.e.get('name', 'cutroom')); vt = ot.schema.Track(name='V1 picture', kind=ot.schema.TrackKind.Video)
    pic = E.p(E.e['picture']); edges = [0] + [c['at'] for c in E.cuts()] + [E.nframes]
    edges = sorted(set(x for x in edges if 0 <= x <= E.nframes))
    for i, (a, b) in enumerate(zip(edges, edges[1:])):
        ref = ot.schema.ExternalReference(target_url='file://' + pic, available_range=R(0, E.dur))
        vt.append(ot.schema.Clip(name=f'shot {i + 1:02d}', media_reference=ref, source_range=R(a / E.fps, (b - a) / E.fps)))
    tl.tracks.append(vt)
    for name, f in (('A1 voice', 'voice.wav'), ('A2 music', 'music.wav'), ('A3 effects + rooms', 'fx.wav')):
        at = ot.schema.Track(name=name, kind=ot.schema.TrackKind.Audio); p = os.path.join(E.out, f)
        at.append(ot.schema.Clip(name=f, media_reference=ot.schema.ExternalReference(target_url='file://' + p, available_range=R(0, E.dur)), source_range=R(0, E.dur)))
        tl.tracks.append(at)
    out = os.path.join(E.out, E.e.get('name', 'edit') + '.otio'); ot.adapters.write_to_file(tl, out); print('otio:', out)

if __name__ == '__main__':
    E = Edit(sys.argv[1]); what = sys.argv[2] if len(sys.argv) > 2 else 'all'
    steps = {'analyze': [analyze], 'picture': [picture], 'sound': [sound], 'finish': [finish], 'otio': [otio],
             'all': [picture, sound, finish, otio]}[what]
    for s in steps: s(E)
