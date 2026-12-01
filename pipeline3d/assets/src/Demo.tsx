/* The demo: each asset of the kit on a small stage, seen from a list of camera angles (one second each).
   Used to check a new GLB in the real renderer (three.js inside Remotion) and to make the preview sheets. */
import React from 'react';
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from 'remotion';
import { ThreeCanvas } from '@remotion/three';
import { useThree } from '@react-three/fiber';
import * as THREE from 'three';
import { Asset, Bus, DayLight, KitEnv, lineSign, type EnvMode, type V3 } from './kit';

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
  night: { bg: '#0a1016', ground: '#22272c', sun: 0.25, fill: 0.12, sunCol: '#9fc0e8', exposure: 1.0 },
};

export const Stage: React.FC<{ env: EnvMode; children?: React.ReactNode; pavement?: boolean }> = ({ env, children, pavement = true }) => {
  const s = SKY[env];
  return (
    <>
      <color attach="background" args={[s.bg]} />
      <fog attach="fog" args={[s.bg, 40, 140]} />
      <KitEnv mode={env} intensity={env === 'night' ? 0.5 : 0.9} />
      <DayLight sun={env === 'dusk' ? [14, 5, 6] : [8, 14, 9]} power={s.sun} fill={s.fill} color={s.sunCol} area={14} />
      <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow><planeGeometry args={[300, 300]} /><meshStandardMaterial color={s.ground} roughness={0.92} /></mesh>
      {pavement ? (
        <mesh position={[0, 0.07, 6.2]} receiveShadow castShadow><boxGeometry args={[60, 0.14, 6]} /><meshStandardMaterial color={env === 'night' ? '#3a3f44' : '#9a9a94'} roughness={0.9} /></mesh>
      ) : null}
      {children}
    </>
  );
};

export const Turn: React.FC<{ views: View[]; render: (i: number, k: number, t: number, v: View) => React.ReactNode; per?: number }> = ({ views, render, per = 30 }) => {
  const frame = useCurrentFrame(); const { width, height } = useVideoConfig();
  const i = Math.min(views.length - 1, Math.floor(frame / per)); const k = (frame - i * per) / per; const v = views[i];
  const env = v.env ?? 'day';
  return (
    <AbsoluteFill style={{ background: '#000' }}>
      <ThreeCanvas width={width} height={height} shadows={{ type: THREE.PCFShadowMap }} camera={{ fov: 30, position: [0, 2, 6] }} gl={{ antialias: true }}
        onCreated={({ gl }) => { gl.toneMapping = THREE.ACESFilmicToneMapping; gl.toneMappingExposure = 1.0; }}>
        <Cam v={v} k={k} />
        <Stage env={env}>{render(i, k, frame / 30, v)}</Stage>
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
