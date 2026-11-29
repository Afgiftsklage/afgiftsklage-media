# Reel 1 in 3D: "Kender du det?" (25 Nov 2026)

Case 26-0169: late check-in in the app. The bus left at 14:15:12, the check-in went through at 14:15:15, and the 1.000 kr. kontrolafgift was upheld.
63 of 216 Ankenævnet cases (Aug 2025 to Sep 2026) were about late app check-in; one was cancelled. Rejseregler pkt. 2.4.3.
Style choice: the scene is at night and the clock times became a "3 sek." stopwatch.

- `shots.py`: the story (interior cutaway, crowd of 216 where 63 light up, 15 camera shots, `pose()`), on top of `pipeline3d/blender/kit.py`.
  ```
  blender -b --python reels/01-kender-du-det-3d/shots.py -- still 50 16 3.2 10.5   # test stills
  blender -b --python reels/01-kender-du-det-3d/shots.py -- anim 100 16 all        # 15 shots to out/ (about 70 min on the Mac)
  blender -b --python reels/01-kender-du-det-3d/shots.py -- anim 100 16 s06        # one shot
  blender -b --python reels/01-kender-du-det-3d/shots.py -- track                  # track.json
  ```
- `track.json`: screen positions per frame of the phone, door, slip and crowd figures. Remotion pins text and the app screen to them (`remotion/src/track.ts`, a homography).
- `remotion/`: text, app screen, slip, counter, captions, voice and sound (Remotion 4.0.546; compositions `Reel8` with voice and `Reel8-uden-stemme`).
  ```
  python3 pipeline3d/make-plates.py reels/01-kender-du-det-3d
  cd reels/01-kender-du-det-3d/remotion && npm ci
  CONC=1 node render.mjs Reel8 Reel8-uden-stemme
  ./level.sh out/reel8.mp4 out/final.mp4
  python3 chk.py out/reel8.mp4
  ```
- Checked 29 Nov 2026: rebuilt from this repo in the cloud (plates from the project-files shots, then Remotion and level.sh), the result is frame-identical to the posted Reel (PSNR infinite). `chk.py` flags the last 11 frames; that is the end card covering the 3D picture, as intended.
- Times live in `shots.py` (`SHOTS`, `T_` values) and `remotion/src/timeline.ts`: change both together.
- Not in git: the rendered shots (29 MB) and the sound files (`remotion/public/sfx/`, `remotion/public/vo/`). This repo is public and Mixkit's licence doesn't allow sharing the sound files themselves. All of them are in the project files: `social/animated/reel8-kender-du-det-3d-kilde.zip` (folders `shots/`, `remotion/public/sfx/`, `remotion/public/vo/`).
- `CREDITS.txt`: where every sound comes from and its licence.
