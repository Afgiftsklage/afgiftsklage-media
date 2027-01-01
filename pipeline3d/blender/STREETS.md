# A better street and bus stop, opt-in (`streetx=1`, streets.py, 22 Dec 2026; checked and made cheaper 23 Dec)

The street with the bus stop is where most Reels happen. With the pro look it was a wet plane to the horizon with a
city photo behind it: nothing between the person and the backdrop, a thin shelter with a blank white light box, lamps
that are sticks, trees that are one ball. `streetx=1` builds a real stop and a real street around the staging, without
moving any of it. **Off by default**: with the switch off `streets.py` is never imported and the kit builds what it
always built. It needs the pro look (`look=1`); with `look=0` it does nothing and logs `streets.skipped`.

```
blender -b --python reels/NN-x/shots.py -- still 50 64 3.2 look=1 glbbus=1 glbstop=1 streetx=1
```
A Reel that wants it sets `kit.K.setdefault('streetx', 1)` next to its other defaults, then makes new stills.

## What it builds
- **The stop** (replaces the look of the GLB shelter, or of the kit's own shelter when `glbstop=0`; pole, flag and
  timetable are untouched): box-section steel posts on bolted base plates with a joint line in the paving, glass panels
  with clamps and two frosted safety bands, a roof with an aluminium edge profile, a gutter and a downpipe, a slatted
  timber bench on steel legs, a light box with a soft abstract panel (no text) on both faces, a lit strip under the
  roof exactly where the shelter's lamp already is, a waste bin, a tactile field at each door position, granite
  bus-kerb stones along the stop, a bolted foot on the stop pole.
- **The street**: a gutter strip and drain grates, manhole covers, a real lamp (mast with a service door, arm,
  luminaire) at every kit lamp position, a bike stand with two bicycles left of the shelter, trees made of leaves
  (the kit's three near trees keep their objects and get the new meshes), tree grates, a utility cabinet, bollards at
  the side street, parked cars along the far kerb and up the side street.
- **The fronts**: Danish city fronts on the far side at the kit's building line (y = 7.6) with a side street opposite
  the stop (x -11..-1) that ends in a cross street 32 m in, and apartment fronts on the near side set back behind a
  lawn and a hedge (y = -16; the pavement's back edge is y = -9.5). Each front has a plinth, a shop floor (recessed
  door, dark glass, a fascia with abstract sign shapes, a dim or lit interior) or a lived-in ground floor (door with
  steps, a lamp over it, sometimes a gateway to a yard), brick or render upper floors with recessed windows, sills,
  frames, rooms that are lit, dim, curtained or dark, a cornice, a gutter and downpipe, a roof with dormers and
  chimneys. No two neighbours share a wall style. Everything comes from `sx_seed`, with its own random generator
  (the kit's random stream is not touched).

Generic on purpose: no names, logos, operator design or readable text anywhere. Sign shapes are a disc and bars.

## Keys (`key=value`, all optional)
| key | default | what |
|---|---|---|
| `streetx` | 0 | 1 = build all of this |
| `sx_stop` | 1 | 0 = keep the old shelter look (no new shelter, bin, tactile field, kerb stones) |
| `sx_furn` | 1 | 0 = no lamps, gutter, covers, bike stand, new trees, cabinet, bollards |
| `sx_fronts` | 1 | 0 = no fronts at all (the city photo alone, as before) |
| `sx_near` | 1 | 0 = no near-side lawn, hedge and fronts (far side and side street stay) |
| `sx_cars` | 1 | 0 = no parked cars |
| `sx_seed` | 11 | another street: widths, styles, lit windows, signs |
| `sx_win` | 1.0 | scales every lit room and shop (0 = all dark) |
| `sx_lens` | 3.0 | glow of the street lamps' lenses (seen and reflected only; the kit's point lights do the lighting) |
| `sx_matte` | 1 | 1 = the fronts are a self-lit backdrop (cheap, see Light); 0 = really lit fronts for a hero shot of the street (about twice the render time) |
| `sx_amb` | 1.0 | backdrop only: scales the sky light on the fronts |
| `sx_moon` | 0.55 | backdrop only: how much of the kit's moon the fronts take at night (1 = all of it: a whole row evenly lit, reads flat) |

## What does not move (and how that is kept)
Road, kerbs, pavement boxes, the yellow stop line, the stop pole, flag and timetable, every kit light (street lamps,
`stop_key`, `sh_light`, `shelter_led`, the moon / sun) are the kit's own objects and are not edited. The new shelter is
built from the old one's numbers (`GLB_SHELTER` / `KIT_SHELTER` in streets.py): post lines, glass planes, roof outline
and height, the bench top (0.6375 m over the road with the GLB stop, 0.67 m with the kit stop) and its outline; the
bench keeps one leg per side at the back, so nothing new stands in front of a sitter's heels. The old shelter objects
are hidden, not deleted. Tactile fields, kerb stones, gutter, grates and covers lie at most 4.5 mm over the kit
surface they sit on (1.5 mm where people stand), so no foot changes height.
New things that stand up are placed away from the staging the template and Reel 1 use (you at 2.85, -4.3; others at
(-2, -5), (-0.5, -4.45), (-3.4, -6.2) in the shelter; cameras at x 4.9..9.6, y -5.4..-14.5): bin at (0.55, -6.75),
bike stand at x -9.4..-7, y -7.9..-5.9, hedge y -10.3..-9.66 and 0.92 m high (under every camera that stands behind
it), no lawn tree at x 0..16, near fronts at y = -16, parked cars only across the road (y > 1.6).
The kit's far-side blocks, their window cards and ball trees are **removed** when `sx_fronts=1` (the pro look hides
them anyway when the city photo is there); nothing in the kit keeps a reference to them.

## Light: the approved look stays
- **The fronts are a backdrop (`sx_matte=1`, the default).** Like a matte painting, every front material shows its own
  procedural colour times the light it would get, as emission: the kit's two rows of street lamps (inverse square,
  by the surface normal, read from the kit's `lpl` lights), the kit's sun / moon (direction, colour and energy read
  from the light) and the sky, with a little shade in window reveals and recesses. One shared node group
  (`sx_frontlight`) holds that light; `streets.sync` keeps its values in step with the shot. A ray that reaches a
  front ends there, as it used to end at the city photo, so the fronts cost little (see Numbers). Window glass and the
  lit rooms behind it are unchanged. What is lost against really lit fronts: shadows that fall ON the fronts (a
  tree's or a lamp mast's), the bounce between a lit shop and its doorway, the gloss of doors and gutters.
- The fronts are invisible to diffuse (bounce) rays, so bounce light on people still comes from the city photo, as
  before; they are seen by the camera, in reflections and through glass.
- The fronts are also invisible to shadow rays in backdrop mode, so the kit's sun / moon is not blocked by them:
  20 m houses on the near side would otherwise put the whole stop in shade by day and the far side would block the
  moon rim at night. No Cycles shadow linking is used in this mode (it cost about a fifth of the render time on its
  own here, and it would have had to be proven on the PC's OptiX first). The price: a street lamp is not shaded by a
  front either. Nothing behind a front is seen, so the one place this shows is the side street: the two far-side
  lamps next to it put a dim spill on its pavement behind the corner houses, where a real corner would shade it.
- `sx_matte=0` brings the really lit fronts back: then they take the kit's lights, cast lamp shadows, and the sun /
  moon is told not to be blocked by them with Cycles shadow linking (collection `sx_sunpass`, set by `streets.sync`
  on the first frame because the kit makes its sun after the street). It renders on the PC's OptiX too (31 Dec 2026,
  night), at 1.5 to 2 times the time of the default backdrop: `test/kit_vehicles_timing_pc_2026-12-31.md`.
- Nothing new is sampled as a lamp. The backdrop, lit rooms, shop interiors, sign shapes, lamp lenses, the shelter
  strip and the light box are glow only (`emission_sampling = NONE`): seen and reflected in the wet ground, no
  fireflies, no new entries in the light list. The kit's real lights do the lighting.
- `streets.sync` (one `frame_change_post` handler) follows the same day / night rule as look.py: by day rooms fall
  to 10 %, lamp lenses and door lamps go dark, the shelter strip to 15 %. It writes only when something changed.

## Limits
- Made for the stop at the kit's place and the cameras of the template and Reel 1. A Reel with a camera or a walk
  elsewhere (far pavement, behind y = -9.6, low angles behind the hedge) has to look at a still first.
- The far side is a closed row: the city photo is then only sky, roofs' backdrop and what shows in the side street.
  `city=0` no longer brings the kit blocks back when `sx_fronts=1`.
- Long camera moves down the street see the fronts repeat nothing, but the row ends at x = -61 and x = 99.
- **Render time: about +15 % in the `wait` view and about +25 % in the `door` view, over the kit's +15 % aim in
  views that are mostly street.** Measured by the checker on the shared CPU box as CPU seconds per still (all
  threads; wall time is noise there), 378x672, 32 samples, no person, off and on alternating inside one render slot:
  night `wait` off 39.5 / 40.4 / 38.2, on 47.9 / 42.1 / 46.7 (+16 %, pairs +4 to +22 %); night `door` off 28.9 / 30.2 /
  26.3, on 36.5 / 33.1 / 38.9 (+27 %, pairs +10 to +48 %); day `wait` off 30.5 / 31.3, on 35.3 / 34.5 (+13 %); day
  `door` off 22.3 / 21.9, on 28.0 / 26.8 (+24 %). Roughly half of that is the stop and the furniture, half the fronts.
  Really lit fronts (`sx_matte=0`) in the same session: night `wait` 80.7 and `door` 78.3 CPU s (about +90 % and
  +150 %), day `far` 49.1 against 18.0 as a backdrop. Where the time went (one switch at a time, same scene): a ray
  that met a really lit front went on bouncing where the city photo used to end it (fronts hidden: about half the
  time gone), and shadow linking for the sun cost about 19 % on its own; glass, lit windows, parked cars, trees, the
  lawn and "hidden from glossy rays" made no measurable difference. On the PC's GPU (31 Dec 2026, 256 samples) `streetx=1` costs +5 to +20 % a still. The cloud figures here are not at final
  sample counts (at 32 samples look.py's adaptive sampling does not act yet). `sx_near=0` or `sx_fronts=0` still
  make a shot cheaper when the street is not in frame.
- The backdrop takes no shadows and no bounce (see Light): no soft contact shade on the pavement at the fronts' feet,
  no tree shadow on a wall, no lamp shade in the side street behind the corner houses. A close shot OF a front
  (nearer than about 8 m, the front filling the frame) should use `sx_matte=0`.
- At night the fronts take 55 % of the kit's moon (`sx_moon`): with all of it a whole row was evenly lit and read as
  day. By day the near fronts stand in their own shade (the sun comes from behind them) and the wet pavement mirrors
  them instead of the sky, so a view from the road back at the stop is darker than before. `sx_near=0` keeps the
  open sky.
- The city photo stays behind everything: over the side street's end house it shows a building at a larger scale
  than the houses in front of it. Brick courses on the far fronts can read as boards at a distance at low test
  resolutions.
- With the kit's own stop (`glbstop=0`) the shelter is rebuilt on the kit shelter's lines without the light box
  (that stop has no poster box, so it would be a new upright next to people). It has a glass end wall at x = -4.9
  that the kit shelter does not have.
- `sx_matte=0` only: shadow linking renders on the PC's OptiX (31 Dec 2026, two night stills, 22.3 and 21.6 s against
  14.5 and 10.6 s with the default backdrop). Look at a still of your own shot before a video uses it.

## Test scene
`pipeline3d/blender/test/streets_test.py` builds the street as a Reel does (kit.build_base, pro look, GLB bus and
stop), one person at the stop, and renders the views a Reel uses:
```
/home/user/tools/bl.sh pipeline3d/blender/test/streets_test.py -- on  50 32 <outdir> night wait approach close door wide shelter far back side
/home/user/tools/bl.sh pipeline3d/blender/test/streets_test.py -- off 50 32 <outdir> day wait door
/home/user/tools/bl.sh pipeline3d/blender/test/streets_test.py -- off 50 8 <outdir> night sig      # scene signature (objects, meshes, materials, lights)
```
It prints `STREETTEST` lines with triangles, objects and seconds per still (wall and CPU; compare CPU seconds on a
shared box, and alternate off and on in one run). The view `side` looks into the side street.

## Numbers (seed 11, GLB stop, no person)
| | objects | rendered triangles |
|---|---|---|
| off | 495 | 25,158 |
| on | 267 | 238,714 (streets.py's own unique triangles: 144,964 in 88 objects; 316 kit far-side objects removed) |
| on, `sx_near=0` | 243 | 167,926 |
| on, `sx_fronts=0` | 522 | 55,566 |

Switch off = unchanged: `streets_test.py -- off 50 8 <dir> night sig` built with origin/main's kit and with this
branch gives the same signature (objects, transforms, mesh sizes, bounds, material node fingerprints, lights). The
checker repeated it against a clean `git archive origin/main` on 23 Dec: identical with the GLB stop at night and by
day (495 objects, 140 materials), with the kit's own stop (478, 103), and with `look=0 streetx=1` (527, 54: a no-op).
With the switch on, no kit object moves, no kit light and no kit material changes; 49 kit objects are hidden (51 with
the kit stop), 316 removed, the 3 near trees (6 objects) get new meshes, 88 objects are new, all named `sx_*`.
