# words.py <audio> <out.json> : word times from faster-whisper (medium, Danish). What was HEARD, to check against the script.
import json, subprocess, sys
import numpy as np
from faster_whisper import WhisperModel
src, out = sys.argv[1], sys.argv[2]
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', src, '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'], capture_output=True, check=True).stdout
audio = np.frombuffer(raw, np.float32)   # decode with ffmpeg first: PyAV fails on some mp3 metadata
model = WhisperModel('medium', device='cpu', compute_type='int8')
segs, _ = model.transcribe(audio, language=(sys.argv[3] if len(sys.argv) > 3 else 'da'), word_timestamps=True, vad_filter=False, beam_size=5)
words = [{'w': w.word.strip(), 's': round(w.start, 3), 'e': round(w.end, 3)} for s in segs for w in s.words]
json.dump(words, open(out, 'w'), ensure_ascii=False, indent=0)
print(' '.join(w['w'] for w in words))
