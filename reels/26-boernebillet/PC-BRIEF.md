# Reel 26 "Børnebilletten": PC brief (pro look, Blender Cycles on "madsifr")

Self-contained: the PC can't read the project's memory, so every rule it needs is in this file. Checked against
`/mnt/project-files/pc-queue/BRIEF-CHECKLIST.md` (10 Dec 2026), line by line in section 11.

## 1. What this is and what's already decided
- Gap Reel 26, slot Sat 2 Jan 2027 19:00 (IG, FB, YouTube). Bus, Movia, 1.000 kr. + 100 kr. rykkergebyr, Ankenævnet decision 25-0345 (upheld 3-2). The driver sold a 16-year-old a child ticket ("1 BARN"); the board said the passenger should have checked the ticket.
- Mads approved the 16-line script on 3 Dec 2026. Cut 1 (cloud three.js, 3 Dec) was never booked. Mads, 10 Dec 2026: every video made before the recent method changes waits for a Blender rebuild in the PC queue. This brief is that rebuild.
- Same script, same Isabella take, now at its natural speed (35.83 s instead of 34.3 s; Mads finds 33 s too fast). No spoken word changed.
- The scene is already built, framed and checked in the cloud (`reels/26-boernebillet/blender/shots.py`) on the long-video kit (`pipeline3d/longform/lkit.py`), with Mads's own hand (`pipeline3d/longform/hand.py` v2.1) holding the paper ticket, and the camera presets from `pipeline3d/blender/cam.py` (PR 19). The PC job is: smoke test, checks, the final Cycles render, the plate, the Remotion overlay, the finished file and its checks.
- ONE PICTURE: the paper ticket "1 BARN" is the case object. It lies beside the slip in frame one, prints from the driver's machine, is held up to the inspector (turns red), lies on the desk for the 25 days, lies in the middle of the board's table and gets the stamp FASTHOLDT 3-2, and in the tip it is read again (BARN becomes VOKSEN).
- Runs only when the PC queue thread hands over the turn, in slot order (Reels 20-25 first), one Reel at a time. Weekdays only.

## 2. Files
Branch `claude/project-thread-xudo17` of `afgiftsklage/afgiftsklage-media`. Commit: e82e494 or later on this branch (10 Dec evening: camera fixes after Mads's preview stills, the paper-ticket hand 6g, real people + real machines 6h, video craft + joint limits + living eyes 6i).
- `reels/26-boernebillet/blender/shots.py`: the 13 render ids (8 camera shots). `tex/` holds the slip, the three ticket faces (barn, red, voksen), the two till screens, the stamp, the stop sign and the bus reader screen as PNGs (made in the cloud by `tools/make_tex.py`; the PC never runs it).
- `reels/26-boernebillet/blender/make_plate.py`: joins the rendered frames into `remotion/public/plate.mp4` from one numbered, hard-linked image sequence read at `-framerate 30`.
- `reels/26-boernebillet/remotion/`: composition `Reel26Plate` = the plate + captions (never more than 2 lines), chips, rewind, the tag "Ægte sag fra Ankenævnet", "Afgiftsklage · historie 26" from 3.0 s, the end card, the grade. (`Reel26Test` is a cloud check on a slideshow of test stills; ignore it.)
- `reels/26-boernebillet/sound/mix.flac`: the finished mix (Isabella in front, ElevenLabs effects, a calm code-made music bed ducked to 32 % under the voice). Timings match the picture, so it is used as is. Voice-in-front check passed in the cloud (11 Dec rebuild: median 17.4 dB, lowest 10.9 dB; see 6i).
- Assets: already on the PC in `C:\Users\madso\afk-assets` (never fetch them again). look.py finds them as `<repo>\..\afk-assets`, so the worktree must sit directly in `C:\Users\madso\` (or set `AFK_ASSETS=C:\Users\madso\afk-assets`). The Megascans pavement scan (`afk-assets\megascans\pave\`) is only on the PC.

## 3. Shot list (30 fps, 1080x1920, 1,075 frames; frame ranges from `-- spans`)
| id | frames | time | picture |
|---|---|---|---|
| hook | 0-129 | 0.00-4.33 | dark desk, top-down: the slip slams down in the first frames, the ticket "1 BARN" beside it; one slow push onto the ticket |
| board | 130-192 | 4.33-6.42 | the bus stop (Megascans pavement): he walks to the kerb and steps up into the bus; one push |
| driver | 193-246 | 6.42-8.22 | in the bus from the aisle: he gives the coins, the driver behind his glass doesn't ask |
| ticket | 247-287 | 8.22-9.60 | no cut: the camera hands over to the machine's slot; the till says "1 BARN 12,00 kr.", the ticket prints and he takes it |
| change | 288-320 | 9.60-10.69 | the second bus, from inside at the rear: the middle door opens, he steps in |
| check | 321-394 | 10.69-13.17 | same camera: the street races past (27 minutes), the inspector walks down from the front; the camera hands over to over his shoulder |
| adult | 395-464 | 13.17-15.51 | beside him (his head out of frame, Mads 10 Dec): the ticket held up, it turns red on "16"; the slip comes out; the camera pushes into the slip |
| late | 465-540 | 15.51-18.04 | out of the slip onto the desk: 25 tiles light (1-14 amber, 15-25 red) |
| gone | 541-596 | 18.04-19.91 | same camera: the driver's small figure fades and sinks; push into the ticket on the desk |
| naevn | 597-699 | 19.91-23.32 | out of the ticket onto the board's table: five figures behind it light up |
| vote | 700-907 | 23.32-30.27 | same camera: two turn blue-white, three turn red; the camera hands over down to the ticket; the stamp FASTHOLDT 3-2 slams on it |
| tip | 908-968 | 30.27-32.29 | the first bus again, over his right shoulder: he reads the ticket; BARN becomes VOKSEN (green), the till too |
| send | 969-1074 | 32.29-35.83 | the stop from across the road: the bus pulls away; the end card comes up (overlay) |

## 4. Camera rule (Mads 7 + 8 Dec 2026, applies to every Reel)
Each shot holds ONE subject and at most one camera move (only to reveal or follow), otherwise a barely visible drift. At most one whip (Reel 26 has none). No swings round a figure. When the next subject is in the same place, never cut: one eased hand-over. Cut only when the place or time changes. Transitions are made by the camera. Target: YDIF mean 3.3-4.6. `cam.check` in the cloud: "8 shots, 0 whip(s), OK". Don't add moves.

| # | place | time | move | in / out |
|---|---|---|---|---|
| 1 | desk | 0.00-4.33 | push | - / blur |
| 2 | stop | 4.33-6.42 | push | blur / blur |
| 3 | bus 1 | 6.42-9.60 | hand-over (aisle -> slot) at the print | blur / blur |
| 4 | bus 2 | 9.60-15.51 | hand-over (rear -> over the shoulder) 11.4-13.3 | blur / push into the slip |
| 5 | desk +25 days | 15.51-19.91 | push | out of the slip / into the ticket |
| 6 | board | 19.91-30.27 | hand-over down to the ticket before the stamp | out of the ticket / blur |
| 7 | bus 1 (tip) | 30.27-32.29 | push | blur / blur |
| 8 | stop (end) | 32.29-35.83 | hold | blur / - |

## 5. Steps and gates
Use the PC's Blender (the same one the earlier Reel jobs used) as `blender -b --python shots.py -- <mode> ...`, run from `reels\26-boernebillet\blender`. look=1, mega=1 and city=0 are the defaults in shots.py. Close Wallpaper Engine and Medal while rendering (they take 11-25 % of the GPU).
1. **Checkout.** New worktree, never switching the branch of the main repo: `cd C:\Users\madso\afgiftsklage-media`, `git fetch origin claude/project-thread-xudo17`, `git worktree add C:\Users\madso\afgiftsklage-media-r26 FETCH_HEAD`.
2. **Smoke test** (5 stills at final settings): `blender -b --python shots.py -- still 100 256 hook@1.5 board@5.2 adult@14.2 vote@28.0 send@33.5`. Then open `log_still.json`: `look.device` must be OPTIX (or CUDA); no `look.missing`; no `EXC`; `look.mega` must list `pave:megascans\pave@...` (the kerb stays Poly Haven, so `mega_polyhaven: ['kerb']` is expected). Search the console output for `Error in bpy.app.handlers` (in still mode a pose error is only printed and the frame renders with the previous pose). Any of these: stop and report. Report seconds per still. Copy the stills to `OneDrive\Afgiftsklage\Video\reel-26-pro\tests\`.
3. **Dry-run checks** (no rendering): `-- check 10 1 all` must print `CHECK 0 distinct errors`. `-- clip 10 1 all` must print `CLIP <id> 0` for all 13 ids (see 6e; results in `clip.json`). `-- motion 25 4 all`, then `python ..\..\..\pipeline3d\longform\motioncheck.py motion`: compare with the planned flags in 6c (the cloud run gave 189 flags, all planned). Anything new: stop and report.
4. **Estimate** from step 2: 1,075 frames x seconds per frame (seqmb splits the 256 samples over 2-24 sub-frames, so expect roughly the still time per frame, more on fast frames). Earlier Reels ran 50-100 s/frame, so expect about 15-30 hours. Report the estimate before starting. Plan any pause at a shot boundary (frame ranges in section 3).
5. **Final render**, detached with a hidden window (`Start-Process -WindowStyle Hidden`): `blender -b --python shots.py -- seqmb 100 256 all`. It writes `out\<id>\<frame>.jpg`, skips frames already on disk (a stopped run resumes when started again) and keeps `progress.json`. Pause cleanly by Friday 20:00 (stop between frames, rerun the same command to resume). Stopping a running render needs Mads's own yes: plan pauses at shot boundaries instead.
6. **Plate:** `python make_plate.py` (set `FFMPEG`/`FFPROBE` to `C:\Users\madso\tools\ffmpeg\bin\...` if they're not on PATH). It must print `plate frames 1075 expected 1075`.
7. **Overlay:** `cd ..\remotion`, `npm install`, `node render.mjs Reel26Plate out\Reel26Plate.mp4` (set `CHROME` to the installed Chrome if Remotion can't find one).
8. **Sound + level:** from `reels\26-boernebillet` in Git Bash: `mkdir -p out && ffmpeg -y -i sound/mix.flac out/mix.wav`, then `bash tools/finish.sh remotion/out/Reel26Plate.mp4 out/reel-26-pro.mp4`. It levels to about -16 LUFS. Copy `reel-26-pro.mp4` to `OneDrive\Afgiftsklage\Video\reel-26-pro\` (version it: `reel-26-pro-v1.mp4`). Never overwrite an earlier version.
9. **Checks on the finished file** (moving clips, not stills): 6c (frame to frame) and YDIF mean for the whole Reel and per shot (target 3.3-4.6 overall; flag any shot above 8), no still longer than 1.5 s, no text cut off at the frame edge, captions at most 2 lines and never on the ticket's or slip's text, the "historie 26" tag only from 3.0 s, the end card shows "Læs mere på afgiftsklage.dk" with "Flere rigtige sager om kontrolafgifter · @afgiftsklage" under it, the music bed audible between lines and well under the voice, every sound on its picture (coins, printer, door, stamp).
10. **Report and stop:** commit sources locally on the worktree with author `Claude <noreply@anthropic.com>` (never Mads's name), copy the source folder (without out\ frames) to `OneDrive\Afgiftsklage\Backup\reel-26-pro-src\`, and report to the PC queue thread: file path, length, LUFS, render time, seconds per frame, the check results (6c, 6e, YDIF per shot). Write the last progress update ("Waiting for Mads's check") and stop. Don't start the next Reel's build.
11. **Speech check (cloud):** the cloud thread stages the file into the project files and runs the Whisper speech check (transcript against the script and the case facts) before Mads sees it. The PC doesn't install Whisper.

## 6b. Progress file for Mads's queue progress bar (required)
While any Reel 26 job runs, a small separate PowerShell loop beside it (never touching the render) writes `C:\Users\madso\OneDrive\Afgiftsklage\Video\render-status\current.json` every ~2 minutes (UTF-8, create the folder if missing, write to a temp file then rename):
```json
{"job":"Reel 26 Børnebilletten","stage":"Rendering shots","frames_done":0,"frames_total":1075,"shots_done":0,"shots_total":13,"started":"2027-01-01T09:10:00+01:00","updated":"2027-01-01T09:12:00+01:00","eta":null,"note":"one short line"}
```
- `stage`: Building shots | Look test | Rendering shots | Edit + sound | Done | Waiting for Mads's check.
- `frames_done`: count the .jpg files under `reels\26-boernebillet\blender\out\*\` against 1075. `shots_done`: render ids whose folder has all its frames (ranges in section 3, or `-- spans`).
- `started`/`updated`/`eta` in ISO 8601 with +01:00; `eta` from the measured seconds per frame, null before the first frames.
- When the job ends: a last update with stage "Waiting for Mads's check", then stop the loop.

## 6c. Frame-to-frame comparison pass (required before "checked")
Mads, 6 Dec 2026: "you say it's checked frame by frame, but you're not comparing frames". For the raw frames and the final mp4:
1. `python ..\..\..\pipeline3d\longform\framediff.py <mp4 or frame folder>` flags BROKEN, JUMP, FREEZE and BLACK frames, skips cuts, and writes strips (n-2 .. n+2 with changed cells outlined). Also look for things that vanish and come back, the bus doors not reaching their end pose, figures jittering, the hand or arm through the machine, the ticket or a seat.
2. Look at every flagged strip (save them to `Video\reel-26-pro\framecheck\`), fix the cause, re-render only those frames (move them out of `out\` into `out\_old\`, never delete; rerun step 5, it renders only what's missing), and repeat until clean.
3. Planned events (not errors): the slip slam at 0.1 s (a small camera jolt); the coins dropping at 6.8 s; the ticket printing in small steps at 8.3-8.8 s and taken at 9.4 s; the ticket turning red at 13.4 s; the slip coming out at 14.4-14.9 s; the push into the slip 15.0-15.5 s and out of the slip on the desk 15.5-16.2 s (the frames on both sides are paper close-ups on purpose); the tiles lighting 15.7-17.1 s; the driver's figure sinking at 18.2 s; the push into the desk ticket 19.3-19.9 s and out of the board's ticket 19.9-20.6 s; the figures hopping at 23.5 and 26.7 s; the stamp slam at 28.9 s (a small camera jolt); BARN -> VOKSEN at 31.4 s; the blur transitions round 4.3, 6.4, 9.6, 30.3 and 32.3 s; the bus pulling away from 32.6 s. Around 12.1-12.6 s his back passes close in front of the camera during the hand-over (a foreground wipe): look at it in motion and report if it reads as broken. The cloud motioncheck also flags the eased starts and stops of every camera move; those are expected.
4. Report frames compared, frames flagged, causes fixed and the final result. Only then is the cut "checked".

## 6d. End card and running number (Mads 7 Dec 2026, Reels 18-27)
Already in the Remotion overlay (never baked into Blender frames): "Flere rigtige sager om kontrolafgifter · @afgiftsklage" under "Læs mere på afgiftsklage.dk", and the small corner tag "Afgiftsklage · historie 26" from 3.0 s. Never "Sag" or "nr.". Check both in the finished file.

## 6e. Hand vs ticket check (Mads 7 Dec 2026: "Dont make the hand go through the phone")
The ticket is held in a paper pinch (`paper_hand` in shots.py, 10 Dec 2026, see 6g) that hangs off the same arm rig as Mads's phone hand: the paper card keeps the name `ph_body`, so `-- clip` tests the hand, fingers, thumb and forearm against the ticket, every figure part against the solids it touches (the machine, seats, doors), and the camera inside any mesh. The cloud run: 0 hits on all 13 ids (after lowering the ticket machine so his forearm clears it and moving the inspector's slip off his hand). A flagged frame on the PC: fix the pose, re-render those frames, run 6c again.

## 6f. Changes after Mads's preview stills (10 Dec 2026)
Mads saw 8 cloud preview stills and said yes to two camera changes (the cropped slip at the start stays): the inspector shot is now framed from beside the boy, so his head no longer fills a third of the frame as a blur; the board is filmed from higher and closer with the ticket nearer the front edge of the table, so the ticket reads about three times bigger, and the five figures stand closer together (spacing 0.32, scale 0.66) so all five fit. Cloud re-checks: cam.check OK, `-- check` 0 errors, `-- clip` 0 hits on all 13 ids, motioncheck only planned flags.

## 6g. The hand fits the ticket, not a phone (Mads 10 Dec 2026 ~20:04 CET)
Mads: "make the hand better fitted for the actual ticket, and not a phone". The phone hand wrapped four fat fingers round the card's edge. Now the hand sits under the ticket's lower corner on his right: thumb pad on the printed front over the bottom corner (it covers only the barcode's corner), index finger up the back, the other three fingers curled into a loose fist under the bottom edge; slimmer fingers (13-15 mm radius). The coins before he pays sit in the same pinch, and the machine's coins now start just above it. The wrist is where the phone hand's was, so all arm poses are unchanged. Cloud re-checks: `-- clip` 0 hits on all 13 ids, `-- check` 0 errors, motioncheck only planned flags (step-up, arm lift at the check, coins landing). Look at the hand in the first frames of `tip` and `adult`: no finger may cover "1 BARN"/"1 VOKSEN" or the price.

## 6h. Real people and real machines (Mads picked them 10 Dec 2026; pipeline3d/humans HUMANS.md, pipeline3d/props PROPS.md)
Everyone is now a MakeHuman CC0 person (shots.py `hum=1`, the default; `hum=0` brings back the pawns):
- The boy is `teen_m` (16, the case's age; env `R26_BOY=<cast name>` switches him). He holds the ticket in the pinch Mads approved, now on the real hand: thumb on the printed front, index finger behind, three fingers curled. The ticket's place is measured from his finger pads. In a real hand the ticket is a long receipt, 70 % of the old size, and the machine's coins and printed ticket match that size. He walks with the motion-capture gait and climbs the kerb and the bus steps (`ground=`), one foot at a time. His body rises with the stance foot, so it never pops onto the step.
- The driver is `driver` (dark shirt), seated (`human.sit`) at a real steering wheel with both hands on it (`hands_on`). He reaches out to take the coins. The dash was lowered and the front panel moved 12 cm so his legs fit.
- Three passengers sit on the benches (`pax_f2`, `old_f`, `pax_m2`). The seat behind the cab stays empty because it has no leg room.
- The inspector is `insp_b` with `dress_inspector(P, 'bus')` (Movia look: black jacket, yellow ID card, body camera, no logos). Two people wait at the stop (`pax_f`, `old_f`).
- The kit's two box card readers are replaced by the shared `props.pole_reader` (a grey reader on a yellow grab pole, idle screen). The driver's ticket machine has no shared prop (props has only the 1.9 m station cabinet), so it keeps its shape, 1.07 m above the floor, in the props' powder coat and brushed steel.
- Still abstract on purpose: the five board tokens and the desk token.
- Camera framings sit at real eye heights. The near bus wall is visible to the camera, because every bus camera is inside the bus.
- pipeline3d/humans is media main as of PR 23 (36c66ea). That includes this Reel's kerb fix: a planted foot keeps the floor it landed on, so the body no longer pops up onto the step. It also includes the grip fit (grasp). `human.hand_check`-style crossings of the boy's hand against his ticket (grasp.check on ph_body, every 2nd frame of the whole Reel) = 0.
PC needs (one time, before this job): `humans.blend` (~230 MB, 16 people) at `C:\Users\madso\afk-assets\humans\humans.blend` (the queue thread's asset step; source /mnt/project-files/humans/humans.blend) and the figures thread's PC smoke test (s/frame, VRAM). The props need nothing: they are procedural, and their PNGs are in the repo (no Pillow at render time). Nothing gets installed.
Cloud re-checks on this commit: `-- clip` 0 hits on every bus and street id (the hand against its own ticket, the bodies against everything), `-- check` 0 errors on all 13 ids, and motioncheck shows no POP on any person. The remaining flags are planned or desk/board events from before: tile and stamp drops, coins landing, the ticket printing, camera bridges.

- Bus reader screen (17 Dec 2026, Mads yes): it says only "Hold kortet her", no "Rejsekort" (the plastic Rejsekort ended 29 Jun 2026). `blender/tex/reader.idle.png` in the repo already has it; don't re-run tools/make_tex.py on the PC.

## 6i. Video craft (Mads's account skill video-craft, 11 Dec 2026) and joint limits (PR 27)
- Every camera move has one meaning; every other shot holds still:
  - hook: the push onto the ticket says this matters;
  - board: the push follows him in, so we're with him;
  - ticket: the hand-over to the slot means the ticket is born;
  - check: the hand-over to over his shoulder means we stand with him as she arrives;
  - adult: the push into the slip says this matters, it's the fine;
  - gone: the push into the ticket means it's the same paper, now the evidence;
  - naevn: the move out of the ticket onto the board is a reveal (who decides?);
  - vote: the hand-over down to the ticket means the verdict lands on the object.
  - driver, change, late, tip and send are composed holds.
  - Cuts fall only on a new place or time (desk, stop, bus 1, bus 2, desk, board, bus 1, stop). Don't add moves.
- Sound: `sound/mix.flac` was rebuilt in the cloud on 11 Dec with `tools/make_sound.py`.
  - The ticket has one soft signature sound, a short paper rustle, slightly varied each time. It plays when the ticket comes up in the hook, is taken from the slot, is shown to the inspector, and is read again at the end.
  - One six-note motif plays twice: plain in D minor when the ticket comes up (the question), and the same shape in F major on BARN -> VOKSEN (the answer).
  - At the stake, the ticket turning red, the music, room tone and effects dip for a breath (0.4 s) instead of a riser. The stamp has the same dip.
  - Each place's room tone starts 0.4 s before its picture (J cut).
  - Mute test with the music off: voice + effects leave no silent quarter second, except one 0.25 s word gap inside a line at 12.25 s.
  - check-mix: voice over everything else, median 17.4 dB, lowest 10.9 dB (OK).
  - The PC uses mix.flac as is.
- Figures are media main through PR 49 (06b4e83, the shoulder follows a raised or forward hand): joint limits, tighter grip, living fingers, ankles roll onto steps, living eyes (blinks, small darts), a standing weight shift and uneven breath. Living fingers stay ON for the render (human.ALIVE = 1). The boy's ticket pinch is the one hand held still, because a pinch on paper doesn't drift.
- Eyes (PR 42, `gaze()` in shots.py): every eye has a real target after the holds. At the driver the boy watches the tray while the coins go down, then looks at the driver and takes the ticket without looking at it; the driver watches the coins, then the boy's face (he never asks his age). On bus 2 the boy looks up at the inspector (he blinks on the turn) and down at the ticket when it turns red. She reads the ticket while he shows it, then looks at him. One seated man looks up at her; the others don't. At the tip the boy reads the ticket (reading blinks). Blinks and darts run on the render (don't set alive=0). The wide 24 mm board and change shots keep their lenses: faces are small or turned away there (PR 42 rule 9). The inspector's standing weight shift eases in over a second after she stops (kit PR 43 fixed the one-frame knee drop; there is no R26_QIDLE switch any more). The boy shifts his weight at the stop too; since kit PR 46-47 his step walk (ground=) keeps the weight shift, so he starts walking and steps onto the bus with no pop or dip.
- Joints: `limits.check(P)` over = 0 on every 2nd frame of the whole Reel for all six people (boy, inspector, driver, three passengers). The hand check of the boy's hand against his ticket = 0. Clip is 0 on every bus and street id.
  - The driver now holds the wheel with his own grip (`wheel_hands`). The shared lap and both-hands poses needed a wrist search on every frame, and the elbows ended up through the window.
  - The boy takes the printed ticket 6 cm further out from the slot, so it never enters the machine (PR 49's forward shoulder needed 3 cm more).
- Wrist answers: `blender/wristfix.json` (in the repo) holds each person's wrist fix per shot, solved once in the cloud (`-- wristfix`). The PC reads it and never runs the ~5 s per hand search, so frames render the same however a run is split or resumed. Don't set `R26_FIXNEW` on the PC. If the figures code changes, re-make the table in the cloud.

## 7. Rules (always)
- Animated only, never AI-generated video or images. No AI label.
- Never post, upload or book anything. Mads approves the full cut first; a cloud thread books it.
- Never type passwords, create accounts or spend money. Don't touch API keys.
- Never delete (rename instead). Never import PIL in anything Blender runs. Install nothing, sign in to nothing.
- One PC job at a time; Reels go ahead of long videos. On a failure or unclear state: stop and report, don't improvise around it.
- Facts on screen stay as in the approved script: Movia, bus, 16 years old, child ticket 12 kr., adult ticket 24 kr., ticket bought 14:13, control 27 minutes later, 1.000 kr., complaint after 25 days (Movia's deadline 14 days), board 3-2, FASTHOLDT, 1.000 kr. + 100 kr. rykkergebyr. No names.

## 11. Brief checklist (BRIEF-CHECKLIST.md, 10 Dec 2026)
| Line | Where it is covered |
|---|---|
| Cycles pro look, OPTIX, no look.missing, assets in afk-assets | 2, 5.2 |
| Megascans pavement (mega=1), log shows look.mega | 2, 5.2 (street shots board + send) |
| Camera presets + Cutroom from main (PR 19); same place = one eased move; cuts only on place/time; camera-made transitions are planned | 4, 6c.3 (shots.py uses cam.py; the music bed comes from Cutroom's score) |
| Mads's hand (hand.py v2.1); per-frame hand/forearm vs object check | 1, 6e (the ticket is the hand's object; 0 hits in the cloud) |
| Real-world look (dim screens, real glass) | the bus windows and cab glass are glass; the till is a small dim display |
| End card + follow line, "historie 26" from 3.0 s, overlays; captions max 2 lines, never on the case paper's text | 2, 5.9, 6d |
| Narrator in front | 2 (check-mix passed), 5.9 |
| Calm music bed, ducked well under the voice | 2 (in sound/mix.flac, made in the cloud), 5.9 |
| Plate from a numbered hard-linked sequence at -framerate 30, prints N/N | 2, 5.6 (1075/1075) |
| Smoke test (s/still + full estimate) and `-- check` 0 errors before the full render | 5.2-5.4 |
| framediff + YDIF per shot with the strips looked at; Whisper speech check | 5.9, 6c, 5.11 |
| Resumable; long renders detached and hidden; progress file every ~2 min | 5.5, 6b |
| Never delete, no PIL, install nothing, sign in to nothing; worktree | 5.1, 7 |
| One job at a time, Reels first, pause by Fri 20:00 | 1, 5.5, 7 |
| Stopping a running render needs Mads's yes; pauses at shot boundaries | 5.4, 5.5 |
| Outputs under OneDrive\Afgiftsklage\Video\<job>\ with version numbers | 5.8 |
