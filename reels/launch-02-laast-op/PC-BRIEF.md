# Launch Reel "Låst op": PC brief (pro look, Blender Cycles on "madsifr")

Self-contained: the PC can't read the project's memory, so every rule it needs is in this file.
Checked against `/mnt/project-files/pc-queue/BRIEF-CHECKLIST.md` (10 Dec 2026), line by line, in section 9.

## 1. What this is and what's decided
- Launch video 2 of 2. It posts on launch day, Sun 20 Dec 2026 at 19:00. Mads, 10 Dec 2026: "try and have an actual launch video on the day, with a lock unlocking or smth". He approved the script and the Isabella voice the same day.
- Queue order (Mads 10 Dec): Reel 19, then the launch showcase, then **this job**, then Reel 20.
- The story is a product shot on a walnut desk at night:
  - A phone lies screen up, showing today's waitlist front page, dimmed ("Skriv mig op", "Åbner snart").
  - A brass padlock lies on it, and its keyhole glows warm right over the page's yellow button.
  - On "Indtil i dag" the shackle springs open and the lock tumbles away out of frame.
  - The page becomes the launch front page ("Tjek min sag gratis"), a light sweeps over the glass, and the glow stays where the yellow button now is.
  - The camera eases back to the whole phone.
- The lock is on the site, never on the fine.
- Built and checked in the cloud: `reels/launch-02-laast-op/blender/shots.py`, on the long-video kit `pipeline3d/longform/lkit.py`. **The PC job is the plate only:** smoke test, checks, the final Cycles render, the plate, and frame checks on the plate. The cloud then does captions, end card, music bed, the click and mix, loudness and the speech check, and shows Mads.
- Runs only when the PC queue thread hands over the turn. Weekdays only, and pause cleanly by Fri 20:00.

## 2. Files
Branch `claude/project-thread-2q9izt` of `Afgiftsklage/afgiftsklage-media`, at the commit given in the hand-over message or later.
- `reels/launch-02-laast-op/blender/shots.py`: the scene. It has 3 beats (render ids) over 14.0 s: `lock open live`.
- `reels/launch-02-laast-op/blender/tex/`: the screens.
  - `phone.wait.png` is site 47's waitlist front page, dimmed.
  - `phone.front48.png` is the site 48 launch front page. The site thread may send a newer copy before the render; then the hand-over message names the new commit.
- `reels/launch-02-laast-op/blender/make_plate.py`: joins the frames into `blender/out/plate.mp4`.
- `reels/launch-02-laast-op/tools/status.ps1`: the progress file loop (step 6).
- `reels/launch-02-laast-op/vo/vo.json`: the voice line and word times. The plate has no sound.
- Assets are already on the PC in `C:\Users\madso\afk-assets`. Never fetch them again. The worktree must sit directly in `C:\Users\madso\`, or set `AFK_ASSETS=C:\Users\madso\afk-assets`.

## 3. Beats (30 fps, 1080x1920, 420 frames; one place, so NO cuts)
| # | id | time | picture |
|---|---|---|---|
| 1 | lock | 0.00-2.75 | Straight down over the padlock on the dimmed page (Mads 10 Dec: the phone is never seen tilted), with a slow push. The keyhole glow breathes. From 1.55 s the lock trembles (anticipation) and the glow swells. At 2.30 s the shackle springs out and flips over to the side (160 degrees, small overshoot; small camera jolt). |
| 2 | open | 2.75-5.40 | The lock lifts and tumbles away out of frame (2.44-3.20 s). The page swaps to the launch front page at 2.56 s while a light streak sweeps over the glass. One eased move back to the whole phone (2.60-4.60 s). |
| 3 | live | 5.40-14.00 | The whole phone, held with a barely visible push. The cloud end card sits on top. |

## 4. Camera rule (Mads 7 + 8 Dec 2026)
- One subject per beat, at most one eased move, otherwise a barely visible drift.
- Same place = no cut, so the camera runs continuously. No whip.
- shots.py already follows this; don't add moves.
- The cloud motioncheck flags the click jolt at 2.27-2.33 s (planned). It also prints many CAMKINK/CAMPOP/CAMJITTER flags on the camera. These are rounding noise in the dump: the camera looks straight down, so aim steps of 0.00-0.04 degrees (under 1 px) count as kinks. Position steps are smooth. Ignore them unless an aim step goes above 0.1 degrees.

## 5. Steps and gates
Run from `reels\launch-02-laast-op\blender` as `blender -b --python shots.py -- <mode> ...`. look=1 is the default.

1. **Checkout.** If the showcase job already made `C:\Users\madso\afgiftsklage-media-launch`, run `git fetch origin claude/project-thread-2q9izt` and `git checkout FETCH_HEAD` in that worktree. Otherwise:
   ```
   cd C:\Users\madso\afgiftsklage-media
   git fetch origin claude/project-thread-2q9izt
   git worktree add C:\Users\madso\afgiftsklage-media-launch FETCH_HEAD
   ```
   Never switch the main checkout's branch. Close Wallpaper Engine and Medal while rendering.
2. **Smoke test**, 4 stills at final settings:
   ```
   blender -b --python shots.py -- still 100 256 lock@1.0 lock@2.45 open@2.9 live@8.0
   ```
   - Open `log_still.json`. `look.device` must be OPTIX (or CUDA). There must be no `look.missing` and no `EXC`.
   - Check the console for `Error in bpy.app.handlers`. If any of these show up, stop and report.
   - Report the seconds per still. Copy the stills to `OneDrive\Afgiftsklage\Video\launch-02-laast-op\v1\tests\`.
   - Look at the stills:
     - The brass reads as metal, not yellow plastic.
     - The keyhole glows and sits over the yellow button area.
     - At 2.45 s the shackle has popped out and flipped over to the right side. The camera looks straight down, so the phone is a clean rectangle with no keystone.
     - At 2.9 s the streak crosses the glass.
     - At 8.0 s (added 10 Dec): a soft mug top right, a green notebook top left, a pen low left, all out of focus; the desk falls off into shadow away from a warm pool top right.
     - At 8.0 s "Tjek min sag gratis" is readable.
3. **Dry-run checks:**
   - `-- check 10 1 all` must print `CHECK 0 distinct errors`.
   - `-- clip 10 1 all`: the cloud got 0 on all beats.
   - `-- motion 25 4 all`, then `python ..\..\..\pipeline3d\longform\motioncheck.py motion`. Only the flags described in section 4 should show (the click jolt, plus the camera rounding noise).
   - Anything new: stop and report.
4. **Estimate:** 420 frames x the s/still. Expect about 50-60 s per frame, so ~6-7 h. Report it in the first status line. It has to finish before Fri 20:00.
5. **Final render**, detached with a hidden window:
   ```
   Start-Process -WindowStyle Hidden -FilePath blender -ArgumentList '-b','--python','shots.py','--','seqmb','100','256','all' -WorkingDirectory C:\Users\madso\afgiftsklage-media-launch\reels\launch-02-laast-op\blender -RedirectStandardOutput render.log -RedirectStandardError render.err
   ```
   - It is resumable: rerunning the same command renders only missing frames.
   - The log must show OPTIX and no missing assets.
   - Stopping a running render needs Mads's own yes. Plan pauses at beat boundaries (`-- spans`).
6. **Progress file**, detached beside the render:
   ```
   powershell -ExecutionPolicy Bypass -File ..\tools\status.ps1 -Job "Launch Reel Låst op" -Out out -Total 420 -Shots 3
   ```
   - It writes `C:\Users\madso\OneDrive\Afgiftsklage\Video\render-status\current.json` every ~2 min, as `{job, stage, frames_done, frames_total, shots_done, shots_total, started, updated, eta, note}`.
   - When the job ends, write one last update with stage "Waiting for Mads's check".
7. **Plate:**
   ```
   blender -b --python shots.py -- spans > spans.txt
   python make_plate.py spans.txt
   ```
   It must print `plate frames 420 expected 420`. Copy `out\plate.mp4` to `OneDrive\Afgiftsklage\Video\launch-02-laast-op\v1\plate-v1.mp4`. Never overwrite an earlier version.
8. **Frame-to-frame check on the plate:**
   - Run `python ..\..\..\pipeline3d\longform\framediff.py out\plate.mp4` and look at every flagged strip. Save them to `Video\launch-02-laast-op\v1\framecheck\`.
   - Also look for these: the shackle popping instead of swinging, the lock passing through the phone, and the screen flickering between the two pages.
   - Planned events, not errors: the tremble (1.55-2.26 s), the click (2.30 s), the lock leaving (2.44-3.20 s), the page swap (2.56 s) and the light streak (2.50-3.25 s).
   - Fix causes, re-render only those frames (rename the bad ones out of the way, never delete), and repeat until clean.
   - Measure YDIF mean per beat and report it.
9. **Report and stop:**
   - Commit any source change with author `Claude <noreply@anthropic.com>`.
   - Copy `reels\launch-02-laast-op` without `out\` to `OneDrive\Afgiftsklage\Backup\launch-02-laast-op-src\`.
   - Report: the plate path, render time, s/frame, and the results of steps 3 and 8.
   - Write the last progress update and stop. The PC queue thread stages the plate to `/mnt/project-files/social/launch-2026-12/` and tells the launch social thread.

## 7. Rules (always)
- Animated only, never AI-generated video or images. No AI label.
- Never post, upload or book anything. Mads approves the finished cut first.
- Never type passwords, create accounts, sign in anywhere or spend money. Don't touch API keys. Install nothing.
- Never import PIL in anything Blender runs. Never delete files (rename instead). Work only in the worktree.
- One PC job at a time. On a failure or unclear state: stop and report.
- The screens are the real site's own pages. Change nothing on them on the PC.

## 9. Brief checklist (BRIEF-CHECKLIST.md, 10 Dec 2026)
| Line | How this job covers it |
|---|---|
| Cycles pro look, OPTIX, no look.missing | look=1 default; checked in steps 2 and 5 |
| Megascans pavement | Not used: a desk product shot, no pavement |
| Camera presets / same place = no cut | One place, one continuous camera, one eased move per beat |
| Mads's hand v2.1 + overlap check | No figure or hand in this film; `-- clip` still runs |
| Real-world look: dim display glass | The screen is display glass; the waitlist page is dimmed further on purpose (closed) |
| End card + corner tag | Launch film, not a case Reel: no "historie N" tag. End card "afgiftsklage.dk er åben · Gratis vurdering · Klagebrev 49 kr. · Du sender selv" as a cloud Remotion overlay |
| Captions ≤ 2 lines | Cloud overlay |
| Narrator in front + calm music bed | Cloud: Cutroom mix from the plate, with the lock click; check-mix must pass, -16 LUFS |
| Plate from numbered hard-linked sequence, N/N | make_plate.py (step 7) |
| Smoke test + estimate + `-- check` 0 errors | Steps 2-4 |
| framediff + YDIF per shot | Step 8 on the PC; again on the finished cut in the cloud |
| Speech check | Cloud, on the finished cut (the take passed Whisper on 10 Dec) |
| Resumable, detached hidden window, progress file | Steps 5-6 |
| Never delete, no PIL, install nothing, sign in to nothing, worktree | Section 7 |
| One job, Reels first, Fri 20:00 pause, stopping needs Mads's yes | Sections 1, 5, 7 |
| Outputs under `OneDrive\Afgiftsklage\Video\<job>\` with versions | `Video\launch-02-laast-op\v1\` |
