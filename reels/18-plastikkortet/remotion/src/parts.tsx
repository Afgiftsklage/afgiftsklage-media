/* The sets of Reel 18: the station (a dark December morning, and the same station in daylight), inside the train,
   the December calendar, and the dark desk. The train, platform, figures and phone are the shared Blender-built kit
   (pipeline3d/assets). Generic shapes and colours only: no company's livery, logo or uniform. */
import React from 'react';
import * as THREE from 'three';
import { useThree } from '@react-three/fiber';
import { C, rnd } from './lib';
import type { Tex } from './tex';
import { KitEnv, Platform, RAIL, Trainset, stationSign } from './kit';

type V3 = [number, number, number];

/* ---------------------------------------------------------------- shared geometry and materials */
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
export const Card: React.FC<{ map: THREE.Texture; w: number; h: number; p: V3; r?: V3; thick?: number; scale?: number; emissive?: number }> = ({ map, w, h, p, r = [0, 0, 0], thick = 0.004, scale = 1, emissive = 0 }) => {
  const face = React.useMemo(() => new THREE.MeshStandardMaterial({ map, roughness: 0.85, emissiveMap: map, emissive: new THREE.Color('#fff'), emissiveIntensity: 0 }), [map]);
  face.emissiveIntensity = emissive;   // a little self-light keeps text readable in dark shots
  return (
    <mesh position={p} rotation={r} scale={[w * scale, h * scale, thick]} geometry={unitBox} castShadow receiveShadow
      material={[paperMat, paperMat, paperMat, paperMat, face, paperMat]} />
  );
};
/* a flat, see-through decal (stamps, labels): sits a hair above the surface */
export const Decal: React.FC<{ map?: THREE.Texture; color?: string; w: number; h: number; p: V3; r?: V3; o?: number; sx?: number; sy?: number; glow?: boolean }> =
  ({ map, color = '#fff', w, h, p, r = [0, 0, 0], o = 1, sx = 1, sy = 1, glow }) => (
    <group position={p} rotation={r}>
      <mesh scale={[w * sx, h * sy, 1]}>
        <planeGeometry args={[1, 1]} />
        <meshBasicMaterial map={map} color={color} transparent opacity={o} depthWrite={false} toneMapped={false} blending={glow ? THREE.AdditiveBlending : THREE.NormalBlending} side={THREE.DoubleSide} />
      </mesh>
    </group>
  );

/* ---------------------------------------------------------------- the phone (stands upright at the origin, screen to +Z)
   Drawn here rather than with the kit phone so the screen can glow and dim in the dark shots. */
export const PHONE = { w: 0.074, h: 0.156 };
export const Phone: React.FC<{ screen: THREE.Texture; glow?: number; color?: string }> = ({ screen, glow = 1, color = '#0d1115' }) => (
  <group>
    <mesh castShadow><boxGeometry args={[PHONE.w, PHONE.h, 0.009]} /><meshStandardMaterial color={color} roughness={0.3} metalness={0.5} /></mesh>
    <mesh position={[0, 0, 0.0047]}><planeGeometry args={[PHONE.w - 0.008, PHONE.h - 0.01]} /><meshBasicMaterial map={screen} toneMapped={false} color={new THREE.Color(glow, glow, glow)} /></mesh>
  </group>
);

/* ---------------------------------------------------------------- set 1: the station
   The kit platform (edge at z = 0, running to +Z, 26 m long) with a second one beside it so the platform is long
   enough for the train, the track at z = -1.6, a ground plane and a sky.
   night: 07:40 on 8 December, before sunrise: dark sky, the platform lamps and the train's own light.
   The train is two cars; trainX is its middle. Car 1's rear door (x = trainX + 9.45 - 5.2) is the door you use. */
export const TRAIN = { cars: 2, car: RAIL.train.length + 0.3, doorOff: (RAIL.train.length + 0.3) / 2 - 5.2 };
export const DOOR_AT_ZERO = -TRAIN.doorOff;      // trainX that puts your door at x = 0
export const Station: React.FC<{ tex: Tex; night: boolean; trainX: number | null; doors?: number; cabin?: number; children?: React.ReactNode }> = ({ tex, night, trainX, doors = 0, cabin, children }) => {
  const sign = React.useMemo(() => stationSign('Maribo'), []);
  const items: React.ReactNode[] = [];
  /* a few houses and trees beyond the track, as dark shapes (windows lit at night) */
  for (let i = 0; i < 10; i++) {
    const x = -46 + i * 10 + rnd(i) * 3; const h = 4 + rnd(i + 9) * 3; const zz = -16 - rnd(i + 4) * 6;
    items.push(<Box key={'h' + i} p={[x, -1.2 + h / 2, zz]} s={[6 + rnd(i + 2) * 3, h, 6]} color={night ? '#151b22' : ['#c9795b', '#d9c9a3', '#7d93a1', '#b5533f', '#e0d6c2'][i % 5]} rough={0.9} cast={false} />);
    items.push(<Box key={'r' + i} p={[x, -1.2 + h + 0.9, zz]} s={[6.4 + rnd(i + 2) * 3, 1.8, 4]} r={[0, 0, 0]} color={night ? '#0e1318' : '#5b4a42'} rough={0.9} cast={false} />);
    if (night && rnd(i + 30) > 0.35) items.push(<Box key={'w' + i} p={[x - 1 + rnd(i) * 2, -1.2 + h * 0.55, zz + 3.02]} s={[0.9, 0.7, 0.02]} color="#000" emissive="#ffc778" ei={1.4} cast={false} />);
  }
  for (let i = 0; i < 8; i++) {
    const x = -40 + i * 12 + rnd(i + 50) * 4;
    items.push(<mesh key={'t' + i} position={[x, 1.6, -10 - rnd(i) * 3]} scale={[2.2, 3.2, 2.2]}><icosahedronGeometry args={[1, 1]} /><meshStandardMaterial color={night ? '#0b1210' : '#4b7a45'} roughness={0.95} flatShading /></mesh>);
  }
  return (
    <group>
      {night ? (
        <>
          <color attach="background" args={['#070b12']} />
          <fog attach="fog" args={['#0a111b', 28, 90]} />
          <mesh><sphereGeometry args={[80, 24, 16]} /><meshBasicMaterial map={tex.skyNight} side={THREE.BackSide} fog={false} toneMapped={false} /></mesh>
          <KitEnv mode="night" intensity={0.7} />
          <hemisphereLight args={['#4a5f7a', '#0a0d10', 0.55]} />
          {/* the two platform lamps: warm pools of light */}
          {[-8, 8, 18, 34].map((x) => <Spot key={x} p={[x, 4.1, 3.2]} to={[x, 0, 1.8]} color="#ffd9a0" i={60} angle={0.85} pen={0.8} far={14} size={1024} />)}
          {[-8, 8, 18, 34].map((x) => <Glow key={'g' + x} tex={tex} p={[x, 4.15, 3.2]} size={1.6} color="#ffd59a" o={0.55} />)}
        </>
      ) : (
        <>
          <color attach="background" args={['#a9d0ec']} />
          <fog attach="fog" args={['#cfe2ee', 40, 140]} />
          <mesh><sphereGeometry args={[80, 24, 16]} /><meshBasicMaterial map={tex.skyDay} side={THREE.BackSide} fog={false} toneMapped={false} /></mesh>
          <KitEnv mode="day" intensity={0.6} />
          <hemisphereLight args={['#d6e8fa', '#8a8478', 1.1]} />
          <SunLight />
        </>
      )}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -1.2, -6]} receiveShadow><planeGeometry args={[260, 60]} /><meshStandardMaterial color={night ? '#0c1013' : '#6f7562'} roughness={0.95} /></mesh>
      <Platform x={0} sign={sign} lamps={night ? 2.2 : 0} />
      <Platform x={26} hide={['sign', 'bench']} lamps={night ? 2.2 : 0} />
      {/* the track runs on beyond the platforms */}
      <Platform x={-26} hide={['platform', 'bench', 'lamp_a', 'lamp_b', 'sign']} />
      <Platform x={52} hide={['platform', 'bench', 'lamp_a', 'lamp_b', 'sign']} />
      {items}
      {trainX !== null ? <Trainset kind="train" cars={TRAIN.cars} x={trainX} z={RAIL.train.trackZ} doors={{ r: doors }} lights={night ? 1.6 : 1.0} cabin={cabin ?? (night ? 1.3 : 0.6)} /> : null}
      {night && trainX !== null ? <pointLight position={[trainX, 1.6, -1.6]} color="#fff1d6" intensity={6} distance={14} decay={1.6} /> : null}
      {/* the light from the open door falls on the platform, and a lamp over the door area keeps the figure readable */}
      {night && trainX !== null ? <pointLight position={[0, 1.4, -0.9]} color="#fff0d2" intensity={4 * doors + 1} distance={6} decay={1.5} /> : null}
      {night ? <Spot p={[1.5, 4.2, 3.6]} to={[0, 0.6, 0.6]} color="#ffe2b8" i={38} angle={0.6} pen={0.9} far={12} size={1024} /> : null}
      {children}
    </group>
  );
};
const SunLight: React.FC = () => {
  const ref = React.useRef<THREE.DirectionalLight>(null);
  const scene = useThree((s) => s.scene);
  React.useLayoutEffect(() => {
    const l = ref.current!; scene.add(l.target); l.target.position.set(0, 0, 0); l.target.updateMatrixWorld();
    const c = l.shadow.camera as THREE.OrthographicCamera; c.left = -22; c.right = 22; c.top = 22; c.bottom = -22; c.near = 1; c.far = 80; c.updateProjectionMatrix();
    return () => { scene.remove(l.target); };
  });
  return <directionalLight ref={ref} position={[-12, 20, 16]} color="#fff3dc" intensity={3.4} castShadow shadow-mapSize={[2048, 2048]} shadow-bias={-0.0006} shadow-normalBias={0.03} />;
};

/* ---------------------------------------------------------------- set 2: inside the train, before sunrise
   One kit car, seen from inside. The windows are dark with a few lights sliding past (the ride). The car is placed so
   that YOUR seat (aisle side, facing forward) is near the origin. */
export const TrainInside: React.FC<{ tex: Tex; t: number; speed?: number; warm?: boolean; children?: React.ReactNode }> = ({ tex, t, speed = 16, warm = false, children }) => {
  const lights: React.ReactNode[] = [];
  for (let i = 0; i < 14; i++) {
    const span = 120; const x = ((i * 9.3 - t * speed) % span + span) % span - span / 2;
    const far = rnd(i + 3) > 0.5; const z = far ? -20 : 18; const y = 0.5 + rnd(i) * 2;
    lights.push(<Glow key={i} tex={tex} p={[x, y, z * (rnd(i + 7) > 0.5 ? 1 : -1)]} size={far ? 0.8 : 0.5} color={rnd(i + 11) > 0.5 ? '#ffcf8a' : '#cfe6ff'} o={0.7} />);
  }
  return (
    <group>
      <color attach="background" args={['#05080d']} />
      <KitEnv mode="night" intensity={warm ? 0.35 : 0.5} />
      <hemisphereLight args={warm ? ['#6f86a8', '#1a1512', 0.32] : ['#c9d4de', '#2a2622', 0.7]} />
      <pointLight position={[0.5, 2.3, 0]} color={warm ? '#ffe2bd' : '#f3f6ff'} intensity={warm ? 3 : 5} distance={9} decay={1.4} />
      <pointLight position={[-4, 2.3, 0]} color={warm ? '#ffe2bd' : '#f3f6ff'} intensity={warm ? 2.5 : 4} distance={9} decay={1.4} />
      <group position={[-2.23, 0, 0]}>{/* puts a seat cushion (car x = -0.57 + 0.57) at x = 0 */}
        <Trainset kind="train" cars={1} x={0} z={0} lights={0} cabin={1.6} />
      </group>
      {lights}
      {children}
    </group>
  );
};

/* ---------------------------------------------------------------- set 3: the December calendar, a dark set with glow
   Seven columns (Monday first), five rows. 1 December 2025 was a Monday, so the 1st sits top left.
   Tile centres: calPos(day). The tiles lie flat; the camera looks down at them. */
export const CAL = { tile: 1.0, gap: 0.12 };
export const calPos = (d: number): [number, number] => {
  const i = d - 1; const col = i % 7, row = Math.floor(i / 7);
  const step = CAL.tile + CAL.gap;
  return [(col - 3) * step, (row - 2) * step];
};
export type TileLook = { color: string; lift?: number; glow?: number; o?: number };
export const Calendar: React.FC<{ tex: Tex; look: (d: number) => TileLook; children?: React.ReactNode }> = ({ tex, look, children }) => {
  const step = CAL.tile + CAL.gap;
  return (
    <group>
      <color attach="background" args={['#05080b']} />
      <fog attach="fog" args={['#05080b', 9, 26]} />
      <hemisphereLight args={['#93a9b8', '#06090c', 0.5]} />
      <Spot p={[-2.5, 9, 6]} to={[0, 0, 0]} color="#fff0d8" i={90} angle={0.55} pen={1} far={22} />
      <pointLight position={[3, 1.5, -3]} color={C.cool} intensity={1.5} distance={10} decay={1.4} />
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.02, 0]} receiveShadow><planeGeometry args={[40, 40]} /><meshStandardMaterial color="#10171c" roughness={0.65} metalness={0.2} /></mesh>
      <Decal map={tex.month} w={7.84} h={0.96} p={[-0.2, 0.002, -2 * step - 1.62]} r={[-Math.PI / 2, 0, 0]} />
      <Decal map={tex.weekdays} w={7 * step} h={0.62} p={[0, 0.002, -2 * step - 0.82]} r={[-Math.PI / 2, 0, 0]} />
      {Array.from({ length: 31 }, (_, i) => {
        const d = i + 1; const [x, z] = calPos(d); const l = look(d); const lift = l.lift ?? 0;
        return (
          <group key={d} position={[x, lift, z]}>
            <mesh position={[0, 0.04, 0]} castShadow receiveShadow geometry={unitBox} scale={[CAL.tile, 0.08, CAL.tile]}>
              <meshStandardMaterial color={l.color} roughness={0.55} metalness={0.05} transparent={l.o !== undefined} opacity={l.o ?? 1} />
            </mesh>
            <Decal map={tex.days[i]} w={CAL.tile} h={CAL.tile} p={[0, 0.082, 0]} r={[-Math.PI / 2, 0, 0]} o={l.o ?? 1} />
            {(l.glow ?? 0) > 0.02 ? <Glow tex={tex} p={[0, 0.3, 0]} size={2.2} color={l.color} o={0.28 * (l.glow ?? 0)} /> : null}
          </group>
        );
      })}
      {children}
    </group>
  );
};

/* ---------------------------------------------------------------- set 4: the dark desk (the slip, the phone, the letter) */
export const Desk: React.FC<{ tex: Tex; children?: React.ReactNode; red?: number; lamp?: number }> = ({ children, red = 0, lamp = 13 }) => (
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
