# vidmocap: phone video -> motion for our figures

Mads films a move on his phone; we turn it into arm, hand, finger and head motion that any of our MakeHuman figures
can play. Everything runs in the cloud container (no Mac or PC install). MediaPipe (Apache-2.0, commercial use OK).

```
python -I extract.py move.mp4 lm.json --models <dir with the 3 .task files>   # ~7 s per 100 frames, CPU
python -I clip.py lm.json clip.json [--facing fixed|track] [--head-zero t]     # numpy only
# in Blender:
import vidmocap.play as vm; C = vm.load('clip.json'); fr = vm.frame_at(C, t)
human.pose(P, loc, face, t, arms='keep', bend=fr['bend']); vm.apply(P, fr)
```

Setup (once per container): `python3 -m venv mpenv && mpenv/bin/pip install mediapipe opencv-python-headless`, and
download the pose (heavy), hand and face landmarker models (URLs in extract.py).

## What each step does
- **extract.py**: pose landmarker (33 body points, metres), hand landmarker on the whole frame plus a crop round each
  wrist (hands far from the camera), face landmarker on a crop round the head (its 4x4 transform gives the head turn).
  Each hand goes to the body wrist it sits on. `chi` = which way the palm turns in the image.
- **clip.py**: fills short gaps, smooths, then for each frame: torso bend, head pitch/yaw, wrist and elbow relative to
  the shoulder in the chest frame (divided by arm length, so it fits kids), palm frame, finger flex angles.
  Fixes for one-camera weak spots: bone depth set so each arm bone keeps its full length (a forward reach no
  longer comes out short); body facing from hips + shoulders together, one value per take (`--facing fixed`);
  hand depth mirrored when it disagrees with the image (`chi`); a palm can't turn over between two frames
  (walks out from the frame where the palm faced the camera most squarely).
- **play.py**: puts the clip on a figure through `human._arm_to` (so `limits.fix_wrist` keeps every wrist human),
  `human._curl` (clamped by `limits.clamp_curl`) and `human.look`. The figure's own hand-bone offset and rest finger
  bends are measured once (`ref`). A hand the camera lost is relaxed. Props still use the kit's hold calls +
  grasp.py: the clip gives the arm path and timing, the grip fit makes the hold real.

## Round trip (11 Dec 2026, test/)
Our own pax_f rendered taking out a phone, phone to the ear, showing and waving a card (96 frames), captured back
and played on pax_f (same figure, so every error is the pipeline's):

| | front camera | 45 deg camera |
|---|---|---|
| head turn | 5 deg | 12 deg |
| wrist position (median) | 10 cm | 11 cm |
| elbow (median) | 9 cm | 9 cm |
| palm direction (median) | 26 deg | 39 deg (far hand hidden 70 % of frames) |
| finger bends on held props | 22 deg (fingers hidden behind the prop) | 20 deg |
| joints over range | 0 | 0 |

The test figure is a grey workbench render 2.6 m away (hands ~40 px), harder for MediaPipe than a real person on a
1080p phone video. Gestures, timing, lean and head come through well; fingers holding a phone or card do not
(hidden): keep using the kit grips for those, and film finger moves as separate close-ups.

## Known limits
- One camera: depth is the weak axis, but the 45 deg camera hid the far hand and was worse overall, so film from the
  front (a second take from the side only for a move that is all towards/away from the camera).
- No root motion (walking) in v1: our mocap walk stays. Feet planted.
- Fingers only from close-ups with the hand clearly visible.
