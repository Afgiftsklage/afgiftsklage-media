# The pro look (look.py): how every Blender Reel and long video looks from 7 Dec 2026

Mads saw the look-test clip (OneDrive `Video\look-test-clip\`, code `pipeline3d/looktest/`) on 7 Dec 2026 and said
"please implement it". On a card the same morning he chose **Reels 19-27 and both long videos (Danish + English)**.
`look.py` brings that clip's look to every scene the kit already builds, without moving anything:

| | old (EEVEE) | pro look (`look=1`) |
|---|---|---|
| Renderer | EEVEE | Cycles (OptiX on the PC's RTX 3060 Ti, CPU in the cloud), denoised, real bounce light |
| Surfaces | glowing colours (`emit` on almost everything) | physically based: wet scanned asphalt and granite, coated bus paint with road grime, vinyl-toy figures, knitted scarf, real glass |
| Sky + light | painted sky card + navy world | a real city photo (HDRI): night city or day city, picked per shot; plain dark world on the stage, desk and metro |
| Finish | bloom | mist, bloom, vignette |
| Bus + stop (Reels, `glbbus=1 glbstop=1`) | kit boxes | our GLB models: a real cabin behind glass, folding doors, BUS plate, timetable, shelter |

Real lights, lamp heads, screens, tokens and lit windows keep their glow. Figures still get their colour from `o.color`
where the kit does that; nothing is edited in the frame handler.

## Turn it on
Add `look=1` to any kit or lkit command line. The `<samples>` argument then means **Cycles samples**: 32-64 for tests,
**256 for finals** (the look-test clip: 256 samples, ~22 s per 1080x1920 frame on the PC).

```
blender -b --python reels/19-x/shots.py -- still 50 64 3.2 8.0 look=1 glbbus=1 glbstop=1
blender -b --python reels/19-x/shots.py -- anim 100 256 all look=1 glbbus=1 glbstop=1
blender -b --python long/01-check-ind-da/blender/shots.py -- seq 100 256 all look=1
```
New Reels copied from `reels/_template/` have `look=1 glbbus=1 glbstop=1` on by default (and a key + rim light on
"you"); `look=0` gives the old look. Long videos keep the kit bus (their boarding and door cut-outs are built on it):
just add `look=1`. lkit.py needs no change; `env('day'|'metro'|'dark'|...)` picks the world as before.

How it hooks in: `kit.build_base()` calls `look.enable()` (Cycles, GPU, world); `kit.setup_glare()` (which `kit.run` and
`lkit.run_long` both call after building and setting the samples) calls `look.finish()` (materials, lights, compositor).
So with `look=1` the look is applied even if `noglare` is passed to kit.run.

## Once per computer: the photo and texture files (CC0, ~90 MB, not in git)
```powershell
& "<blender>\5.x\python\bin\python.exe" -I C:\Users\madso\afgiftsklage-media\pipeline3d\blender\fetch_assets.py C:\Users\madso\afk-assets
```
It ends with `ALL 14 FILES OK`. look.py finds `afk-assets` next to the repo folder by itself (any worktree in
`C:\Users\madso\` works); elsewhere set `AFK_ASSETS` to the folder. Cloud: `python3 -I pipeline3d/blender/fetch_assets.py /tmp/ph/dl`.
If a file is missing, look.py falls back to plain surfaces / the plain world and logs it under `look.missing` in the
run's log json: check that before a final.

## Megascans pavement (Mads 9 Dec 2026)
The look test with free Quixel Megascans scans (`OneDrive Video\looktest\megascans-2026-12-08\`, code
`pipeline3d/looktest/megascans/`) showed real grout, slab edges and stone grain on the pavement; the road barely changed.
So `mega=1` swaps **only the pavement** to the Megascans "Square Concrete Pavers" scan, scaled to ~50 cm slabs
(`ms_pave=1.6`) and pulled to one even grey (`mev=0.45`) so it doesn't read as a chessboard. New Reels from the template
have `mega=1` on (Reel 20 on). `mega_road=1` also swaps the road (not recommended yet).

The files are under the **Fab Standard License**: fine in our videos, but never commit them, upload them publicly or put
them in a fetch script. They live only on the PC in `C:\Users\madso\afk-assets\megascans\` (made once by
`pipeline3d/looktest/megascans/prep.py` from Mads's Fab downloads). Anywhere else (the cloud) `mega=1` silently falls back
to the Poly Haven granite and logs `look.mega_polyhaven: [..., 'pave']`, so cloud test stills show the old paving; the
PC final shows the new. A PC final must log `look.mega: ['pave:megascans\pave@3.2m']`.

## Tunables (key=value on the command line)
| key | default | what |
|---|---|---|
| `look` | 0 | 1 = pro look |
| `glbbus`, `glbstop` | 0 | 1 = our GLB bus / stop (Reels; template sets both) |
| `gpu` | 1 | 0 = force CPU |
| `pworld` | 0 | 0 follow the shot, 1 night city, 2 day city, 3 plain dark |
| `hdri`, `hdri_bg`, `hdri_rot` | 0.35, 0.55, 270 | night photo: light strength, backdrop strength, rotation (degrees) |
| `dhdri`, `dhdri_bg`, `dhdri_rot`, `dsun` | 0.9, 1.0, 0, 0.55 | day photo, and how much of the kit sun stays by day |
| `bgclamp`, `dbgclamp` | 1.2, 6 | backdrop brightness cap (keeps the photo's lamps from blooming over figures) |
| `wet` | 0.55 | puddles on road/pavement/kerb (0 = dry) |
| `mist`, `dmist` | 0.22, 0.10 | atmospheric depth by night / day |
| `pbloom`, `pbth`, `vign` | 0.6, 2.5, 0.62 | bloom strength, bloom threshold, vignette (1 = none) |
| `xnight`, `xday`, `xdark` | 0 | exposure offset per world |
| `glow` | 0.6 | how much the kit bus windows keep their lit-cabin glow |
| `scr` | 0.3 | kit phone screen (flat colour) strength |
| `city` | 1 | 1 = the photo is the city (kit sky card, far-side blocks and far trees hidden); 0 keeps them |
| `lglossy` | 1 | 0 = lights invisible in reflections (look-test setting) |
| `cabin`, `cabin_w` | 1, 300 | GLB bus cabin light: 1 = the two ceiling strips are the lamps (watts each), 0 = the old 900 W ceiling panel |
| `seats` | 0 | GLB bus cabin: 1 = modelled seats, fabric, worn floor and walls (`cabin.py`); 2 = also corner dirt and rounded edges in the shaders; 0 = the box seats |
| `mega` | 0 (template: 1) | 1 = Megascans pavement where afk-assets/megascans exists (PC) |
| `mega_road`, `mflip` | 0 | 1 = Megascans road too / green-flipped normals (looked identical) |
| `ms_pave`, `mev` | 1.6, 0.45 | Megascans slab scale (1.6 = ~50 cm), how much the slab tones are evened out |
| `mt_road`, `mt_pave`, `mt_kerb` | from scan | metres per texture repeat, overrides scan size x `ms_*` |

Helpers for shots: `look.hero_light(target)` (product-shot warm key + cool rim), `look.force_world('day'|'night'|'dark'|None)`.

## Glass lets light through, and the bus cabin has real lamps (22 Dec 2026)
`enable()` turns refractive caustics off to keep fireflies down. With that setting a transmission surface stops every
shadow ray and diffuse ray, so nothing behind glass was lit from outside: the bus cabin got no sun or sky light, only
its ceiling panel. `look.see_through(material, tint)` fixes it: shadow and diffuse rays see a tinted Transparent
shader, the camera and reflections still see the real glass. `glb_bus()` and `glb_stop()` apply it to the bus and
shelter glass. Use it on any new glass that has something lit behind it (train and metro windows, doors).

The GLB bus cabin was lit by one 900 W panel, 9 x 1.6 m, over the whole ceiling: about six times the day sun on the
seats, with no direction and no shadow. The two modelled ceiling strips are now the lamps (`cabin_w`, 300 W each), so
seat tops are lit and seat backs fall off, and daylight through the windows does the rest. On the Reel 20 seat framing
the picture is about 18 % darker on average and rendered in half the time on the cloud CPU (55 s against 121 s; not
measured on the PC). A shot tuned under the old panel needs a new still before its PC turn: raise `cabin_w`, add a
key on the hero seat, or aim a low sun through the windows. `cabin=0` brings the old panel back for an A/B.

## A better bus cabin, opt-in (`seats=1`, 22 Dec 2026)
The 34 seats of the GLB bus are three chamfered boxes each in one flat colour, and they fill most of every interior
frame. `seats=1` (`cabin.upgrade()`, called from `glb_bus()`) takes those boxes out of the joined interior mesh and
puts one modelled seat in their place as linked copies: a dark shell, a padded cushion and back in a flecked fabric, a
steel pedestal and a yellow grab loop on aisle seats. The floor, walls and trim get patchy roughness, grime and flecks,
the poles the kit's yellow pole material, and there are three stop buttons and a yellow line at the middle door.
`seats=2` adds corner dirt and rounded edges in the floor, wall and trim shaders (AO and Bevel nodes) for a hero
close-up.

- **Nothing moves.** Seat positions, the cushion top (0.49 m over the floor) and the back rest are where the boxes
  were, so a seated person stays seated. On Reel 20's seat shot the clip check flags the same contacts as before, with
  new names: clothes against `s_pad.*` and `s_bpad.*` where it said `interior`, plus the seat shell `s_base.*` for four
  frames while she sits down. A video that lists accepted clip pairs by name has to rename them.
- **Off by default.** The videos that wait for the PC were approved with the box seats and stay on the pinned kit. A
  video switches with `seats=1` in its `shots.py` defaults, then makes new stills, since the cabin is darker: the
  shells are near black where the boxes were bright teal.
- **Moved seat rows.** A video that moved a row by editing the interior mesh (`seat_room` in Reel 22 and "Klag selv")
  sets `cabin.SHIFT = {(x, y): dx}` before the bus is built, in `bus.py` coordinates (`cabin.ROWS` lists them).
- **The grab loops are yellow** and can pull the eye from the case object. `cabin.NO_HANDLE = {(x, y), ...}` leaves
  them off single aisle seats.
- **Cost, cloud CPU only** (Reel 20 seat shot, 540 x 960, 48 samples, two frames): 47.6 and 39.5 s with the boxes,
  66.3 and 56.0 s with `seats=1` (about 40 % more), 94.6 and 79.4 s with `seats=2` (about double, for a difference
  that is hard to see at this size, so keep 2 for close-ups of a surface). On the timing test scene (`cabin_timing.py`
  at the same size) 111.5 s against 127.4 s (14 % more). Single runs on a shared machine, so read them as rough. The
  scene goes from 808 to 1,081 objects; the seat itself is 2,120 triangles stored once. Not measured on the PC's GPU:
  runs E and F of `test/PC-BRIEF-cabin-timing.md` do that.
- Stills: `/mnt/project-files/blender-review-2026-12-22/stills/cabin/` (project folder, not in git).

## Better vehicles and places, opt-in (23 Dec 2026)
Five new modules replace the parts that looked cheapest next to the real people: box trains with slab doors, the bus
outside, the grey platform and hall, the empty street. Each is OFF by default and each has its own guide with the keys,
what does not move, the measured cost and the limits. Each was built by one agent and checked by a second one; the
switch-off scene was compared with main object by object and is identical. A video switches one on in its `shots.py`
on purpose, then makes new stills for Mads, as with `seats=1`. Everything is built by code: no texture files, no
logos, no readable text.

| Switch | What it gives | Guide | Render time, cloud CPU | Render time, PC GPU (31 Dec 2026) |
|---|---|---|---|---|
| `busx=1` (with `glbbus=1`) | GLB bus outside: gliding glazed doors, flush side glass, front, lamps, wheels, rear, roof; `busx.kneel(B, 0..0.09)` | `BUSX.md` | night about the same, day up to about +25 % | +7 to +12 %, day and night |
| `metrox=1` | metro train (real doorways, lit saloon) and the cut-open carriage | `METROTRAIN.md` | platform about +20 %, carriage about +45 to +60 % | platform +21 %, inside the carriage +61 % |
| `haltx=1` / `haltx=2` | open-air platform as a country halt / dressed as a town station (canopy, far platform) | `STATIONS.md` | about +5 to +15 % | town station (`haltx=2`) +45 to +79 % against Reel 21's own dressing of the platform; country halt not measured |
| `stationx=1` | metro hall: tiles, round columns, tactile strip, tunnel, signs without text | `STATIONS.md` | about +15 % | +20 to +30 % |
| `streetx=1` | bus stop shelter, street furniture, lamps, city fronts as a self-lit backdrop (`sx_matte=0` lights them for real) | `STREETS.md` | about +15 to +25 % | +5 to +20 %; `sx_matte=0` takes 1.5 to 2 times as long as `streetx=1` alone (night, the only one measured) |
| `train.py` (called directly) | regional train: `train.build_train(name, origin, cars=2, **style)`, `train.pose_train(T, x, door)`; Reel 21 uses it | header of `train.py` | about +15 % in Reel 21's scene | +12 to +22 % |
| `livery.use('<company>')` (called directly) | the real colours of DSB, Lokaltog, Metro, Movia and the other companies on the train, metro and bus above; colours only, never a logo | `LIVERY.md` | none | not measured |

- **Measured on the PC's GPU on 31 Dec 2026** (main 02c6c7a, RTX 3060 Ti, OptiX, 1080x1920, 256 samples, stills, two
  views per job, each measured switch off and on; `haltx=1` and `livery` were not measured and `sx_matte=0` is
  compared with `streetx=1`: `test/kit_vehicles_timing.py`, table in `test/kit_vehicles_timing_pc_2026-12-31.md`). All 17 jobs ran. Video memory is no limit: the peak was 3.9 to 4.4 GB
  of 8 GB and a switch adds at most about 70 MB. The town station costs far more on the GPU than in the cloud
  (+45 to +79 % against about +5 to +15 %; off to on 12.7 to 18.4 s and 9.6 to 17.2 s a still), so time one shot
  before a video adopts `haltx=2`. Inside the metro carriage (+61 %) is the other heavy one. `sx_matte=0`
  (Cycles shadow linking) renders on OptiX (night, the only one measured). These are stills of one scene each: a whole video with moving frames is
  not measured.
- **Four things the PC stills raised**, looked at here on the cloud stills of the same jobs with the switch off and on
  (quarter size; the PC stills themselves were not compared): the day street reads darker with `streetx=1` because
  house fronts stand where bright sky was, while the pavement is about as bright as before (the same in the `wait`
  view, about 9 % darker in the `door` view); the new bus signs are dot patterns without text on purpose; the lamp
  glare above the bus roof at night is in the kit scene with the switch off too; the white panel inside the bus
  window is a partition of the kit bus that is there with the switch off, but it shows much more clearly through the
  `busx=1` glass at night. A full-size look at the PC stills themselves is still owed.
- **Nothing moves** with a switch on (platform edges, door places and clear openings, seat heights, poles, stop and
  shelter posts), but each guide lists new things that stand where there was air: read "limits" before staging.
  `busx`: the doorway is narrower than before while the doors are still moving (below door 0.6).
  `metrox`: the carriage has a ceiling at 2.75 m and door bays beyond x 5.0. `stationx`: the hall ends in walls at
  x 40 and the tunnel at x 100. `haltx=2`: people under the canopy are a little darker than under Reel 21's own slab.
- **Clip check names change** where a new part replaces a kit box, as with the seats.
- The regional train built by `lkit.set_rail` stays the kit train with `metrox=1`; a video that wants the new one
  builds it with `train.py` as Reel 21's `shots.py` does (`R21_TRAIN`).
- Test scenes: `test/busx_test.py`, `test/metro_train_test.py` (+ `metro_train_check.py`, no render, exits 1 on a
  fault), `test/stations_test.py`, `test/streets_test.py`, `traintest/train_test.py`. Stills and the checkers' evidence:
  `/mnt/project-files/blender-kit-2026-12-22/` (project folder, not in git).

## Rules that came with it
- Never import PIL in anything Blender runs on the PC (its Python has no Pillow). Sign and screen images are pre-drawn
  PNGs in `tex/` (redraw in the cloud with `pipeline3d/looktest/bake_textures.py`, then copy).
- Every final still gets the frame-to-frame comparison pass (`pipeline3d/longform/framediff.py` / `looktest/framediff.py`).
- `seqmb` renders 5 times per frame: in Cycles give each of those 1/5 of the samples (the average cleans the noise), or
  use `anim`, where Cycles does real motion blur from the handler (`frame_current_final`).
- The city photos have no parallax: big camera moves along the street can feel flat; move the camera less, or set `city=0`
  to bring back the kit buildings for that shot.
- Licences and authors: `ASSETS.md`. Below the horizon the photo is replaced by a plain ground colour, so photographed
  pavement or graffiti never shows in a reflection.

## Speed pass (Mads, 16 Dec 2026: every PC render from Reel 21 on)

`look.finish()` calls `_speed_env(sc)` after the samples are set. Env vars, all optional; unset = the old render exactly.
The values in force are logged in `LOG['speed']` (and so in the run log json).

| var | effect |
|---|---|
| `SPEED_LIGHTTREE` | `1`/`0` sets `cycles.use_light_tree` |
| `SPEED_DENOISE_GPU` | `1`/`0` sets `cycles.denoising_use_gpu` |
| `SPEED_DENOISER` | e.g. `OPTIX` / `OPENIMAGEDENOISE` |
| `SPEED_ADAPT` | `cycles.adaptive_threshold` (float) |
| `SPEED_TBOUNCE` / `SPEED_MAXBOUNCE` | transmission / max bounces |
| `SPEED_PERSIST` | `1`/`0` sets `render.use_persistent_data` |

**Chosen fast set (combo-1)**, set at launch on the PC:

```
SEQMB_PNGCOMP=0  SPEED_LIGHTTREE=0  SPEED_DENOISE_GPU=1  SEQMB_SUB=2
```

Full "Låst op" plate, 420 frames: 10.0 s/frame vs 36.4 s/frame (3.65x), SSIM vs the normal render mean 0.9956, min 0.9903.
Mads compared them side by side and saw no difference. Weak spot: `SEQMB_SUB=2` can show stepped copies of a fast edge
inside the motion blur (Låst op frames 81-84): check seqmb frames on fast moves with the frame-diff strips.

`SEQMB_SUB` is already read by `pipeline3d/longform/lkit.py` (seqmb mode). `SEQMB_PNGCOMP` needs one line in each
branch's own `lkit.py` (lkit is not on main), right after the sub-render's `color_depth = '16'` line:

```python
if os.environ.get('SEQMB_PNGCOMP'): sc.render.image_settings.compression = int(os.environ['SEQMB_PNGCOMP'])
```

Before a PC turn, check the run log: `look.speed` should show `use_light_tree: False` and `denoising_use_gpu: True`.
If it is empty while the env vars are set, the branch's look.py is older than this section: take look.py from main.
