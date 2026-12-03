# The asset kit: models built in Blender, used in three.js

Models that many Reels need (bus, metro, train, stop, card reader, phone, figures) are built once in Blender by
script, with rounded edges, real materials and baked soft shading, and saved as GLB files. The cloud pipeline
(three.js inside Remotion, see [reels/16-fem-billetter/METHOD.md](../../reels/16-fem-billetter/METHOD.md)) loads
them directly. The Reel still renders in the cloud in about ten minutes, and every Reel shares one look.

Nothing here copies a real company: no logos, no liveries, no uniforms. The bus is plain yellow.

## What is in the folder

| Path | What |
|---|---|
| `public/kit/*.glb` | The finished models. This is what a Reel uses. |
| `src/kit.tsx` | The helper a Reel imports: loading, `<Bus>`, `<Stop>`, `<Person>`, `<Phone>`, `<Reader>`, `<Trainset>`, `<Platform>`, sign textures, daylight and reflections. |
| `install.sh` | Copies the models and the helper into a Reel. |
| `build/akit.py` | Shared Blender helpers: shapes, materials, baking, export. |
| `build/<asset>.py` | One script per model. Run it to rebuild that GLB. |
| `src/Demo.tsx`, `stills.mjs`, `sheet.sh` | A small Remotion project that shows every model from set angles. Use it to check a model in the real renderer. |
| `preview/` | Contact sheets made with the demo. |

## Use the kit in a Reel

```bash
pipeline3d/assets/install.sh reels/NN-name/remotion      # after npm ci; run again when the kit changes
```

That puts the GLB files in `remotion/public/kit/` and the helper in `remotion/src/kit.tsx`. Both copies are ignored
by git, so the kit has one home (this folder).

```tsx
import { Bus, KitEnv, DayLight, lineSign } from './kit';

const sign = React.useMemo(() => lineSign('7A'), []);          // made once, not every frame

<KitEnv mode="day" />                 {/* a sky made in code, so paint and glass have something to reflect */}
<DayLight sun={[8, 14, 9]} />         {/* sky fill + one sun with a shadow */}
<Bus x={busX} travel={busX - startX}  {/* travel = metres driven: turns the wheels */}
     doors={{ front: open }}          {/* 0 closed .. 1 open */}
     sign={sign} />
```

Everything is still a pure function of time: the files hold no animation. `kit.tsx` sets doors, wheels, lights,
colours and screen textures from the props on every frame, so single frames and pieces can be rendered on their own
exactly as before.

## The models

| File | What | Size | Triangles |
|---|---|---|---|
| `bus.glb` | City bus, plain yellow, with interior and a seated driver | 1.1 MB | 21,000 |
| `stop.glb` | Bus stop: pavement with kerb, glass shelter, stop pole, bin, tree | 0.3 MB | 3,900 |
| `person.glb` | The game-piece figure with switchable accessories (passenger and ticket inspector) | 0.4 MB | 9,800 with everything on |
| `phone.glb` | Smartphone with a screen panel | 0.04 MB | 800 |
| `reader.glb` | Card reader on a stand, with a light ring and a small screen | 0.08 MB | 1,200 |
| `metro.glb`, `metro_mid.glb` | Driverless metro: end car and middle car | 0.7 MB each | 7,400 |
| `train.glb`, `train_mid.glb` | Regional / S-style train: end car and middle car | 1.0 MB each | 12,000 |
| `platform.glb` | Platform with one track, bench, lamps, station sign | 0.4 MB | 4,600 |
| `dog.glb` | A small sitting dog in the toy style of the figures (head and tail move, collar with an ID tag) | 0.66 MB | 21,800 |
| `dogbag.glb` | A soft carrier bag for the dog: mesh windows, a blanket inside, a top flap with a head opening | 0.16 MB | 2,300 |

Previews of each are in [`preview/`](preview/); [`preview/overview.jpg`](preview/overview.jpg) shows the whole kit.

![The kit](preview/overview.jpg)

### The bus (`bus.glb`)

10.4 m long, 2.55 m wide, 3.0 m high. Front is +X, the doors are on +Z, the origin is on the road under the middle.

| Prop of `<Bus>` | What it does |
|---|---|
| `x`, `y`, `z`, `heading` | Where it is and which way it points (heading in radians around the vertical axis). |
| `travel` | Metres driven. Turns the wheels the right amount. |
| `doors` | `0..1` for both doors, or `{ front, mid }`. The leaves fold inwards. |
| `color` | Paint colour. Default yellow `#f4bf12`; any colour works (`#2f6fd0` blue, `#1e7b87` petrol). |
| `sign`, `signSide`, `signRear`, `signLit` | A texture for the line signs (side and rear use `sign` unless given their own), and how brightly they shine. All three panels are 7.5:1, so a 960x128 canvas fits. |
| `head`, `tail`, `cabin`, `indicator` | Brightness of headlamps, tail lamps, the ceiling light strips and the indicators. |
| `lean`, `pitch` | The body rocking on its springs (radians). Wheels and shadow stay level. |
| `interior`, `driver`, `shadow` | Hide the seats (faster, for far shots), the seated driver, or the baked ground shadow. |
| children | Anything placed inside `<Bus>` rides along, in the bus's own coordinates. The floor is at `y = 0.40`; a figure in the front doorway stands at about `[4.15, 0.40, 0.55]`. |

Named parts, for anything the props do not cover (`useKit('bus')` or `<Asset name="bus" pose={(k) => ...} />`):
`chassis` (everything that rides on the springs), `body`, `interior`, `glass`, `driver`, `door_front_a/b`,
`door_mid_a/b`, `wheel_fl/fr/rl/rr`, `sign_front/side/rear`, `shadow`, `mount_reader`, `mount_driver`,
`mount_passenger`. Named materials: `paint`, `band` (the dark window band), `trim_dark`, `trim_black`, `glass`,
`seat`, `pole`, `light_head`, `light_tail`, `light_ind`, `light_cabin`, `sign`.

### The bus stop (`stop.glb`)

```tsx
<Bus ... />                                   {/* drives along X at z = 0 */}
<Stop z={1.45} sign={stopSign(['7A', '202A'])} />
```

The kerb face is at z = 0 of the stop and the pavement runs 4.2 m towards +Z, 16 m long. The pavement top is at
`y = 0.14`, so figures on it stand at `y = 0.14`. With the bus stopped at x = 0 its front door is at x = 4.15: the
stop pole stands just ahead of it (x = 5.4) and the shelter behind it (x = -4.6 to -0.6).

`shelter`, `pole`, `bin` and `tree` each have their pivot at their own base: move one with
`pose={(k) => { k.parts.shelter.position.x = -6; }}` or leave one out with `hide={['tree']}`.
`sign` goes on both faces of the stop flag, `poster` on the shelter's poster box, `timetable` on the pole.
`stopSign(lines)` draws a generic flag (a bus pictogram and line numbers on dark blue).

### People (`person.glb`)

```tsx
<Person x={1} z={2} color="#5fb0c4" wear={['backpack', 'beanie']} />
<Person x={2} z={2} inspector wear={['scanner']} turn={Math.PI / 2} />
```

The same game piece as the `Pawn` in Reel 16, same size (1.535 m) and the same acting props: `y` (hop height),
`squash`, `lean`, `leanX`, `turn`, `scale`. It can replace the Pawn one for one. Front is +Z at `turn = 0`.

- `color` is the body; the head has the same colour unless `headColor` is given.
- `wear`: `backpack`, `bag`, `scarf`, `beanie`, `headphones`, `hair_short`, `hair_long`. `colors={{ scarf: '#...' }}`
  re-tints any of them (`backpack`, `bag`, `scarf`, `beanie`, `hair`, `headphones`, `cap`).
- `inspector` makes it the ticket inspector: navy body, peaked cap, pale collar, a blank badge. `scanner` adds a
  hand-held device. It is a uniform and nobody's uniform: no company colours, no logo.
- The baked shadow under the figure stays on the ground and fades while it hops.
- For a crowd of hundreds, keep using a plain lathe pawn drawn in code: this figure is about 2,500 triangles bare.

### Phone and card reader (`phone.glb`, `reader.glb`)

```tsx
<Phone p={[0, 1.5, 1]} r={[0, 0.15, 0]} s={6} screen={appTexture} />
<Reader x={0} z={0} screen={readerTexture} ring="#35c27a" />
```

The phone is real size (74 x 152 mm), so give it a scale; its origin is its centre and the screen faces +Z. The
screen panel has rounded corners already and shows the texture exactly as drawn (not shaded by the scene).
The texture is 68 x 146 mm, so draw it about 408 x 876.

The reader is a generic graphite unit, not the look of any real system. `ring` is the colour of its light ring
(default teal for idle, `#35c27a` ok, `#ea4b3c` error), `ringPower` its brightness, `screen` a small display
(150 x 82 mm, draw about 300 x 164). `stand={false}` leaves only the head, with its pivot in the middle of its back,
to mount on a pole in the bus (`mount_reader`) or on a wall.

### Metro and train (`metro*.glb`, `train*.glb`) and the platform (`platform.glb`)

```tsx
<Platform sign={stationSign('Centrum St.')} />
<Trainset kind="metro" x={trainX} z={RAIL.metro.trackZ} doors={{ r: open }} sign={lineSign('M', 'Centrum')} />
```

- **Heights.** Rail vehicles and the platform put y = 0 at PLATFORM level, so figures on the platform stand at
  y = 0 like everywhere else. The car floor is at y = 0.06, the top of the rails at y = -0.95. A scene's ground
  plane therefore goes at about y = -1.2.
- **Platform.** Its edge is at z = 0, it runs 5 m towards +Z and is 26 m long (put two side by side for more).
  The track centre is at z = -1.6. Use `z={RAIL.train.trackZ}` (-1.6) for the train and `RAIL.metro.trackZ`
  (-1.45) for the narrower metro. `bench`, `lamp_a`, `lamp_b` and `sign` can be moved or hidden; `lamps` sets how
  bright the lamp heads are.
- **`<Trainset>`** builds a whole train: an end car in front (nose towards +X), middle cars, and an end car turned
  round at the back. `cars` sets the number (default 3 for metro, 4 for train). `x` is the middle of the train.
  `doors={{ r, l }}`: r is the +Z side (the platform side in the layout above). The leaves move out and slide apart.
- **`<RailCar kind mid?>`** is one car, if a shot needs only a part of the train. Children ride along.
- **Colours.** `color` (body), `accent` (the stripe) and `doorColor`. The metro is white with a teal stripe; the
  train is silver with a red stripe and red doors. Neither is any operator's livery.
- Metro car 13.0 m x 2.65 m, train car 18.6 m x 2.95 m. Door centres are at x = -3.25 / +3.25 (metro) and
  -5.2 / +5.2 (train) in the car's own space.

### The dog and its bag (`dog.glb`, `dogbag.glb`)

```tsx
<DogBag p={[0, 0.5, 0]} flap={0}>                       {/* flap 0 shut .. 1 open, hinged at the back */}
  <Dog p={[0, 0.06, 0.01]} s={0.9} hideTail shadow={false} head={[0.1, 0.3, 0]} />
</DogBag>
<Dog p={[1, 0, 0]} head={[pitch, yaw, roll]} wag={0.4} y={hop} squash={0.1} tag={0.6} />
```

- The dog is about 0.42 m tall sitting: a little larger than a real small dog, so it reads next to the 1.535 m figures.
  Front is +Z. `head` turns the head about the neck, `wag` swings the tail, `y`, `squash` and `lean` act like the
  figures', `tag` makes the collar tag glint (the dog's ID). Tint with `color` (coat).
- Inside the bag, place it at `[0, 0.06, 0.01]` with `s={0.9}`: then nothing pokes through the walls and, with the
  flap shut, only the head shows through the opening. Built by `build/dog.py` (overlapping blobs melted into one
  skin with a voxel remesh, so no creases) and `build/dogbag.py`. Demo: `DogWide`.

### Light

PBR paint, metal and glass look flat and black with only a hemisphere light: they need an environment to reflect.
`<KitEnv mode="day" | "overcast" | "dusk" | "night" />` builds a small sky in code (no image files) and sets it as
the scene's environment. Add it once per scene. `intensity` scales it. `<DayLight>` is a sky fill plus one sun with
a shadow sized for a street scene. Night scenes can keep their own spot lights, as in Reel 16, and add
`<KitEnv mode="night" intensity={0.5} />` for the reflections.

Each model carries a soft baked shadow on the ground (the node `shadow`), so it sits on the road even in a shot
without real-time shadows.

### Signs and screens

Sign and screen panels have UVs that fill 0..1 the same way a three.js `PlaneGeometry` does. Any `CanvasTexture`
goes on them the right way round, with no flipping. `lineSign('7A')` or `lineSign('7A', 'Centrum')` makes an amber
dot-matrix sign, `stopSign(['7A'])` a stop flag, `stationSign('Centrum St.')` a station board. Make them once with
`React.useMemo`, not every frame.

Two ways to put a texture on a panel: `screen(k, 'part', texture, lit)` for a display that shines by itself (shown
exactly as drawn), and `label(k, 'part', texture)` for a printed surface that the scene's light falls on.

## Rebuild or change a model

```bash
bash pipeline3d/setup-cloud.sh                               # once: Blender 5.3 as a Python module (~/bpyenv)
QUICK=1 ~/bpyenv/bin/python pipeline3d/assets/build/bus.py   # 6 s: rough shading, for checking shapes
~/bpyenv/bin/python pipeline3d/assets/build/bus.py           # about 2 min: full baked shading
cd pipeline3d/assets && npm ci && ./preview.sh BusWide preview/bus.jpg 0.5 1.9 2.5 3.5 5.5 6.5
pipeline3d/assets/build/build_all.sh                         # every model, about 15 min
```

Scripts: `bus.py`, `stop.py`, `person.py`, `phone.py`, `reader.py`, `rail.py` (metro and train, end and middle
cars: `rail.py metro end` builds one), `platform_track.py`, `dog.py`, `dogbag.py`. Demo compositions: `BusWide`, `StopWide`, `PeopleWide`,
`PropsWide`, `MetroWide`, `TrainWide`, `DogWide` (1600x1000, one camera angle per second) and `Bus` (1080x1920).

Look at the sheet, change numbers in the script, repeat. The whole loop runs in the cloud container: no PC, no GPU.

## How the models are made (and why)

- **Shapes by script.** Boxes and cylinders with bevelled edges, cut with exact booleans for windows, doors and wheel
  arches. Rounded edges catch a highlight, which is most of what makes a model look built and not drawn.
- **One grey shading texture per model.** Blender bakes ambient occlusion (how much sky each spot can see) into one
  texture. It darkens seams, wheel arches, the floor under the seats and the space under the roof. In the file it
  multiplies each material's own colour, so the colour can still be changed from code (`color="#2f6fd0"`).
- **Wheels are baked alone,** so their shading is the same all the way round and does not flicker when they turn.
- **Moving parts are separate nodes** with their pivot in the right place (door hinges, wheel centres).
- **No animation and no text in the files.** Text is drawn in code and put on the sign panels, so a wording change
  never needs Blender.
- **Small files.** JPEG shading texture, no extra compression step that would need a decoder in the browser.

## Conventions for a new model

- Metres. Origin on the ground under the centre.
- Vehicles: front +X, doors +Z (in three.js). Props and figures: front +Z.
- A part that code moves, tints, lights or textures is its own named node or named material.
- Lamps are materials called `light_*`. Texture panels are single quads made with `plane_uv`.
- End the script with `bake_ao(...)`, `contact_shadow(...)` and `export(...)`.
- Look at the model from above too. A dark line across a flat roof means a bevel folded over itself (a top radius
  larger than the corner radius does this) or a boolean left needle-thin faces (`weld(obj)` removes those).
