# Website slip hero: final render on the PC (brief, 5 Dec 2026)

This brief is self-contained: the PC session can't read project memory, so every rule it needs is here.
Start it only when the PC render-queue thread hands over the turn (a website filler job, approved by Mads 5 Dec 2026).
It goes FIRST in the website filler slot (one frame), before the scroll story (`site-renders/scroll-story/PC-BRIEF.md`).
One PC job at a time. If a Reel's turn comes back, this job can simply be stopped and run again later.

## What it is
The hero image of the new front-page concept ("koncept 40") on afgiftsklage.dk: our own generic yellow kontrolafgift
slip, lit like a product photo, on a transparent background. The cloud made a 64-sample preview; this is the clean final:
Cycles on the RTX 3060 Ti, 512 samples, at twice the preview size (2800 x 3600) so the website can scale it down.
Nothing is deployed from the PC; a cloud thread turns the PNG into the site's WebP files and Mads deploys.

## Files (branch `claude/project-thread-u9buh8` of afgiftsklage/afgiftsklage-media, folder `site-renders/slip-hero/`)
- `slip_scene.py`: builds the slip, camera and lights and renders one PNG. Unchanged look from the approved preview; only adds the GPU switch and a log file.
- `slip_tex.png`: the printed face of the slip (already made; do NOT run slip_texture.py on the PC, it needs Linux fonts).
- `slip_texture.py`: how the texture was made (reference only).

## Steps (PowerShell)
1. Get the branch into a separate worktree (the main checkout `C:\Users\madso\afgiftsklage-media` holds local-only Reel sources: don't switch its branch):
   ```powershell
   cd C:\Users\madso\afgiftsklage-media
   git fetch origin claude/project-thread-u9buh8
   if (Test-Path ..\afgiftsklage-media-site) { cd ..\afgiftsklage-media-site; git merge --ff-only FETCH_HEAD }
   else { git worktree add ..\afgiftsklage-media-site FETCH_HEAD -b pc/site-renders; cd ..\afgiftsklage-media-site }
   ```
   (The scroll story uses the same worktree.)
2. Render (about 2-6 minutes on the GPU):
   ```powershell
   $env:RENDER_STATUS_FILE = "C:\Users\madso\OneDrive\Afgiftsklage\Video\render-status\current.json"
   $out = "C:\Users\madso\OneDrive\Afgiftsklage\Video\site-renders\slip-hero"
   New-Item -ItemType Directory -Force $out | Out-Null
   cd C:\Users\madso\afgiftsklage-media-site\site-renders\slip-hero
   & "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b -P slip_scene.py -- "$out\slip-hero-512.png" 512 2800 3600 gpu
   ```
   If the file already exists, a previous run finished: don't render again, go to the checks.
3. Checks, before reporting:
   - `slip-hero-512.png.log.json` exists next to the PNG and says `"device": "OPTIX: ..."` or `"CUDA: ..."` (not CPU), `"samples": 512`, `"size": [2800, 3600]`.
     If it says CPU, the GPU wasn't found: stop and report, don't leave a CPU render running for hours.
   - Open the PNG and look at it: the whole slip in frame with transparent space around it, no part cut off at the edge;
     the perforated top edge has holes (transparent half circles); the text on the slip is sharp and readable; no noise
     or fireflies on the yellow paper or in the shadows of the curl; no black or missing texture (pink = texture not found:
     `slip_tex.png` must sit next to the script).
   - The slip says KONTROLAFGIFT, 750,00 kr. and "EKSEMPEL, ikke en rigtig afgift" at the bottom, and no company name or logo.
4. Report to the render-queue thread: the PNG path, the log (device, seconds), and the check results. Then stop.
   The render-queue thread copies the PNG to the cloud (`/mnt/project-files/site/renders/slip-hero/`) for the website thread.

## Progress bar for Mads (status file)
Mads has a progress bar for the PC queue that reads `C:\Users\madso\OneDrive\Afgiftsklage\Video\render-status\current.json`
(UTF-8): `{"job", "stage", "frames_done", "frames_total", "started", "updated", "eta", "note"}`, times in ISO with offset.
With `$env:RENDER_STATUS_FILE` set (step 2), `slip_scene.py` writes it itself: job "Website slip hero", stage "Final frames" when the
render starts and "Done" when the PNG is written (frames 0/1, then 1/1). Nothing else to do. If the render fails, write it
once by hand with stage "Failed" and a one-line note (see the scroll-story brief for a PowerShell snippet).

## Rules (always)
- Never deploy, upload, post or publish anything. Never type passwords, create accounts or spend money. Don't touch API keys.
- Our own generic slip only: no real company's slip design, name or logo.
- On a failure or unclear state: stop and report, don't improvise around it.
- Don't commit anything for this job (nothing in the worktree changes).
