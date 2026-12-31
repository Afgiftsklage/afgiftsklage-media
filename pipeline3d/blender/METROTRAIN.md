# metrotrain.py: the better metro train and carriage (opt-in)

Built 22 Dec 2026 after the note that the vehicles look cheapest ("box train, slab doors"). It replaces the two
things `metro.py` builds for a metro Reel, and only when the switch is on:

| kit (`metro.py`) | with `metrox=1` (`metrotrain.py`) |
|---|---|
| `build_train`: a bevelled box per car, a flat black window strip, slab doors on a flat dark panel | a profiled body with a curved roof, a glossy dark window band with real tinted glass and a lit saloon behind it (side benches, poles, grab rails with loops, ceiling light strips), two outside-hung sliding doors per side with tall windows in rubber gaskets and a real doorway behind them, door sills that close the gap to the platform, an open walk-through bellows between the cars, bogies and underfloor boxes, a driverless front with a big dark windscreen and low lamp bars (white at the front, red at the back) |
| `build_carriage`: a floor, a wall with a black strip, box benches, three poles, no ceiling | the same floor, seat line, poles and rail, plus a far wall with four windows (the tunnel and its lights pass outside), moulded seats with cloth pads, a ceiling over the far half with a light strip and vents, hanging loops, a door bay with shut doors at each end of the seats, end walls with an open gangway, a dim dot display, panel seams |

Generic on purpose, like `metro.py`: no Metro look (no white train, no yellow front, no M sign, no station names), no
logo, no fleet number, no readable text (the displays are rows of dim amber dots). The default colours are the kit's
graphite body, lighter graphite doors, teal stripe and blue seats.

## The switch
`metrox=1` on the command line (it lands in `kit.K`), or `kit.K['metrox'] = 1` in the scene before the set is built.
Off by default: without it nothing of this module is imported and the kit builds exactly what it built before.

Hooks in shared files (all of them):
- `metro.py`: `METROX_SKIP = ('RTrain',)`; two lines at the top of `build_train` (hand over when `metrox >= 1`, unless
  the name is in `METROX_SKIP` or `rail.py`'s regional recolour is active: the regional train is `train.py`'s job);
  two lines at the top of `build_carriage`.
- `longform/lkit.py`: one line at the top of `open_rail_doors` (`if T.get('metrox'): return T`): the new train has
  real doorways, so the boolean cut and its lining boxes are skipped.

`metro.pose_train`, `lkit.pose_train` and `lkit.pose_metro_car` are untouched and work on both.
`train.py` (the regional train) is in this branch unchanged from commit e419db4; this module imports its mesh
builder, its procedural shaders and its bogie and adds nothing to it.

A scene can also call the module directly: `metrotrain.build_train(name, cars=2, origin=None, **style)`,
`metrotrain.pose_train(T, x, door)`, `metrotrain.build_carriage(IO, **style)`.

## What does not move (measured by `test/metro_train_check.py`)
Train:
- the root sits at `metro.SO`, car 1 centred on x = 0, front to +x, next cars at -12.4 m, platform on the -y side
- `T['doors']` is the same list in the same order: `(left leaf, right leaf, door x)` at x = -3.4, 3.4, -15.8, -9.0;
  the leaves hang on the root and are placed by `location.x` exactly as the kit's (door x -+ 0.33, sliding 0.62 m)
- clear opening with open doors 1.24 m (as the kit), centred on the door x; doorway 2.02 m high
- car floor at z = 0.05 from the sill at the platform edge inwards; the space 1.2 m wide, 1.5 m deep and 1.9 m high
  behind every platform-side door is empty (no pole, screen or seat), so a figure staged to walk in still fits
- the body stays between y = -1.47 and 1.47 (platform edge at -1.55); wheels stand on the hall's rails

Carriage:
- root at `IO`, `C['shake']` on it, `C['tdash']` = eight tunnel lights on the root at y 2.6, z 1.6
- floor top 0.45; seat top 0.87 along the kit's four benches (x -4.7..4.7, seat front edge y 0.60); the seat back is
  not in front of the kit's (y 1.02); nothing above the seats up to 1.95; bench ends no higher than the seat
- poles at x -2.4, 0, 2.4 on the centre line, floor to 2.75, radius 0.035 as the kit's (style key `pole_r`; 0.03 reads slimmer,
  but a hand placed on the kit pole's surface then floats 5 mm)
- overhead rail at y 0.4, z 2.65 (radius 0.02, the kit's was a 4 cm square bar); the loops hang from it down to 2.40
- the low near wall is the kit's size; nothing else stands on the camera side

What is different on purpose:
- the roof is 2.72 m above the platform (pods to 2.86), the kit box was 3.05: a metro car is lower
- the train is 0.3 m longer at the front (rounded nose) and 0.7 m at the back
- the carriage is 13.2 m long instead of 10: the door bays sit where the kit had its end walls (x = -+5.0), and the new
  end walls are at -+6.6. A camera that stood outside the old end wall looking along the car now stands in a door bay.
- the carriage has a ceiling at z 2.75 from the far wall to y = -0.35. A camera above 2.75 looking down from the
  far half sees the roof; from the camera side (y < -0.35) every angle is open as before.
- carriage light: the kit had one 480 W panel straight overhead; the ceiling would block it, so there is a 310 W
  light under the ceiling (shadows), a 260 W soft light through the open side (shadows) and the kit's 140 W cool fill.
  Faces come out about as bright as before; compare the stills before switching an approved shot.
- the kit train's 220 W inside light had no shadows and lit the platform through the body; the new one (260 W per car,
  shadows on) only leaves through the glass and the open doors, so the platform in front of a shut train is a little
  darker and an open door throws a pool of warm light.

## Style keys (keyword arguments; defaults are the kit's colours)
`body` `door` `stripe` `band` `skirt` `roof` `liner` `liner2` `seat` `shell` `floor` `contrast` `pole` (hex colours),
`glass` and `wind` (tint of the side windows and the windscreen), `wind_rough` (how soft the windscreen mirrors the
hall lights: 0.25; at 0.01 the light tubes show as hard white slabs on the curved glass), `light` (interior light colour), `light_w` (watt per
car), `strip` (glow of the ceiling strips), `head_w` (the beam on the track ahead, 0 = no light), `grime` (0 = clean),
`pole_r`, `car_w` / `car_open_w` / `car_fill_w` (the carriage's three lights).

## Limits
- Two doors per side per car at the kit's places; a third door would shrink the windows on a 12 m car.
- The far-side doors of the train and the carriage's doors do not open.
- The windscreen is tinted see-through glass with a soft sheen: from the front the lit saloon shows faintly behind it.
- The tunnel outside the carriage is a still wall with cable runs that takes no light (a dim backdrop, so it shows no
  shadow or light pool, and the track bed under the open side is plain dark); only the lights move (as in the kit).
- Not checked against the Reels on their own branches (7, 9, 19, 23, 27): anything there that reaches into the kit
  train's parts by name (`tr_body`, `tr_dgap`, ...) finds nothing with the switch on.
- Budget: about 75,000 triangles for a two-car train (37,000 per car) and 17,000 for the carriage (shared mesh data for everything that
  repeats), no modifiers, no volumes, no texture files, three lights on the train (two area, one spot), three on the
  carriage. The glowing strips, lamps and displays show to the camera (also through glass and in reflections) but
  light nothing, so they add no noise; the area lights do the lighting.
- Render time is NOT within the kit's +15 % aim, and the carriage cannot be. Measured by the checker on the cloud CPU
  (540 x 960, 32 and 48 samples, the kit and the new set rendered in turn inside one process; CPU seconds, because
  other jobs share the box, and the runs still spread by about 10 %):
  - seated passenger in the carriage: kit 76-80 s, new 112-137 s, that is +43 to +63 % (as first built, with a lit
    tunnel: +64 to +79 %). The tunnel outside the windows is now an unlit backdrop where light paths end.
  - where the rest goes: switching off, one at a time, the shadows of both lights, the window glass, all gloss, the
    procedural shaders or the tunnel lights changed the time by less than the spread. The cost is the room itself:
    in the kit's frame a third of the pixels are sky and bounced light escapes at once; in the new one every pixel
    ends on a lit surface under a ceiling. With no bounce light at all off the carriage (walls and ceiling hidden
    from diffuse rays, not adopted: the ceiling goes dark and blue) the same frame still costs +22 %.
  - open door from the platform (24 samples, two pairs): kit 80 and 86 s, new 97 and 99 s, that is +16 to +20 %
    (the builder's single pair: +19 %).
  On the PC's GPU (31 Dec 2026, 256 samples): open door from the platform 15.4 against 18.6 s (+21 %), seated inside
  the carriage 9.4 against 15.1 s (+61 %). One still each: time a real shot before a full render.
- Faces in the carriage come out brighter than in the kit carriage, not equal: in the seated still the face reads 160
  against 138 (8-bit), the hands 162 against 149, the shirt 72 against 60. For an approved shot that must match, call
  `metrotrain.build_carriage(IO, car_w=..., car_open_w=...)` with both about a quarter lower and compare.
- A one-car train (`cars=1`) has a closed rear panel and no tail lamps; the kit's trains are two cars.

## Test
```
/home/user/tools/bl.sh pipeline3d/blender/test/metro_train_check.py                      # the measurements above, exits 1 on a failure
/home/user/tools/bl.sh pipeline3d/blender/test/metro_train_test.py -- 50 48 all metrox=1 # stills from a rider's angles
/home/user/tools/bl.sh pipeline3d/blender/test/metro_train_test.py -- 50 48 all metrox=0 # the same with the kit
```
Add `people=1` for a woman on the platform and a man on a seat, `dump=1` for `scene.json` (every object, material and
light: the proof that `metrox=0` builds what the kit built before). On the PC run the same script with
`blender -b --python`.
