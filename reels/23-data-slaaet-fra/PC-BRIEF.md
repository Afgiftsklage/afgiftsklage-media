# Reel 23 "Data slået fra": PC brief (pro look, Blender Cycles on "madsifr")

Self-contained: the PC can't read the project's memory, so every rule it needs is in this file.

## 1. What this is and what's already decided
- Gap Reel 23, slot Sun 27 Dec 2026 19:00 (IG, FB, YouTube). Metro, 750 kr., Ankenævnet for Bus, Tog og Metro, decision 25-0350 (17 Dec 2025, upheld, unanimous).
- Mads approved the script on 3 Dec 2026. Cut 1 (cloud, three.js) was made before the newer video methods, so on 10 Dec 2026 Mads put it in the PC queue for a Blender pro-look rebuild: *"wait for blender (putting them in the queue) as they are all made before a lot of video changes"*. The story, the 15-line script, Isabella's voice take and all timings stay exactly as in cut 1. Every shot is rebuilt in Blender with the approved pro look (look=1: Cycles, real materials, OptiX).
- The scene is already built and framed in the cloud (`reels/23-data-slaaet-fra/blender/shots.py`), on the long-video kit (`pipeline3d/longform/lkit.py`) with Mads's own hand (`pipeline3d/longform/hand.py` v2.1), the walk-in metro station (`lf.build_station`) and the carriage (`pipeline3d/blender/metro.py`). The PC job is: smoke test, checks, the final Cycles render, the plate, the Remotion overlay, sound + music, and the checks on the finished file.
- Queue order (PC queue thread): Reels 20, 21, 22, then 23. Runs only when the queue thread hands over the turn, and only after Reel 22 has passed Mads's check (one Reel at a time). Weekdays only (pause cleanly by Fri 20:00).

## 2. Files
Branch `claude/project-thread-wb3r2s` of `Afgiftsklage/afgiftsklage-media` (GitHub says the repo moved from afgiftsklage/afgiftsklage-media; both URLs work). Use the commit given in the hand-over message, or the branch head.
- `reels/23-data-slaaet-fra/blender/shots.py`: the 15 shots. `tex/` holds cut 1's phone screens, the system pop-up, the slip, letter, terms page, stamp and the station sign as PNGs (baked from the Remotion drawings by `remotion/bake.mjs`).
- `reels/23-data-slaaet-fra/blender/make_plate.py`: joins the rendered frames into `remotion/public/plate.mp4`.
- `reels/23-data-slaaet-fra/remotion/`: composition `Reel23Plate` = the plate + captions, chips, route map, rewind, the yellow "Ægte sag fra klagenævnet" tag, "Afgiftsklage · historie 23", end card, grade.
- `reels/23-data-slaaet-fra/sound/mix.flac`: the voice + effects mix (voice in front, real ElevenLabs metro sounds ducked), rebuilt 10 Dec for the Blender timing. `sound/voice.flac`: the voice stem.
- `pipeline3d/cutroom/jobs/reel-23.json`: the calm music bed (see step 8).
- The branch includes media repo main up to PR 19: `pipeline3d/blender/look.py` (pro look), Megascans (PR 18), the camera presets (`cam.py`, `CAMERA.md`) and Cutroom (`pipeline3d/cutroom`). The Reel 23 cameras use the same camera-made transitions (push past the cheek, pull back through the head, rack focus, push into paper).
- Real-world look (already in shots.py): the carriage is closed and white inside (Reel 19's 9 Dec fix), phone screens are dim display glass (image at 0.42, face light at 35 %), the platform screen doors and carriage windows are real glass, the station floor is polished granite.
- Assets: already on the PC in `C:\Users\madso\afk-assets` (never fetch them again). look.py finds them as `<repo>\..\afk-assets`, so the worktree must sit directly in `C:\Users\madso\` (or set `AFK_ASSETS=C:\Users\madso\afk-assets`).

## 3. Shot list (times from the voice take; 36.57 s, 30 fps, 1080x1920, 1,097 frames)
| # | id | time (frames) | picture (one subject per shot) |
|---|---|---|---|
| 1 | hook | 0.00-3.15 (0-93) | dark set, his phone close (POV), red low battery; his thumb turns "Mobildata" off; slow push |
| 2 | para | 3.15-4.66 (94-139) | no cut from 1: same screen, the green "Checket ind" pill; ends with the one whip (the camera swings up and away into the rewind) |
| 3 | crew | 4.66-6.97 (140-208) | Havneholmen St., wide from behind: the three walk in single file and stop in a little triangle at the screen doors; at the end one eased push that comes in behind his head along the phone's axis and through his head (a wipe) into his view |
| 4 | batt | 6.97-8.19 (209-245) | no cut from 3: his POV, battery red |
| 5 | swipe | 8.19-10.36 (246-310) | no cut: the swipe close in his POV, the green pill; only then his view eases back (body hidden) so both colleagues frame the phone and lean in on "og de ser det"; it eases back in across the cut to 6, before the first toggle |
| 6 | off | 10.36-12.43 (311-372) | POV: the two tiles flick off, staggered (data, then GPS) |
| 7 | popup | 12.43-15.50 (373-464) | POV: the phone's own pop-up "For a better experience ..." (English, as on his screen); slow push; rack focus out |
| 8 | lost | 15.50-17.55 (465-526) | platform: the train leaves; the route map overlay (app line stops, train dot runs on); rack focus in and out |
| 9 | out | 17.55-19.99 (527-599) | carriage, his POV: THE moment: green turns to the empty check-in screen. No ping, the sound and music drop out |
| 10 | check | 19.99-22.06 (600-661) | no cut from 9: the camera pulls straight back out through his head (it fills the frame for 2-3 frames: a wipe) to behind him down the aisle; the inspector walks in, his phone reaches out, the slip flies in a high arc over the heads and hangs, facing us (slam at 21.80); last 0.4 s the camera goes into the white slip |
| 11 | klage | 22.06-25.09 (662-752) | desk: out of the white paper onto the complaint letter |
| 12 | terms | 25.09-28.54 (753-855) | no cut from 11: the camera pans along the desk; the app terms slide in, the yellow marker sweeps two lines |
| 13 | lose | 28.54-29.53 (856-885) | no cut from 12: the stamp slams on the terms (28.85), red light pulse; rack focus out |
| 14 | tip | 29.53-32.94 (886-987) | platform POV, train in with doors open: toggles stay on, cyan pulse at 32.37; rack focus in |
| 15 | send | 32.94-36.57 (988-1096) | no cut from 14: the camera pulls straight back out through his head to the same wide view as shot 3; they board one after another (the yellow colleague, him, the blue colleague), the doors close, the train leaves; end card |

## 4. Camera rule (Mads 7 + 8 Dec 2026, applies to every Reel)
"The camera moves a bit too much ... not allowing us to focus on one thing." Keep the eased, motivated style, but: each shot holds ONE subject, at most one camera move (only to reveal or follow), otherwise a barely visible drift. At most one whip in the Reel (here: shot 2 into the rewind). No swings round a figure. A rack focus counts as the shot's move. Target: mean motion (ffmpeg signalstats YDIF mean) inside Reel 3's band, 3.3-4.6.
**Same place: move, don't cut (8 Dec).** When the next subject is in the same place, hand over with one eased camera move; cut only when the place or time changes. In Reel 23 this joins 1-2 (dark set), 3-4-5-6-7 (platform: wide, past his cheek into his view), 9-10 (carriage: POV, straight back out through his head), 11-12-13 (desk, one camera along it) and 14-15 (platform: POV, back out through his head to the wide). The real place/time changes are camera-made: the whip (2-3, about 4.33-4.66 s), rack focus (7-8 at 15.50, 8-9 at 17.55, 13-14 at 29.53) and the push into the white slip (10-11 at 22.06). The cameras in shots.py already follow this; don't add moves.

## 4b. Phone screens (Mads 10 Dec 2026)
Whenever a phone screen is shown, it faces the camera with at most a slight natural tilt (slightly tilted looks better than dead square), never tilted down or away, and the screen content is sharp and readable. shots.py does this for every screen moment (the POV cameras sit on the screen's axis with about 3 degrees of tilt; the moves into his view come in along that axis). Check it on the smoke stills and in 6c; in the wide shots the phone in his hand is small and is not a screen moment.

## 4c. Preview stills approved (Mads 10 Dec 2026 19:59 CET)
Mads saw 8 cloud preview stills with the overlay (/mnt/project-files/social/gap-reels-2026-12/reel-23/preview-stills/) and said yes, and that they like the first-person POV style as a way to set our content apart. Keep the framing as built. After that the hook was fixed: the phone sits a little lower (tgt_dz 0.01 in `void()`) and the line under "750 kr." is one line at 68 px, so no caption touches the phone.

## 4d. Real people (Mads 10 Dec 2026 picked option A; replaces the vinyl pawns)
- Every person is a real human figure from the shared cast (`pipeline3d/humans`, read its HUMANS.md): him `pax_m`, colleagues `pax_f` (ochre sweater) and `pax_m2` (teal tee), the metro inspector `insp_b` + `dress_inspector(P, 'bus')` + the kit scanner, two waiting passengers and three seated riders. Walks are the kit's motion-capture walk (phase on distance walked), riders use `sit()`, the inspector `hold_scanner()` aimed at his phone. The scanner is the shared rugged handheld from `pipeline3d/props` (`props.upgrade_scanner`, Mads approved the machine props 10 Dec 2026); its screen turns to 'bad' (not valid) just after he holds out his phone. Reel 23 has no other machine (the check-in is in the app).
- Library: `humans.blend` (about 230 MB, the 10 Dec 20:44 version or later) goes to `C:\Users\madso\afk-assets\humans\humans.blend` (copy it from the project files folder `humans/` if the PC doesn't have it). If it lives elsewhere set `AFK_HUMANS=<path>`. Without it the scene stops at build: report, don't improvise.
- His phone is a real-size phone (screen 6.8 x 14.3 cm) in his real right hand; the lkit screen drawings sit on it scaled (PK in shots.py) and every POV camera distance scales with it. In POV shots only his head is hidden (`human.hide_head`), so his arm, hand and chest can show, as in a real first-person view. The thumb rests on the lower, empty part of the screen and slides the swipe knob in shot 5 (`human.thumb`).
- Shot 5's ease-back is now his gaze lifting from the phone to the two colleagues who step in and lean over it (real eyes can't pull back).
- `R23_FIGS=pawn` brings back the old pawn version; never use it for the final.
- In 6e, the hand-vs-phone check of the old pawn hand doesn't apply to the human hand (one skin mesh); check the phone hand by eye in the 6c strips of the POV shots instead: fingers round the far edge, thumb on the screen, nothing through the phone.

## 5. Steps and gates
Use the PC's Blender (the same one the Danish/English jobs and Reel 19 used) as `blender -b --python shots.py -- <mode> ...`, run from `reels\23-data-slaaet-fra\blender`. look=1, city=0 and mega=1 are the defaults in shots.py. Start every long step detached with a hidden window (`Start-Process -WindowStyle Hidden`), so it survives the session.
1. **Checkout.** New worktree next to the existing repo, never switching the branch of the main checkout: `cd C:\Users\madso\afgiftsklage-media`, `git fetch origin claude/project-thread-wb3r2s`, `git worktree add C:\Users\madso\afgiftsklage-media-r23 FETCH_HEAD`. Close Wallpaper Engine and Medal while rendering (they take 11-25 % of the GPU).
2. **Smoke test** (stills at final settings): `blender -b --python shots.py -- still 100 256 hook@1.5 crew@6.0 swipe@9.8 popup@13.5 check@21.2 klage@23.5 send@35.0`. Then open `log_still.json`: `look.device` must be OPTIX (or CUDA), no `look.missing` (granite_tile must load), no `EXC`. ALSO search the console output for `Error in bpy.app.handlers`: in still mode a pose error is only printed, and the frame renders with the previous pose. Any of these: stop and report. Report seconds per still. Copy the stills to `OneDrive\Afgiftsklage\Video\reel-23-pro\tests\v1\`.
   - Megascans: `mega=1` is set, but Reel 23 has no street pavement (the underground station floor is `granite_tile`, as in Reel 19 v5, and the other sets are a carriage and a desk), so NO `look.mega` line is expected. That's correct, not a fault.
3. **Dry-run checks** (no rendering): `-- check 10 1 all` (must print `CHECK 0 distinct errors`), `-- clip 10 1 all` (people and hands vs solids, see 6e; must print `CLIP <shot> 0` for all 15 shots; read `clip.json`), `-- motion 25 4 all` then `python ..\..\..\pipeline3d\longform\motioncheck.py motion`. The cloud ran all three on 10 Dec (results in section 6f); the PC repeats them because the PC's Blender may differ. Anything new: stop and report.
4. **Estimate** from step 2: frames x seconds per still (seqmb splits the 256 samples over its sub-frames, so expect roughly the still time per frame, more on fast frames). Give the full estimate (1,097 frames) before starting, and report it if it's over ~12 hours.
5. **Final render:** `blender -b --python shots.py -- seqmb 100 256 all`. It writes `out\<shot>\<frame>.jpg`, skips frames already on disk (a stopped run resumes when started again), and keeps `progress.json`. Each render log must show OPTIX and no missing assets. Plan pauses at shot boundaries (`-- spans` prints them); stopping a running render needs Mads's own yes.
6. **Plate:** `python make_plate.py` (set `FFMPEG`/`FFPROBE` to `C:\Users\madso\tools\ffmpeg\bin\...` if they're not on PATH). It builds one numbered, hard-linked image sequence read at `-framerate 30` (never a concat list plus fps) and must print `plate frames 1097 expected 1097`.
7. **Overlay:** `cd ..\remotion`, `bash ../../../pipeline3d/assets/install.sh .` (Git Bash; copies the kit models the cut 1 composition imports), `npm install` (project packages only), `node render.mjs Reel23Plate out\Reel23Plate.mp4` (set `CHROME` to the installed Chrome if Remotion can't find one).
8. **Sound, music + level** (Git Bash, from `reels/23-data-slaaet-fra`):
   - `python ../../pipeline3d/cutroom/cutroom.py ../../pipeline3d/cutroom/jobs/reel-23.json sound` (the calm, code-made music bed, ducked to about 32 % under the voice; it stops for THE moment 17.55-19.83 s and for a beat before the stamp; prints `OK: the voice is in front`).
   - `python tools/add_music.py` (lays the music under `sound/mix.flac`, writes `out/mix.wav`, runs check-mix; must print `OK: the voice is in front`).
   - `bash tools/finish.sh remotion/out/Reel23Plate.mp4 out/reel-23-pro-v1.mp4` (levels to about -16 LUFS). Copy it to `OneDrive\Afgiftsklage\Video\reel-23-pro\`. Never overwrite cut 1 or an earlier version.
   - If Python on the PC lacks numpy/scipy, don't install anything: skip the music, finish with `ffmpeg -y -i sound/mix.flac out/mix.wav` then finish.sh to `reel-23-pro-v1-voiceonly.mp4`, and say so; the cloud adds the music from the plate.
9. **Checks on the finished file** (moving clips, not stills): section 6c (frame to frame), YDIF mean for the whole Reel and per shot (target 3.3-4.6 overall; flag any shot above 8), no still longer than 1.5 s, no text cut off at the frame edge, captions at most 2 lines and never on the paper's text, the "historie 23" tag only from 3.0 s, the end card shows "Læs mere på afgiftsklage.dk" with "Flere rigtige sager om kontrolafgifter · @afgiftsklage" under it, no caption over faces, hands, the phone screen, the slip or the doors, voice in front of effects and music, every cue on its word.
10. **Speech check:** transcribe the finished mp4 with Whisper (faster-whisper if it's on the PC; if not, say so and the cloud does it) and compare word by word with the script in section 7: skipped/extra/garbled words, wrong numbers (750 kr., 2 procent), names (Havneholmen, Nordhavn, Østerport, klagenævnet for bus, tog og metro), odd Danish pronunciation.
11. **Report and stop:** commit sources locally on the worktree with author `Claude <noreply@anthropic.com>` (never Mads's name), copy the source folder (without out/ frames) to `OneDrive\Afgiftsklage\Backup\reel-23-pro-src\`, stage the mp4, `plate.mp4` (as plate-v1.mp4) and the test stills to `/mnt/project-files/social/gap-reels-2026-12/reel-23/pro-v1/` if the PC can reach it (else leave them in OneDrive and say where), and report: file path, length, LUFS, render time, seconds per frame, the check results (6c, 6e, YDIF per shot, speech). Write the last progress update ("Waiting for Mads's check") and stop. Don't start the next job's build.

## 6b. Progress file for Mads's queue progress bar (required)
While any Reel 23 job runs on the PC, run a small separate hidden PowerShell loop beside it that never touches the render. Every ~2 minutes it writes `C:\Users\madso\OneDrive\Afgiftsklage\Video\render-status\current.json` (UTF-8, create the folder if missing, write to a temp file then rename):
```json
{"job":"Reel 23 Data slået fra","stage":"Rendering shots","frames_done":0,"frames_total":1097,"shots_done":0,"shots_total":15,"started":"2026-12-14T09:10:00+01:00","updated":"2026-12-14T09:12:00+01:00","eta":null,"note":"one short line"}
```
- `stage` is one of: Building shots | Look test | Rendering shots | Edit + sound | Done | Waiting for Mads's check.
- `frames_done`: count the .jpg files under `reels\23-data-slaaet-fra\blender\out\*\` against 1097. `shots_done`: shots whose folder has all its frames (frame ranges in section 3, or `-- spans`).
- `started`/`updated`/`eta` in ISO 8601 with +01:00; `eta` from the measured seconds per frame, null before the first frames.
- When the job ends, write a last update with stage "Waiting for Mads's check", then stop the loop.

## 6c. Frame-to-frame comparison pass (required before "checked")
Mads, 6 Dec 2026: "you say it's checked frame by frame, but you're not comparing frames". For the raw frames and the final mp4:
1. Run `python ..\..\..\pipeline3d\longform\framediff.py <mp4 or frame folder>` (Blender's bundled python works). It flags BROKEN, JUMP, FREEZE and BLACK frames, skips cuts, and writes strips (n-2 .. n+2 with changed cells outlined). Also look for objects that vanish and return, doors not reaching their end pose, the train or figures jittering, limbs through seats, poles, screen doors or the phone.
2. Look at every flagged strip (save them to `Video\reel-23-pro\framecheck\`), fix the cause in the scene, re-render only those frames (rename them out of `out\` and rerun step 5; it renders only what's missing), and repeat until clean.
3. Planned events are not errors: the whip (about 4.33-4.66 s); the push in behind his head and through it into his view (about 6.07-6.97 s; the back of his head fills the frame for 2-3 frames: a wipe); the pull-backs straight out through his head at about 19.8-20.3 s and 32.5-32.7 s (the back of his head fills the frame for 2-3 frames, then he reappears: a wipe); the rack focuses at 15.50, 17.55 and 29.53 s; the slip slam at 21.80 s; the push into the white slip and out onto the letter at 22.06 s; the terms sliding in at 25.0 s; the stamp slam at 28.85 s; the train doors (open in tip, close at about 35.2 s).
4. Report frames compared, frames flagged, causes fixed and the final result. Only then is the cut "checked".

## 6d. Follow ask on the end card + running number (Mads 7 Dec 2026, Reels 18-27)
Already built into the Remotion overlay (never baked into Blender frames): end card line "Flere rigtige sager om kontrolafgifter · @afgiftsklage" under "Læs mere på afgiftsklage.dk", and the small corner tag "Afgiftsklage · historie 23" from 3.0 s. Never "Sag" or "nr.". Check both in the finished file.

## 6e. Hand vs phone check (Mads 7 Dec 2026: "Dont make the hand go through the phone")
Every phone in a hand uses Mads's hand (hand.py v2.1), never a sphere fist. `-- clip 10 1 all` tests every 2nd frame: each figure part against the meshes it touches (BVH), the hand, fingers, thumb and forearm against their own phone, and the camera inside a mesh; results in `clip.json`. The phone sits on the fingers and palm, never inside them. A flagged frame: fix the pose, re-render those frames, and run 6c again. In the POV shots (hook, para, batt, swipe, off, popup, out, tip) his own body is hidden on purpose; only the arm and hand show.

## 6f. Cloud check results (10 Dec 2026, Blender 5.3 bpy, CPU)
- `check 10 1 all`: CHECK 0 distinct errors.
- `clip 10 1 all`: CLIP 0 in all 15 shots (the walk-in is single file, the colleagues stand clear of the screen doors, the carriage poles stand under the hand rail out of the inspector's path, the slip flies above the seated heads, the three board one after another into clear spots).
- `motion 25 4 all` + motioncheck: the flags left are the planned ones in 6c.3 plus walk-cycle KINKs on walking figures, the first frames of each eased move (about 6.07, 9.06, 10.06, 19.75, 24.9, 28.3, 32.44 s), and big pixel steps on objects far outside the frame while the camera turns (ignore those; they're never on screen).

## 7. Script (Isabella, one take; facts on screen stay as in cut 1)
1 "750 kr. for at slå mobildata fra." 2 "Selvom du var checket ind." 3 "Du og to kollegaer skal med metroen." 4 "Batteriet er lavt." 5 "Du swiper check ind, og de ser det." 6 "Så slår du data og GPS fra." 7 "Telefonen skriver bare: 'for en bedre oplevelse'." 8 "Men nu kan appen ikke følge din tur." 9 "Så den checker dig ud. Uden besked." 10 "Ved kontrollen er du ikke checket ind." 11 "Du klager til klagenævnet for bus, tog og metro." 12 "Men appens vilkår kræver GPS slået til hele turen." 13 "Du taber." 14 "Checket ind i appen? Så lad data og GPS være tændt." 15 "Send den til den, der altid kører på 2 procent strøm."
Facts on screen: Metro, 750 kr., Havneholmen → Nordhavn, fre. 22. aug. 2025, kontrol efter Østerport St., Ankenævnet for Bus, Tog og Metro, sag 25-0350, enstemmigt. The pop-up comes from the phone's own system ("telefonen", not the app). No rule numbers spoken or shown. No names, ages, home town or nationality.

## 8. Rules (always)
- Animated only, never AI-generated video or images. No AI label. No company logos or uniforms copied from the real operator.
- Never post, upload or book anything. Mads approves the full cut first; a cloud thread books it.
- Never type passwords, create accounts, sign in or spend money. Don't touch API keys. Install nothing.
- Never delete files: rename them instead (e.g. `out\` to `out_v1\`).
- Never import PIL in anything Blender runs.
- One PC job at a time. Reels go ahead of long videos. On a failure or unclear state: stop and report, don't improvise around it.
- Outputs go under `OneDrive\Afgiftsklage\Video\reel-23-pro\` with version numbers; never overwrite an earlier version.
