# May this video go to the PC? (`ready.py`)

    python3 pipeline3d/ready.py reels/26-boernebillet                 # checks the last commit: 30 to 45 minutes for a Reel on 4 busy cores
    python3 pipeline3d/ready.py --verify reels/26-boernebillet <sha>  # is there a PASS for exactly this commit?

PASS = every check ran and found nothing, or each find is accepted with a reason. It is written to `READY.json` in the video's
folder with the commit's hash. A new commit makes it void; only `READY.json` itself may be committed on top.
`FAIL` lines say check, shot, frame, fault. `NOT CHECKED` blocks a PASS just like a FAIL. Exit code 0 / 1 / 2 (could not run).
A run that was stopped goes on where it was (start it again on the same commit). Run it in the background.
`warning` lines block nothing: small measures that sound videos have too (`MILD` at the top of `ready.py` has the limits and why).
What it checks: the list `CHECKS` at the top of `ready.py`, and every row of `KIT-FAULTS.md`.

## Once on a fresh cloud machine
`bash pipeline3d/setup-cloud.sh`, `python3 pipeline3d/blender/fetch_assets.py`, and `humans.blend` in `afk-assets/humans/` (not in git:
`humans/HUMANS.md`). `export AFK_ASSETS=<that afk-assets folder>`. A file that is missing there is a `files` FAIL. A clone that was cut
short (`--depth`) needs `git fetch --unshallow origin main`.

## A new video
1. `blender/shots.py` on the shared runner (RUNNER.md), started from today's main, ending in `run_long(build, pose, RENDERS, HERE)`.
2. `lkit.FIGURES = HUMS` (the list `human.build()` results go into), or no eye and lens check runs.
3. The camera timeline is called `CAMS` and made of `cam.seg`. A cut you write yourself: `if t >= cam.snap(cue)`.
4. People: `human.CUFFS = True`, `human.tuck_layers(P, waist=0.10, waist_pull=0.012)`, `human.fill_neck(P)` after `human.build()`.
5. `PC-BRIEF.md` in the video's folder. When a line is missing, the FAIL says which.
6. Commit, run `ready.py`, repair, commit, run again. `--ids hook,board` checks a part (never a PASS).
7. After PASS: send the queue the commit named in `READY.json` (that one is rendered, not one on top) and its `LKIT_EXPECT` line. Collect later wishes; don't send a commit for each.

## When a find is no fault: `ready.json` in the video's folder, always with a reason in words
```json
{"accept": {"clip hook you.body>seat*": "his coat touches the seat back, seen in the still at 2.4 s"},
 "waive":  {"clothes": "nobody walks in this Reel and no shoe is in the picture"},
 "looked": {"KF-19": "driver looked at from outside in stop at 3.1 s, seen once"},
 "env": {}, "files": ["blender/props/bus.glb"], "brief": "PC-BRIEF-pro.md"}
```
Commit `ready.json` and `READY.json` together after the PASS: neither makes it void. `accept` takes the text ready.py prints under a FAIL (`*` only at the end part). `waive` is for a check that could not run
(never for `pose`, `files`, `blur`, `edges` or `brief`: repair what stops those). `looked`
is for a kit fault that nothing measures. `files` are fetched, not committed. All of it is copied into `READY.json`.

## When it says `jitter`
Something shakes, twitches or pops. `python3 pipeline3d/humans/jitter.py fix reels/<video> <shot>` repairs it and leaves the rest of the movement
alone; commit `blender/steady.json` (humans/JITTER.md). A thing that is swapped on purpose goes under `accept`.

## What it does not see
Taste, pace, story, light, faces that look wrong, words, captions, sound, and the PC's own graphics card. Stills at 25 % can hide a small
fault. The preview for Mads and the sentinel frames on the PC are still needed. Videos already in the queue keep their own commits and
rules; an older kit gets NOT CHECKED where its runner lacks a check.
