# Reel 19 "Plus én": PC brief (pro look, Blender Cycles on "madsifr")

Self-contained: the PC can't read the project's memory, so every rule it needs is in this file.

## 1. What this is and what's already decided
- Gap Reel 19, slot Tue 15 Dec 2026 19:00 (IG, FB, YouTube). Metro, 750 kr., Ankenævnet decision 25-0323 (upheld 3-2).
- Mads, 7 Dec 2026, on cut 1: "Its good, just enchance it with the new updated quality". So the story, the 14-line script, the voice take (Isabella) and all timings stay exactly as in cut 1. Every shot is rebuilt in Blender with the approved pro look (look=1: Cycles, real materials, OptiX).
- The scene is already built and framed in the cloud (`reels/19-plus-en/blender/shots.py`), on the long-video kit (`pipeline3d/longform/lkit.py`) with Mads's own hand (`pipeline3d/longform/hand.py` v2.1) and the walk-in metro station and carriage. The PC job is: smoke test, checks, the final Cycles render, the Remotion overlay, sound, and the checks on the finished file.
- Runs only when the PC queue thread hands over the turn, and only after Reel 18 has passed Mads's check (one Reel at a time). Weekdays only (no PC jobs on Sat/Sun).

## 2. Files
Branch `claude/project-thread-i5ojes` of `Afgiftsklage/afgiftsklage-media` (GitHub says the repo moved from afgiftsklage/afgiftsklage-media; both URLs work). Commit: 1e71eac or later on this branch.
- `reels/19-plus-en/blender/shots.py`: the 14 shots. `tex/` holds cut 1's phone screens, slip, letter, Metro's log, stamp, ring and station sign as PNGs (baked from the Remotion drawings) and `tex/screens.json` (which screen image each frame shows).
- `reels/19-plus-en/blender/make_plate.py`: joins the rendered frames into `remotion/public/plate.mp4`.
- `reels/19-plus-en/remotion/`: composition `Reel19Plate` = the plate + captions, chips, rewind, tag, "Afgiftsklage · historie 19", end card, grade.
- `reels/19-plus-en/sound/mix.flac`: cut 1's finished mix (voice in front, SFX ducked). Timings are unchanged, so it is used as is.
- Assets: already on the PC in `C:\Users\madso\afk-assets` ("ALL 14 FILES OK" on 7 Dec). Skip the asset download. look.py finds them as `<repo>\..\afk-assets`, so the checkout must sit directly in `C:\Users\madso\` (or set `AFK_ASSETS=C:\Users\madso\afk-assets`).

## 3. Shot list (times from the voice take; 36.57 s, 30 fps, 1080x1920, 1,097 frames)
| # | id | time | picture (one subject per shot) |
|---|---|---|---|
| 1 | hook | 0.00-2.73 | dark desk, top-down: the slip lands (moving in frame one), his phone slides in at the right; slow push |
| 2 | missing | 2.73-4.90 | no cut from 1: the camera eases from the slip to the phone; the red glow pulses where "+1" should be; ends with the one whip (pull-out into the rewind) |
| 3 | platform | 4.90-6.65 | Enghave Brygge St.: the two hop in and stop at the edge; fixed wide, drift |
| 4 | yesterday | 6.65-9.74 | his POV on the phone: sheet, "+1" pops on (3D badge with glow), swipe |
| 5 | today | 9.74-12.30 | beside his head, the screen in front, the train arrives and the doors open behind it |
| 6 | reset | 12.30-15.27 | POV: check-out, the 3D "+1" flies off the screen |
| 7 | kontrol | 15.27-16.45 | carriage, from behind the two down the aisle: the inspector walks in |
| 8 | scan | 16.45-18.29 | no cut from 7: the camera pushes forward between the two into his view (his body is hidden once the camera reaches his head): the screen "Checket ind · 1 voksen", the scanner beside it, the inspector beyond |
| 9 | fine | 18.29-20.47 | no cut from 8: still his view, the camera pans to her as the slip flies past her head and hangs on her, facing us (lands on the word "750"); a red ring under her |
| 10 | complaint | 20.47-23.65 | desk: the letter, then Metro's log slides in; yellow marks, purple frame |
| 11 | board | 23.65-27.59 | no cut from 10: the camera pans along the desk from the papers to the phone; a marker ring round the missing "+1" |
| 12 | verdict | 27.59-30.15 | no cut from 11: the camera pans on to the slip; five token figures land (3 red, 2 grey), the stamp FASTHOLDT slams on it |
| 13 | tip | 30.15-32.51 | POV: tap, the "+1" pops on with a green glow, swipe |
| 14 | send | 32.51-36.57 | at the train door: both hop on, "+1" above her, the doors close |

## 4. Camera rule (Mads 7 Dec 2026, applies to every Reel)
"The camera moves a bit too much ... not allowing us to focus on one thing." Keep the eased, motivated style of moves, but: each shot holds ONE subject, at most one camera move (only to reveal or follow), otherwise a barely visible drift. At most one whip in the Reel (here: shot 2 into the rewind). No swings round a figure. A rack focus counts as the shot's move. Target: mean motion (ffmpeg signalstats YDIF mean) inside Reel 3's band, 3.3-4.6. The cameras in shots.py already follow this; don't add moves.
**Refined 8 Dec 2026 (Mads, after Reel 18 v3):** when the next subject is in the SAME place, don't cut: hand over with one eased camera move (pan, dolly or rack focus). That move counts as the shot's one move. Cut only when the place or time changes. In Reel 19 this joins 1-2 (desk), 7-8-9 (carriage, one continuous camera) and 10-11-12 (desk, one camera panning along it: papers, phone, slip). The real cuts are: 2-3 (rewind), 3-4, 4-5, 5-6 (yesterday/today), 6-7 (platform to carriage), 9-10 (to the desk), 12-13, 13-14. The hand-overs use smootherstep easing; motioncheck flags the first frames of each eased move from a held frame as KINK/POP, and those are expected (starts at about 3.0, 16.3, 18.0, 23.6, 27.4 s).

## 5. Steps and gates
Use the PC's Blender (the same one the Danish/English jobs use) as `blender -b --python shots.py -- <mode> ...`, run from `reels\19-plus-en\blender`. look=1 and city=0 are the defaults in shots.py.
1. **Checkout.** New worktree next to the existing repo, never touching other worktrees: `cd C:\Users\madso\afgiftsklage-media`, `git fetch origin claude/project-thread-i5ojes`, `git worktree add C:\Users\madso\afgiftsklage-media-r19 FETCH_HEAD`. Close Wallpaper Engine and Medal while rendering (they take 11-25% of the GPU).
2. **Smoke test** (3 stills at final settings): `blender -b --python shots.py -- still 100 256 hook@1.5 today@11.0 kontrol@16.0`. Then open `log_still.json`: `look.device` must be OPTIX (or CUDA), there must be no `look.missing` and no `EXC`. ALSO search the console output for `Error in bpy.app.handlers`: in still mode a pose error is only printed, and the frame renders with the previous pose. Any of these: stop and report. Report seconds per still. Copy the stills to `OneDrive\Afgiftsklage\Video\reel-19-pro\tests\`.
3. **Dry-run checks** (no rendering): `-- check 10 1 all` (must print `CHECK 0 distinct errors`), `-- clip 10 1 all` (people and hands vs solids; see 6e; read `clip.json`), `-- motion 25 4 all` then `python ..\..\..\pipeline3d\longform\motioncheck.py motion` (POP/KINK/JITTER/BLINK flags). The cloud already ran these; the PC repeats them because the PC's Blender may differ. Anything new: stop and report.
4. **Estimate** from step 2: frames x seconds per frame (seqmb renders 2-24 sub-frames per frame with the 256 samples split between them, so expect roughly the still time per frame, more on fast frames). Report the estimate before starting if it's over ~12 hours. The cloud estimate is 5-12 hours.
5. **Final render:** `blender -b --python shots.py -- seqmb 100 256 all`. It writes `out\<shot>\<frame>.jpg`, skips frames already on disk (a stopped run resumes when started again), and keeps `progress.json`. Each new-look render log must show OPTIX and no missing assets. To pause cleanly (for a Reel that comes first, a driver install, or Friday 20:00), stop the process between frames; rerun the same command to resume.
6. **Plate:** `python make_plate.py` (set `FFMPEG`/`FFPROBE` to `C:\Users\madso\tools\ffmpeg\bin\...` if they're not on PATH). It must print `plate frames 1097 expected 1097`.
7. **Overlay:** `cd ..\remotion`, `npm install`, `node render.mjs Reel19Plate out\Reel19Plate.mp4` (set `CHROME` to the installed Chrome if Remotion can't find one).
8. **Sound + level:** from `reels\19-plus-en`: `ffmpeg -y -i sound\mix.flac out\mix.wav`, then `bash tools/finish.sh remotion/out/Reel19Plate.mp4 out/reel-19-pro.mp4` (Git Bash). It levels to about -16 LUFS. Copy `reel-19-pro.mp4` to `OneDrive\Afgiftsklage\Video\reel-19-pro\`. Never overwrite cut 1.
9. **Checks on the finished file** (moving clips, not stills): section 6c (frame to frame), YDIF mean for the whole Reel and per shot (target 3.3-4.6 overall; flag any shot above 8), no still longer than 1.5 s, no text cut off at the frame edge, captions at most 2 lines, the "historie 19" tag only from 3.0 s, the end card shows "Læs mere på afgiftsklage.dk" with the line "Flere rigtige sager om kontrolafgifter · @afgiftsklage" under it, no caption over faces, hands, the phone screen, the scanner, the slip or the doors, voice in front of the effects, every cue on its word.
10. **Report and stop:** commit sources locally on the worktree with author `Claude <noreply@anthropic.com>` (never Mads's name), copy the source folder (without out/ frames) to `OneDrive\Afgiftsklage\Backup\reel-19-pro-src\`, and report: file path, length, LUFS, render time, seconds per frame, the check results (6c, 6e, YDIF per shot). Write the last progress update ("Waiting for Mads's check") and stop. Don't start the next Reel's build.

## 6b. Progress file for Mads's queue progress bar (required)
While any Reel 19 job runs on the PC, run a small separate PowerShell loop beside it that never touches the render. Every ~2 minutes it writes `C:\Users\madso\OneDrive\Afgiftsklage\Video\render-status\current.json` (UTF-8, create the folder if missing, write to a temp file then rename):
```json
{"job":"Reel 19 Plus én","stage":"Rendering shots","frames_done":0,"frames_total":1097,"shots_done":0,"shots_total":14,"started":"2026-12-08T09:10:00+01:00","updated":"2026-12-08T09:12:00+01:00","eta":null,"note":"one short line"}
```
- `stage` is one of: Building shots | Look test | Rendering shots | Edit + sound | Done | Waiting for Mads's check.
- `frames_done`: count the .jpg files under `reels\19-plus-en\blender\out\*\` against 1097. `shots_done`: shots whose folder has all its frames (frame ranges: `-- spans` prints them).
- `started`/`updated`/`eta` in ISO 8601 with +01:00; `eta` from the measured seconds per frame, null before the first frames.
- When the job ends, write a last update with stage "Waiting for Mads's check", then stop the loop.

## 6c. Frame-to-frame comparison pass (required before "checked")
Mads, 6 Dec 2026: "you say it's checked frame by frame, but you're not comparing frames". For the raw frames and the final mp4:
1. Run `python ..\..\..\pipeline3d\longform\framediff.py <mp4 or frame folder>` (Blender's bundled python works). It flags BROKEN, JUMP, FREEZE and BLACK frames, skips cuts, and writes strips (n-2 .. n+2 with changed cells outlined). Also look for objects that vanish and return, doors not reaching their end pose, the train or figures jittering, limbs through seats, poles or the phone.
2. Look at every flagged strip (save them to `Video\reel-19-pro\framecheck\`), fix the cause in the scene, re-render only those frames (delete them from out\ and rerun step 5; it renders only what's missing), and repeat until clean. Planned events are not errors: the whip at 4.6 s, the slip slam at 0.1 s, the stamp slam at 29.5 s, the slip landing on her at 18.4 s, the badge flying off at 13.2 s, and the moment his body is hidden as the camera reaches his head (about 16.7 s; the frame just before is filled by the back of his head).
3. Report frames compared, frames flagged, causes fixed and the final result. Only then is the cut "checked".

## 6d. Follow ask on the end card + running number (Mads 7 Dec 2026, Reels 18-27)
Already built into the Remotion overlay (never baked into Blender frames): end card line "Flere rigtige sager om kontrolafgifter · @afgiftsklage" under "Læs mere på afgiftsklage.dk", and the small corner tag "Afgiftsklage · historie 19" from 3.0 s. Never "Sag" or "nr.". Check both in the finished file.

## 6e. Hand vs phone check (Mads 7 Dec 2026: "Dont make the hand go through the phone")
Every phone in a hand uses Mads's hand (hand.py v2.1), never a sphere fist. `-- clip 10 1 all` tests every 2nd frame: each figure part against the meshes it touches (BVH), the hand, fingers, thumb and forearm against their own phone, and the camera inside a mesh; results in `clip.json`. The phone sits on the fingers and palm, never inside them. A flagged frame: fix the pose, re-render those frames, and run 6c again. In the POV shots (4, 6, 8, 13) his own body is hidden on purpose; only the arm and hand show.

## 7. Rules (always)
- Animated only, never AI-generated video or images. No AI label.
- Never post, upload or book anything. Mads approves the full cut first; a cloud thread books it.
- Never type passwords, create accounts or spend money. Don't touch API keys.
- Never import PIL in anything Blender runs.
- One PC job at a time. On a failure or unclear state: stop and report, don't improvise around it.
- Facts on screen stay as in cut 1: Metro, 750 kr., Saturday 28 June 2025, Enghave Brygge St., control about 10.25, 3 against 2, FASTHOLDT. No nationality, ages or names.

## 8. Fix 9 Dec 2026: close the carriage and make it white inside (Mads: "half of the metro is missing" + "in irl, the metro is white, inside")
The carriage from metro.build_carriage is cut open on the near (-y) side (built for wide shots from outside), so the fine shot (18.4-20.5 s) showed black void behind her. shots.py now hides that low wall, adds a full near wall with a window band, posts and a rail, raises the far wall and both end walls to the ceiling, and makes the walls and ends white (#eceeec) with a lighter grey floor (#5d6266). Seats stay blue. Cloud clip check on kontrol/scan/fine: only the known floor-ring decal. The carriage is ONLY in shots kontrol, scan and fine, so the change is frames 458-613 (156 frames); no other shot builds it (`-- spans` and the 'car' set in shots.py confirm).
1. In the r19 worktree: `git fetch origin claude/project-thread-i5ojes` and `git checkout FETCH_HEAD -- reels/19-plus-en` (keeps out\ frames). `blender\out\kontrol\`, `scan\`, `fine\` must be empty (old frames already moved to `out\_old_9dec\`).
2. Test still: `-- still 100 256 fine@19.2 kontrol@15.8`: white closed carriage, window band behind her, no black above any wall. Log: OPTIX, no look.missing, no handler errors. Copy them to `OneDrive\...\reel-19-pro\tests\` as fine-white.jpg and kontrol-white.jpg.
3. `-- seqmb 100 256 kontrol scan fine` (renders only the missing frames; ~2-2.5 h at ~53 s/frame). Progress file as 6b with frames_total 156.
4. Step 6 plate (must print 1097/1097), step 7 overlay (the captions from 15d2a2b are in), step 8 sound, saved as `reel-19-pro-v4.mp4` (never overwrite v1-v3).
5. 6c framediff on the new mp4, looking hard at 15.2-20.6 s (the kontrol -> scan -> fine moves; the slip landing at 18.4 s is planned). YDIF per shot for kontrol/scan/fine.
6. Stage `reel-19-pro-v4.mp4`, the new `plate.mp4` and the two test stills to `/mnt/project-files/social/gap-reels-2026-12/reel-19/` and report to the Reel 19 thread.

## 9. v5 full re-render, 9 Dec 2026 evening (replaces section 8; Mads: screen too bright, missing Reel 18-style camera transitions, "a lot of quality has been left out")
What changed in shots.py (commit given in the hand-over message; the branch head of claude/project-thread-i5ojes is fine):
- Phone screens are display glass now (image only as light at 0.42, dark base, light coat); the screen's face light is at 35 %; the screen lights no longer show as discs in the glass; the red +1 glows softly so "+1" is readable.
- Station: pale concrete walls and pillars, a polished granite floor (granite_tile from afk-assets), full-height glass platform screen doors along the edge with door gaps at the train doors (they slide open with the train doors in today and send).
- Carriage: glass windows (the tunnel lights rush past outside), plus the white closed interior from section 8.
- Desk: a dark walnut top (procedural, no file), a cool window light, a pen, soft city lights far behind.
- Transitions made by the camera across the cuts at 6.65, 9.74, 12.30 s (push through the phone screen), 20.47 s (through the white paper: the slip on her -> the complaint letter), 15.27, 30.15, 32.51 s (rack focus through blur). The rewind whip at 4.6 s stays. These are planned motion for 6c: the frames on both sides of each cut are close-ups or blurred on purpose.
Every frame changes, so this is a FULL render.
1. In the r19 worktree: `git fetch origin claude/project-thread-i5ojes`, `git checkout FETCH_HEAD -- reels/19-plus-en`. Rename `blender\out\` to `blender\out_v4\` (keep it; never delete). Old plate stays as it is.
2. Smoke test: `-- still 100 256 platform@6.0 yesterday@8.0 reset@13.25 fine@19.2 complaint@22.0 send@34.5`. Log: OPTIX, no look.missing (granite_tile must load), no handler errors. Report s/still: the glass may make the station and carriage slower; give the full estimate (1,097 frames) before starting. Copy the stills to `OneDrive\...\reel-19-pro\tests\v5\`.
3. `-- check 10 1 all` must print `CHECK 0 distinct errors` (the cloud clip/motion results come with the hand-over).
4. `-- seqmb 100 256 all` (resumable; pause between frames for the weekend rule, Fri 20:00). Progress file as 6b, frames_total 1097, job "Reel 19 v5".
5. Step 6 plate (1097/1097). Step 7 overlay -> `remotion\out\Reel19Plate.mp4`. Step 8 sound as before, saved as `reel-19-pro-v5-voiceonly.mp4` (the music mix is made in the cloud from the plate).
6. 6c framediff + YDIF per shot on the v5 mp4 (planned: the transitions above, the whip, the slip landing at 18.4 s, the stamp).
7. Stage `plate.mp4` (name it plate-v5.mp4), `Reel19Plate.mp4` (name it overlay-v5.mp4), `reel-19-pro-v5-voiceonly.mp4` and the test stills to `/mnt/project-files/social/gap-reels-2026-12/reel-19/v5/` and report to the Reel 19 thread.

## 10. v6 partial re-render, Fri 11 Dec 2026 (Mads 10 Dec on v5b: "It goes a bit fast. Its hard determining the transition between the yesterday, and the today. Also the fine on the metro, is a bit hard to know whos getting the fine. So instead, move the camera out, instead of in")
What changed in shots.py (commit given in the hand-over message):
- Fine: after "Appen viser kun én rejsende" his phone stays readable, then the camera slides sideways out of his body (his head stays behind the lens), up past his left shoulder and back to a high wide of all three: him with his phone up on the left, the inspector, her with the red ring. The slip now lands stuck on HER back facing the camera.
- Today opens on the same wide of the two at the platform edge as the platform shot (no push out of a screen any more), then eases in over his shoulder to his phone.
- Every camera transition is a little slower (windows 0.45-0.8 s).
- Remotion (overlay step only, no Blender): "I dag · lørdag 28. juni" chip, name tags "Han · checket ind" / "Hun · ingen billet" in the wide, and a warm faded "memory" look on the two yesterday shots (yesterday, reset).
Only the frames around those moments change. The rest of `blender\out\` (the v5b frames, with the send shot re-rendered) is kept.
1. In the r19 worktree: `git status` and `git log -1`. Your local commit e7140c2 (pc/reel19-v5b) must not hold changes to `reels/19-plus-en` that the branch lacks: run `git fetch origin claude/project-thread-i5ojes` and `git diff FETCH_HEAD e7140c2 --stat -- reels/19-plus-en`. If anything other than files the branch also changed shows up, STOP and report the diff. Otherwise `git checkout FETCH_HEAD -- reels/19-plus-en`.
2. Copy `blender\out\` to `blender\out_v5b\` (a full copy; never delete it). Then MOVE these frames out of `blender\out\<shot>\` into `blender\out_v6_replaced\<shot>\` (file names are the frame numbers, `%05d.jpg`; move whichever exist in each range):
   platform 00178-00200, yesterday 00199-00222, today 00290-00320 and 00348-00370, reset 00367-00389 and 00439-00459, kontrol 00456-00480, scan 00518-00552, fine 00546-00616 (the whole fine shot), complaint 00612-00639, verdict 00884-00906, tip 00903-00925 and 00958-00976, send 00973-00999.
   Report how many files moved per shot (about 340 in all).
3. Smoke test: `-- still 100 256 today@9.8 scan@17.9 fine@18.6 fine@19.8 complaint@20.6` -> `OneDrive\...\reel-19-pro\tests\v6\`. Log: OPTIX, no look.missing, no handler errors. Report s/still and the estimate for ~340 frames.
4. `-- check 10 1 all` must print `CHECK 0 distinct errors`.
5. `-- seqmb 100 256 platform yesterday today reset kontrol scan fine complaint verdict tip` (only the moved frames are missing, so only they render; resumable). Then, as a SEPARATE fresh run (the 9 Dec state bug turned her black late in a long run): `-- seqmb 100 256 send`. Open send frames 00975, 00990 and check she is her normal blue, not black. Progress file as 6b, frames_total = the number moved, job "Reel 19 v6". Weekend rule: pause by Fri 20:00 if not done (it is resumable).
6. Step 6 plate (1097/1097). Step 7 overlay -> `remotion\out\Reel19Plate.mp4`. Step 8 sound as before, saved as `reel-19-pro-v6-voiceonly.mp4`.
7. 6c framediff + YDIF per shot on the v6 mp4. Planned motion: the slide out of his eyes and the rise to the wide (17.4-18.9 s, his head passes the right edge of frame), the cut from his screen to the platform wide at 9.74 s, the other transitions, the whip, the stamp.
8. Stage `plate.mp4` (as plate-v6.mp4), `Reel19Plate.mp4` (as overlay-v6.mp4), `reel-19-pro-v6-voiceonly.mp4` and the test stills to `/mnt/project-files/social/gap-reels-2026-12/reel-19/v6/` and report to the Reel 19 thread.
