# PC brief: timing test of the opt-in vehicles and places (about 30-45 minutes of GPU, stills only)

Written 23 Dec 2026 by the thread that built them ("Improve the train in Reel 21"). For the Remote Control session on
the PC "madsifr".

## Why
Media main has five new opt-in parts since 23 Dec (PR 80): the bus outside (`busx=1`), the metro train and carriage
(`metrox=1`), the open-air platform (`haltx`), the metro hall (`stationx=1`), the street and bus stop (`streetx=1`),
and the regional train (`train.py`). All are off by default and no video uses them yet, except Reel 21's train. Their
render cost was measured only on a cloud CPU (from about level to about +60 %). Before a video switches one on we need
the real seconds per frame and the video memory on the RTX 3060 Ti. One still also proves that the street's
"really lit fronts" mode (`sx_matte=0`, Cycles shadow linking) renders on OptiX at all.

## Rules (the PC cannot read project memory, so they are here)
- Run this only in the gap the render queue thread gave for it. Never stop, pause or slow a render that is running.
  If Blender is already running a job, or a game is open, do nothing and report that.
- One job at a time. No Blender window: `-b` only.
- Never delete anything. Never push to GitHub. Never post or upload anywhere. No installs, no downloads.
- If the script fails to start twice, stop and report the error text. Do not improvise a different test.
- The script stops starting new jobs after 60 minutes by itself (`minutes=60`); a job that is running finishes.

## Steps
1. Make a separate worktree of media main at the commit named in the hand-over message (it contains
   `pipeline3d/blender/test/kit_vehicles_timing.py`):
   `git -C C:\Users\madso\afgiftsklage-media fetch origin main`
   `git -C C:\Users\madso\afgiftsklage-media worktree add --detach C:\Users\madso\afgiftsklage-media-kittest <commit>`
   (If that folder already exists: `git -C C:\Users\madso\afgiftsklage-media-kittest fetch origin main` and
   `git -C C:\Users\madso\afgiftsklage-media-kittest checkout --detach <commit>`.)
2. Use the same environment as the Reel renders: the same Blender 5.3 exe, the same `AFK_ASSETS` and `AFK_HUMANS`,
   and the fast settings `SPEED_LIGHTTREE=0` and `SPEED_DENOISE_GPU=1`.
3. First a trial that only shows that every job starts (about 5 minutes, small pictures, not a timing):
   `blender -b --python pipeline3d\blender\test\kit_vehicles_timing.py -- C:\Users\madso\kit-vehicles-timing\quick quick`
   It prints one `KITTIME` line per job and ends with `KITTIME done 17 of 17 jobs`. If a job has `"exit": 1`, report
   the last 30 lines of its log (named in the line) and go on to step 4 anyway: the other jobs are still worth timing.
4. The timing itself, from `C:\Users\madso\afgiftsklage-media-kittest`:
   `blender -b --python pipeline3d\blender\test\kit_vehicles_timing.py -- C:\Users\madso\kit-vehicles-timing\full`
   It runs 17 jobs one after the other (1080x1920, 256 samples, two views each), each switch off and then on, samples
   the video memory with `nvidia-smi` while each runs, and writes `summary.md`, `summary.json`, one log per job and
   the stills into that folder.
5. Gates: in `summary.md` the device column must say `OPTIX` wherever it is filled (never `CPU`); no `FAILED` line.
   If a gate fails, say which job.
6. Report `summary.md` as it is, plus the Blender version line and the driver version from `nvidia-smi`.
7. Copy the whole `C:\Users\madso\kit-vehicles-timing\` folder to
   `C:\Users\madso\OneDrive\Afgiftsklage\Video\kit-vehicles-timing-2026-12-23\`. Leave the worktree in place.

## What the numbers are for (no action needed on the PC)
- Each pair is the same scene and camera with one switch off and on: the change column is the cost of that part.
- `street-night-really-lit-fronts` has no "off" partner: compare it with `street-night` "on". If it fails or renders
  black fronts, shadow linking does not work on OptiX and `sx_matte=0` must not be used on the PC.
- The first view of each job also carries the one-time loading of the scene onto the card, so the second view is the
  steadier number.
- Peak video memory under about 7,000 MB leaves room on the 8 GB card.
- A look at the "on" stills also tells us whether anything renders differently on the GPU than in the cloud
  (black glass, missing parts, noise in the city fronts).
