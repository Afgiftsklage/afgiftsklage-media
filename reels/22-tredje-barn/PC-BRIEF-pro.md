# Reel 22 "Det tredje barn": PC brief (pro look, Blender Cycles on "madsifr")

Self-contained: the PC can't read the project's memory, so every rule it needs is in this file.

## 1. What this is and what's already decided
- Gap Reel 22. Movia bus 14, 500 kr. child-rate fine to the adult, Ankenævnet decision 25-0152 (upheld 29 Oct 2025). A mother takes her daughter and two friends (all under 12) on the bus, checks in "1 voksen", thinks three children ride free. The rule is one adult = at most two free children; the third needs a ticket.
- Mads, 10 Dec 2026: every video cut made before the recent method changes waits for its Blender pro-look rebuild in the PC queue; the old cloud cut 1 is never booked. Script v1 (approved by Mads 3 Dec) and Isabella's one voice take stay exactly as they are; only the picture is rebuilt, with today's method.
- The scene is built and framed in the cloud: `reels/22-tredje-barn/blender/shots.py`, on the long-video kit (`pipeline3d/longform/lkit.py`) with Mads's own hand (`hand.py` v2.1), the camera presets (`pipeline3d/blender/cam.py`, PR 19 on main), our GLB bus with its real cabin and our GLB stop, pro look (`look=1`) and Megascans pavement (`mega=1`). The PC job is: smoke test, checks, the final Cycles render, the plate, the Remotion overlay, the sound, and the checks on the finished file.
- Runs only when the PC queue thread hands over the turn. Queue order: Reels 20 and 21 first; Reel 22 starts after Reel 21 has passed Mads's check (one Reel at a time). Weekdays only.

## 2. Files
Branch `claude/project-thread-b5ooyp` of `afgiftsklage/afgiftsklage-media`. Commit: bc8332a or later on this branch (the hand-over message names the newest).
- `reels/22-tredje-barn/blender/shots.py`: the build, the poses and the camera timeline (CAMS, 8 camera shots). `blender/tex/` holds the slip, letter, card, reader screens (`reader.idle/one/plus`), line sign "14", stamp FASTHOLDT and the counter's tags as PNGs (drawn once by `remotion/bake.mjs`; Blender never draws text).
- `reels/22-tredje-barn/blender/segments.json`: frame span of each camera shot (render id). `blender/make_plate.py` joins the frames into `remotion/public/plate.mp4`.
- `reels/22-tredje-barn/remotion/`: composition `Reel22Plate` = the plate + captions, chips, rewind, tag "Ægte sag fra Ankenævnet", corner tag "Afgiftsklage · historie 22", end card, grade. The counter's tags are 3D in the plate, so the overlay draws none.
- `reels/22-tredje-barn/sound/mix.flac`: the finished mix made in the cloud on the same timeline: Isabella in front, the ElevenLabs effects (bus, doors, chime, stamp) and a calm code-made music bed ducked under the voice. check-mix passed (median 21.7 dB, lowest 12.0). Use it as is; the effect files are not on the PC.
- `pipeline3d/longform/` and `pipeline3d/blender/metro.py`, `rail.py` are on this branch too (lkit came from the Reel 19 branch).
- Real-world look: the reader screen is a dim display (emission 1.0) behind a clear cover glass, never a glowing panel; the bus windows and the stop's shelter are real glass (look.py). Don't brighten them.
- Assets: already on the PC in `C:\Users\madso\afk-assets` (Poly Haven + Megascans). Never fetch them again. look.py finds them as `<repo>\..\afk-assets`, so the worktree must sit directly in `C:\Users\madso\` (or set `AFK_ASSETS=C:\Users\madso\afk-assets`).

## 3. Camera shots (times from the voice take; 39.27 s, 30 fps, 1080x1920, 1,178 frames)
The camera timeline is separate from the narration. A new camera shot is a cut, and every cut is a new place or a new time. Inside one shot there is at most one eased move. `cam.check` in the cloud: `camera check: 8 shots, 1 whip(s), OK`.
| # | render id | time | place | picture (one subject) | the one move |
|---|---|---|---|---|---|
| 1 | bench1 | 0.00-3.53 | rear bench, day | the hook: the four on the rear bench, a tag over each head (✓ 1 voksen, ✓ gratis, ✓ gratis, ✗ ingen billet); the slip falls onto her lap in frame one; the red tag pulses on "barn" | the whip at 3.40 s (the rewind; the only whip in the Reel), cut on the smear |
| 2 | stop1 | 3.53-7.09 | the stop, day (earlier) | the four wait; bus 14 pulls in; the doors open; she steps on, the children queue at the door | eased hand-over from the wide to the door (comes in from soft focus after the whip) |
| 3 | reader | 7.09-9.79 | the reader by the front door | her card goes to the reader on "Rejsekort"; the screen says "1 voksen" on "Én voksen"; the children step on after her | slow push down to the screen, ending on it at a small natural angle (~12° to the side, ~10° above; held from 8.92 s): "✓ 1 voksen" sharp and readable |
| 4 | bench2 | 9.79-12.97 | rear bench (a few seconds later) | they land on the seats; "1 voksen" over her, then three white "gratis" tags ("tænker du") | slow push in |
| 5 | stop2 | 12.97-15.81 | the same stop, outside | the inspector walks up and steps in at the front door; the doors close | pan from him to the door |
| 6 | bench3 | 15.81-26.03 | rear bench | the check: her tag pulses, the first two turn green, the third turns red on "Ikke tre"; the scanner prints the slip, it goes to her on "Afgiften får du"; she holds up her card, he shakes his head | hand-over from the four tags (high, over the bench) down to the two-shot over his cap at about 20.2-21.4 s; he waits behind the high camera during the count, so the tags stay clear, and steps in during the hand-over |
| 7 | night | 26.03-32.18 | the same bench that evening, empty | the four tags still over the empty seats, the slip on her seat; the complaint letter lands on "klager"; FASTHOLDT slams onto the red tag on "taber" | slow push in to the red tag |
| 8 | stop3 | 32.18-39.27 | the stop, another day | the fix: she steps on, asks the driver, the reader says "1 voksen + 1 barn", she steps aside to the window; the children queue behind her and hop on one by one, passing between her and the reader; the doors close (37.15 s); the bus pulls away (37.4 s; end card from 36.44 s) | hand-over from the door to the wide as the bus leaves |

## 4. Camera rule (Mads 7 + 8 Dec 2026, applies to every Reel)
"The camera moves a bit too much ... not allowing us to focus on one thing." Each shot holds ONE subject with at most one eased move (only to reveal or follow), otherwise a barely visible drift. At most one whip per Reel (here: the rewind at 3.40 s). No swings round a figure. A rack focus counts as the move. When the next subject is in the SAME place, hand over with one eased camera move instead of cutting; cut only for a new place or time. Target: mean motion (ffmpeg signalstats YDIF mean) inside Reel 3's band, 3.3-4.6. The cameras in shots.py already follow this; don't add moves.

## 5. Steps and gates
Use the PC's Blender (the one the Danish/English jobs use) as `blender -b --python shots.py -- <mode> ...`, run from `reels\22-tredje-barn\blender`. look=1, glbbus=1, glbstop=1 and mega=1 are the defaults in shots.py. Start every long step detached in a hidden window (`Start-Process -WindowStyle Hidden`), so it survives the session, and keep the progress file (6b) going beside it.
1. **Checkout.** New worktree next to the existing repo; never switch the branch of `C:\Users\madso\afgiftsklage-media` and never touch other worktrees: `cd C:\Users\madso\afgiftsklage-media`, `git fetch origin claude/project-thread-b5ooyp`, `git worktree add C:\Users\madso\afgiftsklage-media-r22 FETCH_HEAD`. Close Wallpaper Engine and Medal while rendering (they take 11-25 % of the GPU).
2. **Smoke test** (4 stills at final settings): `blender -b --python shots.py -- still 100 256 bench1@0.4 reader@8.95 bench3@19.6 night@29.6`. Open `log_still.json`: `look.device` must be OPTIX (or CUDA), no `look.missing`, no `EXC`, and `look.mega` must show `['pave:megascans\pave@3.2m']` (not `mega_polyhaven`). Also search the console output for `Error in bpy.app.handlers` (in still mode a pose error is only printed). Any of these: stop and report. Report seconds per still. Copy the stills to `OneDrive\Afgiftsklage\Video\reel-22-pro\tests\`.
3. **Dry-run checks** (no rendering): `-- check 10 1 all` must print `CHECK 0 distinct errors`; `-- clip 10 1 all` (people and hands vs solids, see 6e; read `clip.json`); `-- motion 25 4 all`, then `python ..\..\..\pipeline3d\longform\motioncheck.py motion` (POP/KINK/JITTER/BLINK). The cloud ran these on 10 Dec 2026 (bpy 5.3.1, CPU): `CHECK 0 distinct errors`; motioncheck shows only the planned events listed in 6c (plus a stop-then-step kink at 7.2 s with her head off the left edge, and two off-screen flags in stop2); clip is clean apart from the known false alarms in 6e and one 2-frame graze: her wrist brushes the panel behind the driver at 35.90-35.97 s while she turns to the window (look at it in the 6c strips; if it shows, move her turn in `stop_scene` a little and re-render those frames). The PC repeats all three because its Blender may differ. Anything new: stop and report.
4. **Estimate** from step 2: 1,178 frames x seconds per frame (seqmb splits the 256 samples over its sub-frames, so expect roughly the still time per frame, more on fast frames; Reel 19 ran ~53-55 s/frame). Report the estimate before starting the full render. Expect roughly 15-20 hours: plan pauses for Friday 20:00 and for any Reel the queue puts first.
5. **Final render:** `blender -b --python shots.py -- seqmb 100 256 all`. It writes `out\<render id>\<frame>.jpg`, skips frames already on disk (a stopped run resumes when started again) and keeps `progress.json`. The log must show OPTIX and no missing assets. Pause only between camera shots where you can (`-- spans` prints each shot's frames); stopping a running render needs Mads's own yes.
6. **Plate:** `python make_plate.py` (set `FFMPEG`/`FFPROBE` to `C:\Users\madso\tools\ffmpeg\bin\...` if not on PATH). It builds one numbered, hard-linked image sequence and reads it at `-framerate 30`; it must print `plate frames 1178 expected 1178`.
7. **Overlay:** `cd ..\remotion`, `npm install`, `node render.mjs Reel22Plate out\Reel22Plate.mp4` (set `CHROME` to the installed Chrome if Remotion can't find one).
8. **Sound + level:** from `reels\22-tredje-barn`: `ffmpeg -y -i sound\mix.flac out\mix.wav`, then `bash tools/finish.sh remotion/out/Reel22Plate.mp4 out/reel-22-pro-v1.mp4` (Git Bash). It levels to about -16 LUFS. Copy `reel-22-pro-v1.mp4` to `OneDrive\Afgiftsklage\Video\reel-22-pro\`. Never overwrite an earlier version or cut 1.
9. **Checks on the finished file** (moving clips, not stills): 6c (frame to frame), YDIF mean for the whole Reel and per camera shot (target 3.3-4.6 overall; flag any shot above 8), 6f (speech check), no still longer than 1.5 s, no text cut off at the frame edge, captions at most 2 lines and never over the slip's text, the "historie 22" tag only from 3.0 s, the end card shows "Læs mere på afgiftsklage.dk" with "Flere rigtige sager om kontrolafgifter · @afgiftsklage" under it, the reader screen at a slight natural angle (never tilted down or away) and readable at 8.9-9.8 s, no caption over faces, the reader screen, the tags, the slip or the doors, every cue on its word.
10. **Report and stop:** commit sources locally on the worktree with author `Claude <noreply@anthropic.com>` (never Mads's name), copy the source folder (without `out\` frames) to `OneDrive\Afgiftsklage\Backup\reel-22-pro-src\`, stage `reel-22-pro-v1.mp4`, `plate.mp4` and the test stills where the PC queue thread asks, and report: file path, length, LUFS, render time, seconds per frame, the results of 6c, 6e, 6f and YDIF per shot. Write the last progress update ("Waiting for Mads's check") and stop. Don't start the next Reel's build.

## 6b. Progress file for Mads's queue progress bar (required)
While any Reel 22 job runs, run a small separate PowerShell loop beside it that never touches the render. Every ~2 minutes it writes `C:\Users\madso\OneDrive\Afgiftsklage\Video\render-status\current.json` (UTF-8, create the folder if missing, write to a temp file then rename):
```json
{"job":"Reel 22 Det tredje barn","stage":"Rendering shots","frames_done":0,"frames_total":1178,"shots_done":0,"shots_total":8,"started":"2026-12-15T09:10:00+01:00","updated":"2026-12-15T09:12:00+01:00","eta":null,"note":"one short line"}
```
- `stage` is one of: Building shots | Look test | Rendering shots | Edit + sound | Done | Waiting for Mads's check.
- `frames_done`: count the .jpg files under `reels\22-tredje-barn\blender\out\*\` against 1178. `shots_done`: camera shots whose folder has all its frames (spans in `segments.json` or `-- spans`).
- `started`/`updated`/`eta` in ISO 8601 with +01:00; `eta` from the measured seconds per frame, null before the first frames.
- When the job ends, write a last update with stage "Waiting for Mads's check", then stop the loop.

## 6c. Frame-to-frame comparison pass (required before "checked")
Mads, 6 Dec 2026: "you say it's checked frame by frame, but you're not comparing frames". For the raw frames and the final mp4:
1. Run `python ..\..\..\pipeline3d\longform\framediff.py <mp4 or frame folder>` (Blender's bundled python works). It flags BROKEN, JUMP, FREEZE and BLACK frames, skips cuts, and writes strips (n-2 .. n+2 with changed cells outlined). Also look for things that vanish and come back, doors not reaching their end pose, the bus or figures jittering, bodies through seats, poles or the reader, the card through the hand, tags flickering.
2. Look at every flagged strip (save them to `Video\reel-22-pro\framecheck\`), fix the cause, re-render only those frames (rename them out of `out\` and rerun step 5; it renders only what's missing), and repeat until clean. Planned events are not errors: the slip landing at 0.04 s, the whip at 3.27-3.53 s and the soft-focus arrival after it, the bus arriving (3.53-6.12 s) and leaving (from 37.4 s), the doors closing at 37.15 s, the four landing on the seats at 9.8-10.3 s, the tag flips at 16.8, 17.1 and 19.2 s (each tag turns edge-on for a few frames), the inspector stepping in to the bench at 19.2-20.9 s, the slip printing and flying to her at 21.0-22.4 s, the letter at 26.2 s, the stamp slam at 29.4 s.
3. Report frames compared, frames flagged, causes fixed and the final result. Only then is the cut "checked".

## 6d. End card + running number (Mads 7 Dec 2026, Reels 18-27)
Built into the Remotion overlay (never baked into Blender frames): the end card line "Flere rigtige sager om kontrolafgifter · @afgiftsklage" under "Læs mere på afgiftsklage.dk", and the small corner tag "Afgiftsklage · historie 22" from 3.0 s. Never "Sag" or "nr." in the tag. Check both in the finished file.

## 6e. Hand vs card check (Mads 7 Dec 2026: "Dont make the hand go through the phone")
She holds her Rejsekort in Mads's hand (hand.py v2.1): the card is the phone's width, so the fingers keep their grip on its long edges. `-- clip 10 1 all` tests every 2nd frame: each figure part against the meshes it touches (BVH), the hand, fingers, thumb and forearm against the card, and the camera inside a mesh; results in `clip.json`. The card sits on the fingers and palm, never inside them. A flagged frame: fix the pose, re-render those frames, run 6c again.
Known false alarms in `clip.json` (the cloud checked each one against the real mesh surfaces with a polygon overlap test, 10 Dec): `<figure> body` for anyone inside the bus (the bus shell counts as "inside"), `CAMERA glass` in the reader shot (the camera is inside the cabin the side windows wrap round), and the four seated figures touching `interior` (sitting on the cushion and leaning on the backrest, 1-3 cm). The slip coming out of the scanner's top at 21.0-22.0 s is planned. Anything else is real: fix it.

## 6f. Speech check (Mads 8 Dec 2026)
Transcribe the finished mp4 (faster-whisper, Danish) and compare it word by word with the script (`remotion/src/timeline.json`, field `spoken` of each line). Flag skipped, extra or garbled words, wrong numbers or amounts ("500 kroner", "under tolv", "to børn", "Ikke tre"), wrong company or board names, and odd Danish pronunciation. The voice is the approved take, so a problem here means a mix or encode error: report it, don't re-voice.

## 7. Rules (always)
- Animated only, never AI-generated video or images. No AI label.
- Never post, upload or book anything. Mads approves the full cut first; a cloud thread books it.
- Never type passwords, create accounts, sign in anywhere, install anything or spend money. Don't touch API keys.
- Never delete files (rename them instead). Never import PIL in anything Blender runs.
- One PC job at a time. Reels go ahead of long videos. Pause cleanly by Friday 20:00 (no weekend jobs unless Mads says so). On a failure or an unclear state: stop and report, don't improvise around it.
- Facts on screen stay as approved: Movia, bus 14, 500 kr. (børnetakst, to the adult), 1 voksen and 3 børn under 12, Ankenævnet decision 25-0152 of 29 Oct 2025, FASTHOLDT. No names, no stop name, no ages beyond "under 12".

## 8. Checked against the PC brief checklist (`pc-queue/BRIEF-CHECKLIST.md`, 10 Dec 2026)
| checklist line | where it is in this job |
|---|---|
| Cycles pro look, OPTIX, no `look.missing`, assets in `afk-assets` | step 2 gate; look=1 is the default in shots.py; section 2 (assets, never fetch) |
| Megascans pavement, `look.mega ['pave:megascans\pave@3.2m']` | mega=1 default; step 2 gate (the cloud falls back to Poly Haven, the PC must show Megascans) |
| Camera presets + Cutroom (PR 19), same place = one eased move, cut only for place/time | CAMS in shots.py built from `cam.py`; `cam.check`: 8 shots, 1 whip, OK; section 3 and 4 |
| Mads's hand v2.1 + per-frame hand/forearm vs card check | section 6e (`-- clip`); the cloud run is clean for the card at the reader |
| Real-world look (dim display glass, real glass) | section 2: reader screen at emission 1.0 behind a cover glass; bus and shelter glass from look.py |
| Screens face the camera, a slight natural tilt is fine, never tilted down or away; sharp and readable (Mads 10 Dec, corrected) | the reader shot ends on the screen at a small natural angle (F_RD_B, ~12° side, ~10° above, f/4, focus on the screen) for "✓ 1 voksen"; at the fix (stop3) the screen is never in view (seen from the kerb), the overlay chip carries "1 voksen + 1 barn". Check both in the finished file (step 9) |
| End card + follow line, corner tag from 3.0 s, captions max 2 lines, not on the slip's text | Remotion overlay (`Reel22Plate`), section 6d, step 9 |
| Narrator in front | `sound/mix.flac`: check-mix OK (median 21.7 dB, lowest 12.0) |
| Calm music bed | in `sound/mix.flac` (code-made Cutroom score, ducked to 32 % under the voice) |
| Numbered hard-linked sequence at `-framerate 30`, N/N | step 6, `make_plate.py` must print 1178/1178 |
| Smoke test + `-- check` 0 errors before the full render | steps 2-4 |
| framediff + YDIF per shot + speech check before hand-over | step 9, sections 6c and 6f |
| Resumable, detached hidden windows, progress file | step 5 (seqmb skips finished frames), section 5 intro, section 6b |
| PC rules (never delete, no PIL, install nothing, worktree, one job, Reels first, Fri 20:00, stopping needs Mads's yes, versioned outputs) | step 1, step 5, step 8, section 7 |
