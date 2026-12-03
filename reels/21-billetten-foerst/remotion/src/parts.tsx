/* The Reel's own props and sets: paper, cards, the wallet, the ticket machine, the home desk (daylight) and the dark
   desk (the glow look). The train, platform, figures and phone come from the asset kit (kit.tsx).
   Plain three.js through React Three Fiber. Generic shapes and colours only: no company's livery, logo or uniform. */
import React from 'react';
import * as THREE from 'three';
import { useThree } from '@react-three/fiber';
import { C } from './lib';
import type { Tex } from './tex';

type V3 = [number, number, number];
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
/* a sun whose target is given in world coordinates (for the home set) */
export const Sun: React.FC<{ p: V3; to: V3; color?: string; i: number; area?: number }> = ({ p, to, color = '#ffe7c2', i, area = 2.5 }) => {
  const ref = React.useRef<THREE.DirectionalLight>(null);
  const scene = useThree((s) => s.scene);
  React.useLayoutEffect(() => {
    const l = ref.current!; scene.add(l.target); l.target.position.set(...to); l.target.updateMatrixWorld();
    return () => { scene.remove(l.target); };
  });
  return <directionalLight ref={ref} position={p} color={color} intensity={i} castShadow shadow-mapSize={[2048, 2048]} shadow-bias={-0.0004} shadow-normalBias={0.02} shadow-radius={3}
    shadow-camera-left={-area} shadow-camera-right={area} shadow-camera-top={area} shadow-camera-bottom={-area} shadow-camera-near={0.5} shadow-camera-far={20} />;
};

/* ---------------------------------------------------------------- paper and plastic */
export const Card: React.FC<{ map: THREE.Texture; w: number; h: number; p: V3; r?: V3; thick?: number; scale?: number; emissive?: number; edge?: string; rough?: number }> =
  ({ map, w, h, p, r = [0, 0, 0], thick = 0.004, scale = 1, emissive = 0, edge, rough = 0.85 }) => {
    const face = React.useMemo(() => new THREE.MeshStandardMaterial({ map, roughness: rough, emissiveMap: map, emissive: new THREE.Color('#fff'), emissiveIntensity: 0 }), [map, rough]);
    const side = React.useMemo(() => (edge ? new THREE.MeshStandardMaterial({ color: edge, roughness: 0.5 }) : paperMat), [edge]);
    face.emissiveIntensity = emissive;   // a little self-light keeps text readable in dark shots
    return (
      <mesh position={p} rotation={r} scale={[w * scale, h * scale, thick]} geometry={unitBox} castShadow receiveShadow
        material={[side, side, side, side, face, side]} />
    );
  };
/* a travel card (85.6 x 54 mm), a bit glossy */
export const CARD = { w: 0.0856, h: 0.054 };
export const TravelCard: React.FC<{ map: THREE.Texture; p: V3; r?: V3; scale?: number; emissive?: number }> = ({ map, p, r, scale = 1, emissive = 0 }) =>
  <Card map={map} w={CARD.w} h={CARD.h} p={p} r={r} thick={0.0009} scale={scale} emissive={emissive} edge="#dfe3e8" rough={0.32} />;

/* a flat, see-through decal (stamps, highlights): sits a hair above the paper */
export const Decal: React.FC<{ map?: THREE.Texture; color?: string; w: number; h: number; p: V3; r?: V3; o?: number; sx?: number; sy?: number; anchorLeft?: boolean; glow?: boolean }> =
  ({ map, color = '#fff', w, h, p, r = [0, 0, 0], o = 1, sx = 1, sy = 1, anchorLeft, glow }) => (
    <group position={p} rotation={r}>
      <mesh position={[anchorLeft ? (w * sx) / 2 - w / 2 : 0, 0, 0]} scale={[w * sx, h * sy, 1]}>
        <planeGeometry args={[1, 1]} />
        <meshBasicMaterial map={map} color={color} transparent opacity={o} depthWrite={false} toneMapped={false} blending={glow ? THREE.AdditiveBlending : THREE.NormalBlending} side={THREE.DoubleSide} />
      </mesh>
    </group>
  );

/* ---------------------------------------------------------------- the wallet: a bifold, opened by `open` 0..1.
   Lies in its own XY plane facing +Z; the spine runs along Y at x = 0. The left leaf holds the youth card, which
   slides up out of its slot by `cardUp` (0..1). Size about 11 x 9 cm, so give it a scale for close-ups. */
export const Wallet: React.FC<{ tex: Tex; p: V3; r?: V3; s?: number; open: number; cardUp: number }> = ({ tex, p, r = [0, 0, 0], s = 1, open, cardUp }) => {
  const leather = '#6b4128', inner = '#4f2f1c';
  const a = (1 - open) * (Math.PI * 0.92);   // fold angle of the right leaf
  return (
    <group position={p} rotation={r} scale={s}>
      {/* left leaf with two card slots */}
      <group>
        <Box p={[-0.0555, 0, -0.003]} s={[0.111, 0.09, 0.006]} color={leather} rough={0.62} />
        <TravelCard map={tex.youthCard} p={[-0.056, 0.004 + cardUp * 0.05, 0.0012]} emissive={0.06} />
        <Box p={[-0.0555, -0.021, 0.0025]} s={[0.104, 0.045, 0.002]} color={inner} rough={0.7} />
        <Box p={[-0.0555, -0.006, 0.0036]} s={[0.104, 0.0018, 0.0006]} color="#8a5a3a" rough={0.6} cast={false} />
      </group>
      {/* right leaf: folds round the spine */}
      <group rotation={[0, -a, 0]}>
        <Box p={[0.0555, 0, -0.003]} s={[0.111, 0.09, 0.006]} color={leather} rough={0.62} />
        <Box p={[0.0555, -0.012, 0.0005]} s={[0.104, 0.06, 0.002]} color={inner} rough={0.7} />
      </group>
      <Box p={[0, 0, -0.003]} s={[0.006, 0.09, 0.006]} color="#5a3420" rough={0.6} />
    </group>
  );
};

/* ---------------------------------------------------------------- the ticket machine (front faces +Z, stands at the origin) */
export const Machine: React.FC<{ tex: Tex; screen: THREE.Texture; light?: string }> = ({ tex, screen, light = C.amber }) => (
  <group>
    <Box p={[0, 1.0, 0]} s={[1.0, 2.0, 0.55]} color="#1c252a" rough={0.45} metal={0.35} />
    <Box p={[0, 1.02, 0.278]} s={[0.9, 1.72, 0.012]} color="#28343a" rough={0.5} metal={0.3} cast={false} />
    <mesh position={[0, 1.84, 0.29]}><planeGeometry args={[0.8, 0.2]} /><meshBasicMaterial map={tex.sign} toneMapped={false} /></mesh>
    <Box p={[0, 1.36, 0.287]} s={[0.7, 0.54, 0.03]} color="#0b1114" rough={0.3} r={[-0.1, 0, 0]} cast={false} />
    <mesh position={[0, 1.36, 0.306]} rotation={[-0.1, 0, 0]}><planeGeometry args={[0.62, 0.465]} /><meshBasicMaterial map={screen} toneMapped={false} /></mesh>
    <pointLight position={[0, 1.4, 0.75]} color={light} intensity={0.6} distance={4} decay={1.8} />
    <Box p={[0.33, 0.99, 0.31]} s={[0.15, 0.2, 0.07]} color="#11181c" rough={0.4} metal={0.4} />
    <Box p={[0.33, 1.06, 0.348]} s={[0.1, 0.012, 0.004]} color="#000" emissive={C.win} ei={2.2} cast={false} />
    <Box p={[0, 0.985, 0.288]} s={[0.3, 0.018, 0.02]} color="#05080a" rough={0.3} cast={false} />
    <Box p={[0, 0.735, 0.42]} s={[0.62, 0.03, 0.3]} color="#3b484f" rough={0.4} metal={0.6} />
    <Box p={[0, 0.772, 0.572]} s={[0.645, 0.074, 0.025]} color="#34414a" rough={0.4} metal={0.6} />
  </group>
);

/* ---------------------------------------------------------------- set: home, a summer morning.
   The desk top is at y = 0.75, its front edge at z = 0.35; the wall with the window is behind it at z = -0.55.
   The sun comes in through the window, so the desk is lit from behind: warm edges, soft front. */
export const DESK_Y = 0.75;
export const Home: React.FC<{ tex: Tex; children?: React.ReactNode; sunK?: number }> = ({ tex, children, sunK = 1 }) => {
  const woodTex = React.useMemo(() => { const t = tex.wood.clone(); t.repeat.set(1.2, 0.7); t.needsUpdate = true; return t; }, [tex]);
  return (
    <group>
      <color attach="background" args={['#e9e4da']} />
      <hemisphereLight args={['#fff4e2', '#6b5a48', 0.7]} />
      <Sun p={[-1.6, 3.4, -4.2]} to={[0.1, DESK_Y, 0.05]} i={2.2 * sunK} />
      <pointLight position={[0.8, 1.6, 1.6]} color="#ffe9cf" intensity={1.4} distance={6} decay={1.6} />
      {/* floor, wall with a window */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow><planeGeometry args={[10, 10]} /><meshStandardMaterial color="#b49a7c" roughness={0.75} /></mesh>
      <Box p={[-1.7, 1.4, -0.6]} s={[2.0, 2.8, 0.1]} color="#efe9df" rough={0.95} />
      <Box p={[1.95, 1.4, -0.6]} s={[2.1, 2.8, 0.1]} color="#efe9df" rough={0.95} />
      <Box p={[0.12, 0.45, -0.6]} s={[1.9, 0.9, 0.1]} color="#efe9df" rough={0.95} />
      <Box p={[0.12, 2.5, -0.6]} s={[1.9, 0.6, 0.1]} color="#efe9df" rough={0.95} />
      <mesh position={[0.12, 1.55, -0.9]}><planeGeometry args={[2.4, 1.6]} /><meshBasicMaterial map={tex.sky} toneMapped={false} /></mesh>
      {/* window frame and a cross bar */}
      <Box p={[0.12, 1.55, -0.56]} s={[1.84, 0.05, 0.06]} color="#fbfaf6" rough={0.5} />
      <Box p={[0.12, 0.93, -0.56]} s={[1.84, 0.06, 0.08]} color="#fbfaf6" rough={0.5} />
      <Box p={[0.12, 2.17, -0.56]} s={[1.84, 0.06, 0.08]} color="#fbfaf6" rough={0.5} />
      <Box p={[-0.78, 1.55, -0.56]} s={[0.06, 1.28, 0.08]} color="#fbfaf6" rough={0.5} />
      <Box p={[1.02, 1.55, -0.56]} s={[0.06, 1.28, 0.08]} color="#fbfaf6" rough={0.5} />
      <Box p={[0.12, 1.55, -0.56]} s={[0.04, 1.28, 0.05]} color="#fbfaf6" rough={0.5} />
      <Glow tex={tex} p={[0.12, 1.5, -0.45]} size={[3.0, 2.0]} color="#fff3dc" o={0.18 * sunK} />
      {/* the desk */}
      <mesh position={[0.1, DESK_Y - 0.02, -0.1]} receiveShadow castShadow><boxGeometry args={[1.5, 0.04, 0.9]} /><meshStandardMaterial map={woodTex} roughness={0.5} /></mesh>
      {[[-0.6, -0.48], [0.8, -0.48], [-0.6, 0.28], [0.8, 0.28]].map(([x, z], i) => <Box key={i} p={[x, (DESK_Y - 0.04) / 2, z]} s={[0.05, DESK_Y - 0.04, 0.05]} color="#8a6646" rough={0.6} />)}
      {/* things on the desk: a notebook, a pen, a mug, a plant, keys (the card is placed by the shot) */}
      <Box p={[-0.16, DESK_Y + 0.007, -0.08]} s={[0.21, 0.014, 0.28]} color="#2f5f5a" rough={0.8} r={[0, 0.18, 0]} />
      <Box p={[-0.16, DESK_Y + 0.0145, -0.08]} s={[0.19, 0.002, 0.26]} color="#f5f1e6" rough={0.9} r={[0, 0.18, 0]} />
      <Box p={[-0.06, DESK_Y + 0.006, 0.17]} s={[0.15, 0.008, 0.008]} color="#1f3550" rough={0.4} r={[0, -0.5, 0]} />
      <mesh position={[0.3, DESK_Y + 0.05, -0.16]} castShadow receiveShadow><cylinderGeometry args={[0.042, 0.038, 0.1, 32]} /><meshStandardMaterial color="#e8d2b4" roughness={0.4} /></mesh>
      <mesh position={[0.3, DESK_Y + 0.098, -0.16]}><cylinderGeometry args={[0.036, 0.036, 0.004, 32]} /><meshStandardMaterial color="#4a2a14" roughness={0.2} /></mesh>
      <mesh position={[0.34, DESK_Y + 0.05, -0.16]} rotation={[0, 0, Math.PI / 2]} castShadow><torusGeometry args={[0.025, 0.007, 10, 24, Math.PI]} /><meshStandardMaterial color="#e8d2b4" roughness={0.4} /></mesh>
      <mesh position={[-0.3, DESK_Y + 0.05, -0.34]} castShadow receiveShadow><cylinderGeometry args={[0.06, 0.05, 0.1, 24]} /><meshStandardMaterial color="#c9744e" roughness={0.7} /></mesh>
      {[0, 1, 2, 3, 4].map((i) => <mesh key={i} position={[-0.3 + Math.sin(i * 1.3) * 0.03, DESK_Y + 0.15 + i * 0.012, -0.34 + Math.cos(i * 1.3) * 0.03]} rotation={[Math.sin(i * 2) * 0.5, i, Math.cos(i * 2) * 0.5]} castShadow><sphereGeometry args={[0.055, 14, 10]} /><meshStandardMaterial color={i % 2 ? '#4f8a4a' : '#5f9c56'} roughness={0.7} /></mesh>)}
      <group position={[0.24, DESK_Y + 0.004, 0.14]} rotation={[0, 0.6, 0]}>
        <mesh rotation={[-Math.PI / 2, 0, 0]} castShadow><torusGeometry args={[0.016, 0.0028, 10, 28]} /><meshStandardMaterial color="#c8cdd2" metalness={0.9} roughness={0.25} /></mesh>
        <Box p={[0.034, 0.0015, 0.004]} s={[0.04, 0.003, 0.014]} color="#b8bec4" metal={0.9} rough={0.25} />
        <Box p={[0.008, 0.0015, 0.034]} s={[0.012, 0.003, 0.036]} color="#c7a24b" metal={0.85} rough={0.3} />
      </group>
      {children}
    </group>
  );
};

/* ---------------------------------------------------------------- set: the dark desk (fine, complaints, reminders, verdict) */
export const Desk: React.FC<{ children?: React.ReactNode; red?: number }> = ({ children, red = 0 }) => (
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
