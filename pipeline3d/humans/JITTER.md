# Shaking: finding it and taking it out (`jitter.py`)

    python3 pipeline3d/humans/jitter.py check reels/<video> [shots]    # lists what shakes, exit 1 when something does
    python3 pipeline3d/humans/jitter.py fix   reels/<video> [shots]    # repairs it, writes blender/steady.json, checks again
    python3 pipeline3d/humans/jitter.py film  film.mp4                 # a finished film (needs OpenCV)

Cloud only (bpy, numpy; `film` needs OpenCV). Every frame of a shot is posed, not rendered: about as long as the runner's `check`.
What the video's own shots.py wants on its command line goes at the end: `check reels/<video> look=1`.
`ready.py` runs the same measure as its check `jitter`, so a video that shakes gets no PASS.

## What counts, and what never does
Not size and not speed, but what nobody can do at 30 pictures a second. Measured in pixels of the 1080 x 1920 picture, only where it is seen:
not outside the picture, and not behind something solid (a thumb behind the slip it holds).
To be quick, the skin and the clothes rest while the bones are measured (3 to 5 times faster with many people). A pose that asks for the
evaluated scene wakes them, and every hundredth frame is posed both ways to be sure. Only what was found is looked at from the lens.

| | what | from | repaired |
|---|---|---|---|
| SHAKE | back and forth, five turns in a row, 9 Hz or faster (hips, back and head: 7 Hz) | 1 px | yes |
| TWITCH | one or two frames away from the path, then back on it | 2.5 px | yes |
| POP | one step more than 3.5 times the three steps on each side | 4 px | people yes (a joint that jumps over 60 px is only shown). A thing that jumps is mostly one that is swapped: look |
| WOBBLE | 4 to 8 Hz, seven turns or more | 3 px | no: a wave of the hand is one |
| RESTLESS | the feet stand still for two seconds, the head never does (over 70 mm/s) | 2 px a frame | no: `act.settle` calms the take |

A tap, a typing finger, a grab in a quarter of a second, a wave, a nod, a step: none of them. Eyes, lids and the jaw are left out.
Proof: `test/jitter_test.py` (planted shakes, small fast movements beside them), `scene` (a small Blender scene) and `real <clips>`: 46 recorded
clips of real people, 13.6 minutes of boxing, drumming, waving, jumping, typing and standing, 1 px = 1 mm. Ten finds, all flaws of the recording:
markers that jump up to 17 cm in one frame, and 1 to 4 mm of noise.

## The repair
Only the limb that shakes, only in the frames that shake (and a short way in and out). The hand stays where it was and as it was turned;
shoulder and elbow are solved to it again. If the hand itself shakes, its path is mended first. TWITCH: the path is carried on from the
frames on both sides. POP: the same step over eight frames. SHAKE: the mean path. Things and the camera: the same on the object that
starts the movement, what hangs on it follows. All other frames stay as they were to the last digit.
A repair that moves the forearm can roll the wrist past the limits of `limits.py`: there the hand gives way, by no more than it must. The other
checks (`check`: limits, clip, grips) still have to run on the repaired frames.

`blender/steady.json` holds those frames. `lkit.run_long` puts them on after the video's own pose function, in every mode and also between
two frames, for the blur (log line `STEADY on`, setting `steady=<id>` for `LKIT_EXPECT`). **Commit the file with the video.**
- After any change to a repaired shot: run `fix` again. A file that no longer fits stops the run (`steady.json is older than the shot`).
- `LKIT_STEADY=0` turns it off (to compare). `fix` always starts from the unrepaired pose.
- A new repair needs a new bake (`bake.py`).
- It treats the picture, not the cause. When the same shake comes back in every video, repair the solver.

## A video on an older kit
`run_long` there doesn't know the file. Copy `jitter.py` into its `pipeline3d/humans/` and put these lines before `run_long(...)` in `shots.py`:
```python
import jitter
pose = jitter.steady(pose, HERE, lambda: lkit.CUR.get('id'))      # and hand this pose to run_long
```

## A long video
Check each shot in the way it is rendered: when the PC loads one shot per process, so must the check (`jitter.py` does). With several shots
loaded together a person can pick another walk or another place, and a repair made there doesn't fit (it stops with `is older than the shot`).

## What it does not see
Hands through things (`clip`, `arms`), cloth that flickers, light, noise and textures that crawl (`film` sees some of it), things built from
particles, and anything under the limits. `film` follows marks in the picture: it needs six neighbours that move together, so one thin
finger can slip through. The check on the scene is the one that counts.
