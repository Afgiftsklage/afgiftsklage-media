/* The two rail sets. They must be told apart from the bus stop and from each other at a glance (Mads, 2 Dec 2026):
   - the TRAIN station is outdoors: sky, masts, trees, a long dark-blue train;
   - the METRO station is underground: a tunnel, strip lights, a short white train, glass platform doors... no daylight at all.
   Both use the kit's platform (edge at z = 0, top at y = 0, runs towards +Z) with the doorway of one car at x = 0.
   Generic shapes and colours only: no company's livery, logo or uniform. */
import React from 'react';
import * as THREE from 'three';
import { C, rnd } from './lib';
import { Box, Daylight, Glow } from './parts';
import { KitEnv, Platform, RAIL, Reader, Trainset, stationSign } from './kit';
import type { Tex } from './tex';

export const RAILC = { train: { body: '#24407a', accent: '#e8e4d8', door: '#d8d3c6' }, metro: { body: '#eef1f3', accent: '#7b5cd6', door: '#7b5cd6' } } as const;
const DOOR1 = { train: -5.2, metro: -3.25 };

/* dx = how far the train is from its stopping place (for arriving and leaving), doors 0..1 on the platform side */
export const TrainStation: React.FC<{ tex: Tex; dx?: number; doors?: number; reader?: THREE.Texture | null; ring?: string; children?: React.ReactNode }> = ({ tex, dx = 0, doors = 1, reader, ring, children }) => {
  const sign = React.useMemo(() => stationSign('Station'), []);
  const items: React.ReactNode[] = []; let n = 0;
  for (let i = 0; i < 9; i++) {      // masts with a crossbar and a wire: this is a railway
    const x = -48 + i * 12;
    items.push(<mesh key={n++} position={[x, 2.2, -3.9]} castShadow><boxGeometry args={[0.16, 7.2, 0.16]} /><meshStandardMaterial color="#5d666c" roughness={0.6} metalness={0.3} /></mesh>);
    items.push(<Box key={n++} p={[x, 5.3, -2.5]} s={[0.1, 0.1, 2.9]} color="#5d666c" rough={0.6} metal={0.3} />);
  }
  items.push(<Box key={n++} p={[0, 5.0, -1.6]} s={[120, 0.03, 0.03]} color="#2a2f33" cast={false} />);
  for (let i = 0; i < 14; i++) {     // trees and bushes beyond the track
    const x = -52 + i * 8 + rnd(i) * 3; const s = 0.9 + rnd(i + 5) * 0.5;
    items.push(<mesh key={n++} position={[x, 0.2, -9 - rnd(i + 9) * 4]} castShadow><cylinderGeometry args={[0.12, 0.17, 3.2, 8]} /><meshStandardMaterial color="#4a3a2c" roughness={0.9} /></mesh>);
    items.push(<mesh key={n++} position={[x, 2.6 * s, -9 - rnd(i + 9) * 4]} scale={[1.7 * s, 1.9 * s, 1.7 * s]} castShadow><icosahedronGeometry args={[1, 1]} /><meshStandardMaterial color={i % 2 ? '#3f7a45' : '#58954c'} roughness={0.9} flatShading /></mesh>);
  }
  return (
    <group>
      <Daylight tex={tex} at={[0, 0, 0]} />
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -1.43, -20]} receiveShadow><planeGeometry args={[260, 60]} /><meshStandardMaterial color="#6f8a55" roughness={0.95} /></mesh>
      <Box p={[0, -1.4, -1.6]} s={[260, 0.06, 4.2]} color="#77706a" rough={0.95} cast={false} />
      <Box p={[0, -0.72, 17]} s={[260, 1.44, 24]} color="#a39d92" rough={0.95} cast={false} />
      <Platform x={-13} sign={sign} lamps={0.3} hide={['bench']} />
      <Platform x={13} sign={sign} lamps={0.3} />
      <Trainset kind="train" cars={3} x={-DOOR1.train + dx} z={RAIL.train.trackZ} doors={{ r: doors, l: 0 }} color={RAILC.train.body} accent={RAILC.train.accent} doorColor={RAILC.train.door} cabin={0.5} />
      {reader !== undefined ? <Reader x={1.45} z={1.35} turn={0.5} screen={reader} ring={ring} ringPower={2.4} s={1.15} /> : null}
      {items}
      {children}
    </group>
  );
};

export const MetroStation: React.FC<{ tex: Tex; dx?: number; doors?: number; reader?: THREE.Texture | null; ring?: string; children?: React.ReactNode }> = ({ tex, dx = 0, doors = 1, reader, ring, children }) => {
  const sign = React.useMemo(() => stationSign('Metro', { bg: '#101820' }), []);
  const items: React.ReactNode[] = []; let n = 0;
  for (let i = 0; i < 9; i++) {      // strip lights in the ceiling and wall panels: an underground hall
    const x = -32 + i * 8;
    items.push(<Box key={n++} p={[x, 4.33, 1.2]} s={[5.2, 0.06, 0.34]} color="#fff" emissive="#eaf6ff" ei={2.6} cast={false} />);
    items.push(<Glow key={n++} tex={tex} p={[x, 4.1, 1.2]} size={[7, 1.6]} color="#cfeaff" o={0.16} />);
    items.push(<Box key={n++} p={[x + 4, 1.9, 10.04]} s={[0.12, 5.2, 0.1]} color="#2c353c" cast={false} />);
    items.push(<Box key={n++} p={[x, 4.33, 6.2]} s={[5.2, 0.06, 0.34]} color="#fff" emissive="#eaf6ff" ei={2.6} cast={false} />);
    items.push(<Box key={n++} p={[x + 4, 1.4, -3.36]} s={[0.12, 6, 0.1]} color="#20282e" cast={false} />);
  }
  return (
    <group>
      <color attach="background" args={['#05080b']} />
      <fog attach="fog" args={['#05080b', 26, 70]} />
      <KitEnv mode="night" intensity={0.9} />
      <hemisphereLight args={['#cfe4f2', '#59646c', 1.6]} />
      {[-10, 0, 10].map((x) => <pointLight key={x} position={[x, 3.9, 2.6]} color="#eef7ff" intensity={38} distance={16} decay={1.7} castShadow={x === 0} shadow-mapSize={[1024, 1024]} shadow-bias={-0.002} />)}
      {/* the hall: back wall of the platform, far tunnel wall, ceiling, a coloured band so it is not just grey */}
      <Box p={[0, 1.6, 10.2]} s={[120, 6, 0.3]} color="#56616a" rough={0.7} cast={false} />
      <Box p={[0, -0.1, 7.6]} s={[120, 0.2, 5.2]} color="#7d858b" rough={0.6} metal={0.1} cast={false} />
      <Box p={[0, 2.5, 10.03]} s={[120, 0.5, 0.06]} color={C.signal} rough={0.5} cast={false} />
      <Box p={[0, 1.4, -3.5]} s={[120, 6.2, 0.3]} color="#2f383f" rough={0.8} cast={false} />
      <Box p={[0, 4.5, 3.3]} s={[120, 0.25, 14]} color="#1f272d" rough={0.8} cast={false} />
      <Box p={[0, -1.43, -1.6]} s={[120, 0.06, 4.0]} color="#15191c" rough={0.9} cast={false} />
      <Platform x={-13} sign={sign} lamps={0} hide={['bench', 'lamp_a', 'lamp_b']} />
      <Platform x={13} sign={sign} lamps={0} hide={['lamp_a', 'lamp_b']} />
      <Trainset kind="metro" cars={3} x={-DOOR1.metro + dx} z={RAIL.metro.trackZ} doors={{ r: doors, l: 0 }} color={RAILC.metro.body} accent={RAILC.metro.accent} doorColor={RAILC.metro.door} cabin={1.3} lights={1.6} />
      {reader !== undefined ? <Reader x={1.45} z={1.35} turn={0.5} screen={reader} ring={ring} ringPower={2.4} s={1.15} /> : null}
      {items}
      {children}
    </group>
  );
};
