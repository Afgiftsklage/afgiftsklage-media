/* Shared pieces drawn in code (from Reel 16): boxes, glows, spot lights, paper cards, decals, the dark desk, and the
   day-lit underground platform and the inside of the metro built around the kit models. Plain three.js through React Three Fiber. Generic shapes and colours only: no company's livery, logo or uniform. */
import React from 'react';
import * as THREE from 'three';
import { useThree } from '@react-three/fiber';
import { C } from './lib';
import { Platform, Trainset, RAIL, KitEnv, stationSign } from './kit';
import type { Tex } from './tex';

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

/* ---------------------------------------------------------------- paper things */
export const TICKET = { w: 0.21, h: 0.117 };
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

/* ---------------------------------------------------------------- set 3: the desk (hook, complaint, verdict) */
export const Desk: React.FC<{ tex: Tex; children?: React.ReactNode; red?: number }> = ({ children, red = 0 }) => (
  <group>
    <color attach="background" args={['#06090c']} />
    <hemisphereLight args={['#93a9b8', '#06090c', 0.42]} />
    <Spot p={[-0.9, 2.6, 0.9]} to={[0.05, 0, 0.05]} color="#fff0d8" i={26} angle={0.5} pen={1} far={9} />
    <pointLight position={[1.4, 0.7, -0.6]} color={C.lose} intensity={0.5 + red * 2.2} distance={4} decay={1.5} />
    <pointLight position={[-1.3, 0.5, 1.2]} color={C.cool} intensity={0.5} distance={4} decay={1.5} />
    <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow><planeGeometry args={[9, 9]} /><meshStandardMaterial color="#161e24" roughness={0.6} metalness={0.2} /></mesh>
    {children}
  </group>
);

/* ---------------------------------------------------------------- set 2: an underground metro platform, day-bright
   The kit platform (edge at z = 0, runs to +Z) inside a box of pale walls and a lit ceiling. The metro stops at
   z = RAIL.metro.trackZ. No platform screen doors: kept simple and generic. */
export const STATION_NAME = 'Enghave Brygge St.';   // where they got on, from the decision
export const Underground: React.FC<{ tex: Tex; children?: React.ReactNode; warm?: number; trainX?: number | null; doors?: number; sign?: boolean }> = ({ tex, children, warm = 0, trainX = null, doors = 0, sign: showSign = true }) => {
  const sign = React.useMemo(() => stationSign(STATION_NAME), []);
  const wallTex = React.useMemo(() => { const t = tex.tiles.clone(); t.repeat.set(20, 2); t.needsUpdate = true; return t; }, [tex]);
  const strips = [];
  for (let i = -6; i <= 6; i++) for (const z of [-1.4, 2.4]) {
    strips.push(<Box key={i + '_' + z} p={[i * 3.2, 3.98, z]} s={[2.2, 0.04, 0.16]} color="#111" emissive="#fff6e6" ei={2.4} cast={false} receive={false} />);
  }
  const key = warm ? '#ffe0b8' : '#fff4e4';
  return (
    <group>
      <color attach="background" args={['#cfd3d0']} />
      <fog attach="fog" args={['#d9dcd8', 14, 40]} />
      <KitEnv mode="overcast" intensity={0.8} />
      <hemisphereLight args={[key, '#6f7672', 1.25]} />
      <Spot p={[1.5, 3.9, 3.2]} to={[0.2, 0.4, 1.0]} color={key} i={70} angle={0.95} pen={0.9} far={16} />
      <pointLight position={[-5, 3.6, 1.5]} color={key} intensity={18} distance={16} decay={1.5} />
      <pointLight position={[6, 3.6, 1.5]} color={key} intensity={18} distance={16} decay={1.5} />
      <Platform sign={sign} hide={showSign ? ['lamp_a', 'lamp_b'] : ['lamp_a', 'lamp_b', 'sign']} pose={(k) => { k.parts.sign.position.set(-5.5, 0, 4.4); }} />
      {/* back wall behind the track, the wall behind the platform, ceiling */}
      <mesh position={[0, 1.6, -3.42]} receiveShadow><planeGeometry args={[60, 6]} /><meshStandardMaterial map={wallTex} roughness={0.6} /></mesh>
      <Box p={[0, 2.35, -3.38]} s={[60, 0.5, 0.04]} color="#2c3a3f" rough={0.5} cast={false} />
      <mesh position={[0, 2, 5.0]} rotation={[0, Math.PI, 0]} receiveShadow><planeGeometry args={[60, 4.4]} /><meshStandardMaterial map={wallTex} roughness={0.6} /></mesh>
      <mesh position={[0, 4.02, 0.8]} rotation={[Math.PI / 2, 0, 0]}><planeGeometry args={[60, 9]} /><meshStandardMaterial color="#e8e9e6" roughness={0.85} /></mesh>
      <mesh position={[0, -1.2, -1.6]} rotation={[-Math.PI / 2, 0, 0]}><planeGeometry args={[60, 4]} /><meshStandardMaterial color="#5d6461" roughness={0.9} /></mesh>
      {strips}
      {trainX !== null ? <Trainset kind="metro" x={trainX} z={RAIL.metro.trackZ} doors={{ r: doors }} /> : null}
      {children}
    </group>
  );
};
