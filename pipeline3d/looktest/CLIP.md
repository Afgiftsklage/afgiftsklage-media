# PC job: 3-second moving clip of the new 3D look (brief, 6 Dec 2026)

Self-contained: the PC session can't read project memory, so every rule it needs is here.
Start it only when the PC render-queue thread hands over the turn. One PC job at a time. **Never interrupt or delay a
Reel render (Reel 18 first).** This is a filler job: it runs while a Reel waits for Mads's check.

## 1. What and why
- Mads saw stills of a look test on 6 Dec 2026 (our bus-stop shot rebuilt with real materials, real lights, Cycles, and
  free CC0 assets from Poly Haven) and said **yes** to a 3-second moving version, rendered on the PC.
- The clip: night bus stop, wet street. The yellow bus pulls in towards the camera, brakes (the body dips and rocks back),
  the front doors fold open; the white "du" figure with the yellow scarf turns slightly towards the door and does a small
  ready-bob; the camera pushes in slowly with a little sideways drift. 90 frames, 30 fps, 1080x1920, camera B.
- It is a test, not a Reel: no voice, no captions, no music, never posted or uploaded anywhere.

## 2. Files
- Branch `claude/project-thread-dhesn1` of afgiftsklage/afgiftsklage-media, folder `pipeline3d/looktest/`:
  `after.py` (scene + animation + render), `shots_common.py` (cameras), `fetch_assets.py` (Poly Haven download),
  `framediff.py` (frame-to-frame check), `ASSETS.md` (licences), `textures/` (sign, BUS plate, timetable and phone
  screen images, pre-drawn so Blender needs no Pillow).
- Our kit models come from the same checkout: `pipeline3d/assets/public/kit/*.glb` (found automatically).
- Use a **separate worktree** so the main checkout (with local-only Reel sources) stays untouched:
  ```powershell
  cd C:\Users\madso\afgiftsklage-media
  git fetch origin claude/project-thread-dhesn1
  git worktree add C:\Users\madso\afgiftsklage-media-look FETCH_HEAD
  ```
  If that worktree already exists (an earlier attempt), update it instead and keep `looktest-assets`:
  ```powershell
  cd C:\Users\madso\afgiftsklage-media-look
  git fetch origin claude/project-thread-dhesn1
  git checkout --detach FETCH_HEAD
  git log --oneline -1    # must show 2eb563f or newer
  ```
- Blender: the same Blender 5.x the Reel builds use (`blender.exe`). Its bundled Python runs the helper scripts
  (`<blender>\5.x\python\bin\python.exe`). Windows has no bash: run the steps below directly in PowerShell.

## 3. Steps
0. **Paths used below:**
   ```powershell
   $PY = (Get-ChildItem "C:\Program Files\Blender Foundation" -Recurse -Filter python.exe | Where-Object FullName -like "*\python\bin\*" | Select-Object -First 1).FullName
   $V  = "C:\Users\madso\OneDrive\Afgiftsklage\Video\look-test-clip"
   ```
   If Blender lives elsewhere, use the same blender.exe as the Reel builds and its python\bin\python.exe.
1. **Assets (CC0, no account, ~90 MB):**
   ```powershell
   $A = "C:\Users\madso\afgiftsklage-media-look\looktest-assets"; mkdir $A; cd $A
   & $PY -I C:\Users\madso\afgiftsklage-media-look\pipeline3d\looktest\fetch_assets.py hdri hansaplatz
   & $PY -I C:\Users\madso\afgiftsklage-media-look\pipeline3d\looktest\fetch_assets.py tex asphalt_04 granite_tile concrete_pavement knitted_fleece
   ```
   (`$PY` = Blender's bundled python.exe.) Expect `hansaplatz_4k.hdr` plus four folders with diff/nor/rough jpgs.
2. **Progress file for Mads's queue bar:** set it before rendering, the script then writes
   `current.json` after every frame (job "Look test clip (new 3D look)", frames_done/90, ETA):
   ```powershell
   $env:RENDER_STATUS_FILE = "C:\Users\madso\OneDrive\Afgiftsklage\Video\render-status\current.json"
   ```
3. **One test frame first** (frame 60, final settings), note the seconds per frame:
   ```powershell
   $OUT = "$V\frames"
   $S = "C:\Users\madso\afgiftsklage-media-look\pipeline3d\looktest\after.py"
   blender.exe -b --python-exit-code 1 --python $S -- B 100 256 $OUT $A anim=1 gpu=1 first=60 last=60
   ```
   The log must say `GPU OPTIX` (or CUDA). If it says `WARNING: no GPU found`, stop and report. Look at
   `frames\00060.png`: bus at the stop with the front doors partly open, signs read "7A Centrum" and "BUS" (not
   mirrored), wet street reflections, no black or missing parts. If anything is wrong, stop and report.
4. **All frames** (resumable: frames already on disk are skipped, so a restart just continues):
   ```powershell
   blender.exe -b --python-exit-code 1 --python $S -- B 100 256 $OUT $A anim=1 gpu=1
   ```
   Report the estimate before starting if it is over ~2 hours (90 x seconds per frame).
5. **Encode** to `$V\look-test-clip-B.mp4` (never overwrite: add -v2 etc. if it exists):
   ```powershell
   ffmpeg -framerate 30 -i "$OUT\%05d.png" -c:v libx264 -pix_fmt yuv420p -crf 14 -preset slow "$V\look-test-clip-B.mp4"
   ```
   Also save `look-test-clip-B-loop.mp4`: the same clip played forward and then back (ffmpeg `reverse` + `concat`), 6 s,
   so Mads can watch it loop on the phone.
6. **Frame-to-frame comparison (required before calling it checked):**
   ```powershell
   & $PY -I C:\Users\madso\afgiftsklage-media-look\pipeline3d\looktest\framediff.py $OUT "$V\framecheck" --aspect 9:16
   ```
   It flags BROKEN (one frame unlike both neighbours), JUMP, FREEZE and BLACK frames and writes strips. Look at every
   strip. Expected, not errors: big changes while the bus crosses the frame (0.4-1.4 s) and when it hides the street
   lamp behind the lilac figure. Real errors: anything popping in or out for one frame, the bus jittering, a door
   not reaching its open pose, noise flicker. For a real error: fix the cause if it is clear (e.g. noise flicker ->
   delete those frames and re-render them with 512 samples via `first=`/`last=`), re-run the check, repeat until clean.
7. **Report** to the queue thread: mp4 paths, seconds per frame, total render time, the frame-check result
   (frames compared, flagged, causes, fixes) and two stills (frames 20 and 80) copied to `$V`.
   Write a last `current.json` with stage "Done". Then stop. Don't start anything else.

## 4. Rules (always)
- Animated only, never AI-generated video or images. No AI label.
- Never post, upload, book or share anything. Never type passwords, create accounts or spend money. Don't touch API keys.
- Don't commit to main or push; this job changes no code. If a code fix is needed, describe it in the report instead.
- On a failure or unclear state: stop and report, don't improvise around it.
- Licences: every downloaded asset is Poly Haven CC0 (see ASSETS.md). No real logos, liveries or uniforms: the bus is
  our plain yellow kit bus; the HDRI backdrop is a generic apartment street.
