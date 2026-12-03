/* The parts: paper things, glow, lights, the phone rig, and the sets (the underground platform, inside the metro car, the desk).
   Plain three.js through React Three Fiber. Generic shapes and colours only: no company's livery, logo or uniform. */
import React from 'react';
import * as THREE from 'three';
import { useThree } from '@react-three/fiber';
import { C, lerp, rnd } from './lib';
import type { Tex } from './tex';
import { KitEnv, Phone as KitPhone, Platform, RailCar, Trainset, RAIL, stationSign } from './kit';

type V3 = [number, number, number];

/* ---------------------------------------------------------------- shared geometry and materials */
const pawnBody = new THREE.LatheGeometry(
  [[0, 0], [0.33, 0], [0.348, 0.05], [0.33, 0.115], [0.245, 0.2], [0.172, 0.55], [0.124, 0.95], [0.2, 1.0], [0.216, 1.04], [0.19, 1.085], [0.1, 1.105], [0, 1.105]].map(([x, y]) => new THREE.Vector2(x, y)), 48);
const pawnHead = new THREE.SphereGeometry(0.235, 40, 28);
const unitBox = new THREE.BoxGeometry(1, 1, 1);
const paperMat = new THREE.MeshStandardMaterial({ color: '#efe9dc', roughness: 0.9 });

export const Box: React.FC<{ p: V3; s: V3; color?: string; rough?: number; metal?: number; emissive?: string; ei?: number; r?: V3; cast?: boolean; receive?: boolean; map?: THREE.Texture; opacity?: number }> =
  ({ p, s, color = '#888', rough = 0.7, metal = 0, emissive, ei = 1, r, cast = true, receive = true, map, opacity }) => (
    <mesh position={p} scale={s} rotation={r} geometry={unitBox} castShadow={cast} receiveShadow={receive}>
      <meshStandardMaterial color={color} roughness={rough} metalness={metal} emissive={emissive ?? '#000'} emissiveIntensity={emissive ? ei : 0} map={map} transparent={opacity !== undefined} opacity={opacity ?? 1} />
    </mesh>
  );

/* a soft additive glow: the cheap bloom. Always faces the camera. */
export const Glow: React.FC<{ tex: Tex; p: V3; size: number | [number, number]; color: string; o?: number }> = ({ tex, p, size, color, o = 1 }) => {
  const s = Array.isArray(size) ? size : [size, size];
  return (
    <sprite position={p} scale={[s[0], s[1], 1]}>
      <spriteMaterial map={tex.glow} color={color} opacity={o} transparent blending={THREE.AdditiveBlending} depthWrite={false} toneMapped={false} />
    </sprite>
  );
};

/* a spot light whose target is given in world coordinates */
export const Spot: React.FC<{ p: V3; to: V3; color?: string; i: number; angle?: number; pen?: number; shadow?: boolean; size?: number; far?: number }> =
  ({ p, to, color = '#fff', i, angle = 0.6, pen = 0.7, shadow = true, size = 2048, far = 30 }) => {
    const ref = React.useRef<THREE.SpotLight>(null);
    const scene = useThree((s) => s.scene);
    React.useLayoutEffect(() => {
      const l = ref.current!; scene.add(l.target); l.target.position.set(...to); l.target.updateMatrixWorld();
      return () => { scene.remove(l.target); };
    });
    return <spotLight ref={ref} position={p} color={color} intensity={i} angle={angle} penumbra={pen} decay={1.6} distance={far} castShadow={shadow}
      shadow-mapSize={[size, size]} shadow-bias={-0.0004} shadow-normalBias={0.02} shadow-radius={5} />;
  };

/* ---------------------------------------------------------------- the figure: a game piece
   y = hop height, squash > 0 flattens it (landing), lean tilts it (surprise, walking) */
export const Pawn: React.FC<{ x: number; z: number; y?: number; color: string; squash?: number; lean?: number; leanX?: number; turn?: number; inspector?: boolean; scale?: number }> =
  ({ x, z, y = 0, color, squash = 0, lean = 0, leanX = 0, turn = 0, inspector, scale = 1 }) => {
    const sy = 1 - squash, sxz = 1 / Math.sqrt(Math.max(0.4, sy));
    return (
      <group position={[x, y, z]} rotation={[leanX, turn, lean]} scale={[scale * sxz, scale * sy, scale * sxz]}>
        <mesh geometry={pawnBody} castShadow receiveShadow><meshStandardMaterial color={inspector ? C.navy : color} roughness={0.42} metalness={0.02} /></mesh>
        <mesh geometry={pawnHead} position={[0, 1.3, 0]} castShadow><meshStandardMaterial color={inspector ? '#eadfc9' : color} roughness={0.42} /></mesh>
        {inspector ? (
          <>
            {/* generic peaked cap and a pale collar: a uniform, nobody's uniform */}
            <mesh position={[0, 1.5, 0]} castShadow><cylinderGeometry args={[0.262, 0.225, 0.12, 40]} /><meshStandardMaterial color="#141f38" roughness={0.6} /></mesh>
            <mesh position={[0, 1.452, 0]}><cylinderGeometry args={[0.232, 0.232, 0.035, 40]} /><meshStandardMaterial color="#d9dee6" roughness={0.5} /></mesh>
            <mesh position={[0.2, 1.44, 0]} rotation={[0, 0, -0.16]} castShadow><cylinderGeometry args={[0.15, 0.15, 0.02, 32, 1, false, 0, Math.PI]} /><meshStandardMaterial color="#0d1528" roughness={0.4} /></mesh>
            <mesh position={[0, 1.075, 0]}><cylinderGeometry args={[0.2, 0.215, 0.07, 40]} /><meshStandardMaterial color="#d9dee6" roughness={0.5} /></mesh>
          </>
        ) : null}
      </group>
    );
  };

/* ---------------------------------------------------------------- paper things */
export const Card: React.FC<{ map: THREE.Texture; w: number; h: number; p: V3; r?: V3; thick?: number; scale?: number; emissive?: number }> = ({ map, w, h, p, r = [0, 0, 0], thick = 0.004, scale = 1, emissive = 0 }) => {
  const face = React.useMemo(() => new THREE.MeshStandardMaterial({ map, roughness: 0.85, emissiveMap: map, emissive: new THREE.Color('#fff'), emissiveIntensity: 0 }), [map]);
  face.emissiveIntensity = emissive;   // a little self-light keeps text readable in dark shots
  return (
    <mesh position={p} rotation={r} scale={[w * scale, h * scale, thick]} geometry={unitBox} castShadow receiveShadow
      material={[paperMat, paperMat, paperMat, paperMat, face, paperMat]} />
  );
};
/* a flat, see-through decal (stamps, the marker, pips): sits a hair above the paper */
export const Decal: React.FC<{ map?: THREE.Texture; color?: string; w: number; h: number; p: V3; r?: V3; o?: number; sx?: number; sy?: number; anchorLeft?: boolean; glow?: boolean }> =
  ({ map, color = '#fff', w, h, p, r = [0, 0, 0], o = 1, sx = 1, sy = 1, anchorLeft, glow }) => (
    <group position={p} rotation={r}>
      <mesh position={[anchorLeft ? (w * sx) / 2 - w / 2 : 0, 0, 0]} scale={[w * sx, h * sy, 1]}>
        <planeGeometry args={[1, 1]} />
        <meshBasicMaterial map={map} color={color} transparent opacity={o} depthWrite={false} toneMapped={false} blending={glow ? THREE.AdditiveBlending : THREE.NormalBlending} side={THREE.DoubleSide} />
      </mesh>
    </group>
  );

/* ---------------------------------------------------------------- set 3: the desk (hook, complaint, terms, verdict) */
export const Desk: React.FC<{ tex: Tex; children?: React.ReactNode; red?: number; lamp?: number }> = ({ children, red = 0, lamp = 26 }) => (
  <group>
    <color attach="background" args={['#06090c']} />
    <hemisphereLight args={['#93a9b8', '#06090c', 0.42]} />
    <Spot p={[-0.9, 2.6, 0.9]} to={[0.05, 0, 0.05]} color="#fff0d8" i={lamp} angle={0.5} pen={1} far={9} />
    <pointLight position={[1.4, 0.7, -0.6]} color={C.lose} intensity={0.5 + red * 2.2} distance={4} decay={1.5} />
    <pointLight position={[-1.3, 0.5, 1.2]} color={C.cool} intensity={0.5} distance={4} decay={1.5} />
    <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow><planeGeometry args={[9, 9]} /><meshStandardMaterial color="#161e24" roughness={0.6} metalness={0.2} /></mesh>
    {children}
  </group>
);

/* ---------------------------------------------------------------- the phone rig
   The kit phone (74 x 152 mm, screen to +Z) plus the touch: a soft ring where a finger presses (the figures have no
   hands). Points on the screen are given in TEXTURE PIXELS (408 x 876), the same numbers tex.ts draws with. */
export const PX = (px: number, py: number): V3 => [(px / 408 - 0.5) * 0.068, (0.5 - py / 876) * 0.146, 0.0062];
export const PhoneRig: React.FC<{ screen: THREE.Texture; lit?: number; touch?: { at: [number, number]; k: number } | null; knob?: number | null; children?: React.ReactNode }> = ({ screen, lit = 1, touch, knob = null, children }) => {
  const kp = knob === null ? null : PX(lerp(92, 316, knob), 656);
  return (
    <group>
      <KitPhone screen={screen} lit={lit} />
      {kp ? <mesh position={kp}><circleGeometry args={[0.0078, 28]} /><meshBasicMaterial color="#ffffff" toneMapped={false} /></mesh> : null}
      {touch && touch.k > 0.02 ? (() => { const q = PX(touch.at[0], touch.at[1]); return (
        <group position={q}>
          <mesh><circleGeometry args={[0.0075, 28]} /><meshBasicMaterial color="#ffffff" transparent opacity={0.28 * touch.k} toneMapped={false} depthWrite={false} /></mesh>
          <mesh><ringGeometry args={[0.0085, 0.0085 + 0.0035 * touch.k, 32]} /><meshBasicMaterial color="#ffffff" transparent opacity={0.6 * touch.k} toneMapped={false} depthWrite={false} /></mesh>
        </group>); })() : null}
      {children}
    </group>
  );
};

/* ---------------------------------------------------------------- set 1: the underground platform
   The kit platform (edge at z = 0, towards +Z) and the kit metro (track at z = -1.45), closed in by a station box:
   tiled back wall, a far wall behind the track, a low ceiling with light strips. A generic station, not Havneholmen's
   real design: only the name on the board is from the decision. */
export const STATION = { ceil: 4.1, back: 5.4, far: -3.4 };
export const Station: React.FC<{ tex: Tex; trainX?: number | null; doors?: number; cabin?: number; children?: React.ReactNode; dim?: number }> = ({ tex, trainX = 0, doors = 0, cabin = 0.9, children, dim = 1 }) => {
  const sign = React.useMemo(() => stationSign('Havneholmen St.'), []);
  const wall = React.useMemo(() => { const t = tex.tiles.clone(); t.repeat.set(26, 2.6); t.needsUpdate = true; return t; }, [tex]);
  const far = React.useMemo(() => { const t = tex.tiles.clone(); t.repeat.set(26, 3.2); t.needsUpdate = true; return t; }, [tex]);
  const strips: React.ReactNode[] = []; let n = 0;
  for (const z of [-1.4, 1.2, 3.8]) for (let i = -5; i <= 5; i++) {
    const x = i * 5.2 + (z < 0 ? 2.6 : 0);
    strips.push(<Box key={n++} p={[x, STATION.ceil - 0.06, z]} s={[3.2, 0.05, 0.16]} color="#111" emissive={C.cool} ei={3.0 * dim} cast={false} receive={false} />);
    strips.push(<Glow key={n++} tex={tex} p={[x, STATION.ceil - 0.14, z]} size={[4.6, 0.9]} color={C.cool} o={0.26 * dim} />);
  }
  return (
    <group>
      <color attach="background" args={[C.deep]} />
      <fog attach="fog" args={[C.deep, 14, 46]} />
      <KitEnv mode="night" intensity={0.9} />
      <hemisphereLight args={['#9fc2cf', '#0b1216', 0.85 * dim]} />
      <Spot p={[1.5, STATION.ceil - 0.2, 3.2]} to={[0, 0, 1.2]} color="#dff4f8" i={120 * dim} angle={0.9} pen={0.85} far={16} />
      <pointLight position={[-6, 3.4, 1.5]} color={C.cool} intensity={16 * dim} distance={14} decay={1.6} />
      <pointLight position={[7, 3.4, 1.5]} color={C.cool} intensity={16 * dim} distance={14} decay={1.6} />
      <pointLight position={[0, 2.6, -2.6]} color="#ffe2b0" intensity={6 * dim} distance={10} decay={1.6} />
      <Platform x={-13} hide={['lamp_a', 'lamp_b', 'sign', 'bench']} lamps={0} />
      <Platform x={13} hide={['lamp_a', 'lamp_b']} sign={sign} lamps={0} />
      {/* the box: floor beyond the platform, back wall, far wall behind the track, ceiling */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -1.2, -1.5]} receiveShadow><planeGeometry args={[80, 5]} /><meshStandardMaterial color="#0e1316" roughness={0.9} /></mesh>
      <mesh position={[0, 1.9, STATION.back]} rotation={[0, Math.PI, 0]} receiveShadow><planeGeometry args={[80, 4.6]} /><meshStandardMaterial map={wall} roughness={0.45} metalness={0.1} /></mesh>
      <mesh position={[0, 1.4, STATION.far]} receiveShadow><planeGeometry args={[80, 5.6]} /><meshStandardMaterial map={far} roughness={0.5} metalness={0.1} /></mesh>
      <Box p={[0, 2.25, STATION.far + 0.03]} s={[80, 0.08, 0.03]} color="#0f1a1e" emissive={C.teal} ei={0.9 * dim} cast={false} />
      <mesh rotation={[Math.PI / 2, 0, 0]} position={[0, STATION.ceil, 1]}><planeGeometry args={[80, 10]} /><meshStandardMaterial color="#141c21" roughness={0.9} /></mesh>
      {[-9.5, 9.5].map((x) => <Box key={x} p={[x, STATION.ceil / 2, 3.2]} s={[0.7, STATION.ceil, 0.7]} color="#3a474e" rough={0.5} metal={0.1} />)}
      {trainX !== null ? <Trainset kind="metro" x={trainX} z={RAIL.metro.trackZ} doors={{ r: doors }} cabin={cabin} /> : null}
      {children}
    </group>
  );
};

/* ---------------------------------------------------------------- set 2: inside the metro car
   One kit metro car (interior on), seen from inside. Outside the windows: a dark tunnel with lamps streaking past
   (their speed is the ride). The car stands still at the origin; the tunnel moves. */
export const CarInside: React.FC<{ tex: Tex; t: number; speed?: number; light?: number; children?: React.ReactNode }> = ({ tex, t, speed = 14, light = 1, children }) => {
  const lamps: React.ReactNode[] = []; let n = 0;
  for (const z of [-1.75, 1.75]) for (let i = 0; i < 9; i++) {
    const x = (((i * 5.3 - t * speed) % 48) + 48) % 48 - 24;
    lamps.push(<Box key={n++} p={[x, 1.25, z]} s={[1.6, 0.06, 0.02]} color="#000" emissive="#ffe6c0" ei={3} cast={false} receive={false} />);
  }
  return (
    <group>
      <color attach="background" args={['#030506']} />
      <fog attach="fog" args={['#05080a', 8, 30]} />
      <KitEnv mode="night" intensity={0.8} />
      <hemisphereLight args={['#fff1d8', '#1a2226', 0.6 * light]} />
      <pointLight position={[-3, 2.0, 0]} color="#fff3dd" intensity={9 * light} distance={8} decay={1.6} />
      <pointLight position={[3, 2.0, 0]} color="#fff3dd" intensity={9 * light} distance={8} decay={1.6} />
      <RailCar kind="metro" mid cabin={1.1 * light} />
      {/* tunnel walls, just outside */}
      {[-2.1, 2.1].map((z) => <Box key={z} p={[0, 1.0, z]} s={[60, 4, 0.05]} color="#0d1214" rough={0.9} cast={false} />)}
      {lamps}
      {children}
    </group>
  );
};
