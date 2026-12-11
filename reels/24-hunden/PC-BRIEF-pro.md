# Reel 24 "Hunden på skødet": PC brief (pro look, Blender Cycles on "madsifr")

Self-contained: the PC can't read the project's memory, so every rule it needs is in this file.
Written 10 Dec 2026, updated late 10 Dec for real people, the real dog and bag, the real scanner and the grip fit. Checked line by line against `/mnt/project-files/pc-queue/BRIEF-CHECKLIST.md` (10 Dec version incl. the 11 Dec grasp line; see section 9).

## 1. What this is and what's already decided
- Gap Reel 24, slot Tue 29 Dec 2026 19:00 (IG, FB, YouTube). Movia bus line 400S, 500 kr., Ankenævnet decision 26-0186 (2 Sep 2026). The decision gives no vote count.
- Mads approved the 15-line script as written (3 Dec 2026, "Yes to all"). The voice is that one Isabella take, except line 14: the take said "Klagenævnet", but the board is "Ankenævnet for Bus, Tog og Metro", so on 10 Dec Mads chose one new take of that line (spliced in by tools/edit_vo.py). It is a little slower, so everything after 27 s moved 0.23 s later; the Reel is now 36.67 s. Cloud cut 1 (three.js) is never posted: Mads, 10 Dec 2026, every video made before the recent method changes waits for its Blender pro-look rebuild.
- The scene is already built, framed and checked in the cloud (`reels/24-hunden/blender/shots.py`) on the long-video kit (`pipeline3d/longform/lkit.py`), the pro look (`look=1`), the GLB bus and stop, the Megascans pavement (`mega=1`), the camera presets (`pipeline3d/blender/cam.py`, PR 19), the shared real people (`pipeline3d/humans`, `real=1`: the man is `pax_m` in a coral shirt and jeans, the inspector is `insp_b` in the bus uniform, CMU mocap walk), the real dog and soft carrier (`realdog.py`: terrier with real hair strands, tan saddle and rump, slowly wagging tail, breathing, blinks, ear flicks; fabric bag with mesh windows, zip and handles) and the real handheld scanner (`pipeline3d/props`, PR 22, Mads approved 10 Dec). Mads saw and liked the dog and bag studio stills on 10 Dec. The PC job is: smoke test, dry-run checks, the final Cycles render, the plate, the Remotion overlay, sound, and the checks on the finished file.
- Runs only when the PC queue thread hands over the turn: Reels go one at a time in slot order (Reels 20-23 first), each after the one before it passes Mads's check. Weekdays only.

## 2. Files
Branch `claude/project-thread-iw2flt` of `afgiftsklage/afgiftsklage-media`. Commit: the one the PC queue thread names in its hand-over (late 10 Dec: real people + real dog), or later on this branch. Not 9a0a33e or 601eb62 (old chess-piece figures; 601eb62 also still says "Klagenævnet").
- `reels/24-hunden/blender/shots.py`: 16 shots in 7 camera places. `realdog.py` builds the dog and the carrier (procedural, no files). `pipeline3d/humans/` (with `grasp.py`, the grip fit) and `pipeline3d/props/` are in the commit, both from main b01264a (PR 24: the grip fit works with the upgraded scanner). `tex/` holds the slip, the complaint letter, the photo print ("Tegnet af os"), the TABT stamp, the scanner screen and the 400S sign as PNGs (baked from cut 1's drawings by `remotion/bake.mjs`).
- `reels/24-hunden/blender/points.json`: where the dog, the bag, the slip and the route stops land on screen, per frame (written by `shots.py -- points`). The overlay pins its rings and labels to it. Re-run `-- points 10 1 all` only if a camera changes.
- `reels/24-hunden/blender/make_plate.py`: joins the rendered frames into `remotion/public/plate.mp4` (numbered hard-linked sequence at `-framerate 30`).
- `reels/24-hunden/remotion/`: composition `Reel24Plate` = the plate + captions, chips, the photo print with its two rings, the 500 kr. badge under the slip, route labels, rewind, "Ægte sag fra Ankenævnet", "Afgiftsklage · historie 24", end card, grade.
- `reels/24-hunden/sound/mix.flac`: the finished mix, made in the cloud: voice in front, room tones and effects ducked, AND the calm music bed (Cutroom job `pipeline3d/cutroom/jobs/reel-24-music.json`, music ducked to 32 % under the voice; check-mix median 17.4 dB, lowest 10.6 dB: OK). The PC doesn't need the music file or the effect files.
- Assets: already on the PC in `C:\Users\madso\afk-assets` (Poly Haven "ALL 14 FILES OK" on 7 Dec, plus the Megascans pavement in `afk-assets\megascans\`). Never fetch them again. The people come from `C:\Users\madso\afk-assets\humans\humans.blend` (the 10 Dec evening copy, ~230 MB; the queue thread puts it there before the first real-people job): set `AFK_HUMANS=C:\Users\madso\afk-assets\humans\humans.blend` if the kit doesn't find it. If it's missing: stop and report (without it the build fails). look.py finds them as `<repo>\..\afk-assets`, so the worktree must sit directly in `C:\Users\madso\` (or set `AFK_ASSETS=C:\Users\madso\afk-assets`).

## 3. Shot list (36.67 s, 30 fps, 1080x1920, 1,100 frames)
Place = one camera. Inside a place the camera hands over with ONE eased move, never a cut. Cuts only where the place or time changes.
| place | shots (frames) | picture | camera |
|---|---|---|---|
| 1 desk (now) | hook 0-93, bagshot 93-149 (to 4.65 s) | walnut desk, the slip slams down (frame one shows "500 kr."), the empty dog bag lights up | one handover slip -> bag |
| 2 the stop (the rewind) | to 7.17 s | 4.65 s: the ONE whip (sky -> street) into the past; he walks to bus 400S with the dog in its bag and boards at the front door | whip, then still |
| 3 inside the bus | free, lap, check, uneasy, photo (to 15.54 s) | he sits with the bag on his lap, the dog's head out; the bus brakes, the inspector boards at the middle door; the dog wriggles; he reaches over the bag's rim, lifts the dog up out of it and sets it on his left thigh while the bag slides off his lap onto the window seat; the scanner comes up | one handover wide -> over the inspector's shoulder; exit: into the scanner's flash |
| 4 the photo (frozen) | photo end, freeze (15.54-18.80 s) | the frozen frame: dog on his lap, the empty bag on the window seat; overlay makes it a print "(tegnet af os)" with two rings | out of the light, then a hold with a barely visible drift |
| 5 bus again | slip (18.80-22.09 s) | the slip prints from the scanner and lands on the empty bag: 500 kr. | push onto the bag; exit: through the paper |
| 6 desk (the complaint) | complain, rule, route, lost (22.09-31.29 s) | his letter and the photo slide in; the route grows up the desk (stop -> check -> stop), the check dot pulses red; TABT slams on the slip | through the paper in, one handover letter -> slip/route; exit: blur |
| 7 another stop | tip, send (31.29-36.67 s) | he steps off with the dog still in the bag; the bus pulls away; end card | out of blur, one slow pan |

## 4. Camera rule (Mads 7-8 Dec 2026, every Reel)
Each shot holds ONE subject and at most one camera move (to reveal or follow), otherwise a barely visible drift. At most one whip in the Reel (here 4.65 s). Same place: hand over with one eased move, never a cut; cut only when the place or time changes. Camera-made transitions (into the flash, through the paper, rack/blur) are planned motion. `-- camcheck` checks all of this. Target: YDIF mean of the finished Reel inside 3.3-4.6. The cameras in shots.py already follow this: don't add moves.

## 5. Steps and gates
Use the PC's Blender (the same one the other jobs use) as `blender -b --python shots.py -- <mode> ...`, run from `reels\24-hunden\blender`. look=1, glbbus=1, glbstop=1 and mega=1 are the defaults in shots.py.
1. **Checkout.** New worktree, never switching the branch of `C:\Users\madso\afgiftsklage-media` and never touching other worktrees: `cd C:\Users\madso\afgiftsklage-media`, `git fetch origin claude/project-thread-iw2flt`, `git worktree add C:\Users\madso\afgiftsklage-media-r24 FETCH_HEAD`. Close Wallpaper Engine and Medal while rendering (they take 11-25 % of the GPU).
2. **Smoke test** (5 stills at final settings): `blender -b --python shots.py -- still 100 256 board@5.6 check@11.6 freeze@17.8 route@29.6 tip@32.5`. Report VRAM use too: the dog has about 111,000 hair strands at full density (the walker's dog in the street shot has fur on the head only); if the GPU runs out of memory, set `FUR=0.6` (fewer strands, same look at phone size) and say so. Then open `log_still.json`: `look.device` must be OPTIX (or CUDA), `look.mega` must be `['pave:megascans\pave@3.2m']` (or the same with `/`), there must be no `look.missing` and no `EXC`. Also search the console output for `Error in bpy.app.handlers` (in still mode a pose error is only printed). Any of these: stop and report. Report seconds per still. Copy the stills to `OneDrive\Afgiftsklage\Video\reel-24-pro\tests\`.
3. **Dry-run checks** (no rendering; the cloud already ran them, the PC repeats them because its Blender may differ):
   - `-- camcheck` must print `7 shots, 1 whip(s), OK`.
   - `-- check 10 1 all` must print `CHECK 0 distinct errors` and `HAND_CHECK frames N hits 0`. The hand check (BRIEF-CHECKLIST 11 Dec) runs `grasp.check` on every hand that holds or rests on something, every checked frame: the inspector's scanner (wrap grip), the walker's bag handles (hook grip) and his hands resting on the bag and the dog (flat). Any hit fails the frame and names the figure and hand; set `HCDBG=1` to print the bones. Report the HAND_CHECK line next to CHECK 0. The grip fit runs while posing, so the bus shots take ~10-17 s of CPU per frame before the GPU starts (the check takes about an hour).
   - `-- clip 10 1 all`: people, the dog, the bag, the scanner and the camera against the bus, seats, poles, doors and each other; read `clip.json`. Cloud result (11 Dec, real people + grip fit): hook 0, bagshot 0, board 5, free 4, lap 4, check 4, uneasy 6, photo 0, freeze 0, slip 0, complain 0, rule 0, route 0, lost 0, tip 4, send 0. All are known soft contacts, accepted: his hands resting on the bag or the dog (1-2 cm into fabric or fur), the bag resting on his thighs (under 1 cm), the walker's soft bag brushing his jeans (2-3 cm), his shoes at the bus floor edge when he steps on and off (up to 3 cm), and during the lift in `uneasy` his hands carrying the dog (fur) and one frame of a hand against the bus wall. The hand check (HAND_CHECK hits 0) is the strict test for fingers; the clip check also counts soft fabric and fur contact. A pair or shot that isn't in this list, or a count clearly higher: stop and report.
   - `-- motion 25 4 all` with `GRIPFIT=0` set (the motion dry run tracks roots, heads and hand positions, which the finger fit doesn't change; never set GRIPFIT=0 for `check`, `clip`, stills or the render), then `python ..\..\..\pipeline3d\longform\motioncheck.py motion`. Cloud result (11 Dec, real people + grip fit): 17 events, all planned (see 6c). Anything new: stop and report.
4. **Estimate** from step 2: 1,100 frames x seconds per frame (seqmb splits the 256 samples over the motion-blur sub-frames, so expect about the still time per frame). Daylight street, bus glass, Megascans, real people and the dog's hair: the guess is 10-24 hours. Report the estimate before starting if it's over ~12 hours, and plan so the render pauses at a shot boundary by Friday 20:00.
5. **Final render:** start it detached with a hidden window (`Start-Process -WindowStyle Hidden`) running `blender -b --python shots.py -- seqmb 100 256 all`. It writes `out\<shot>\<frame>.jpg`, skips frames already on disk (a stopped run resumes when started again) and keeps `progress.json`. The log must show OPTIX, the Megascans pavement and no missing assets. To pause cleanly (a Reel that comes first, or Friday 20:00), stop between frames, and only with Mads's own yes (the PC's auto mode refuses otherwise); rerun the same command to resume. Run the progress loop (6b) beside it.
6. **Plate:** `python make_plate.py` (set `FFMPEG`/`FFPROBE` to `C:\Users\madso\tools\ffmpeg\bin\...` if they're not on PATH). It must print `plate frames 1100 expected 1100`.
7. **Overlay:** `cd ..\remotion`, `npm install`, `node render.mjs Reel24Plate out\Reel24Plate.mp4` (set `CHROME` to the installed Chrome if Remotion can't find one).
8. **Sound + level:** from `reels\24-hunden`: `ffmpeg -y -i sound\mix.flac out\mix.wav`, then `bash tools/finish.sh remotion/out/Reel24Plate.mp4 out/reel-24-pro-v1.mp4` (Git Bash). It levels to about -16 LUFS. Copy `reel-24-pro-v1.mp4` to `OneDrive\Afgiftsklage\Video\reel-24-pro\`. Never overwrite an earlier version (a later run is v2, v3...).
9. **Checks on the finished file** (moving clips, not stills): section 6c (frame to frame), YDIF mean for the whole Reel and per shot (target 3.3-4.6 overall; flag any shot above 8), no still longer than 1.5 s, no text cut off at the frame edge, captions at most 2 lines and never on the slip's, the letter's or the photo's own text, the "historie 24" tag only from 3.0 s, the end card shows "Læs mere på afgiftsklage.dk" with "Flere rigtige sager om kontrolafgifter · @afgiftsklage" under it, the two photo rings sit on the dog and on the empty bag, the 500 kr. badge sits under the slip (not on it), the route labels sit beside their dots, the voice is in front of the music and effects, every cue on its word.
10. **Speech check:** transcribe `reel-24-pro-v1.mp4` with Whisper (if Whisper isn't on the PC, skip it and say so: the cloud runs it when the file is staged) and compare with the script in section 7.
11. **Report and stop:** commit sources locally on the worktree with author `Claude <noreply@anthropic.com>` (never Mads's name), copy the source folder (without `out\` frames) to `OneDrive\Afgiftsklage\Backup\reel-24-pro-src\`, and stage `reel-24-pro-v1.mp4`, `plate.mp4` (as `plate-v1.mp4`), `Reel24Plate.mp4` (as `overlay-v1.mp4`) and the test stills to `/mnt/project-files/social/gap-reels-2026-12/reel-24/pro-v1/`. Report: file path, length, LUFS, render time, seconds per frame, the check results (6c, clip, YDIF per shot, speech). Write the last progress update ("Waiting for Mads's check") and stop. Don't start the next Reel's build.

## 6b. Progress file for Mads's queue progress bar (required)
While any Reel 24 job runs, run a small separate PowerShell loop beside it that never touches the render. Every ~2 minutes it writes `C:\Users\madso\OneDrive\Afgiftsklage\Video\render-status\current.json` (UTF-8, create the folder if missing, write to a temp file then rename):
```json
{"job":"Reel 24 Hunden på skødet","stage":"Rendering shots","frames_done":0,"frames_total":1100,"shots_done":0,"shots_total":16,"started":"2026-12-21T09:10:00+01:00","updated":"2026-12-21T09:12:00+01:00","eta":null,"note":"one short line"}
```
- `stage` is one of: Building shots | Look test | Rendering shots | Edit + sound | Done | Waiting for Mads's check.
- `frames_done`: count the .jpg files under `reels\24-hunden\blender\out\*\` against 1100. `shots_done`: shots whose folder has all its frames (`-- spans` prints the ranges; they add up to 1100).
- `started`/`updated`/`eta` in ISO 8601 with +01:00; `eta` from the measured seconds per frame, null before the first frames.
- When the job ends, write a last update with stage "Waiting for Mads's check", then stop the loop.

## 6c. Frame-to-frame comparison pass (required before "checked")
Mads, 6 Dec 2026: "you say it's checked frame by frame, but you're not comparing frames". For the raw frames and the final mp4:
1. Run `python ..\..\..\pipeline3d\longform\framediff.py <mp4 or frame folder>` (Blender's bundled python works). It flags BROKEN, JUMP, FREEZE and BLACK frames, skips cuts, and writes strips (n-2 .. n+2 with changed cells outlined). Also look for objects that vanish and return, doors not reaching their end pose, the bus or figures jittering, the dog or the bag going through his legs, the seat or the window, the inspector through a pole.
2. Look at every flagged strip (save them to `Video\reel-24-pro\framecheck\`), fix the cause in the scene, re-render only those frames (rename them out of `out\` into `out\_old\` and rerun step 5; it renders only what's missing), and repeat until clean.
3. Planned events, not errors (the cloud motioncheck found exactly these): the slip slam at 0.10 s (camera jolt); the whip at 4.65-5.0 s; the dog wriggling from 12.97 s; the inspector's head at 15.2 s (eased turn); into the flash at 15.5 s and the cut to the frozen photo; the slip landing on the bag at 20.0 s; the start of the push through the paper at 21.6 s, the paper filling the frame at 22.0-22.1 s and the camera coming out of the paper at 22.13 s; the TABT stamp slam at 30.55 s and the blur starting at 30.83 s; his step down from the bus onto the pavement at 33.0 s; the bag's handles (motioncheck tracks them because their names contain `_hand`): they move with the bag in the wriggle at 13.73 s (a JITTER = the wriggle itself), the bag's push to the window seat (starts at 14.00 s, turns towards the seat at 14.17 s) and the push through the paper at 22.0 s; his step up into the bus at 6.43 s (his head rises with the 40 cm step, a KINK on `walker_head`); the dashboard light `dash` at 15.13 s (BLINK, minor); the dog wriggling, being lifted and landing on his lap at 12.97, 13.90 and 14.33 s; the street lamps and windows behind the whip at 4.70-4.90 s; the bus pulling away from 33.55 s. The overlay adds a white flash at 15.54 s and the rewind streaks at 4.65-5.2 s.
4. Report frames compared, frames flagged, causes fixed and the final result. Only then is the cut "checked".

## 6d. End card + running number (Mads 7 Dec 2026, Reels 18-27)
Already built into the Remotion overlay (never baked into Blender frames): the end card line "Flere rigtige sager om kontrolafgifter · @afgiftsklage" under "Læs mere på afgiftsklage.dk", and the small corner tag "Afgiftsklage · historie 24" from 3.0 s. Never "Sag" or "nr.". Check both in the finished file.

## 6e. Overlap check (instead of the phone-hand check)
There is no phone in a hand in this Reel, so the hand.py v2.1 phone check doesn't apply. The scanner is held in the inspector's hand: `-- clip 10 1 all` tests every 2nd frame of every figure part, the dog, the bag and the scanner against the meshes they touch, and the camera inside a mesh. A flagged frame: fix the pose, re-render those frames, run 6c again.

## 7. Script and facts (what the speech check compares against)
1. 500 kr. i kontrolafgift. 2. For en lille hund. 3. Og den havde sin egen taske med. 4. Du stiger på bussen med hunden i tasken. 5. Små hunde i taske kører gratis. 6. Tasken ligger på dit skød. 7. Så kommer kontrollen. 8. Hunden bliver urolig. 9. Du tager den op. 10. Kontrolløren tager et billede. 11. Hunden sidder på dit skød. Ikke i tasken. 12. Uden taske skal hunden have børnebillet. 500 kr. 13. Du klager: Den var kun ude under kontrollen. 14. Ankenævnet for bus, tog og metro: Tasken gælder hele turen. Også under kontrollen. Du tabte. 15. Hunden bliver i tasken, til I står af. Send den til en, der altid har hunden med i bussen.
- On screen: Movia, linje 400S, Ishøj St. kl. 09.36, 500 kr., sag/afgørelse 26-0186, 2. september 2026, TABT. Never "enstemmigt" (the decision gives no vote count), never "FASTHOLDT" on the stamp. The photo is our drawing and always says "tegnet af os". No names, ages, home town or health.

## 8. Rules (always)
- Animated only, never AI-generated video or images. No AI label.
- Never post, upload or book anything. Mads approves the full cut first; a cloud thread books it.
- Never type passwords, create accounts, sign in or spend money. Don't touch API keys. Install nothing.
- Never delete files: rename them instead. Never import PIL in anything Blender runs.
- One PC job at a time. Reels go ahead of long videos. Pause cleanly by Friday 20:00 (no weekend jobs unless Mads says so). Stopping a running render needs Mads's own yes.
- Outputs go under `OneDrive\Afgiftsklage\Video\reel-24-pro\` with version numbers. Never overwrite an earlier version.
- On a failure or unclear state: stop and report, don't improvise around it.

## 9. BRIEF-CHECKLIST (10 Dec 2026) line by line
| checklist line | where in this brief |
|---|---|
| Cycles pro look, OPTIX, no look.missing, assets in afk-assets (never fetch) | 2, 5.2, 5.5 |
| Megascans pavement, log `look.mega = ['pave:megascans\pave@3.2m']` | 1, 2, 5.2 |
| Camera presets + Cutroom (PR 19); same place = one eased move; camera-made transitions planned | 1, 3, 4, 5.3 camcheck, 6c.3; music via Cutroom (2) |
| Phone hand v2.1 + overlap check | 6e (no phone here; clip check covers figures, dog, bag, scanner) |
| Shared real people (pipeline3d/humans, humans.blend in afk-assets\humans) + PC smoke test of the figures | 1, 2, 5.2 (VRAM + s/still) |
| Realistic machines (pipeline3d/props) | 1, 2 (the inspector's scanner is `props.upgrade_scanner`) |
| Grasp fit (human.AUTO_GRASP, hand_check in `-- check`, 11 Dec; PR 24 for the upgraded scanner) | 2, 5.3 (HAND_CHECK hits 0; grip fit on scanner, bag handles, hands on bag and dog) |
| Real-world look (white metro, dim screens, real glass) | bus glass is real glass in the GLB bus; no metro or phone screens in this Reel |
| End card + follow line + "historie N" tag from 3.0 s, Remotion overlays; captions max 2 lines, never on the case paper | 6d, 5.9 |
| Narrator in front; calm music bed, ducked; mixed in the cloud if not on the PC | 2 (sound/mix.flac with music), 5.8, 5.9 |
| Plate from numbered hard-linked sequence at -framerate 30, prints N/N | 2, 5.6 (1100/1100; tested in the cloud with dummy frames) |
| Smoke test + full estimate; `-- check` 0 errors | 5.2, 5.3, 5.4 |
| framediff + YDIF per shot, strips looked at; Whisper speech check | 6c, 5.9, 5.10 |
| Resumable; detached hidden window; progress file every ~2 min | 5.5, 6b |
| Never delete, no PIL, install nothing, sign in to nothing; worktree, never switch the main checkout's branch | 5.1, 8 |
| One job at a time, Reels first, pause by Fri 20:00 | 1, 5.4, 8 |
| Stopping a render needs Mads's yes; pause at shot boundaries | 5.4, 5.5, 8 |
| Outputs in `OneDrive\Afgiftsklage\Video\reel-24-pro\`, versioned | 5.8, 8 |
