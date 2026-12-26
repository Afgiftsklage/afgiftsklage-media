# Reel "Hvad må en kontrollør?": PC brief (plate only, Blender Cycles on "madsifr")

Self-contained: the PC can't read the project's memory, so every rule it needs is in this file.

## 1. What this is and what is decided
- A case Reel for afgiftsklage.dk. Script A, approved by Mads on 22 Dec 2026 ("yes", 19:55 CET) together with one
  Isabella voice take and this Blender build. **The final render starts only when the hand-over message from the
  Reel's thread says Mads has approved the full-length preview.** Steps 1-4 below (checkout, stills, checks,
  sentinel) may run before that.
- Story (one object: the inspector's handheld terminal with an EMPTY name field). On a Midttrafik bus the inspector
  wants to know who the man is ("otherwise he calls the police"). Flashback: his card on the reader, red, "For lav
  saldo". Then the rules, shown on the terminal alone in an empty bus: he may demand ID, look a name up in the CPR
  register, photograph ID and ticket, and choose to call the police. Back on the bus the man argues and the terminal
  turns to "Kontrolafgift 1.000 kr.". At home: the decision letter ("Midttrafik får medhold"), then his phone with a
  complaint to the company being typed. End: the uncle "who always wants to argue" in the man's place, finger
  raised, and the camera pulls back to the opening framing (the Reel loops).
- Source: Ankenævnet for Bus, Tog og Metro, case 25-0340 (Midttrafik, 1.000 kr., upheld), rejseregler pkt. 2.7.4,
  lov om trafikselskaber § 29.
- The rules are NEVER acted out by people: the decision does not say that he showed ID, was looked up or was
  photographed. There is no police officer or police car in any picture, no readable ID data, no logo, no uniform
  with a logo, and the words "Rejsekort" and "Basiskort" appear nowhere. Don't add any of that.
- Voice: one Isabella take (ElevenLabs), edited and speech-checked in the cloud (`vo/vo.mp3`, 40.0 s). On 23 Dec
  2026 the word "ID" was reshaped in the take (`tools/fix_id.py`, version C) and Mads accepted it ("It sounds better
  now", 10:22 CET). The picture timing did not change: same 1,200 frames, same shots, same cues.
- 23 Dec 2026: the branch has media main merged in (shared kit with the opt-in people fixes) and every figure gets
  `human.fill_neck(P)`: skin inside the collar. Without it the open shirt collars of the man and the uncle showed a
  black band with a ragged skin edge. Checked for the two faults found on Reel 22: no feet and no heels are in any
  frame, the hems are clean (so `tuck_layers` is NOT used here), and no person is seen through bus glass (every
  camera is inside the bus, so the thin-glass fix is NOT used either).
- 23 Dec 2026, later: the card tap in the reader shot (frames 193-259) is new. Before, the card ended beside the
  ring at about 45 degrees with the hand past the ring on the far side (clear from above and from the side, hidden
  from the shot's camera). Now his hand stays on his own side (picture right), palm to the reader, and the card lies
  flat over the middle of the ring. The end pose is stored as numbers in `shots.py` (`TAP_END`), so nothing is
  solved on the PC and the card rests still from 6.83 s to the cut. No other shot changed.
- 25 Dec 2026: the tap again. In that pose he stood 25 cm from the reader and his forearm went 11 cm through his
  own chest; the film showed the hand coming out of his shirt (measured with the kit's `checks.arm_through`; the
  hand, limit, steady and clip checks do not see it). Now he stands half a step from the reader (`P_RD`) and
  reaches forward. In the picture his body is gone from the right edge: only his forearm in the striped sleeve
  comes in from picture right, back of the hand to the camera, the card on the ring (about 20 degrees off flat, as a
  person holds it). A seated passenger shows blurred behind where his body was. The reach starts 0.2 s before the
  cut. New `TAP_END` numbers; frames 193-259 only.
- 26 Dec 2026: shaking taken out (the kit's new measure `pipeline3d/humans/jitter.py`, which finds what no arm can do at
  30 pictures a second). Three places shook by 12-29 px for one to a few frames: the man's card hand at 1.83 s and the
  inspector's hand with the terminal at 2.53 s (hook), the man's right elbow at 26.6-27.7 s (argue), the uncle's right
  elbow at 35.67 s. `blender/steady.json` holds the mended arm poses for those frames (71 frames in all) and `shots.py`
  puts them on after its own pose, also between two frames for the blur. Every run must print
  `STEADY on: steady.json repairs 71 frames in hook argue uncle`. Never set `LKIT_STEADY`. The file belongs to this
  commit's poses: don't edit `shots.py` on the PC. Also new: the uncle's arm starts slightly bent before he raises his
  finger (it started fully straight, and the elbow flicked 63 mm in one frame, three frames after the cut; the start is
  below the picture).
- 26 Dec 2026, from the whole pre-PC check (`pipeline3d/ready.py`, result in `READY.json`): (1) the left arm of the man
  (hook) and of the uncle hung 7-8 cm inside the thigh, in the picture and out of focus; it now hangs a hand's width
  from the hip (`hang_l`). (2) Six screen changes fell inside one frame's shutter (the fee at 26.14 s, the phone
  lighting at 20.0 s ...), which would show two screens on top of each other in that frame; every screen now picks its
  image by the whole frame's time (`tq`), so a screen changes up to one frame later than its cue. (3) `blender/subs.py`
  is now the fuller one from Reel 25 (see the next point).
- 24 Dec 2026: `blender/subs.py` is new and `shots.py` loads it before the runner. Since 26 Dec it is Reel 25's file
  (branch claude/project-thread-stq4wz at 3c50c82: the Danish long video's file plus every object that moves by
  itself), with one line changed here: an object counts when it is in the picture at the start OR the end of the
  shutter. The first file still gave 2 steps in 16 frames where a card, the ticket or the phone crosses the
  picture's edge (rules 9.3-9.6, 16.0, 18.3 and 21.4-21.8 s; the card in his hand at 4.9-5.2 s). The runner counted too few
  motion blur steps when one prop glides through a still set or one hand moves fast: on this Reel 120 frames (the
  ticket, phone and sheet gliding in at 16-22 s, his hand going to the reader at 6.4-6.8 s, his talking hand at
  24-26 s, the uncle's finger at 35.1-35.3 s) would have shown two copies of an edge instead of a smear. With the
  file they get up to 24 steps. **Every run must print `SUBS on: rays and joints count for the motion blur`**; if that
  line is missing, or the run stops with `subs.py: the kit's lkit changed`, stop and report. Never set `DA_SUBS`.
  The picture is otherwise unchanged; the whole Reel is 4,144 sub-renders instead of 3,196 (about 30 % more).
- The scene is built and framed in the cloud: `reels/hvad-maa-kontrolloer/blender/shots.py` on the shared runner
  (`pipeline3d/longform/lkit.py`, RUNNER.md), camera presets (`pipeline3d/blender/cam.py`), the GLB bus with the
  better cabin (`seats=1`), pro look (`look=1`), real people (`pipeline3d/humans`: `pax_m` the man, `insp_b` the
  inspector in a plain dark jacket, `driver` as the uncle in a polo, two seated passengers) and the shared props
  (the rugged scanner as his terminal, the pole reader, phone).
- **The PC job is the PLATE only**: stills, checks, sentinel, the final Cycles render, `make_plate.py`, the frame
  check. Captions, source tags, end card, music and mix are made in the cloud from the plate (Remotion + Cutroom).

## 2. Files
Branch `claude/project-thread-c0j183` of `afgiftsklage/afgiftsklage-media`. Commit: the one named in the hand-over
message (it is also the `kit=` value in `LKIT_EXPECT`).
- `reels/hvad-maa-kontrolloer/blender/shots.py`: build, poses and the camera timeline (6 camera shots = 6 render
  ids). `blender/tex/` holds every screen and print as PNG, drawn in the cloud by `tools/make_tex.py`. Blender never
  draws text and never imports PIL. Don't re-run make_tex.py on the PC.
- `blender/grips.json`: the three kept grips (the man's card, his phone, the inspector's terminal),
  fitted once in the cloud. The PC reads them and never fits its own (`grips=e17710` in the settings gate). Don't
  delete or re-make the file.
- `remotion/src/timeline.json`: the clock (shots and cues from the voice). Don't edit it.
- `blender/segments.json`: frame span of each render id. `blender/make_plate.py` joins the frames into
  `remotion/public/plate.mp4`.
- People library `humans.blend` (sha256 starts `a9115529`), not in git: `C:\Users\madso\afk-assets\humans\humans.blend`
  (or `AFK_HUMANS=<full path>`). The runner prints `humans=a9115529` in its SETTINGS line and `LKIT_EXPECT` stops the
  run when it differs.
- Assets: already on the PC in `C:\Users\madso\afk-assets`. Never fetch them again. The worktree must sit directly
  in `C:\Users\madso\` (or set `AFK_ASSETS=C:\Users\madso\afk-assets`).

## 3. Camera shots (40.00 s, 30 fps, 1080x1920, 1,200 frames)
A new camera shot is a cut, and every cut is a new place or a new time. Inside one shot at most one eased move.
No whip. Cloud: `camera check: 6 shots, 0 whip(s), OK`.
| # | render id | frames | time | place | picture | the one move |
|---|---|---|---|---|---|---|
| 1 | hook | 0-192 | 0.00-6.43 | bus aisle by the front door | over the inspector's raised terminal (empty name field, blinking cursor) at the man with his card; the two seated passengers look up (5.1 s) | hand-over from over the terminal to the man's face (1.9-3.9 s) |
| 2 | reader | 193-259 | 6.43-8.66 | at the card reader (flashback) | his card goes onto the ring (6.83 s), the screen turns red "For lav saldo" (7.32 s); the inspector stands far back in the aisle | slow push |
| 3 | rules | 260-718 | 8.66-23.96 | empty bus, mid-door area | the terminal alone: an ID card glides in (9.0 s, tick 11.0 s), a name is typed and searched in CPR (12.0-14.1 s), a ticket joins and a photo frame closes with a flash (15.7-17.3 s), a phone comes up and lights (18.4-20.0 s), then the phone leaves and the rule sheet rises beside the terminal (21.6 s), all four marked (22.7 s) | slow push |
| 4 | argue | 719-847 | 23.96-28.26 | bus aisle | the man argues, phone in his left hand, right hand talking; the inspector shakes his head; the terminal turns to "Kontrolafgift 1.000 kr." (26.14 s) | hand-over from a seat on the door side to the terminal (25.4-26.3 s) |
| 5 | table | 848-1045 | 28.26-34.86 | his table at home | the decision letter "Midttrafik får medhold" with the yellow slip; then his phone: a complaint being typed (31.7 s on, one text step per tap, every 0.42 s) | hand-over from the letter to the phone (31.2-32.1 s) |
| 6 | uncle | 1046-1199 | 34.86-40.00 | bus aisle, same spot | the uncle in the man's place raises a finger (35.2 s); pull back to the opening framing over the terminal (from 36.2 s); the end card is in the overlay | pull back |

## 4. Camera rule (Mads, every Reel)
Each shot holds ONE subject with at most one eased move. No swings round a figure. The cameras in shots.py follow
this; don't add moves.

## 5. Steps and gates
Use the PC's Blender as `blender -b --python shots.py -- <mode> ...`, run from
`reels\hvad-maa-kontrolloer\blender`. Start every long step detached in a hidden window, so it survives the session,
and keep the progress file (6b) going beside it. A failed run exits with code 1, a settings mismatch with code 2:
stop and report on any non-zero exit.
1. **Checkout.** New worktree next to the existing repo; never switch the branch of
   `C:\Users\madso\afgiftsklage-media` and never touch other worktrees: `cd C:\Users\madso\afgiftsklage-media`,
   `git fetch origin claude/project-thread-c0j183`,
   `git worktree add C:\Users\madso\afgiftsklage-media-hmk FETCH_HEAD`. `git rev-parse --short HEAD` must print the
   commit of the hand-over message.
2. **Settings** (same PowerShell that starts Blender, kept for steps 3-6):
   `$env:SEQMB_PNGCOMP='0'; $env:SPEED_LIGHTTREE='0'; $env:SPEED_DENOISE_GPU='1'; $env:SEQMB_SUB='2'` (Mads's fast
   set; as plain names SEQMB_PNGCOMP=0 SPEED_LIGHTTREE=0 SPEED_DENOISE_GPU=1 SEQMB_SUB=2) and `$env:LKIT_EXPECT='kit=<commit> alive=0 pro=1 cuffs=1 grips=e17710 humans=a9115529 sub=2 device=OPTIX cabin=1 look=1 seats=1'`
   with the commit of the hand-over message. Every run prints one `SETTINGS ...` line; with a wrong value the run
   stops before anything renders. Don't set `AFK_ALIVE`, `HMK_CAM`, `HMK_RO`, `HMK_DBG`,
   `HMK_TAP`, `HMK_TAPSOLVE`, `HMK_PRD`, `DA_SUBS` or `LKIT_STEADY`. The log of every run prints two lines that must be there:
   `SUBS on: rays and joints count for the motion blur` and `STEADY on: steady.json repairs 71 frames in hook argue uncle`.
3. **Smoke stills** at final settings:
   `-- still 100 256 hook@1.0 hook@5.2 reader@7.6 rules@12.5 rules@17.0 rules@23.2 argue@24.6 argue@27.0 table@29.5 table@33.0 uncle@35.6 uncle@39.9`.
   Then `log_still.json`: `look.device` OPTIX, `look.speed` shows `use_light_tree: False` and
   `denoising_use_gpu: True`, no `look.missing`, no `EXC`. Every `FACE` line says `eyes OK`. Two framings print
   `lens WIDE OR FROM ABOVE` on purpose: the 32 mm view over the terminal (hook@1.0, uncle@39.9) and the reader
   shot, where a face is cut by the frame edge. Report seconds per still and copy the stills to
   `OneDrive\Afgiftsklage\Video\reel-kontrolloer-pro\tests\`.
4. **Dry-run checks and sentinel.** `-- check 10 1 all` must end with `LIMITS 0 frames over; HANDCHECK 0 frames with
   hits`. `-- steady 10 1 all` must print `STEADY total hits 0`. `-- clip 10 1 all`: only the contacts listed in 6e.
   Then the sentinel (first, middle and last frame of an id through the real render path; it prints seconds per frame
   and an ETA and fails on a dark frame), one id per process and into its own folder, because a sentinel frame is
   never a final frame: `$env:LKIT_OUTDIR='out_sentinel'`, then `-- sentinel 100 256 hook`, and the same for `reader`,
   `rules`, `argue`, `table`, `uncle`, then `Remove-Item Env:LKIT_OUTDIR` before step 5. **Look gate:** a Claude
   session looks at the 12 stills and the 18 sentinel frames before the final render starts. The sentinel's first
   frame of each id is the first frame after every cut (0, 193, 260, 719, 848, 1046): each must show its own scene, not
   black, not the scene before. Look for: people's eyes lit, the terminal and its screen
   readable, no hand through a prop, the cabin not too dark, skin, not a black band, inside the open collars in
   hook@5.2, argue@24.6 and uncle@35.6, and in reader@7.6 his hand coming in from picture right with its back to the
   camera and the card over the middle of the glowing ring, not beside it; his sleeve comes from the picture's right
   edge and no body or shirt front is in that frame. Anything new or odd: stop and report.
5. **Final render** (only after the hand-over message says the preview is approved):
   one id per Blender process, in this order: `-- seqmb 100 256 hook`, then `reader`, `rules`, `argue`, `table`, `uncle`
   (never `all`: a final frame is only made with its own shot loaded alone, or the street outside the windows can jump
   by a frame). Each writes `out\<render id>\<frame>.jpg`, skips frames already on disk (a stopped run resumes when
   started again) and keeps `progress.json`. Cloud guess: 8-13 hours (1,200 frames, 4,144 sub-renders;
   the 459 frames of `rules` have no people and are fast). With `SEQMB_PLAN=1` the same command renders nothing and
   lists the steps per frame in `log_seqmb.json`: rules:564 must say 16, uncle:1054 24, reader:197 24 (2 at
   the first two would mean `subs.py` is not loaded), and rules:279 16, rules:548 19 (2 there would mean the older
   `subs.py`). Per id the steps add up to hook 623, reader 254, rules 1,504, argue 636, table 559, uncle 568. Stopping a running render needs Mads's own words: plan pauses at shot
   boundaries (section 3).
6. **Plate:** `python make_plate.py` (set `FFMPEG`/`FFPROBE` to `C:\Users\madso\tools\ffmpeg\bin\...` if they are
   not on PATH). It must print `plate frames 1200 expected 1200`. Copy `remotion\public\plate.mp4` to
   `OneDrive\Afgiftsklage\Video\reel-kontrolloer-pro\plate-v1.mp4` (never overwrite an earlier version).
7. **Frame check on the raw frames** (6c) and fix what it finds.
8. **Report and stop.** Commit nothing from the PC unless a fix was needed (then commit on the worktree with author
   `Claude <noreply@anthropic.com>`, never Mads's name, and say so). Write `REPORT-v1.md` beside the plate: frames,
   render time, seconds per frame per id, the SETTINGS line, the results of steps 3, 4 and 7. The queue thread
   stages `plate-v1.mp4`, `REPORT-v1.md`, `tests\` and `framecheck\` to the project files folder
   `social/hvad-maa-kontrolloer-2026-12/pc/` and tells the Reel's thread ("Make Reel: what inspectors may do").
   Write the last progress update ("Edit + sound", note "plate done, overlay and sound in the cloud") and stop.
   Don't start the next job; the queue thread decides.

## 6b. Progress file for Mads's queue progress bar (required)
While any job of this Reel runs, a small separate PowerShell loop beside it (never touching the render) writes
`C:\Users\madso\OneDrive\Afgiftsklage\Video\render-status\current.json` every ~2 minutes (UTF-8, write to a temp
file, then rename):
```json
{"job":"Reel Hvad må en kontrollør?","stage":"Rendering shots","frames_done":0,"frames_total":1200,"shots_done":0,"shots_total":6,"started":"2026-12-23T09:00:00+01:00","updated":"2026-12-23T09:02:00+01:00","eta":null,"note":"one short line"}
```
- `stage`: Building shots | Look test | Rendering shots | Edit + sound | Done | Waiting for Mads's check.
- `frames_done`: the .jpg files under `reels\hvad-maa-kontrolloer\blender\out\*\` (not `_sub`) against 1200.
  `shots_done`: render ids whose folder has all its frames (section 3, or `-- spans`).
- `started`/`updated`/`eta` in ISO 8601 with the Danish offset; `eta` from the measured seconds per frame.

## 6c. Frame-to-frame comparison pass (required before "checked")
`python ..\..\..\pipeline3d\longform\framediff.py out` flags BROKEN, JUMP, FREEZE and BLACK frames, skips cuts and
writes strips. Look at every flagged strip (save them to `Video\reel-kontrolloer-pro\framecheck\`), fix the cause,
re-render only those frames (move them out of `out\` into `out\_old\`, never delete; rerun step 5) and repeat until
clean. Planned events, not errors:
- hook: the terminal's cursor blinks; the camera hand-over 1.9-3.9 s; the passengers' heads turn at 5.1 s.
- reader: the card moves onto the ring up to 6.83 s; the reader screen and its light turn red at 7.32 s.
- rules: every change on and beside the terminal: ID card gliding in (9.0 s), tool lights and ticks (11.0, 14.1 s),
  the typed name (from 12.0 s), the search (13.2 s), the ticket (15.7 s), the photo frame (16.5 s) and its **flash**
  at 17.25 s (one or two bright frames, on purpose), the phone rising (18.4 s) and lighting (20.0 s), the phone
  gliding away and the sheet rising (21.6 s), the terminal stepping 2 cm aside, the marks at 22.7 s. The shot is
  otherwise a slow push: a FREEZE flag between two events is the hold, not a fault, as long as the camera drifts.
- argue: his right hand talks the whole shot; the inspector's head shakes from 24.5 s; the camera hand-over
  25.4-26.3 s; the terminal screen changes to the amount at 26.14 s.
- table: the camera hand-over 31.2-32.1 s; from 31.7 s the phone screen gains a text step every 0.42 s with a thumb
  tap on each.
- uncle: the finger goes up at 34.9-35.4 s (it starts on the cut); the pull back from 36.2 s.

## 6e. Clip check: what is expected (cloud run on the hand-over commit)
`-- clip 10 1 all` reports contacts between a person and a solid, and the camera inside a solid. Expected, not
faults:
- `<person>.shoes* | body`: shoes on the bus floor (the bus body), every standing or seated person.
- the two seated passengers (`old_f.*`, `pax_f2.*`) against their own seat parts (`s_pad.*`, `s_bpad.*`,
  `s_base.*`) and `body`: they sit on them.
- `reader CAMERA | glass`: the camera stands 0.29 m inside the front door's glass and 0.47 m from the side window;
  the window pane's faces point outwards, which the test reads as "behind a face". The camera is inside the bus.
Anything else (a sleeve in the reader, the inspector or his terminal in a seat back, a hand through the phone):
stop and report.

## 7. Rules (always)
- Animated only, never AI-generated video or images. No AI label.
- Never post, upload or book anything. Mads approves the full cut first; a cloud thread books it.
- Never type passwords, create accounts, sign in anywhere, install anything or spend money. Don't touch API keys.
  No changes to Defender, security or power settings.
- Never delete files (rename or move them instead). Never import PIL in anything Blender runs.
- One PC job at a time. On a failure or an unclear state: stop and report, don't improvise around it.
- Facts on screen stay as approved: Midttrafik, bus, 1.000 kr., "For lav saldo", "Midttrafik får medhold", rejseregler
  pkt. 2.7.4. No company logos, no uniforms with logos, no real documents, no names, no readable ID or CPR numbers.

## 8. Checked against the PC brief checklist
| checklist line | where it is in this job |
|---|---|
| Real people + real machines | section 1 and 2 (`humans=a9115529` in the settings gate), step 3 |
| Cycles pro look, OPTIX, no `look.missing`, assets in `afk-assets` | steps 2 and 3 |
| Camera presets, same place = one eased move, cut only for place/time | sections 3 and 4; `cam.check` 6 shots, 0 whips, OK |
| Living eyes + standing weight | kit defaults; FACE lines in step 3 |
| Hands vs what they hold, joints, steady fingers | step 4 (`check`, `steady`, `clip`) |
| Printed text fits | `pipeline3d/props/textfit.py` in the cloud: 0 of 35 textures cut |
| End card, captions, music, mix, speech check | in the cloud after the plate (section 1) |
| Numbered sequence at `-framerate 30`, N/N | step 6, 1200/1200 |
| Resumable, detached hidden windows, progress file | step 5, section 5 intro, section 6b |
| PC rules (never delete, no PIL, install nothing, worktree, one job, stopping needs Mads's words, versioned outputs) | steps 1, 5, 6, section 7 |
