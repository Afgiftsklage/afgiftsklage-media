# Reel "Kortet i skuffen" (old anonymous Rejsekort): PC brief (pro look, Blender Cycles on "madsifr")

Self-contained: the PC can't read the project's memory, so every rule it needs is in this file.

## 1. What this is and what's already decided
- A service Reel: money left on old anonymous Rejsekort. Script v1 approved by Mads on 22 Dec 2026 ("Yeah that's good, to all of it"). It has NO priority: it takes its normal place in the PC queue, never ahead of the sales Reel "Klag selv" or anything Mads has put first.
- Story (one object, a plain blue travel card): a messy kitchen drawer slides open, the camera goes in on the blue card, the card floats up and turns so the map of Denmark on its back shows, and it ends beside a wall calendar (December 2026). A field of thousands of the same card (the 128 million kr., the counter is drawn later). The calendar flips to June 2027 and a red ring draws itself round the 29th. A stream of cards flies in through a bus door and the door closes. The card falls in a kitchen bin and the lid shuts. A phone on the worktop with the card leaning on its bottom edge: a plain form fills in, "Ansøgning sendt". The map on the card at large size: five lamps light up in Aalborg, Aarhus, Odense (2) and København. The drawer slides shut with the card in it.
- No people in this Reel. The card moves by itself (decided in the cloud: a hand could not turn it without hiding the map).
- Voice: one Isabella take (ElevenLabs), already edited and speech-checked in the cloud (`vo/vo.mp3`, 34.63 s with the end hold).
- The card is a plain blue card of our own design: no logo, no company name, not a copy of a real card. The phone form is generic. The bus has no company name.
- **The PC job is the PLATE only**: smoke test, checks, the final Cycles render, `make_plate.py`. The counter, cards, captions, end card, music and mix are made in the cloud from the plate afterwards.

## 2. Files
Branch `claude/project-thread-r6ncmd` of `afgiftsklage/afgiftsklage-media`. Commit: the one named in the hand-over message, or later on this branch.
- `reels/gammelt-rejsekort/blender/shots.py`: the build, the poses and the camera timeline (8 camera shots, ids below). `blender/tex/` holds every picture as PNG (card, calendar pages, phone screens, drawer print), drawn once in the cloud by `tools/make_tex.py`; `blender/dk_map.json` is the outline of Denmark (Natural Earth, public domain). Blender never draws text and never imports PIL.
- `reels/gammelt-rejsekort/remotion/src/timeline.json`: the clock (shots and cues from the voice). Don't edit it.
- `reels/gammelt-rejsekort/blender/segments.json`: frame span of each shot. `blender/make_plate.py` joins the frames into `reels/gammelt-rejsekort/remotion/public/plate.mp4`.
- **New assets (about 50 MB, CC0, Poly Haven, no account):** kitchen textures and drawer things, in `C:\Users\madso\afk-assets\skuffe\`. Fetched once in step 1 with `tools\fetch_props.py`. Everything else (Poly Haven street, bus, Megascans) is already in `C:\Users\madso\afk-assets`; never fetch that again. look.py finds the folder as `<repo>\..\afk-assets`, so the worktree must sit directly in `C:\Users\madso\` (or set `AFK_ASSETS=C:\Users\madso\afk-assets`).
- `humans.blend` is not used here.

## 3. Camera shots (34.63 s, 30 fps, 1080x1920, 1,039 frames)
Every cut is a new place or a new time. One eased move per shot, no whip. The exception is on purpose: in shot 1 the camera follows the card without a cut (in on it, up with it, up again to the calendar), so `camcheck` prints `1 FAIL: more than one move in one shot` for `drawer`. Leave it.
| # | render id | frames | time | place | picture |
|---|---|---|---|---|---|
| 1 | drawer | 0-340 | 0.00-11.36 | kitchen drawer, day | drawer slides open (0-1.10 s), in on the card, the card lifts (4.72 s) and turns (5.34-6.32 s) to show the map, then goes up beside the wall calendar (8.67 s) |
| 2 | field | 341-456 | 11.36-15.23 | dark space | from one card out to thousands of them |
| 3 | cal | 457-572 | 15.23-19.09 | kitchen wall | pages flip from December 2026 to June 2027 (15.61-16.55 s), red ring round Tuesday 29 June (16.58 s) |
| 4 | bus | 573-645 | 19.09-21.53 | bus stop, day | cards stream in through the bus door, the door closes (20.97 s) |
| 5 | bin | 646-731 | 21.53-24.39 | kitchen bin | the card falls in (21.74-22.55 s), the lid shuts (23.04-23.89 s) |
| 6 | phone | 732-802 | 24.39-26.76 | worktop | the phone form fills in (24.66, 24.96, 25.28 s), "Ansøgning sendt" (25.84 s) |
| 7 | map | 803-882 | 26.76-29.43 | the card's back at 10x | the map rises, five lamps and place names (27.70 s on) |
| 8 | end | 883-1038 | 29.43-34.63 | kitchen drawer | the card lies in the drawer, the drawer slides shut (31.06-32.12 s), calm hold for the end card. Ending B (the card lies out on the worktop and the drawer shuts without it) waits for Mads: only with `$env:AFK_ENDOUT='1'`, and only if the hand-over message says so |

## 4. Steps and gates
Use the PC's Blender as `blender -b --python shots.py -- <mode> ...`, run from `reels\gammelt-rejsekort\blender`. look=1, glbbus=1, glbstop=1 and mega=1 are the defaults in shots.py. Start every long step detached in a hidden window (`Start-Process -WindowStyle Hidden`), and keep the progress file (5) going beside it.
1. **Checkout and assets.** New worktree next to the existing repo; never switch the branch of `C:\Users\madso\afgiftsklage-media` and never touch other worktrees: `cd C:\Users\madso\afgiftsklage-media`, `git fetch origin claude/project-thread-r6ncmd`, `git worktree add C:\Users\madso\afgiftsklage-media-skuffe FETCH_HEAD`. Then, from the new worktree: `python -I reels\gammelt-rejsekort\tools\fetch_props.py C:\Users\madso\afk-assets`. It must print `ALL ... FILES OK`. If it prints MISSING or can't reach polyhaven.com: stop and report.
2. **Smoke test** (10 stills at final settings). Set the fast settings first, in the same PowerShell that starts Blender (inherited by `Start-Process`), and keep them for steps 2-5: `$env:SEQMB_PNGCOMP='0'; $env:SPEED_LIGHTTREE='0'; $env:SPEED_DENOISE_GPU='1'; $env:SEQMB_SUB='2'; $env:SEQMB_ONCE='phone:775'` (`SEQMB_ONCE` = the one frame where the phone screen changes inside the shutter). Then: `blender -b --python shots.py -- still 100 256 drawer@0.0 drawer@2.7 drawer@7.6 field@14.0 cal@18.0 bus@20.2 bin@22.9 phone@26.3 map@29.0 end@33.5`. Open `log_still.json`: `look.device` OPTIX (or CUDA), `look.speed` shows `use_light_tree: False` and `denoising_use_gpu: True`, no `look.missing`, no `EXC`, `look.mega` shows the Megascans pave. Search the console for `Error in bpy.app.handlers`. Any of these: stop and report. Report seconds per still and GPU memory in use (`nvidia-smi`). Look at the stills against the table in section 3: the drawer full of real things with the blue card among them (a pink or missing prop = an asset is missing), the white map of Denmark on the card's back and not mirrored, "Juni 2027" with the ring on Tuesday 29, the four place names readable. `drawer@0.0` is the cover frame: the first thing you see must be the blue card. Copy them to `OneDrive\Afgiftsklage\Video\reel-gammelt-rejsekort-pro\tests\`.
3. **Dry-run check** (no rendering): `-- check 10 1 all` must print `CHECK 0 distinct errors` and `BUSDOOR 0 cards through the bus side`. Anything else: stop and report.
4. **Estimate** from step 2. seqmb renders each frame as 2 or more sub-renders and splits the 256 samples over them; fast moves (the card lifting and turning, the page flips, the stream of cards, the falling card) get more. No people means no grip fitting, so it should be quicker per frame than Reel 21; the cloud plan gives about 3.4 sub-renders per frame in shots 1 and 2 (max 14); guess 8 hours (5-13 h). To see the plan without rendering: `$env:SEQMB_PLAN='1'`, run step 5's command, read `subs` in `progress.json`, then `Remove-Item Env:SEQMB_PLAN` and rename that `progress.json` to `progress-plan.json` before the real run. If any frame gets more than 16 subs, list which ones. Report the estimate before starting.
5. **Final render:** with the settings from step 2 still set, `blender -b --python shots.py -- seqmb 100 256 all`. After the first shot open `progress.json`: `look.speed` must show the fast settings and `seqmb` must start with 2; if not, stop and report. It writes `out\<render id>\<frame>.jpg`, skips frames already on disk (a stopped run resumes when started again) and keeps `progress.json`. Pause only between shots where you can; stopping a running render needs Mads's own yes.
6. **Plate:** `python make_plate.py` (set `FFMPEG`/`FFPROBE` to `C:\Users\madso\tools\ffmpeg\bin\...` if not on PATH). It must print `plate frames 1039 expected 1039`. Copy `remotion\public\plate.mp4` to `OneDrive\Afgiftsklage\Video\reel-gammelt-rejsekort-pro\plate-v1.mp4` (never overwrite an earlier version).
7. **Frame check on the raw frames** (6) and fix what it finds.
8. **Report and stop:** commit nothing to git from the PC unless a fix was needed (then commit on the worktree with author `Claude <noreply@anthropic.com>`, never Mads's name, and say so). Copy the source folder (without `out\` frames) to `OneDrive\Afgiftsklage\Backup\reel-gammelt-rejsekort-src\`. Report: plate path, frames, render time, seconds per frame, the result of section 6. Write the last progress update ("Edit + sound" with note "plate done, overlay and sound in the cloud") and stop. Don't start the next job; the queue thread decides. The queue thread stages the plate to `/mnt/project-files/social/gamle-rejsekort-2026-12/pc/` and tells the Reel's thread.

## 5. Progress file for Mads's queue progress bar (required)
While any job of this Reel runs, run a small separate PowerShell loop beside it that never touches the render. Every ~2 minutes it writes `C:\Users\madso\OneDrive\Afgiftsklage\Video\render-status\current.json` (UTF-8, create the folder if missing, write to a temp file then rename):
```json
{"job":"Reel Kortet i skuffen","stage":"Rendering shots","frames_done":0,"frames_total":1039,"shots_done":0,"shots_total":8,"started":"2026-12-23T19:00:00+01:00","updated":"2026-12-23T19:02:00+01:00","eta":null,"note":"one short line"}
```
- `stage` is one of: Building shots | Look test | Rendering shots | Edit + sound | Done | Waiting for Mads's check.
- `frames_done`: count the .jpg files under `reels\gammelt-rejsekort\blender\out\*\` (not `_sub`) against 1039. `shots_done`: shots whose folder has all its frames (`segments.json`).
- `started`/`updated`/`eta` in ISO 8601 with +01:00; `eta` from the measured seconds per frame, null before the first frames.

## 6. Frame-to-frame comparison pass (required before "checked")
Run `python ..\..\..\pipeline3d\longform\framediff.py out` (Blender's bundled python works). It flags BROKEN, JUMP, FREEZE and BLACK frames, skips cuts, and writes strips. Look at every flagged strip (save them to `Video\reel-gammelt-rejsekort-pro\framecheck\`), fix the cause, re-render only those frames (rename them out of `out\` into a new folder, never delete, and rerun step 5), repeat until clean. Planned events, not errors: the drawer opening at 0-1.1 s, the card lifting at 4.7 s and turning at 5.3-6.3 s, the page flips at 15.6-16.6 s, the red ring at 16.6-17.0 s, the stream of cards at 19.1-20.9 s, the card falling at 21.7-22.6 s, the lid at 23.0-23.9 s, the phone screen changes at 24.7, 25.0, 25.3 and 25.8 s, the lamps and names popping in at 27.7-28.7 s, the drawer closing at 31.1-32.1 s. Also look for: the card passing through the drawer front or the calendar, the camera inside an object, things that vanish and come back.

## 7. Rules (always)
- Animated only, never AI-generated video or images. No AI label.
- Never post, upload or book anything. Mads approves the full cut first; a cloud thread books it.
- Never type passwords, create accounts, sign in anywhere, install anything or spend money. Don't touch API keys. The only download allowed is step 1's `fetch_props.py`.
- Never delete files (rename them instead). Never import PIL in anything Blender runs.
- One PC job at a time. On a failure or an unclear state: stop and report, don't improvise around it.
- Facts on screen stay as approved: 29 June 2027, five places (København H, Aarhus H, Odense St., Odense Banegårdscenter, Aalborg Busterminal), 128,4 mio. kr. on 16 Nov 2026 (added in the overlay). No company logos, no copy of a real card or a real form, no names.
