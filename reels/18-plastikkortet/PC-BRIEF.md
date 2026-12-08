# Reel 18 "Bestilt er ikke gyldigt": Blender build on the PC (brief, 5 Dec 2026)

This brief is self-contained: the PC session can't read project memory, so every rule it needs is here.
Start it only when the PC render-queue thread hands over the turn (job 4 in its queue). One PC job at a time.

## 1. What this is and what's already decided
- Case: Ankenævnet 26-0002, Lokaltog A/S, 1.000 kr., upheld 2 Sep 2026. Train. Slot Sun 13 Dec 2026 19:00 (booked only after Mads's yes on the full cut, never by the PC).
- Script v2 and the look are **approved by Mads (4 Dec)**. Mads: build and render it in Blender on the PC, no rush. "I don't care if it takes days to render ... If it's better, I'd happily wait." So: quality over speed, always.
- **The one moment:** at the check, your phone still says green "Bestilt ✓" while the inspector's scanner says red "Intet gyldigt kort". Ordered, but not valid. Everything else is set-up or pay-off for that moment.
- Why this rebuild exists: cut 1 (cloud three.js) was flat, half the motion of Reels 2-4, five story steps, paper shots, a still opening. Don't repeat any of that.

## 2. Files (this branch: `claude/project-thread-1a9lt9` of afgiftsklage/afgiftsklage-media)
- Voice, final take (do not re-record, one take per script): `reels/18-plastikkortet/vo2/vo2_raw.mp3` (29.15 s, Isabella, eleven_v4) and `vo2/vo2_words.json` (word times). The take is used as is: line times below come from it.
- Look target (approved): `reels/18-plastikkortet/LOOK.md` and `remotion/src/LookTest.tsx` (8 s key moment, cloud). Rebuild that look in Blender and go beyond it.
- Finish target: Mads's north-star reference and the 4 Dec references are described in section 5 below (the videos are internal and stay off the PC).
- Blender kit and the closest precedents (main checkout `C:\Users\madso\afgiftsklage-media`, local branch `pc/reels-3d`): `pipeline3d/blender/kit.py`, `rail.py` (generic local train + halt, no operator livery), `metro.py`; `reels/08-en-station-3d/shots.py` (local train, 1.000 kr.), `reels/03-kortlaeseren-3d/shots.py` (the moment-punch-in craft), `reels/07-kortet-udloebet-3d/shots.py` (expired card on the phone).
- Old cut-1 sources for textures/SFX only: `reels/18-plastikkortet/remotion/` and `tools/` on this branch. SFX: reuse the SFX from Reels 3 and 8 on `pc/reels-3d` (doors, train, stamp, chime); the cut-1 SFX are not in git.
- Fetch this branch into a separate worktree (e.g. `C:\Users\madso\afgiftsklage-media-r18`) so the main checkout with the local-only Reel sources stays untouched. Windows has no bash: run the Python/Node steps directly.

## 3. Shot list (times = the voice take; total 30.8 s, 30 fps, 1080x1920)
| # | Time (s) | Voice | Picture | Transition out |
|---|---|---|---|---|
| 1 | 0.00-4.10 | "1.000 kr. Selvom det nye ungdomskort var bestilt." | **Moving from frame 0.** Dark set, product-shot light. The slip ("Lokaltog · Tog · Kontrolafgift · 1.000 kr.") slaps down beside a phone showing green "Ungdomskort · Bestilt ✓". Slip lands by 0.30 s, amount readable by 0.40 s. Camera keeps pushing; rack focus slip -> phone on "bestilt" (3.08). | Rewind: the phone screen's green glow becomes the lit train window (match transition, not a hard cut). |
| 2 | 4.10-6.50 | "Du stiger på toget kl. 7.40." | Dark December morning at a small halt, blue hour, the lit two-car train. Your figure hops on on "stiger" (4.28). Clock 7:40 visible (platform clock or phone) on "syv fyrre" (5.52). Breath/mist in cold air, wet platform reflections. | Camera follows you in through the door into the carriage. |
| 3 | 6.50-10.20 | "Dit gamle kort er udløbet. Men du har bestilt et nyt." | Phone in your hand, over the shoulder facing you, screen fills a big part of the frame: "Ungdomskort · Udløbet" (grey/red) on "udløbet" (7.72), flips to "Bestilt ✓" (green) on "bestilt" (9.08). UI springs in with a small overshoot. | Rack focus past the phone down the aisle. |
| 4 | 10.20-11.70 | "Så kommer kontrollen." | The inspector comes down the aisle (anticipation, not a straight-line slide), rack focus inspector -> your phone. | Inspector raises the scanner into frame. |
| 5 | 11.70-16.00 | "Men det nye kort er et plastikkort. Det gælder først fra den 20." | **THE MOMENT.** Phone green "Bestilt ✓" and scanner red "Intet gyldigt kort", side by side, both glowing. Scanner turns red on "plastikkort" (12.88): tight punch-in, red floods the frame edges, a short shake (Reel 3 craft). On "plastikkort" (12.88) the new card appears beside the phone only as a **glowing white line drawing** (outline draws itself, no fill: it doesn't exist yet). On "tyvende" (15.04) a small "Gyldig fra 20.12." label on the outline (no calendar walk). The outline stays hollow in this shot; it only turns into the real, solid card in shot 8. | The red scanner screen turns into the slip coming at camera. |
| 6 | 16.00-18.30 | "1.000 kr. i kontrolafgift." | The slip comes at you and lands; slam + small shake on "Tusind" (16.00). Amount counts or slams in. | Slip slides to centre on the dark set. |
| 7 | 18.30-23.40 | "Ankenævnet: Kortet skal være kommet og gælde, før du rejser. Du taber." | Short. The slip gets the stamp ("AFGIFTEN STÅR") on "taber" (22.64), stamp glows in. **No paper stack, no letter, no board building.** | The stamp's glow wipes to the platform. |
| 8 | 23.40-26.10 | "Bestilt er ikke det samme som gyldigt." | Same halt as shot 2, but now you hold the real card/phone BEFORE stepping on: the line-drawn card from shot 5 fills in and becomes the solid 3D card ("Ungdomskort · Gyldigt ✓"), draw-then-solid in about 0.6 s on "gyldigt" (25.28). Then you step on. | Train doors close. |
| 9 | 26.10-30.80 | "Send den til den, der altid tager toget hjem til jul." | The train leaves into the dark, tail lights draw light streaks that resolve into the end card "Læs mere på afgiftsklage.dk" (north-star style: the last object becomes the words). End card fully readable from 29.2 to 30.8. | End. |

On-screen captions (Remotion overlay, top band, 1-2 lines, numerals as shown; **word-pill style**: short chunks of 3-5 words, the word being spoken sits in a white pill with dark text, words already spoken stay white, words not yet spoken are grey; key words "1.000 kr.", "bestilt", "plastikkort", "taber", "gyldigt" get the pill in yellow #f6c419 instead): use the script text exactly: "1.000 kr. Selvom det nye ungdomskort var bestilt." / "Du stiger på toget kl. 7.40." / "Dit gamle kort er udløbet. Men du har bestilt et nyt." / "Så kommer kontrollen." / "Men det nye kort er et plastikkort. Det gælder først fra den 20." / "1.000 kr. i kontrolafgift." / "Ankenævnet: Kortet skal være kommet og gælde, før du rejser. Du taber." / "Bestilt er ikke det samme som gyldigt." / "Send den til den, der altid tager toget hjem til jul." Split long lines into two caption cards by phrase. Badge "Ægte sag fra Ankenævnet" only in the first 3 s.

## 4. Look (approved, from LOOK.md, now in Blender)
- One palette: night navy/black + warm amber practicals (#ffd7a1-#ffe2bd) against a cold blue fill (#4a6fb0-#5d7fb8). Green only for "Bestilt"/"Gyldigt", red only for the loss (scanner, stamp).
- Render in **Cycles** (OptiX on the RTX 3060 Ti, denoiser on), not EEVEE: real bounce light, soft shadows, depth of field per shot, motion blur, glare on lamps and screens, light volumetric haze in the carriage and on the platform. Real materials: glass on phone and scanner screens, paper fibre on the slip, brushed metal on the scanner, wet platform.
- Cameras: closer and lower than cut 1, something big in the foreground, always moving and eased, rack focus between subject and the object of the moment. No frame without movement.
- The "du" figure: the same figure as Reels 2-4 (white with a yellow collar) unless Mads has said otherwise in the queue thread.
- No real operator livery, logos or station names (rail.py is generic on purpose). The company only appears as text on the slip.

## 5. Finish references (described here, the videos stay internal)
- **North star** (Mads's end goal): no hard cuts, each object turns into the next; one hero object lit like a product photo (key + rim light on a dark set); real materials; one palette; always eased motion, never frozen; light carries the transformations; the ending resolves into the brand words.
- **Clay-to-photoreal Porsche**: the same scene becomes real only through light, materials, particles and lens. That's the jump from cut 1 to this build.
- **Motion-graphics showreel**: how the phone and scanner UI moves: elements spring in with a small overshoot, a finger acts out the tap, glows on the beat.
- **"Dopamine loop" Reel (5 Dec)**: one dark world of glowing white line objects, soft floor reflections, bloom, ONE warm accent that travels through every scene, and scenes linked by camera moves, not cuts. For Reel 18 we take: (a) the line drawing that turns into the real object (the plastic card, shots 5 and 8), (b) the word-pill captions, (c) the travelling accent: the yellow of the "du" figure's collar is the only yellow in the Reel until the end card, so the eye always finds "you". We do NOT take its chapter timeline or step headings here (one moment in 30 s doesn't need chapters); those are for statistics or multi-step Reels later.
- **HUD statistics Reel ("Junior/Senior", 5 Dec)**: counters and bars that fill on the beat. Not used in Reel 18 beyond the amount counting up in shot 6.
- **Reel 3** stays the reference for story, pace and our world.

## 6. Steps and gates
1. Build the set and shot 5 (the moment) first. Render 3 test frames (12.0, 13.2, 15.2 s) in Cycles at final settings; note the seconds per frame. Save to `OneDrive\Afgiftsklage\Video\reel-18-v2\tests\`.
2. Self-check those frames against LOOK.md and section 4. Fix, then render shot 5 as a moving clip and check it in motion.
3. Build shots 1-4 and 6-9. Stills at each shot's middle, then a low-sample motion preview of the whole Reel; check timing against the voice (every cue lands on its word).
4. Final Cycles render of all frames (use as many samples as needed for a clean image; time is not a constraint, but report the estimate before starting if it's over ~12 hours so the queue thread can plan). Render to a NEW folder, never overwrite.
5. Remotion overlay: captions, badge, end card text, sound (voice in front, SFX and any music well under it, about -16 LUFS integrated). Output `reel-18-v2.mp4` to `OneDrive\Afgiftsklage\Video\reel-18-v2\`.
6. Check the finished file as moving clips against this list before reporting: mean motion at Reel 3 level (ffmpeg signalstats YDIF mean about 3.3-4.6), no still longer than 1.5 s, no paper shot over 2 s, no text cut off at the frame edge, captions at most 2 lines, badge only in the first 3 s, the event moving in frame one, no English text anywhere, every cue on its word.
7. Commit sources locally on the worktree branch with author `Claude <noreply@anthropic.com>` (never Mads's name), copy the source folder to `OneDrive\Afgiftsklage\Backup\reel-18-v2-src\`, and report: file path, length, the check results, render time. Then stop. The PC does NOT start the next Reel's build while this one waits for Mads's check.

## 6b. Progress file for Mads's queue progress bar (required)
While any Reel 18 job runs on the PC (build, test frames, renders, edit), run a small separate PowerShell loop beside it that never touches the render itself. Every ~2 minutes it writes `C:\Users\madso\OneDrive\Afgiftsklage\Video\render-status\current.json` (UTF-8, create the folder if missing, write to a temp file then rename so it's never half-written):
```json
{"job":"Reel 18 Plastikkortet","stage":"Building shots","frames_done":0,"frames_total":924,"shots_done":0,"shots_total":9,"started":"2026-12-05T23:10:00+01:00","updated":"2026-12-05T23:12:00+01:00","eta":null,"note":"one short line"}
```
- `stage` is one of: Building shots | Look test | Rendering shots | Edit + sound | Done | Waiting for Mads's check.
- `frames_done`/`frames_total`: count finished frame files in the current render folder against the frames planned (924 for 30.8 s at 30 fps; use the real number per pass). `shots_done` out of 9.
- `started`/`updated`/`eta` in ISO 8601 with the Danish offset (+01:00); `eta` from the measured seconds per frame, or null before the first frames.
- When the job ends, write a last update with stage "Waiting for Mads's check" (or "Done"), then stop the loop.

## 6c. Frame-to-frame comparison pass (required before "checked")
Mads, 6 Dec 2026, on the Danish long video: the bus jittered, doors didn't close fully, people morphed through solids, the top half of the bus vanished, text covered the action, and "you say it's checked frame by frame, but you're not comparing frames". So for every render (raw frames and final mp4):
1. Diff each frame against its neighbours: SSIM or mean absolute difference, plus an edge/silhouette diff. Inside a shot, flag spikes, objects that vanish and return, sudden big area changes, and position jitter of train, doors and figures. Skip the planned transitions.
2. Look at every flagged pair (save side by side to `Video\reel-18-v2\framecheck\`), fix the cause in the scene, re-render those frames, and repeat until the pass is clean.
3. Check that no caption covers faces, hands, phone, scanner, slip or doors.
4. Report the frames compared, frames flagged, causes fixed and the final result. Only then is the cut "checked", and the message to Mads says it was compared frame by frame.
While building: doors reach their full end pose, no limbs through seats or poles, no camera-clipping holes, and the train stays steady except for eased moves.

## 6d. Follow ask on the end card + running number (Mads 7 Dec 2026, applies to Reels 18-27)
Both are Remotion overlay only: never bake them into the Blender frames, so changing them later costs a Remotion re-render (minutes), not Cycles.
- End card: keep "Læs mere på afgiftsklage.dk" and add ONE quiet line under it, same typeface, smaller, no arrow, no extra motion: "Flere rigtige sager om kontrolafgifter · @afgiftsklage". Nothing spoken; the send line stays as it is. Don't add "hver dag".
- Corner tag with our own running number: "Afgiftsklage · historie 18" (19, 20 ... in later Reels), small, low contrast, in a corner clear of the captions and the badge, from 3.0 s on (never during the opening stake line). Never use "Sag" or "nr.", because they can read as Ankenævnet's own case number.

## 6e. Hand vs phone check (Mads 7 Dec 2026: "Dont make the hand go through the phone")
Any figure holding a phone (shots 1, 3, 5, 8): every frame, test hand, fingers, forearm and head against the phone body with a BVH overlap test (example: `reels/18-plastikkortet/tools/handtest.py` in this repo; the method: build a BVHTree from each evaluated mesh per frame, call bvh_phone.overlap(bvh_part), and flag any frame with overlaps). The phone sits ON the fingers/palm, never inside them. Fix the pose, re-render the affected frames, and run the frame comparison again. For the Reel 18 cut already rendered: run this check in the next PC turn (with the 6d overlays) and re-render only the frames it flags. Also report which hand rig the phone shots use. If it is the old sphere fist, swap in Mads's own hand design, `pipeline3d/longform/hand.py` (`hand.build(prefix, phone_empty, skin_mat, rot=, k=)`, now on this branch), estimate the re-render time for the affected shots, and report that estimate before re-rendering.

## 7. Rules (always)
- Animated only, never AI-generated video or images. No AI label.
- Never post, upload or book anything. Mads approves the full cut first; a cloud thread books it.
- Never type passwords, create accounts or spend money. Don't touch API keys.
- On a failure or unclear state: stop and report, don't improvise around it.
- Facts: line 5 doesn't say who chose plastic (disputed in the case); keep it that way on screen too. Dates on screen, if any: travel 8.12.2025, valid from 20.12.2025.

## 8. Revision 1 after Mads's check (7 Dec 2026)
Mads on cut v2: "the camera moves a bit too much, with unnecessary moves, which can confuse the viewer. How it moved was good, there was just too much, not allowing us to focus on one thing."
**Camera rule (Reel 18 and every later Reel):** keep the style of the moves (eased, motivated, rack focus) but use far fewer.
- Each shot holds on ONE subject. At most one camera move per shot, and only when the story needs it (to reveal, or to follow the subject). Otherwise use a slow, barely visible drift so nothing freezes.
- Use at most one whip in the whole Reel, and only as a planned transition. No swinging round the figure.
- A rack focus counts as that shot's move; don't add a push or pan on top of it.
- Target: mean motion (YDIF) inside Reel 3's band, 3.3-4.6. Cut v2 was 6.8, with shot 2 at 16.1 and shot 4 at 11.4.
For this revision:
1. Rework the cameras, shot by shot, to the rule above. Shots 2 (the whip to the platform) and 4 (the swing round you) first, then check the rest. Keep timing, story, set and lighting.
2. Run 6e (hand vs phone, BVH, every frame). Report which hand rig is used, and swap in hand.py v2.1 (pipeline3d/longform/hand.py, commit 1f01b34 or later) if it's the old fist.
3. Add the 6d overlays: the end-card follow line and the "Afgiftsklage · historie 18" tag.
4. Re-render ONLY the shots whose camera or hands changed. Report the frame count and time estimate first.
5. Run the full checks again: section 6 step 6 list, 6c frame-to-frame pass, motion per shot, and the voice-in-front check. Then deliver reel-18-v3.mp4 next to v2 (never overwrite v2), with a short list of what changed per shot.

## 9. Revision 2 after Mads's check of v3 (8 Dec 2026)
Mads on v3: "Its great, but some transitions that go in the same scene, like from the person to the kontrollør was previously done by moving the camera instead of cutting, which i liked more as it created a smoother transition. Otherwise everything else is fine."
**Camera rule, refined (Reel 18 and every later Reel):** when the next subject is in the SAME place (same carriage, same platform, same desk), don't cut: move the camera from one subject to the other in one eased move (pan, dolly or rack focus), the way v2 went from you to the inspector. That move counts as the shot's one move. Hard cuts or match transitions are only for a change of place or time (platform to carriage, rewind, the slip, the end card). Everything else from section 8 stays: one subject at a time, no extra moves, no swings round the figure, at most one whip.
For this revision:
1. List every cut in v3 where both sides are in the same place (at least you to the inspector in the carriage, 3 to 4, and 4 to 5 if it is a cut). For each, replace the cut with one eased camera move that hands over from the first subject to the next, modelled on v2's move but calmer. Keep the voice timing, and keep each subject held long enough to read.
2. Leave every other shot exactly as in v3. Re-render ONLY the frames that change (+ handles). Report the cut list, frame count and time estimate before rendering, then continue.
3. Same checks as section 8 step 5: section 6 step 6 list, 6c frame-to-frame, motion per shot (overall mean must stay inside 3.3-4.6), voice in front, Whisper speech check, BVH device-vs-body check.
4. Deliver reel-18-v4.mp4 next to v2/v3 (never overwrite), with a contact sheet, framecheck_v4\ and a short CHANGES list naming each cut that became a camera move.
