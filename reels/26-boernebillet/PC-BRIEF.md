# Reel 26 "Børnebilletten": PC brief (pro look, Blender Cycles on "madsifr")

Self-contained: the PC can't read the project's memory, so every rule it needs is in this file. Checked against
`/mnt/project-files/pc-queue/BRIEF-CHECKLIST.md` (10 Dec 2026), line by line in section 11.

## 1. What this is and what's already decided
- Gap Reel 26, slot Sat 2 Jan 2027 19:00 (IG, FB, YouTube). Bus, Movia, 1.000 kr. + 100 kr. rykkergebyr, Ankenævnet decision 25-0345 (upheld 3-2). The driver sold a 16-year-old a child ticket ("1 BARN"); the board said the passenger should have checked the ticket.
- Mads approved the script on 3 Dec 2026. Cut 1 (cloud three.js, 3 Dec) was never booked. Mads, 10 Dec 2026: every video made before the recent method changes waits for a Blender rebuild in the PC queue. This brief is that rebuild.
- 22 Dec 2026, Mads said yes to every change in the video review: a new opening ("Du viser din billet i kontrollen. Tusind kroner. Chaufføren solgte dig den selv.") over a new first shot in the second bus, and line 11 now says "Sagen ender i Ankenævnet for Bus, Tog og Metro." Both come from one new Isabella take, cut into the edit at natural speed: 17 lines, 36.23 s, 1,087 frames. See 6j.
- The scene is already built, framed and checked in the cloud (`reels/26-boernebillet/blender/shots.py`) on the long-video kit (`pipeline3d/longform/lkit.py`) with the shared real people (`pipeline3d/humans`, see 6h) and the camera presets from `pipeline3d/blender/cam.py`. The PC job is: smoke test, checks, the final Cycles render, the plate, the Remotion overlay, the finished file and its checks.
- ONE PICTURE: the paper ticket "1 BARN" is the case object. He holds it up to the inspector in frame one (it turns red on "1.000", she has the slip in her hand), prints from the driver's machine, is held up to the inspector (turns red), lies on the desk for the 25 days, lies in the middle of the board's table and gets the stamp FASTHOLDT 3-2, and in the tip it is read again (BARN becomes VOKSEN).
- Runs only when the PC queue thread hands over the turn, in slot order (Reels 20-25 first), one Reel at a time. Weekdays only.

## 2. Files
Branch `claude/project-thread-htbk2x` of `afgiftsklage/afgiftsklage-media`, its newest commit (28 Dec: collars, sleeves, the inspector's grip, coins and desk repaired, see 6m; then his resting arm and the inspector's cuff, see 6n; then his reach at the driver, see 6o, and the inspector's ID card, see 6p; then the taken ticket and the stamp, see 6q; then the detailed bus in the two outside shots, see 6r, and the new seats inside, see 6s, and the steering wheel, see 6t; built on 08c1197, the kit still pinned to media main 84ec324). Never render 6183b1b or anything older, and nothing from `claude/project-thread-xudo17`: that one has a black frame at 9.9 s.
- `reels/26-boernebillet/blender/shots.py`: the 13 render ids (8 camera shots). `tex/` holds the slip, the three ticket faces (barn, red, voksen), the two till screens, the stamp, the stop sign and the bus reader screen as PNGs (made in the cloud by `tools/make_tex.py`; the PC never runs it).
- `reels/26-boernebillet/blender/make_plate.py`: joins the rendered frames into `remotion/public/plate.mp4` from one numbered, hard-linked image sequence read at `-framerate 30`.
- `reels/26-boernebillet/remotion/`: composition `Reel26Plate` = the plate + captions (never more than 2 lines), chips, rewind, the tag "Ægte sag fra Ankenævnet", "Afgiftsklage · historie 26" from 3.0 s, the end card, the grade. (`Reel26Test` is a cloud check on a slideshow of test stills; ignore it.)
- `reels/26-boernebillet/sound/mix.flac`: the finished mix (Isabella in front, ElevenLabs effects, a calm code-made music bed ducked to 32 % under the voice). Timings match the picture, so it is used as is. Voice-in-front check passed in the cloud (22 Dec rebuild: median 18.0 dB, lowest 11.2 dB; see 6j).
- Assets: already on the PC in `C:\Users\madso\afk-assets` (never fetch them again). look.py finds them as `<repo>\..\afk-assets`, so the worktree must sit directly in `C:\Users\madso\` (or set `AFK_ASSETS=C:\Users\madso\afk-assets`). The Megascans pavement scan (`afk-assets\megascans\pave\`) is only on the PC.

## 3. Shot list (30 fps, 1080x1920, 1,087 frames)
| id | frames | time | picture |
|---|---|---|---|
| hook | 0-138 | 0.00-4.63 | the second bus, over his right shoulder (his head out of frame): he holds the ticket up to the inspector, it turns red on "1.000", the slip in her hand; one slow push; the rewind |
| board | 139-201 | 4.63-6.72 | the bus stop (Megascans pavement): he walks to the kerb and steps up into the bus; one push |
| driver | 202-255 | 6.72-8.52 | in the bus from the aisle: he gives the coins, the driver behind his glass doesn't ask |
| ticket | 256-296 | 8.52-9.90 | no cut: the camera hands over to the machine's slot; the till says "1 BARN 12,00 kr.", the ticket prints and he takes it |
| change | 297-329 | 9.90-10.99 | the second bus, from inside at the rear: the middle door opens, he steps in |
| check | 330-403 | 10.99-13.48 | same camera: the street races past (27 minutes), the inspector walks down from the front; the camera hands over to over his shoulder |
| adult | 404-474 | 13.48-15.82 | over his shoulder: the ticket held up, it turns red on "16"; she raises the slip in her hand; the camera pushes into the slip |
| late | 475-549 | 15.82-18.34 | out of the slip onto the desk: 25 tiles light (1-14 amber, 15-25 red) |
| gone | 550-605 | 18.34-20.21 | same camera: the driver's small figure fades and sinks; push into the ticket on the desk |
| naevn | 606-710 | 20.21-23.71 | out of the ticket onto the board's table: five figures behind it light up |
| vote | 711-919 | 23.71-30.66 | same camera: two turn blue-white, three turn red; the camera hands over down to the ticket; the stamp FASTHOLDT 3-2 slams on it |
| tip | 920-980 | 30.66-32.69 | the first bus again, over his right shoulder: he reads the ticket; BARN becomes VOKSEN (green), the till too |
| send | 981-1086 | 32.69-36.23 | the stop from across the road: the bus pulls away; the end card comes up (overlay) |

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
1. **Checkout.** New worktree, never switching the branch of the main repo: `cd C:\Users\madso\afgiftsklage-media`, `git fetch origin claude/project-thread-htbk2x`, `git worktree add C:\Users\madso\afgiftsklage-media-r26 FETCH_HEAD`.
2. **Smoke test** (stills at final settings, with the fast set from step 5 in the environment: `SEQMB_PNGCOMP=0 SPEED_LIGHTTREE=0 SPEED_DENOISE_GPU=1 SEQMB_SUB=2`): `blender -b --python shots.py -- still 100 256 hook@2.6 board@5.8 driver@7.4 ticket@9.4 check@12.6 adult@14.9 late@17.5 vote@28.5 tip@31.6 send@34.5 change@9.9 late@15.834 naevn@20.2`. There is no "STEADY on" line any more (6m). The last three are the first frames after a cut (6k): change@9.9 must show the bus (blurred, not black), late@15.834 and naevn@20.2 must be filled with light paper (not grey or brown). The console must say `SUBS on: rays and joints count for the motion blur`. That is every shot with a face and every bus interior (the kit's cabin light changed in PR 67, so look at the bus shots: say so if one is too dark). Then open `log_still.json`: `look.speed` must show `use_light_tree: False` and `denoising_use_gpu: True`; `look.device` must be OPTIX (or CUDA); no `look.missing`; no `EXC`; `look.mega` must list `pave:megascans\pave@...` (the kerb stays Poly Haven, so `mega_polyhaven: ['kerb']` is expected). Search the console output for `Error in bpy.app.handlers` (in still mode a pose error is only printed and the frame renders with the previous pose). Any of these: stop and report. Report seconds per still. Copy the stills to `OneDrive\Afgiftsklage\Video\reel-26-pro\tests\`.
3. **Dry-run checks** (no rendering): `-- check 10 1 all` must print `CHECK 0 distinct errors`. `-- clip 10 1 all` must print `CLIP <id> 0` for all 13 ids (see 6e; results in `clip.json`). `-- motion 25 4 all`, then `python ..\..\..\pipeline3d\longform\motioncheck.py motion`: compare with the planned flags in 6c and 6j. Anything new: stop and report.
4. **Estimate** from step 2: 1,087 frames x seconds per frame (seqmb splits the 256 samples over the sub-frames, so expect roughly the still time per frame, more on fast frames). With the fast set, earlier Reels ran about 3.5x faster than the 50-100 s/frame of the normal settings, so expect very roughly 5-10 hours; the smoke test decides. Report the estimate before starting. Plan any pause at a shot boundary (frame ranges in section 3).
5. **Final render**, detached with a hidden window (`Start-Process -WindowStyle Hidden`), with the fast set in the environment (pipeline3d/blender/LOOK.md "Speed pass"; Mads saw no difference side by side): `SEQMB_PNGCOMP=0 SPEED_LIGHTTREE=0 SPEED_DENOISE_GPU=1 SEQMB_SUB=2`, then `blender -b --python shots.py -- seqmb 100 256 all`. The run log's `look.speed` must show `use_light_tree: False` and `denoising_use_gpu: True`; if it is empty, stop and report. Don't set `DA_SUBS`; leave `SEQMB_MAX` alone (24). This Reel's kit is older than `LKIT_EXPECT` and the sentinel mode, so neither applies: the smoke stills and the log lines in step 2 are the gate. `SEQMB_SUB=2` can show stepped copies of a fast edge inside the motion blur: look for it in the 6c strips at the camera moves. It writes `out\<id>\<frame>.jpg`, skips frames already on disk (a stopped run resumes when started again) and keeps `progress.json`. Pause cleanly by Friday 20:00 (stop between frames, rerun the same command to resume). Stopping a running render needs Mads's own yes: plan pauses at shot boundaries instead.
6. **Plate:** `python make_plate.py` (set `FFMPEG`/`FFPROBE` to `C:\Users\madso\tools\ffmpeg\bin\...` if they're not on PATH). It must print `plate frames 1087 expected 1087`.
7. **Overlay:** `cd ..\remotion`, `npm install`, `node render.mjs Reel26Plate out\Reel26Plate.mp4` (set `CHROME` to the installed Chrome if Remotion can't find one).
8. **Sound + level:** from `reels\26-boernebillet` in Git Bash: `mkdir -p out && ffmpeg -y -i sound/mix.flac out/mix.wav`, then `bash tools/finish.sh remotion/out/Reel26Plate.mp4 out/reel-26-pro.mp4`. It levels to about -16 LUFS. Copy `reel-26-pro.mp4` to `OneDrive\Afgiftsklage\Video\reel-26-pro\` (version it: `reel-26-pro-v1.mp4`). Never overwrite an earlier version.
9. **Checks on the finished file** (moving clips, not stills): 6c (frame to frame) and YDIF mean for the whole Reel and per shot (target 3.3-4.6 overall; flag any shot above 8), no still longer than 1.5 s, no text cut off at the frame edge, captions at most 2 lines and never on the ticket's or slip's text, the "historie 26" tag only from 3.0 s, the end card shows "Læs mere på afgiftsklage.dk" with "Flere rigtige sager om kontrolafgifter · @afgiftsklage" under it, the music bed audible between lines and well under the voice, every sound on its picture (coins, printer, door, stamp).
10. **Report and stop:** commit sources locally on the worktree with author `Claude <noreply@anthropic.com>` (never Mads's name), copy the source folder (without out\ frames) to `OneDrive\Afgiftsklage\Backup\reel-26-pro-src\`, and report to the PC queue thread: file path, length, LUFS, render time, seconds per frame, the check results (6c, 6e, YDIF per shot). Write the last progress update ("Waiting for Mads's check") and stop. Don't start the next Reel's build.
11. **Speech check (cloud):** the cloud thread stages the file into the project files and runs the Whisper speech check (transcript against the script and the case facts) before Mads sees it. The PC doesn't install Whisper.

## 6b. Progress file for Mads's queue progress bar (required)
While any Reel 26 job runs, a small separate PowerShell loop beside it (never touching the render) writes `C:\Users\madso\OneDrive\Afgiftsklage\Video\render-status\current.json` every ~2 minutes (UTF-8, create the folder if missing, write to a temp file then rename):
```json
{"job":"Reel 26 Børnebilletten","stage":"Rendering shots","frames_done":0,"frames_total":1087,"shots_done":0,"shots_total":13,"started":"2027-01-01T09:10:00+01:00","updated":"2027-01-01T09:12:00+01:00","eta":null,"note":"one short line"}
```
- `stage`: Building shots | Look test | Rendering shots | Edit + sound | Done | Waiting for Mads's check.
- `frames_done`: count the .jpg files under `reels\26-boernebillet\blender\out\*\` against 1087. `shots_done`: render ids whose folder has all its frames (ranges in section 3, or `-- spans`).
- `started`/`updated`/`eta` in ISO 8601 with +01:00; `eta` from the measured seconds per frame, null before the first frames.
- When the job ends: a last update with stage "Waiting for Mads's check", then stop the loop.

## 6c. Frame-to-frame comparison pass (required before "checked")
Mads, 6 Dec 2026: "you say it's checked frame by frame, but you're not comparing frames". For the raw frames and the final mp4:
1. `python ..\..\..\pipeline3d\longform\framediff.py <mp4 or frame folder>` flags BROKEN, JUMP, FREEZE and BLACK frames, skips cuts, and writes strips (n-2 .. n+2 with changed cells outlined). Also look for things that vanish and come back, the bus doors not reaching their end pose, figures jittering, the hand or arm through the machine, the ticket or a seat.
2. Look at every flagged strip (save them to `Video\reel-26-pro\framecheck\`), fix the cause, re-render only those frames (move them out of `out\` into `out\_old\`, never delete; rerun step 5, it renders only what's missing), and repeat until clean.
3. Planned events (not errors; times from the 22 Dec timeline): in the hook the ticket comes up at 0.2-0.7 s, turns red at 2.0 s and the slip rises in her hand at 1.7-2.3 s; the rewind from 4.4 s; the coins dropping at 7.1 s; the ticket printing in small steps at 8.6-9.1 s and taken at 9.7 s; the ticket turning red at 13.7 s; the slip rising in her hand at 14.3-14.9 s; the push into the slip 15.3-15.8 s and out of the slip on the desk 15.8-16.5 s (the frames on both sides are paper close-ups on purpose); the tiles lighting 16.0-17.4 s; the driver's figure sinking at 18.5 s; the push into the desk ticket 19.6-20.2 s and out of the board's ticket 20.2-20.9 s; the figures hopping at 23.8 and 27.1 s; the stamp slam at 29.3 s (a small camera jolt); BARN -> VOKSEN at 31.8 s; the blur transitions round 4.6, 6.7, 9.9, 30.7 and 32.7 s; the bus pulling away from 33.0 s. Around 12.4-12.9 s his back passes close in front of the camera during the hand-over (a foreground wipe): look at it in motion and report if it reads as broken. The cloud motioncheck also flags the eased starts and stops of every camera move; those are expected.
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
  - hook: the slow push towards the ticket and the slip says this matters (the stake, before the rewind);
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
  - The ticket has one soft signature sound, a short paper rustle, slightly varied each time. It plays when he holds it up in the hook, is taken from the slot, is shown to the inspector, and is read again at the end.
  - One six-note motif plays twice: plain in D minor when the ticket comes up (the question), and the same shape in F major on BARN -> VOKSEN (the answer).
  - At the stake, the ticket turning red, the music, room tone and effects dip for a breath (0.4 s) instead of a riser. The stamp has the same dip.
  - Each place's room tone starts 0.4 s before its picture (J cut).
  - Mute test with the music off: voice + effects leave no silent quarter second, except one 0.25 s word gap inside a line at 12.25 s.
  - check-mix: voice over everything else, median 17.4 dB, lowest 10.9 dB (OK).
  - The PC uses mix.flac as is.
- Figures are media main through PR 67 (84ec324, pinned for all waiting videos on 22 Dec; see 6j): joint limits, tighter grip, living fingers, ankles roll onto steps, living eyes (blinks, small darts), a standing weight shift and uneven breath. Living fingers stay ON for the render (human.ALIVE = 1). The boy's ticket pinch is the one hand held still, because a pinch on paper doesn't drift.
- Eyes (PR 42, `gaze()` in shots.py): every eye has a real target after the holds. At the driver the boy watches the tray while the coins go down, then looks at the driver and takes the ticket without looking at it; the driver watches the coins, then the boy's face (he never asks his age). On bus 2 the boy looks up at the inspector (he blinks on the turn) and down at the ticket when it turns red. She reads the ticket while he shows it, then looks at him. One seated man looks up at her; the others don't. At the tip the boy reads the ticket (reading blinks). Blinks and darts run on the render (don't set alive=0). The wide 24 mm board and change shots keep their lenses: faces are small or turned away there (PR 42 rule 9). The inspector's standing weight shift eases in over a second after she stops (kit PR 43 fixed the one-frame knee drop; there is no R26_QIDLE switch any more). The boy shifts his weight at the stop too; since kit PR 46-47 his step walk (ground=) keeps the weight shift, so he starts walking and steps onto the bus with no pop or dip.
- Joints: `limits.check(P)` over = 0 on every 2nd frame of the whole Reel for all six people (boy, inspector, driver, three passengers). The hand check of the boy's hand against his ticket = 0, and of the inspector's left hand against her slip = 0 (cloud, 22 Dec: limits 0, hands 0; the hook and the bus 2 check re-run on every frame after the wrist blend, also 0). Clip is 0 on every bus and street id.
  - The driver now holds the wheel with his own grip (`wheel_hands`). The shared lap and both-hands poses needed a wrist search on every frame, and the elbows ended up through the window.
  - The boy takes the printed ticket 6 cm further out from the slot, so it never enters the machine (PR 49's forward shoulder needed 3 cm more).
- Wrist answers: `blender/wristfix.json` (in the repo) holds each person's wrist fix per shot, solved once in the cloud (`-- wristfix`). The PC reads it and never runs the ~5 s per hand search, so frames render the same however a run is split or resumed. Don't set `R26_FIXNEW` on the PC. If the figures code changes, re-make the table in the cloud.

## 6j. Changes of 22 Dec 2026 (Mads: yes to all changes in the video review)
- Words: new opening (hook1-3) and "Ankenævnet for Bus, Tog og Metro" in line 11, from one new Isabella take (`vo/vo_raw2.mp3`, cut in by `tools/edit_vo.py`). Timings, captions, cues and `sound/mix.flac` are rebuilt from it. Whisper in the cloud hears every word of the new lines.
- Picture: the hook is the check in the second bus as a flash-forward (`pose_bus2` on its own clock), no longer the dark desk. The desk set is still used by late and gone.
- The slip is in the inspector's left hand now (shared `add_card`/`hold_card`), printed on both sides so the camera always reads "KONTROLAFGIFT 1.000 kr." Its hand has two wrist answers in `wristfix.json` (rest and held up), blended while she raises it. The boy's ticket hand works the same way in the hook, change, check and adult shots (the cloud motion check found a one-frame wrist kink as he lifted the ticket; the blend removed it). The slip shows the real dates from the decision (issued 30.06.2025, pay by 14.07.2025), no placeholder bars.
- adult is framed so the inspector's face sits below the captions and the slip is fully in frame; the camera exit goes into the slip in her hand. The overlay uses a neutral dark scrim in the bus (not the sky's blue); the 25-days chips are inside the safe zone; the adult chip sits above the ticket.
- Sound: the hook starts on the bus's room tone with the ticket rustle; on "1.000" a small blip and a dip, no boom. Fewer booms overall (the stamp keeps one). Mute test leaves two 0.25 s gaps (27.75 s inside "Tre siger: ...", 30.5 s after "Du taber."), both covered by the music.
- Kit: media main 84ec324 (PR 67): lit eyes, cloth and hair shading, bus glass that lets light in, the cabin lit by its ceiling strips. Cloud checks on this commit: camcheck OK, `-- check` 0 errors, clip 0 on all 13 ids, limits 0, hand checks 0 (the boy's ticket, the inspector's slip), motion: no new pops; the flags left are the planned ones (coins and ticket printing in driver/ticket, the hook's blur exit at 4.1 s, the camera handovers in ticket and tip).

## 6k. Changes of 24 Dec 2026 (found while checking two faults from the Danish long video)
- Motion blur: `blender/subs.py` (from the Danish long video, da8b5c0) counts the steps from what the picture shows. Before, frame 605 (the dive into the ticket) got 2 steps where 24 are needed and showed its text twice, and his hand reaching for the ticket (286-288) got 2 where 5-14 are needed. Small props that move alone (coins, day tiles, the board figures' hops) and the street racing past outside the bus windows (339-360; frames 342, 348 and 355 got 2-5 steps, now 24) count by themselves. It also carries media main's cut test (PR 82), so a fast camera turn is not taken for a cut.
- Camera cuts: they now fall on the same whole frame as the change of set. Before, frame 297 (9.9 s) was black and frame 606 (20.2 s) showed an empty table.
- Lens: at the closest point of the two dives (within 0.15 s of 15.83 s and 20.2 s) the lens may come within 1 cm of the paper. The normal 10 cm limit cut the paper away there.
- The seated passenger on the left in the second bus (`pax_f2`): the strip of skin with holes between T-shirt and trousers is closed (`blender/waist.py`, from the English long video).
- People on the seats were measured from every bus camera: backs 0-5 degrees from upright, knees in front of the cushion, hands on the lap. No change needed.
- Words, timings, captions, overlay and sound are unchanged.

## 6l. Changes of 26 Dec 2026 (shaking and flicker)
- Shaking: the inspector's left hand spun round in one frame at 62 (2.07 s) and 440 (14.67 s), and the left thumb shook in 302-329, 333-397 and 404-474. Since 28 Dec he holds the slip in another way (6m) and nothing shakes any more, so `blender/steady.json` is gone and no "STEADY on" line is printed.
- Camera: the whole picture jumped 5 px at 124 and 21 px at 284 where a transition took over from a shot. Repaired in `pipeline3d/blender/cam.py`.
- Bus doorway (board): the floor flipped between lighter and darker from frame to frame because two faces lay in exactly the same place. Floor up 3 mm, the dark strip at the side and the window posts moved 3 mm apart (`steady_doorway` in shots.py).
- Houses outside the bus windows stand 3 cm behind each other, so two fronts never share one plane.
- Look at: 60-66 and 436-444 (the hand turns over smoothly with the slip), 283-285 (no jump), 175-195 (doorway floor stays the same grey, dark strip on the left wall stays in place).

## 6m. Changes of 28 Dec 2026 (what the PC's 13 test pictures of 1a9308c showed)
- Collars and sleeves: `blender/skinfill.py` (media main's `human.fill_openings` / `fill_neck`, copied because this kit is older) shows the skin inside the collar and the cuffs of every person. No dark gap or jagged edge at the necks, no black hole in the inspector's sleeve.
- The inspector's left hand: he pinches the slip between thumb (behind) and index finger (in front, on the empty lower corner). All print stays readable, and the slip is where it was in the picture, so the camera's dive into it is the same.
- Coins: all three land flat on the tray, side by side, at one height.
- Desk (late): the wavy edges were jumps in the wood pattern. It is now fine, straight grain.
- `shots.py` puts its own folder on Python's path before `import subs`, so Blender on the PC finds subs.py, waist.py and skinfill.py.
- The log must print "SUBS on: rays and joints count for the motion blur". It no longer prints a "STEADY on" line. If it does, an old `steady.json` is lying in the blender folder: stop and report.
- New stills first (step 2, all 13). Look at: hook@2.6 and adult@14.9 (thumb behind and finger in front of the slip, neck and sleeve closed), check@12.6, board@5.8 and driver@7.4 (his collar), ticket@9.4 (coins), late@17.5 (desk).
- Render every frame new: nothing from 1a9308c can be kept.
- Words, timings, captions, overlay and sound are unchanged.

## 6n. Later on 28 Dec 2026 (what the 13 test pictures of 83c03d2 showed)
- The boy's right arm (bus 2): at rest his hand sits 12 cm further forward and 20 cm further out, so the elbow hangs beside his body instead of in front of his back, and his ticket shows beside him from behind (`HOLD_OUT` in shots.py; new wrist answers in `wristfix.json`). Held up, the ticket is where it was.
- The inspector's cuffs: the jacket's lining is drawn in to the wrist and has one dark colour (`skinfill.close_cuffs`). The black gap and the light blue patch (a wrong bit of the jacket's picture, no shirt) are gone.
- The inspector's blink at 14.8 s: shut for 3-4 frames, a normal blink. It stays.
- Poses changed in hook, change, check and adult. All other ids are as in 83c03d2. New stills: hook@0.0 hook@2.6 change@9.9 check@12.6 adult@14.9.
- Words, timings, captions, overlay and sound are unchanged.

## 6o. Last on 28 Dec 2026 (what the motion check flagged in driver and ticket)
- Paying (6.83 and 7.53 s): his arm locked straight and the elbow jumped 7-8 cm in one frame as it began to bend. The reach now eases in short of a straight arm (`soft_reach` in shots.py).
- Taking the ticket (9.3-9.7 s): his fingers stopped 19 cm short and the ticket jumped into them. He now comes 26 cm closer while only his hand is in the picture, and his fingers are at the ticket's corner when he takes it (291/292).
- Planned, not errors: the coins at 7.2-7.4 s; the start of the camera's hand-over to the machine at 7.87 s (his whole body moves in the picture, feet too); the camera coming out of the ticket at 20.2-20.4 s; `bld.017` at 20.77 s is a house far outside the picture.
- Poses changed in driver and ticket only. New stills: driver@7.1 driver@7.4 ticket@9.4 ticket@9.6 ticket@9.75.
- Words, timings, captions, overlay and sound are unchanged.

## 6p. 29 Dec 2026: the inspector's ID card
- The kit hangs her yellow ID card by its middle, so the lower corner by the lapel sank 9 mm into the jacket and looked torn off in steps. `skinfill.hang_card` moves it 4.5 mm out, swings its foot 5 degrees out and turns it 9 degrees along the chest.
- Measured on every second frame of hook, change, check and adult: the whole card is at least 1 mm clear of the jacket. The jacket moves less than 1 mm under the lower corner.
- Nothing else changed, and no pose did. New stills: hook@0.0 hook@2.6 check@12.6 adult@14.9.

## 6q. 29 Dec 2026, after plate v1 (4f8090a): only ticket (256-296) and vote (711-919) are rendered again
- Every other frame of the 4f8090a plate stays; its code and pictures are the same here.
- ticket: at 9.73 s the ticket snapped from hanging to slanted in one frame. The printed ticket itself now goes with his fingers at the angle it hangs, he pulls it down out of the slot, and it swings over until the cut. He also stands a little further to the side, so the machine stays in view (TAKE_IN, TAKE_AT, TAKE_PIN in shots.py).
- vote: the stamp FASTHOLDT 3-2 stood almost upright across the print in pale pink. It is now dark red ink in two lines (it still comes down from 1.7 times its size, 876-879), nearly level, over the small print; "1 BARN" stays readable above it (new `tex/stamp.png`, no glow on it; the red flash at the hit is a little weaker).
- Planned motion flags: ticket 9.43 s (his hand sets off, outside the picture) and 9.73 s (he takes the ticket).
- Look at: 286-296 in motion (no jump), ticket@9.6 ticket@9.75 ticket@9.85, vote@29.2 vote@29.4 vote@30.2.

## 6r. 29 Dec 2026, after plate v2 (Mads watched the finished video: the yellow bus is not the same level of detail everywhere): only board (139-201) and send (981-1086) are rendered again
- Every other frame of plate v2 stays, also the six frames 855-860 from plate v1. Files changed: `blender/shots.py` (the street set only), `blender/subs.py` (the wheels count for the blur steps), new `blender/busout.py`, `blender/busx.py`, `blender/cabin.py`.
- **No new asset to fetch.** The detailed bus is `pipeline3d/assets/public/kit/bus.glb`, already in the repo. busx.py and cabin.py are copies from media main f22f392 (cabin.py: one line, the seat colour), kept in this Reel's folder. The kit stays pinned to 84ec324. Do NOT put `glbbus=1`, `busx=1` or `seats=1` on the command line: busout.py switches the bus on for these two shots only.
- What is new: the box bus with an empty room behind the door is replaced by the detailed bus (glazed doors, real windows, wheels, lamps, mirrors) with a real cabin: the blue seats, the three seated passengers, the driver and the ticket machine of the bus shots. One step up instead of two, because this bus has a low floor (0.40 m).
- Render: `SEQMB_PNGCOMP=0 SPEED_LIGHTTREE=0 SPEED_DENOISE_GPU=1 SEQMB_SUB=2`, then `blender -b --python shots.py -- seqmb 100 256 board send` (move the old frames of these two ids away first, never delete them). The log must say `SUBS on`, `BUSOUT dash vertices moved 48` and one line `BUSOUT hair`. Then the plate as in step 6.
- Checks in the cloud: CHECK 0, camera inside nothing, JITTER 0 in both shots. CLIP is NOT 0 here, and that is meant: thighs on a seat cushion (`pax_*`, `old_f` against `s_pad.*`), the driver on his seat and his shoe by the dash (`driver.*` against `interior`), and the boy's sole on the bus floor (`teen_m.shoes05` against `body`, from 6.4 s). Anything else is new: stop and report.
- Planned motion flags: none of these two shots is on the list.
- After the queue thread's look (29 Dec, evening): the ticket machine's screen is dark in both shots, so "1 BARN" shows for the first time in the close-up; the driver's hair no longer shines grey; the bus floor is as dark as in the bus shots; the seats' flecks are quieter. The wall behind the driver stays off-white: the yellow in `driver` is the panel under the windscreen.
- Stills to look at first: board@4.9 board@5.93 board@6.45 send@33.0 send@33.5 send@34.6. Look for: the driver once (not twice) behind the glass, passengers sitting IN their seats with their heads in the windows, the driver's hands at the wheel, no black panes, the ground as light as in plate v2.
- Look at in motion: his step from the kerb into the bus (6.0-6.3 s), the wheels rolling (33.5-35.5 s), and the joins 138/139, 201/202 and 980/981 (each side is blurred, so the new bus must melt into the shot beside it like the old one did).

## 6s. 29 Dec 2026, evening: new seats inside the bus too (Mads: "Yes, new seats inside too", 21:50 Danish time): hook (0-138), change (297-329), check (330-403), adult (404-474) and tip (920-980) are rendered again, besides board and send (6r)
- Why: next to the detailed bus from outside, the plain block seats inside looked too simple. `blender/inseats.py` (new) puts the same modelled seats in their places: same spots, cushions at the old height, so nobody moves. `SEATS_IN` in shots.py is on by default now; no flag is needed.
- tip: the driver sat on a plain blue drum, visible under the ticket machine; now a black seat like the one seen from outside.
- 378 frames. The other ids stay from plate v2: driver, ticket, late, gone, naevn and vote (none of the new parts in the picture). No new asset. board and send are the same as in 7481ba3, so frames already rendered on it stay.
- Render: same environment, `blender -b --python shots.py -- seqmb 100 256 hook change check adult tip`, one id per process as usual, the old frames moved away first. The log must say `INSEATS: 14 box parts away, 7 seats in` and `INSEATS: the driver sits on a black seat`.
- Checks in the cloud: CHECK 0, CLIP 0 in all five ids. Planned motion flags are the same as in 6o.
- 30 Dec: the contact check found the driver's trousers against `cs_pad` in 297 when change was checked right after another shot. That was the check, not the picture: on the first frame of a shot the people still had the bus sway of the shot before. `clip` now poses that first frame twice, as the render always does (in subs.py). `CLIP_STEP=1` looks at every frame (default 2, as before). Every frame of hook, change, check, adult and tip: 0. The figures, seats and pictures are the same as in 5d4b57d, so its test pictures stay valid.
- Stills to look at first: hook@1.0 hook@3.6 change@10.6 check@11.2 check@13.2 adult@15.0 tip@31.0 tip@32.3. Look for: passengers ON their cushions, no blue block left over, the yellow grab loops not in front of the ticket or the slip.
- Joins to look at: 138/139, 296/297, 474/475, 919/920 and 980/981.

## 6t. 30 Dec 2026, after plate v3: only board (139-201) and driver (202-255) are rendered again, 117 frames
- board: the driver held his hands up without a steering wheel (5.9-6.6 s). busout.py now builds the same wheel and column as inside, 7 cm higher, so the rim clears his legs; his hands move up with it. The log must say `BUSOUT steering wheel in`.
- driver: at 8.1-8.2 s (243-248) his seat was still the old blue drum, because these frames came from plate v2. Nothing changed in the code for it: the black seat of 6s was already there. Render the whole id.
- All other frames of plate v3 stay (send too: the wheel would show there only as a faint line behind the windscreen, about 30 px wide).
- Checks in the cloud, every frame (`CLIP_STEP=1`): driver 0; board only the contacts listed in 6r, the wheel touches nothing but his hands.
- Stills to look at first: board@6.1 board@6.45 driver@8.17 driver@8.4. Joins: 138/139, 201/202 and 255/256.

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
| Real people (pipeline3d/humans, pinned 84ec324); grip fits the object (paper pinch for the ticket, card hold for the slip); per-frame hand vs object check and limits.check = 0 | 6e, 6h, 6i, 6j |
| Real-world look (dim screens, real glass) | the bus windows and cab glass are glass; the till is a small dim display |
| End card + follow line, "historie 26" from 3.0 s, overlays; captions max 2 lines, never on the case paper's text | 2, 5.9, 6d |
| Narrator in front | 2 (check-mix passed), 5.9 |
| Calm music bed, ducked well under the voice | 2 (in sound/mix.flac, made in the cloud), 5.9 |
| Plate from a numbered hard-linked sequence at -framerate 30, prints N/N | 2, 5.6 (1087/1087) |
| Smoke test (s/still + full estimate) and `-- check` 0 errors before the full render | 5.2-5.4 |
| framediff + YDIF per shot with the strips looked at; Whisper speech check | 5.9, 6c, 5.11 |
| Resumable; long renders detached and hidden; progress file every ~2 min | 5.5, 6b |
| Fast set SEQMB_PNGCOMP=0 SPEED_LIGHTTREE=0 SPEED_DENOISE_GPU=1 SEQMB_SUB=2, `look.speed` checked in the log | 5.2, 5.5 |
| Captions never over a face or the case paper's text; text inside y 250-1520 | 6j (adult re-framed; stills checked in the cloud) |
| Never delete, no PIL, install nothing, sign in to nothing; worktree | 5.1, 7 |
| One job at a time, Reels first, pause by Fri 20:00 | 1, 5.5, 7 |
| Stopping a running render needs Mads's yes; pauses at shot boundaries | 5.4, 5.5 |
| Outputs under OneDrive\Afgiftsklage\Video\<job>\ with version numbers | 5.8 |
