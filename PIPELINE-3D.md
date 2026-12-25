# PIPELINE-3D.md: how a 3D Reel is made

Reel 1 in 3D ("Kender du det?", 25 Nov 2026) was the first. Everything is code: Blender builds and animates the scene by script,
Remotion adds text, the app screen, captions, voice and sound on top, ffmpeg levels the sound. **No AI-generated video, ever** (Mads, 25 Nov 2026).

```
script (case, rule, outcome)             reels/NN-name/publish.md + script lines
  -> ElevenLabs voice (Danish, Isabella, eleven_v4)   remotion/public/vo/*.mp3
  -> Blender: reels/NN-name/shots.py  (uses pipeline3d/blender/kit.py)
        still  -> test frames          frames/st_<t>.jpg      (cloud OK)
        anim   -> one mp4 per shot     out/s01.mp4 ...        (GPU machine: Mac or a PC with a graphics card)
        track  -> screen positions     track.json             (cloud OK)
  -> pipeline3d/make-plates.py         remotion/public/plates/f0000.jpg ...
  -> Remotion: CONC=1 node render.mjs <Composition>         remotion/out/*.mp4   (cloud OK, about 3 min)
  -> check-mix.py (the voice must be in front)  -> level.sh (sound to about -16 LUFS)  -> chk.py (every frame has its 3D picture)
  -> uploads branch -> Windsor.ai -> YouTube;  Meta Business Suite -> Instagram + Facebook
```

## Folders
| Path | What |
|---|---|
| `pipeline3d/blender/kit.py` | The shared kit: helpers and easing, the colour palette and materials, the night street, the yellow bus (doors, wheels, lights), game-piece figures, the inspector's uniform (generic navy, peaked cap, no company look), the phone with its check-in screen (idle / wait / ok), camera aiming with hand-held noise, world haze, EEVEE settings, bloom, and the command line (`still` / `anim` / `track`). |
| `pipeline3d/ready.py` | May this video go to the PC? One command that checks the commit and writes the PASS (`pipeline3d/READY.md`). Known kit faults: `pipeline3d/KIT-FAULTS.md`. |
| `pipeline3d/make-plates.py` | Rendered shots to one JPEG per frame for Remotion. |
| `pipeline3d/remotion/mix.ts` | The house mix (voice in front, how far effects duck under it). Copy it into every Reel's `remotion/src/`. |
| `pipeline3d/check-mix.py` | Fails a Reel whose voice isn't clearly louder than the effects while it speaks. |
| `pipeline3d/setup-cloud.sh` | Blender 5.3 as a Python module plus software OpenGL, for the cloud container. |
| `reels/_template/` | The smallest working Reel (6 s, 3 shots). Copy it to start a new one. |
| `reels/01-kender-du-det-3d/` | Reel 1 in 3D: `shots.py` (story, 15 shots), `track.json`, `remotion/` (overlay, voice, sound), `CREDITS.txt` (sound licences). |
| `PUBLISHING.md` | Titles, descriptions and tags. |

## Make a new 3D Reel
1. **Pick a case** from the checked decisions (`Kontrolafgift_Decisions_checked.xlsx`). Mads saves the full decision PDF from abtm.dk (it has a bot check, so Claude doesn't fetch it); check the facts against it.
2. **Write the script**: hook with the stake in the first 2 seconds, the rule by 10-12 s, about 20 s in total, end card with the tip and the guide link. Every number must be in the case or the source.
3. **Voice**: ElevenLabs, one take per line, saved to `remotion/public/vo/`. Mads listens before posting (Whisper mishears some Danish words).
4. **Blender**: `cp -r reels/_template reels/NN-name`, then build the story in `shots.py`: `SHOTS` (id, start, end in seconds), `camera(t)` per shot, `pose()` for everything that moves. Times live in one place; mirror them in `remotion/src/timeline.ts`.
5. **Test stills** at low size: `blender -b --python reels/NN-name/shots.py -- still 25 8 1.0 3.5 5.5`. Look at every shot.
6. **Render the shots** on a GPU machine: `-- anim 100 16 all` (Reel 1: 1,116 frames, about 70 min on the MacBook Air M2). Run Blender in the background, never inside a file Mads has open.
7. **Scan every frame** of the shots before compositing (a camera once drove through a tree for a few frames, and sample stills missed it).
8. **Track + plates**: `-- track`, then `python3 pipeline3d/make-plates.py reels/NN-name`.
9. **Remotion**: `cd reels/NN-name/remotion && npm ci`.
   - **Mix check first** (seconds): `AUDIO=1 CONC=1 node render.mjs <Id>-stem-voice <Id>-stem-bg`, then
     `python3 ../../../pipeline3d/check-mix.py out/<id>-stem-voice.wav out/<id>-stem-bg.wav src/timeline.ts`. It must say OK.
   - Then the video: `CONC=1 node render.mjs <Id>`, `./level.sh out/<id>.mp4 out/final.mp4`, `python3 chk.py out/<id>.mp4`.
10. **Publish**: fill `publish.md` from PUBLISHING.md, push the final mp4 to the `uploads` branch, upload/schedule with Windsor.ai, schedule IG + FB in Meta Business Suite.

## The cloud pipeline (no Blender)
Reel 16 draws its 3D scene with three.js inside Remotion, so the whole Reel is one code project that renders in the
cloud container in about 10 minutes (a test frame takes about 2 seconds). Use it when the PC is off, when a Reel has
to change fast, or for stylised scenes. The method, the reusable parts and the commands are in
[reels/16-fem-billetter/METHOD.md](reels/16-fem-billetter/METHOD.md) and its README.

## Where to render
| Machine | Stills, track, Remotion | Full Blender shots |
|---|---|---|
| Cloud container (no GPU) | yes (`pipeline3d/setup-cloud.sh`) | possible but about 60 s per frame at full size: about 19 hours for a 37 s Reel. Not practical. |
| MacBook Air M2 (8 GB) | yes | yes, about 2.2 s per frame (EEVEE, 16 samples) |
| Windows PC with a graphics card | yes | should be faster than the Mac; needs Blender 5.3 installed. Not tried yet. |

Measured 29 Nov 2026. The refactor into `kit.py` + `shots.py` was checked against the original Reel 1 script: test stills at 3.2 s, 14.2 s and 24.5 s are pixel-identical, and 33.5 s differs only by EEVEE's own frame-to-frame noise.

## Rules that every Reel follows
- Write, direct and judge every Reel by [REEL-CRAFT.md](REEL-CRAFT.md): script skill, 5 hooks, direction brief, eye-trace cuts, Trial Reels, the four stat checks.
- Animated only (Blender, Remotion, motion graphics). No AI-generated video.
- No DSB, Movia or Metro logos, uniforms or colours. The inspector is a generic navy uniform.
- Darker, less white looks than the first drawn Reels; vary the look between batches (Mads, 24 Nov 2026).
- Instagram safe zones: text between y 250 and 1520; keep the right edge clear at y 1100-1700.
- **The voice is always in front** (feedback from Mads's friends on Reel 1, 29 Nov 2026: the narrator was drowned out by the effects). Use `mix.ts`: under the voice, beds drop to 7 % and hits to 15 %; between lines the effects play at full level. `check-mix.py` must pass: at least 10 dB voice-over-background in every spoken segment and 14 dB in the median. The posted Reel 1 measured 1.9 dB median; the remix 15.7 dB.
- Sound: CC0/Mixkit/ElevenLabs only, listed in `CREDITS.txt`. Third-party sound files are never committed (this repo is public); keep them in the project files. Our own ElevenLabs voice takes may be committed, in `reels/NN-name/vo/` (see `reels/REMAKE-PLAN.md`).
- Honest: the case, amount and outcome on screen must match the decision. If a style choice changes a fact (Reel 1 is at night, the case was at 14:15), say so to Mads.

## Lessons from Reel 1 (pitfalls)
- A World Volume (fog) hides the world background: get the night blue from material emission plus an emissive sky plane.
- AgX turns bright warm emission cream: keep emission strength at or below about 1 for amber.
- Motion blur must start on the frame (`motion_blur_position = 'START'`), otherwise the first frame of each shot shows the previous camera. Track at subframe 0.175 (middle of the shutter).
- Close-ups of a pawn holding a phone are dominated by its head: use a POV shot with your own figure hidden.
- Remotion: render with `CONC=1` (4 tabs left a stale piece of an earlier frame in every 4th frame).
