/* The demo: each asset of the kit on a small stage, seen from a list of camera angles (one second each).
   Used to check a new GLB in the real renderer (three.js inside Remotion) and to make the preview sheets. */
import React from 'react';
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from 'remotion';
import { ThreeCanvas } from '@remotion/three';
import { useThree } from '@react-three/fiber';
import * as THREE from 'three';
import { Asset, Bus, DayLight, Dog, DogBag, KitEnv, Person, Phone, Platform, RAIL, Reader, Stop, Trainset, lineSign, stationSign, stopSign, type EnvMode, type RailKind, type V3 } from './kit';

export type View = { p: V3; to: V3; fov?: number; env?: EnvMode; label?: string };
const Cam: React.FC<{ v: View; k: number }> = ({ v, k }) => {
  const camera = useThree((s) => s.camera) as THREE.PerspectiveCamera;
  React.useLayoutEffect(() => {
    /* a slow push-in, so every view has a little life */
    const d = new THREE.Vector3(...v.to).sub(new THREE.Vector3(...v.p)).multiplyScalar(0.04 * k);
    camera.position.set(v.p[0] + d.x, v.p[1] + d.y, v.p[2] + d.z);
    camera.fov = v.fov ?? 30; camera.near = 0.05; camera.far = 200; camera.updateProjectionMatrix();
    camera.lookAt(...v.to);
  });
  return null;
};

const SKY: Record<EnvMode, { bg: string; ground: string; sun: number; fill: number; sunCol: string; exposure: number }> = {
  day: { bg: '#b9d4ea', ground: '#62676b', sun: 3.2, fill: 0.5, sunCol: '#fff2dc', exposure: 1.0 },
  overcast: { bg: '#c9d2d8', ground: '#5d6165', sun: 0.9, fill: 0.9, sunCol: '#ffffff', exposure: 1.0 },
  dusk: { bg: '#3a3f5c', ground: '#3b3d44', sun: 1.2, fill: 0.25, sunCol: '#ffb070', exposure: 1.0 },
  night: { bg: '#0d141c', ground: '#2a3036', sun: 0.7, fill: 0.4, sunCol: '#9fc0e8', exposure: 1.0 },
};

export const Stage: React.FC<{ env: EnvMode; children?: React.ReactNode; groundY?: number }> = ({ env, children, groundY = 0 }) => {
  const s = SKY[env];
  return (
    <>
      <color attach="background" args={[s.bg]} />
      <fog attach="fog" args={[s.bg, 40, 140]} />
      <KitEnv mode={env} intensity={env === 'night' ? 0.5 : 0.9} />
      <DayLight sun={env === 'dusk' ? [14, 5, 6] : [8, 14, 9]} power={s.sun} fill={s.fill} color={s.sunCol} area={14} />
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, groundY, 0]} receiveShadow><planeGeometry args={[300, 300]} /><meshStandardMaterial color={s.ground} roughness={0.92} /></mesh>
      {children}
    </>
  );
};

export const Turn: React.FC<{ views: View[]; render: (i: number, k: number, t: number, v: View) => React.ReactNode; per?: number; groundY?: number }> = ({ views, render, per = 30, groundY = 0 }) => {
  const frame = useCurrentFrame(); const { width, height } = useVideoConfig();
  const i = Math.min(views.length - 1, Math.floor(frame / per)); const k = (frame - i * per) / per; const v = views[i];
  const env = v.env ?? 'day';
  return (
    <AbsoluteFill style={{ background: '#000' }}>
      <ThreeCanvas width={width} height={height} shadows={{ type: THREE.PCFShadowMap }} camera={{ fov: 30, position: [0, 2, 6] }} gl={{ antialias: true }}
        onCreated={({ gl }) => { gl.toneMapping = THREE.ACESFilmicToneMapping; gl.toneMappingExposure = 1.0; }}>
        <Cam v={v} k={k} />
        <Stage env={env} groundY={groundY}>{render(i, k, frame / 30, v)}</Stage>
      </ThreeCanvas>
      {v.label ? <div style={{ position: 'absolute', left: 24, bottom: 20, color: '#fff', font: '600 26px Arial', textShadow: '0 1px 6px #000' }}>{v.label}</div> : null}
    </AbsoluteFill>
  );
};

/* ------------------------------------------------------------------ bus */
const ease = (k: number) => (k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2);
export const BUS_VIEWS: View[] = [
  { p: [13, 3.2, 12], to: [1.2, 1.4, 0], fov: 28, label: 'front, door side' },
  { p: [9.5, 2.0, 8.5], to: [3.2, 1.4, 0], fov: 28, label: 'doors opening' },
  { p: [0, 1.7, 21], to: [0, 1.5, 0], fov: 30, label: 'side, driving' },
  { p: [-13, 3.4, -11], to: [-1, 1.4, 0], fov: 28, label: 'rear, driver side' },
  { p: [0.01, 26, 0.5], to: [0, 0, 0], fov: 28, label: 'from above' },
  { p: [7.4, 1.25, 3.4], to: [4.2, 1.35, -0.4], fov: 34, label: 'front door, open' },
  { p: [-3.6, 1.75, 0.0], to: [4.5, 1.3, -0.1], fov: 62, label: 'inside' },
  { p: [12, 2.2, 10], to: [1.2, 1.5, 0], fov: 28, env: 'dusk', label: 'dusk, lights on' },
  { p: [12, 2.2, 10], to: [1.2, 1.5, 0], fov: 28, env: 'night', label: 'night, blue' },
];
export const BusDemo: React.FC = () => {
  const sign = React.useMemo(() => lineSign('7A', 'Centrum'), []);
  return (
    <Turn views={BUS_VIEWS} render={(i, k, t, v) => {
      const dark = v.env === 'dusk' || v.env === 'night';
      const doors = i === 1 ? ease(k) : i === 5 || i === 6 ? 1 : 0;
      const travel = i === 2 ? k * 5 : 0;
      return <Bus x={i === 2 ? -2.5 + travel : 0} travel={travel} doors={doors} sign={sign} head={dark ? 4 : 1.0} tail={dark ? 2.2 : 0.7} cabin={dark ? 2.4 : 0.5}
        color={v.env === 'night' ? '#2f6fd0' : undefined} lean={i === 2 ? 0.004 * Math.sin(t * 5) : 0} />;
    }} />
  );
};

/* ------------------------------------------------------------------ any other asset: a turntable */
export const turntable = (r: number, h: number, look: number, fov = 30): View[] =>
  [0.6, 2.2, 3.6, 5.2].map((a) => ({ p: [Math.sin(a) * r, h, Math.cos(a) * r] as V3, to: [0, look, 0] as V3, fov }));
export const AssetDemo: React.FC<{ name: string; r: number; h: number; look: number }> = ({ name, r, h, look }) => (
  <Turn views={turntable(r, h, look)} render={() => <Asset name={name} />} />
);

/* ------------------------------------------------------------------ the stop, with the bus at it */
export const STOP_VIEWS: View[] = [
  { p: [11, 2.6, 11.5], to: [1.5, 1.3, 1.2], fov: 30, label: 'stop with the bus' },
  { p: [9.8, 1.7, 6.2], to: [4.4, 1.4, 1.0], fov: 30, label: 'front door at the pole' },
  { p: [-9, 2.2, 8.5], to: [-1.5, 1.2, 2.5], fov: 30, label: 'shelter' },
  { p: [1, 17, 9], to: [0, 0, 2.2], fov: 30, label: 'from above' },
  { p: [3.0, 1.6, 12], to: [1.0, 1.3, 0], fov: 30, env: 'overcast', label: 'overcast, no bus' },
  { p: [10, 2.2, 10], to: [1.5, 1.3, 1.2], fov: 30, env: 'dusk', label: 'dusk' },
];
export const StopDemo: React.FC = () => {
  const sign = React.useMemo(() => lineSign('7A', 'Centrum'), []);
  const flag = React.useMemo(() => stopSign(['7A', '202A']), []);
  return (
    <Turn views={STOP_VIEWS} render={(i, k, t, v) => (
      <>
        {i !== 4 ? <Bus doors={{ front: i === 1 ? 1 : 0 }} sign={sign} head={v.env === 'dusk' ? 4 : 1} cabin={v.env === 'dusk' ? 2.4 : 0.5} /> : null}
        <Stop z={1.45} sign={flag} />
      </>
    )} />
  );
};

/* ------------------------------------------------------------------ people */
export const PEOPLE_VIEWS: View[] = [
  { p: [0, 1.5, 8.2], to: [0, 0.8, 0], fov: 30, label: 'front' },
  { p: [5.5, 2.2, 6.0], to: [0, 0.8, 0], fov: 30, label: 'three quarter' },
  { p: [-1.0, 1.8, -7.6], to: [0, 0.8, 0], fov: 30, label: 'back' },
  { p: [3.1, 1.5, 2.7], to: [1.9, 1.1, 0], fov: 30, label: 'inspector' },
  { p: [0, 1.5, 8.2], to: [0, 0.8, 0], fov: 30, label: 'hop, squash, lean' },
  { p: [4.5, 1.9, 6.4], to: [0, 0.8, 0], fov: 30, env: 'dusk', label: 'dusk' },
];
export const PeopleDemo: React.FC = () => (
  <Turn views={PEOPLE_VIEWS} render={(i, k) => {
    const act = i === 4;
    return (
      <>
        <Person x={-2.0} color="#ef6a4e" y={act ? 0.45 : 0} />
        <Person x={-1.0} color="#5fb0c4" wear={['backpack', 'beanie']} squash={act ? 0.22 : 0} />
        <Person x={0.0} color="#e2b04a" wear={['headphones', 'hair_short']} headColor="#e9c9a8" lean={act ? 0.22 : 0} />
        <Person x={1.0} color="#a595de" wear={['scarf', 'hair_long', 'bag']} headColor="#d9a983" colors={{ hair: '#7a4a2a' }} leanX={act ? 0.2 : 0} />
        <Person x={2.0} inspector wear={['scanner']} turn={i === 3 ? 0.5 : 0} />
      </>
    );
  }} />
);

/* ------------------------------------------------------------------ phone and card reader */
const demoScreen = (w: number, h: number, draw: (g: CanvasRenderingContext2D) => void) => {
  const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d')!;
  draw(g); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
};
export const PROP_VIEWS: View[] = [
  { p: [1.6, 1.5, 3.4], to: [0.1, 1.0, 0], fov: 30, label: 'reader and phone' },
  { p: [0.35, 1.25, 1.25], to: [0, 1.15, 0], fov: 30, label: 'reader head' },
  { p: [-0.9, 1.5, 2.3], to: [-0.9, 1.5, 0], fov: 30, label: 'phone, front' },
  { p: [-2.2, 1.7, -1.9], to: [-0.9, 1.5, 0], fov: 30, label: 'phone, back' },
  { p: [1.6, 1.5, 3.4], to: [0.1, 1.0, 0], fov: 30, label: 'ok' },
  { p: [1.6, 1.5, 3.4], to: [0.1, 1.0, 0], fov: 30, env: 'night', label: 'night, error' },
];
export const PropsDemo: React.FC = () => {
  const app = React.useMemo(() => demoScreen(408, 876, (g) => {
    g.fillStyle = '#f4f0e6'; g.fillRect(0, 0, 408, 876);
    g.fillStyle = '#142030'; g.font = '700 44px Arial'; g.fillText('Check ind', 36, 150);
    g.fillStyle = '#c3ccd8'; g.beginPath(); g.roundRect(36, 640, 336, 96, 48); g.fill();
    g.fillStyle = '#35c27a'; g.beginPath(); g.arc(84, 688, 40, 0, Math.PI * 2); g.fill();
    g.fillStyle = '#55606d'; g.font = '600 30px Arial'; g.fillText('Swipe for at checke ind', 36, 600);
  }), []);
  const small = React.useMemo(() => demoScreen(300, 164, (g) => {
    g.fillStyle = '#0b1114'; g.fillRect(0, 0, 300, 164);
    g.fillStyle = '#cfeef5'; g.font = '700 46px Arial'; g.textAlign = 'center'; g.fillText('Hold kortet', 150, 78); g.fillText('her', 150, 132);
  }), []);
  return (
    <Turn views={PROP_VIEWS} render={(i, k, t, v) => (
      <>
        <Reader x={0} z={0} screen={small} ring={i === 4 ? '#35c27a' : i === 5 ? '#ea4b3c' : undefined} />
        <Person x={0.75} z={0.35} color="#5fb0c4" wear={['backpack']} turn={-0.9} />
        <Phone p={[-0.9, 1.5, 0]} r={[0, i === 3 ? 0 : 0.15, 0]} s={6} screen={app} />
      </>
    )} />
  );
};

/* ------------------------------------------------------------------ metro and train at the platform */
export const RAIL_VIEWS: View[] = [
  { p: [15, 3.0, 9.5], to: [3, 1.2, -1.0], fov: 30, label: 'front, at the platform' },
  { p: [5.4, 1.6, 6.5], to: [3.2, 1.2, -0.5], fov: 34, label: 'doors open' },
  { p: [0, 2.2, 26], to: [0, 1.4, 0], fov: 30, label: 'side' },
  { p: [16, 3.4, -13], to: [4, 0.8, -1.6], fov: 30, label: 'front, track side' },
  { p: [0.5, 30, 6], to: [0, 0, -0.5], fov: 30, label: 'from above' },
  { p: [1.4, 1.75, -1.5], to: [-6, 1.2, -1.5], fov: 62, label: 'inside' },
  { p: [15, 2.6, 9], to: [3, 1.2, -1.0], fov: 30, env: 'dusk', label: 'dusk' },
];
export const RailDemo: React.FC<{ kind: RailKind }> = ({ kind }) => {
  const sign = React.useMemo(() => lineSign(kind === 'metro' ? 'M' : 'A', 'Centrum'), [kind]);
  const board = React.useMemo(() => stationSign('Centrum St.'), []);
  const z = RAIL[kind].trackZ; const cars = kind === 'metro' ? 3 : 2;
  return (
    <Turn views={RAIL_VIEWS} groundY={-1.2} render={(i, k, t, v) => {
      const dark = v.env === 'dusk';
      const frontX = 9.5; const x = frontX - (cars * (RAIL[kind].length + 0.3)) / 2;
      return (
        <>
          <Platform sign={board} lamps={dark ? 3 : 0.4} />
          <Platform x={-26} hide={['sign', 'bench']} lamps={dark ? 3 : 0.4} />
          <Trainset kind={kind} cars={cars} x={x} z={z} doors={{ r: i === 1 ? ease(k) : i === 5 ? 1 : 0 }} sign={sign} lights={dark ? 4 : 1.2} cabin={dark ? 2.6 : 0.7} />
          <Person x={2.2} z={1.3} color="#ef6a4e" wear={['backpack']} turn={Math.PI} />
          <Person x={4.6} z={2.2} inspector turn={2.6} />
        </>
      );
    }} />
  );
};

/* ------------------------------------------------------------------ the dog and its bag */
export const DOG_VIEWS: View[] = [
  { p: [0.9, 0.75, 1.9], to: [0, 0.22, 0], fov: 30, label: 'dog, three quarter' },
  { p: [0, 0.35, 1.6], to: [0, 0.25, 0], fov: 30, label: 'dog, front' },
  { p: [1.7, 0.4, 0], to: [0, 0.22, 0], fov: 30, label: 'dog, side' },
  { p: [0.3, 2.2, 0.4], to: [0, 0.1, 0], fov: 30, label: 'from above' },
  { p: [-0.9, 0.7, -1.6], to: [0, 0.22, 0], fov: 30, label: 'back' },
  { p: [0.9, 0.75, 1.9], to: [0, 0.22, 0], fov: 30, label: 'head turned, tail wag' },
  { p: [-0.35, 0.2, 0.75], to: [-0.35, 0.12, 0], fov: 30, label: 'bag, front close' },
];
export const DogDemo: React.FC = () => (
  <Turn views={DOG_VIEWS} render={(i) => (
    <>
      <Dog p={[0.35, 0, 0]} head={i === 5 ? [0.2, 0.5, 0.15] : [0, 0, 0]} wag={i === 5 ? 0.5 : 0} tag={0.3} />
      <DogBag p={[-0.35, 0, 0]} flap={0}>
        <Dog p={[0, 0.06, 0.01]} s={0.9} hideTail shadow={false} />
      </DogBag>
      <DogBag p={[-0.35, 0, -0.75]} flap={1} />
      <Person x={1.1} z={-0.6} color="#5fb0c4" />
    </>
  )} />
);
