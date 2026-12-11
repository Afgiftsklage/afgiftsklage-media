# tools/add_music.py : lays the Cutroom music bed (pipeline3d/cutroom/jobs/reel-23.json, stem out/cutroom-music/music.wav,
# already ducked under the voice by the house rule) under the voice + effects mix (sound/mix.flac from make_sound.py),
# writes out/mix.wav for tools/finish.sh, and runs check-mix on voice vs everything else.
# Run from the Reel folder:  python3 ../../pipeline3d/cutroom/cutroom.py ../../pipeline3d/cutroom/jobs/reel-23.json sound
#                            python3 tools/add_music.py
import json, os, subprocess, sys
import numpy as np
SR = 48000
def read(path, ch=2):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', str(ch), '-ar', str(SR), '-f', 'f64le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float64).reshape(-1, ch)
def save(path, x):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f64le', '-ar', str(SR), '-ac', str(x.shape[1]), '-i', '-', '-c:a', 'pcm_s24le', path], input=x.astype(np.float64).tobytes(), check=True)
os.makedirs('out', exist_ok=True)
mix = read('sound/mix.flac'); mus = read('out/cutroom-music/music.wav')
voice = read('sound/voice.flac') if os.path.exists('sound/voice.flac') else read('out/voice.wav')
n = min(len(mix), len(mus), len(voice)); mix, mus, voice = mix[:n], mus[:n], voice[:n]
out = mix + mus
pk = float(np.max(np.abs(out)))
if pk > 0.98: out *= 0.98 / pk
save('out/mix.wav', out); save('out/voice-only.wav', voice); save('out/bg-all.wav', out - voice)
T = json.load(open('remotion/src/timeline.json'))
r = subprocess.run([sys.executable, '../../pipeline3d/check-mix.py', 'out/voice-only.wav', 'out/bg-all.wav', 'out/cutroom-music/voice-segments.ts'], capture_output=True, text=True)
print(r.stdout.strip() or r.stderr.strip())
print('wrote out/mix.wav', round(n / SR, 2), 's, peak', round(float(np.max(np.abs(out))), 3))
sys.exit(r.returncode)
