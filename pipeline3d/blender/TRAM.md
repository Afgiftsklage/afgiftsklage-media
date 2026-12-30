# tram.py: a low-floor city tram (opt-in)

Built 29 Dec 2026 for Reel 28 (Ankenævnet 26-0362, Odense Letbane). Nothing imports it by itself, and it changes nothing
in `metrotrain.py`: it loads its own copy of that module and gives the copy a tram's proportions.

```python
import tram
T = tram.build_tram('TramA', (0, y, platform_top_z), livery='odense_letbane')   # company colours: livery.TRAMS
tram.pose_train(T, x, door)        # x along the track, door 0 shut .. 1 open (metro.pose_train works too)
tram.face_other_way(T)             # the platform on its +y side: the opposite track
tram.track(x0, x1, y, z)           # grooved rails, z = the rail head
C = tram.build_carriage(IO, livery='odense_letbane')     # the cut-open inside, the day outside instead of a tunnel
```

- Three parts, 34 m, six double doors on the platform side at x -2.95, 2.95, -13.95, -8.05, -24.95, -19.05 (`T['doors']`).
- The root sits on the platform top. The rail head is 0.30 m lower (`tram.PLATFORM_H`), the platform edge 1.55 m from the
  middle of the track, the contact wire at 5.1 m (`tram.WIRE_Z`, the wire itself is the scene's job).
- `T['mid']` = the tram's middle, counted from the root (the root is under the first part).
- Needs a bright sky (look=1 by day): the lamps inside are set low for daylight. For night pass `light_w=260, strip=6`.
- Generic shape, no logo, name, number or line sign (LIVERY.md). Use a company's colours only when the case is about it.
- Options for `build_tram`, both off by default (30 Dec 2026, after photos of the trams in Odense): `marker='#e2442c'` puts a small
  plain tag beside the top of every door; `front='frame'` runs the body colour up as a slanted post on each side of a dark
  windscreen, with a dark hood over it and a dark band with round lamps under it. Still our own shape, no logo or number.
- `odense_letbane` is ivory (`#ece7d9`) since 30 Dec 2026; it was a cold white before.
- `build_carriage` keeps the measures of `metrotrain.build_carriage` (floor 0.45, seat top 0.87, poles at x -2.4, 0, 2.4).

Check without a render: `~/bpyenv/bin/python pipeline3d/blender/test/tram_check.py` (exit 1 on a fault).
Not tried yet: a trial on the PC's GPU, a look at night, people walking in through a door.
