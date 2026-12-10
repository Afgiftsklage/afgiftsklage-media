# Reel 20 "Før 9": PC brief (pro look, Blender Cycles on "madsifr")

Self-contained: the PC can't read the project's memory, so every rule it needs is in this file.
Checked against `/mnt/project-files/pc-queue/BRIEF-CHECKLIST.md` (10 Dec 2026 version) by the Reel 20 thread.

## 1. What this is and what's already decided
- Gap Reel 20. Bus, Movia line 4A, 1.000 kr., Ankenævnet decision 25-0449 (decided 17 Dec 2025, the passenger lost). Her pensioner card says "Ikke gyldig hverdage kl. 7-9"; she was checked at 08:25.
- Script (13 lines) approved by Mads 3 Dec 2026; one Isabella take. Line 10 was re-voiced alone on 10 Dec 2026 (Mads's yes) so it names the board correctly: "Ankenævnet, der afgør klager over kontrolafgifter ..." (it said "Klagenævnet"). Voice now 38.6 s. Nothing else changes. Cut 1 (a cloud three.js cut) is obsolete: Mads 10 Dec 2026 asked for every waiting video to be rebuilt in Blender in the new pro look.
- UPGRADE PACKAGE (Mads 10 Dec 2026 evening: "reel 20 didnt get the upgrade package"): the scene now has the same set as Reels 21-24: the CC0 city photo behind the street (city 1), our GLB bus with its real cabin, folding doors and 4A signs (glbbus 1), the GLB stop with BUS plate, 4A timetable and shelter (glbstop 1), Megascans paving (mega 1). All inside shots (hook, seat, card) are framed in the GLB cabin and ride with the bus. All four flags are defaults in shots.py.
- THE CARD (Mads 10 Dec 2026 evening, "just make it a card"): a plain pensioner card in her hand, no sleeve, no box, modelled on her real card in the decision photo (paper card, wavy security print, coloured top strip, big black P, period boxes, small print), generic (no company, logo, number or zones). Her hand is Mads's phone hand rebuilt for a 4 mm card (wrist raised, wDrop 0.03, so no bare wrist under the card); all print sits clear of her fingers. Matte on purpose: a glossy finish veils the print in the bright cabin. Mads may send hand values from the Card hold studio later; that would be a new commit.
- The scene is already built and framed in the cloud (`reels/20-foer-ni/blender/shots.py`) on the long-video kit (`pipeline3d/longform/lkit.py`), Mads's own hand (`hand.py` v2.1) and the camera presets (`pipeline3d/blender/cam.py`, PR 19). The PC job is: smoke test, checks, the final Cycles render, the plate, the Remotion overlay, sound, and the checks on the finished file.
- Runs only when the PC queue thread hands over the turn: after Reel 19 has passed Mads's check AND after the two launch jobs (the showcase scene and the "Låst op" launch Reel; Mads 10 Dec put the launch first). Weekdays only.

## 2. Files
Branch `claude/project-thread-qp9f4n` of `Afgiftsklage/afgiftsklage-media` (the commit is in the hand-over message; the branch head is fine).
- `reels/20-foer-ni/blender/shots.py`: the whole Reel, 13 render ids (the timeline's shot ids) in 7 camera segments. `tex/` holds the card, slip, letter, stop display, phone screens, stamp, tags and dial face as PNGs.
- `reels/20-foer-ni/blender/make_plate.py`: joins the rendered frames into `remotion/public/plate.mp4`.
- `reels/20-foer-ni/remotion/`: composition `Reel20Plate` = the plate + captions, chips, rewind, the corner tag "Afgiftsklage · historie 20" (from 3.0 s), the end card, grade.
- `reels/20-foer-ni/sound/mix.flac`: the finished mix, made in the cloud on the same timeline: the voice in front, the real bus/doors/stamp effects, and the calm music bed (Cutroom job `pipeline3d/cutroom/jobs/reel-20.json`, ducked to 32 % under the voice; check-mix passed: median 14.9 dB, lowest 10.5 dB). Used as is.
- Assets: already on the PC in `C:\Users\madso\afk-assets` (never fetch them again). look.py finds them as `<repo>\..\afk-assets`, so the worktree must sit directly in `C:\Users\madso\` (or set `AFK_ASSETS=C:\Users\madso\afk-assets`). Megascans pavement (mega=1) is on by default in shots.py and its files are on the PC only.

## 3. Shot list (38.60 s, 30 fps, 1080x1920, 1,158 frames)
Same place = one eased camera move, never a cut. Cuts only where the place or time changes.
| # | camera segment | render ids | time | picture |
|---|---|---|---|---|
| 1 | hook | hook, paid | 0.00-3.83 | inside bus 4A at 08:25: her pensioner card held out towards the aisle, straight to camera, her face soft behind it; one whip into the rewind at 3.71 |
| 2 | board | board | 3.83-5.87 | the stop before, street: bus 4A waiting with its doors open, she steps on, doors close, it pulls away; slow push |
| 3 | seat | sit | 5.87-8.86 | inside the GLB cabin, from across the aisle in front of her seat row: she walks down the aisle (card in the normal grip), turns round on the middle-door side, sits, then turns the card out to us; blur in from the street, one eased pan |
| 4 | ctrl | ctrl | 8.86-12.16 | next stop, street: bus arrives, the inspector steps on; the camera hands over to the stop display "4A 08:25", then pushes through it |
| 5 | card | look, rule, fine | 12.16-20.41 | out of the display onto her card; push to the small print (marker), the 3D dial rises with the red 7-9 wedge, the hands sweep to 8:25 inside the red (slam), the slip "KONTROLAFGIFT 1.000 kr." lands; ends pushing through the slip's paper |
| 6 | desk | klage, naevn, lost | 20.41-31.63 | out of the paper onto the desk: her letter with two marked points, the camera hands over to the card; the points are struck, the stamp TABT lands on the card |
| 7 | stop | tip, send | 31.63-38.60 | the morning stop: over her shoulder, the phone faces the camera with a small natural tilt (Mads 10 Dec: readable and sharp, never tilted down or away) and shows "Billet / Køb", then the green check; hand-over to the bus, she boards, it leaves |

## 4. Camera rule (Mads 7 + 8 Dec 2026, every Reel)
One subject per shot, at most one camera move (to reveal or follow), otherwise a barely visible drift. At most one whip in the Reel (here: 3.71 s into the rewind). Same place: hand over with one eased move, never a cut. `-- cams` in the cloud printed: 7 shots, 1 whip, 1 move each, OK. Target mean motion (YDIF) 3.3-4.6. Don't add moves.

## 5. Steps and gates
Use the PC's Blender (the same one the Danish/English jobs use) as `blender -b --python shots.py -- <mode> ...`, run from `reels\20-foer-ni\blender`. look=1, mega=1, glbbus=1, glbstop=1 (and the city photo) are the defaults in shots.py.
1. **Checkout.** New worktree, never switching the branch of `C:\Users\madso\afgiftsklage-media`: `cd C:\Users\madso\afgiftsklage-media`, `git fetch origin claude/project-thread-qp9f4n`, `git worktree add C:\Users\madso\afgiftsklage-media-r20 FETCH_HEAD`. Close Wallpaper Engine and Medal while rendering (they take 11-25 % of the GPU).
2. **Smoke test** (stills at final settings): `blender -b --python shots.py -- still 100 256 hook@1.5 board@4.6 sit@7.9 ctrl@10.5 rule@17.2 fine@19.2 klage@22.5 lost@30.4 tip@33.9`. Open `log_still.json`: `look.device` must be OPTIX (or CUDA), no `look.missing`, no `EXC`, and `look.mega` should show `['pave:megascans\pave@3.2m']`. Also search the console output for `Error in bpy.app.handlers` (in still mode a pose error is only printed and the frame renders with the previous pose). Any of these: stop and report. Report seconds per still. Copy the stills to `OneDrive\Afgiftsklage\Video\reel-20-pro\tests\`.
3. **Dry-run checks** (no rendering): `-- check 10 1 all` must print `CHECK 0 distinct errors`. `-- clip 10 1 all`, read `clip.json` (see 6e). `-- motion 25 4 all`, then `python ..\..\..\pipeline3d\longform\motioncheck.py motion`. The cloud ran all three on 10 Dec; expected results are in 6c and 6e. Anything new: stop and report.
4. **Estimate** from step 2: 1,158 frames x seconds per frame (seqmb renders 2-24 sub-frames per frame with the 256 samples split between them, so expect roughly the still time per frame, more on fast frames). At Reel 19's ~53 s/frame that is about 17 h; the GLB cabin and the city photo may make it slower, so trust the measured smoke-test time. Report the estimate before starting; it will likely be over 12 h, so it spans weekdays (pause cleanly by Friday 20:00).
5. **Final render** (detached, hidden window: `Start-Process -WindowStyle Hidden`): `blender -b --python shots.py -- seqmb 100 256 all`. It writes `out\<id>\<frame>.jpg`, skips frames already on disk (a stopped run resumes when started again), and keeps `progress.json`. The log must show OPTIX, no `look.missing`, and the Megascans pavement. If the phone's screen swap (Billet -> green check, 34.03 s) falls inside a frame's shutter, shots.py sets `SEQMB_ONCE` itself so that frame is rendered once, not blended (with the current timing it falls between frames). To pause (a Reel that comes first, a driver install, Friday 20:00): stop between frames, at a shot boundary when possible; rerun the same command to resume. Stopping a running render needs Mads's own yes.
6. **Plate:** `python make_plate.py` (set `FFMPEG`/`FFPROBE` to `C:\Users\madso\tools\ffmpeg\bin\...` if they're not on PATH). It reads a numbered, hard-linked image sequence at `-framerate 30` and must print `plate frames 1158 expected 1158`.
7. **Overlay:** `cd ..\remotion`, `npm install`, `node render.mjs Reel20Plate out\Reel20Plate.mp4` (set `CHROME` to the installed Chrome if Remotion can't find one).
8. **Sound + level:** from `reels\20-foer-ni`: `ffmpeg -y -i sound\mix.flac out\mix.wav`, then `bash tools/finish.sh remotion/out/Reel20Plate.mp4 out/reel-20-pro.mp4` (Git Bash). It levels to about -16 LUFS. Copy `reel-20-pro.mp4` to `OneDrive\Afgiftsklage\Video\reel-20-pro\`. Never overwrite an earlier version (a later fix is `reel-20-pro-v2.mp4`).
9. **Checks on the finished file** (moving clips, not stills): 6c (frame to frame), YDIF mean for the whole Reel and per shot (target 3.3-4.6 overall; flag any shot above 8), no still longer than 1.5 s, no text cut off at the frame edge, captions at most 2 lines and never on the card's, slip's or letter's text, the "historie 20" tag only from 3.0 s, the end card shows "Læs mere på afgiftsklage.dk" with "Flere rigtige sager om kontrolafgifter · @afgiftsklage" under it, every cue on its word.
10. **Report and stop:** commit sources locally on the worktree with author `Claude <noreply@anthropic.com>` (never Mads's name), copy the source folder (without out\ frames) to `OneDrive\Afgiftsklage\Backup\reel-20-pro-src\`, and report: file path, length, LUFS, render time, seconds per frame, the 6c/6e results, YDIF per shot. Write the last progress update ("Waiting for Mads's check") and stop. The cloud thread then stages the mp4, runs the Whisper speech check against the script and case facts, and shows Mads. Don't start the next Reel's build.

## 6b. Progress file for Mads's queue progress bar (required)
While any Reel 20 job runs, run a small separate PowerShell loop beside it that never touches the render. Every ~2 minutes it writes `C:\Users\madso\OneDrive\Afgiftsklage\Video\render-status\current.json` (UTF-8, create the folder if missing, write to a temp file then rename):
```json
{"job":"Reel 20 Før 9","stage":"Rendering shots","frames_done":0,"frames_total":1158,"shots_done":0,"shots_total":13,"started":"2026-12-14T09:10:00+01:00","updated":"2026-12-14T09:12:00+01:00","eta":null,"note":"one short line"}
```
- `stage`: Building shots | Look test | Rendering shots | Edit + sound | Done | Waiting for Mads's check.
- `frames_done`: count the .jpg files under `reels\20-foer-ni\blender\out\*\` (not `_sub`) against 1158. `shots_done`: render ids whose folder has all its frames (`-- spans` prints the ranges).
- Times in ISO 8601 with +01:00; `eta` from the measured seconds per frame, null before the first frames.
- When the job ends, write a last update with stage "Waiting for Mads's check", then stop the loop.

## 6c. Frame-to-frame comparison pass (required before "checked")
Mads, 6 Dec 2026: "you say it's checked frame by frame, but you're not comparing frames". For the raw frames and the final mp4:
1. `python ..\..\..\pipeline3d\longform\framediff.py <mp4 or frame folder>` (Blender's bundled python works). It flags BROKEN, JUMP, FREEZE and BLACK frames, skips cuts, and writes strips. Also look for objects that vanish and return, doors not reaching their end pose, the bus or figures jittering, limbs through seats, poles, the card holder or the phone.
2. Look at every flagged strip (save them to `Video\reel-20-pro\framecheck\`), fix the cause, re-render only those frames (move them out of `out\` into `out\_old\` and rerun step 5), and repeat until clean.
3. Planned events (not errors): the whip 3.60-3.83 s; the cuts at 3.83, 5.87 (blur out of the street), 8.86, 12.16 (through the display), 20.41 (through the paper), 31.63 (blur); the eased hand-overs starting at about 10.1, 13.3, 24.25 and 34.3 s; boarding steps at 4.27 and 4.67 s; the inspector boarding at 9.6 s; her turning round in the aisle 6.75-7.25 s, sitting down 7.25-7.64 s and turning the card out 7.54-8.14 s; the dial slam at 18.0 s and the slip landing at 18.49 s (small camera jolt); the strikes at 28.2-28.6 s; the stamp at 30.42 s (camera jolt); the green check on the phone at 34.03 s (frame 1020/1021); the bus leaving from 36.8 s. The cloud motioncheck (10 Dec evening, upgraded scene) found 24 events, all of these kinds.
4. Report frames compared, frames flagged, causes fixed and the final result. Only then is the cut "checked".

## 6d. End card + running number (Mads 7 Dec 2026, Reels 18-27)
Built into the Remotion overlay (never baked into the Blender frames): "Flere rigtige sager om kontrolafgifter · @afgiftsklage" under "Læs mere på afgiftsklage.dk", and the corner tag "Afgiftsklage · historie 20" from 3.0 s. Never "Sag" or "nr.". Check both in the finished file.

## 6f. Phone screen check (Mads 10 Dec 2026)
The only phone screen is in the stop shot, 31.63-34.5 s. On the finished file the phone must face the camera (a small natural tilt is fine; never tilted down or away) and "Billet", "Bus · voksen", "Køb" and the green check must be sharp and readable at full size. If not: stop and report.

## 6e. Hand vs phone/card check (Mads 7 Dec 2026: "Dont make the hand go through the phone")
Every phone and the card holder sit in Mads's hand (hand.py v2.1). `-- clip 10 1 all` tests every 2nd frame: each figure part against the meshes it touches, hand/fingers/thumb/forearm against what they hold, and the camera inside a mesh. Expected (cloud, 10 Dec evening, GLB cabin): the seated figures against the cabin mesh `interior` (her `pw_body.004` and a seated passenger `pw_body.006` on their seat cushions, in every bus shot) and figures standing on the floor, which is part of the GLB shell `body` (her walking in the seat shot 5.93-7.2, her boarding `pw_body` in board and send, the inspector `pw_body.001` in ctrl). Two known brushes in the seat shot, both hidden from the camera (checked on stills): her card hand at 7.07 s for one sample (behind the foreground seat back) and her forearm 7.53-7.87 s passing behind the top of the seat back in front of her as she turns the card out. These are by design. Anything else, including a hand through the phone or holder: fix, re-render those frames, run 6c again.

## 7. Rules (always)
- Animated only, never AI-generated video or images. No AI label.
- Never post, upload or book anything. Mads approves the full cut first; a cloud thread books it.
- Never type passwords, create accounts, sign in, install anything or spend money. Don't touch API keys.
- Never delete files (rename or move them instead). Never import PIL in anything Blender runs.
- One PC job at a time. Reels go ahead of long videos. On a failure or unclear state: stop and report, don't improvise around it.
- Outputs only under `OneDrive\Afgiftsklage\Video\reel-20-pro\`, with version numbers.
- Facts on screen stay as approved: Movia, line 4A, 1.000 kr., 08:25, "Ikke gyldig hverdage kl. 7-9", card period 25.06-24.09.2025, Ankenævnet, TABT. No names, ages, home town or stop names.
