# Launch showcase "Sådan virker det" v2 + v3: PC brief (pro look, real person, Blender Cycles on "madsifr")

**v3 job (13 Dec 2026): go straight to section 10.** It is a short partial re-render on top of the finished v2 frames. Sections 1-9 describe v2 and still hold for every rule, setting and check.

Self-contained: the PC can't read the project's memory, so every rule it needs is in this file.
Checked against `/mnt/project-files/pc-queue/BRIEF-CHECKLIST.md` (10 Dec 2026), line by line, in section 9.

## 1. What this is and what's decided
- Launch video 1 of 2 for the afgiftsklage.dk launch on Sun 20 Dec 2026. **v2 replaces v1 and the v1b patch completely** (render all frames again; keep the v1 files, never overwrite them).
- Why v2 (Mads, 11 Dec 2026, on the v1 plate): "it should be a human doing it, with actual taps" and "the buying itself goes too fast up until the scrolling ... make it slower, more realistic". So:
  - The figure is now a real person from the shared humans library: `pax_f` (yellow sweater), seated on a swivel chair at the walnut desk, at real scale.
  - She holds the phone in her LEFT hand and taps with her RIGHT index finger: 11 visible taps and 3 finger scrolls. Every screen change on the phone comes from a tap or a scroll she makes. Each tap: the finger hovers ~0.55 s, presses, lifts. Long reads: the finger waits off the screen's lower right.
  - On the laptop her right index finger is on the trackpad; a cursor moves with it, clicks into the form (paste) and clicks Send.
  - Human pace: 40.2 s instead of 33.5 s. The voice is the same approved take, with the lines re-spaced.
- Mads allowed the PC to run this over the weekend of Sat 12-Sun 13 Dec, **after "Låst op" finishes**. The PC queue thread hands over the turn.
- One render, two uses: a ~15 s announcement cut (Wed 16 Dec) and the full Reel (Mon 21 Dec), both cut in the cloud from this plate.
- **The PC job is the plate only:** smoke test, checks, the final Cycles render, the plate, and frame checks on the plate. The cloud then does captions, end card, music bed, mix, loudness and the speech check, and shows Mads.

## 2. Files
Branch `claude/project-thread-2q9izt` of `Afgiftsklage/afgiftsklage-media`, at the commit given in the hand-over message or later.
- `reels/launch-01-saadan/blender/shots.py`: the scene (v2). 8 beats (render ids) over 40.2 s: `slip front quiz verdict buy letter laptop wide`.
- `reels/launch-01-saadan/blender/flow.py`: the phone flow: tap times and spots, scrolls, which screen shows when.
- `reels/launch-01-saadan/blender/tex/`: `phone.*.png` are real site 48c screenshots (828x1748): 13 static screens plus 110 scroll frames (`phone.a0506-a0542`, `phone.p0631-p0666`, `phone.s0779-s0815`, one image per video frame, cut from tall page captures). About 125 phone images are loaded as layers at once (~0.8 GB of textures; fine on 8 GB VRAM). `slip.png`, `form.0-3.png` (generic laptop form, plain red bar, no name or logo), `tapring.png`, `phone.000.png`.
- `reels/launch-01-saadan/blender/make_plate.py`: joins the frames into `blender/out/plate.mp4`.
- `reels/launch-01-saadan/tools/status.ps1`: the progress file loop (section 6).
- `reels/launch-01-saadan/vo/vo.json`: the re-spaced voice (38.58 s). The plate has no sound.
- **Humans library:** `C:\Users\madso\afk-assets\humans\humans.blend` (sha256 starts `a91155293529a21f`, 230 MB, the same file the Reel 23 / Danish long jobs use). If it isn't there, stop and report (the PC queue thread ships it). Set `AFK_HUMANS` to that path if the default lookup fails.
- Assets are already on the PC in `C:\Users\madso\afk-assets` ("ALL 14 FILES OK" on 7 Dec). Never fetch them again. Set `AFK_ASSETS=C:\Users\madso\afk-assets` if the worktree doesn't sit directly in `C:\Users\madso\`.

## 3. Beats (30 fps, 1080x1920, 1,206 frames; one place, so NO cuts)
| # | id | time | picture |
|---|---|---|---|
| 1 | slip | 0.00-4.30 | Over her right shoulder: the slip lands on the desk in the first frames, slow push towards "750,00 kr." Her right hand rests on the desk. |
| 2 | front | 4.30-8.70 | She lifts the phone; one eased move into her view of the phone (lens 20 degrees off the screen normal: a slight natural tilt, Mads 10 Dec). Her right hand comes up; she taps "Tjek min sag gratis" (6.55), then "Hurtig klage" (8.05). Her head and body are hidden once the lens is at her eyes; arms, hands and phone stay. |
| 3 | quiz | 8.70-13.30 | Her view, held (drift): taps "DSB eller S-tog" (9.45), "Appen frøs" (11.05), "Få min gratis vurdering" (12.55). |
| 4 | verdict | 13.30-18.20 | "Din vurdering / Lille chance": she reads (finger off the screen), then scrolls with her finger (16.85) to "Jeg tager chancen". |
| 5 | buy | 18.20-21.90 | Tap "Jeg tager chancen" (18.55), "Passer det?" page, finger scroll (21.00). |
| 6 | letter | 21.90-27.40 | Ticks three boxes (22.75, 23.40, 24.05), taps "Betal 49 kr." (24.95), the letter, a finger scroll (25.95), taps "Kopiér brevet" (27.75). |
| 7 | laptop | 27.40-31.40 | The phone goes down to her lap, the camera eases out of her view to over her right shoulder onto the laptop; her right hand arcs over to the trackpad. Cursor click into the form (29.75, letter pasted), click Send (30.75), "Tak" (31.05). Her finger on the pad and the slip are in frame. |
| 8 | wide | 31.40-40.20 | One pull up and back: her at the desk, laptop, phone, slip, lamp, the night city. The cloud end card sits on top. |

## 4. Camera rule (Mads 7 + 8 Dec 2026)
- One subject per beat, at most one eased move, otherwise a barely visible drift. Same place = no cut. No whip, no swing round her.
- Moves: slow push on the slip (0-4.05), into her view (4.05-5.65), out of her view onto the laptop (28.00-29.45), pull back to the wide (31.4-35.8). shots.py already follows this; don't add moves.

## 5. Steps and gates
Use the PC's Blender (the same one the Reel 19 job uses) as `blender -b --python shots.py -- <mode> ...`, run from `reels\launch-01-saadan\blender`. look=1 is the default in shots.py.

1. **Checkout.** A new worktree, never touch the main checkout's branch. If `C:\Users\madso\afgiftsklage-media-launch` already exists from v1, make a new one instead (never delete it):
   ```
   cd C:\Users\madso\afgiftsklage-media
   git fetch origin claude/project-thread-2q9izt
   git worktree add C:\Users\madso\afgiftsklage-media-launch-v2 FETCH_HEAD
   ```
   Close Wallpaper Engine and Medal while rendering; they take 11-25 % of the GPU.
2. **Smoke test**, 5 stills at final settings:
   ```
   blender -b --python shots.py -- still 100 256 slip@2.0 front@6.53 verdict@17.1 laptop@30.75 wide@37.0
   ```
   - `log_still.json`: `look.device` OPTIX (or CUDA), no `look.missing`, no `EXC`. The console has no `Error in bpy.app.handlers` and no "humans.blend not found". Any of these: stop and report.
   - Report the seconds per still. Copy the stills to `OneDrive\Afgiftsklage\Video\launch-01-saadan\v2\tests\`.
   - Look at them: a real woman in a yellow sweater (not a game piece). At 6.53 her right index fingertip is on the yellow button; at 17.1 it drags the page; her right thumb is tucked, never over the screen. The phone screen is dim display glass, readable, with only a slight tilt. At 30.75 her finger is on the trackpad, the cursor is on Send, the form has a plain red bar and the pasted letter. Fingers never go through the phone or the laptop.
3. **Dry-run checks** (no rendering; each takes a while with a person in the scene):
   - `-- check 10 1 all` must end with `LIMITS 0 frames over`, `HANDCHECK 0 hits` and `CHECK 0 distinct errors`. (Cloud result 11 Dec: see section 8.)
   - Optional, if time allows: `set SC_CLIP=1` first, then the same check also prints `BODYCLIP` (her body against desk, chair, laptop, slip); the cloud result is in section 8.
   - `-- motion 25 4 all`, then `python ..\..\..\pipeline3d\longform\motioncheck.py motion`. Planned events are listed in section 8. Anything new: stop and report.
4. **Estimate:** 1,206 frames x the s/still from step 2. v1 ran ~50 s/frame. With a real person, the figures kit also fits her fingers to the phone on every frame (a few seconds of CPU per frame before the GPU starts), so expect ~55-70 s, ~18-24 h. Report it in the first status line. Weekend run allowed by Mads (12-13 Dec); it must be done by Mon 14 Dec 08:00. If it can't, plan a pause at a beat boundary (`-- spans` prints them) and report.
5. **Final render**, detached with a hidden window so it survives the session:
   ```
   Start-Process -WindowStyle Hidden -FilePath blender -ArgumentList '-b','--python','shots.py','--','seqmb','100','256','all' -WorkingDirectory C:\Users\madso\afgiftsklage-media-launch-v2\reels\launch-01-saadan\blender -RedirectStandardOutput render.log -RedirectStandardError render.err
   ```
   - It writes `out\<beat>\<frame>.jpg` and skips frames already on disk, so rerunning resumes. The log must show OPTIX and no missing assets.
   - Stopping a running render needs Mads's own yes. Plan pauses at beat boundaries.
6. **Progress file** (Mads's queue progress bar). Beside the render, start the loop detached too:
   ```
   powershell -ExecutionPolicy Bypass -File ..\tools\status.ps1 -Job "Launch showcase v2" -Out out -Total 1206 -Shots 8
   ```
   It writes `C:\Users\madso\OneDrive\Afgiftsklage\Video\render-status\current.json` every ~2 min (`{job, stage, frames_done, frames_total, shots_done, shots_total, started, updated, eta, note}`). When the job ends, one last update with stage "Waiting for Mads's check".
7. **Plate:**
   ```
   blender -b --python shots.py -- spans > spans.txt
   python make_plate.py spans.txt
   ```
   Blender's bundled python works, no PIL. Set `FFMPEG`/`FFPROBE` to `C:\Users\madso\tools\ffmpeg\bin\...` if they're not on PATH. It must print `plate frames 1206 expected 1206`. Copy `out\plate.mp4` to `OneDrive\Afgiftsklage\Video\launch-01-saadan\v2\plate-v2.mp4`. Never overwrite an earlier version.
8. **Frame-to-frame check on the plate** (Mads, 6 Dec 2026: "you're not comparing frames"):
   - `python ..\..\..\pipeline3d\longform\framediff.py out\plate.mp4` flags BROKEN, JUMP, FREEZE and BLACK frames and writes strips of frames n-2 .. n+2. Look at every flagged strip; save them to `Video\launch-01-saadan\v2\framecheck\`.
   - Also look for: a finger or hand through the phone, the laptop or the desk; her head showing for a frame inside her own view; screen images jumping back; the right thumb over the screen.
   - Planned events, not errors:
     - the slip landing (0.0-0.3 s)
     - phone screen changes at the taps: 4.3 (front page in), 6.7, 8.2, 9.6, 11.2, 12.7, 18.7, 22.9, 23.55, 24.2, 25.15, 27.9 s
     - finger scrolls (the page moves under her finger): 16.85-18.05, 21.0-22.2, 25.95-27.15 s
     - her head/body hidden as the lens reaches her eyes and shown again on the way out (hidden at 4.967 s, shown at 28.667 s)
     - the laptop form changes (29.85, 30.75, 31.05 s) and the cursor appearing (28.6 s)
   - Fix the cause and re-render only those frames: rename them out of the way, never delete, then rerun step 5. Repeat until clean.
   - Also measure YDIF mean per beat (ffmpeg signalstats). Report it and flag any beat above 8.
9. **Report and stop:**
   - Commit any source change in the worktree with author `Claude <noreply@anthropic.com>`, never Mads's name.
   - Copy `reels\launch-01-saadan` without `out\` to `OneDrive\Afgiftsklage\Backup\launch-01-saadan-v2-src\`.
   - Report: the plate path, render time, seconds per frame, check results (steps 3 and 8, YDIF per beat).
   - Write the last progress update and stop. The PC queue thread stages the plate to `/mnt/project-files/social/launch-2026-12/` and tells the launch social thread.

## 8. Cloud check results (11 Dec 2026, low-res, the commit handed over)
Kit: media main 1f79ff2 (figures with Mads's thumb wrap, living fingers, joint limits, smooth wrist search PR 36, flat palm on a surface PR 37/39). Her resting right hand (0-6 s, before she reaches for the phone) uses the kit's hand_on as it is: the real palm flat on the desk, fingers and thumb resting on it, palm point lifted 2 mm so the living fingers never graze the top. Taps, scrolls and the trackpad use the kit as it is.
- `check 10 1`, every 2nd frame, `SC_CLIP=1` (all beats 0 errors, 0 joints over, 0 hand hits, 0 body overlaps):
  - slip: LIMITS 0 of 65 · front (resting part 4.3-6.2 s on 1f79ff2; rest of the beat on 9f91169): 0 of 29 / 0 of 66 · quiz: 0 of 69
  - verdict buy letter: 0 of 213 · laptop wide: 0 of 192 (on 54298ba; PR 37/39 change only hand_on and held-card spin, which these beats don't use)
- Her head/body: shown at the start, hidden at 4.967 s (the lens reaches her eyes), shown again at 28.667 s (on the way out to the laptop). Both are planned events in step 8.
- The motion dump (`-- motion 25 4 all`) was NOT run in the cloud: posing a person takes ~30 s per frame here. Step 3's motion check on the PC is the first one. Planned events are in step 8; anything else (an arm or a hand jumping between two frames, the phone hopping) means stop and report.
- Debug switches in shots.py, for checks only, never for the render: `SC_SPAN=beat:a:b` (check part of a beat), `SC_SMOOTH=0`, `SC_WDBG=1`, `SC_BDBG=1`, `SC_CLIPG=1`, `SC_DBG=1`, `SC_PDBG=1`, `SC_CLIP=1`.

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
| Real human figure + hand/phone overlap check | pax_f from humans.blend; `check` prints HANDCHECK + LIMITS (both 0) in step 3 |
| Real-world look: dim display glass | Phone and laptop screens are display glass (dark glossy base, image only as light) |
| End card + corner tag | This is a launch film, not a case Reel: no "historie N" tag. End card "afgiftsklage.dk · Gratis vurdering · Klagebrev 49 kr. · Du sender selv" (announcement cut: "Åbner søndag 20. december") as a cloud Remotion overlay, never baked into frames |
| Captions ≤ 2 lines, never on the paper's text | Cloud overlay; the plate has no text of its own besides the screens and slip |
| Narrator in front + calm music bed | Cloud: Cutroom mix from the plate (voice in front, calm bed, check-mix must pass, -16 LUFS) |
| Plate from numbered hard-linked sequence at -framerate 30, N/N | make_plate.py (step 7) |
| Smoke test + full estimate + `-- check` 0 errors | Steps 2-4 (1,206 frames) |
| framediff + YDIF per shot, strips looked at | Step 8 on the PC; again on the finished cut in the cloud |
| Speech check | Cloud, on the finished cut (the take already passed Whisper on 10 Dec) |
| Resumable, detached hidden window, progress file every ~2 min | Steps 5-6 |
| Never delete, no PIL, install nothing, sign in to nothing, worktree | Section 7 |
| One job, Reels first, weekend only with Mads's yes (given for 12-13 Dec), stopping needs Mads's yes | Sections 1, 5, 7 |
| Outputs under `OneDrive\Afgiftsklage\Video\<job>\` with versions | `Video\launch-01-saadan\v2\` |

## 10. v3: steady resting hand + a longer opening (13 Dec 2026, ~232 new frames, ~3.5 h)
**What changed (Mads, 13 Dec 2026, on the finished v2):**
- "Right at the start, her arms twitching like crazy." Cause found in the cloud: the kit's `hand_on` wrist search re-ran every frame and, with her breathing, flipped between two near-equal answers, so the resting hand jumped 7-8 mm and the fingertips 2 cm between frames. v3 solves the resting arm once and holds it (`rest_arm` in shots.py); only the kit's slow living-finger drift plays on it. Cloud check: 0 mm jumps.
- A new opening with more pull (Mads picked it on a card): "750 kroner i kontrolafgift. Og du synes, den er uretfærdig." / "Hvordan klager du? Afgiftsklage.dk viser dig gratis, om du har en sag." It is 1.7 s longer, so shots.py stretches the slip beat smoothly (`tmap`, no speed jump). **From v2 frame 181 on, every frame is the same picture 51 frames later.** v3 has 1,257 frames (41.9 s).
- So only v3 frames 0-231 are new. Frames 232-1256 are copies of v2 frames 181-1205.

**Steps:**
1. **Checkout:** a NEW worktree at the commit in the hand-over message (or later), e.g. `C:\Users\madso\afgiftsklage-media-launch-v3`. Never touch the v2 worktree's files except to read and copy them.
2. **Spans:** from `reels\launch-01-saadan\blender` in the v3 worktree: `blender -b --python shots.py -- spans > spans.txt`. The last line must be `SPAN wide 993 1257` (slip 0-180, front 180-312). If not, stop and report.
3. **Copy the kept frames** (copies only; the v2 folder is never changed):
   ```
   python ..\tools\reuse_v2.py C:\Users\madso\afgiftsklage-media-launch-v2\reels\launch-01-saadan\blender\out spans.txt out
   ```
   It must print `copied 1025 ... left to render: v3 frames 0-231`. If it says v2 frames are missing, stop and report (find where the v2 frames are; never re-render them).
4. **Smoke stills** at final settings: `blender -b --python shots.py -- still 100 256 slip@1.0 slip@3.0 slip@5.2 front@7.4`. Same gates as step 2 of section 5 (OPTIX, no missing, no handler errors). Look: her right hand lies flat and relaxed on the desk at 1.0/3.0/5.2; at 7.4 it is on its way up to the phone. Report s/still.
5. **Dry-run check of the new part:** `-- check 10 1 slip front` must end `CHECK 0`, `LIMITS 0 frames over`, `HANDCHECK 0 hits` (cloud 13 Dec on this commit: all 0, BODYCLIP 0). Then the motion check on the new part only: `set SC_SPAN=front:6.0:7.8` and `-- motion 25 4 slip front`, then `python ..\..\..\pipeline3d\longform\motioncheck.py motion`. Her right hand must not jump between frames anywhere in 0-6 s. Planned: the slip landing (0.0-0.3 s), her hand leaving the desk for the phone (7.05-7.7 s), front page in at 6.0 s, head hidden at ~6.7 s.
6. **Render the missing frames** (seqmb skips everything already on disk, so this renders exactly v3 frames 0-231):
   ```
   Start-Process -WindowStyle Hidden -FilePath blender -ArgumentList '-b','--python','shots.py','--','seqmb','100','256','slip','front' -WorkingDirectory C:\Users\madso\afgiftsklage-media-launch-v3\reels\launch-01-saadan\blender -RedirectStandardOutput render.log -RedirectStandardError render.err
   ```
   Progress file as in section 6 with `-Job "Launch showcase v3" -Total 232 -Shots 2` (counts only the new frames). ~232 x ~53 s = ~3.4 h.
7. **Plate:** `python make_plate.py spans.txt` must print `plate frames 1257 expected 1257`. Copy `out\plate.mp4` to `OneDrive\Afgiftsklage\Video\launch-01-saadan\v3\plate-v3.mp4` (never overwrite v2).
8. **Frame check** on the plate as section 5 step 8, and LOOK at every strip in 0-8 s, plus the join at frames 230-234 (7.67-7.8 s): no jump where the new frames meet the copied ones. Planned events in v3 times: everything in section 5 step 8 after 4.3 s moves 1.7 s later (front page in at 6.0 s, taps from 8.25 s, head hidden 6.667 s, shown 30.367 s).
9. **Report and stop:** commit nothing unless you changed a source file (author Claude). Report the plate path, render time, s/frame, check results, the join check. The PC queue thread stages `plate-v3.mp4` to `/mnt/project-files/social/launch-2026-12/saadan-v3/` and tells the launch social thread, which builds the cut (captions, sound and the new voice lines are ready in the cloud).
