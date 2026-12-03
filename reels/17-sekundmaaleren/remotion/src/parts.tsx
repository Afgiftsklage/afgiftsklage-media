/* The kit: figures, the bus, the phone, slips, and the sets (daylight street with a bus stop, inside the bus, the crowd of 216, the desk).
   Plain three.js through React Three Fiber. Generic shapes and colours only: no company's livery, logo or uniform. */
import React from 'react';
import * as THREE from 'three';
import { useThree } from '@react-three/fiber';
import { C, lerp, rnd } from './lib';
import type { Tex } from './tex';
import { Bus as KitBus, KitEnv } from './kit';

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

/* ---------------------------------------------------------------- daylight
   One sun with shadows, a sky dome, light haze. Everything outdoors uses this, so all street shots match. */
export const Daylight: React.FC<{ tex: Tex; at?: V3 }> = ({ tex, at = [0, 0, 0] }) => {
  const ref = React.useRef<THREE.DirectionalLight>(null);
  const scene = useThree((s) => s.scene);
  React.useLayoutEffect(() => {
    const l = ref.current!; scene.add(l.target); l.target.position.set(at[0], 0, at[2]); l.target.updateMatrixWorld();
    const c = l.shadow.camera as THREE.OrthographicCamera; c.left = -24; c.right = 24; c.top = 24; c.bottom = -24; c.near = 1; c.far = 80; c.updateProjectionMatrix();
    return () => { scene.remove(l.target); };
  });
  return (
    <>
      <color attach="background" args={['#a9d0ec']} />
      <fog attach="fog" args={['#cfe2ee', 40, 150]} />
      <mesh position={[at[0], 0, at[2]]}><sphereGeometry args={[70, 24, 16]} /><meshBasicMaterial map={tex.sky} side={THREE.BackSide} fog={false} toneMapped={false} /></mesh>
      <KitEnv mode="day" intensity={0.55} />
      <hemisphereLight args={['#d6e8fa', '#8a8478', 1.15]} />
      <directionalLight ref={ref} position={[at[0] - 13, 20, at[2] + 14]} color="#fff3dc" intensity={3.6} castShadow shadow-mapSize={[2048, 2048]} shadow-bias={-0.0006} shadow-normalBias={0.03} />
    </>
  );
};

/* ---------------------------------------------------------------- the bus
   The model is the shared Blender-built bus from the asset kit (pipeline3d/assets, bus.glb), painted petrol here:
   a plain colour, no company's livery. This wrapper keeps the Reel's own coordinates:
   local origin = the middle of the FRONT door, on the road, on the door side. The bus points to +X, the doors face +Z.
   sign = the line number texture; open = doors 0..1; roll = wheel angle; lean = nose up (pulling away). */
const KB = { doorX: 4.15, half: 1.275, wheel: 0.48 };
export const BUS = { front: 5.2 - KB.doorX, rear: -5.2 - KB.doorX, top: 3.02, width: 2.55, floor: 0.4 };
export const Bus: React.FC<{ tex: Tex; x: number; sign: THREE.Texture; open?: number; roll?: number; lean?: number; inside?: React.ReactNode; brake?: number; driver?: boolean }> = ({ x, sign, open = 0, roll = 0, lean = 0, inside, brake = 0, driver = true }) => (
  <group position={[x - KB.doorX, 0, -KB.half]}>
    <KitBus color={C.bus} sign={sign} doors={{ front: open, mid: open }} travel={roll * 0.5} pitch={lean} tail={0.8 + brake * 2} cabin={0.9}>
      {/* somebody drives it: a plain grey figure in the cab */}
      {driver ? <Pawn x={4.12} z={-0.72} y={0.6} color="#6d7880" scale={0.82} turn={Math.PI / 2} /> : null}
      <group position={[KB.doorX, 0, KB.half]}>{inside}</group>
    </KitBus>
  </group>
);

/* ---------------------------------------------------------------- set 1: the street
   Road along X. The bus drives in the near lane (door side at z = 0), the kerb is at z = 0.5, the pavement beyond.
   ox = how far the world has scrolled (for the shots where the camera rides along with the bus).
   stopX = where the bus stop is (shelter and sign), or null. */
const HOUSES = [['#c9795b', 11, 0], ['#d9c9a3', 8.5, 1], ['#7d93a1', 12.5, 2], ['#b5533f', 9.5, 0], ['#e0d6c2', 13, 1], ['#8a6f5a', 8, 2], ['#c58f4e', 10.5, 1], ['#9aa58c', 12, 0], ['#d4b08a', 9, 2], ['#6f8792', 11.5, 1], ['#bf6a50', 8.5, 0], ['#d9d2bf', 12.5, 2]] as const;
const wrap = (x: number, span: number) => ((x % span) + span) % span - span / 2;
export const KERB = 0.5, WALK_Y = 0.1;
export const Street: React.FC<{ tex: Tex; ox?: number; stopX?: number | null; lightAt?: V3; children?: React.ReactNode }> = ({ tex, ox = 0, stopX = 0, lightAt, children }) => {
  const items: React.ReactNode[] = []; let n = 0;
  const SPAN = HOUSES.length * 7.2;
  HOUSES.forEach(([col, h, v], i) => {
    const x = wrap(i * 7.2 - ox + SPAN / 2, SPAN);
    const hh = h * 0.72;
    items.push(<Box key={n++} p={[x, hh / 2, -19]} s={[7.0, hh, 6]} color={col} rough={0.8} map={tex.facades[v]} />);
    items.push(<Box key={n++} p={[x, hh + 0.12, -19]} s={[7.2, 0.24, 6.2]} color="#4b4f54" rough={0.8} cast={false} />);
  });
  for (let i = 0; i < 9; i++) {   // trees on the far pavement
    const x = wrap(i * 9.6 + 3 - ox + 43.2, 86.4); const s = 0.9 + rnd(i + 2) * 0.35;
    items.push(<mesh key={n++} position={[x, 1.3, -7.6]} castShadow><cylinderGeometry args={[0.11, 0.15, 2.6, 10]} /><meshStandardMaterial color="#4a3a2c" roughness={0.9} /></mesh>);
    items.push(<mesh key={n++} position={[x, 3.5 * s, -7.6]} scale={[1.5 * s, 1.7 * s, 1.5 * s]} castShadow><icosahedronGeometry args={[1, 1]} /><meshStandardMaterial color={i % 2 ? '#3f7a45' : '#4f8f4a'} roughness={0.9} flatShading /></mesh>);
  }
  for (let i = 0; i < 6; i++) {   // street lamps on the near pavement
    const x = wrap(i * 16 + 7 - ox + 48, 96);
    items.push(<mesh key={n++} position={[x, 2.7, 0.95]} castShadow><cylinderGeometry args={[0.04, 0.055, 5.2, 10]} /><meshStandardMaterial color="#8a949a" roughness={0.5} metalness={0.2} /></mesh>);
    items.push(<Box key={n++} p={[x, 5.3, 0.45]} s={[0.14, 0.07, 1.1]} color="#8a949a" rough={0.5} metal={0.2} />);
  }
  for (let i = 0; i < 30; i++) {  // lane marking
    const x = wrap(i * 4 - ox + 60, 120);
    items.push(<Box key={n++} p={[x, 0.006, -3.0]} s={[1.7, 0.012, 0.13]} color="#d9d6cc" rough={0.8} cast={false} />);
  }
  const sx = stopX === null || stopX === undefined ? null : stopX - ox;
  return (
    <group>
      <Daylight tex={tex} at={lightAt} />
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, -3]} receiveShadow><planeGeometry args={[260, 7.2]} /><meshStandardMaterial color={C.road} roughness={0.78} metalness={0.05} /></mesh>
      <Box p={[0, WALK_Y / 2, KERB + 12]} s={[260, WALK_Y, 24]} color={C.walk} rough={0.9} cast={false} />
      <Box p={[0, WALK_Y / 2 + 0.005, KERB + 0.09]} s={[260, WALK_Y + 0.01, 0.18]} color={C.curb} rough={0.8} cast={false} />
      <Box p={[0, WALK_Y / 2, -6.6 - 10]} s={[260, WALK_Y, 20]} color="#a9a498" rough={0.9} cast={false} />
      {items}
      {sx !== null && Math.abs(sx) < 60 ? (
        <group position={[sx, WALK_Y, 0]}>
          {/* the shelter: glass back and side, a roof, a bench */}
          <Box p={[-3.6, 2.42, 2.5]} s={[3.4, 0.1, 1.5]} color="#2f3a40" rough={0.5} metal={0.3} />
          {[-5.2, -2.0].map((px) => <Box key={px} p={[px, 1.2, 3.15]} s={[0.09, 2.4, 0.09]} color="#2f3a40" rough={0.5} metal={0.3} />)}
          <Box p={[-3.6, 1.3, 3.18]} s={[3.2, 2.0, 0.03]} color="#b9d9e6" rough={0.1} metal={0.2} opacity={0.34} cast={false} />
          <Box p={[-5.2, 1.3, 2.5]} s={[0.03, 2.0, 1.3]} color="#b9d9e6" rough={0.1} metal={0.2} opacity={0.34} cast={false} />
          <Box p={[-3.6, 0.48, 2.85]} s={[2.4, 0.07, 0.42]} color="#7b5a3c" rough={0.7} />
          {/* the stop sign */}
          <mesh position={[1.25, 1.5, 0.95]} castShadow><cylinderGeometry args={[0.04, 0.04, 3.0, 10]} /><meshStandardMaterial color="#3d464c" roughness={0.5} metalness={0.5} /></mesh>
          <Box p={[1.25, 2.72, 0.95]} s={[0.56, 0.56, 0.04]} color="#fff" rough={0.6} map={tex.stop} />
        </group>
      ) : null}
      {children}
    </group>
  );
};

/* ---------------------------------------------------------------- the phone (stands upright at the origin, screen to +Z)
   knob = how far the swipe has come (0..1), or null when the screen has no slider. thumb = 0..1 reach towards the screen. */
export const PHONE = { w: 0.074, h: 0.156 };
export const Phone: React.FC<{ screen: THREE.Texture; knob?: number | null; thumb?: number; glow?: number; color?: string }> = ({ screen, knob = null, thumb = 0, glow = 1, color = C.you }) => {
  const kx = knob === null ? 0 : lerp(-0.0205, 0.0205, knob); const ky = -0.0315;
  return (
    <group>
      <mesh castShadow><boxGeometry args={[PHONE.w, PHONE.h, 0.009]} /><meshStandardMaterial color="#0d1115" roughness={0.3} metalness={0.5} /></mesh>
      <mesh position={[0, 0, 0.0047]}><planeGeometry args={[PHONE.w - 0.008, PHONE.h - 0.01]} /><meshBasicMaterial map={screen} toneMapped={false} color={new THREE.Color(glow, glow, glow)} /></mesh>
      {knob !== null ? <mesh position={[kx, ky, 0.0052]}><circleGeometry args={[0.0082, 28]} /><meshBasicMaterial color="#ffffff" toneMapped={false} /></mesh> : null}
      {/* the touch: a soft ring around the knob while a finger is on it (no hand in frame: the figures have none) */}
      {knob !== null && thumb > 0.02 ? <mesh position={[kx, ky, 0.005]}><ringGeometry args={[0.0095, 0.0095 + 0.004 * thumb, 32]} /><meshBasicMaterial color="#ffffff" transparent opacity={0.55 * thumb} toneMapped={false} /></mesh> : null}
    </group>
  );
};

/* ---------------------------------------------------------------- set 2: inside the bus, behind the phone
   A window band with the street sliding past (speed gives the ride), a seat, warm daylight. Kept soft and simple: the phone is the picture. */
export const BusInside: React.FC<{ tex: Tex; t: number; sign: THREE.Texture; speed?: number; children?: React.ReactNode }> = ({ tex, t, sign, speed = 9, children }) => {
  /* You stand in the aisle of the same bus, looking forward over the phone: seats, poles, the driver, and the street
     coming towards you through the windows. The bus and the street are turned and moved so that the spot where you
     stand (STAND, in the bus model's own coordinates) is the origin of this set and "forward" is -Z. */
  const STAND = { x: -1.0, z: 0.12 }, TURN = Math.PI / 2 - 0.47;      // a little towards the windows, so seats and street are both in view
  const sx = STAND.x - KB.doorX, sz = STAND.z - KB.half, co = Math.cos(TURN), si = Math.sin(TURN);
  return (
    <group>
      <group position={[-(sx * co + sz * si), -BUS.floor, -(-sx * si + sz * co)]} rotation={[0, TURN, 0]}>
        <Street tex={tex} ox={70 + t * speed} stopX={null}>
          <Bus tex={tex} x={0} sign={sign} roll={(t * speed) / 0.5} />
        </Street>
      </group>
      <pointLight position={[0.3, 1.9, 0.7]} color="#fff1d6" intensity={1.4} distance={4} decay={1.6} />
      {children}
    </group>
  );
};

/* ---------------------------------------------------------------- set 3: the 216 decisions, one figure each
   col(i) gives each figure its colour, up(i) its hop. 12 across, 18 deep: a tall block for a tall frame. */
export const GRID = { cols: 12, rows: 18, gap: 0.92 };
export const gridPos = (i: number): [number, number] => [(i % GRID.cols - (GRID.cols - 1) / 2) * GRID.gap + (rnd(i * 3 + 1) - 0.5) * 0.16, (Math.floor(i / GRID.cols) - (GRID.rows - 1) / 2) * GRID.gap + (rnd(i * 7 + 2) - 0.5) * 0.16];
export const Crowd: React.FC<{ tex: Tex; look: (i: number) => { color: string; y: number; scale: number; glow: number } }> = ({ tex, look }) => {
  const items: React.ReactNode[] = [];
  for (let i = 0; i < GRID.cols * GRID.rows; i++) {
    const [x, z] = gridPos(i); const l = look(i);
    items.push(<Pawn key={i} x={x} z={z} y={l.y} color={l.color} scale={0.74 * l.scale} />);
    if (l.glow > 0.02) items.push(<Glow key={'g' + i} tex={tex} p={[x, 0.7, z]} size={1.9} color={l.color} o={0.2 * l.glow} />);
  }
  return (
    <group>
      <color attach="background" args={['#070b0f']} />
      <fog attach="fog" args={['#070b0f', 30, 64]} />
      <hemisphereLight args={['#a9bccb', '#1a2026', 1.0]} />
      <Spot p={[-7, 18, 12]} to={[0, 0, 0]} color="#fff3de" i={1500} angle={0.6} pen={0.9} far={60} />
      <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow><planeGeometry args={[120, 120]} /><meshStandardMaterial color="#1a232a" roughness={0.7} metalness={0.15} /></mesh>
      {items}
    </group>
  );
};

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
