# Website renders W1 + W2 for afgiftsklage.dk: PC brief (6 Dec 2026)

This brief is self-contained. The PC session can't read project memory, so every rule it needs is written here.
It is a **website filler job**. Start it only when the PC render-queue thread hands over the turn, which happens while a
Reel waits for Mads's check. Never on a Saturday or Sunday, unless Mads says so. One PC job at a time. If a Reel's turn
comes back, stop the job (section 5) and pick it up later. Both scripts skip finished work, so a restart is safe.

## 1. What it is
afgiftsklage.dk helps people in Denmark complain about a kontrolafgift (a fine for riding without a valid ticket).
Its front page (site 41, live since 6 Dec 2026) is a dark navy stage drawn live in three.js: a yellow example slip lies on
a concrete platform under one spot light from the top left, and 216 game-piece figures stand for 216 real decisions.
Two jobs make that look better and carry it to the other pages:

- **W1, concrete texture (about 2-5 min):** a seamless concrete paving texture set, baked in Cycles. Each texture is
  2 x 2 slabs of 600 mm with joints. It holds colour, roughness and a normal map. It replaces the flat canvas noise on the
  live front page, and the W2 stills use it.
- **W2, page stills (about 10-30 min):** 13 frames on the same stage, using the Reel kit's game-piece figure ("you" =
  white with a yellow scarf), the kit's train, metro car and bus, a phone with a wordless check-in screen, and the yellow
  slip. Frames:
  `dsb`, `metro`, `movia`, `rejsekort`, `om`, `flow`, each in `wide` (2400 x 1000) and `phone` (1170 x 1560),
  plus `share-share` (2400 x 1260). The website puts its own titles over them in HTML, so the frames carry no words.

The cloud already rendered both at low quality to check the shots (16-32 samples, half size). The PC makes the finals.
Nothing is deployed from the PC.

## 2. Files
Branch `claude/project-thread-x65p40` of afgiftsklage/afgiftsklage-media:
- `site-renders/w1-materials/bake_concrete.py`: the W1 bake. Tested in the cloud.
- `site-renders/w2-stills/stills.py`: the W2 renderer. Tested in the cloud. `slip_tex.png` (the slip's printed face, the
  same texture the live site draws) and `phone_screen.png` (shapes only) sit next to it.
- `pipeline3d/assets/public/kit/*.glb`: the kit models (already on main, so they're on this branch too).

Don't edit the scripts on the PC. If something looks wrong, report it (section 6). The cloud fixes the script and pushes
a new commit.

## 3. Steps (PowerShell)
1. Get the branch into its own worktree. The main checkout `C:\Users\madso\afgiftsklage-media` holds local-only Reel
   sources, so don't switch its branch.
   ```powershell
   cd C:\Users\madso\afgiftsklage-media
   git fetch origin claude/project-thread-x65p40
   if (Test-Path ..\afgiftsklage-media-site41) { cd ..\afgiftsklage-media-site41; git merge --ff-only FETCH_HEAD }
   else { git worktree add ..\afgiftsklage-media-site41 FETCH_HEAD -b pc/site41-renders; cd ..\afgiftsklage-media-site41 }
   git log --oneline -1
   ```
2. Set the paths once per PowerShell window:
   ```powershell
   $blender = "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
   $env:RENDER_STATUS_FILE = "C:\Users\madso\OneDrive\Afgiftsklage\Video\render-status\current.json"
   $root = "C:\Users\madso\OneDrive\Afgiftsklage\Video\site-renders\site41"
   $w1 = "$root\w1"; $w2 = "$root\w2"
   New-Item -ItemType Directory -Force $w1, $w2 | Out-Null
   $src = "C:\Users\madso\afgiftsklage-media-site41\site-renders"
   ```
3. **W1** (2048 px, 256 samples, GPU):
   ```powershell
   & $blender -b -P "$src\w1-materials\bake_concrete.py" -- $w1 2048 256 gpu 2>&1 | Tee-Object "$w1\run.log"
   ```
   Check before going on:
   - `$w1\bake.log.json` says `"device": "OPTIX: ..."` or `"CUDA: ..."` (not `CPU`), `"size": 2048`. If it says CPU, the
     GPU wasn't found. Stop and report. Don't leave a CPU run going.
   - `concrete_albedo.png`, `concrete_rough.png` and `concrete_normal.png` exist (2048 x 2048). `concrete_preview.png`
     shows 4 x 4 grey concrete slabs with thin dark joints. There must be no visible seam or step where the texture repeats
     (the joints are meant to be there; nothing else should line up in a grid), and no pink (missing texture) or black areas.
4. **W2** (final size, 256 samples, GPU), using the W1 textures:
   ```powershell
   $env:W1_DIR = $w1
   & $blender -b -P "$src\w2-stills\stills.py" -- $w2 256 gpu 1.0 2>&1 | Tee-Object -Append "$w2\run.log"
   ```
   The script prints `saved ... <seconds> s <device>` per frame and keeps `stills.log.json` up to date. If a single frame
   takes longer than 5 minutes, something is wrong (CPU fallback?). Stop it and report.

## 4. Checks before reporting (look at every frame)
- All 13 PNGs exist in `$w2`: `dsb-wide`, `dsb-phone`, `metro-wide`, `metro-phone`, `movia-wide`, `movia-phone`,
  `rejsekort-wide`, `rejsekort-phone`, `om-wide`, `om-phone`, `flow-wide`, `flow-phone`, `share-share`. No `*.tmp.png` is
  left over. Sizes: wide 2400 x 1000, phone 1170 x 1560, share 2400 x 1260.
- `stills.log.json` shows a GPU device for every frame.
- What each frame should show:
  - `dsb`: a silver train with red doors on the right, and the white figure with a yellow scarf on the platform next to it.
  - `metro`: the same with a white/teal metro car.
  - `movia`: a yellow bus coming towards the camera, and the figure on the pavement.
  - `rejsekort`: the figure on the platform with a phone floating at head height. The phone's screen shows a white card and a
    pill-shaped track with a yellow knob.
  - `om`: the small figure next to the slip, close up.
  - `flow`: the slip alone, close up.
  - `share`: the slip in the right half, with the left half dark.
- Everywhere: dark navy surroundings, concrete slabs with joints, one light from the top left. No words anywhere except
  the slip's own printed fields (KONTROLAFGIFT, 750,00 kr., "EKSEMPEL, ikke en rigtig afgift"). No logos, no station or
  company names, no destination text on the vehicles (signs are hidden on purpose).
  There should be no noise or fireflies, no black or pink (missing) textures, no object cut through another and nothing
  floating that should stand (the phone floating is meant to be that way).
- Compare `dsb-wide.png` with the cloud's low-quality preview, if the render-queue thread sends it. Framing and light
  should match. Only the noise and sharpness should differ.

## 5. Stopping and resuming
- To stop between frames, create a file named `STOP` in `$w2`, e.g. `New-Item "$w2\STOP"`. The run ends after the current
  frame, with stage `Stopped`. To stop at once, press Ctrl+C. The frame being rendered is lost, nothing else is.
- To resume, delete `STOP` and run the same command again. Finished frames are skipped. For W1, a finished map is skipped.
- To redo a frame, delete its PNG and run again.

## 6. Progress bar for Mads (status file)
Mads has a progress bar that reads `C:\Users\madso\OneDrive\Afgiftsklage\Video\render-status\current.json` (UTF-8):
`{"job", "stage", "frames_done", "frames_total", "started", "updated", "eta", "note"}`, with times in ISO format with an offset.
With `$env:RENDER_STATUS_FILE` set (step 2), both scripts write it themselves. W1 shows job "Website W1: concrete texture"
(0..4). W2 shows job "Website W2: page stills" (0..13, with an ETA after the first frame) and stage `Done` at the end.
If a run fails, write the file once by hand:
```powershell
$s = @{ job = "Website W2: page stills"; stage = "Failed"; frames_done = 0; frames_total = 13;
        started = (Get-Date -Format o); updated = (Get-Date -Format o); eta = $null; note = "one line: what failed" }
$s | ConvertTo-Json | Set-Content -Encoding utf8 $env:RENDER_STATUS_FILE
```

## 7. Report to the render-queue thread, then stop
Send:
- the commit you ran (`git log --oneline -1`);
- the W1 and W2 folders;
- the device and seconds from `bake.log.json` and `stills.log.json`;
- your check results, frame by frame (OK, or what looks wrong).

The render-queue thread copies the outputs to the cloud (`/mnt/project-files/site/renders/site41-w1-w2/final/`) for the
website thread, which turns them into WebP/AVIF site files and shows Mads.

## Rules (always)
- Never deploy, upload, post or publish anything. Never type passwords, create accounts or spend money. Don't touch API keys.
- Our own generic models only: no real company's livery, logo, uniform, station name or slip design.
- If something fails or its state is unclear, stop and report. Don't improvise around it.
- Don't commit or push anything. The worktree doesn't change, because outputs go to OneDrive.
