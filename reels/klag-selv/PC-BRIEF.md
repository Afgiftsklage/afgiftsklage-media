# Reel "Klag selv" ("Kan jeg ikke bare klage selv?"): PC brief (pro look, Blender Cycles on "madsifr")

Self-contained: the PC can't read the project's memory, so every rule it needs is in this file.

## 1. What this is and what's already decided
- A sales Reel for afgiftsklage.dk. Script v2 approved by Mads on 21 Dec 2026 ("Yes both are good. Could you prioritize the sales video?"): it goes FIRST in the PC queue, ahead of Reels 22-27 and both long videos.
- Story (one object, her yellow slip): on a Movia bus the inspector's scanner reads her card, red, 1.000 kr., the slip prints and goes to her hand ("Ingen gyldig rejse": the card reader didn't work). She asks "Kan jeg ikke bare klage selv?" (yes, free, but the first complaint is your best chance), the 253 Ankenævnet decisions light up with the 6 wins, her slip glides along its row past cases like hers, then she uses afgiftsklage.dk on her phone: the free assessment ("Værd at prøve"), the 49 kr. letter, "Kopier brevet". End: phone down, her hand on the slip, looking out of the window.
- Voice: one Isabella take (ElevenLabs), already edited and speech-checked in the cloud (`vo/vo.mp3`, 32.87 s). The phone screens are real captures of the live site build 50c (Movia, reason "kortlæseren virkede ikke", verdict "Værd at prøve", letter with henstand). The company form in the "form" shot is a plain generic form (no name, no logo).
- The scene is built and framed in the cloud: `reels/klag-selv/blender/shots.py`, on the long-video kit (`pipeline3d/longform/lkit.py`), the camera presets (`pipeline3d/blender/cam.py`), the GLB bus with Reel 22's rear bench, pro look (`look=1`), Megascans pavement (`mega=1`), real people (`pipeline3d/humans`: the passenger `pax_f`, the bus inspector `insp_b` in the plain black jacket, no logos) and the shared props (`pipeline3d/props`: the inspector's rugged scanner).
- **The PC job is the PLATE only**: smoke test, checks, the final Cycles render, `make_plate.py`. The captions, cards, end card, music and mix are made in the cloud from the plate afterwards (Remotion + Cutroom), so there is no overlay or sound step on the PC this time.

## 2. Files
Branch `claude/project-thread-ibi4os` of `afgiftsklage/afgiftsklage-media`. Commit: the one named in the hand-over message, or later on this branch. The branch already contains main up to 40f5545 (humans kit 71b6803+ with Mixamo clips, relaxed hands, living eyes).
- `reels/klag-selv/blender/shots.py`: the build, the poses and the camera timeline (7 camera shots, ids below). `blender/tex/` holds every picture as PNG (slip, grid slips, glow, card, phone screens, the two scrolling site pages), drawn once in the cloud by `tools/make_tex.py` (the 253 grid slips: 6 printed variants with a FASTHOLDT or MEDHOLD stamp, real paper: 1 mm, slight curl, rough); Blender never draws text and never imports PIL.
- `reels/klag-selv/remotion/src/timeline.json`: the clock (shots and cues from the voice). Don't edit it.
- `reels/klag-selv/blender/segments.json`: frame span of each shot (render id). `blender/make_plate.py` joins the frames into `reels/klag-selv/remotion/public/plate.mp4`.
- The people library `humans.blend` (16 people, 230,187,230 bytes, sha256 starts `a9115529`), not in git: it must be at `C:\Users\madso\afk-assets\humans\humans.blend` (`pc_check.py` must print `HUMANS OK 16 people`). Somewhere else: set `AFK_HUMANS=<full path>`. Missing or a different size: stop and report.
- Assets: already on the PC in `C:\Users\madso\afk-assets` (Poly Haven + Megascans). Never fetch them again. look.py finds them as `<repo>\..\afk-assets`, so the worktree must sit directly in `C:\Users\madso\` (or set `AFK_ASSETS=C:\Users\madso\afk-assets`).

## 3. Camera shots (32.87 s, 30 fps, 1080x1920, 986 frames)
A new camera shot is a cut, and every cut is a new place or a new time. Inside one shot at most one eased move. No whip in this Reel. `cam.check` in the cloud: `camera check: 7 shots, 0 whip(s), OK`.
| # | render id | frames | time | place | picture | the one move |
|---|---|---|---|---|---|---|
| 1 | scan | 0-128 | 0.00-4.29 | rear bench of the bus, day | the inspector's scanner on her card, red light on "bipper rødt", the slip prints (1.39 s) and flies to her left hand (2.29 s); she reads it | hand-over from over his shoulder to a medium close-up of her reading |
| 2 | form | 129-263 | 4.29-8.79 | her phone (her POV, over the shoulder) | a plain company complaint form; she taps "Beskriv din klage" (4.96 s), the empty box with a blinking cursor | slow push (POV) |
| 3 | grid | 264-392 | 8.79-13.10 | dark space | her yellow slip close up, then the camera pulls back to all 253 decisions as paper slips; the 6 wins light up on "seks" (10.23 s) | pull out = context |
| 4 | site | 393-501 | 13.10-16.73 | her phone | she taps the second tab "afgiftsklage.dk" (14.44 s), the front page, she taps "Tjek min sag gratis" (16.18 s) | slow push (POV) |
| 5 | match | 502-569 | 16.73-19.00 | dark space | her slip glides along its row from the left to the centre; cases like hers glow (17.96 s) | slow push |
| 6 | flow | 570-850 | 19.00-28.36 | her phone | the assessment "Værd at prøve" scrolls (21.0 s), she taps "Skriv mit klagebrev til Movia" (24.59 s), the letter scrolls (25.66 s), she taps "Kopier brevet" (27.34 s), "Kopieret ✓" | slow push (POV) |
| 7 | end | 851-985 | 28.36-32.87 | rear bench | phone lowered, her right hand on the slip on her lap, she looks out of the window (end card from 29.76 s, in the overlay) | slow push |

## 4. Camera rule (Mads 7 + 8 Dec 2026, every Reel)
Each shot holds ONE subject with at most one eased move, otherwise a barely visible drift. No swings round a figure. Phone shots: her POV with a slight natural tilt (20 degrees off the screen, never steep, never dead flat), her own head hidden. The cameras in shots.py already follow this; don't add moves.

## 5. Steps and gates
Use the PC's Blender as `blender -b --python shots.py -- <mode> ...`, run from `reels\klag-selv\blender`. look=1, glbbus=1, glbstop=1 and mega=1 are the defaults in shots.py. Start every long step detached in a hidden window (`Start-Process -WindowStyle Hidden`), so it survives the session, and keep the progress file (6b) going beside it.
1. **Checkout.** New worktree next to the existing repo; never switch the branch of `C:\Users\madso\afgiftsklage-media` and never touch other worktrees: `cd C:\Users\madso\afgiftsklage-media`, `git fetch origin claude/project-thread-ibi4os`, `git worktree add C:\Users\madso\afgiftsklage-media-klag FETCH_HEAD`. Close Wallpaper Engine and Medal while rendering.
2. **Smoke test** (5 stills at final settings). Set Mads's fast settings first, in the same PowerShell that starts Blender (inherited by `Start-Process`), and keep them for steps 2-5: `$env:SEQMB_PNGCOMP='0'; $env:SPEED_LIGHTTREE='0'; $env:SPEED_DENOISE_GPU='1'; $env:SEQMB_SUB='2'; $env:SEQMB_ONCE='form:153,site:490,flow:742'` (Mads's card 16 Dec 2026, `pipeline3d/blender/LOOK.md` "Speed pass"; `SEQMB_ONCE` = the three frames where a tap changes the phone screen inside the shutter, rendered once so no frame mixes two screens). First check the people library (`pc_check.py` prints `HUMANS OK 16 people`); then: `blender -b --python shots.py -- still 100 256 scan@1.4 form@6.0 grid@12.5 flow@24.0 end@29.0`. Open `log_still.json`: `look.device` OPTIX (or CUDA), `look.speed` shows `use_light_tree: False` and `denoising_use_gpu: True` (else the env vars didn't reach Blender: stop and report), no `look.missing`, no `EXC`, `look.mega` shows `['pave:megascans\pave@3.2m']`. Search the console for `Error in bpy.app.handlers`. Any of these: stop and report. Report seconds per still and GPU memory in use (`nvidia-smi`). Look at the stills: the scanner aimed at her card with the slip coming, the form with the cursor box readable, the grid with six lit slips and her yellow slip in the middle, the site's yellow button "Skriv mit klagebrev til Movia" readable, her hand on the slip at the end. Copy them to `OneDrive\Afgiftsklage\Video\reel-klag-selv-pro\tests\`.
3. **Dry-run checks** (no rendering): `-- check 10 1 all` must print `LIMITS 0 frames over; HANDCHECK 0 frames with hits` (hand vs card, slip, phone and scanner; joints in human range). The cloud runs it before hand-over (see the hand-over message for its result). The PC repeats it with living fingers on (no `AFK_ALIVE`), because that is what renders. Anything new: stop and report.
4. **Estimate** from step 2. seqmb renders each frame as 2 or more sub-renders and splits the 256 samples over them; fast moves (the slip flying at 2.0-2.4 s, the finger taps, the grid pull-back at 9-11 s, the scrolls) get more. Cloud guess: about 9 hours (6-14 h); the grid shots have no people in frame and are fast. To see the sub-render plan without rendering: `$env:SEQMB_PLAN='1'`, run step 5's command, read `subs` in `progress.json`, then `Remove-Item Env:SEQMB_PLAN` and rename that `progress.json` to `progress-plan.json` before the real run. Report the estimate before starting.
5. **Final render:** with the fast settings from step 2 still set, `blender -b --python shots.py -- seqmb 100 256 all`. After the first shot open `progress.json`: `look.speed` must show `use_light_tree: False` and `denoising_use_gpu: True` and `seqmb` must start with 2; if not, stop and report. It writes `out\<render id>\<frame>.jpg`, skips frames already on disk (a stopped run resumes when started again) and keeps `progress.json`. The log must show OPTIX and no missing assets. Pause only between shots where you can (`-- spans` prints each shot's frames); stopping a running render needs Mads's own yes.
6. **Plate:** `python make_plate.py` (set `FFMPEG`/`FFPROBE` to `C:\Users\madso\tools\ffmpeg\bin\...` if not on PATH). It must print `plate frames 986 expected 986`. Copy `remotion\public\plate.mp4` to `OneDrive\Afgiftsklage\Video\reel-klag-selv-pro\plate-v1.mp4` (never overwrite an earlier version).
7. **Frame check on the raw frames** (6c) and fix what it finds.
8. **Report and stop:** commit nothing to git from the PC unless a fix was needed (then commit on the worktree with author `Claude <noreply@anthropic.com>`, never Mads's name, and say so). Copy the source folder (without `out\` frames) to `OneDrive\Afgiftsklage\Backup\reel-klag-selv-src\`. Report: plate path, frames, render time, seconds per frame, the 6c result. Write the last progress update ("Edit + sound" with note "plate done, overlay and sound in the cloud") and stop. Don't start the next job; the queue thread decides.

## 6b. Progress file for Mads's queue progress bar (required)
While any job of this Reel runs, run a small separate PowerShell loop beside it that never touches the render. Every ~2 minutes it writes `C:\Users\madso\OneDrive\Afgiftsklage\Video\render-status\current.json` (UTF-8, create the folder if missing, write to a temp file then rename):
```json
{"job":"Reel Klag selv","stage":"Rendering shots","frames_done":0,"frames_total":986,"shots_done":0,"shots_total":7,"started":"2026-12-21T19:00:00+01:00","updated":"2026-12-21T19:02:00+01:00","eta":null,"note":"one short line"}
```
- `stage` is one of: Building shots | Look test | Rendering shots | Edit + sound | Done | Waiting for Mads's check.
- `frames_done`: count the .jpg files under `reels\klag-selv\blender\out\*\` (not `_sub`) against 986. `shots_done`: shots whose folder has all its frames (`segments.json`).
- `started`/`updated`/`eta` in ISO 8601 with +01:00; `eta` from the measured seconds per frame, null before the first frames.

## 6c. Frame-to-frame comparison pass (required before "checked")
Run `python ..\..\..\pipeline3d\longform\framediff.py out` (Blender's bundled python works). It flags BROKEN, JUMP, FREEZE and BLACK frames, skips cuts, and writes strips. Look at every flagged strip (save them to `Video\reel-klag-selv-pro\framecheck\`), fix the cause, re-render only those frames (rename them out of `out\` into a new folder, never delete, and rerun step 5), repeat until clean. Planned events, not errors: the red scanner light at 0.93 s, the slip printing at 1.39 s and flying to her hand at 2.29-2.6 s, every phone screen change on a tap (5.1, 14.6, 16.3, 24.7, 27.5 s), the blinking cursor in the form and site shots (0.53 s on, 0.53 s off), the page scrolls at 21.0 and 25.7 s, the six wins lighting up at 10.2-10.8 s, her slip gliding at 16.9-17.9 s and the glows popping in at 18.0 s. Also look for: the camera inside an object, a finger through the phone, the phone's screen turning away, things that vanish and come back.

## 7. Rules (always)
- Animated only, never AI-generated video or images. No AI label.
- Never post, upload or book anything. Mads approves the full cut first; a cloud thread books it.
- Never type passwords, create accounts, sign in anywhere, install anything or spend money. Don't touch API keys.
- Never delete files (rename them instead). Never import PIL in anything Blender runs.
- One PC job at a time. On a failure or an unclear state: stop and report, don't improvise around it.
- Facts on screen stay as approved: Movia, bus, 1.000 kr., "Ingen gyldig rejse", 6 of 253 Ankenævnet decisions (Aug 2025-Oct 2026), the site's real screens (free assessment, 49 kr. letter). No company logos, uniforms with logos or real documents; no names.

## 8. Checked against the PC brief checklist (`pc-queue/BRIEF-CHECKLIST.md`)
| checklist line | where it is in this job |
|---|---|
| Real people + real machines | section 1 and 2 (humans.blend path + check), step 2 |
| Cycles pro look, OPTIX, no `look.missing`, assets in `afk-assets` | step 2 gate; look=1 default |
| Megascans pavement | mega=1 default; step 2 gate |
| Camera presets, same place = one eased move, cut only for place/time | section 3 and 4; `cam.check` 7 shots, 0 whips, OK |
| Living eyes + standing weight | kit defaults; `face.life` aims her eyes at the inspector, then at the slip; never turn off on the PC |
| Hands vs what they hold | step 3 `-- check` (card, slip, phone, scanner) |
| Screens face the camera with a slight natural tilt, readable | POV 20 degrees off the screen normal, roll 0.75 (Mads 10 Dec) |
| End card, captions, music, mix, speech check | in the cloud after the plate (section 1) |
| Numbered hard-linked sequence at `-framerate 30`, N/N | step 6, 986/986 |
| Resumable, detached hidden windows, progress file | step 5, section 5 intro, section 6b |
| PC rules (never delete, no PIL, install nothing, worktree, one job, stopping needs Mads's yes, versioned outputs) | step 1, step 5, step 6, section 7 |
