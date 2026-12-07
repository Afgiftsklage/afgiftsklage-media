# Website hero sequence for site 43: PC brief (7 Dec 2026)

This brief is self-contained. The PC session can't read project memory, so every rule it needs is written here.
It is a **website filler job**. Start it only when the PC render-queue thread hands over the turn. Never on a Saturday
or Sunday, unless Mads says so. One PC job at a time. If a Reel's turn comes back, stop the job (section 5) and pick it
up later. The script skips finished frames, so a restart is safe.

## 1. What it is
afgiftsklage.dk helps people in Denmark complain about a kontrolafgift (a fine for riding without a valid ticket).
Its front page is a dark navy stage drawn live in three.js while the visitor scrolls: a yellow example slip on a concrete
platform under one spot light, then the camera cranes up to 216 game-piece figures (5 of them yellow and lit) that stand
for 216 real decisions.

Mads asked for the same quality as the new video look (Cycles, real materials, a real city as light). This job renders
the whole scroll story in Blender Cycles, frame by frame, from the page's own recorded camera, slip, figure and light
state, so the frames line up exactly with the text the page draws on top. The site then plays these frames while the
visitor scrolls (the live 3D stays as the fallback).

- **desk:** 180 frames, 1920 x 1080 (`desk-000.jpg` .. `desk-179.jpg`)
- **phone:** 180 frames, 780 x 1688 (`phone-000.jpg` .. `phone-179.jpg`)

The frames carry no words (the page puts its own text over them). The slip's printed face is the example slip from the
site ("EKSEMPEL, ikke en rigtig afgift"). The cloud already rendered test frames at 16 samples; the PC makes the finals.
Nothing is deployed from the PC.

Expected time on the RTX 3060 Ti at 256 samples: about 20-30 s per desk frame, 15-20 s per phone frame, so roughly
**2-2.5 hours in total**. The smoke test (step 4) gives the real number; report it in the first status.

## 2. Files
Branch `claude/project-thread-x65p40` of afgiftsklage/afgiftsklage-media:
- `site-renders/seq43/render_seq.py`: the renderer (Blender 5.3, bpy only, never imports PIL).
- `site-renders/seq43/data/`: the recorded page states (`states-desk.json`, `states-phone.json`, `static.json`), the
  slip textures (`slip-*.png`), the Poly Haven CC0 HDRI `hansaplatz_1k.hdr`, and a concrete fallback texture.
- `site-renders/seq43/record.js`: the cloud-side recorder. **Don't run it on the PC.**
- It uses the W1 concrete textures the PC rendered on 6 Dec (`OneDrive\Afgiftsklage\Video\site-renders\site41\w1\`).

Don't edit the scripts on the PC. If something looks wrong, report it (section 6). The cloud fixes the script and
pushes a new commit.

## 3. Setup (PowerShell)
1. Update the website worktree (made for the W1/W2 job; the main checkout `C:\Users\madso\afgiftsklage-media` holds
   local-only Reel sources, so don't switch its branch):
   ```powershell
   cd C:\Users\madso\afgiftsklage-media
   git fetch origin claude/project-thread-x65p40
   if (Test-Path ..\afgiftsklage-media-site41) { cd ..\afgiftsklage-media-site41; git merge --ff-only FETCH_HEAD }
   else { git worktree add ..\afgiftsklage-media-site41 FETCH_HEAD -b pc/site41-renders; cd ..\afgiftsklage-media-site41 }
   git log --oneline -1
   ```
   The last line must show the commit named in the hand-over message.
2. Paths, once per PowerShell window:
   ```powershell
   $blender = "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
   $env:RENDER_STATUS_FILE = "C:\Users\madso\OneDrive\Afgiftsklage\Video\render-status\current.json"
   $env:W1_DIR = "C:\Users\madso\OneDrive\Afgiftsklage\Video\site-renders\site41\w1"
   $out = "C:\Users\madso\OneDrive\Afgiftsklage\Video\site-renders\site43\seq"
   $py = "C:\Users\madso\afgiftsklage-media-site41\site-renders\seq43\render_seq.py"
   New-Item -ItemType Directory -Force "$out\desk", "$out\phone", "$out\smoke" | Out-Null
   Test-Path "$env:W1_DIR\concrete_albedo.png"
   ```
   The last line must print `True`. If it prints `False`, stop and report (the W1 textures are missing).
3. Close Wallpaper Engine if it runs (it takes 11-25% of the GPU). Keep the PC awake during the job.

## 4. Smoke test (3 frames, about 2 minutes)
```powershell
& $blender -b --factory-startup --python $py -- desk "$out\smoke" 256 gpu only=0,90,170 2>&1 | Tee-Object "$out\smoke\run.log"
```
Check:
- The log prints `device OPTIX` (or `device CUDA`). If it says `device CPU`, stop and report. Don't leave a CPU run going.
- It ends with `DONE 3 / 3`. `$out\smoke\render-desk.log.json` lists the seconds per frame. Put that number in the
  first status report.
- Look at the three JPEGs:
  - `desk-000.jpg`: a yellow slip lying on grey concrete paving in a soft spot of light, a dark navy band at the top, the
    slip on the right half of the frame.
  - `desk-090.jpg`: the slip seen from straight above, upright, on the right half, printed text readable.
  - `desk-170.jpg`: a grid of dark grey figures seen from above at an angle, 5 of them yellow and glowing, navy above.
  - No pink (missing texture), no black frame, no white blow-out, no visible noise speckles.
- If one frame takes over 2 minutes, something is wrong (CPU fallback?). Stop and report.

## 5. Full run
```powershell
& $blender -b --factory-startup --python $py -- desk "$out\desk" 256 gpu 2>&1 | Tee-Object -Append "$out\desk\run.log"
& $blender -b --factory-startup --python $py -- phone "$out\phone" 256 gpu 2>&1 | Tee-Object -Append "$out\phone\run.log"
```
- Each run writes `current.json` (job "Website hero sequence (desk)" / "(phone)") about every frame, so the queue
  progress bar works.
- **Stop cleanly:** create an empty file named `STOP` in `$out\desk` (or `$out\phone`); the run ends after the current
  frame. Delete the `STOP` file before resuming. Rerunning the same command resumes: finished frames are skipped,
  half-written frames (`*.tmp.jpg`) are redone.
- Each run ends with `DONE 180 / 180` (or the remaining count on a resumed run). `PARTIAL` means it was stopped.

## 6. Checks before reporting
- `$out\desk` has `desk-000.jpg` .. `desk-179.jpg` (1920 x 1080), `$out\phone` has `phone-000.jpg` .. `phone-179.jpg`
  (780 x 1688). 180 each, no `*.tmp.jpg` left.
- `render-desk.log.json` and `render-phone.log.json` show a GPU device.
- Frame-to-frame check: if ffmpeg is on the PC, make a preview of each set and watch it once:
  ```powershell
  ffmpeg -y -framerate 30 -i "$out\desk\desk-%03d.jpg" -c:v libx264 -pix_fmt yuv420p -crf 20 "$out\desk-preview.mp4"
  ffmpeg -y -framerate 30 -i "$out\phone\phone-%03d.jpg" -c:v libx264 -pix_fmt yuv420p -crf 20 "$out\phone-preview.mp4"
  ```
  The motion must be smooth: the camera slides over the slip, the slip rises upright and its rows light up one by one,
  then the camera cranes up to the figures and the 5 yellow ones glow. No flicker between frames, no frame that jumps,
  goes black or changes brightness on its own. Name any frame number that looks off.
- Zip each set for the cloud to pick up (one file each is easier to copy than 180):
  ```powershell
  Compress-Archive -Force "$out\desk\*.jpg" "$out\seq43-desk.zip"
  Compress-Archive -Force "$out\phone\*.jpg" "$out\seq43-phone.zip"
  ```

## 7. Report
Report to the PC queue thread: commit used, device, seconds per frame (desk and phone), total time, the two zip paths
and sizes, preview paths, and anything that looked off (frame numbers). The queue thread stages the two zips and the
previews into `/mnt/project-files/site/renders/site43-seq/` and messages the website thread
("Make the buy button invite clicks"), which builds them into the site 43 preview. Nothing is published or deployed.

## Rules (carried over because the PC can't read memory)
- One PC job at a time; no jobs on Saturday or Sunday unless Mads says so.
- Never import PIL in Blender scripts on the PC; don't install anything into Blender's Python.
- Never overwrite earlier outputs outside `site43\seq\`.
- On a failure or an unclear state: stop and report, don't improvise fixes to the scripts.
- No passwords, keys or personal details in logs or reports.
