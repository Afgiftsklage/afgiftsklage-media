# Reel 28 "Ét bip for lidt": PC brief (Blender Cycles on "madsifr")

Self-contained: the PC can't read the project's memory, so every rule it needs is in this file. The PC makes ONLY the picture
track (`plate.mp4`) and its checks. Text, sound, music, the TikTok version and the speech check are made in the cloud by the
thread "Make Reel Out, then in again".

## 1. What this is and what's decided
- Case 26-0362 (Ankenævnet for Bus, Tog og Metro, 16 Dec 2026): Odense Letbane, FynBus, 1.000 kr., the fine was upheld by 3 votes to 2. He
  checked out instead of in when he changed trams at Albani Torv. Animated, no company logo, uniform or copied paint pattern anywhere.
- Mads approved the script (29 Dec), the order (30 Dec), and the look of the stop, the reader and the tram (30 Dec: "yes much better").
  The stills Mads approved: `/mnt/project-files/social/ud-og-ind-igen-2027-01/stills-v2/` (the queue thread can send them).
- Not decided: booking or posting. Queue place: behind the videos that were already waiting; the PC queue thread decides the turn.

## 2. Files
Branch `claude/project-thread-cd9iuw` of `Afgiftsklage/afgiftsklage-media`. Render the commit named in the hand-over message.
- `reels/28-et-bip/blender/shots.py`: the 10 shots. `plan.py`: clock, places and cameras. `albani.py`: the stop. `fill.py`: skin under the
  short sleeves. `grips.json`, `arms.json`: the kept hand grips and arm poses (a log line `ARM kept` means arms.json was not found: stop). `tex/`: every sign and screen as a finished PNG (nothing is drawn on the PC, no PIL needed).
- `pipeline3d/blender/tram.py` (in the same commit): the tram. Nothing to download: all models are built by code or lie in `afk-assets`.
- Assets: `C:\Users\madso\afk-assets` with `humans\humans.blend` (id a9115529). The worktree must sit directly in `C:\Users\madso\`, or set
  `AFK_ASSETS=C:\Users\madso\afk-assets`. Something missing there: stop and report, don't improvise.

## 3. Shots (30 fps, 1080x1920, 33.2 s = 996 frames)
| id | frames | picture | what the camera move means |
|---|---|---|---|
| hook | 0-74 | the yellow reader very close, his card in front of it; the screen turns from "Hold kortet til læseren" to "På gensyn" at 0.45 s | slow push: this screen costs 1.000 kr. |
| board | 75-161 | the stop from behind in the sun: he beeps and walks to the open tram door. The sign on the far platform says Vesterbro here (where he first got on), Albani Torv in every other shot | push along: we go with him |
| change | 162-221 | from above: he crosses the tracks between two trams | slow truck: one small person, two lines |
| tap | 222-299 | the other platform, over his shoulder: one beep, "På gensyn" at 9.12 s | push: this matters |
| oldnew | 300-452 | dark set: the old blue stand says OK, then the same hand at the yellow reader: "På gensyn" at 13.85 s | one sideways move from old to new: same gesture, other meaning |
| insp | 453-527 | inside the tram: the inspector's terminal turns red at 15.75 s | nearly still, so the screen can be read |
| price | 528-614 | a small model of the line from above: two trams arrive together, 17,25 kr. on both | slow truck: compare the two |
| vote | 615-761 | dark table with the decision and five rings: two turn green (22.55 s), three red (24.20 s) | slow push on the count |
| tip | 762-854 | the first stop from the side: "På gensyn" at 26.90 s, "God fortsat rejse" at 27.95 s | push: this is what to do |
| send | 855-995 | the reader, then the camera pulls out to the wide stop while the tram leaves | pull out: the end, room for the end card |

Every change of shot is a new place or time, so all of them are plain cuts.

## 4. Steps and gates
Use the PC's Blender as `blender -b --python shots.py -- <mode> ...` from `reels\28-et-bip\blender`. Start long steps detached with a hidden
window and AboveNormal priority. Any non-zero exit code: stop and report. Never close Mads's apps or games unless Mads's newest word allows it.
1. **Checkout.** `cd C:\Users\madso\afgiftsklage-media`, `git fetch origin claude/project-thread-cd9iuw`,
   `git worktree add C:\Users\madso\afgiftsklage-media-r28 <commit>`. Never switch the branch of the main checkout.
2. **Settings** for every step below: SEQMB_PNGCOMP=0 SPEED_LIGHTTREE=0 SPEED_DENOISE_GPU=1 SEQMB_SUB=2 and
   `LKIT_EXPECT` = the line in READY.json / the hand-over message, with `device=OPTIX`. Don't set R28_FILL, R28_CAM, R28_HC, AFK_ALIVE, LKIT_SUBS or
   LKIT_STEADY. Every log must print `SUBS on: rays, joints and moving objects count for the motion blur` and no `STEADY` line (there is no steady.json any more).
3. **Smoke stills** at final settings, one shot per process:
   `-- still 100 256 hook@1.0`, `board@3.4`, `change@6.4`, `tap@9.6`, `oldnew@14.4`, `insp@17.0`, `price@18.7`, `vote@24.8`, `tip@27.2`, `send@32.5`.
   `log_still.json` must show `look.device` OPTIX, `use_light_tree: False`, no `look.missing`, no `EXC`. Report seconds per still and the estimate for
   996 frames, and send the stills to the owner thread. **Look gate:** wait for its answer before step 6. Two things to compare with
   stills-v2, because the cloud lacks the Megascans ground: the pavement must still be light and dry, and the red rows of knobs in it must show.
4. **Dry-run checks:** `-- check 10 1 all` must end with `CHECK 0 distinct errors` and `LIMITS 0 frames over; HANDCHECK 0 frames with hits;
   FILLCHECK 0`. `-- clip 10 1 all`: 0, or only what READY.json lists under `accept`.
5. **Sentinel** (the first, middle and last frame of a shot through the real render path), one id per process, in its own folder:
   `$env:LKIT_OUTDIR='out_sentinel'`, `-- sentinel 100 256 hook`, then the nine others, then `Remove-Item Env:LKIT_OUTDIR`. Look at all 30,
   above all the first frame after every cut (0, 75, 162, 222, 300, 453, 528, 615, 762, 855): its own scene, not black, not the scene before.
   Look for: a person's eyes lit, skin without dark gaps at the blue T-shirt's sleeves and collar, no hand through the reader or the terminal, every
   screen readable, the tram's dark front without holes. Anything odd: stop and report.
6. **Final render**, one id per process and never `all`: `-- seqmb 100 256 hook`, then `board`, `change`, `tap`, `oldnew`, `insp`, `price`, `vote`, `tip`,
   `send`. Frames land in `out\<id>\<frame>.jpg`; frames that exist are skipped, so a stopped run resumes with the same line. Progress:
   `progress.json`, and `Video\render-status\current.json` every 2 minutes. Pauses at shot boundaries.
   Proof of the blur steps (`SEQMB_PLAN=1`, renders nothing, `log_seqmb.json`): hook:0 = 13, tap:253 = 11, oldnew:396 = 19, tip:788 = 11, send:995 = 23, vote:615 = 2, nothing
   above 3 in insp; 4,380 sub-renders in all (hook 213, board 252, change 165, tap 276, oldnew 971, insp 155, price 356, vote 294, tip 312, send 1,386). A 1 or 2
   at hook:0 means the blur steps are not counted: stop.
7. **Plate:** `python make_plate.py` (set `FFMPEG` / `FFPROBE` to `C:\Users\madso\tools\ffmpeg\bin\...`). It must print `plate frames 996 expected 996`.
   Copy `remotion\public\plate.mp4` to `OneDrive\Afgiftsklage\Video\reel-28-pro\plate-v1.mp4`. Never overwrite an earlier version.
8. **Checks on the plate:** framediff and YDIF per shot with the strips looked at, lightdrop.py and lightstep.py (light that jumps or drops), and
   30 frames at full size. Then tell the owner thread; it fetches the plate into `/mnt/project-files/social/ud-og-ind-igen-2027-01/work/` and does
   the text, the sound and the speech check before Mads sees anything.

## 5. PC rules
No installs, no sign-ins, no uploads, no changes to Defender, power or security settings. Never delete: rename. One job at a time. Stopping a running
render needs Mads's own word. Frames stay outside OneDrive.
