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
| `src/kit.tsx` | The helper a Reel imports: loading, `<Bus>`, `<Asset>`, sign textures, daylight and reflections. |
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

### The bus (`bus.glb`, 1 MB, 20,000 triangles)

10.4 m long, 2.55 m wide, 3.0 m high. Front is +X, the doors are on +Z, the origin is on the road under the middle.

| Prop of `<Bus>` | What it does |
|---|---|
| `x`, `y`, `z`, `heading` | Where it is and which way it points (heading in radians around the vertical axis). |
| `travel` | Metres driven. Turns the wheels the right amount. |
| `doors` | `0..1` for both doors, or `{ front, mid }`. The leaves fold inwards. |
| `color` | Paint colour. Default yellow `#f4bf12`; `#2f6fd0` gives a blue bus. |
| `sign`, `signLit` | A texture for the three line signs (front, side, rear), and how brightly it shines. |
| `head`, `tail`, `cabin`, `indicator` | Brightness of headlamps, tail lamps, the ceiling light strips and the indicators. |
| `lean`, `pitch` | The body rocking on its springs (radians). Wheels and shadow stay level. |
| `interior`, `shadow` | Hide the seats (faster, for far shots) or the baked ground shadow. |
| children | Anything placed inside `<Bus>` rides along, in the bus's own coordinates. The floor is at `y = 0.40`; a figure in the front doorway stands at about `[4.15, 0.40, 0.55]`. |

Named parts, for anything the props do not cover (`useKit('bus')` or `<Asset name="bus" pose={(k) => ...} />`):
`chassis` (everything that rides on the springs), `body`, `interior`, `glass`, `door_front_a/b`, `door_mid_a/b`,
`wheel_fl/fr/rl/rr`, `sign_front/side/rear`, `shadow`, `mount_reader`, `mount_driver`, `mount_passenger`.
Named materials: `paint`, `band` (the dark window band), `trim_dark`, `trim_black`, `glass`, `seat`, `pole`,
`light_head`, `light_tail`, `light_ind`, `light_cabin`, `sign`.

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
dot-matrix sign. For other panels use `screen(k, 'part_name', texture)`.

## Rebuild or change a model

```bash
bash pipeline3d/setup-cloud.sh                               # once: Blender 5.3 as a Python module (~/bpyenv)
QUICK=1 ~/bpyenv/bin/python pipeline3d/assets/build/bus.py   # 6 s: rough shading, for checking shapes
~/bpyenv/bin/python pipeline3d/assets/build/bus.py           # about 2 min: full baked shading
cd pipeline3d/assets && npm ci && ./sheet.sh BusWide preview/bus.jpg 0.5 1.9 2.5 3.5 5.5 6.5
```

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
