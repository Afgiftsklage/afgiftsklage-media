/* The story: picks the shot for time t and draws its camera and actors. Shots live in shotsA.tsx and shotsB.tsx. */
import React from 'react';
import * as THREE from 'three';
import { useThree } from '@react-three/fiber';
import { useCurrentFrame } from 'remotion';
import { FPS, drift, seg, shotAt } from './lib';
import { A, type Def } from './shotsA';
import { B } from './shotsB';
import type { CamState } from './props';

export const DEFS: Record<string, Def> = { ...A, ...B };
export const defAt = (t: number) => DEFS[shotAt(t).id] ?? A.i_slips;
const CLOSER: Record<string, number> = { r5_later: 0.8, r5_copies: 0.82, r5_pass: 0.82, in_id: 0.82, wk_kinds: 0.85, wk_never: 0.82, od_board: 0.82, np_remind: 0.93 };
export const camAt = (t: number): CamState => {
  const sh = shotAt(t); const d = defAt(t); let c = d.cam(t, seg(t, sh.start, sh.end));
  // table-top shots on the dark stage: 20 % closer, so the props fill the wide frame
  const k = CLOSER[sh.id]; if (k) c = { ...c, p: [c.l[0] + (c.p[0] - c.l[0]) * k, c.l[1] + (c.p[1] - c.l[1]) * k, c.l[2] + (c.p[2] - c.l[2]) * k] };
  const a = 0.012;   // hand-held life: tiny, slow, never the same on two axes
  return { ...c, p: [c.p[0] + drift(t, 1, a), c.p[1] + drift(t, 2, a * 0.7), c.p[2] + drift(t, 3, a)], roll: c.roll + drift(t, 4, 0.002) };
};
const Cam: React.FC<{ c: CamState }> = ({ c }) => {
  const camera = useThree((s) => s.camera) as THREE.PerspectiveCamera;
  React.useLayoutEffect(() => {
    camera.position.set(...c.p); camera.up.set(0, 1, 0); camera.lookAt(...c.l); camera.rotateZ(c.roll);
    camera.fov = c.fov; camera.near = 0.05; camera.far = 220; camera.updateProjectionMatrix(); camera.updateMatrixWorld();
  });
  return null;
};
export const Story: React.FC = () => {
  const t = useCurrentFrame() / FPS; const c = camAt(t); const Three = defAt(t).three;
  return <><Cam c={c} /><Three t={t} c={c} /></>;
};
