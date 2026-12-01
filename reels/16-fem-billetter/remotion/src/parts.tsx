/* The kit: figures, the ticket machine, tickets, slips, the train, and the three sets (station, metro car, desk).
   Plain three.js through React Three Fiber. Generic shapes and colours only: no company's livery, logo or uniform. */
import React from 'react';
import * as THREE from 'three';
import { useThree } from '@react-three/fiber';
import { C, rnd } from './lib';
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

/* ---------------------------------------------------------------- the ticket machine (front faces +Z, stands at the origin)
   Facts used from the decision: tickets are printed one at a time; while it prints, red text blinks on the
   screen and the light in the tray blinks. */
export const TRAY: V3 = [0, 0.76, 0.42];     // centre of the tray floor
export const SLOT: V3 = [0, 0.985, 0.30];    // where a ticket comes out
export const Machine: React.FC<{ tex: Tex; screen: THREE.Texture; trayLight: number; screenLight?: string; children?: React.ReactNode }> = ({ tex, screen, trayLight, screenLight = C.amber, children }) => (
  <group>
    <Box p={[0, 1.0, 0]} s={[1.0, 2.0, 0.55]} color="#1c252a" rough={0.45} metal={0.35} />
    <Box p={[0, 1.02, 0.278]} s={[0.9, 1.72, 0.012]} color="#28343a" rough={0.5} metal={0.3} cast={false} />
    {/* lit sign on top */}
    <mesh position={[0, 1.84, 0.29]}><planeGeometry args={[0.8, 0.2]} /><meshBasicMaterial map={tex.sign} toneMapped={false} /></mesh>
    {/* screen, tilted back a little */}
    <Box p={[0, 1.36, 0.287]} s={[0.7, 0.54, 0.03]} color="#0b1114" rough={0.3} r={[-0.1, 0, 0]} cast={false} />
    <mesh position={[0, 1.36, 0.306]} rotation={[-0.1, 0, 0]}><planeGeometry args={[0.62, 0.465]} /><meshBasicMaterial map={screen} toneMapped={false} /></mesh>
    <pointLight position={[0, 1.4, 0.75]} color={screenLight} intensity={1.1} distance={5} decay={1.8} />
    {/* card reader */}
    <Box p={[0.33, 0.99, 0.31]} s={[0.15, 0.2, 0.07]} color="#11181c" rough={0.4} metal={0.4} />
    <Box p={[0.33, 1.06, 0.348]} s={[0.1, 0.012, 0.004]} color="#000" emissive={C.win} ei={2.2} cast={false} />
    {/* ticket slot + the tray light above the tray */}
    <Box p={[SLOT[0], SLOT[1], SLOT[2] - 0.012]} s={[0.3, 0.018, 0.02]} color="#05080a" rough={0.3} cast={false} />
    <Box p={[0, 0.915, 0.292]} s={[0.5, 0.026, 0.016]} color="#221a0c" emissive={C.amber} ei={0.25 + trayLight * 5} cast={false} />
    <pointLight position={[0, 0.88, 0.5]} color={C.amber} intensity={0.25 + trayLight * 2.6} distance={3.2} decay={1.7} />
    <Glow tex={tex} p={[0, 0.9, 0.36]} size={[0.9 + trayLight * 0.5, 0.42 + trayLight * 0.3]} color={C.amber} o={0.12 + trayLight * 0.5} />
    {/* tray: an open dish that sticks out */}
    <Box p={[0, 0.735, 0.42]} s={[0.62, 0.03, 0.3]} color="#3b484f" rough={0.4} metal={0.6} />
    <Box p={[-0.31, 0.785, 0.42]} s={[0.025, 0.1, 0.3]} color="#34414a" rough={0.4} metal={0.6} />
    <Box p={[0.31, 0.785, 0.42]} s={[0.025, 0.1, 0.3]} color="#34414a" rough={0.4} metal={0.6} />
    <Box p={[0, 0.772, 0.572]} s={[0.645, 0.074, 0.025]} color="#34414a" rough={0.4} metal={0.6} />
    {children}
  </group>
);

/* where ticket i rests in the tray (fanned, slightly random but always the same) and how it gets there.
   k = 0 at the slot, 1 at rest. */
export const ticketRest = (i: number) => ({ x: -0.16 + i * 0.075 + (rnd(i + 3) - 0.5) * 0.02, z: TRAY[2] + (rnd(i + 11) - 0.5) * 0.05, y: TRAY[1] + 0.004 + i * 0.0045, yaw: (rnd(i + 5) - 0.5) * 0.7 + (i - 2) * 0.1 });
export const TrayTicket: React.FC<{ tex: Tex; i: number; k: number; lift?: number; glow?: number }> = ({ tex, i, k, lift = 0, glow = 0.12 }) => {
  if (k <= 0) return null;
  const r = ticketRest(i);
  const out = Math.min(1, k / 0.45);                 // pushed out of the slot
  const fall = Math.max(0, (k - 0.45) / 0.55);       // tips over and drops
  const b = fall < 0.72 ? (fall / 0.72) ** 2 : 1 - 0.14 * Math.sin(((fall - 0.72) / 0.28) * Math.PI);   // one small bounce
  const x = r.x * (out * 0.3 + b * 0.7);
  const y = SLOT[1] - 0.02 * out + (r.y - SLOT[1] + 0.02) * b + lift;
  const z = SLOT[2] + 0.03 + out * 0.07 + (r.z - SLOT[2] - 0.1) * b;
  const rx = -0.25 * out - (Math.PI / 2 - 0.25) * Math.min(1, fall * 1.3);
  return <Card map={tex.ticket} w={TICKET.w} h={TICKET.h} p={[x, y, z]} r={[rx, 0, r.yaw * Math.min(1, fall * 1.3)]} emissive={glow} />;
};

/* ---------------------------------------------------------------- the train: a plain light body, a lit window band, sliding doors */
export const Train: React.FC<{ tex: Tex; x: number; z: number; open: number; face?: 1 | -1 }> = ({ tex, x, z, open, face = -1 }) => {
  const fz = z + face * 1.36;   // the side that faces the platform
  const wins = []; const doors = [];
  for (let i = -5; i <= 5; i++) {
    const cx = i * 4.6;
    wins.push(<Box key={'w' + i} p={[cx + 2.3, 2.0, fz]} s={[2.2, 0.86, 0.03]} color="#1a1408" emissive="#ffd9a0" ei={1.25} cast={false} />);
    const slide = open * 0.62;
    doors.push(
      <group key={'d' + i} position={[cx, 0, fz]}>
        <Box p={[0, 1.42, -face * 0.05]} s={[1.5, 2.1, 0.02]} color="#2a2012" emissive="#ffe2b5" ei={0.5 + open * 1.1} cast={false} />
        {[-1, 1].map((sgn) => (
          <group key={sgn} position={[sgn * (0.375 + slide), 0, face * 0.02]}>
            <Box p={[0, 1.42, 0]} s={[0.74, 2.1, 0.05]} color="#30414a" rough={0.4} metal={0.3} />
            <Box p={[0, 1.78, face * 0.03]} s={[0.46, 0.9, 0.02]} color="#1a1408" emissive="#ffd9a0" ei={1.0} cast={false} />
          </group>
        ))}
        {open > 0.05 ? <Glow tex={tex} p={[0, 1.3, face * 0.5]} size={[3.2, 3.6]} color="#ffd9a0" o={0.22 * open} /> : null}
      </group>);
  }
  return (
    <group position={[x, 0, 0]}>
      <Box p={[0, 1.85, z]} s={[52, 3.0, 2.7]} color="#c4cbc9" rough={0.35} metal={0.25} />
      <Box p={[0, 0.2, z]} s={[52, 0.4, 2.5]} color="#0c1012" rough={0.9} cast={false} />
      <Box p={[0, 1.18, fz]} s={[52, 0.07, 0.02]} color="#1d8f86" emissive="#2fd0c0" ei={0.5} cast={false} />
      <Box p={[0, 3.25, fz]} s={[52, 0.2, 0.02]} color="#8f9896" rough={0.4} cast={false} />
      {wins}{doors}
    </group>
  );
};

/* ---------------------------------------------------------------- set 1: the station
   The machine stands free on the platform with its back to the track. The train stops behind it, at z = -8,
   so a camera in front of the machine sees the tray close and the train far. */
export const Station: React.FC<{ tex: Tex; children?: React.ReactNode; warm?: number; dim?: number }> = ({ tex, children, warm = 1, dim = 1 }) => {
  const wallTex = React.useMemo(() => { const t = tex.tiles.clone(); t.repeat.set(14, 2.2); t.needsUpdate = true; return t; }, [tex]);
  const strips = []; let n = 0;
  for (const z of [-4.7, -1.3, 2.6]) for (let i = -3; i <= 3; i++) {
    const x = i * 4.4 + (z < -3 ? 2.2 : 0);
    strips.push(<Box key={n++} p={[x, 4.32, z]} s={[2.6, 0.05, 0.14]} color="#111" emissive={C.cool} ei={3.2 * dim} cast={false} receive={false} />);
    strips.push(<Glow key={n++} tex={tex} p={[x, 4.25, z]} size={[4.4, 1.0]} color={C.cool} o={0.3 * dim} />);
  }
  return (
    <group>
      <color attach="background" args={[C.deep]} />
      <fog attach="fog" args={[C.deep, 9, 34]} />
      <hemisphereLight args={['#7fa4b4', '#0a1014', 0.5 * dim]} />
      {/* key: cool overhead light with the only shadows in the set */}
      <Spot p={[2.4, 4.25, 4.0]} to={[0, 0.6, 0.9]} color="#cfeef5" i={95 * dim} angle={0.8} pen={0.85} />
      <pointLight position={[-4, 3.6, -3.0]} color={C.cool} intensity={14 * dim} distance={14} decay={1.6} />
      <pointLight position={[5, 3.6, -4.2]} color={C.cool} intensity={14 * dim} distance={14} decay={1.6} />
      {/* floor: slightly glossy, so every lamp leaves a streak */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow><planeGeometry args={[70, 30]} /><meshStandardMaterial color="#2a343a" roughness={0.36} metalness={0.25} /></mesh>
      {/* platform edge, the track, the far wall behind the train */}
      <Box p={[0, 0.006, -6.18]} s={[70, 0.012, 0.22]} color="#b8962a" rough={0.7} cast={false} />
      <Box p={[0, -0.5, -8.4]} s={[70, 1, 4]} color="#05080a" cast={false} />
      <mesh position={[0, 2.2, -10.2]} receiveShadow><planeGeometry args={[70, 4.6]} /><meshStandardMaterial map={wallTex} roughness={0.55} metalness={0.1} /></mesh>
      <Box p={[0, 1.6, -10.16]} s={[70, 0.1, 0.03]} color="#0f1a1e" emissive={C.amber} ei={0.7 * warm} cast={false} />
      <mesh rotation={[Math.PI / 2, 0, 0]} position={[0, 4.4, 0]}><planeGeometry args={[70, 30]} /><meshStandardMaterial color="#10171b" roughness={0.9} /></mesh>
      {[-4.6, 6.9, -13.5, 15].map((x) => <Box key={x} p={[x, 2.2, -3.3]} s={[0.8, 4.4, 0.8]} color="#2c3a41" rough={0.5} metal={0.1} />)}
      {strips}
      {children}
    </group>
  );
};

/* ---------------------------------------------------------------- set 2: inside the metro car (runs along X)
   Tunnel lamps slide past the windows: speed gives the ride. */
export const Car: React.FC<{ tex: Tex; t: number; children?: React.ReactNode }> = ({ tex, t, children }) => {
  const items = []; let n = 0;
  for (const sgn of [-1, 1]) {
    const z = sgn * 1.3;
    items.push(<Box key={n++} p={[5, 0.48, z]} s={[18, 0.96, 0.06]} color="#c9d0ce" rough={0.5} />);
    items.push(<Box key={n++} p={[5, 2.1, z]} s={[18, 0.42, 0.06]} color="#c9d0ce" rough={0.5} />);
    items.push(<Box key={n++} p={[5, 1.43, z + sgn * 0.08]} s={[18, 0.94, 0.02]} color="#04070a" rough={0.2} cast={false} />);
    for (let i = 0; i < 5; i++) items.push(<Box key={n++} p={[-2 + i * 3.6, 1.43, z]} s={[0.16, 0.94, 0.07]} color="#b3bbb9" rough={0.5} />);
    /* tunnel lamps streaking backwards */
    for (let i = 0; i < 7; i++) { const x = ((i * 4.7 - t * 17 + sgn * 1.3) % 28 + 28) % 28 - 8; items.push(<Box key={n++} p={[x, 1.62, z + sgn * 0.06]} s={[1.5, 0.05, 0.01]} color="#000" emissive="#ffe9c4" ei={2.4} cast={false} receive={false} />); }
    /* benches */
    for (let i = 0; i < 4; i++) { const x = 1.1 + i * 3.6; items.push(<Box key={n++} p={[x, 0.42, z - sgn * 0.3]} s={[2.2, 0.14, 0.5]} color="#2b7f88" rough={0.8} />); items.push(<Box key={n++} p={[x, 0.75, z - sgn * 0.09]} s={[2.2, 0.56, 0.1]} color="#256f78" rough={0.8} />); }
    /* poles */
    for (let i = 0; i < 5; i++) items.push(<mesh key={n++} position={[-0.7 + i * 3.6, 1.15, sgn * 0.72]} castShadow><cylinderGeometry args={[0.024, 0.024, 2.3, 16]} /><meshStandardMaterial color="#c8d0d3" roughness={0.25} metalness={0.85} /></mesh>);
  }
  for (let i = 0; i < 4; i++) {
    items.push(<Box key={n++} p={[0.8 + i * 3.4, 2.27, 0]} s={[2.4, 0.03, 0.3]} color="#222" emissive="#fff4dc" ei={2.6} cast={false} receive={false} />);
    items.push(<Glow key={n++} tex={tex} p={[0.8 + i * 3.4, 2.2, 0]} size={[3.4, 0.9]} color="#fff0d0" o={0.22} />);
  }
  return (
    <group>
      <color attach="background" args={['#05080a']} />
      <fog attach="fog" args={['#0b1114', 9, 26]} />
      <hemisphereLight args={['#fff1d8', '#1a2226', 0.55]} />
      <Spot p={[1.2, 2.25, 0.3]} to={[4.2, 0.4, 0]} color="#fff3dd" i={34} angle={1.0} pen={0.9} far={14} />
      <pointLight position={[6.5, 2.0, 0]} color="#ffe9c4" intensity={7} distance={9} decay={1.6} />
      <Box p={[5, -0.03, 0]} s={[18, 0.06, 2.6]} color="#2b353a" rough={0.5} metal={0.15} />
      <Box p={[5, 2.33, 0]} s={[18, 0.06, 2.6]} color="#d3d8d5" rough={0.7} cast={false} />
      <Box p={[13.5, 1.15, 0]} s={[0.1, 2.3, 2.6]} color="#3a474e" rough={0.6} />
      <Box p={[13.44, 1.2, 0]} s={[0.02, 1.9, 0.9]} color="#0b1114" rough={0.3} cast={false} />
      {items}
      {children}
    </group>
  );
};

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
