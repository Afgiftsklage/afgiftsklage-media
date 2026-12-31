# stations.py: better station surroundings (opt-in)

Built 22 Dec 2026 after Mads asked for the train, bus, metro and "the environment" to look better. This module is
the two places where rail passengers stand and wait: the open-air platform (`rail.build_halt()`) and the underground
metro hall (`metro.build_station()`). The trains, the street, the bus stop and the machines are other modules.

## Switches (both off by default)

| switch | what it does |
| --- | --- |
| `haltx=1` | the open-air platform as a real Danish country halt (today's composition, upgraded) |
| `haltx=2` | the same dressed as a town station: canopy, empty name-sign frame, clock, far platform, station building |
| `stationx=1` | the metro hall as a real, modern underground station |

Put the key on the command line like any other look key (`... look=1 haltx=1`) or set `kit.K['haltx'] = 1` before the
set is built. Without the key `rail.py` and `metro.py` build exactly what they always built and `stations.py` is not
imported. The switches are meant for `look=1` (Cycles); all materials are tagged `afk_pro`, so `look.py` leaves them alone.

Hooks in shared files (two lines each, nothing else touched):

    rail.py,  end of build_halt():     if K.get('haltx', 0) >= 1: import stations; stations.upgrade_halt(st)
    metro.py, end of build_station():  if K.get('stationx', 0) >= 1: import stations; stations.upgrade_station(st)

## How it works

The kit's set is built first, then upgraded in place under the same root empty:

- box parts that get a better stand-in are **hidden** (`hide_render` + `hide_viewport`), never deleted or renamed, so a
  Reel that looks them up by name (`h_plat`, `h_tree...`, `st_...`) still finds them;
- surfaces that stay (grass, fields, ramps, the white edge line, the hall's walls, ceiling and edge strip) get a
  procedural material on the same mesh;
- new parts are a handful of merged meshes named `hx_*` (halt) and `mh_*` (hall; `sx_` belongs to streets.py).

The module has its own random generator, so the kit's global `random` stream (tree places, anything a Reel draws
afterwards) is identical with the switch on and off.

## What does not move

Open-air platform (all relative to the halt's root, `PLAT_Y = -1.55`):

- platform top z = 0 over the same footprint (x -30..30, y PLAT_Y-5..PLAT_Y), the edge at y = PLAT_Y (nothing sticks out
  past it: the coping nose is flush and the wall under it steps 10 cm back), the kit's white line object (`h_edge`);
- track centre y = 0, rail head z = -0.77, gauge +-0.72;
- shelter: roof footprint 4.2 x 1.9 at (-6.5, PLAT_Y-3.9), top 2.6 m, posts on the back line, bench in the same place
  with the seat top at z = 0.60 (new: a low back rest behind the seat, and two half-depth glass ends at x = -8.53 and -4.47);
- lamp posts at x = -24, -12, 0, 12, 24, y = PLAT_Y-4.6; fence on y = PLAT_Y-4.95; hedge on the kit's line;
- every kit tree keeps its root empty (same name and place); the new tree hangs under it, so `lkit.set_rail()`'s
  "move the near trees 12 m back" still works.
- New things on the platform stand behind y = PLAT_Y-4.05 (2.5 m free along the edge everywhere): a litter bin at
  (-9.15, PLAT_Y-4.55) and, in town dress, the canopy columns on y = PLAT_Y-4.7 at x = -15, -9, -3, 3, 9, 15. The sign
  frame and the clock hang above 2.4 m. Reel 21's marks (her path, the queue, the waiting people, the machine at
  (-2.7, -5.6)) are clear of all of them: the column at x = -3 stands 0.28 m behind the machine's back.
- Trees are left out where the new buildings stand and on the second track.
- Behind the platform (off it, beyond the fence): country dress has a bike shelter on a paved yard at x -20.5..-12.5;
  town dress has a brick station building at x -31..-11, y PLAT_Y-18.5..PLAT_Y-10. In town dress the clock hangs from
  the canopy at (-11.5, PLAT_Y-2.3), underside about 2.4 m.

Measured with the test scene's `check` flag: platform top z = 0.0, edge y = -1.55, same footprint; no new vertex in
the 2.5 m strip along the edge below 2.4 m and none in the train's way (y PLAT_Y..1.5, rail to 4.2 m, the whole length
of the set); the lowest thing hanging over that strip is 2.42 m up (town dress; nothing
in country dress); nearest new part to Reel 21's marks: 0.45 m (a canopy column base behind the machine), 1.5 m from
the first place in the queue, 2.3 m or more from everyone else.

Metro hall (relative to the station's root):

- platform top z = 0 (x -40..40, y PLAT_Y-7..PLAT_Y), the edge at y = PLAT_Y (flush nose, a 45 cm refuge under it), the
  kit's edge strip (`st_edge`); rail head z = -0.97; far ledge top z = 0; walls and ceiling where they were;
- columns at x = -20, -10, 0, 10, 20, y = PLAT_Y-4.6: now round, radius 0.30, inside the kit's 0.6 m square;
- benches at (x+2.2, PLAT_Y-6.3): same footprint 1.8 x 0.5, seat top z = 0.455;
- **every kit light is untouched** (the people are lit as before). Added light is emissive only: the continuous light
  lines give the same light per metre of hall as the kit's tubes did.
- New things on the platform: bins by the back wall at (x-1.6, PLAT_Y-6.6), a help point at (-4.6, PLAT_Y-6.74), flat
  poster frames and trims on the walls (under 4 cm). Hanging sign boxes at x = -14, 6, 26 (y PLAT_Y-3.6..-1.2) and the
  clock at x = -4 start 2.62 m up. The hall now ends in walls at x = +-40 (with a way out and a service door) and
  a portal over the track; the train passes through the portal (opening y PLAT_Y..1.7, up to z = 3.6).
  Measured: platform top z = 0.0, edge y = -1.55; nothing new in the 2.5 m edge strip except the end walls themselves
  (their cladding and door frame, the last 3 cm at x = +-40); lowest hanging thing over the strip 2.6 m; no new vertex in the train's way (y PLAT_Y..1.5, rail to 3.55 m); the tunnel's
  cable trays sit at y >= 1.56 on the far wall (a train wider than +-1.5 m from the track centre would touch them).

## Style keys

`stations.HALT` and `stations.HALL` hold the defaults; change them before the set is built, or pass keywords to
`upgrade_halt(st, ...)` / `upgrade_station(st, ...)` if you call them yourself.

    import stations
    stations.HALT['dress'] = 'town'         # 'country' (default) | 'town'; haltx=2 on the command line also means town
    stations.HALT['far'] = 'verge'          # across the second track: 'verge' (fence, shrubs, fields) | 'platform' | None = by dress
    stations.HALT['track2'] = 4.3           # centre of the second track; None = single track
    stations.HALT['canopy'] = (-17, 17)     # canopy from x0 to x1; None = by dress
    stations.HALT['sign'] = (-6.0, -2.45, 2.72)   # where the empty name-sign frame hangs
    # colours: slab, slab2, grout, coping, tactile, line, steel, galv, wood, roof, soffit, brick, render, rooftile, leaf
    stations.HALL['wall'] = '#2f5f63'       # the kit's teal and pale band are the defaults: wall, wall2
    # floor, floor2, grout, coping, tactile, steel, dark, column, bench; tunnel = metres of tunnel beyond each end wall

## Helpers a Reel can call

- `stations.canopy(st, x0=-17, x1=17, col_y=PLAT_Y-4.7, front_y=PLAT_Y-0.8, back_y=PLAT_Y-5.05, z=3.15, rise=0.25, bay=6, power=0)`
  builds the canopy on its own (columns on concrete bases, tapered cantilever beams, purlins, a pale panelled soffit
  with flush light panels, a dark roof skin, fascia, rear gutter, down pipes). `power` > 0 adds one real area light per
  bay (watts) for dusk and night. Returns `{'root', 'soffit_z', 'lamps', 'lights', 'columns'}`.
- `stations.name_sign(st, loc=(-6.0, PLAT_Y-0.9, 2.72), w=2.2, h=0.35, top=None)` builds an empty sign frame (box, rim,
  two hangers) and returns `{'loc', 'rot', 'size'}` for the Reel's own image plane with the station name. In town
  dress one is already hung at `HALT['sign']` (`stations.X['sign']` holds its plane data). No text is ever built here.
- `stations.clock(st, loc, r, top)` a clock with hour marks and hands, no digits.
- `stations.dusk(st, k=1.0)` evening: lenses and light panels turn up, every platform lamp gets a real spot light, the
  shelters and the canopy panels a small area light. Call it once after the set is built; by day nothing is lit by them.

Adopting it in Reel 21 (which dresses the halt itself): run with `haltx=2`, drop the Reel's own canopy block
(`h_cpost`, `h_canopy`, `h_cedge`, `h_clamp`, `st_signb`) and the `h_plat` material swap (the kit slab is hidden now),
and keep `img_plane('st_sign', 2.2, 0.35, ...)` exactly where it is: it lands in the frame.

## Limits and things to know

- The day sky is still `look.py`'s city photo. Tree belts close the view across the tracks, but along the line a tall
  block of the photo can stand over a "country" halt; turn the photo with `dhdri_rot=<degrees>` until open sky is there.
- Trees are clusters of small leaf blobs with see-through edges, good from about 8 m; they are not close-up trees.
- The far platform (`far='platform'`) is solid from y = 5.85: a camera placed across the tracks must stand on it
  (z > 0) or between the tracks.
- The hall's end walls are at x = +-40. A shot that parked the camera or a figure beyond that must move inside.
- The kit's fence was a solid 1 m wall; the new one is a mesh you can see through (the hedge is behind it).
- `stations.X` remembers the last halt built (materials, lamp points, the sign frame) and `stations.XS` the last hall; `dusk()` works on the last halt.

## Cost (measured 22-23 Dec 2026, cloud box, CPU, 540x960, 32 samples, same view and flags off and on)

| set | triangles drawn off -> on | unique mesh triangles on | lights off -> on |
| --- | --- | --- | --- |
| open-air platform, country | 75,280 -> 489,538 | 63,812 | 0 -> 0 (day) |
| open-air platform, town | 75,280 -> 453,391 | 79,042 | 0 -> 0 (day) |
| metro hall | 2,324 -> 28,688 | 28,688 | 14 -> 14 |

Most drawn triangles outdoors are instanced trees (one mesh, many places), so memory stays small.

Render time is **above** the kit's "+15 %" aim (seconds per still, off -> on):

| shot | off | on | |
| --- | --- | --- | --- |
| platform, town dress, Reel 21's camera, train + 2 people | 52.1 | 63..69 | +21..32 % |
| platform, town dress, along under the canopy, train + 2 people | 48.0 | 57..63 | +19..31 % |
| platform, country, person at the edge, train | 34.9 | 44.5 | +28 % |
| platform, country, low along the edge, train | 30.6 | 37.5 | +23 % |
| platform, country, empty, along / shelter | 20.3 / 33.4 | 23.7 / 40.8 | +17 / +22 % |
| platform, country, empty, straight across the tracks | 14.4 | 37.5 | +160 % (the old view was a flat lawn) |
| hall, along / person at the edge / back wall, train + 2 people | 54.6 / 53.7 / 61.9 | 76.6 / 66.4 / 68.9 | +40 / +24 / +11 % |
| hall, empty, across / towards the end | 47.9 / 31.3 | 62.6 / 74.4 | +31 / +138 % (the old end was an empty void) |

The box was shared and loaded (the same still varied by 10 % between runs), so take the numbers as rough and time one
real shot on the PC's GPU before a full render. Measured there on 31 Dec 2026 (256 samples, two stills each,
`test/kit_vehicles_timing_pc_2026-12-31.md`): town station `haltx=2` against Reel 21's own dressing 12.7 to 18.4 s and
9.6 to 17.2 s (+45 and +79 %), hall 16.5 to 19.8 s and 14.6 to 19.0 s (+20 and +30 %). If a shot is too slow: `stations.HALT['far'] = None` and fewer trees
help outdoors; in the hall the cost is the glossy tiles, the long light lines and the lit tunnel.

`stations.dusk()` and the far platform have been built and rendered once each, not tuned. `dusk(st, 1.0)` is far too
bright under a day sky; the test scene uses `dusk(st, 0.35)`. Start there and set `k` by eye for the Reel's own evening.

## Checked 23 Dec 2026 (a second agent; measured unless it says otherwise)

- **Names.** The hall's objects and materials are `mh_*` (`sx_` is `streets.py`'s prefix).
- **Switch off.** The scene signature (every object, transform, mesh, material, light) built through `lkit.set_rail()` /
  `lkit.set_metro()` is identical to a clean `git archive origin/main`: halt 1143 objects / 89 materials, hall 578 / 69.
- **Trains moving through** (triangle-against-triangle test of the posed train against every new part, 23 poses at the
  halt from x -250 to +250 and 34 in the hall from -150 to +150, doors shut / half / open at the stop):
  the kit rail train, the new regional train (`train.py`: body and steps to y +-1.532, roof gear to z 3.39), the kit
  metro train and the new metro train (`metrotrain.py`: y +-1.468, z 2.86) touch nothing new at the platform, under the
  canopy, on the second track (y 4.3) or in the portal. Room to spare, sides and roof: kit trains 0.2..0.3 m; new metro
  train 0.10..0.15 m in the portal and tunnel; new regional train 0.03..0.06 m at the platform edge (its own door steps
  reach to 1.8 cm from the edge, exactly as on the kit's platform: the edge has not moved).
  Two limits: the tunnel ends in a black wall 60 m beyond each end wall (x = +-100): start a metro train at |x| <= 80 or
  out of sight, or raise `stations.HALL['tunnel']`. The far tree line crosses the track at x = +-198: start a train at
  the halt at |x| <= 160.
- **Reel 21's marks** (the only scene that builds either set: `reels/21-billetten-foerst` on its branch). The ticket
  machine (`props.ticket_machine` at (-2.7, -5.6), box x -3.11..-2.29, y -5.88..-5.15) clears the canopy column base
  behind it by 0.16 m (the Reel's own canopy post at (-3, -5.45) stood inside the machine). Under the designed canopy the
  people at the Reel's marks render a little darker than under the Reel's own slab (face about -7 %, sweater about -18 %
  in display values at the opening camera): the canopy is deeper and its lamps only glow by day. Lift the exposure a
  little or give the canopy lamps some power (`canopy(power=...)`, not tried by day) if the shot needs it.
- **Light.** By day no light is added. `dusk()` lights are below the soffits, point down and cast shadows.
- **Render time.** Far scenery (the street of houses, belts, horizon trees, the tree line, farms) is skipped by diffuse
  bounce rays (`_bg()`): the lens, mirrors and shadows still see it, the picture changes by about 1 %, and the people
  under the canopy get a little of their sky light back. Measured with the set switched between its off and on state
  inside one Blender process, alternating, 540x960, 32 samples, CPU, two people and the kit train:
  Reel 21's opening camera, town dress: off 49.9 / 45.4 s, on 49.7 / 49.3 s = +4 % (0..+9 %); the same before `_bg()`:
  55.2 / 52.9 s = +13 % (+11..+17 %). Hall, person at the edge: off 50.5 / 50.9 / 50.0 s, on 57.2 / 58.4 / 58.3 s =
  +15 % (+13..+17 %). Separate runs on the shared box differed by up to 40 % from load alone, so the table above is rough.
  In the Reel 21 camera the far platform and the houses are hidden by the train but still cost about 10 % of the frame
  (in-process, hidden against shown); `stations.HALT['far'] = 'verge'` is the knob if a shot never sees across the tracks.
- **Trees.** The spruce is a tree of drooping whorls (was stacked cones) and the narrow tree one column of foliage; every
  tree stands exactly where it stood. The broad-leaved belt trees are still clusters of balls from 20..50 m.
- **Sky.** `dhdri_rot=240` puts park trees and a low skyline behind a camera that looks along the platform towards -x
  (the tower block is gone); 120 shows bigger blocks. A camera looking towards +x already sees trees at 0. No turn
  clears every direction, and no plausible tree hides a tower block, so pick the turn per shot.
- **Triangles drawn** after these changes: country 492,730 (64,040 unique), town dress 456,754 (79,270 unique), hall 28,664.

## Test scene

    cd pipeline3d/blender/test
    python stations_test.py -- halt on 50 32 <outdir> along across person back        # country halt
    python stations_test.py -- halt on 50 32 <outdir> r21 along town people           # town dress, two people
    python stations_test.py -- halt off 50 32 <outdir> r21 along town people          # Reel 21's own dressing, for comparison
    python stations_test.py -- hall on 50 32 <outdir> along across person end people
    python stations_test.py -- halt off 50 8 <outdir> audit                           # scene signature (no render)

Views, flags and what it prints are in the header of `stations_test.py`. On the cloud box run it through
`/home/user/tools/bl.sh`.
