# Real people in the Blender Reels (test, 10 Dec 2026)

Mads, 10 Dec 2026: "could you make the chess pieces more human? You made legs for the dog, we now have an arm for the
phone, so I feel like we should try to go more into actual humans." This folder is the test: one shared cast of real
human figures that any Reel or long video can use instead of the vinyl pawns. **No Reel uses it until Mads picks a look.**

## What it is
- **Bodies, clothes, hair, skin, eyes:** MakeHuman assets, all **CC0 1.0** (the `*_cc0` asset packs and MakeHuman's
  system assets: commercial use, no credit, may be shared). Made with **MPFB 2.0.18** (MakeHuman plugin for Blender,
  GPL-3.0 code from extensions.blender.org). MPFB runs only in the cloud to *make* the people; it is never installed on
  the PC and none of its code is in a render.
- **Rig:** MPFB's game-engine rig (pelvis, spine, neck, head, arms, legs, all fingers).
- **Output:** `humans.blend` (~80 MB, textures packed), one collection `H_<name>` per character. It lives in
  `afk-assets/humans/humans.blend` (PC: `C:\Users\madso\afk-assets\humans\`), not in git (size). Point elsewhere with
  `AFK_HUMANS=<file>`.

## The cast (make_humans.py, CAST)
| name | who | clothes (all CC0) |
|---|---|---|
| `pax_f` | woman, ~30 | fisherman sweater (tint it: the travelling yellow `#f6c419`), wool trousers, ankle boots, hair bun |
| `pax_m` | man, ~35 | jacket over shirt + jeans, trainers, short hair |
| `insp` | inspector, ~45 | suit tinted navy + our peaked cap (scene adds it on the head bone; no real uniform or logo) |
| `old_f` | pensioner, ~75 | skirt suit, flats, grey bob |
Add people by adding a recipe (phenotype sliders 0..1 + asset names from the packs) and re-running make_humans.py.
Shirts with the MakeHuman logo (casualsuit02/04, female_casualsuit01/02) are not used (no logos rule).

## Using it (human.py)
```python
import human                                   # pipeline3d/humans on sys.path
P = human.build('her', 'pax_f', 'real', tints={'sweater': '#f6c419', 'pants': '#283040'})
human.tune_poles(P)                            # once after build (knee/elbow direction)
human.add_phone(P)                             # real-size phone (7.5 x 15.5 cm) in the right hand
# every frame:
human.pose(P, loc, face, t, walk_k=1.0, speed=1.25)   # root at the feet, face 0 = +x like pose_pawn; walk_k 0..1
human.hold_phone(P, lift=0.4, reach=0.0)               # screen square to her eyes, fingers round the far edge
human.look(P, pitch, yaw)                              # head turn (pitch > 0 looks down)
```
- **Walk:** procedural gait on IK feet. The planted foot stays put on the ground (stride = speed x stance time), the
  swing foot lifts and rolls, the pelvis dips twice per cycle, arms swing opposite the legs. `walk_k` blends from
  standing to walking, so starts and stops never pop. Use kit/lkit `walk()` for the path and heading as before.
- **Phone hand:** the phone's back lies on the palm across the hand, fingers wrap the far long edge, thumb over the
  screen edge (how people hold a phone to read). Screen = `P['screen']` (swap its material for the Reel's screen image).
- **Styles:** `'real'` (MakeHuman skin with subsurface, real fabric textures, tints keep the weave) and `'vinyl'`
  (one smooth colour per surface: skin, hair, clothes; reads as people but stays a designer-toy world).
- **Clothes fit:** make_humans.py hides body skin under (and poking through) garments, and inner garments that poke
  through outer ones; outer layers sit 7 mm out so a waistband never shows through a sweater.

## Test scene
`test/scene.py` (the template bus stop in the day photo): `figs=0` pawns, `figs=1` real, `figs=2` vinyl.
```
AFK_ASSETS=/tmp/ph/dl AFK_HUMANS=/tmp/hum/humans.blend ~/bpyenv/bin/python -I test/scene.py -- still 50 64 1.0 3.0 figs=1 pworld=2
AFK_ASSETS=/tmp/ph/dl AFK_HUMANS=/tmp/hum/humans.blend ~/bpyenv/bin/python -I test/scene.py -- anim 30 16 s03 figs=1 pworld=2
```

## Still to do before a Reel uses it (after Mads picks)
- Sitting pose (bus seats; the pawns squash instead), boarding steps, reaching a card to a reader, phone-to-ear.
- Swap each Reel's `figure()`/`pose_pawn` calls for `human.build`/`human.pose` (Reels poke into pawn parts, so it is
  a per-Reel change, not a global switch). Rule kept: hand/forearm/head vs phone overlap check on every phone frame.
- PC smoke test: s/frame with people vs pawns on the 3060 Ti (VRAM ~0.5 GB of textures for four people).
- Later option (Mads, Dec 2026): MetaHuman (free under USD 1M revenue, made in Unreal) if these aren't real enough.
