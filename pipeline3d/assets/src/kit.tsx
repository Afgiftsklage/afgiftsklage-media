/* kit.tsx: use the Blender asset kit (pipeline3d/assets/public/kit/*.glb) in a Reel drawn with three.js inside Remotion.
   Copy this file into the Reel's remotion/src/ and the GLB files into remotion/public/kit/ (see ../README.md).

   Everything stays a pure function of the props: no animation is stored in the files. Doors, wheels, lights,
   colours and screen textures are set from code every frame, the same way as the rest of the cloud pipeline. */
import React from 'react';
import * as THREE from 'three';
import { useThree } from '@react-three/fiber';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { cancelRender, continueRender, delayRender, staticFile } from 'remotion';

export type V3 = [number, number, number];
export type Kit = {
  root: THREE.Group;
  /** every named node in the file (body, wheel_fl, door_front_a, sign_front ...) */
  parts: Record<string, THREE.Object3D>;
  /** every material by name (paint, light_head, glass ...): one entry per mesh that uses it */
  mats: Record<string, THREE.MeshStandardMaterial[]>;
  /** numbers written by the Blender script (length, floor height, wheel radius ...) */
  info: Record<string, number>;
};

/* ------------------------------------------------------------------ loading */
const loaded = new Map<string, THREE.Group>();
const pending = new Map<string, Promise<THREE.Group>>();
const isShadow = (n: string) => n.startsWith('shadow');
const isFlat = (n: string) => isShadow(n) || n === 'glass' || n === 'sign' || n === 'screen';

const prepare = (scene: THREE.Group) => {
  scene.traverse((o) => {
    const m = o as THREE.Mesh;
    if (!m.isMesh) return;
    const mat = m.material as THREE.MeshStandardMaterial;
    const plain = !isFlat(mat.name);
    m.castShadow = plain; m.receiveShadow = plain;
    if (isShadow(mat.name)) { mat.depthWrite = false; mat.transparent = true; m.renderOrder = -1; mat.polygonOffset = true; mat.polygonOffsetFactor = -2; mat.polygonOffsetUnits = -2; }
    if (mat.name === 'glass') { mat.transparent = true; mat.depthWrite = false; m.renderOrder = 2; }
    if (mat.map) { mat.map.anisotropy = 8; }
  });
  return scene;
};

const load = (name: string) => {
  let p = pending.get(name);
  if (!p) {
    p = new Promise<THREE.Group>((resolve, reject) => {
      new GLTFLoader().load(staticFile(`kit/${name}.glb`), (g) => { const s = prepare(g.scene); loaded.set(name, s); resolve(s); }, undefined, reject);
    });
    pending.set(name, p);
  }
  return p;
};

/** One independent copy of an asset (its own materials, shared geometry and textures). null until loaded;
 *  the render waits for it. */
export const useKit = (name: string): Kit | null => {
  const [src, setSrc] = React.useState<THREE.Group | null>(() => loaded.get(name) ?? null);
  const [handle] = React.useState(() => (loaded.has(name) ? null : delayRender(`kit asset ${name}`)));
  const advance = useThree((s) => s.advance);
  React.useEffect(() => {
    let live = true;
    load(name).then((s) => { if (live) setSrc(s); }).catch((e) => cancelRender(new Error(`kit asset ${name} did not load: ${e}`)));
    return () => { live = false; };
  }, [name]);
  const kit = React.useMemo(() => {
    if (!src) return null;
    const root = src.clone(true);
    const parts: Kit['parts'] = {}; const mats: Kit['mats'] = {};
    root.traverse((o) => {
      if (o.name) parts[o.name] = o;
      const m = o as THREE.Mesh;
      if (m.isMesh) {
        const c = (m.material as THREE.MeshStandardMaterial).clone();
        m.material = c; (mats[c.name] ??= []).push(c);
      }
    });
    const info: Record<string, number> = {};
    root.traverse((o) => { if (o.userData && o.userData.kit) Object.assign(info, o.userData); });
    return { root, parts, mats, info };
  }, [src]);
  /* Remotion's canvas only draws when the frame number changes. When a file arrives after that, draw once more,
     and only then let the render go on. */
  React.useEffect(() => {
    if (kit && handle !== null) { advance(performance.now()); continueRender(handle); }
  }, [kit, handle, advance]);
  return kit;
};

/* ------------------------------------------------------------------ small setters (call them from `pose`) */
export const tint = (k: Kit, material: string, color: string) => { for (const m of k.mats[material] ?? []) m.color.set(color); };
export const glow = (k: Kit, material: string, intensity: number, color?: string) => {
  for (const m of k.mats[material] ?? []) { if (color) m.emissive.set(color); else if (m.emissive.getHex() === 0) m.emissive.copy(m.color); m.emissiveIntensity = intensity; }
};
export const show = (k: Kit, part: string, on: boolean) => { const o = k.parts[part]; if (o) o.visible = on; };
/** A display that shines by itself (line sign, phone screen, reader screen): the texture is shown as drawn, not
 *  shaded by the scene's lights. lit = brightness (1 = the colours as drawn). */
export const screen = (k: Kit, part: string, map: THREE.Texture | null | undefined, lit = 1) => {
  const o = k.parts[part] as THREE.Mesh | undefined;
  if (!o || !o.isMesh || !map) return;
  const m = o.material as THREE.MeshStandardMaterial;
  if (m.emissiveMap !== map) { m.map = null; m.emissiveMap = map; m.color.set('#000000'); m.emissive.set('#ffffff'); m.toneMapped = false; m.needsUpdate = true; }
  m.emissiveIntensity = lit;
};
/** A printed surface (stop flag, poster, timetable): the texture is the paint, lit by the scene like everything else. */
export const label = (k: Kit, part: string, map: THREE.Texture | null | undefined) => {
  const o = k.parts[part] as THREE.Mesh | undefined;
  if (!o || !o.isMesh || !map) return;
  const m = o.material as THREE.MeshStandardMaterial;
  if (m.map !== map) { m.map = map; m.color.set('#ffffff'); m.needsUpdate = true; }
};

/* ------------------------------------------------------------------ the generic wrapper */
export const Asset: React.FC<{
  name: string; p?: V3; r?: V3; s?: number;
  /** nodes to hide, e.g. ['interior', 'shadow'] */
  hide?: string[];
  /** called every frame with the parts, to move doors and wheels or change colours */
  pose?: (k: Kit) => void;
  children?: React.ReactNode;
}> = ({ name, p = [0, 0, 0], r = [0, 0, 0], s = 1, hide, pose, children }) => {
  const k = useKit(name);
  if (!k) return null;
  for (const n of Object.keys(k.parts)) if (hide) k.parts[n].visible = !hide.includes(n);
  pose?.(k);
  return <group position={p} rotation={r} scale={s}><primitive object={k.root} />{children}</group>;
};

/* ------------------------------------------------------------------ the bus
   Front = +X, doors on +Z. `travel` is the distance driven in metres (turns the wheels).
   `doors` 0..1 opens both doors, or give { front, mid }. Children are placed in the bus's own space,
   so a figure standing inside rides along (the floor is at y = 0.40). */
export const Bus: React.FC<{
  x?: number; y?: number; z?: number; heading?: number; travel?: number;
  doors?: number | { front?: number; mid?: number };
  color?: string; sign?: THREE.Texture | null; signSide?: THREE.Texture | null; signRear?: THREE.Texture | null; signLit?: number;
  head?: number; tail?: number; cabin?: number; indicator?: number;
  lean?: number; pitch?: number; interior?: boolean; driver?: boolean; shadow?: boolean; children?: React.ReactNode;
}> = ({ x = 0, y = 0, z = 0, heading = 0, travel = 0, doors = 0, color, sign, signSide, signRear, signLit = 1, head = 1.2, tail = 0.8, cabin = 0.6, indicator = 0, lean = 0, pitch = 0, interior = true, driver = true, shadow = true, children }) => {
  const k = useKit('bus');
  if (!k) return null;
  const d = typeof doors === 'number' ? { front: doors, mid: doors } : { front: doors.front ?? 0, mid: doors.mid ?? 0 };
  for (const n of ['front', 'mid'] as const) for (const leaf of ['a', 'b']) {
    const o = k.parts[`door_${n}_${leaf}`];
    if (o) o.rotation.y = (o.userData.open_rot as number) * d[n];
  }
  const roll = -travel / (k.info.wheel_radius || 0.48);
  for (const w of ['wheel_fl', 'wheel_fr', 'wheel_rl', 'wheel_rr']) if (k.parts[w]) k.parts[w].rotation.z = roll;
  if (color) tint(k, 'paint', color);
  glow(k, 'light_head', head); glow(k, 'light_tail', tail); glow(k, 'light_cabin', cabin); glow(k, 'light_ind', indicator, '#ff9a1a');
  screen(k, 'sign_front', sign, signLit); screen(k, 'sign_side', signSide ?? sign, signLit); screen(k, 'sign_rear', signRear ?? sign, signLit);
  show(k, 'interior', interior); show(k, 'driver', driver); show(k, 'shadow', shadow);
  /* the body leans and pitches on its springs; wheels and shadow stay on the road */
  if (k.parts.chassis) k.parts.chassis.rotation.set(lean, 0, pitch);
  return (
    <group position={[x, y, z]} rotation={[0, heading, 0]}>
      <primitive object={k.root} />
      <group rotation={[lean, 0, pitch]}>{children}</group>
    </group>
  );
};

/* ------------------------------------------------------------------ metro and train
   One car: kind 'metro' or 'train', as an end car (with a nose, front = +X) or `mid`. Doors on both sides:
   r = the +Z side, l = the -Z side; `doors` 0..1 opens both sides, or give { r, l }. The leaves slide apart.
   The origin is at PLATFORM level: figures on a platform and the car's floor (y = 0.06) are both near y = 0, the
   rails are at y = -0.95. Children ride along in the car's own space. */
export const RAIL = { metro: { length: 13.0, width: 2.65, trackZ: -1.45 }, train: { length: 18.6, width: 2.95, trackZ: -1.6 } } as const;
export type RailKind = keyof typeof RAIL;
export const RailCar: React.FC<{
  kind: RailKind; mid?: boolean; x?: number; y?: number; z?: number; heading?: number;
  doors?: number | { r?: number; l?: number };
  color?: string; accent?: string; doorColor?: string; sign?: THREE.Texture | null; signLit?: number;
  head?: number; tail?: number; cabin?: number; interior?: boolean; shadow?: boolean; children?: React.ReactNode;
}> = ({ kind, mid, x = 0, y = 0, z = 0, heading = 0, doors = 0, color, accent, doorColor, sign, signLit = 1, head = 1.2, tail = 0, cabin = 0.7, interior = true, shadow = true, children }) => {
  const k = useKit(mid ? `${kind}_mid` : kind);
  if (!k) return null;
  const d = typeof doors === 'number' ? { r: doors, l: doors } : { r: doors.r ?? 0, l: doors.l ?? 0 };
  for (const side of ['r', 'l'] as const) for (const n of [1, 2]) for (const leaf of ['a', 'b']) {
    const o = k.parts[`door_${side}${n}_${leaf}`];
    if (!o) continue;
    const u = o.userData as { slide: number; out: number; x0?: number; z0?: number };
    u.x0 ??= o.position.x; u.z0 ??= o.position.z;
    const e = d[side]; const out = Math.min(1, e * 5) * u.out * (side === 'r' ? 1 : -1);   // first out, then along
    o.position.x = u.x0 + u.slide * Math.max(0, (e - 0.12) / 0.88); o.position.z = u.z0 + out;
  }
  if (color) tint(k, 'paint', color);
  if (accent) tint(k, 'accent', accent);
  if (doorColor) tint(k, 'door', doorColor);
  glow(k, 'light_head', head); glow(k, 'light_tail', tail); glow(k, 'light_cabin', cabin);
  for (const sgn of ['sign_front', 'sign_r', 'sign_l']) screen(k, sgn, sign, signLit);
  show(k, 'interior', interior); show(k, 'shadow', shadow);
  return <group position={[x, y, z]} rotation={[0, heading, 0]}><primitive object={k.root} />{children}</group>;
};

/* A whole train: an end car in front (nose towards +X), middle cars, and an end car turned round at the back.
   x is the middle of the train. `doors` are given for the train as a whole (r = the +Z side). */
export const Trainset: React.FC<{
  kind: RailKind; cars?: number; x?: number; y?: number; z?: number; heading?: number;
  doors?: number | { r?: number; l?: number };
  color?: string; accent?: string; doorColor?: string; sign?: THREE.Texture | null;
  lights?: number; cabin?: number; interior?: boolean; shadow?: boolean;
}> = ({ kind, cars = kind === 'metro' ? 3 : 4, x = 0, y = 0, z = 0, heading = 0, doors = 0, lights = 1.2, ...rest }) => {
  const L = RAIL[kind].length + 0.3; const d = typeof doors === 'number' ? { r: doors, l: doors } : { r: doors.r ?? 0, l: doors.l ?? 0 };
  const out = [];
  for (let i = 0; i < cars; i++) {
    const cx = ((cars - 1) / 2 - i) * L; const last = i === cars - 1 && cars > 1;
    out.push(<RailCar key={i} kind={kind} mid={i > 0 && !last} x={cx} heading={last ? Math.PI : 0}
      doors={last ? { r: d.l, l: d.r } : d} head={i === 0 ? lights : 0} tail={last ? lights * 0.8 : 0} {...rest} />);
  }
  return <group position={[x, y, z]} rotation={[0, heading, 0]}>{out}</group>;
};

/* The platform: its edge is at z = 0, its top at y = 0, it runs towards +Z; the track centre is at z = -1.6.
   Put a train at z = RAIL.train.trackZ or a metro at z = RAIL.metro.trackZ. Movable: bench, lamp_a, lamp_b, sign. */
export const Platform: React.FC<{
  x?: number; y?: number; z?: number; heading?: number; sign?: THREE.Texture | null; lamps?: number;
  hide?: string[]; pose?: (k: Kit) => void; children?: React.ReactNode;
}> = ({ x = 0, y = 0, z = 0, heading = 0, sign, lamps = 0.6, hide, pose, children }) => {
  const k = useKit('platform');
  if (!k) return null;
  for (const n of ['platform', 'track', 'bench', 'lamp_a', 'lamp_b', 'sign']) show(k, n, !(hide ?? []).includes(n));
  label(k, 'sign_front', sign); label(k, 'sign_back', sign);
  glow(k, 'light_lamp', lamps);
  pose?.(k);
  return <group position={[x, y, z]} rotation={[0, heading, 0]}><primitive object={k.root} />{children}</group>;
};

/* ------------------------------------------------------------------ people: the game-piece figure
   Same size and the same props as the Pawn in Reel 16 (y = hop height, squash flattens it on landing, lean tilts
   it), so it can replace it one for one. Front = +Z at turn 0.
   wear: 'backpack' | 'bag' | 'scarf' | 'beanie' | 'headphones' | 'hair_short' | 'hair_long' (and for the inspector
   'cap' | 'collar' | 'badge' | 'scanner', which `inspector` switches on). colors re-tints any material by name. */
export const WEARABLES = ['cap', 'collar', 'badge', 'scanner', 'backpack', 'bag', 'scarf', 'beanie', 'headphones', 'hair_short', 'hair_long'] as const;
export type Wearable = typeof WEARABLES[number];
export const Person: React.FC<{
  x?: number; y?: number; z?: number; color?: string; headColor?: string; inspector?: boolean;
  wear?: Wearable[]; colors?: Record<string, string>;
  squash?: number; lean?: number; leanX?: number; turn?: number; scale?: number; shadow?: boolean;
}> = ({ x = 0, y = 0, z = 0, color = '#ef6a4e', headColor, inspector, wear = [], colors, squash = 0, lean = 0, leanX = 0, turn = 0, scale = 1, shadow = true }) => {
  const k = useKit('person');
  if (!k) return null;
  const on = new Set<string>(inspector ? ['cap', 'collar', 'badge', ...wear] : wear);
  for (const w of WEARABLES) show(k, w, on.has(w));
  tint(k, 'body', inspector ? '#1b2946' : color);
  tint(k, 'head', headColor ?? (inspector ? '#eadfc9' : color));
  if (colors) for (const m of Object.keys(colors)) tint(k, m, colors[m]);
  /* the figure hops, squashes and leans; its shadow stays flat on the ground and fades as it leaves the ground */
  const sy = 1 - squash, sxz = 1 / Math.sqrt(Math.max(0.4, sy));
  const sh = k.parts.shadow;
  for (const c of k.root.children[0]?.children ?? []) {
    if (c === sh) continue;
    c.position.y = y / scale; c.rotation.set(leanX, 0, lean); c.scale.set(sxz, sy, sxz);
  }
  if (sh) {
    sh.visible = shadow; const f = Math.max(0, 1 - y * 1.6);
    sh.scale.setScalar(0.75 + 0.25 * f);
    for (const m of k.mats.shadow ?? []) m.opacity = f;
  }
  return <group position={[x, 0, z]} rotation={[0, turn, 0]} scale={scale}><primitive object={k.root} /></group>;
};

/* ------------------------------------------------------------------ the small dog and its carrier bag
   Dog: a small sitting dog in the toy style of the figures, about 0.42 m tall. Front = +Z at turn 0.
   head = [pitch, yaw, roll] of the head about the neck (radians), wag = tail swing (radians), y = hop height,
   squash like the figures. tag = how much the collar tag glints (0..1).
   DogBag: a soft carrier, 0.46 x 0.34 x 0.30 m, front = +Z. flap 0..1 opens the top flap (hinged at the back).
   The dog fits inside at p [0, 0.06, 0.01] with s 0.9 (then no paw or haunch pokes through); with the flap shut only its head shows through the hole. */
export const Dog: React.FC<{
  p?: V3; turn?: number; s?: number; head?: V3; wag?: number; y?: number; squash?: number; lean?: number;
  tag?: number; color?: string; shadow?: boolean; hideTail?: boolean;
}> = ({ p = [0, 0, 0], turn = 0, s = 1, head = [0, 0, 0], wag = 0, y = 0, squash = 0, lean = 0, tag = 0, color, shadow = true, hideTail = false }) => {
  const k = useKit('dog');
  if (!k) return null;
  if (color) tint(k, 'dog', color);
  const h = k.parts.head; if (h) h.rotation.set(head[0], head[1], head[2]);
  const tl = k.parts.tail; if (tl) { tl.rotation.set(0, wag, 0); tl.visible = !hideTail; }
  glow(k, 'tag', tag * 2.5, '#ffd36a');
  const sy = 1 - squash, sxz = 1 / Math.sqrt(Math.max(0.4, sy));
  const sh = k.parts.shadow;
  /* the shadow stays on the ground while the dog hops (it sits under the hop group, so undo the lift) */
  if (sh) { sh.visible = shadow; const f = Math.max(0, 1 - y * 3); for (const m of k.mats.shadow ?? []) m.opacity = f; sh.position.y = -y / s / Math.max(0.4, sy); }
  return (
    <group position={p} rotation={[0, turn, 0]} scale={s}>
      <group position={[0, y / s, 0]} rotation={[0, 0, lean]} scale={[sxz, sy, sxz]}><primitive object={k.root} /></group>
    </group>
  );
};

export const DogBag: React.FC<{ p?: V3; turn?: number; s?: number; flap?: number; tilt?: number; shadow?: boolean; color?: string; children?: React.ReactNode }> =
  ({ p = [0, 0, 0], turn = 0, s = 1, flap = 0, tilt = 0, shadow = true, color, children }) => {
    const k = useKit('dogbag');
    if (!k) return null;
    if (color) tint(k, 'bag', color);
    const f = k.parts.flap; if (f) f.rotation.set(-flap * 1.9, 0, 0);
    show(k, 'shadow', shadow);
    return <group position={p} rotation={[tilt, turn, 0]} scale={s}><primitive object={k.root} />{children}</group>;
  };

/* ------------------------------------------------------------------ phone and card reader
   The phone is real size (74 x 152 mm): give it a scale (s = 6..10 for a hero close-up). Its origin is its
   centre and the screen faces +Z. The screen panel has rounded corners and takes any canvas texture. */
export const Phone: React.FC<{ p?: V3; r?: V3; s?: number; screen?: THREE.Texture | null; lit?: number; color?: string }> =
  ({ p = [0, 0, 0], r = [0, 0, 0], s = 1, screen: map, lit = 1, color }) => {
    const k = useKit('phone');
    if (!k) return null;
    screen(k, 'screen', map, lit);
    if (color) tint(k, 'phone_body', color);
    return <group position={p} rotation={r} scale={s}><primitive object={k.root} /></group>;
  };

/* The card reader: front = +Z. ring = colour of the light ring (idle teal, '#35c27a' ok, '#ea4b3c' error),
   ringPower = how strongly it shines. stand={false} leaves only the head, with its pivot in the middle of its
   back, to mount on a pole or a wall. */
export const Reader: React.FC<{
  x?: number; y?: number; z?: number; turn?: number; s?: number;
  screen?: THREE.Texture | null; lit?: number; ring?: string; ringPower?: number; stand?: boolean; shadow?: boolean;
}> = ({ x = 0, y = 0, z = 0, turn = 0, s = 1, screen: map, lit = 1, ring, ringPower = 1.4, stand = true, shadow = true }) => {
  const k = useKit('reader');
  if (!k) return null;
  screen(k, 'screen', map, lit);
  glow(k, 'light_ring', ringPower, ring);
  if (ring) tint(k, 'light_ring', ring);
  show(k, 'stand', stand); show(k, 'shadow', shadow && stand);
  return <group position={[x, y, z]} rotation={[0, turn, 0]} scale={s}><primitive object={k.root} /></group>;
};

/* ------------------------------------------------------------------ the bus stop
   The kerb face is at z = 0 and the pavement runs towards +Z. Beside a bus that drives along X at z = 0, put the
   stop at z = 1.45. The pavement top is at y = 0.14 (figures on it stand at y = 0.14).
   Movable parts, each with its pivot at its own base: shelter, pole, bin, tree. */
export const Stop: React.FC<{
  x?: number; y?: number; z?: number; heading?: number;
  sign?: THREE.Texture | null; poster?: THREE.Texture | null; timetable?: THREE.Texture | null;
  hide?: string[]; pose?: (k: Kit) => void; children?: React.ReactNode;
}> = ({ x = 0, y = 0, z = 0, heading = 0, sign, poster, timetable, hide, pose, children }) => {
  const k = useKit('stop');
  if (!k) return null;
  for (const n of ['shelter', 'pole', 'bin', 'tree', 'pavement']) show(k, n, !(hide ?? []).includes(n));
  label(k, 'sign_front', sign); label(k, 'sign_back', sign);
  label(k, 'poster', poster); label(k, 'poster_back', poster);
  label(k, 'timetable', timetable);
  pose?.(k);
  return <group position={[x, y, z]} rotation={[0, heading, 0]}><primitive object={k.root} />{children}</group>;
};

/* ------------------------------------------------------------------ a line sign made in code: amber dots on black */
export const lineSign = (line: string, dest = '', opts: { w?: number; h?: number; color?: string; font?: string } = {}) => {
  const { w = 960, h = 128, color = '#ffb21e', font = 'Arial, Helvetica, sans-serif' } = opts;
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  const g = c.getContext('2d')!;
  g.fillStyle = '#050607'; g.fillRect(0, 0, w, h);
  g.fillStyle = color; g.textBaseline = 'middle';
  g.font = `700 ${Math.round(h * 0.78)}px ${font}`;
  if (dest) {
    /* line number big, destination smaller, the pair centred on the sign */
    const lw = g.measureText(line).width; const gap = h * 0.4;
    let size = h * 0.6; g.font = `600 ${Math.round(size)}px ${font}`;
    const room = w - lw - gap - h * 0.5;
    while (g.measureText(dest).width > room && size > 10) { size -= 2; g.font = `600 ${Math.round(size)}px ${font}`; }
    const dw = g.measureText(dest).width; const x0 = (w - lw - gap - dw) / 2;
    g.textAlign = 'left'; g.fillText(dest, x0 + lw + gap, h * 0.55);
    g.font = `700 ${Math.round(h * 0.78)}px ${font}`; g.fillText(line, x0, h * 0.54);
  } else { g.textAlign = 'center'; g.fillText(line, w / 2, h * 0.54); }
  /* the dot grid of an LED sign */
  g.globalCompositeOperation = 'destination-out';
  g.lineWidth = 1.2; g.strokeStyle = 'rgba(0,0,0,0.55)';
  for (let i = 0; i < w; i += 5) { g.beginPath(); g.moveTo(i, 0); g.lineTo(i, h); g.stroke(); }
  for (let j = 0; j < h; j += 5) { g.beginPath(); g.moveTo(0, j); g.lineTo(w, j); g.stroke(); }
  g.globalCompositeOperation = 'destination-over'; g.fillStyle = '#050607'; g.fillRect(0, 0, w, h);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  return t;
};

/* a generic stop flag: a simple bus pictogram and the line numbers. Not any company's sign. */
export const stopSign = (lines: string[], opts: { bg?: string; fg?: string; font?: string } = {}) => {
  const { bg = '#1c2f55', fg = '#ffffff', font = 'Arial, Helvetica, sans-serif' } = opts;
  const w = 496, h = 368; const c = document.createElement('canvas'); c.width = w; c.height = h;
  const g = c.getContext('2d')!;
  g.fillStyle = bg; g.fillRect(0, 0, w, h);
  /* pictogram: a bus seen from the side */
  g.fillStyle = fg; g.beginPath(); g.roundRect(150, 34, 196, 96, 18); g.fill();
  g.fillStyle = bg; for (let i = 0; i < 4; i++) g.fillRect(166 + i * 43, 50, 35, 34);
  g.beginPath(); g.arc(196, 132, 20, 0, Math.PI * 2); g.arc(300, 132, 20, 0, Math.PI * 2); g.fill();
  g.fillStyle = fg; g.beginPath(); g.arc(196, 132, 11, 0, Math.PI * 2); g.arc(300, 132, 11, 0, Math.PI * 2); g.fill();
  g.fillRect(28, 178, w - 56, 4);
  /* line numbers */
  g.textAlign = 'center'; g.textBaseline = 'middle';
  let size = 130; g.font = `700 ${size}px ${font}`; const txt = lines.join('  ');
  while (g.measureText(txt).width > w - 60 && size > 20) { size -= 4; g.font = `700 ${size}px ${font}`; }
  g.fillText(txt, w / 2, 278);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  return t;
};

/* a generic station name board (white on dark blue). Not any operator's sign. */
export const stationSign = (name: string, opts: { bg?: string; fg?: string; font?: string } = {}) => {
  const { bg = '#1c2f55', fg = '#ffffff', font = 'Arial, Helvetica, sans-serif' } = opts;
  const w = 1160, h = 220; const c = document.createElement('canvas'); c.width = w; c.height = h;
  const g = c.getContext('2d')!;
  g.fillStyle = bg; g.fillRect(0, 0, w, h);
  g.fillStyle = fg; g.textAlign = 'center'; g.textBaseline = 'middle';
  let size = 130; g.font = `700 ${size}px ${font}`;
  while (g.measureText(name).width > w - 100 && size > 20) { size -= 4; g.font = `700 ${size}px ${font}`; }
  g.fillText(name, w / 2, h * 0.53);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  return t;
};

/* ------------------------------------------------------------------ light for the kit
   PBR paint, metal and glass need something to reflect. KitEnv builds a small sky in code (no image files) and
   uses it as the scene's environment. */
const ENVS = {
  day: { top: '#5d9fe0', mid: '#cfe3f2', low: '#e9e6dc', ground: '#6b6a63', sun: '#fff3d6', sunPower: 28, sunDir: [0.5, 0.75, 0.45] as V3 },
  overcast: { top: '#aebbc6', mid: '#d9dfe3', low: '#d6d6d2', ground: '#5c5c58', sun: '#ffffff', sunPower: 4, sunDir: [0.3, 0.9, 0.3] as V3 },
  dusk: { top: '#27375c', mid: '#c98a6a', low: '#f0b27a', ground: '#2b2a2e', sun: '#ffc58a', sunPower: 14, sunDir: [0.85, 0.16, 0.3] as V3 },
  night: { top: '#070c14', mid: '#0f1a26', low: '#1b2a36', ground: '#0a0d10', sun: '#a8c8e8', sunPower: 3, sunDir: [-0.4, 0.8, 0.3] as V3 },
};
export type EnvMode = keyof typeof ENVS;
export const KitEnv: React.FC<{ mode?: EnvMode; intensity?: number; background?: boolean }> = ({ mode = 'day', intensity = 1, background = false }) => {
  const gl = useThree((s) => s.gl); const scene = useThree((s) => s.scene);
  React.useLayoutEffect(() => {
    const e = ENVS[mode]; const env = new THREE.Scene();
    const geo = new THREE.SphereGeometry(50, 48, 32);
    const cols: number[] = []; const pos = geo.attributes.position; const c = new THREE.Color();
    const stops: [number, string][] = [[-1, e.ground], [-0.04, e.ground], [0.0, e.low], [0.25, e.mid], [1, e.top]];
    for (let i = 0; i < pos.count; i++) {
      const y = pos.getY(i) / 50; let k = 0;
      while (k < stops.length - 2 && y > stops[k + 1][0]) k++;
      const u = THREE.MathUtils.clamp((y - stops[k][0]) / (stops[k + 1][0] - stops[k][0]), 0, 1);
      c.set(stops[k][1]).lerp(new THREE.Color(stops[k + 1][1]), u); cols.push(c.r, c.g, c.b);
    }
    geo.setAttribute('color', new THREE.Float32BufferAttribute(cols, 3));
    env.add(new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.BackSide })));
    const sun = new THREE.Mesh(new THREE.SphereGeometry(4.5, 24, 16), new THREE.MeshBasicMaterial({ color: new THREE.Color(e.sun).multiplyScalar(e.sunPower) }));
    sun.position.set(...e.sunDir).normalize().multiplyScalar(40); env.add(sun);
    const pm = new THREE.PMREMGenerator(gl); const rt = pm.fromScene(env, 0.02);
    const prevEnv = scene.environment; const prevBg = scene.background;
    scene.environment = rt.texture;
    if (background) scene.background = rt.texture;
    return () => { scene.environment = prevEnv; if (background) scene.background = prevBg; rt.dispose(); pm.dispose(); geo.dispose(); };
  }, [gl, scene, mode, background]);
  scene.environmentIntensity = intensity;
  return null;
};

/** Daylight: a soft sky fill and one sun with a shadow. `area` is the half-width in metres the shadow covers. */
export const DayLight: React.FC<{ sun?: V3; target?: V3; power?: number; fill?: number; area?: number; color?: string; mapSize?: number }> =
  ({ sun = [9, 14, 8], target = [0, 0, 0], power = 3.0, fill = 0.35, area = 12, color = '#fff2dc', mapSize = 2048 }) => {
    const ref = React.useRef<THREE.DirectionalLight>(null);
    const scene = useThree((s) => s.scene);
    React.useLayoutEffect(() => {
      const l = ref.current!; scene.add(l.target); l.target.position.set(...target); l.target.updateMatrixWorld();
      return () => { scene.remove(l.target); };
    });
    return (
      <>
        <hemisphereLight args={['#cfe2f5', '#8a8577', fill]} />
        <directionalLight ref={ref} position={sun} color={color} intensity={power} castShadow
          shadow-mapSize={[mapSize, mapSize]} shadow-bias={-0.0005} shadow-normalBias={0.03} shadow-radius={4}
          shadow-camera-left={-area} shadow-camera-right={area} shadow-camera-top={area} shadow-camera-bottom={-area} shadow-camera-near={1} shadow-camera-far={60} />
      </>
    );
  };
