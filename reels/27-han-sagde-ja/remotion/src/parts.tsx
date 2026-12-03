/* Reel 27's sets: the metro platform at the airport (daylight, under a canopy), the arrival hall with the departure
   board, inside the metro car, the phone close-up, and the dark desk. Kit models (pipeline3d/assets) for the platform,
   the metro, the figures and the phone; everything else is plain three.js.
   Plain three.js through React Three Fiber. Generic shapes and colours only: no company's livery, logo or uniform. */
import React from 'react';
import * as THREE from 'three';
import { useThree } from '@react-three/fiber';
import { C, lerp, rnd } from './lib';
import type { Tex } from './tex';
import { KitEnv, DayLight, Platform, Trainset, RailCar, Person, Phone as KitPhone, RAIL, lineSign, stationSign, type Wearable } from './kit';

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

/* ---------------------------------------------------------------- people
   The kit figure (game piece). Front = +Z at turn 0; turn = +PI/2 faces +X.
   The four travellers: you (coral) and three more. Two of you get a slip: you and the teal one (decision: 2 of 4). */
export type Who = { key: string; color: string; wear: Wearable[]; bag: string };
export const GROUP: Who[] = [
  { key: 'you', color: C.you, wear: ['backpack'], bag: '#2f3d4a' },
  { key: 'p2', color: C.p2, wear: ['beanie'], bag: '#7a3b2e' },
  { key: 'p3', color: C.p3, wear: ['hair_short'], bag: '#3c5a46' },
  { key: 'p4', color: C.p4, wear: ['scarf', 'hair_long'], bag: '#5a4a6a' },
];
export const FINED = new Set(['you', 'p2']);
export const Fig: React.FC<{ who: Who; x: number; z: number; y?: number; turn?: number; squash?: number; lean?: number; leanX?: number; scale?: number }> = ({ who, x, z, y = 0, turn = 0, squash = 0, lean = 0, leanX = 0, scale = 1 }) => (
  <Person x={x} z={z} y={y} turn={turn} color={who.color} wear={who.wear} squash={squash} lean={lean} leanX={leanX} scale={scale} colors={{ beanie: '#e2e0d6', scarf: '#d24b3a' }} />
);
/* the man in uniform: the kit inspector, generic cap and collar, nobody's uniform */
export const Steward: React.FC<{ x: number; z: number; y?: number; turn?: number; squash?: number; lean?: number; leanX?: number }> = (p) => (
  <Person {...p} inspector />
);
/* a rolling suitcase beside a traveller (they had just landed) */
export const Suitcase: React.FC<{ p: V3; color: string; turn?: number }> = ({ p, color, turn = 0 }) => (
  <group position={p} rotation={[0, turn, 0]}>
    <Box p={[0, 0.33, 0]} s={[0.36, 0.56, 0.22]} color={color} rough={0.55} />
    <Box p={[0, 0.33, 0.112]} s={[0.3, 0.46, 0.01]} color={color} rough={0.4} />
    {[-0.1, 0.1].map((dx) => <Box key={dx} p={[dx, 0.78, -0.07]} s={[0.018, 0.34, 0.018]} color="#2a2f34" rough={0.4} metal={0.5} />)}
    <Box p={[0, 0.95, -0.07]} s={[0.24, 0.03, 0.03]} color="#2a2f34" rough={0.4} metal={0.5} />
    {[-0.13, 0.13].map((dx) => <mesh key={dx} position={[dx, 0.035, -0.08]} rotation={[0, 0, Math.PI / 2]}><cylinderGeometry args={[0.035, 0.035, 0.03, 14]} /><meshStandardMaterial color="#111" roughness={0.6} /></mesh>)}
  </group>
);

/* ---------------------------------------------------------------- set 1: the metro platform at the airport
   The kit platform (edge at z = 0, platform towards +Z) under a plain canopy, the kit metro (2 cars) on the track.
   The left door of the front car is at x = 0. Overcast daylight: it is a November afternoon, about 15:10. */
export const TRAIN_X = -3.4;   // with 2 cars, the front car's rear door (car x = -3.25) lands at world x = 0
export const PlatformSet: React.FC<{ tex: Tex; trainX?: number; doors?: number; children?: React.ReactNode }> = ({ tex, trainX = TRAIN_X, doors = 1, children }) => {
  const board = React.useMemo(() => stationSign('Lufthavnen'), []);
  const sign = React.useMemo(() => lineSign('M', ''), []);
  return (
    <group>
      <color attach="background" args={['#b9c4cc']} />
      <fog attach="fog" args={['#c3cdd4', 28, 110]} />
      <mesh position={[0, 0, 0]}><sphereGeometry args={[90, 24, 16]} /><meshBasicMaterial map={tex.sky} side={THREE.BackSide} fog={false} toneMapped={false} /></mesh>
      <KitEnv mode="overcast" intensity={0.9} />
      <DayLight sun={[-6, 12, 10]} power={1.5} fill={0.85} color="#f4f1ea" area={16} />
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -1.2, 0]} receiveShadow><planeGeometry args={[300, 300]} /><meshStandardMaterial color="#5d6165" roughness={0.92} /></mesh>
      <Platform sign={board} lamps={0.5} />
      <Platform x={-26} hide={['sign', 'bench']} lamps={0.5} />
      <Platform x={26} hide={['sign']} lamps={0.5} />
      {/* the canopy: a long roof on slim columns, with light strips under it */}
      <Box p={[0, 4.15, 1.2]} s={[78, 0.16, 7.4]} color="#d9dde0" rough={0.6} />
      {[-30, -18, -6, 6, 18, 30].map((x) => <Box key={x} p={[x, 2.05, 4.3]} s={[0.16, 4.1, 0.16]} color="#8d969c" rough={0.5} metal={0.3} />)}
      {[-1.0, 1.6, 3.4].map((z) => <Box key={z} p={[0, 4.05, z]} s={[76, 0.03, 0.12]} color="#fff" emissive="#fff6e8" ei={1.6} cast={false} />)}
      <Trainset kind="metro" cars={2} x={trainX} z={RAIL.metro.trackZ} doors={{ r: doors }} sign={sign} lights={1.2} cabin={0.9} />
      {children}
    </group>
  );
};

/* ---------------------------------------------------------------- set 2: inside the metro car, moving
   One kit metro car at the origin (doors at x = +-3.25 on the +Z side). The world outside scrolls past (-X):
   poles, a fence and low blocks under a grey sky, so the windows say "we are moving". */
export const CarInside: React.FC<{ tex: Tex; t: number; speed?: number; red?: number; children?: React.ReactNode }> = ({ tex, t, speed = 14, red = 0, children }) => {
  const ox = t * speed; const items: React.ReactNode[] = []; let n = 0;
  const wrap = (x: number, span: number) => ((x % span) + span) % span - span / 2;
  for (let i = 0; i < 14; i++) { const x = wrap(i * 9 - ox, 126); items.push(<Box key={n++} p={[x, 1.6, 4.2]} s={[0.12, 5.6, 0.12]} color="#6f787e" rough={0.6} metal={0.3} />); items.push(<Box key={n++} p={[x, 1.6, -4.2]} s={[0.12, 5.6, 0.12]} color="#6f787e" rough={0.6} metal={0.3} />); }
  for (let i = 0; i < 9; i++) { const x = wrap(i * 15 + 4 - ox * 0.6, 135); const h = 4 + (i % 3) * 3; items.push(<Box key={n++} p={[x, h / 2 - 1.2, 22 + (i % 2) * 6]} s={[11, h, 6]} color={['#a9a297', '#8e9aa3', '#c2b8a6'][i % 3]} rough={0.9} cast={false} />); items.push(<Box key={n++} p={[x + 3, h / 2 - 1.2, -24 - (i % 2) * 6]} s={[12, h, 6]} color={['#9aa3a8', '#b7ad9b', '#7f8b93'][i % 3]} rough={0.9} cast={false} />); }
  return (
    <group>
      <color attach="background" args={['#c3ccd2']} />
      <fog attach="fog" args={['#c9d1d6', 14, 70]} />
      <mesh><sphereGeometry args={[90, 24, 16]} /><meshBasicMaterial map={tex.sky} side={THREE.BackSide} fog={false} toneMapped={false} /></mesh>
      <KitEnv mode="overcast" intensity={0.8} />
      <hemisphereLight args={['#dfe7ec', '#6a6f72', 0.7]} />
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -1.2, 0]}><planeGeometry args={[300, 300]} /><meshStandardMaterial color="#7a7f80" roughness={0.95} /></mesh>
      {items}
      <RailCar kind="metro" x={0} z={0} doors={0} cabin={1.6} head={0} interior />
      {/* cabin light: two warm-white strips; the red wash comes in when the scan fails */}
      <pointLight position={[1.6, 2.05, 0]} color="#fff4e2" intensity={2.4} distance={7} decay={1.4} castShadow={false} />
      <pointLight position={[4.6, 2.05, 0]} color="#fff4e2" intensity={1.8} distance={6} decay={1.4} castShadow={false} />
      {red > 0 ? <pointLight position={[3.0, 1.4, 0.6]} color="#ff3b2a" intensity={red * 4} distance={4} decay={1.4} /> : null}
      {children}
    </group>
  );
};

/* ---------------------------------------------------------------- set 3: the arrival hall
   Dark floor, a back wall and ONE light source: the departure board. The four of you stand with your backs to us. */
export const Hall: React.FC<{ tex: Tex; cancelled: number; children?: React.ReactNode }> = ({ tex, cancelled, children }) => (
  <group>
    <color attach="background" args={['#070b0f']} />
    <fog attach="fog" args={['#070b0f', 10, 30]} />
    <hemisphereLight args={['#6f8496', '#0a0d10', 0.45]} />
    <Spot p={[0.6, 3.2, 6.5]} to={[0, 0.8, 1]} color="#9fb6c8" i={14} angle={0.5} pen={1} far={14} shadow={false} />
    <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow><planeGeometry args={[40, 40]} /><meshStandardMaterial color="#20282e" roughness={0.35} metalness={0.25} /></mesh>
    <Box p={[0, 3, -3.6]} s={[18, 6, 0.2]} color="#151c22" rough={0.8} />
    {/* the board on its frame */}
    <Box p={[0, 2.75, -3.42]} s={[3.5, 2.0, 0.12]} color="#0c1116" rough={0.5} metal={0.3} />
    <mesh position={[0, 2.75, -3.35]}><planeGeometry args={[3.3, 1.8]} /><meshBasicMaterial map={cancelled > 0.5 ? tex.boardB : tex.boardA} toneMapped={false} /></mesh>
    <pointLight position={[0, 2.4, -2.4]} color={cancelled > 0.5 ? '#ffd0c4' : '#ffe8b0'} intensity={6} distance={9} decay={1.5} />
    {cancelled > 0 ? <pointLight position={[1.0, 2.6, -2.6]} color={C.lose} intensity={cancelled * 3.5} distance={7} decay={1.5} /> : null}
    <Glow tex={tex} p={[0, 2.75, -3.2]} size={[5.2, 3.2]} color={cancelled > 0.5 ? '#ff8a6a' : '#ffd88a'} o={0.18} />
    {[-3, 0, 3].map((x) => <Box key={x} p={[x, 5.6, -1]} s={[2.2, 0.04, 0.14]} color="#fff" emissive="#dfe8f0" ei={0.6} cast={false} />)}
    {children}
  </group>
);

/* ---------------------------------------------------------------- set 4: the phone close-up
   The kit phone, upright, in front of a dark backdrop with a warm orange glow behind it. */
export const PhoneSet: React.FC<{ tex: Tex; screen: THREE.Texture; glowCol?: string; glowO?: number; children?: React.ReactNode }> = ({ tex, screen, glowCol = C.orange, glowO = 0.5, children }) => (
  <group>
    <color attach="background" args={['#080b0e']} />
    <hemisphereLight args={['#8ea2b2', '#06090c', 0.5]} />
    <Spot p={[-0.6, 0.9, 1.2]} to={[0, 0, 0]} color="#fff0d8" i={6} angle={0.5} pen={1} far={5} shadow={false} />
    <Glow tex={tex} p={[0, 0, -0.35]} size={1.6} color={glowCol} o={glowO} />
    <mesh position={[0, 0, -0.6]}><planeGeometry args={[6, 6]} /><meshStandardMaterial color="#0d1216" roughness={0.9} /></mesh>
    <KitPhone p={[0, 0, 0]} s={3.2} screen={screen} lit={1} />
    {children}
  </group>
);

/* ---------------------------------------------------------------- set 4: the desk (the five slips and the stamp) */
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
