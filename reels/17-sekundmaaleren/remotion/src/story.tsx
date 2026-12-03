/* The story: 15 shots on four sets (the dark desk, the street with the bus stop, inside the bus, the crowd of 216).
   Dark and daylight take turns: the stake and the verdict are told in the dark with glow, the cases in daylight
   (all five happened between 09:06 and 13:38, and their clock times are on screen).
   Each shot is a camera (camAt) and what the actors do at time t.
   Times come from timeline.json (tools/timeline.py); nothing here has a number of seconds that the voice decides. */
import React from 'react';
import * as THREE from 'three';
import { useThree } from '@react-three/fiber';
import { useCurrentFrame } from 'remotion';
import { C, CUE, E, FPS, RUNGS, S, clamp, drift, hop, lerp, lerp3, pulse, ring, rnd, seg, shotAt } from './lib';
import { BUS, Bus, BusInside, Card, Crowd, Decal, Desk, GRID, Glow, Pawn, Phone, Street, WALK_Y, gridPos } from './parts';
import type { Tex } from './tex';

type V3 = [number, number, number];
export type CamState = { p: V3; l: V3; fov: number; roll: number };
const mix = (a: CamState, b: CamState, k: number): CamState => ({ p: lerp3(a.p, b.p, k), l: lerp3(a.l, b.l, k), fov: lerp(a.fov, b.fov, k), roll: lerp(a.roll, b.roll, k) });
const cs = (p: V3, l: V3, fov = 30, roll = 0): CamState => ({ p, l, fov, roll });

/* straight at the bus stop: the front door in the middle, the figure on the pavement below it.
   Used for boarding, for the runner, and again for the last two shots: same place, other ending. */
const STOP_A = cs([2.6, 1.62, 14.8], [0.3, 3.62, 0], 34), STOP_B = cs([2.1, 1.6, 13.9], [0.3, 3.55, 0], 34);
/* riding along with the bus: four ways to see its line sign, so the four quick cases do not look the same.
   In every one the bus sits in the lower half of the frame: the dial and the captions own the upper half. */
const RIDE: [CamState, CamState][] = [
  [cs([15.2, 1.5, 2.6], [0.6, 3.8, -1.0], 34), cs([14.2, 1.5, 2.4], [0.6, 3.75, -1.0], 34)],          // front, from the pavement side
  [cs([13.8, 1.0, -5.8], [0.4, 3.7, -1.3], 34), cs([13.0, 1.0, -5.5], [0.4, 3.65, -1.3], 34)],        // front, from the far lane, low
  [cs([0.9, 1.6, 14.8], [-1.2, 3.65, 0], 34), cs([0.4, 1.6, 14.0], [-1.3, 3.6, 0], 34)],              // side on: the sign by the door
  [cs([13.8, 4.6, -0.5], [0.5, 3.6, -1.3], 34), cs([13.0, 4.5, -0.45], [0.5, 3.55, -1.3], 34)],       // front, from above
];
const HOOK = [cs([0, 1.7, 0.3], [0, 0, -0.12], 30, 0.012), cs([0, 1.645, 0.29], [0, 0, -0.118], 30, 0), cs([0, 1.61, 0.285], [0, 0, -0.116], 30, -0.008)];
const PHONE_AT: V3 = [0, 1.25, 0];
const PH_A = cs([0.04, 1.352, 0.77], [0, 1.322, 0], 30, 0.02), PH_B = cs([0.02, 1.35, 0.72], [0, 1.32, 0], 30, 0);
const rideIx: Record<string, number> = { ask: 0, r41: 0, r13: 2, r8: 1, r6: 3 };

/* ---------------------------------------------------------------- camera per shot */
export const camAt = (t: number): CamState => {
  const sh = shotAt(t); const k = seg(t, sh.start, sh.end); let c: CamState;
  switch (sh.id) {
    case 'hook': {
      /* the stake, in the dark: down on the desk, the slip and the phone in the lower half, the glowing dial (flat, on top) above them */
      c = mix(HOOK[0], HOOK[1], E.out(k));
      const sk = ring(t, CUE.slam, 0.012, 11, 10) + ring(t, CUE.stamp0, 0.014, 11, 11); c.p[1] += sk; c.roll += sk * 1.4; break;
    }
    case 'ask': {
      c = mix(HOOK[1], HOOK[2], E.out(k));
      const w = E.in(seg(t, CUE.rewind, sh.end));              // the rewind: the camera is pulled up and away, into daylight
      c.p[1] += w * 1.5; c.p[2] += w * 0.45; c.roll -= w * 0.5; break;
    }
    case 'board': {
      c = mix(STOP_A, STOP_B, E.out(k));
      const w = 1 - E.out5(seg(t, sh.start, sh.start + 0.4));   // ...and lands here
      c.p[0] += w * 2.2; c.p[2] += w * 4; c.roll += w * 0.25; break;
    }
    case 'leave': c = mix(STOP_B, cs([2.7, 1.6, 13.6], [1.3, 3.55, 0], 34), E.inOut(k)); break;
    case 'swipe': c = mix(PH_A, PH_B, E.out(k)); c.p[1] += ring(t, CUE.swipe41, 0.004, 10, 12); break;
    case 'r41': case 'r13': case 'r8': case 'r6': {
      const [a, b] = RIDE[rideIx[sh.id]]; c = mix(a, b, E.out(k));
      const st = CUE[('stamp' + sh.id.slice(1)) as string]; const sk = ring(t, st, 0.03, 11, 11); c.p[1] += sk; c.roll += sk * 0.3; break;
    }
    case 'run': c = mix(cs([-0.4, 1.62, 14.6], [-1.5, 3.62, 0], 34), cs([2.3, 1.6, 13.8], [1.0, 3.55, 0], 34), E.inOut(k)); break;
    case 'count': c = mix(PH_A, PH_B, k); c.p[1] += ring(t, CUE.stamp4, 0.005, 10, 10); break;
    case 'verdict': {
      c = mix(cs([-0.1, 3.05, 0.6], [0, 0, -0.57], 30, -0.04), cs([-0.03, 2.84, 0.52], [0, 0, -0.56], 30, -0.01), E.out(k));
      const sk = ring(t, CUE.stand, 0.035, 10, 9); c.p[1] += sk; c.roll += sk; break;
    }
    case 'field': c = mix(cs([0, 15.5, 23], [0, 5.8, 5.5], 50), cs([0, 14.2, 21.4], [0, 4.5, 3.9], 50), E.out(k)); break;
    case 'fix': c = mix(STOP_A, STOP_B, E.out(k)); break;
    default: c = mix(STOP_B, cs([3.2, 1.6, 13.6], [2.4, 3.55, 0], 34), E.inOut(k));   // 'send'
  }
  const a = sh.id === 'swipe' || sh.id === 'count' ? 0.0012 : sh.id === 'verdict' ? 0.004 : sh.id === 'hook' || sh.id === 'ask' ? 0.0025 : 0.012;   // hand-held life, scaled to the size of the set
  c.p = [c.p[0] + drift(t, 1, a), c.p[1] + drift(t, 2, a * 0.7), c.p[2] + drift(t, 3, a)];
  c.roll += drift(t, 4, 0.003);
  return c;
};
const applyCam = (cam: THREE.PerspectiveCamera, c: CamState) => {
  cam.position.set(...c.p); cam.up.set(0, 1, 0); cam.lookAt(...c.l); cam.rotateZ(c.roll);
  cam.fov = c.fov; cam.near = 0.05; cam.far = 160; cam.updateProjectionMatrix(); cam.updateMatrixWorld();
};
/* where a point in the scene lands on the 1080 x 1920 frame: lets the text sit on 3D things with no tracking step */
const pc = new THREE.PerspectiveCamera(30, 1080 / 1920, 0.05, 160);
export const project = (w: V3, t: number): [number, number] => {
  applyCam(pc, camAt(t));
  const v = new THREE.Vector3(...w).project(pc);
  return [(v.x * 0.5 + 0.5) * 1080, (1 - (v.y * 0.5 + 0.5)) * 1920];
};
const Cam: React.FC<{ t: number }> = ({ t }) => {
  const camera = useThree((s) => s.camera) as THREE.PerspectiveCamera;
  React.useLayoutEffect(() => { applyCam(camera, camAt(t)); });
  return null;
};

/* ---------------------------------------------------------------- stepping onto the bus
   from the pavement to the kerb, up into the doorway, then inside. go = when the first hop starts. */
const stepOn = (t: number, go: number, from: [number, number], dur = 0.75) => {
  const k = seg(t, go, go + dur); const e = E.inOut(k);
  const pts: [number, number, number][] = [[from[0], WALK_Y, from[1]], [0.05, WALK_Y, 0.85], [0, BUS.floor, -0.5], [-0.3, BUS.floor, -1.2]];
  const cut = [0, 0.45, 0.8, 1]; let n = 0; while (n < 2 && e > cut[n + 1]) n++;
  const f = (e - cut[n]) / (cut[n + 1] - cut[n]);
  const h = k > 0 && k < 1 ? hop(t, go, go + dur, 3) : 0;
  return { x: lerp(pts[n][0], pts[n + 1][0], f), y: lerp(pts[n][1], pts[n + 1][1], f) + h * 0.2, z: lerp(pts[n][2], pts[n + 1][2], f), squash: k > 0 && k < 1 ? (1 - h) * 0.07 : 0, leanX: k > 0 && k < 1 ? -0.14 : 0, k };
};

/* ---------------------------------------------------------------- the street shots */
const SPEED = 9.5;   // m/s in the riding shots (about 34 km/h)
const StreetShots: React.FC<{ tex: Tex; t: number; id: string }> = ({ tex, t, id }) => {
  if (id in rideIx) {
    const rung = RUNGS.find((r) => r.key === id) ?? RUNGS[0];
    const ox = 40 + t * SPEED + rideIx[id] * 23;
    const bob = Math.sin(t * 9) * 0.006;
    return (
      <Street tex={tex} ox={ox} stopX={null}>
        <group position={[0, bob, 0]}><Bus tex={tex} x={0} driver={id !== 'r13'} sign={tex.signs[rung.line]} roll={ox / 0.5} /></group>
      </Street>
    );
  }
  if (id === 'board' || id === 'leave') {
    const m = stepOn(t, CUE.hopOn - 0.3, [0.4, 1.45]);
    const open = 1 - E.inOut(seg(t, CUE.doors1, CUE.doors1 + 0.26));
    const dt = Math.max(0, t - CUE.go1); const x = 1.7 * dt * dt + 0.3 * dt;
    const wait = Math.sin(t * 2.2) * 0.008;
    return (
      <Street tex={tex} stopX={0}>
        <Bus tex={tex} x={x} driver={false} sign={tex.signs['7A']} open={open} roll={x / 0.5} lean={-ring(t, CUE.go1, 0.006, 1.6, 3)}
          inside={m.k >= 0.8 ? <Pawn x={m.x} z={m.z} y={m.y} color={C.you} leanX={m.leanX} squash={m.squash} /> : null} />
        {m.k < 0.8 ? <Pawn x={m.x} z={m.z} y={m.y + (m.k <= 0 ? wait : 0)} color={C.you} leanX={m.leanX} squash={m.squash} /> : null}
      </Street>
    );
  }
  if (id === 'run') {
    /* he comes running along the pavement to a bus that is already at the stop (25-0411), jumps on, and it leaves at T0 */
    const dur = CUE.runIn - CUE.runGo; const k = seg(t, CUE.runGo, CUE.runIn); const e = E.out(k);
    const h = k > 0 && k < 1 ? hop(t, CUE.runGo, CUE.runIn, 5) : 0;
    const on = stepOn(t, CUE.runIn - 0.02, [0.3, 1.1], 0.3);
    const run = { x: lerp(-4.6, 0.3, e), z: lerp(1.9, 1.1, e), y: WALK_Y + h * 0.26, leanZ: -0.32 * (1 - k * 0.5) };
    const open = 1 - E.inOut(seg(t, CUE.doors4, CUE.doors4 + 0.26));
    const dt = Math.max(0, t - CUE.T0); const x = 1.7 * dt * dt + 0.3 * dt;
    void dur;
    return (
      <Street tex={tex} stopX={0}>
        <Bus tex={tex} x={x} driver={false} sign={tex.signs['2A']} open={open} roll={x / 0.5} lean={-ring(t, CUE.T0, 0.006, 1.6, 3)}
          inside={on.k >= 0.8 ? <Pawn x={on.x} z={on.z} y={on.y} color={C.p2} leanX={on.leanX} /> : null} />
        {on.k <= 0 ? <Pawn x={run.x} z={run.z} y={run.y} color={C.p2} lean={run.leanZ} squash={(1 - h) * 0.08} /> : on.k < 0.8 ? <Pawn x={on.x} z={on.z} y={on.y} color={C.p2} leanX={on.leanX} squash={on.squash} /> : null}
      </Street>
    );
  }
  /* 'fix' and 'send': the same stop. This time the phone comes first: checked in on the pavement, then on board, then the bus leaves. */
  const m = stepOn(t, CUE.hopOn2 - 0.28, [0.4, 1.45]);
  const ok = seg(t, CUE.swipeOk - 0.05, CUE.swipeOk + 0.1);
  const joy = hop(t, CUE.swipeOk + 0.08, CUE.swipeOk + 0.42, 1);
  const open = id === 'send' ? 1 - E.inOut(seg(t, S.send.start + 0.05, S.send.start + 0.31)) : 1;
  const dt = Math.max(0, t - CUE.go2); const x = id === 'send' ? 1.7 * dt * dt + 0.3 * dt : 0;
  const raise = E.back(seg(t, S.fix.start + 0.15, S.fix.start + 0.5)) * (1 - seg(t, CUE.hopOn2 - 0.3, CUE.hopOn2 - 0.1));
  const you = <Pawn x={m.x} z={m.z} y={m.y + joy * 0.16} color={C.you} leanX={m.leanX} squash={m.squash - joy * 0.04} />;
  return (
    <Street tex={tex} stopX={0}>
      <Bus tex={tex} x={x} driver={false} sign={tex.signs['7A']} open={open} roll={x / 0.5} lean={id === 'send' ? -ring(t, CUE.go2, 0.006, 1.6, 3) : 0} inside={m.k >= 0.8 ? you : null} />
      {m.k < 0.8 ? you : null}
      {/* the phone, held up beside the figure: the app first, then the green tick */}
      {raise > 0.02 && m.k <= 0 ? (
        <group position={[m.x - 1.05, WALK_Y + 0.5 + raise * 1.3 + joy * 0.1, m.z + 0.15]} rotation={[-0.04, 0.1, -0.04]} scale={9.8 * raise}>
          <Phone screen={ok > 0.5 ? tex.phone.doneFix : tex.phone.idleFix} knob={ok > 0.5 ? null : E.inOut(seg(t, CUE.swipeOk - 0.45, CUE.swipeOk))} thumb={ok > 0.5 ? 0 : seg(t, CUE.swipeOk - 0.6, CUE.swipeOk - 0.45)} />
        </group>
      ) : null}
      {ok > 0 && id === 'fix' ? <pointLight position={[m.x + 0.5, 1.6, m.z + 0.8]} color={C.win} intensity={pulse(t, CUE.swipeOk, 0.6) * 5} distance={4} decay={1.5} /> : null}
    </Street>
  );
};

/* ---------------------------------------------------------------- the phone shots (inside the bus) */
const PhoneShots: React.FC<{ tex: Tex; t: number; id: string }> = ({ tex, t, id }) => {
  const first = id === 'swipe';
  const done = first ? CUE.swipe41 : CUE.tick4;
  const P = tex.phone;
  let screen = first ? P.idle41 : P.idle4; let knob: number | null = E.inOut(seg(t, done - (first ? 0.5 : 0.42), done)); let glow = 1;
  if (t >= done) { screen = first ? P.done41 : P.done4; knob = null; }
  if (!first && t < CUE.wake) { screen = P.lock4; knob = null; glow = lerp(0.0, 0.35, seg(t, S.count.start, CUE.wake)); }
  if (!first && t >= CUE.wake && t < CUE.wake + 0.25) glow = lerp(0.35, 1, seg(t, CUE.wake, CUE.wake + 0.25));
  const reachFrom = first ? S.swipe.start + 0.15 : CUE.wake + 0.25;
  const thumb = E.out(seg(t, reachFrom, done - (first ? 0.5 : 0.42))) * (1 - E.out(seg(t, done + 0.1, done + 0.4)));
  const tap = t >= done ? ring(t, done, 0.004, 9, 12) : 0;
  const raise = first ? 0 : (1 - E.out(seg(t, S.count.start, S.count.start + 0.5))) * 0.07;    // the phone comes up into view: he has only just sat down
  return (
    <BusInside tex={tex} t={t} sign={tex.signs[first ? '7A' : '2A']}>
      <group position={[PHONE_AT[0], PHONE_AT[1] - raise + tap, PHONE_AT[2]]} rotation={[-0.16, 0.05 + drift(t, 7, 0.015), drift(t, 8, 0.012) + raise * 2]}>
        <Phone screen={screen} knob={knob} thumb={thumb} glow={glow} color={first ? C.you : C.p2} />
      </group>
      {t >= done ? <pointLight position={[0, 1.3, 0.35]} color={C.win} intensity={pulse(t, done, 0.5) * 1.2} distance={2} decay={1.5} /> : null}
    </BusInside>
  );
};

/* ---------------------------------------------------------------- the verdict: five slips, one stamp */
export const SLIPS: [number, number, number][] = [[-0.215, -0.7, 0.05], [0.0, -0.715, -0.03], [0.215, -0.695, 0.04], [-0.11, -0.23, -0.04], [0.11, -0.238, 0.05]];   // x, z, yaw
export const SLIP = { w: 0.18, h: 0.252 };
/* the opening, on the same dark desk: ONE slip (Movia, bus, 1.000 kr.) and the phone with the check-in time of the
   41-second case (25-0294: checked in 09:06:56). The dial above them is the flat overlay; its light falls on the desk. */
const HookShots: React.FC<{ tex: Tex; t: number }> = ({ tex, t }) => {
  const hit = pulse(t, CUE.stamp0, 0.6);
  const wob = ring(t, CUE.slam, 0.03, 9, 12) + ring(t, CUE.stamp0, 0.012, 9, 12);
  const k = E.out5(seg(t, -0.3, 0.32));                       // the phone slides in beside the slip (in the picture on frame 0)
  const breathe = 0.86 + 0.14 * Math.sin(t * 2.4);
  const SL = { x: -0.08, z: 0.062, s: 1.2 }, PH = { x: 0.122, z: 0.066, s: 1.85 };
  const red = t >= CUE.stamp0;
  return (
    <Desk tex={tex} red={hit * 1.6} lamp={13}>
      <Card map={tex.slip} w={SLIP.w * SL.s} h={SLIP.h * SL.s} thick={0.003} p={[SL.x, 0.004, SL.z]} r={[-Math.PI / 2, 0, -0.05 + wob]} emissive={0.06} />
      <group position={[PH.x + (1 - k) * 0.3, 0.012, PH.z]} rotation={[-Math.PI / 2, 0, 0.08 + (1 - k) * 0.5]} scale={PH.s}>
        <Phone screen={tex.phone.done41} glow={breathe} />
      </group>
      <Glow tex={tex} p={[PH.x, 0.05, PH.z]} size={0.62} color="#3fe08e" o={0.2 * breathe * k} />
      <pointLight position={[PH.x, 0.22, PH.z]} color="#58e6a0" intensity={0.45 * breathe} distance={1.2} decay={1.6} />
      <pointLight position={[0, 0.45, -0.28]} color={red ? '#ff5a48' : C.signal} intensity={0.8 + hit * 2.2} distance={2} decay={1.5} />
    </Desk>
  );
};
const DeskShots: React.FC<{ tex: Tex; t: number }> = ({ tex, t }) => {
  const st = seg(t, CUE.stand - 0.1, CUE.stand);
  return (
    <Desk tex={tex} red={pulse(t, CUE.stand, 0.6) * 1.4 + SLIPS.reduce((a, _, i) => a + pulse(t, CUE.slip1 + i * 0.11, 0.25), 0) * 0.5}>
      {SLIPS.map(([x, z, yaw], i) => {
        const at = CUE.slip1 + i * 0.11; const k = seg(t, at - 0.16, at); if (k <= 0) return null;
        const e = E.in(k); const wob = ring(t, at, 0.05, 9, 14);
        return <Card key={i} map={tex.slip} w={SLIP.w} h={SLIP.h} thick={0.003} p={[x + (1 - e) * (i % 2 ? 0.4 : -0.4), 0.004 + i * 0.003 + (1 - e) * 1.2, z + (1 - e) * 0.3]} r={[-Math.PI / 2 + (1 - e) * 0.9, 0, yaw + (1 - e) * (i % 2 ? -0.8 : 0.8) + wob]} emissive={0.12} />;
      })}
      {st > 0 ? <Decal map={tex.staar} w={0.7} h={0.194} p={[0.0, 0.03 + (1 - E.in(st)) * 0.5, -0.515]} r={[-Math.PI / 2, 0, 0.09]} sx={lerp(2.2, 1, E.in(st))} sy={lerp(2.2, 1, E.in(st))} o={clamp(st * 2)} /> : null}
    </Desk>
  );
};

/* ---------------------------------------------------------------- the 216 decisions
   63 were about a late check-in in the app. 62 of those were upheld, 1 was cancelled (on procedure). From the checked case list. */
const ORDER = Array.from({ length: GRID.cols * GRID.rows }, (_, i) => i).sort((a, b) => rnd(a * 13.7 + 3) - rnd(b * 13.7 + 3));
const LATE = ORDER.slice(0, 63);
export const THE_ONE = LATE.slice().sort((a, b) => Math.abs(gridPos(a)[0] - 1.6) + Math.abs(gridPos(a)[1] - 2.5) - Math.abs(gridPos(b)[0] - 1.6) - Math.abs(gridPos(b)[1] - 2.5))[0];   // one near the front, right of the middle, where a label fits
const rank = new Map(LATE.slice().sort((a, b) => gridPos(a)[1] - gridPos(b)[1]).map((i, n) => [i, n]));   // lit back to front, like a wave
const FieldShot: React.FC<{ tex: Tex; t: number }> = ({ tex, t }) => {
  const look = (i: number) => {
    const n = rank.get(i);
    if (n === undefined) return { color: '#56626c', y: 0, scale: 1, glow: 0 };
    const a = CUE.light63 + n * 0.011; const on = seg(t, a, a + 0.12);
    const b = CUE.split + (n % 21) * 0.02; const red = seg(t, b, b + 0.15);
    const one = i === THE_ONE;
    const color = on <= 0 ? '#56626c' : red > 0.5 ? (one ? '#ffffff' : C.lose) : C.signal;
    return { color, y: hop(t, a, a + 0.3, 1) * 0.35 + (one ? hop(t, CUE.split + 0.2, CUE.split + 0.6, 1) * 0.5 : 0), scale: 1 + on * 0.22 + (one ? red * 0.25 : 0), glow: on * (one && red > 0.5 ? 1.6 : 1) };
  };
  return <Crowd tex={tex} look={look} />;
};

const SET: Record<string, 'hook' | 'desk' | 'phone' | 'field' | 'street'> = { hook: 'hook', ask: 'hook', swipe: 'phone', count: 'phone', verdict: 'desk', field: 'field' };
export const Story: React.FC<{ tex: Tex }> = ({ tex }) => {
  const t = useCurrentFrame() / FPS;
  const id = shotAt(t).id; const set = SET[id] ?? 'street';
  return (
    <>
      <Cam t={t} />
      {set === 'hook' ? <HookShots tex={tex} t={t} /> : set === 'desk' ? <DeskShots tex={tex} t={t} /> : set === 'phone' ? <PhoneShots tex={tex} t={t} id={id} /> : set === 'field' ? <FieldShot tex={tex} t={t} /> : <StreetShots tex={tex} t={t} id={id} />}
    </>
  );
};
export { PHONE_AT };
