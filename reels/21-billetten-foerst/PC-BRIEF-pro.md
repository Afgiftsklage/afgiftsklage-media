# Reel 21 "Billetten først": PC brief (pro look, Blender Cycles on "madsifr")

Self-contained: the PC can't read the project's memory, so every rule it needs is in this file. Written 10 Dec 2026 (real people + real machines added 10 Dec evening), checked against `/mnt/project-files/pc-queue/BRIEF-CHECKLIST.md` (10 Dec).

## 1. What this is and what's already decided
- Gap Reel 21, slot Sun 20 Dec 2026 19:00 (IG, FB, YouTube). Train, DSB, 950 kr., Ankenævnet for Bus, Tog og Metro, decision 25-0413 (26 Feb 2026, unanimous).
- Mads approved the 14-line script on 3 Dec 2026. The first cut (3 Dec) was a cloud three.js cut. On 10 Dec Mads put every video made before the recent method changes back in the PC queue for a Blender pro-look rebuild. This is that rebuild. The cloud cut is never booked.
- **New opening (16 Dec 2026, Mads's pick).** Line 1 is now "Dit Rejsekort ligger på skrivebordet. Det ender med 950 kr." (one new Isabella take of line 1 only, spliced into take 2; Whisper heard it word for word). "950 kr." no longer sits on screen from frame one: it lands on its word at 2.8 s. The voice is 0.36 s longer, so every shot after the hook moves; the times below are the new ones.
- **Rewind shows her leaving (16 Dec 2026, Mads: "rewind zoomed in on the card and quickly and smoothly zoom out to see someone walking past it, out the door").** The pause after line 1 is 2.6 s (was 0.25 s), so the whole Reel is 40.13 s; line 2 starts over the card close-up. The home set has a door in the left wall (0.9 x 2.05 m opening, white trim, leaf open against the hall wall), a short bright hall behind it and a ceiling. She (pax_f) walks HOME_PATH past the desk at 1.8 m/s from 4.41 s and is at the door at 6.19 s. Then (Mads 16 Dec 15:46, "quickly zoom back in as she leaves, making it clear she forgot it") the camera pushes back in to the card in 0.6 s, holds it, and goes out in soft focus to the platform (platform enters with blur_out, no longer out of the headlamp). The ◀◀ rewind mark shows only 0.55 s so it never covers her.
- **Push back to the card + checks before the PC turn (16 Dec 2026).** Mads: "quickly zoom back in as she leaves, making it clear she forgot it ... If you add the zoom then it's good". Also: figure kit 6a5a9b4 (hands), the conductor is the female train inspector (as in the decision), one yellow word per caption line (the "2" in line 10 is white, "100 kr." carries it), and the music's beat map puts 950 kr., the conductor's arrival, the slam and the stamp on beats.
- **Steady fingers (18 Dec 2026, render too slow).** `R21_STEADY=1` is the default: hand-set fingers with no living drift, so each grip is fitted once and cached (posing a wallet sub-frame: 25 s -> 7 s in the cloud), and no finger can flip between two fits (the twitch Mads saw in Reel 20). The eyes keep living (blinks, darts). The cloud checks (handcheck 0, limits 0, clip 0) were always run with these steady fingers. `R21_STEADY=0` gives the old living fingers.
- **Voice take 2 (10 Dec 2026).** Take 1 said "Klagenævnet for bus, tog og metro" in line 11, but the board is "Ankenævnet for Bus, Tog og Metro". Take 2 (Isabella, eleven_v4, one take) fixes it. The ElevenLabs transcript matches the script word for word. The whole timeline is rebuilt on take 2 (37.43 s, 1,123 frames). Everything else in the script is unchanged.
- **Real people and real machines (10 Dec 2026, Mads's picks).** The vinyl figures are replaced by real human figures (MakeHuman CC0, `pipeline3d/humans`, motion-capture walk): she is `pax_f` (coral sweater), the conductor is `insp_f` (the conductor was a woman: "Jeg forklare hende ..." in decision 25-0413; `R21_INSP=insp` gives the man) dressed as generic train staff (navy suit, light-blue shirt, tie, plain cap, no logos), plus queue, waiting and seated people. The ticket machine and the conductor's handheld are the shared realistic props (`pipeline3d/props`, no logos). She holds the card holder in Mads's own card grip (palm behind, thumb on the front) and the phone in the kit's phone grip. Switch back to the old figures only if Mads says so (`R21_HUMANS=0`).
- The scene, cameras and sound are already built in the cloud. The PC job is: smoke test, checks, the final Cycles render, the plate, the Remotion overlay, putting the finished mix under it, and the checks on the finished file.
- Runs only when the PC queue thread hands over the turn: one Reel at a time, in slot order, ahead of long videos. Weekdays only. Pause cleanly by Fri 20:00 (no weekend jobs unless Mads says so).

## 2. Files
Branch `claude/project-thread-q11nak` of `Afgiftsklage/afgiftsklage-media`. Commit: the one named in the hand-over message, or later on this branch.
- `reels/21-billetten-foerst/blender/shots.py`: 15 shots on the long-video kit (`pipeline3d/longform/lkit.py`). It uses the real human figures (`pipeline3d/humans/human.py`), the realistic machines (`pipeline3d/props/props.py`, its screens are pre-drawn PNGs in `pipeline3d/props/tex/`), camera presets (`pipeline3d/blender/cam.py`, PR 19), and the pro look with Megascans pavement (`look=1 mega=1` are the defaults in shots.py).
- `reels/21-billetten-foerst/blender/tex/`: the cards, slip, letters, reminders, stamp, ticket machine, station sign and phone screens as PNGs (baked from the Remotion drawings; no PIL needed).
- `reels/21-billetten-foerst/blender/make_plate.py`: joins the frames into `remotion/public/plate.mp4` from a numbered, hard-linked image sequence at `-framerate 30`.
- `reels/21-billetten-foerst/remotion/`: composition `Reel21Plate` = the plate + captions (2 lines at most), "Ægte sag fra Ankenævnet", the corner tag "Afgiftsklage · historie 21" from 3.0 s, and the end card.
- `reels/21-billetten-foerst/sound/mix.flac`: the finished mix, made in the cloud with Cutroom (`pipeline3d/cutroom/jobs/reel-21.json`). It has the voice (take 2), a room tone per place with J/L-cuts, effects on the cues, and a calm code-made music bed on one motif with dips instead of a riser (video-craft pass 11 Dec) (Mads 10 Dec: every video has calm music; "no music is worse"). Music ducks to 32 % under the voice. `sound/check-mix.txt`: voice over background median 16.8 dB, lowest 12.9 dB (passes 14/10). The timings are fixed by the voice, so the PC uses the mix as it is.
- **Figure kit:** `pipeline3d/humans` from media main 6a5a9b4 (12 Dec 2026, PRs 27-50; the shoulder follows a raised hand, `R21_SHOULDER=0` gives the old shoulders if a shot breaks; PR 50 natural free hands: finger groups, soft thumb, wrist break, and her free hand tenses (P['tense'] 0.6) when she gives up on the queue and relaxes once she is on the train): living eyes (blinks every ~3-4 s, small darts; real gaze in this Reel: she reads her card holder and her phone, the conductor looks at her and then down at her phone, the front of the queue reads the machine, one rider glances up at the conductor), standing people shift their weight every 5-11 s, joints stay in human range, living fingers (slow drift and a re-grip every 5-9 s; `human.ALIVE`, set by `R21_ALIVE`, default 1 = on for the PC render; 0 only for cloud dry runs), the scanner held across the palm, the thumb over the phone's near edge, fingers that touch what they hold and never go through, and held props that settle on the still grip so frame order never changes where they sit.
- **People library (needed, new for this Reel):** `humans.blend` (~230 MB, textures packed, not in git). Put it at `C:\Users\madso\afk-assets\humans\humans.blend` and set `AFK_HUMANS=C:\Users\madso\afk-assets\humans\humans.blend` for every Blender command. If it isn't on the PC yet, copy it from the project folder `/mnt/project-files/humans/humans.blend` (Mads's newest copy, 10 Dec 20:44 CET; an older copy from before then lacks the newer cast fixes: replace it, rename the old file, never delete). Nothing to install and nothing to sign in to.
- Assets: already on the PC in `C:\Users\madso\afk-assets` (Poly Haven "ALL 14 FILES OK" on 7 Dec, Megascans in `afk-assets\megascans\`). Never fetch them again. look.py finds them as `<repo>\..\afk-assets`, so the worktree must sit directly in `C:\Users\madso\` (or set `AFK_ASSETS=C:\Users\madso\afk-assets`).

## 3. Shot list (take 2 + new line 1 + rewind of 16 Dec: 40.13 s, 30 fps, 1080x1920, 1,204 frames)
| # | id | time | frames | picture | camera | meaning (video-craft) |
|---|---|---|---|---|---|---|
| 1 | hook | 0.00-7.59 | 0-227 | home, morning light: the blue Rejsekort on the oak desk, close; the desk sentence first, "950 kr." on its word at 2.8 s (overlay only). REWIND (Mads 16 Dec 2026): at 4.25 s the camera pulls out of the close-up in one quick, smooth eased move and shows the room: she walks past the desk (phone in hand, the card left behind) to the door; as she reaches it (6.19 s) the camera pushes quickly straight back in to the card on the desk (she forgot it), holds it sharp, soft focus out | creep on the card (under the move threshold), then ONE continuous move: eased pull out (from 4.25 s, 1.0 s), a gentle turn with her, the quick push back to the card (6.19-6.79 s); exit: soft focus | creep = this card matters; pull out = context: she leaves; push back = she forgot it |
| 2 | platform | 7.59-8.74 | 228-261 | Aalborg St.: out of soft focus; she walks the last metres up the platform (the walk scales to the 1.2 s shot), the wallet in her hand | enter: soft focus (blur_out); wide, holds | static wide = where she is, the train already in |
| 3 | wallet | 8.74-10.69 | 262-320 | she opens the wallet: the youth card (the wrong card) | same place, no cut: one hand-over move to over her shoulder; exit: through the card | hand-over to her shoulder = we are with her as she finds the wrong card |
| 4 | desk2 | 10.69-12.49 | 321-374 | out of the card: the right card lies on the desk at home | enter: through the card; hold; exit: soft focus | static = the right card lies at home, out of reach |
| 5 | queue | 12.49-13.91 | 375-416 | the queue at the ticket machine; she gives up | enter: soft focus; side view of the queue | static side view = the queue is the obstacle; hand-over = we follow her choice to step in |
| 6 | board | 13.91-14.99 | 417-449 | she hurries to the open door and steps in (the doors start to shut once she is in, just after the cut) | same place, no cut: hand-over move to the door; exit: soft focus | (same move as queue) |
| 7 | app | 14.99-16.43 | 450-492 | the carriage, her view: the phone with a slight natural tilt (turned ~10° to the side, never down or away), sharp and readable ("Køb billet"); her own body hidden, arm and hand stay | enter: soft focus; one slow push towards the screen | slow push towards the screen = pressure: the ticket isn't bought yet |
| 8 | kontrol | 16.43-18.05 | 493-541 | still her view: the phone stays sharp and up (the ticket isn't bought); the conductor walks up behind it and stops beside it, scanner up | same push continues (no cut) | (same push) = he arrives before the purchase is done |
| 9 | fine | 18.05-20.73 | 542-621 | dark desk, 22 Jul 2025: the slip slams down (750 kr.) | plain cut on the slam (change of time, planned); slow push; exit: through the slip | slow push = the amount matters |
| 10 | complaint | 20.73-24.08 | 622-721 | Aug-Oct 2025: her complaint, DSB's two answers ("Fastholdt", 10 dage) | enter: out of the paper | hand-over along the papers = new information: her complaint, the answers |
| 11 | reminders | 24.08-26.34 | 722-789 | the two RYKKER papers, 100 kr. each | same place, no cut: hand-over move to the reminders | (same move) = the reminders add up |
| 12 | verdict | 26.34-30.94 | 790-927 | Feb 2026: the papers together; the slip on top, the two reminders fanned below it; the stamp FASTHOLDT lands on the slip at 29.11 s (on "950") | enter: soft focus; slow push; exit: soft focus | slow push = the decision is final |
| 13 | rule | 30.94-34.59 | 928-1037 | now, her view at the train door: the phone with the same slight natural tilt, sharp and readable (the app) | enter: soft focus; holds | static = the rule, plain and readable |
| 14 | first | 34.59-36.53 | 1038-1095 | "Billet modtaget" (green glow) in her view; at 35.63 s into the screen, out of the green line's light onto the platform: she steps in over the green line | through the screen / out of the light (camera transition) | through the screen = ticket first, then the train |
| 15 | send | 36.53-40.13 | 1096-1203 | the doors shut, the train leaves with her inside; end card | one pull back as it leaves, ends wide | pull back = context and closure as she leaves |

Video craft (Mads's skill "video-craft", 11 Dec 2026, BRIEF-CHECKLIST line VIDEO CRAFT): every camera move has the one meaning written in the table, otherwise the shot is static. Cuts only at a new place or time (home, platform, carriage, the desk in Jul / Aug-Oct 2025 / Feb 2026, now). The mix (made in the cloud, used as it is): J/L room tones on every narration join (j_lead 0.25 s, l_tail 0.4 s), ONE music motif (plain at the hook with the card, a low fragment after the slam, the same contour in F major under the end line), no riser and no bass hits: music and room tone dip out for 0.45 s before the slam and 0.35 s before the stamp, the slap lands in the silence. The card's signature sound is one soft tick (rewind, card out, card on the desk), slightly different pitch each time. check-mix 15.6 / 12.8 dB (16 Dec, with the rewind and the beat map: a soft swish on the pull out, her 5 steps to the door at home, a swish down and the card tick on the push back).

Camera rule (Mads 7 and 8 Dec 2026): each shot holds one subject with at most one eased move. When the next subject is in the same place, hand over with one camera move, never a cut. Cut only when the place or time changes, and make that cut a camera transition: light, through a card or paper, or soft focus. No whips in this Reel. `cam.check()` in the cloud: `10 shots, 0 whip(s), OK` (the 15 voice shots are 10 camera segments).

Phone screens (Mads 10 Dec 2026, corrected the same day): a slight natural tilt is fine and looks better than dead square; the phone never tilts down or away so the screen is awkward to read, and the content is always sharp and readable. `pov_frame` puts the lens 10° to the side of the screen's normal at the screen's own height (`yaw`=10, `pitch`=0), so the phone turns a little sideways and never tips down or away. Both screen moments (shots 7-8 and 13-14) are her own view, with the camera near the screen's normal (`pov_frame` in shots.py). Her figure is hidden in those frames; only the arm, hand and phone show. The phone never goes soft while it's in frame. The only note is the plain cut on the slam at 15.34 s, a change of time on purpose.

## 4. Steps and gates
Use the PC's Blender (the same one the other jobs use) as `blender -b --python shots.py -- <mode> ...`, run from `reels\21-billetten-foerst\blender`.
1. **Checkout.** Make a new worktree next to the existing repo, without touching other worktrees and without switching the branch of `C:\Users\madso\afgiftsklage-media`: `cd C:\Users\madso\afgiftsklage-media`, `git fetch origin claude/project-thread-q11nak`, `git worktree add C:\Users\madso\afgiftsklage-media-r21 FETCH_HEAD`. Close Wallpaper Engine and Medal while rendering (they take 11-25% of the GPU).
2. **Smoke test** (5 stills at final settings, `AFK_HUMANS` set): `blender -b --python shots.py -- still 100 256 hook@2.0 wallet@7.3 queue@10.6 kontrol@15.2 first@32.5`. The phone stills must show the screen facing the lens with only a slight side tilt, sharp and readable; in `kontrol@15.2` the conductor's whole figure (face, cap, scanner) stands below the caption area and her phone is low right; in `wallet@7.3` the card holder is real size (10 x 6.3 cm) with her thumb in the notch on the card; no fingertip pokes through the phone, the holder or the scanner. Report the GPU memory peak (Task Manager or `nvidia-smi`): the real people add textures; the card has 8 GB. If a still runs out of GPU memory, stop and report. Open `log_still.json`. It must show:
   - `look.device` OPTIX (or CUDA);
   - no `look.missing`;
   - `look.mega` with `pave:megascans...`;
   - no `EXC`.

   Also search the console for `Error in bpy.app.handlers`: in still mode a pose error is only printed, and the frame renders with the previous pose. If any of these fails, stop and report. Report seconds per still, and copy the stills to `OneDrive\Afgiftsklage\Video\reel-21-pro\tests\`.
3. **Dry-run checks** (no rendering). The cloud already ran these. The PC repeats them because its Blender may differ. Anything new: stop and report.
   - `-- camcheck`: must print `camera check: 10 shots, 0 whip(s), OK`.
   - `-- check 10 1 all`: must print `CHECK 0 distinct errors`.
   - `-- clip 10 1 all`: people, hands and the camera against solids, and the hand against its phone (see 6e). Read `clip.json`. Cloud result 10 Dec evening (real people + props): 0 flags in all 15 shots. Accepted since 16 Dec: `insp_f.body` against `insp_f_cap_band` / `_cap_top` / `_cap_visor` in `app` and `kontrol` (3 pairs each) is her head under the cap, hidden by the cap (checked in a 70 % render); her ponytail is hidden (tucked under the cap). Any OTHER pair is a real problem.
   - `-- handcheck`: the humans kit's grip check (`human.hand_check`: hand skin through what the hand holds: her phone, her card holder, his scanner) on every 2nd frame. The same run also checks every joint against its human range (`limits.check`, kit main 06b4e83). Must print `HANDCHECK total hits 0` and `LIMITS total over 0`; the details go in `handcheck.json`. Cloud result 11 Dec (dry run with `R21_ALIVE=0`): 0 and 0 on all 15 shots. On the PC run it as it renders (living fingers on, the default).
   - `-- motion 25 4 all`, then `python ..\..\..\pipeline3d\longform\motioncheck.py motion`. The expected flags are in 6c.
4. **Estimate** from step 2: 1,204 frames x seconds per frame (with the fast settings of step 5 expect roughly a quarter of the old time, ~7 h). seqmb splits the 256 samples over its sub-frames, so expect roughly the still time per frame, more on fast frames. The cloud guess is 8-18 hours (the real people are heavier than the vinyl figures), plus about 2 s per frame for the living fingers' grip fit on the CPU (~40 min over the Reel). Report the estimate before you start if it's over ~12 hours.
5. **Final render:** set the FAST settings first (Mads's pick 16 Dec 2026, "combo-1" from the Låst op speed pass, about 3.6x faster with no visible difference; report /mnt/project-files/social/launch-2026-12/speedpass/REPORT-2.md): `$env:SEQMB_PNGCOMP='0'; $env:SPEED_LIGHTTREE='0'; $env:SPEED_DENOISE_GPU='1'; $env:SEQMB_SUB='2'` (look.py from main c4ce338 reads SPEED_*, this branch's lkit.py reads SEQMB_PNGCOMP and SEQMB_SUB; see pipeline3d/blender/LOOK.md "Speed pass". The run log `log_seqmb.json` must show `look.speed` with `use_light_tree: False` and `denoising_use_gpu: True`, else stop and report. Weak spot: SUB=2 can show stepped copies of a fast edge inside motion blur; check the fast moves (the push back at home ~6.2-6.8 s, the slam, the train leaving) in the frame-diff strips). Then start `blender -b --python shots.py -- seqmb 100 256 all` detached with a hidden window (`Start-Process -WindowStyle Hidden`). It writes `out\<shot>\<frame>.jpg`, skips frames already on disk (a stopped run resumes when started again), and keeps `progress.json`. To pause cleanly (for a Reel that comes first, or Friday 20:00), stop between frames, at a shot boundary when you can. Stopping a running render needs Mads's own yes. Rerun the same command to resume.
6. **Plate:** run `python make_plate.py` (set `FFMPEG`/`FFPROBE` to `C:\Users\madso\tools\ffmpeg\bin\...` if they're not on PATH). It must print `plate frames 1204 expected 1204`.
7. **Overlay:** `cd ..\remotion`, `npm install`, then `node render.mjs Reel21Plate out\Reel21Plate.mp4` (set `CHROME` to the installed Chrome if Remotion can't find one).
8. **Sound + level:** from `reels\21-billetten-foerst`, run `ffmpeg -y -i sound\mix.flac out\mix.wav`, then `bash tools/finish.sh remotion/out/Reel21Plate.mp4 out/reel-21-pro.mp4` (Git Bash). It levels to about -16 LUFS. Copy `reel-21-pro.mp4` to `OneDrive\Afgiftsklage\Video\reel-21-pro\` as `reel-21-pro-v1.mp4`. Never overwrite an earlier version.
9. **Checks on the finished file** (moving clips, not stills):
   - section 6c (frame to frame) and the speech check (6f);
   - YDIF mean for the whole Reel and per shot: target 3.3-4.6 overall; flag any shot above 8;
   - no still longer than 1.5 s;
   - no text cut off at the frame edge;
   - captions at most 2 lines, never over the case papers' text, faces, hands, the phone screen, the scanner or the doors;
   - the "historie 21" tag only from 3.0 s;
   - the end card shows "Læs mere på afgiftsklage.dk" with the line "Flere rigtige sager om kontrolafgifter · @afgiftsklage" under it;
   - voice in front of effects and music; every cue on its word.
10. **Report and stop.**
    - Commit sources locally on the worktree with author `Claude <noreply@anthropic.com>` (never Mads's name).
    - Copy the source folder (without `out\` frames) to `OneDrive\Afgiftsklage\Backup\reel-21-pro-src\`.
    - Copy `reel-21-pro-v1.mp4`, `remotion\public\plate.mp4` (as `plate-v1.mp4`) and the test stills to `/mnt/project-files/social/gap-reels-2026-12/reel-21/pro/`, if the project folder is reachable. Otherwise leave them in OneDrive and say where they are.
    - Report: file path, length, LUFS, render time, seconds per frame, and the check results (6c, 6e, 6f, YDIF per shot).
    - Write the last progress update ("Waiting for Mads's check") and stop. Don't start the next Reel's build.

## 6b. Progress file for Mads's queue progress bar (required)
While any Reel 21 job runs on the PC, run a small separate PowerShell loop beside it that never touches the render. Every ~2 minutes it writes `C:\Users\madso\OneDrive\Afgiftsklage\Video\render-status\current.json`. Use UTF-8, create the folder if it's missing, and write to a temp file, then rename it:
```json
{"job":"Reel 21 Billetten først","stage":"Rendering shots","frames_done":0,"frames_total":1204,"shots_done":0,"shots_total":15,"started":"2026-12-14T09:10:00+01:00","updated":"2026-12-14T09:12:00+01:00","eta":null,"note":"one short line"}
```
- `stage` is one of: Building shots | Look test | Rendering shots | Edit + sound | Done | Waiting for Mads's check.
- `frames_done`: count the .jpg files under `reels\21-billetten-foerst\blender\out\*\` against 1204. `shots_done`: shots whose folder has all its frames (`-- spans` prints the frame ranges).
- `started`, `updated` and `eta` are ISO 8601 with +01:00. Work `eta` out from the measured seconds per frame; it is null before the first frames.
- When the job ends, write a last update with stage "Waiting for Mads's check", then stop the loop.

## 6c. Frame-to-frame comparison pass (required before "checked")
Mads, 6 Dec 2026: "you say it's checked frame by frame, but you're not comparing frames". Do this for the raw frames and the final mp4:
1. Run `python ..\..\..\pipeline3d\longform\framediff.py <mp4 or frame folder>` (Blender's bundled python works). It flags BROKEN, JUMP, FREEZE and BLACK frames, skips cuts, and writes strips (n-2 .. n+2 with the changed cells outlined). Also look for:
   - objects that vanish and come back;
   - doors that don't reach their end pose;
   - the train or figures jittering;
   - limbs through seats, poles or the phone.
2. Look at every flagged strip (save them to `Video\reel-21-pro\framecheck\`). Fix the cause in the scene and re-render only those frames: move them out of `out\` into `out\_old\` (never delete), then rerun step 5, which renders only what's missing. Repeat until clean.
3. **Planned events, not errors:**
   - **Camera transitions.** The frames on both sides of each cut are close-ups, light or blur on purpose:
     - soft focus from the card at home to the platform at 7.59 s;
     - through the card at 10.69 s;
     - soft focus at 12.49, 14.99, 26.34 and 30.94 s;
     - through the paper at 20.73 s;
     - the plain cut on the slam at 18.05 s;
     - into the phone screen and out of the green line's light at 35.63 s.
   - **Her view (POV).** In 14.99-18.05 s and 30.94-35.63 s her own body is hidden on purpose, so only the arm, hand and phone show.
   - **Things that land.** The slip slam at 18.17 s, the letters at 20.8-20.9 s, the answers at 21.6 and 22.2 s, the reminders at 24.6 and 25.4 s, and the stamp at 29.11 s (with a small camera jolt).
   - **Steps.** Her walk past the desk to the door at home (4.4-6.5 s, new 16 Dec), her two steps in through the train door (14.3 s and 35.9 s), and her hurrying start towards the door at about 13.0 s.
   - **The ticket.** The green line at about 34.9 s.

   The cloud's motioncheck flagged these events and the first frames of each eased camera move (KINK/CAMKINK; expected).
4. Report frames compared, frames flagged, causes fixed and the final result. Only then is the cut "checked".

## 6d. End card + running number (Mads 7 Dec 2026, Reels 18-27)
These are already built into the Remotion overlay, never baked into Blender frames:
- the end card line "Flere rigtige sager om kontrolafgifter · @afgiftsklage" under "Læs mere på afgiftsklage.dk";
- the small corner tag "Afgiftsklage · historie 21", from 3.0 s.

Never write "Sag" or "nr.". Check both in the finished file.

## 6e. Hand vs phone check (Mads 7 Dec 2026: "Dont make the hand go through the phone")
Every phone and card holder sits in a real person's hand (the humans kit's phone grip and Mads's card grip), never a sphere fist. `-- clip 10 1 all` tests every 2nd frame:
- each figure part against the meshes it touches (BVH);
- the hand, fingers, thumb and forearm against their own phone;
- the camera inside a mesh.

The results go in `clip.json`. The phone and wallet sit on the fingers and palm, never inside them. If a frame is flagged: fix the pose, re-render those frames, and run 6c again.

## 6f. Speech check (Mads 8 Dec 2026)
Run Whisper (or the PC's transcript tool) on `reel-21-pro-v1.mp4` and compare it with the script below and the case facts. Line 11 must say "Ankenævnet". Whisper often mishears Danish place names ("Ollborg", "tåget"): that is not an error in the take. Report any word that differs.

## 7. Facts on screen (decision 25-0413) and script
- DSB lyntog, Aalborg St. -> Hobro St., Tue 22 Jul 2025.
- Youth card not renewed for July (the wrong card was in her wallet); blue Rejsekort forgotten at home ("derhjemme"; the desk is our staging).
- Queue at the machine ("grundet kø", her own words); she boarded to buy in the app; the conductor was a woman; the conductor came first.
- 750 kr.; DSB kept the fine.
- Two reminders of 100 kr. (18 Sep, 2 Oct 2025): 950 kr. in all.
- The board let all 950 kr. stand (26 Feb 2026).
- No names, ages, health, school or home town.

Script:
1. Du skal med toget fra Aalborg til Hobro. (opening since 22 Dec 2026; the 16 Dec desk line is gone)
2. Det ender med 950 kr.
3. Men i pungen har du det forkerte kort.
4. Det rigtige ligger på skrivebordet.
5. Og der er kø ved automaten.
6. Så du stiger på og vil købe billetten i appen.
7. Konduktøren når frem først.
8. 750 kr. i kontrolafgift.
9. Du klager. DSB siger nej.
10. Du venter med at betale. Så kommer 2 rykkere på 100 kr.
11. Ankenævnet for Bus, Tog og Metro lod alle 950 kr. stå.
12. Billetten skal være købt, før du stiger på. Også når du vil betale.
13. Billetten først. Så toget.
14. Send den til den, der altid når toget i sidste sekund.

## 8. Rules (always)
- Animated only, never AI-generated video or images. No AI label.
- Never post, upload or book anything. Mads approves the full cut first; a cloud thread books it.
- Never type passwords, create accounts, sign in to anything or spend money. Install nothing. Don't touch API keys.
- Never import PIL in anything Blender runs.
- Never delete (rename instead). Never switch the branch of `C:\Users\madso\afgiftsklage-media`; use the r21 worktree.
- Outputs go under `OneDrive\Afgiftsklage\Video\reel-21-pro\` with version numbers. Never overwrite an earlier version.
- One PC job at a time. If something fails or the state is unclear, stop and report. Don't improvise around it.

## 12. New opening, 22 Dec 2026 (render 192 frames only)

Mads said yes (22 Dec 2026, via the coordinator): every Reel opens on a person in the bus, train, metro or stop. Reel 21 now opens on her walking onto the platform beside the train, wallet in hand; the desk hook, rewind and push back are gone. Everything from line 3 on is exactly 129 frames earlier than v1, so the v1 picture is reused from frame 192 on. **Only the `platform` and `wallet` shots are rendered again (frames 0-191, 192 frames).** The cloud joins them to the v1 plate and makes overlay + sound.

1. In `C:\Users\madso\afgiftsklage-media-r21`: `git fetch origin claude/project-thread-q11nak` and `git checkout --detach <commit named in the hand-over>`. Never touch `C:\Users\madso\afgiftsklage-media`.
2. Move the v1 opening frames aside (never delete): rename `blender\out\platform` to `blender\out_v1\platform` and `blender\out\wallet` to `blender\out_v1\wallet` (make `out_v1` first). Leave every other `out\` folder as it is.
3. Fast settings as in step 5 (`SEQMB_PNGCOMP=0`, `SPEED_LIGHTTREE=0`, `SPEED_DENOISE_GPU=1`, `SEQMB_SUB=2`) plus `AFK_HUMANS`; R21_STEADY and the opening framing are defaults in the code (no other env vars). Then `blender -b --python shots.py -- seqmb 100 256 platform wallet` (detached, hidden window). It writes `out\platform\00000.jpg`..`00132.jpg` and `out\wallet\00133.jpg`..`00191.jpg`. `log_seqmb.json` must show `look.speed` with `use_light_tree: False` and `denoising_use_gpu: True`, else stop and report. Expect about 1.5-3 h (the hand-over to the wallet is a fast move).
4. Check the frames: `framediff.py` on `out\platform` + `out\wallet` together (one sequence). Look at frame 0 (she must be in frame, left of centre), ~80 (she stops by the train), 120-135 (the camera hands over to her wallet) and 180-191 (into the card).
5. Copy the 192 JPGs to `OneDrive\Afgiftsklage\Video\reel-21-pro\opening-v3\` (one folder, names unchanged) and stage the same files to `/mnt/project-files/social/gap-reels-2026-12/reel-21/pro/opening-v3/`. Tell the Reel 21 thread. No plate, overlay or mp4 on the PC for this step.

### 12b. Redo of the 192 opening frames on 975c014 (22 Dec 2026, after the smoke stills)

Your smoke stills found the trousers poking through the sweater hem, the tight frame losing the station sign and passengers, and a hand-over frame of only legs. Commit **975c014** fixes all three: trousers drawn in under the sweater, v1's wide platform frame back (sign, passengers, train; she starts near the centre and walks 1.6 m), and the hand-over keeps the aim on her hand (peak turn 126°/s, under the 150 limit). Cloud checks: camcheck 0 whips, check 0, handcheck 0, limits 0, clip 0. Her grip and the card at 6.2 s were looked at again and stay as they are.

The fix touches every one of the 192 frames (camera and clothes), so all of them are rendered again. Let the running render on e90aa4f finish first (no stop needed).

1. When the e90aa4f run is done: rename `blender\out\platform` to `blender\out_e90\platform` and `blender\out\wallet` to `blender\out_e90\wallet` (never delete; `out_v1` stays as it is).
2. In the r21 worktree: `git fetch origin claude/project-thread-q11nak` and `git checkout --detach 975c014`.
3. Same fast settings and command as step 3 above: `seqmb 100 256 platform wallet`. Check `look.speed` in the log as before.
4. Check as step 4. Frame 0: she is just left of centre, facing the train, with the station sign and the other passengers in view. Frames ~110-150: the camera pushes in on her and her hand the whole way (no frame of only her legs or the floor). Her hip in frames ~60-130: the sweater's hem is unbroken, no black trousers above it.
5. Stage as step 5, to a NEW folder: `OneDrive\...\reel-21-pro\opening-v3b\` and `/mnt/project-files/social/gap-reels-2026-12/reel-21/pro/opening-v3b/`. Tell the Reel 21 thread. The e90aa4f frames may still be staged to `opening-v3\` for comparison, but they will not be used.

## 13. New train (22 Dec 2026)

Mads asked for a better-looking train. The white box with slab doors is replaced by a new code-built train (`pipeline3d/blender/train.py`): a regional train with a real walk-in vestibule behind every door, plug-sliding doors with windows, tinted side glass with lit seats behind it, a cab end, bellows between the two cars, bogies and roof gear. It stays generic: no logo, no operator name, no numbers, no readable text, and not DSB's look (same approved palette: pale grey body, dark window band, slim wine stripe, grey doors). No texture files, no downloads, so the PC needs nothing new.

- **Switch:** `R21_TRAIN` (default `1` = new train; `R21_TRAIN=0` = the old train, the scene exactly as before). No other env var changes.
- **Seats (23 Dec, after the checker's pass):** the train's seats are the carriage shots' blue (`seat='#2e4f7a', headrest='#24405f'` in `build_rail`), so the cut from the open door (10.1 s) to the carriage (10.7 s) matches. Through the windows and the open door the PC stills must show blue seats, not slate seats with wine headrests.
- **What changed:** only the train. People, cameras, timing, sound and overlay are untouched. Cloud checks with the new train on the seven shots below: camcheck `0 whip(s), OK`, `CHECK 0 distinct errors`, clip 0 flags, handcheck `total hits 0`, limits `total over 0`.
- **What to render again:** every shot with the train in it, 543 frames in all:
  - `platform` + `wallet`: frames 0-191
  - `queue` + `board`: frames 246-320
  - `rule` + `first` + `send`: frames 799-1074

  Nothing else is rendered again: `desk2` (192-245) and the desk shots (413-798) have no train, and `app` + `kontrol` (321-412) are inside the carriage, which is a separate set 280 m from the platform train. Cloud stills of `app@11.5` and `kontrol@13.0` with the old and the new train differ only by render noise (at most 13/255 in any pixel).

1. In `C:\Users\madso\afgiftsklage-media-r21`: `git fetch origin` the branch named in the hand-over and `git checkout --detach <commit named in the hand-over>`. Never touch `C:\Users\madso\afgiftsklage-media`.
2. Smoke stills first, before any long render: `blender -b --python shots.py -- still 100 256 platform@1.0 wallet@4.5 board@10.1 rule@28.5 first@32.1 send@34.6` (fast settings as in step 5, plus `AFK_HUMANS`). They must show:
   - `platform@1.0`: a long pale grey train with a dark window band, a slim wine stripe, two-leaf grey doors with tall windows and a yellow sill, seats visible through the glass, dark pods on the roof. No white box. No text or logo on the train. She and the waiting passengers are lit as before.
   - `wallet@4.5`: her hand and wallet as before; the grey door and yellow sill out of focus behind.
   - `board@10.1`: the doors have slid apart along the outside of the body and she walks into a lit vestibule with a floor, grab poles and seats behind glass screens. Her feet are on the floor, not in it, and no part of her passes through a door leaf.
   - `rule@28.5`: the phone as before; behind it the open doorway (dark floor, yellow sill) and the red line on the platform.
   - `first@32.1`: she steps in over the sill; her boots do not cut through the sill or the door frame.
   - `send@34.6`: the train moving off, seats and headrests behind the windows, the stripe unbroken along the side. The green glow low on the side is the platform line's light and was there before.

   If the train is missing, the old white train is there as well, a door stands open at the wrong time, or the inside of the train is black, stop and report with the stills.
3. Move the old frames aside (never delete): make `blender\out_oldtrain\` and rename `out\platform`, `out\wallet`, `out\queue`, `out\board`, `out\rule`, `out\first` and `out\send` into it. Leave every other `out\` folder as it is.
4. Fast settings as in step 5 (`SEQMB_PNGCOMP=0`, `SPEED_LIGHTTREE=0`, `SPEED_DENOISE_GPU=1`, `SEQMB_SUB=2`) plus `AFK_HUMANS`. Then `blender -b --python shots.py -- seqmb 100 256 platform wallet queue board rule first send` (detached, hidden window). `log_seqmb.json` must show `look.speed` with `use_light_tree: False` and `denoising_use_gpu: True`, else stop and report.
5. Check the frames with `framediff.py` per run of frames (0-191, 246-320, 799-1074) and look at frames 30, 135, 303, 855, 963 and 1038 (the times of the smoke stills).
6. Copy the 543 JPGs to `OneDrive\Afgiftsklage\Video\reel-21-pro\train-v1\` (one folder, names unchanged) and stage the same files to `/mnt/project-files/social/gap-reels-2026-12/reel-21/pro/train-v1/`. Tell the Reel 21 thread. No plate, overlay or mp4 on the PC for this step.

Not measured: the render time on the PC. In a cloud test scene (CPU, 540x960, 32 samples) a still with the new train took about as long as with the old one (new 30-42 s, old 35-38 s), with 135,000 triangles in place of 5,000. The interior light level was set without the PC's HDRI; if the inside of the train looks too dark or too bright on the PC stills, say so (it is one number, `light_w` in `train.STYLE`). Before/after stills from the cloud: `/mnt/project-files/social/gap-reels-2026-12/reel-21/train-2026-12-22/`.

### 13b. No gap at her waist (23 Dec 2026): the commit to render for the new train

Your smoke still `platform@1.0` on e045471 showed skin and a black hole between her sweater and trousers. The cause: the people library cuts away the trouser waistband where the sweater covers it at rest, and the sweater's front hem lifts when she walks or raises her arm. The fix is the kit's `human.tuck_layers(P, waist=0.10, waist_pull=0.012)` (copied from media main + ffa3c65 into this branch's `human.py`), on her, the two people in the queue and the three people waiting. It replaces the older trouser fix (`R21_TUCK`), which is off while `R21_LAYERS=1` (default); the sweater's own 8 mm (`R21_SWOUT`) stays. That older fix also drew the trouser legs in over the boots, which is the likely cause of the tiny marks above the back hem at 32.1 s. `R21_LAYERS=0` gives e045471's clothes back.

- **Same frames, same command, same settings as section 13** (0-191, 246-320, 799-1074 = 543 frames, all on this commit). Never render e045471. No pose, camera, timing or light changed, only the trousers and shoes under the garment above them.
- Smoke stills as section 13 step 2, plus `platform@4.45`. In `platform@1.0`, `platform@4.45`, `board@10.1` and `first@32.1`, look at a crop of her waist: the trousers go up under the sweater all the way round, with no skin, no black hole and no background between them. In `first@32.1` also look at the back trouser leg just above the hem: no small dark marks. The bright green-white edge at her heel is the platform line's light and was there before.

### 13c. Clean knit on her sleeve in the close-ups (24 Dec 2026): 308 frames again, after the 543

Found on the PC frames of 749a8b8: black jagged marks in the red sleeve cuff in the wallet shot (about 142-185). They are not skin and not a layer poking through. The library feeds the knit's normal map into a bump node as a height one metre deep, and up close that turns whole stitches away from the light. The same marks are on her sleeve in her own view of the phone. The fix is `R21_KNIT=1` (default): in the close-ups the map is used as the normal map it is. No pose, camera, timing or light changed. Far shots keep the sweater as it was, and the look blends over while the camera turns down to her hand (frames 117-137), so there is no jump.

Two runs, because the two carriage shots (`app`, `kontrol`) come from the v1 plate: her hand moves with the clock, so they must be rendered on that plate's timeline (`R21_TL=v1`), else the phone turns about 8 degrees and the conductor is out of the picture for the first second. Their frames are numbered 450-541 there; the joining script moves them to 321-412.

1. Wait until the 543 frames on 749a8b8 are done. Stage them as planned; the ones below replace part of them.
2. Same worktree: `git fetch origin`, `git checkout --detach <commit named in the hand-over>`. Fast settings and `AFK_HUMANS` as in section 13 step 4.
3. Stills first: `blender -b --python shots.py -- still 100 256 wallet@5.67 rule@28.7`, then with `R21_TL=v1` set: `blender -b --python shots.py -- still 100 256 app@15.13 kontrol@16.97`. Look at a full-size crop of her sleeve: red knit with soft, darker ribs, no black blocks or dots. `app@15.13` must show the conductor at the left edge far down the aisle and the phone leaning about 8 degrees to the right, as v1 plate frame 454. If not, or if the black marks are still there, stop and report.
4. Move aside, never delete (`blender\out_knit_old\`, same subfolders): `out\platform` 00117-00132, all of `out\wallet`, all of `out\rule`, `out\first` 00909-00939, and `out\app` and `out\kontrol` whole if they exist. Leave every other frame where it is.
5. Run A, `R21_TL` NOT set: `blender -b --python shots.py -- seqmb 100 256 platform wallet rule first`. It skips the frames that are there, so it renders 16 + 59 + 110 + 31 = 216 frames: 117-191 and 799-939.
6. Run B, `R21_TL=v1`: `blender -b --python shots.py -- seqmb 100 256 app kontrol`. 43 + 49 = 92 frames: 450-541. Clear `R21_TL` again after it.
   If either run starts on any other frame, stop and report.
   24 Dec 06:50: `rule` and `first` are NOT rendered on this commit any more, see 13d.
7. `framediff.py` over 100-191 and 799-966 (run A plus the frames next to it) and 450-541. Look at 116/117, 137, 170 and 939/940 (the blend, the wallet, the way out of the phone view).
8. Copy run A's 216 JPGs to `Video\reel-21-pro\train-v2-knit\` and run B's 92 JPGs to `Video\reel-21-pro\train-v2-knit\v1-clock\`, names unchanged, and stage both to `.../reel-21/pro/train-v2-knit/` the same way (the subfolder's name matters to the joining script). Tell the Reel 21 thread. `train-v1\` stays as it is.

### 13d. Steady thumb and a right first frame in her view of the phone (24 Dec 2026): `rule` + `first`, 141 frames

Found on the PC frames: while she holds the phone still, her thumb jumps between several grips from one frame to the next (the grip fit has more than one close answer and tips over on a movement of a tenth of a millimetre). From frame 799 to 939 the grip is now one stored grip, `blender/grips.json`, put on in every frame and every sub-frame. Second fault: frame 799 got the camera of the shot before and was an empty blur (the shot starts at frame 799.2, the frame list rounds that down). The camera now never looks back past its own shot.

Nothing else changes: platform, wallet, app and kontrol from 13c stay as they are, and so does every frame from 940 on.

1. After 13c's platform, wallet, app and kontrol are done: `git fetch origin`, `git checkout --detach <commit named in the hand-over>`. Clear `R21_TL`. Same fast settings.
2. Stills: `blender -b --python shots.py -- still 100 256 rule@26.64 rule@28.7 first@31`. The log must NOT say `GRIP kept` (that means `grips.json` was not found and the PC made its own grip: stop and report). `rule@28.7` = the thumb points up along the right long edge of the phone, close to it. `rule@26.64` = the phone out of focus, not an empty blur.
3. Move aside, never delete, if they are still there: all of `out\rule` and `out\first` 00909-00939.
4. `blender -b --python shots.py -- seqmb 100 256 rule first`: 110 + 31 = 141 frames, 799-939. If it starts on any other frame, stop and report.
5. `framediff.py` over 799-966. No single-frame jumps from 812 to 900; look at 799-802, 838-847 and 939/940.
6. Copy the 141 JPGs to `Video\reel-21-pro\train-v2-knit\` next to run A's and stage them to `.../reel-21/pro/train-v2-knit/`. Tell the Reel 21 thread.
