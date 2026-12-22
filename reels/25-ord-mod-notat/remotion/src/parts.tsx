/* The sets of Reel 25: the dark desk (the reminder, the note, the complaint), the dark stage (the conductor's
   shout, the clock, the scale) and Haslev station in late-afternoon daylight (27 August, 16.37).
   The train, platform, figures, phone and card reader are the shared Blender-built kit (pipeline3d/assets).
   Generic shapes and colours only: no company's livery, logo or uniform. The kit train's red doors and stripe are
   repainted petrol so it does not read as any operator's train. */
import React from 'react';
import * as THREE from 'three';
import { useThree } from '@react-three/fiber';
import { C, rnd } from './lib';
import type { Tex } from './tex';
import { KitEnv, Platform, RAIL, RailCar, stationSign } from './kit';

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

/* ---------------------------------------------------------------- paper and devices */
export const Card: React.FC<{ map: THREE.Texture; w: number; h: number; p: V3; r?: V3; thick?: number; scale?: number; emissive?: number }> = ({ map, w, h, p, r = [0, 0, 0], thick = 0.004, scale = 1, emissive = 0 }) => {
  const face = React.useMemo(() => new THREE.MeshStandardMaterial({ map, roughness: 0.85, emissiveMap: map, emissive: new THREE.Color('#fff'), emissiveIntensity: 0 }), [map]);
  face.emissiveIntensity = emissive;   // a little self-light keeps text readable in dark shots
  return (
    <mesh position={p} rotation={r} scale={[w * scale, h * scale, thick]} geometry={unitBox} castShadow receiveShadow
      material={[paperMat, paperMat, paperMat, paperMat, face, paperMat]} />
  );
};
/* a flat, see-through decal: sits a hair above the surface */
export const Decal: React.FC<{ map?: THREE.Texture; color?: string; w: number; h: number; p: V3; r?: V3; o?: number; sx?: number; sy?: number; glow?: boolean }> =
  ({ map, color = '#fff', w, h, p, r = [0, 0, 0], o = 1, sx = 1, sy = 1, glow }) => (
    <group position={p} rotation={r}>
      <mesh scale={[w * sx, h * sy, 1]}>
        <planeGeometry args={[1, 1]} />
        <meshBasicMaterial map={map} color={color} transparent opacity={o} depthWrite={false} toneMapped={false} blending={glow ? THREE.AdditiveBlending : THREE.NormalBlending} side={THREE.DoubleSide} />
      </mesh>
    </group>
  );
/* the rail travel card, real size (85.6 x 54 mm); front faces +Z */
export const TravelCard: React.FC<{ tex: Tex; p: V3; r?: V3; s?: number }> = ({ tex, p, r = [0, 0, 0], s = 1 }) => (
  <group position={p} rotation={r} scale={s}><Card map={tex.card} w={0.0856} h={0.054} thick={0.0012} p={[0, 0, 0]} emissive={0.25} /></group>
);
/* the conductor's handheld: a generic rugged device, screen faces +Z, origin in the middle of the screen */
export const HANDHELD = { w: 0.084, h: 0.17, scrW: 0.068, scrH: 0.0975 };
export const Handheld: React.FC<{ screen: THREE.Texture; p: V3; r?: V3; s?: number; lit?: number }> = ({ screen, p, r = [0, 0, 0], s = 1, lit = 1 }) => (
  <group position={p} rotation={r} scale={s}>
    <Box p={[0, -0.03, -0.012]} s={[HANDHELD.w, HANDHELD.h, 0.024]} color="#1b2228" rough={0.55} metal={0.2} />
    <Box p={[0, -0.03, -0.012]} s={[HANDHELD.w + 0.006, HANDHELD.h * 0.7, 0.02]} color="#d9a531" rough={0.6} />
    <mesh position={[0, 0, 0.0005]}><planeGeometry args={[HANDHELD.scrW, HANDHELD.scrH]} /><meshBasicMaterial map={screen} toneMapped={false} color={new THREE.Color(lit, lit, lit)} /></mesh>
    {[0, 1, 2].map((i) => <Box key={i} p={[-0.022 + i * 0.022, -0.085, 0.001]} s={[0.016, 0.01, 0.004]} color="#37424c" rough={0.4} cast={false} />)}
  </group>
);

/* ---------------------------------------------------------------- set 1: the dark desk */
export const Desk: React.FC<{ children?: React.ReactNode; red?: number; lamp?: number }> = ({ children, red = 0, lamp = 22 }) => (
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

/* ---------------------------------------------------------------- set 2: the dark stage (figures at full size) */
export const Stage: React.FC<{ tex: Tex; children?: React.ReactNode; warm?: number; cool?: number; spotAt?: V3 }> = ({ tex, children, warm = 1, cool = 1, spotAt = [0, 0, 0] }) => (
  <group>
    <color attach="background" args={['#05080b']} />
    <fog attach="fog" args={['#05080b', 7, 22]} />
    <hemisphereLight args={['#8fa6b6', '#05080b', 0.35]} />
    <Spot p={[spotAt[0] - 1.6, 6.5, spotAt[2] + 2.6]} to={spotAt} color="#fff0d8" i={130 * warm} angle={0.36} pen={0.9} far={14} />
    <pointLight position={[spotAt[0] + 2.5, 2.2, spotAt[2] - 2.5]} color={C.cool} intensity={6 * cool} distance={8} decay={1.5} />
    <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow><planeGeometry args={[40, 40]} /><meshStandardMaterial color="#121a20" roughness={0.45} metalness={0.25} /></mesh>
    <Glow tex={tex} p={[spotAt[0], 0.05, spotAt[2]]} size={[3.4, 1.2]} color="#ffe6c0" o={0.12 * warm} />
    {children}
  </group>
);

/* the clock: a dial facing +Z, centre at the origin, radius 1. minutes = position of the minute hand (37 .. 44) */
export const Clock: React.FC<{ tex: Tex; minutes: number; from: number; wedge: number; hour?: number }> = ({ tex, minutes, from, wedge, hour = 16 }) => {
  const mA = (minutes / 60) * Math.PI * 2;
  const hA = (((hour % 12) + minutes / 60) / 12) * Math.PI * 2;
  const a1 = (from / 60) * Math.PI * 2;
  return (
    <group>
      <mesh position={[0, 0, -0.06]} rotation={[Math.PI / 2, 0, 0]} castShadow><cylinderGeometry args={[1.08, 1.08, 0.1, 64]} /><meshStandardMaterial color="#1c252c" roughness={0.4} metalness={0.5} /></mesh>
      <group position={[0, 0, -0.01]}><mesh><torusGeometry args={[1.07, 0.035, 12, 96]} /><meshStandardMaterial color="#c9d1d6" roughness={0.25} metalness={0.9} /></mesh></group>
      <Decal map={tex.dial} w={2.04} h={2.04} p={[0, 0, 0.0]} />
      {wedge > 0.001 ? (
        <mesh position={[0, 0, 0.004]} renderOrder={3}>
          <circleGeometry args={[0.9, 64, Math.PI / 2 - (a1 + (mA - a1)), mA - a1]} />
          <meshBasicMaterial color={C.signal} transparent opacity={0.55 * wedge} toneMapped={false} depthWrite={false} />
        </mesh>
      ) : null}
      {/* hands: hour, minute; each pivots at the centre and points up at angle 0 */}
      <group rotation={[0, 0, -hA]} position={[0, 0, 0.012]}><Box p={[0, 0.25, 0]} s={[0.07, 0.6, 0.012]} color="#141c24" rough={0.4} cast={false} /></group>
      <group rotation={[0, 0, -mA]} position={[0, 0, 0.02]}><Box p={[0, 0.38, 0]} s={[0.045, 0.86, 0.012]} color={C.lose} rough={0.4} cast={false} /></group>
      <mesh position={[0, 0, 0.03]}><cylinderGeometry args={[0.05, 0.05, 0.02, 24]} /><meshStandardMaterial color="#141c24" /></mesh>
    </group>
  );
};

/* the scale: pillar at the origin, beam at y = 1.9, pans hang 0.9 below the beam ends. tilt < 0 = right side down */
export const SCALE = { beamY: 1.9, half: 1.05, hang: 0.9 };
export const Scale: React.FC<{ tilt: number; left?: React.ReactNode; right?: React.ReactNode; glowR?: number; tex: Tex }> = ({ tilt, left, right, glowR = 0, tex }) => {
  const end = (sgn: number): V3 => [sgn * SCALE.half * Math.cos(tilt), SCALE.beamY + sgn * SCALE.half * Math.sin(tilt), 0];
  const pan = (sgn: number, content: React.ReactNode, g = 0) => {
    const e = end(sgn); const py = e[1] - SCALE.hang;
    return (
      <group key={sgn}>
        {[-1, 1].map((s2) => <mesh key={s2} position={[e[0] + s2 * 0.18, e[1] - SCALE.hang / 2, 0]} rotation={[0, 0, -s2 * 0.2]}><cylinderGeometry args={[0.006, 0.006, SCALE.hang * 1.02, 6]} /><meshStandardMaterial color="#c9d1d6" metalness={0.9} roughness={0.25} /></mesh>)}
        <mesh position={[e[0], py, 0]} castShadow receiveShadow><cylinderGeometry args={[0.42, 0.34, 0.06, 48]} /><meshStandardMaterial color="#c9a24a" metalness={0.85} roughness={0.3} emissive={C.amber} emissiveIntensity={g * 0.4} /></mesh>
        <group position={[e[0], py + 0.03, 0]}>{content}</group>
        {g > 0.01 ? <Glow tex={tex} p={[e[0], py + 0.3, 0.1]} size={1.6} color={C.amber} o={0.35 * g} /> : null}
      </group>
    );
  };
  return (
    <group>
      <mesh position={[0, 0.05, 0]} castShadow receiveShadow><cylinderGeometry args={[0.5, 0.6, 0.1, 48]} /><meshStandardMaterial color="#c9a24a" metalness={0.85} roughness={0.3} /></mesh>
      <mesh position={[0, SCALE.beamY / 2, 0]} castShadow><cylinderGeometry args={[0.05, 0.07, SCALE.beamY, 24]} /><meshStandardMaterial color="#c9a24a" metalness={0.85} roughness={0.3} /></mesh>
      <group position={[0, SCALE.beamY, 0]} rotation={[0, 0, tilt]}><Box p={[0, 0, 0]} s={[SCALE.half * 2 + 0.1, 0.06, 0.08]} color="#c9a24a" rough={0.3} metal={0.85} /></group>
      <mesh position={[0, SCALE.beamY + 0.08, 0]}><coneGeometry args={[0.07, 0.18, 24]} /><meshStandardMaterial color="#c9a24a" metalness={0.85} roughness={0.3} /></mesh>
      {pan(-1, left)}{pan(1, right, glowR)}
    </group>
  );
};

/* ---------------------------------------------------------------- set 3: Haslev station, 27 August, late afternoon
   Kit platform: edge at z = 0, running to +Z; the track centre at z = -1.6. Platform pieces are 26 m long.
   The train is two end cars: car A in front (nose to +X) and car B behind it, turned round. In the train's own
   space each car's doors are at +-5.2, so on the platform: her door (car B) at x = HER_DOOR, the conductor's door
   (car A) at x = HER_DOOR + 8.5 when trainX = 0. Each car's doors are opened on their own (doorsA, doorsB). */
export const CAR_L = RAIL.train.length + 0.3;
export const HER_DOOR = -CAR_L / 2 + 5.2;       // -4.25
export const CON_DOOR = CAR_L / 2 - 5.2;        // +4.25
export const READER: V3 = [-1.6, 0, 2.3];
const TRAIN_PAINT = { accent: '#1e7b87', doorColor: '#1e7b87' };
export const Train: React.FC<{ x: number; doorsA: number; doorsB: number }> = ({ x, doorsA, doorsB }) => (
  <group position={[x, 0, RAIL.train.trackZ]}>
    <RailCar kind="train" x={CAR_L / 2} doors={{ r: doorsA }} head={0.9} cabin={0.5} {...TRAIN_PAINT} />
    <RailCar kind="train" x={-CAR_L / 2} heading={Math.PI} doors={{ l: doorsB }} head={0} tail={0.6} cabin={0.5} {...TRAIN_PAINT} />
  </group>
);
const SunLight: React.FC = () => {
  const ref = React.useRef<THREE.DirectionalLight>(null);
  const scene = useThree((s) => s.scene);
  React.useLayoutEffect(() => {
    const l = ref.current!; scene.add(l.target); l.target.position.set(0, 0, 0); l.target.updateMatrixWorld();
    const c = l.shadow.camera as THREE.OrthographicCamera; c.left = -24; c.right = 24; c.top = 24; c.bottom = -24; c.near = 1; c.far = 90; c.updateProjectionMatrix();
    return () => { scene.remove(l.target); };
  });
  /* the afternoon sun from the south-west, a little warm, long-ish shadows */
  return <directionalLight ref={ref} position={[-18, 17, 14]} color="#ffe9c8" intensity={3.3} castShadow shadow-mapSize={[2048, 2048]} shadow-bias={-0.0006} shadow-normalBias={0.03} />;
};
/* the name board moved 2.6 m towards the reader, so its posts stay out of the shots of her door */
const signAside = (k: any) => { const o = k.parts.sign; if (!o) return; if (o.userData.x0 === undefined) o.userData.x0 = o.position.x; o.position.x = o.userData.x0 + 2.6; };
export const Station: React.FC<{ tex: Tex; children?: React.ReactNode }> = ({ tex, children }) => {
  const sign = React.useMemo(() => stationSign('Haslev'), []);
  const items: React.ReactNode[] = [];
  /* houses and trees beyond the track: a small town, not a city */
  for (let i = 0; i < 12; i++) {
    const x = -56 + i * 10 + rnd(i) * 3; const h = 4 + rnd(i + 9) * 3; const zz = -17 - rnd(i + 4) * 6;
    items.push(<Box key={'h' + i} p={[x, -1.2 + h / 2, zz]} s={[6 + rnd(i + 2) * 3, h, 6]} color={['#c9795b', '#d9c9a3', '#8a9aa3', '#b5533f', '#e0d6c2', '#a9b48f'][i % 6]} rough={0.9} cast={false} />);
    items.push(<Box key={'r' + i} p={[x, -1.2 + h + 0.9, zz]} s={[6.4 + rnd(i + 2) * 3, 1.8, 4]} color={i % 3 ? '#5b4a42' : '#3f4a52'} rough={0.9} cast={false} />);
  }
  for (let i = 0; i < 10; i++) {
    const x = -50 + i * 11 + rnd(i + 50) * 4;
    items.push(<mesh key={'t' + i} position={[x, 1.6, -10.5 - rnd(i) * 3]} scale={[2.2, 3.2 + rnd(i + 3), 2.2]}><icosahedronGeometry args={[1, 1]} /><meshStandardMaterial color={i % 2 ? '#4b7a45' : '#5d8a4c'} roughness={0.95} flatShading /></mesh>);
  }
  /* trees on the town side of the platform, far behind, for depth in the shots that look along it */
  for (let i = 0; i < 8; i++) {
    const x = -40 + i * 12 + rnd(i + 70) * 5;
    items.push(<mesh key={'u' + i} position={[x, 1.8, 9.5 + rnd(i + 8) * 3]} scale={[2.4, 3.4, 2.4]}><icosahedronGeometry args={[1, 1]} /><meshStandardMaterial color="#557f47" roughness={0.95} flatShading /></mesh>);
  }
  return (
    <group>
      <color attach="background" args={['#a9d0ec']} />
      <fog attach="fog" args={['#d4e3ea', 45, 150]} />
      <mesh><sphereGeometry args={[90, 24, 16]} /><meshBasicMaterial map={tex.skyDay} side={THREE.BackSide} fog={false} toneMapped={false} /></mesh>
      <KitEnv mode="day" intensity={0.6} />
      <hemisphereLight args={['#d6e8fa', '#8a8478', 1.05]} />
      <SunLight />
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -1.2, -4]} receiveShadow><planeGeometry args={[300, 70]} /><meshStandardMaterial color="#76795f" roughness={0.95} /></mesh>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.02, 9]} receiveShadow><planeGeometry args={[300, 8]} /><meshStandardMaterial color="#8c8a80" roughness={0.95} /></mesh>
      <Platform x={-6} sign={sign} lamps={0} hide={['lamp_a', 'lamp_b']} pose={signAside} />
      <Platform x={20} hide={['sign', 'bench', 'lamp_a', 'lamp_b']} lamps={0} />
      <Platform x={-32} hide={['sign', 'bench', 'lamp_a', 'lamp_b']} lamps={0} />
      <Platform x={46} hide={['platform', 'bench', 'lamp_a', 'lamp_b', 'sign']} />
      <Platform x={-58} hide={['platform', 'bench', 'lamp_a', 'lamp_b', 'sign']} />
      <Platform x={72} hide={['platform', 'bench', 'lamp_a', 'lamp_b', 'sign']} />
      <Platform x={-84} hide={['platform', 'bench', 'lamp_a', 'lamp_b', 'sign']} />
      {items}
      {children}
    </group>
  );
};
