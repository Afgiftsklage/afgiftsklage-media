# Reel 25 "Ord mod notat": PC brief (pro look, Blender Cycles on "madsifr")

Self-contained: the PC can't read the project's memory, so every rule it needs is in this file. Checked line by line
against `pc-queue/BRIEF-CHECKLIST.md` in section 9.

## 1. What this is and what's already decided
- Reel 25, slot Wed 13 Jan 2027 19:00 (Instagram, Facebook, YouTube). Train, DSB, 750 kr. + 100 kr. rykkergebyr, Ankenævnet decision 25-0462 (upheld). She jumps off the train to check in, can't hear what the conductor shouts, takes it as a yes and jumps back on. The conductor's note says she never stepped off. The note won.
- Mads approved the script (3 Dec 2026), the new first line and all review changes (22 Dec 04:17), and the slot (22 Dec 16:07). The one-time download of about 45 MB of free Poly Haven files in step 1b: yes from Mads on 31 Dec 23:10 ("Yes to all three"). The old cloud cut (`reel-25.mp4`) is never booked.
- Voice: Isabella, final. The scene is built, framed and checked in the cloud: `reels/25-ord-mod-notat/blender/shots.py`. The PC job is: assets, smoke test, checks, sentinel, the final Cycles render, the plate, the overlay, the sound and the checks on the finished file.
- Runs only when the PC queue thread hands over the turn. One PC job at a time.

## 2. Files
Branch `claude/project-thread-stq4wz` of `afgiftsklage/afgiftsklage-media`. Commit: the one the hand-over message names. The old branch `claude/project-thread-yofdr3` has only a stills build: never render it. The kit inside is media main 3f5b588, merged on purpose; don't pull a newer main.
- `blender/shots.py` (build, poses, cameras), `blender/tex/` (every readable word on a prop, drawn once), `blender/segments.json` (frame spans), `blender/grips.json` and `blender/arms.json` (one kept grip and one kept arm answer per held object: without them the PC would search its own and the handheld could twitch; never delete or rewrite them), `blender/make_plate.py` (joins the frames and stacks the two halves of the split screen).
- The people library `humans.blend` (sha256 starts `a9115529`) at `C:\Users\madso\afk-assets\humans\humans.blend`. Missing or another size: stop and report.
- `remotion/`: composition `Reel25Plate` = the plate + captions, bubbles, chips, tag, end card, grade.
- `sound/mix.flac`: the finished mix (voice, effects, a calm music bed, one motif). Use it as is.
- Assets in `C:\Users\madso\afk-assets`; the worktree must sit directly in `C:\Users\madso\`.

## 3. Shot list (37.97 s, 30 fps, 1080x1920, 1,139 frames)
Cloud camera check: `8 shots, 1 whip(s), OK`. The place never cuts inside itself: the whole platform story is one camera move.
| # | render id | time | frames | picture | the one move | why it moves |
|---|---|---|---|---|---|---|
| 1 | open | 0.00-6.89 | 0-206 | platform, day: over her shoulder, the conductor whistles from frame 0; "850 kr."; then the conductor alone with the bubble "Ja?" | glide past her shoulder to the conductor (3.4-5.7 s) | follow: from "you" to the person you thought said yes |
| 2 | note | 6.89-8.53 | 207-255 | the conductor's own eyes: the handheld says NOTAT, 27-08-2025, kl. 16:44 | the whip at the end (8.4 s; the only one) | rewind to the start |
| 3 | board | 8.53-19.70 | 256-590 | her account in one take: she steps on, remembers, jumps out, waves the card, the whistle and the shout; the conductor gets on and stands in the one door still open, the others close, and she runs to exactly that door and jumps on (Mads 22 Dec) | one flowing move along the train | follow: we run with her |
| 4 | scan | 19.70-21.00 | 591-629 | the check: the handheld says IKKE CHECKET IND kl. 16:37, she stands behind it | a barely visible push | this matters |
| 5 | complaint | 21.00-23.63 | 630-708 | a dark desk: the reminder on the phone (850,00 kr.), then her complaint lands beside it | pull back from the phone to both | context: the fine, then the answer |
| 6 | split.her + split.note | 23.63-26.30 | 709-788 (two half plates, 1080x960 each) | above: her eyes, the card in her hand, the conductor whistling. Below: the note's version, she leans in the door and goes in | none | two accounts, side by side |
| 7 | scale | 26.30-31.63 | 789-948 | a clock runs from 16:37 to 16:44, then the scale: her word against the note, the note wins | one move down from the clock to the scale | from the minutes to what they weigh |
| 8 | next | 31.63-37.97 | 949-1138 | another day: she stays on the platform, the train leaves, she checks in (green), somebody comes running too late | slow pull back (34.2-36.0 s) | context: the next train is fine |

## 4. Camera rule (Mads 7-8 Dec 2026, every Reel)
One subject and at most one eased move per shot, at most one whip per Reel, no cut inside one place. The cameras already follow this; don't add moves.

## 5. Steps and gates
Use the PC's Blender as `blender -b --python shots.py -- <mode> ...` from `reels\25-ord-mod-notat\blender`. Start long steps detached in a hidden window, raise Blender's priority to AboveNormal and keep the progress file (6b) going. Any gate that fails: stop and report.
1. **Checkout.** Never switch the branch of `C:\Users\madso\afgiftsklage-media`. There: `git fetch origin claude/project-thread-stq4wz`, `git worktree add C:\Users\madso\afgiftsklage-media-r25 <commit>`.
1b. **Assets, once** (Mads's yes to this download: 31 Dec 23:10; skip it if the PC has them already): `python reels\25-ord-mod-notat\tools\fetch_assets_r25.py C:\Users\madso\afk-assets 4k` (any Python 3, or Blender's own). It must end with `ALL 13 R25 FILES OK`. It skips files that are there and writes nothing else. Only these files; nothing is installed.
2. **Settings**, in the PowerShell that starts Blender, kept for steps 2-6:
   `$env:SEQMB_PNGCOMP='0'; $env:SPEED_LIGHTTREE='0'; $env:SPEED_DENOISE_GPU='1'; $env:SEQMB_SUB='2'` (no `SEQMB_ONCE`: no picture, material or screen changes inside a shutter in this Reel, checked frame by frame)
   `$env:LKIT_EXPECT='kit=<first 7 characters of the commit> alive=0 pro=1 cuffs=1 grips=468f6d humans=a9115529 sub=2 device=OPTIX look=1 cabin=1'`
   The runner prints a `SETTINGS` line on every run and stops with exit code 2 before rendering if a value differs.
3. **Smoke test:** `-- still 100 256 open@0.5 open@5.83 note@7.5 board@16.2 scan@20.4 scan@20.87 split.her@24.8 split.note@24.8 scale@30.0 next@33.5 next@37.47`. `log_still.json`: `look.device` OPTIX, no `look.missing`, no `EXC`, `look.speed` shows `use_light_tree: False` and `denoising_use_gpu: True`. The console has no `Error in bpy.app.handlers`. FACE lines: the two `scan` stills print `lens WIDE OR FROM ABOVE`, which is planned (it is the inspector's own point of view); every other FACE line must say OK. Report seconds per still and peak GPU memory. Copy the stills to `OneDrive\Afgiftsklage\Video\reel-25-pro\tests\`.
4. **Checks** (no rendering): `-- check 10 1 all` must print `CHECK 0 distinct errors` (it includes the hands-through-objects and the joint check for every person); `-- steady 10 1 all` must end with 0 hits; `-- clip 10 1 all` and `-- motion 25 4 all` + `python ..\..\..\pipeline3d\longform\motioncheck.py motion`: compare with the cloud's results in 6e. Anything new: stop and report.
5. **Sentinel:** `-- sentinel 100 256 all` renders the first, middle and last frame of every shot through the final path (27 frames; they stay in `out\`), prints an ETA per shot and fails on a dark frame. Look at the frames, report the ETA, then go on. If the ETA for the whole Reel is over 40 hours: report before starting.
6. **Final render:** `-- seqmb 100 256 all`. It writes `out\<render id>\<frame>.jpg`, skips finished frames and resumes after a stop. 1,219 pictures in all (1,139 frames, and the split has two halves).
7. **Plate:** `python make_plate.py` (`FFMPEG`/`FFPROBE` = `C:\Users\madso\tools\ffmpeg\bin\...`). It must print `plate frames 1139 expected 1139`.
8. **Overlay:** `cd ..\remotion`, `npm install`, `node render.mjs Reel25Plate out\Reel25Plate.mp4`.
9. **Sound + level** from `reels\25-ord-mod-notat`: `ffmpeg -y -i sound\mix.flac out\mix.wav`, then `bash tools/finish.sh remotion/out/Reel25Plate.mp4 out/reel-25-pro-v1.mp4` (Git Bash; about -16 LUFS). If steps 8-9 can't run on the PC, say so: the cloud does them from the plate.
10. **Checks on the finished file:** 6c, YDIF mean for the whole Reel and per shot (target 3.3-4.6 overall; flag a shot above 8), 6f, no text cut off, captions at most 2 lines and never over a face.
11. **Report and stop:** copy `plate.mp4` and `reel-25-pro-v1.mp4` to `OneDrive\Afgiftsklage\Video\reel-25-pro\` (never overwrite a version) and the sources without `out\` to `OneDrive\Afgiftsklage\Backup\reel-25-pro-src\`. Report file path, length, LUFS, render time, seconds per frame and the results of 6c, 6e and 6f. Don't start the next job.

## 6b. Progress file for Mads's queue progress bar (required)
A small separate loop writes `C:\Users\madso\OneDrive\Afgiftsklage\Video\render-status\current.json` every ~2 minutes (UTF-8, temp file, then rename):
```json
{"job":"Reel 25 Ord mod notat","stage":"Rendering shots","frames_done":0,"frames_total":1219,"shots_done":0,"shots_total":9,"started":"<ISO time>","updated":"<ISO time>","eta":null,"note":"one short line"}
```
`stage`: Building shots | Look test | Rendering shots | Edit + sound | Done | Waiting for Mads's check. `frames_done` = .jpg files under `blender\out\*\`.

## 6c. Frame-to-frame comparison pass (required before "checked")
`python ..\..\..\pipeline3d\longform\framediff.py <mp4 or frame folder>` on the raw frames and the final mp4. Look at every flagged strip (save them to `Video\reel-25-pro\framecheck\`), fix the cause, rename the bad frames out of `out\` and run step 6 again. Planned events, not errors: the whip (8.37-8.53 s), the door closing (17.6 s) and closing again behind her (19.7 s), the handheld's red cross (20.05 s), the letter landing (21.7 s), the note's version stepping in (25.8 s), the clock hand (26.6-27.6 s), the two things landing on the scale (28.4 and 29.0 s), the tip (30.5 s), the train leaving (from 32.0 s), the reader turning green (33.4 s).

## 6d. End card + running number
In the overlay, never in Blender: "Afgiftsklage · historie 25" from 3.0 s (hidden in the check shot and over the scale), and the end card "Læs mere på / afgiftsklage.dk / Flere rigtige sager om kontrolafgifter · @afgiftsklage" with the source line.

## 6e. What the cloud's checks found (bpy 5.3.0, CPU, steady hands)
Every frame of all 9 render ids, 22 Dec 2026, on the poses of this commit (shots `complaint` and `scale` on the commit before; nothing in them changed):
- `check`: 0 distinct errors (hands through objects, joints past their range). `steady`: 0 hits.
- `clip`: only these, all harmless or hidden. The conductor's cap on her hair and head (`insp_f_cap_*`), shoes on the tactile strip (`t_tact`) in open, board, split.her and next, the camera inside the hidden own body in the point-of-view shots (note, scan, split.her), her hand on the door frame in split.note (`rv_side.003` to 25.83 s; `tr_body`, `tr_dr.001`, `tr_stripe` for two frames at 25.8 s), the clock hands under their cap and the small figure's boots on the dish (scale). When all shots are loaded together, the clock hands and their cap (`ck_h_b`, `ck_m_b`, `ck_cap`) are also listed in scan: the clock stands 800 m away on its own stage, outside the picture and behind the train's wall. On every frame (31 Dec) her hand meets `tr_body` for three frames, 773-775. Any other pair is new.
- `motion`: open flags her card at the turning points of the wave (0.2, 0.5, 0.8, 1.0 s and so on; about 17 px per frame of speed change, a natural wave). note flags the whip (8.30-8.40 s), board her step into the train (9.77-9.83 s) and the conductor's handheld at 17.40-17.43 s (she turns towards the door; it sits still in her hand and moves evenly with the whole body, looked at frame by frame 31 Dec), complaint the letter landing (21.70 s), scale the tip (30.53 s). scan, split and next have none. Any other flag is new.
- Shot `board`, 16.9-19.7 s, was changed after that (22 Dec, Mads: she ran towards the wrong door): the conductor now gets on and stands in the one open door, and the passenger runs to that door. Every frame of those seconds was checked again with poses solved fresh: `check` 0, `steady` 0, no contact with the door leaves or the train side, cap on hair as before. In `motion` the passenger's head may be flagged as she starts to run (18.2-18.7 s, she is close to the camera); that is the run itself.
- Clothes (23 Dec, a fault found in Reel 22's plate): the trousers' waistband came through the back of her sweater in open, board, split.her and next, and the conductor's shoe shafts through the trouser legs. `human.tuck_layers` is now on for everyone and `check` stops with `CLOTHES ...` if 3 or more points show. The cloud ran `check` with it on every frame of all shots, poses solved fresh: 0 errors. In the sentinel, look at the hem of the yellow sweater in `board` (she runs) and `next`: no dark patch above the hem, no gap under it.
- Tapping hand, shot `next` (23 Dec, Mads on the kit's test clip: "the hand turns outward, while it should be more inward"): new hold in `shots.py` (`tap_flat`, `edge_pinch`). She pinches the card by its short end, hand on the right of the ring, palm in, the card pointing in over the ring, elbow low, and stands 10 cm further right. Checked on every frame of `next`, poses solved fresh: `check` 0, `steady` 0, `motion` 0 flags, `clip` only the known shoe on the tactile strip. In the smoke stills, look at `next@33.5`: the card and most of the ring must show beside her right arm, no finger in the card or the glass.
- Motion blur (24 Dec, two faults found in other videos and present here too): fast hands, the running passenger and the departing train got too few blur steps (seen as doubled edges), and frames 251-254 of the fast camera turn in `note` got none. Fixed with `blender/subs.py` (from the Danish long video, plus a count of objects that move by themselves) and the newest shared runner from media main. The console must print `SUBS on: rays and joints count for the motion blur` before `SETTINGS`; don't set `DA_SUBS`. The final now makes 5,321 sub-renders instead of 3,935 for the same 1,219 pictures (samples are shared out, so calm frames cost the same). In the finished frames look at 41-47 (the conductor's hand), 251-254 (the camera turn), 536-537 (she runs) and 1103-1108 (the end of the departing train): smooth smears, no doubled edges.
- Cuts (24 Dec): the camera of every frame, at the start and the end of its shutter, belongs to the frame's own shot (2,438 moments tested, 0 wrong), so no shot has a wrong first or last frame. After the change of runner `clip` (every 2nd frame, now also people in close-ups) found no new pair and `steady` 0 hits.
- Shaking (26 Dec, `pipeline3d/humans/jitter.py`): her hips trembled by 4 px at 14.0-14.6 s, her right arm by 2-3 px at 18.2-19.1 s (`board`) and the conductor's right hand by 1.4 px at 25.4 s (`split.note`). `blender/steady.json` repairs those 66 frames; all other frames are as before. The console must print `STEADY on: steady.json repairs 66 frames in board split.note`; never set `LKIT_STEADY=0`. Checked on the repaired frames, every frame: no shaking left in `board` and `split.note`, `check` 0, `steady` 0, `clip` no new pair, `motion` only the head flag named above. If a pose in `board` or `split.note` changes, `steady.json` must be made again.
- Collars and sleeves (31 Dec, found on Reel 23 and present here too): a black jagged gap inside the conductor's shirt collar (open, 5.8 s) and the waiting passenger's open collar (next, 37.5 s), and a small dark slit on the back of the conductor's right hand by the cuff (open 5.8 s, scan 20.9 s). `blender/skinfill.py` (from Reel 26) shows the skin inside the clothes again. The console must print `FILL her: cuff skin 230, neck skin 423`, `FILL con: cuff skin 297, neck skin 618`, `FILL w0: cuff skin 237, neck skin 364` and `FILL w1: cuff skin 271, neck skin 678`. No pose changes (compared bone by bone, difference 0), so `steady.json`, `grips.json` and the contact list above stay valid. `steady` now also tests the collars. Look at open@5.83, scan@20.87 and next@37.47: skin, no black, between neck and collar and between hand and cuff.
- Texts against the case (1 Jan 2027): every text in the picture was compared with decision 25-0462, its copied reminder and its back-office data, and with the spoken line. One fault: the conductor's handheld showed the red cross and IKKE CHECKET IND kl. 16:37 already in `open`, `board` and `split.her`, before anyone had checked her. It now shows an empty waiting screen there (`tex/hand.idle.png`: dark teal, a grey-blue card outline, no words); the cross first comes in `scan`, the note in `note` and `split.note`, as before. No pose, camera or light changed; blur steps in `scan` and `note` are the same frame by frame. Look at open@5.83 and board@19.5: no red cross on the handheld's screen (the red window at its top end is the scanner's glass and is right).
- Strap loop under the conductor's handheld (2 Jan 2027, found in the PC's test pictures): it hung 7.4 mm clear of the case and stood edge-on. `shots.py` now lays it flat with its upper wall sunk into the case (measured: the case ends at -84.6 mm, the loop runs from -81.9 to -95.9 mm). Nothing else changed. Look at note@7.5, scan@20.4 and split.note@24.8: a small ring that touches the case between the two rubber corners.
- First frames: `pose()` solves the first frame of a shot, or after a restart, twice. Don't remove that: with one pass the handheld and the card jumped 25-29 px between a shot's first two frames.
- Never render with `LKIT_REPLAY=1`: stored poses lose the day sky and the sun in this Reel (it looks like dusk). The platform must have blue sky, clouds and sunlight: check that in the smoke stills and the sentinel frames.
- The cloud ran `clip` on every second frame and all of the above from stored poses (`-- bake`, `LKIT_REPLAY=1`). On the PC let the final render solve the poses itself: replay has not been compared there yet.
- Camera: 8 shots, 1 whip, OK. Sound: narrator over the bed 17.5 dB median, 12.2 dB lowest.

## 6f. Speech check
Transcribe the finished mp4 (faster-whisper, Danish) and compare it with `remotion/src/timeline.json` (`spoken`). The voice is approved, so a difference means a mix or encode error: report it, don't re-voice. Whisper is known to mishear "850" and "notatet" in this take; the word timing file has them right.

## 7. Facts (what the picture may and may not show)
- DSB, Haslev towards Næstved, 27 Aug 2025. Check 16:37, note 16:44. 750 kr. + 100 kr. = 850 kr.
- The paper slip in the case was BLANK and the fine came as a reminder by digital post (3 Oct 2025): never show a filled-in slip.
- The conductor is a woman. She whistles and shouts something unheard; she never says yes on screen, only the passenger's bubble does.
- No DSB logo, colours or uniform, no "Rejsekort". No name, age or home town.

## 8. Rules (always)
- Animated only, never AI-generated video or images. No AI label.
- Never post, upload or book anything. Mads approves the full cut first; a cloud thread books it.
- Never type passwords, create accounts, sign in, install anything or spend money. Never start the Cadence app.
- Never delete files (rename them). Never import PIL in anything Blender runs.
- Stopping a running render needs Mads's own yes. On a failure or an unclear state: stop and report.

## 9. BRIEF-CHECKLIST line by line
| checklist line | in this job |
|---|---|
| Pro look, OPTIX, no missing assets | `look=1` default; steps 1b, 2, 3 |
| Megascans pavement | not used: a small-town platform with its own concrete and edge line (checked in the stills Mads saw) |
| Camera presets, one move per place | section 3; `cam.check` OK |
| Real people, real machines | `pax_f`, `insp_f` + four waiting people; the shared reader (`props.stander`) and handheld (`props.upgrade_scanner`) with our own words |
| Hands never through an object; joints in human range | `checks()` in shots.py calls `human.hand_check` and `limits.check` for every figure in `-- check` |
| Steady or living fingers | steady (`alive=0`), as Reels 21-24; eyes, blinks and weight shift stay on |
| Grip fits the object | card grip on the card, scanner hold on the handheld |
| POV style (Mads liked it) | note, scan and both split halves are seen through someone's eyes |
| Screens readable, at a natural angle | note@7.5, scan@20.4 |
| End card, tag, captions max 2 lines | 6d; overlay stills checked |
| Narrator in front, calm music, one motif, signature sound, dip at the stake | `sound/mix.flac`: the handheld's chirp is the signature; dips at "850 kr." and when the scale lands; check-mix median 17.5 dB, lowest 12.2 |
| Meaning written for every move; J/L cuts | section 3; each place is heard 0.25 s before it is seen |
| Numbered image sequence, N/N | step 7 |
| Smoke test, check 0, framediff, YDIF, speech check | steps 3-5, 6c, 6f |
| Resumable, hidden, AboveNormal, progress file | steps 5-6, 6b |
| Frames outside OneDrive, never delete, nothing installed | step 11, section 8 |
