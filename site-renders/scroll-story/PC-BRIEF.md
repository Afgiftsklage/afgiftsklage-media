# Front-page 3D scroll story: build and render on the PC (brief, 5 Dec 2026)

This brief is self-contained: the PC session can't read project memory, so every rule it needs is here.
It is a **website filler job** (Mads, 5 Dec 2026: "it could drastically improve the look of the website"). Start it only
when the PC render-queue thread hands over the turn, which happens while a Reel waits for Mads's check. Do the slip hero
first if it isn't done (`site-renders/slip-hero/PC-BRIEF.md`, one frame). One PC job at a time.

**It will be paused** whenever a Reel's turn comes back. Everything below is built so you can stop at any moment and
pick up again later in a new session: read `STATUS.md` in the work folder first, every time (section 6).

## 1. What it is
One short story on the afgiftsklage.dk front page, scrubbed by scroll: as the reader scrolls, the picture moves through
seven beats. The site shows pre-rendered frames on a canvas; captions are HTML on top (not in the frames). Two framings
of the same move: desktop (landscape) and phone (portrait). Nothing is deployed from the PC; a cloud thread wires the
frames into the site and Mads deploys.

Afgiftsklage helps people in Denmark complain about a kontrolafgift (a fine for riding without a valid ticket). Brand
rule: honest, never promise a win. The story shows the situation and that we help with the letter, nothing more.

## 2. The seven beats (one continuous camera move; u = 0..1 over the whole story, each beat 1/7 of it)
| # | u range | Beat | Camera | Hero object | Caption (HTML, NOT rendered) |
|---|---|---|---|---|---|
| 1 | 0.00-0.14 | A figure with a phone at a bus stop, the check-in app open | slow push-in over the shoulder, phone facing the viewer | phone | "Du står ved stoppestedet." |
| 2 | 0.14-0.29 | The bus arrives and its doors fold open | pull back, the doors fill the frame | bus doors (plain yellow bus) | "Døren går op." |
| 3 | 0.29-0.43 | Thumb taps the check-in button; the screen shows a spinner while the figure steps on | close on the screen, the step happens behind it in soft focus | phone screen | "Check-in skal være gennemført, før du stiger på." |
| 4 | 0.43-0.57 | An inspector comes down the aisle | low angle down the aisle, inspector in focus | inspector (generic cap + scanner, no real uniform) | "Kontrol." |
| 5 | 0.57-0.71 | The yellow slip, close up (**match cut** from the scanner: the scanner's shape/light becomes the slip) | macro, the slip turns into the light | the slip (`slip_tex.png`, same as the website hero) | "Kontrolafgift: 750 kr." |
| 6 | 0.71-0.86 | A letter is folded into an envelope | top-down on a table, paper and light | letter + envelope | "Du klager. Vi hjælper med brevet." |
| 7 | 0.86-1.00 | A reply lands on the table | same top-down, an envelope drops in and settles | reply envelope, UNOPENED | "Nogle sager vindes, mange gør ikke. Vi siger det ærligt." |

Transitions between beats are part of the move (the camera travels, or one object becomes the next), never a hard cut,
because the reader can stop on any frame. Every frame must be a good still on its own: no motion blur (the renderer turns
it off), no half-faded objects hanging in empty space, no camera inside geometry.

Honesty and brand rules for the pictures: never show a won case, money coming back, a refund or a percentage. Beat 7 stays
an unopened envelope. No real company names, liveries, logos, uniforms or station names. No words in the frames: the phone
UI is shapes only (a button, a spinner, a green tick at most), the letter shows lines, not text. The slip is the one
exception: it carries its own printed fields from `slip_tex.png` (generic, marked EKSEMPEL, no company).

## 3. Look
- Site palette only: night navy #0e1a28, concrete #eceff2, white paper, ink #142030, yellow #f6c419 for the slip and the bus.
  The frames sit on a navy page, so keep the darkest tones near #0e1a28 rather than pure black.
- Soft daylight from the top right (the same direction as the light on the website), a big soft key, a cool sky fill, a rim
  light on the hero object. One hero object per beat, lit like a product photo.
- Real materials in Cycles: brushed metal poles, matte plastic phone case, glass on the phone screen, slightly glossy paper on
  the slip, fabric seats, paper with fibre on the letter. Shallow depth of field on close-ups, deeper on wide frames.
- Figures: the game-piece figures of our Reels ("pawns": body + round head, no arms). "You" = white with a yellow scarf
  (kit `M['you']` + `scarf=True`). The inspector = `dress_inspector()` (generic cap, no real uniform), with a hand-held scanner.
  The phone floats at hand height next to the figure, as in our Reels.
- The finish target: product-shot hero objects, real materials, one palette, every transition carried by light or shape.

## 4. Files
Branch `claude/project-thread-u9buh8` of afgiftsklage/afgiftsklage-media (same worktree as the slip hero):
- `site-renders/scroll-story/storyrun.py`: the renderer. **Tested.** It handles sizes, samples, GPU, the frame loop,
  skipping finished frames, the STOP file, PNG + WebP output and progress.json. Don't rewrite it; write `story.py` for it.
- `site-renders/slip-hero/slip_tex.png` + `slip_scene.py`: the slip texture and the slip's paper material and curl. Reuse them
  for beat 5 so the story's slip and the website's hero slip are the same object.
- `pipeline3d/blender/kit.py`: our Blender kit from Reels 1-15: `make_materials()` (materials in `M`), `build_bus()` +
  `pose_bus()` (plain yellow bus, folding doors with `door=0..1`), `build_pawn()` + `pose_pawn()`, `dress_inspector()`,
  `pose_phone()`, easing helpers (`eo`, `eio`, `eb`, `rm`, `lerp`), `srgb()`. Its street and materials are tuned for a NIGHT
  look in EEVEE with emission; for this daylight Cycles story turn the emission down/off, don't use `build_street()`'s night
  set (build a simple daytime stop: pavement, kerb, shelter, pole), and don't call `build_base()` (it sets EEVEE).
- Your new file: `site-renders/scroll-story/story.py` with `build()` and `pose(S, u, size)` as described at the top of
  storyrun.py. Cameras must be named `cam_d` (desktop, 16:10) and `cam_m` (phone, 9:13); the phone camera follows the same
  move but frames it for portrait (closer, subject centred, nothing important within 8% of the left/right edge).
- Careful: `kit.py` reads every `key=value` after `--` on the command line as a number when it is imported, so with kit.py
  imported, `samples=256` is fine but `work=...` crashes it. Set the work folder with `$env:SITE_RENDER_WORK` (below) instead.

Folders on the PC:
- Worktree: `C:\Users\madso\afgiftsklage-media-site` (made in the slip-hero brief, step 1; make it the same way if missing).
- Work folder (frames, big, NOT in OneDrive): `C:\Users\madso\site-renders-work\scroll-story` (set `$env:SITE_RENDER_WORK` to it).
- Deliverables (small, synced to the Mac): `C:\Users\madso\OneDrive\Afgiftsklage\Video\site-renders\scroll-story\`.
- Blender 5.3: `"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"` (not on PATH). ffmpeg: the portable one
  installed 30 Nov (find it with `Get-Command ffmpeg` or search `C:\Users\madso` for ffmpeg.exe).

Every command below runs from the scroll-story folder:
```powershell
cd C:\Users\madso\afgiftsklage-media-site\site-renders\scroll-story
$env:SITE_RENDER_WORK = "C:\Users\madso\site-renders-work\scroll-story"
$env:RENDER_STATUS_FILE = "C:\Users\madso\OneDrive\Afgiftsklage\Video\render-status\current.json"
$blender = "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
```

## 5. Steps and gates
1. **Build** `story.py`: the set, the objects, both cameras and `pose()`. Start with beat 5 (the slip, the hero) and beat 1,
   then the rest. Check with stills at the middle of each beat, both sizes:
   `& $blender -b -P story.py -- stills d gpu` and `& $blender -b -P story.py -- stills m gpu`
   (files in `<work>\stills\`). Also stills at the beat borders (u = 0.143, 0.286, 0.429, 0.571, 0.714, 0.857) to check the
   transitions hold up as stills. Self-check against sections 2-3 and fix until they pass. Commit `story.py` locally after
   each beat that works (section 6).
2. **Preview** (the motion check), both sizes:
   `& $blender -b -P story.py -- preview d gpu` then `& $blender -b -P story.py -- preview m gpu`
   Then make the 12 fps preview videos (168 frames = 14 s desktop, 120 frames = 10 s phone):
   ```powershell
   $dl = "C:\Users\madso\OneDrive\Afgiftsklage\Video\site-renders\scroll-story"; New-Item -ItemType Directory -Force $dl | Out-Null
   ffmpeg -y -framerate 12 -i "$env:SITE_RENDER_WORK\preview-d\%04d.png" -c:v libx264 -pix_fmt yuv420p -crf 20 "$dl\preview-d.mp4"
   ffmpeg -y -framerate 12 -i "$env:SITE_RENDER_WORK\preview-m\%04d.png" -c:v libx264 -pix_fmt yuv420p -crf 20 "$dl\preview-m.mp4"
   ```
   Copy the beat stills (both sizes) to `$dl\stills\`. Watch the previews yourself (in motion, not only stills): the move is
   continuous, each beat reads, no jumps between consecutive frames except where an object deliberately becomes the next.
   **GATE: report and STOP here.** The render-queue thread brings the previews to the website thread, which checks them
   (and shows Mads). Finals start only after that thread's go, which comes back through the render-queue thread.
3. **Finals** (after the go), both sizes:
   `& $blender -b -P story.py -- final d gpu` then `& $blender -b -P story.py -- final m gpu`
   Default 128 samples with denoising. Render beat 5 stills at 128 first (`stills d gpu 0.64`); if the slip close-up shows
   noise, add `samples=256` to both final commands. The first frames' `progress.json` gives seconds per frame: if the
   estimate for a size is over 6 hours, report it before carrying on.
4. **Deliver**: zip the WebP masters (q92, the cloud re-encodes them for the site's size budget) and the reduced-motion stills:
   ```powershell
   Compress-Archive -Force "$env:SITE_RENDER_WORK\final-d\*.webp" "$dl\final-d-webp.zip"
   Compress-Archive -Force "$env:SITE_RENDER_WORK\final-m\*.webp" "$dl\final-m-webp.zip"
   Copy-Item "$env:SITE_RENDER_WORK\final-d\0108.png" "$dl\still-d.png"; Copy-Item "$env:SITE_RENDER_WORK\final-m\0077.png" "$dl\still-m.png"
   ```
   (0108 and 0077 are the slip in beat 5; pick a neighbouring frame if another reads better and say which.)
5. **Checks** before reporting: 168 PNG + 168 WebP in final-d, 120 + 120 in final-m; every frame the right size
   (1600x1000, 900x1300); no black, blank or pink (missing texture) frames (look for file-size outliers, then look at those
   frames); no words anywhere except on the slip; no logos; beat 7's envelope unopened; the slip's text sharp in beat 5.
6. **Report** to the render-queue thread: deliverable paths, frame counts, seconds per frame, samples used, the check results.
   Then stop. The PNG masters stay in the work folder (don't delete them).

## 6. Pausing and resuming
- Keep `<work>\STATUS.md` up to date after every step: which step you're on, what's done (beats built, frames rendered),
  decisions made (lights, materials, framing), and the exact next command. A new session reads it first.
- Commit `story.py` in the worktree after each working change (`git add site-renders/scroll-story/story.py` then
  `git -c user.name=Claude -c user.email=noreply@anthropic.com commit -m "..."`), never with Mads's name. Also copy it to
  `C:\Users\madso\OneDrive\Afgiftsklage\Backup\site-scroll-story-src\` (the PC can't push to GitHub).
- To pause a render cleanly: create an empty file `STOP` in the work folder (`New-Item "$env:SITE_RENDER_WORK\STOP"`); the run
  stops after the current frame. To go on: delete `STOP` and run the same command; finished frames are skipped. Killing
  Blender also works: the frame it was on is rendered again next time.
- If `story.py` changes after finals have started, the finished frames no longer match: delete that final folder's frames
  and start the size again (say so in STATUS.md). Preview frames: same.

## Progress bar for Mads (status file)
Mads has a progress bar for the PC queue that reads `C:\Users\madso\OneDrive\Afgiftsklage\Video\render-status\current.json`
(UTF-8): `{"job", "stage", "frames_done", "frames_total", "started", "updated", "eta", "note"}`, times in ISO with offset.
While Blender renders (stills, preview, final), `storyrun.py` writes it itself every ~2 minutes from `progress.json`, as job
"Website scroll story" with stage "Building scene" (stills), "Preview 12 fps", "Final frames", then "Waiting for review" after
both previews and "Done" after both finals, with frames for the current size, an ETA, and a note like "phone, 9 s per frame".
Between renders (while you build or fix `story.py`), and when you stop or fail, write it by hand so the bar never goes stale:
```powershell
function Set-Status($stage, $done, $total, $note) {
  $now = Get-Date -Format "yyyy-MM-ddTHH:mm:sszzz"
  if (-not $script:started) { $script:started = $now }
  $j = [ordered]@{ job="Website scroll story"; stage=$stage; frames_done=$done; frames_total=$total; started=$script:started; updated=$now; eta=$null; note=$note }
  New-Item -ItemType Directory -Force (Split-Path $env:RENDER_STATUS_FILE) | Out-Null
  [IO.File]::WriteAllText($env:RENDER_STATUS_FILE, ($j | ConvertTo-Json), (New-Object Text.UTF8Encoding $false))
}
Set-Status "Building scene" 3 7 "beats 1, 5 and 2 built"      # beats built of 7, while building
Set-Status "Paused" 0 0 "a Reel's turn; resume from STATUS.md" # when you stop for a Reel
Set-Status "Failed" 0 0 "one short line on what broke"
```
Update it at least every ~2 minutes of work, or after each beat while building.

## 7. Rules (always)
- Animated 3D only, never AI-generated images or video. No AI label.
- Never deploy, upload, post or publish anything. Never type passwords, create accounts or spend money. Don't touch API keys.
- Our own generic slip, bus and uniforms only: no real company's design, name or logo.
- Quality over speed: render time is not a constraint (Mads). But a Reel's turn always comes first: stop when told.
- On a failure or unclear state: stop and report, don't improvise around it.
