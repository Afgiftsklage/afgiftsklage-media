# busx.py: a better-looking exterior for the GLB city bus (opt-in, 22 Dec 2026)

`busx=1` on the command line (or `kit.K['busx'] = 1` before `build_bus()`), together with `look=1 glbbus=1` as today.
Off by default: with `busx=0` nothing in this file is imported and every scene builds as before.

## What it is
The Reels' bus is `look.glb_bus()`: the shared model `assets/public/kit/bus.glb`, a hollow shell with a real cabin.
From outside it read as a toy: slab doors with small dark panes that fold in like cupboard doors, windows punched into
a painted band, flat white rectangles for lamps, stick mirrors, disc wheels, one box on the roof, a readable
"7A Centrum" sign. `busx.upgrade(B)` keeps the shell and the whole cabin and dresses the outside:

| where the camera looks | what is new |
|---|---|
| the doors | four leaves with tall glass in rubber gaskets, a steel kick strip, rubber meeting edges, a yellow hand rail on the inside face; they open as inward gliding doors; a tread plate with a yellow step edge, a gasket round the opening and a drip rail outside, a header with a light strip inside |
| front | a windscreen sheet that wraps the corners, a black header with a dim amber dot display (scrambled blocks, no text), lamp clusters with round lenses that glow, day lamps, indicators, a bumper round the corners, a blank plate, wipers, mirrors on arms |
| sides | flush dark panes bonded over the window band (pillars show black behind the glass), panel seams, a rub rail, a gutter, wheel arch lips, mud flaps, amber markers, a charging flap, road grime in the paint and the skirt, the side display |
| wheels | a tyre with shoulders and three grooves, a dished rim with ten nuts and eight hand holes, a hub cap; same place, same roll |
| rear | a rear window sheet round the corners, a high stop lamp, a small dot display, lamp clusters (red, amber, dim red), an engine hatch with louvres, a bumper, a blank plate, reflectors |
| roof | an air-conditioning pod with two fan grilles, a battery / cooling pod, a hatch, an aerial |

Generic on purpose: the kit's own yellow (read from the kit material), no logo, no line number, no operator name, no
readable text. Code-built: bpy + bmesh and procedural shaders only, no texture files, no downloads, no `bpy.ops`.

## Use
```python
kit.K['busx'] = 1                      # or busx=1 on the command line
B = kit.build_bus('Bus')               # as today; B['busx'] holds the new objects, materials and leaves
kit.pose_bus(B, x, wheel_dist, pitch, dz, door, door2)   # unchanged call; the new leaves follow door / door2
busx.kneel(B, 0.07)                    # optional: the door side kneels 7 cm (0..0.09) from the next pose_bus() on
```
Style keys: set `busx.STYLE[...]` before `build_bus()` (the same way `cabin.SHIFT` works).

| key | default | |
|---|---|---|
| `body` | `None` = the kit bus's paint (`#f4bf12`) | body colour |
| `skirt` | `#22272b` | skirt and bumpers |
| `frame` | `#0d0f11` | door leaf frames |
| `pod` | `#d8d9d4` | roof pods |
| `glass`, `glass_door`, `glass_front` | 0.17 / 0.52 / 0.54 grey-green | what one pane lets through (side, door, windscreen); the side panes were 0.29 until the check: by day the cabin then read as unglazed. 0.10 is darker still for day-only scenes |
| `grime` | 0.30 | road dirt low on the sides, 0 = clean |
| `head`, `tail` | 30, 9 | lamp glow (the kit's two spot lamps still do the lighting) |
| `display` | 1.6 | brightness of the destination dots, 0 = dark |
| `entry` | 6 | the light strip in the door header |

## What does not move
Position, length (10.4 m), width, height, floor (0.40 m), wheel places and radius (0.48 m), door centres (front 4.15,
middle 0.10 in bus.py coordinates) and the clear openings (1.20 m and 1.36 m wide; the cut in the shell runs 0.30 to
2.46 m, the floor is at 0.40 and the leaves reach 2.44 as before), the cabin (seats,
poles, driver, ceiling strips), the kit's lights (`b_spot`, `bus_strip` / `bus_cabin`, `d_light`), the `B` dict
(`root`, `body`, `wheels`, `doors`, `parts`) and the arguments of `pose_bus` / `pose_glb_bus`. The shell mesh keeps
every face of the hull, floor, walls and wheel housings; only its loose detail boxes (old lamps, mirrors, bumpers,
sign boxes, roof unit) are deleted and its paint, skirt and band materials replaced. The old panes, sign planes and
slab leaves are hidden (`hide_render`), not deleted; pose still turns the hidden leaves.

Doors: the old slab leaves hinged at the jamb and folded in to 83 degrees. The new leaves glide: the post-side edge
runs into the bus along the jamb, the meeting edge runs along the door line to the post, and the leaf ends flat
against the jamb (90 degrees) with its inside face and hand rail towards the doorway. Open (door = 1) the doorway is
at least as wide as before at every depth (measured with `chk=1`, front door, between the leaves: 1.144 m at the door
line against 1.117 m, 1.074 m at the hand rails against 1.018 m at the old leaves' inner ends; middle door 1.304 /
1.234 m against 1.277 / 1.159 m). On the way (door between 0 and 1) the leaves are in other places than the old ones:
the meeting edges cross the doorway at the door line, where the old leaves' inner ends swung through the cabin
instead. Check any shot that puts a person in the doorway while the doors are still moving.

The outer box of the bus is inside the old one (mirrors, bumpers, roof pod; `chk=1` prints both). Proud of the old
skin by a little: wheel arch lips 18 mm, the rub rail 12 mm, the drip rail over each door 22 mm (at 2.53 m), the door
gaskets 6 mm.

The sill: a 3.5 mm tread plate and yellow edge lie on the 0.40 m floor in each doorway (object `busx_step`; the name
keeps lkit's clip check from flagging feet on it).

## Limits
- The new exterior is for the GLB bus only. The kit box bus (`kit.build_bus` without `glbbus=1`, used by the long
  videos with `lkit.open_bus_doors`) looks the same with `busx=1`; the one thing it gets is the kneel:
  `busx.kneel(B, 0.09)` lowers its door-side skirt from 0.37 m to 0.28 m (the far side rises to 0.376 m, the wheels
  stay on the road). Without `busx=1`, `kneel()` does nothing on it.
- Kneel tilts the body about the far-side wheel line, so the whole door side drops by the amount; the four wheels
  stay on the road (the GLB's wheels hang under the body, so `pose()` puts them back each time). It is a held pose
  set before `pose_bus()`, not an animated air-suspension move (call `kneel()` with a changing amount per frame if a
  shot needs to see it go down).
- The cabin is not this module's: the driver is still the kit's simple figure and the partition blocks by the front
  door are the kit's. `seats=1` (cabin.py) works with `busx=1`.
- Front wheels do not steer (the pose has no argument for it).
- The destination display is a pattern, not text: it never shows a line or a place.
- The lamps glow but light nothing themselves (`emission_sampling = NONE`); the kit's spot lamps do, as before.

## Hooks in shared files (all guarded, six lines)
- `look.py`, end of `glb_bus()`: `if float(kit.K.get('busx', 0)) >= 1:` / `import busx; busx.upgrade(B)`
- `look.py`, end of `pose_glb_bus()`: `if B.get('busx'):` / `import busx; busx.pose(B, door, door2)`
- `kit.py`, end of `pose_bus()` (box bus path): `if B.get('kneel'):` / `import busx; busx.pose(B, door, door2)`

## Cost (measured 22 Dec 2026, CPU, 540x960, 24 samples, night stop scene, one person)
- Triangles of the bus: 21,260 before, 39,838 with `busx=1`; with `seats=1` 81,626 before, 100,204 after (both pairs
  counted in the check, 23 Dec).
- Render time: front three-quarter 28.2 / 27.6 s off against 24.1 / 29.7 s on; front door at 2 m 37.7 / 39.7 s off
  against 42.6 / 41.1 s on (about +8 %). The machine was shared while timing, so read these as rough. On the PC's GPU (31 Dec 2026, 256 samples, four stills):
  +7 to +12 %, day and night (`test/kit_vehicles_timing_pc_2026-12-31.md`).
- The check (23 Dec, same box, off and on alternated inside one run, 540x960, 24 samples): night, front door at 2 m
  with a person 33.1 / 45.4 s off against 33.7 / 48.3 s on (+2 to +6 %); night, whole door side 32.1 / 30.0 against
  24.8 / 34.5 s (noise); day, middle door closed 32.1 / 30.6 against 37.5 / 32.0 s (+5 to +17 %); day, rear
  three-quarter 25.3 / 25.3 against 29.8 / 32.4 s (+18 to +28 %). By day a view with much side glass costs more than
  the +15 % the brief aims for: the old panes were near-black, the new ones show the cabin. Measure on the PC.
- No volumes, no subdivision, no texture files, no new light objects: the door header strip and all lamps are emissive
  surfaces that are not sampled as lights.

## Test scene
```
/home/user/tools/bl.sh pipeline3d/blender/test/busx_test.py -- <out dir> <views> <day|night> <samples> busx=1 [door=0.5 seats=1 kneel=0.07 ...]
```
Views: `front34, side, door2m, rear34, long, rearhigh, doorlow, wheel, front, mid, far, offside` (or `all`). One
person stands at the front door for scale (`people=0`: none). `sig=1` writes a signature of the built scene instead of
rendering (objects, world matrices, mesh hashes, materials, lights): run it with `busx=0` on this branch and on
`origin/main` and compare the two files to see that the switch-off scene is unchanged. (The box bus signature differs
between two runs of the same code in the mesh hash of ten of the kit's own sphere objects, `b_hl` and `b_sil`; compare
everything else.) `chk=1` prints the clear door widths, the outer box, wheels, sill and triangles; `box=1` builds the
kit box bus instead.

## Glass and the doubled driver (23 Dec 2026)
The kit's `bus_glass` is one sheet shaded as solid glass, so it bends the view and a driver can show twice from
outside (found on Reel 22; its fix is `thin_glass()` in that Reel's `shots.py`). With `busx=1` those panes are hidden
and the new panes are thin sheets that do not bend the view, so the driver shows once and `thin_glass()` is not
needed. Checked from the front and the front three-quarter by day, switch off against on.

## The white partition behind the side glass (31 Dec 2026)
The kit bus has a white partition panel inside, by the rear door. Behind the kit's dark glass it hardly shows. Through
the `busx=1` glass it is a bright white slab in night shots from the side or the rear three-quarter. It is a kit part,
not a new one, and nothing here recolours it: a video that shows that side at night should look at a still first.
