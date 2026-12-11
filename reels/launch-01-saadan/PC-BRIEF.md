# Launch showcase "Sådan virker det": PC brief (pro look, Blender Cycles on "madsifr")

Self-contained: the PC can't read the project's memory, so every rule it needs is in this file.
Checked against `/mnt/project-files/pc-queue/BRIEF-CHECKLIST.md` (10 Dec 2026), line by line, in section 9.

## 1. What this is and what's decided
- Launch video 1 of 2 for the afgiftsklage.dk launch on Sun 20 Dec 2026. Mads approved the script, the Isabella voice and the queue order on 10 Dec 2026 ("we need to prioritise the launch more"). The order is: Reel 19, then **this job**, then "Låst op", then Reel 20.
- One render, two uses. A ~15 s announcement cut posts Wed 16 Dec, and the full ~33 s Reel posts Mon 21 Dec. Both cuts are made in the cloud from the same plate.
- The story: our game-piece figure stands at a walnut desk at night. A yellow kontrolafgift slip lands on the desk. The figure lifts its phone and goes through the real afgiftsklage.dk flow (real site screenshots on the 3D phone). It copies the letter, pastes it into a **generic** complaint form on a laptop (no company name, logo or look) and sends it. The camera pulls back to the whole desk.
- The scene is built and checked in the cloud: `reels/launch-01-saadan/blender/shots.py`, on the long-video kit `pipeline3d/longform/lkit.py` with Mads's own hand (`hand.py` v2.1). **The PC job is the plate only:** smoke test, checks, the final Cycles render, the plate, and frame checks on the plate. The cloud then does captions, end card, music bed, mix, loudness and the speech check, and shows Mads.
- Runs only when the PC queue thread hands over the turn. Weekdays only, and pause cleanly by Fri 20:00.

## 2. Files
Branch `claude/project-thread-2q9izt` of `Afgiftsklage/afgiftsklage-media`, at the commit given in the hand-over message or later. The branch holds Reel 19's branch plus main (camera presets, Cutroom, Megascans).
- `reels/launch-01-saadan/blender/shots.py`: the scene. It has 9 beats (render ids) over 33.5 s: `slip lift quiz answer preview letter copy laptop wide`.
- `reels/launch-01-saadan/blender/tex/`: the phone screens and other textures.
  - `phone.*.png` are real site screenshots (site 47 flow and the site 48 launch front page, 828x1748). `phone.l00`/`phone.l47` are the letter's top and end; `phone.s0580-s0644` are the scroll, one image per video frame (11 Dec, cut from one tall page capture; the old 48 steps stepped and ghosted at the slow ends). Re-render after this change: frames 580-644 only (19.33-21.47 s), then rebuild the plate.
  - `slip.png` is the slip. `form.0-3.png` is the generic laptop form. `tapring.png` is the touch ring.
- `reels/launch-01-saadan/blender/make_plate.py`: joins the frames into `blender/out/plate.mp4`.
- `reels/launch-01-saadan/tools/status.ps1`: the progress file loop (section 6).
- `reels/launch-01-saadan/vo/vo.json`: the voice line and word times the beats are built on. The plate has no sound.
- Assets are already on the PC in `C:\Users\madso\afk-assets` ("ALL 14 FILES OK" on 7 Dec). Never fetch them again. look.py finds them as `<repo>\..\afk-assets`, so the worktree must sit directly in `C:\Users\madso\`, or set `AFK_ASSETS=C:\Users\madso\afk-assets`.

## 3. Beats (30 fps, 1080x1920, 1,005 frames; one place, so NO cuts)
| # | id | time | picture |
|---|---|---|---|
| 1 | slip | 0.00-4.04 | High over the figure's right shoulder: the slip lands on the desk in the first frames, then a slow push towards "750,00 kr." |
| 2 | lift | 4.04-7.14 | One eased hand-over to behind its right shoulder as it lifts the phone. The front page shows, and the thumb taps "Tjek min sag gratis". |
| 3 | quiz | 7.14-10.50 | One push into its view of the phone, curving round its head. Its head and body are hidden once the lens is at its eyes; arm, hand and phone stay. Taps: DSB eller S-tog, then "Appen frøs ...". In its view the lens is 20 degrees off square to the screen. That's a small, natural tilt (Mads 10 Dec); the first build's 44 degrees looked awkward. |
| 4 | answer | 10.50-14.26 | Its view, held (drift): "Din vurdering / Lille chance". The slip is soft behind the phone. |
| 5 | preview | 14.26-16.98 | Held: tap "Jeg tager chancen (49 kr.)", "Det her kommer brevet til at sige", tick "Det passer". |
| 6 | letter | 16.98-21.78 | Held: "Dit klagebrev", then the letter scrolls smoothly to the copy button. |
| 7 | copy | 21.78-22.55 | Held: tap "Kopiér brevet", then "Kopieret". |
| 8 | laptop | 22.55-26.30 | One eased hand-over out of its view to behind its left shoulder, onto the laptop. The figure turns to the laptop and lowers the phone. The form gets the letter pasted in, then Send, then "Tak. Din klage er sendt." |
| 9 | wide | 26.30-33.50 | One pull up and back: figure, laptop, phone, slip, lamp, city lights. The cloud end card sits on top. |

## 4. Camera rule (Mads 7 + 8 Dec 2026)
- One subject per beat, at most one eased move, otherwise a barely visible drift.
- Same place = no cut: hand over with one move. This whole video is one place, so the camera runs continuously.
- No whip. No swing round the figure.
- shots.py already follows this; don't add moves.
- motioncheck flags two planned events: the end of the push into its view (about 8.2 s) and the slip landing (0.0-0.3 s).

## 5. Steps and gates
Use the PC's Blender (the same one the Reel 19 job uses) as `blender -b --python shots.py -- <mode> ...`, run from `reels\launch-01-saadan\blender`. look=1 is the default in shots.py.

1. **Checkout.** Use a new worktree and never touch the main checkout's branch:
   ```
   cd C:\Users\madso\afgiftsklage-media
   git fetch origin claude/project-thread-2q9izt
   git worktree add C:\Users\madso\afgiftsklage-media-launch FETCH_HEAD
   ```
   Close Wallpaper Engine and Medal while rendering; they take 11-25 % of the GPU.
2. **Smoke test**, 4 stills at final settings:
   ```
   blender -b --python shots.py -- still 100 256 slip@1.5 lift@6.0 answer@12.0 laptop@25.0
   ```
   - Open `log_still.json`. `look.device` must be OPTIX (or CUDA). There must be no `look.missing` and no `EXC`.
   - Search the console output for `Error in bpy.app.handlers`. In still mode a pose error is only printed, and the frame renders with the previous pose.
   - If any of these show up, stop and report.
   - Report the seconds per still. Copy the stills to `OneDrive\Afgiftsklage\Video\launch-01-saadan\v1\tests\`.
   - Look at the stills. The slip text is sharp and readable at 1.5 s. The phone screen is dim display glass, not a glowing white panel. The hand holds the phone, never goes through it.
   - Phone shots (10 Dec): the screen faces the lens with only a slight, natural tilt, and the text stays easy to read. The laptop form has a plain red bar at the top (no name, no logo), and the letter starts "Kære DSB".
   - The room (added 10 Dec): through the window, a night city with warm lit windows; no mirror image of the room in the glass; a warm wall light right of the window. Add `wide@32.5` to the stills if you want to see all of it.
   - The room may make frames up to ~15 % slower than before. Report the real s/frame; only stop if the estimate passes Fri 13:00.
3. **Dry-run checks** (no rendering):
   - `-- check 10 1 all` must print `CHECK 0 distinct errors`.
   - `-- clip 10 1 all`: in the cloud, every beat returned `CLIP <id> 0`. Read `clip.json`; it must be `[]`.
   - `-- motion 25 4 all`, then `python ..\..\..\pipeline3d\longform\motioncheck.py motion`. The cloud result was:
     - `slip` 0.03 and 0.23 s KINK on the slip (planned: the slip landing).
     - `quiz` 8.20 s KINK/POP on far objects (planned: the end of the push into its view), and 7.30 s POP on one far city light.
     - `laptop` 23.23 s BLINK on a far building: the body comes back into frame and covers it (harmless).
     - `preview` 16.27 s BLINK on the lamp head at the frame edge (harmless).
   - Anything new: stop and report.
4. **Estimate:** 1,005 frames x the s/still from step 2. Expect about 50-60 s per frame, so ~14-17 h. Report it in the first status line. It has to finish before Fri 20:00. If it can't, plan a pause at a beat boundary (`-- spans` prints them).
5. **Final render**, detached with a hidden window so it survives the session:
   ```
   Start-Process -WindowStyle Hidden -FilePath blender -ArgumentList '-b','--python','shots.py','--','seqmb','100','256','all' -WorkingDirectory C:\Users\madso\afgiftsklage-media-launch\reels\launch-01-saadan\blender -RedirectStandardOutput render.log -RedirectStandardError render.err
   ```
   - It writes `out\<beat>\<frame>.jpg` and skips frames already on disk, so rerunning the same command resumes.
   - The log must show OPTIX and no missing assets.
   - Stopping a running render needs Mads's own yes. Plan pauses at beat boundaries.
6. **Progress file** (required for Mads's queue progress bar). Beside the render, start the loop detached too:
   ```
   powershell -ExecutionPolicy Bypass -File ..\tools\status.ps1 -Job "Launch showcase" -Out out -Total 1005 -Shots 9
   ```
   - It writes `C:\Users\madso\OneDrive\Afgiftsklage\Video\render-status\current.json` every ~2 min, as `{job, stage, frames_done, frames_total, shots_done, shots_total, started, updated, eta, note}`.
   - When the job ends, write one last update with stage "Waiting for Mads's check".
7. **Plate:**
   ```
   blender -b --python shots.py -- spans > spans.txt
   python make_plate.py spans.txt
   ```
   Blender's bundled python works, no PIL. Set `FFMPEG`/`FFPROBE` to `C:\Users\madso\tools\ffmpeg\bin\...` if they're not on PATH. It must print `plate frames 1005 expected 1005`. Copy `out\plate.mp4` to `OneDrive\Afgiftsklage\Video\launch-01-saadan\v1\plate-v1.mp4`. Never overwrite an earlier version: a later run is v2, v3 ...
8. **Frame-to-frame check on the plate** (Mads, 6 Dec 2026: "you're not comparing frames"):
   - Run `python ..\..\..\pipeline3d\longform\framediff.py out\plate.mp4`. It flags BROKEN, JUMP, FREEZE and BLACK frames, and writes strips of frames n-2 .. n+2 with changed cells outlined.
   - Look at every flagged strip. Save them to `Video\launch-01-saadan\v1\framecheck\`.
   - Also look for these: anything that vanishes and comes back, the hand or forearm through the phone or the desk, the figure's head showing for a frame inside its own view, and screen images jumping back.
   - Planned events, not errors:
     - the slip landing (0.0-0.3 s)
     - screen changes at the taps (6.6, 7.2, 8.7, 9.8, 10.4, 14.0, 14.9, 16.3, 16.6, 22.0 s)
     - the moment its body is hidden as the lens reaches its eyes (7.87 s), and shown again on the way out (23.20 s)
     - the laptop form changes (24.2, 25.1, 25.5 s)
   - Fix the cause and re-render only those frames: rename them out of the way, never delete, then rerun step 5. Repeat until clean.
   - Also measure YDIF mean per beat (ffmpeg signalstats). Report it and flag any beat above 8.
9. **Report and stop:**
   - Commit any source change in the worktree with author `Claude <noreply@anthropic.com>`, never Mads's name.
   - Copy `reels\launch-01-saadan` without `out\` to `OneDrive\Afgiftsklage\Backup\launch-01-saadan-src\`.
   - Report: the plate path, render time, seconds per frame, check results (steps 3 and 8, YDIF per beat).
   - Write the last progress update and stop. The PC queue thread stages the plate to `/mnt/project-files/social/launch-2026-12/` and tells the launch social thread.

## 7. Rules (always)
- Animated only, never AI-generated video or images. No AI label.
- Never post, upload or book anything. Mads approves the finished cut first.
- Never type passwords, create accounts, sign in anywhere or spend money. Don't touch API keys. Install nothing.
- Never import PIL in anything Blender runs. Never delete files (rename instead).
- Never switch the branch of `C:\Users\madso\afgiftsklage-media`; work in the worktree.
- One PC job at a time. Reels go ahead of long videos. On a failure or unclear state: stop and report, don't improvise around it.
- Facts on screen are the real site's own text, the slip (750 kr.) and the generic form. Change none of them on the PC.

## 9. Brief checklist (BRIEF-CHECKLIST.md, 10 Dec 2026)
| Line | How this job covers it |
|---|---|
| Cycles pro look, OPTIX, no look.missing | look=1 default; checked in steps 2 and 5 |
| Megascans pavement | Not used: indoor desk scene, no pavement in frame |
| Camera presets / same place = no cut | One place, one continuous camera, one eased move per beat (section 4) |
| Mads's hand v2.1 + hand/phone overlap check | `figure()` from lkit; `-- clip` in step 3 |
| Real-world look: dim display glass | Phone and laptop screens are display glass (dark glossy base, image only as light) |
| End card + corner tag | This is a launch film, not a case Reel: no "historie N" tag. End card "afgiftsklage.dk · Gratis vurdering · Klagebrev 49 kr. · Du sender selv" (announcement cut: "Åbner søndag 20. december") as a cloud Remotion overlay, never baked into frames |
| Captions ≤ 2 lines, never on the paper's text | Cloud overlay; the plate has no text of its own besides the screens and slip |
| Narrator in front + calm music bed | Cloud: Cutroom mix from the plate (voice in front, calm bed, check-mix must pass, -16 LUFS) |
| Plate from numbered hard-linked sequence at -framerate 30, N/N | make_plate.py (step 7) |
| Smoke test + full estimate + `-- check` 0 errors | Steps 2-4 |
| framediff + YDIF per shot, strips looked at | Step 8 on the PC; again on the finished cut in the cloud |
| Speech check | Cloud, on the finished cut (the take already passed Whisper on 10 Dec) |
| Resumable, detached hidden window, progress file every ~2 min | Steps 5-6 |
| Never delete, no PIL, install nothing, sign in to nothing, worktree | Section 7 |
| One job, Reels first, Fri 20:00 pause, stopping needs Mads's yes | Sections 1, 5, 7 |
| Outputs under `OneDrive\Afgiftsklage\Video\<job>\` with versions | `Video\launch-01-saadan\v1\` |
