# PC brief: kit timing test (20-30 minutes of GPU, stills only)

Written 22 Dec 2026 by the Blender process thread. For the Remote Control session on the PC "madsifr".

## Why
On 22 Dec the shared kit changed (media main, PRs 67 and 69): the bus cabin is lit by two ceiling strips with glass
that lets light through, people's eyes and clothes have new materials, and a figure can carry its own face light.
All of it was tested in the cloud on the CPU. Seconds per frame and video memory on the RTX 3060 Ti are unknown.
The nine waiting videos will render with this kit, so we measure it once before they start.

## Rules (the PC cannot read project memory, so they are here)
- Run this only in the gap the render queue thread gave for it. Never stop, pause or slow a render that is running.
  If Blender is already running a job, or a game is open, do nothing and report that.
- One job at a time. No Blender window: `-b` only.
- Never delete anything. Never push to GitHub. Never post or upload anywhere.
- If a step fails twice, stop and report the error text. Do not improvise a different test.
- Total budget 40 minutes. If the six runs are not done by then, report what is done and stop.

## Steps
1. Make a separate worktree of media main at the commit named in the hand-over message (it contains
   `pipeline3d/blender/test/cabin_timing.py`):
   `git -C C:\Users\madso\afgiftsklage-media fetch origin main`
   `git -C C:\Users\madso\afgiftsklage-media worktree add --detach C:\Users\madso\afgiftsklage-media-kittest <commit>`
   (If that folder already exists: `git -C C:\Users\madso\afgiftsklage-media-kittest fetch origin main` and
   `git -C C:\Users\madso\afgiftsklage-media-kittest checkout --detach <commit>`.)
2. Use the same environment as the Reel renders: the same Blender 5.3 exe, the same `AFK_ASSETS` and `AFK_HUMANS`
   (the humans library, sha a9115529...), and the fast settings `SPEED_LIGHTTREE=0` and `SPEED_DENOISE_GPU=1`.
3. From `C:\Users\madso\afgiftsklage-media-kittest`, run these six, one after the other. While each runs, sample
   the video memory twice a second into a file, for example in a second PowerShell:
   `nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -lms 500 > vram_<name>.txt` (stop it when the
   run ends). Note the wall-clock seconds of each whole run as well.
   - A `blender -b --python pipeline3d\blender\test\cabin_timing.py -- still 100 256 1.0 cabin=0 fl=0`
   - B `blender -b --python pipeline3d\blender\test\cabin_timing.py -- still 100 256 1.0 cabin=1 fl=0`
   - C `blender -b --python pipeline3d\blender\test\cabin_timing.py -- still 100 256 1.0 cabin=1 fl=1`
   - D `blender -b --python pipeline3d\blender\test\cabin_timing.py -- still 100 256 1.0 cabin=1 fl=0 rep=2`
   - E `blender -b --python pipeline3d\blender\test\cabin_timing.py -- still 100 256 1.0 cabin=1 fl=0 seats=1`
   - F `blender -b --python pipeline3d\blender\test\cabin_timing.py -- still 100 256 1.0 cabin=1 fl=0 seats=2`
   (E and F need a commit that has `pipeline3d\blender\cabin.py`. If the hand-over commit is older, skip them and say so.)
   Each prints one line starting `CABIN_TIMING` and writes
   `pipeline3d\blender\test\cabin_<cabin>_<fl>[_seats1|_seats2][_rep2]\frames\st_1.0.jpg` and `log_still.json` beside `frames`.
   A run that exits with code 1 failed: report its last 30 lines.
4. Gates, per run, from `log_still.json`: `look.device` must be `OPTIX` (not CPU); there must be no `EXC` key; no
   `look.missing` entries. If a gate fails, say which.
5. Report a small table: run, `stills["1.0"]` seconds (the render itself), whole-run seconds, peak video memory in
   MB, `checks.eye_ratio`, `checks.eye_ok`. Add the Blender version line and the driver version from `nvidia-smi`.
6. Copy the folders (stills and logs) and the vram files to
   `C:\Users\madso\OneDrive\Afgiftsklage\Video\kit-timing-2026-12-22\`. Leave the worktree in place.

## What the numbers are for (no action needed on the PC)
- B against A: the cost of the new cabin light. D against B: how much two identical runs differ.
- C against B: the cost of one face light with light linking.
- E against B: the cost of the modelled seats, fabric and worn surfaces. F against E: the cost of corner dirt and
  rounded edges in the shaders.
- Peak video memory under about 7,000 MB leaves room on the 8 GB card.
