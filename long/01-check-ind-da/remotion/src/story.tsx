/* The story: a camera (camAt) and what the actors do at time t, shot by shot.
   Times come from timeline.json (tools/timeline.py), which is built from the edited voice. */
import React from 'react';
import * as THREE from 'three';
import { useThree } from '@react-three/fiber';
import { useCurrentFrame } from 'remotion';
import { C, CUE, E, FPS, S, drift, hop, lerp, lerp3, seg, shotAt } from './lib';
import { BUS, Bus, Street, WALK_Y } from './parts';
import { Person, Phone as KitPhone } from './kit';
import type { Tex } from './tex';

type V3 = [number, number, number];
export type CamState = { p: V3; l: V3; fov: number; roll: number };
const mix = (a: CamState, b: CamState, k: number): CamState => ({ p: lerp3(a.p, b.p, k), l: lerp3(a.l, b.l, k), fov: lerp(a.fov, b.fov, k), roll: lerp(a.roll, b.roll, k) });
const cs = (p: V3, l: V3, fov = 30, roll = 0): CamState => ({ p, l, fov, roll });
export const ASPECT = 1920 / 1080;

/* the bus stop, seen from the pavement ahead of the bus: the front door, the stop flag and the shelter in one wide frame */
const STOP_A = cs([5.6, 1.72, 8.2], [-1.5, 1.6, -0.4], 33), STOP_B = cs([5.0, 1.68, 7.5], [-1.3, 1.6, -0.4], 33);

export const camAt = (t: number): CamState => {
  const sh = shotAt(t); const k = seg(t, sh.start, sh.end); let c: CamState;
  switch (sh.id) {
    default: c = mix(STOP_A, STOP_B, E.out(k));
  }
  c.p = [c.p[0] + drift(t, 1, 0.012), c.p[1] + drift(t, 2, 0.008), c.p[2] + drift(t, 3, 0.012)];
  c.roll += drift(t, 4, 0.002);
  return c;
};
const applyCam = (cam: THREE.PerspectiveCamera, c: CamState) => {
  cam.position.set(...c.p); cam.up.set(0, 1, 0); cam.lookAt(...c.l); cam.rotateZ(c.roll);
  cam.fov = c.fov; cam.near = 0.05; cam.far = 200; cam.updateProjectionMatrix(); cam.updateMatrixWorld();
};
const pc = new THREE.PerspectiveCamera(30, ASPECT, 0.05, 200);
/* where a point in the scene lands on the 1920 x 1080 frame */
export const project = (w: V3, t: number): [number, number] => {
  applyCam(pc, camAt(t));
  const v = new THREE.Vector3(...w).project(pc);
  return [(v.x * 0.5 + 0.5) * 1920, (1 - (v.y * 0.5 + 0.5)) * 1080];
};
const Cam: React.FC<{ t: number }> = ({ t }) => {
  const camera = useThree((s) => s.camera) as THREE.PerspectiveCamera;
  React.useLayoutEffect(() => { applyCam(camera, camAt(t)); });
  return null;
};

/* from the pavement to the kerb, up into the doorway, then inside. go = when the first hop starts. */
const stepOn = (t: number, go: number, from: [number, number], dur = 0.75) => {
  const k = seg(t, go, go + dur); const e = E.inOut(k);
  const pts: V3[] = [[from[0], WALK_Y, from[1]], [0.05, WALK_Y, 0.85], [0, BUS.floor, -0.5], [-0.3, BUS.floor, -1.2]];
  const cut = [0, 0.45, 0.8, 1]; let n = 0; while (n < 2 && e > cut[n + 1]) n++;
  const f = (e - cut[n]) / (cut[n + 1] - cut[n]);
  const h = k > 0 && k < 1 ? hop(t, go, go + dur, 3) : 0;
  return { x: lerp(pts[n][0], pts[n + 1][0], f), y: lerp(pts[n][1], pts[n + 1][1], f) + h * 0.2, z: lerp(pts[n][2], pts[n + 1][2], f), squash: k > 0 && k < 1 ? (1 - h) * 0.07 : 0, leanX: k > 0 && k < 1 ? -0.14 : 0, k };
};
/* a figure standing on something at height y0 (the kit figure keeps its shadow at y = 0 of its own group) */
const Fig: React.FC<{ x: number; y0: number; z: number; hopY?: number } & Omit<React.ComponentProps<typeof Person>, 'x' | 'y' | 'z'>> = ({ x, y0, z, hopY = 0, ...rest }) => (
  <group position={[0, y0, 0]}><Person x={x} z={z} y={hopY} {...rest} /></group>
);

const HookShot: React.FC<{ tex: Tex; t: number }> = ({ tex, t }) => {
  /* the bus is at the stop with its doors open. You step on, the phone still in your hand, not checked in. */
  const m = stepOn(t, CUE.hopOn - 0.3, [0.5, 1.6]);
  const you = <Fig x={m.x} z={m.z} y0={m.y - (m.k > 0 ? 0 : 0)} color={C.you} wear={['backpack']} colors={{ backpack: '#2b3e52' }} leanX={m.leanX} squash={m.squash} turn={Math.PI} />;
  const others = (
    <>
      <Fig x={-3.3} z={2.5} y0={WALK_Y} color={C.p2} wear={['scarf']} turn={-0.5} />
      <Fig x={-5.4} z={3.0} y0={WALK_Y} color={C.p3} wear={['headphones']} turn={0.3} />
    </>
  );
  return (
    <Street tex={tex} stopX={0} lightAt={[0, 0, 0]}>
      <Bus tex={tex} x={0} driver sign={tex.signs.Centrum} open={1} inside={m.k >= 0.8 ? you : null} />
      {m.k < 0.8 ? you : null}
      {others}
      {/* the phone beside the figure: the app is open, nothing swiped */}
      <KitPhone p={[m.x + 0.95, m.y + 1.3, m.z + 0.45]} r={[-0.05, 0.5, 0.05]} s={7.5} screen={tex.phone.idleFix} />
    </Street>
  );
};

export const Story: React.FC<{ tex: Tex }> = ({ tex }) => {
  const t = useCurrentFrame() / FPS;
  const id = shotAt(t).id;
  void id; void S;
  return (
    <>
      <Cam t={t} />
      <HookShot tex={tex} t={t} />
    </>
  );
};
