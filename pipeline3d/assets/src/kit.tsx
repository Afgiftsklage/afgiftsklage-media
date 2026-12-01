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
const NO_SHADOW = new Set(['glass', 'shadow', 'sign', 'screen']);

const prepare = (scene: THREE.Group) => {
  scene.traverse((o) => {
    const m = o as THREE.Mesh;
    if (!m.isMesh) return;
    const mat = m.material as THREE.MeshStandardMaterial;
    const plain = !NO_SHADOW.has(mat.name);
    m.castShadow = plain; m.receiveShadow = plain;
    if (mat.name === 'shadow') { mat.depthWrite = false; mat.transparent = true; m.renderOrder = -1; mat.polygonOffset = true; mat.polygonOffsetFactor = -2; mat.polygonOffsetUnits = -2; }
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
/** put a texture made in code (CanvasTexture) on a sign or screen panel. lit = how strongly it shines by itself. */
export const screen = (k: Kit, part: string, map: THREE.Texture | null | undefined, lit = 1) => {
  const o = k.parts[part] as THREE.Mesh | undefined;
  if (!o || !o.isMesh) return;
  const m = o.material as THREE.MeshStandardMaterial;
  if (!map) { m.map = null; m.emissiveMap = null; m.emissiveIntensity = 0; m.needsUpdate = true; return; }
  if (m.map !== map) { m.map = map; m.emissiveMap = map; m.color.set('#ffffff'); m.emissive.set('#ffffff'); m.needsUpdate = true; }
  m.emissiveIntensity = lit; m.toneMapped = lit < 1;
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
  color?: string; sign?: THREE.Texture | null; signLit?: number;
  head?: number; tail?: number; cabin?: number; indicator?: number;
  lean?: number; pitch?: number; interior?: boolean; shadow?: boolean; children?: React.ReactNode;
}> = ({ x = 0, y = 0, z = 0, heading = 0, travel = 0, doors = 0, color, sign, signLit = 1.6, head = 1.2, tail = 0.8, cabin = 0.6, indicator = 0, lean = 0, pitch = 0, interior = true, shadow = true, children }) => {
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
  for (const sgn of ['sign_front', 'sign_side', 'sign_rear']) screen(k, sgn, sign, signLit);
  show(k, 'interior', interior); show(k, 'shadow', shadow);
  /* the body leans and pitches on its springs; wheels and shadow stay on the road */
  if (k.parts.chassis) k.parts.chassis.rotation.set(lean, 0, pitch);
  return (
    <group position={[x, y, z]} rotation={[0, heading, 0]}>
      <primitive object={k.root} />
      <group rotation={[lean, 0, pitch]}>{children}</group>
    </group>
  );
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
