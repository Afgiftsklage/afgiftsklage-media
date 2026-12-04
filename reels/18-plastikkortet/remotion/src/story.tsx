/* The story: 12 shots on four sets (the dark desk, the station, inside the train, the December calendar).
   The case shots keep the real time of day: 07:40 on 8 December 2025 is before sunrise, so the station and the
   train are dark. The stake, the order, the calendar and the complaint are on the dark desk set with glow.
   Only the last three shots (the habit, not the case) are in daylight.
   Each shot is a camera (camAt) and what the actors do at time t.
   Times come from timeline.json (tools/timeline.py); nothing here has a number of seconds that the voice decides. */
import React from 'react';
import * as THREE from 'three';
import { useThree } from '@react-three/fiber';
import { useCurrentFrame } from 'remotion';
import { C, CUE, E, FPS, S, clamp, drift, hop, lerp, lerp3, pulse, ring, seg, shotAt } from './lib';
import { CAL, Calendar, Card, DOOR_AT_ZERO, Decal, Desk, Glow, Phone, Station, TrainInside, calPos, type TileLook } from './parts';
import { Person, Platform, RailCar } from './kit';
import type { Tex } from './tex';

type V3 = [number, number, number];
export type CamState = { p: V3; l: V3; fov: number; roll: number };
const mix = (a: CamState, b: CamState, k: number): CamState => ({ p: lerp3(a.p, b.p, k), l: lerp3(a.l, b.l, k), fov: lerp(a.fov, b.fov, k), roll: lerp(a.roll, b.roll, k) });
const cs = (p: V3, l: V3, fov = 30, roll = 0): CamState => ({ p, l, fov, roll });

/* the student: coral, beanie, scarf, backpack (going to school; no other trait from the case) */
const YOU = { color: C.you, wear: ['beanie', 'scarf', 'backpack'] as ('beanie' | 'scarf' | 'backpack')[], colors: { beanie: '#2c3e5c', scarf: '#f6c419', backpack: '#2c3e5c' } };

/* at the door: the figure on the platform, the open door straight behind it. Same framing in the dark (boarding)
   and in daylight (the habit): same place, other ending. */
const DOOR_A = cs([3.4, 1.55, 8.4], [-0.3, 1.45, -0.6], 34), DOOR_B = cs([3.0, 1.5, 7.6], [-0.3, 1.42, -0.6], 34);
const HOOK = [cs([0, 1.7, 0.3], [0, 0, -0.12], 30, 0.012), cs([0, 1.63, 0.29], [0, 0, -0.118], 30, 0)];
/* inside the train: your seat is on the aisle at x = 0, z = 0.66, facing +X (forward) */
const SEAT: V3 = [0, 0.5, 0.66];   // a seat cushion's centre: the car is placed so that one sits at x = 0
const PHONE_AT: V3 = [0.36, 1.13, 0.6];
const PH_A = cs([-0.3, 1.24, 0.64], [0.36, 1.16, 0.6], 30, 0.02), PH_B = cs([-0.24, 1.235, 0.635], [0.36, 1.16, 0.6], 30, 0);

/* ---------------------------------------------------------------- camera per shot */
export const camAt = (t: number): CamState => {
  const sh = shotAt(t); const k = seg(t, sh.start, sh.end); let c: CamState;
  switch (sh.id) {
    case 'hook': {
      /* the stake: down on the desk, the slip on frame 0, the phone slides in beside it */
      c = mix(HOOK[0], HOOK[1], E.out(k));
      const sk = ring(t, CUE.slam, 0.012, 11, 10) + ring(t, CUE.bestilt, 0.006, 11, 11); c.p[1] += sk; c.roll += sk * 1.4;
      const w = E.in(seg(t, CUE.rewind, sh.end));              // the rewind: the camera is pulled up and away
      c.p[1] += w * 1.5; c.p[2] += w * 0.45; c.roll -= w * 0.5; break;
    }
    case 'board': {
      c = mix(DOOR_A, DOOR_B, E.out(k));
      const w = 1 - E.out5(seg(t, sh.start, sh.start + 0.4));   // ...and lands here
      c.p[0] += w * 2.2; c.p[2] += w * 4; c.roll += w * 0.25; break;
    }
    case 'expired': c = mix(PH_A, PH_B, E.out(k)); c.p[1] += ring(t, CUE.udloebet, 0.003, 10, 12); break;
    case 'control': c = mix(cs([-3.6, 1.75, -0.85], [1.2, 0.95, 0.55], 34), cs([-3.3, 1.72, -0.8], [1.2, 0.95, 0.55], 34), E.out(k)); break;
    case 'scan': c = mix(cs([-0.32, 1.27, 0.6], [1.2, 1.3, 0.47], 36), cs([-0.27, 1.265, 0.597], [1.2, 1.3, 0.47], 36), E.out(k)); c.p[1] += ring(t, CUE.noCard, 0.006, 10, 10); break;
    case 'plastic': {
      c = mix(cs([0.0, 0.98, 0.22], [0.0, 0, -0.09], 30, -0.01), cs([0.0, 0.9, 0.2], [0.0, 0, -0.085], 30, 0), E.out(k));
      c.p[1] += ring(t, CUE.flip, 0.004, 10, 12) + ring(t, CUE.envelope + 0.2, 0.006, 10, 12); break;
    }
    case 'days': c = mix(cs([-0.05, 22.0, 7.2], [-0.15, 0, -2.4], 40, -0.015), cs([-0.12, 20.8, 6.7], [-0.15, 0, -2.4], 40, 0), E.out(k)); c.p[1] += ring(t, CUE.arrive, 0.04, 10, 11); break;
    case 'complain': c = mix(cs([0.03, 1.05, 0.26], [0.02, 0, -0.1], 30, 0.01), cs([0.02, 0.96, 0.24], [0.02, 0, -0.1], 30, 0), E.out(k)); break;
    case 'fixed': {
      const [x8, z8] = calPos(8);
      const dz = -1.4;   // the calendar sits lower in the frame, so the month and weekday rows are not behind the caption
      c = mix(cs([x8 + 1.05, 12.0, z8 + 4.4 + dz], [x8 + 0.95, 0, z8 + 0.35 + dz], 36, 0.02), cs([x8 + 1.0, 11.2, z8 + 4.15 + dz], [x8 + 0.9, 0, z8 + 0.35 + dz], 36, 0), E.out(k));
      const sk = ring(t, CUE.staar, 0.05, 10, 9); c.p[1] += sk; c.roll += sk * 0.5; break;
    }
    case 'rule': c = mix(DOOR_A, DOOR_B, E.out(k)); break;
    case 'tip': c = mix(DOOR_B, cs([2.8, 1.5, 7.2], [-0.4, 1.42, -0.6], 34), E.out(k)); break;
    default: c = mix(cs([2.8, 1.5, 7.2], [-0.4, 1.42, -0.6], 34), cs([3.6, 1.55, 7.4], [1.2, 1.5, -0.6], 34), E.inOut(k));   // 'send'
  }
  const a = sh.id === 'expired' || sh.id === 'plastic' ? 0.0012 : sh.id === 'hook' || sh.id === 'complain' ? 0.0025 : sh.id === 'days' || sh.id === 'fixed' ? 0.02 : 0.01;   // hand-held life, scaled to the set
  c.p = [c.p[0] + drift(t, 1, a), c.p[1] + drift(t, 2, a * 0.7), c.p[2] + drift(t, 3, a)];
  c.roll += drift(t, 4, 0.003);
  return c;
};
const applyCam = (cam: THREE.PerspectiveCamera, c: CamState) => {
  cam.position.set(...c.p); cam.up.set(0, 1, 0); cam.lookAt(...c.l); cam.rotateZ(c.roll);
  cam.fov = c.fov; cam.near = 0.03; cam.far = 200; cam.updateProjectionMatrix(); cam.updateMatrixWorld();
};
/* where a point in the scene lands on the 1080 x 1920 frame: lets the text sit on 3D things with no tracking step */
const pc = new THREE.PerspectiveCamera(30, 1080 / 1920, 0.03, 200);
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

/* ---------------------------------------------------------------- stepping onto the train
   from the platform to the edge, up into the doorway, then inside. go = when the first hop starts. */
const stepOn = (t: number, go: number, from: [number, number], dur = 0.7) => {
  const k = seg(t, go, go + dur); const e = E.inOut(k);
  const pts: [number, number, number][] = [[from[0], 0, from[1]], [0, 0, 0.25], [0, 0.06, -0.55], [0.15, 0.06, -1.25]];
  const cut = [0, 0.45, 0.8, 1]; let n = 0; while (n < 2 && e > cut[n + 1]) n++;
  const f = (e - cut[n]) / (cut[n + 1] - cut[n]);
  const h = k > 0 && k < 1 ? hop(t, go, go + dur, 3) : 0;
  return { x: lerp(pts[n][0], pts[n + 1][0], f), y: lerp(pts[n][1], pts[n + 1][1], f) + h * 0.2, z: lerp(pts[n][2], pts[n + 1][2], f), squash: k > 0 && k < 1 ? (1 - h) * 0.07 : 0, leanX: k > 0 && k < 1 ? -0.14 : 0, k };
};
const pullOut = (t: number, go: number) => { const dt = Math.max(0, t - go); return 0.9 * dt * dt + 0.2 * dt; };   // metres the train has moved since it started

/* ---------------------------------------------------------------- the station shots */
const StationShots: React.FC<{ tex: Tex; t: number; id: string }> = ({ tex, t, id }) => {
  if (id === 'board') {
    const m = stepOn(t, CUE.hopOn - 0.25, [0.35, 1.5]);
    const doors = 1 - E.inOut(seg(t, CUE.doorsShut, CUE.doorsShut + 0.35));
    const x = pullOut(t, CUE.go1);
    const wait = Math.sin(t * 2.2) * 0.008;
    const inside = t > CUE.doorsShut + 0.3;
    return (
      <Station tex={tex} night trainX={DOOR_AT_ZERO + x} doors={doors}>
        {!inside ? <Person {...YOU} x={m.x} z={m.z} y={m.y + (m.k <= 0 ? wait : 0)} leanX={m.leanX} squash={m.squash} turn={Math.PI} /> : null}
      </Station>
    );
  }
  /* 'rule', 'tip', 'send': daylight, the same door. Phone first: the card is there and valid. Then on board. */
  const m = stepOn(t, CUE.hopOn2 - 0.2, [0.35, 1.5]);
  const ok = t >= CUE.okCard;
  const joy = hop(t, CUE.okCard + 0.08, CUE.okCard + 0.42, 1);
  const doors = id === 'send' ? 1 - E.inOut(seg(t, S.send.start + 0.05, S.send.start + 0.4)) : 1;
  const x = id === 'send' ? pullOut(t, CUE.go2) : 0;
  const raise = E.back(seg(t, S.rule.start + 0.25, S.rule.start + 0.65)) * (1 - seg(t, CUE.hopOn2 - 0.35, CUE.hopOn2 - 0.15));
  const inside = id === 'send' && t > S.send.start + 0.35;
  return (
    <Station tex={tex} night={false} trainX={DOOR_AT_ZERO + x} doors={doors}>
      {!inside ? <Person {...YOU} x={m.x} z={m.z} y={m.y + joy * 0.14} leanX={m.leanX} squash={m.squash - joy * 0.04} turn={Math.PI} /> : null}
      {/* the phone, held up beside the figure: the card, then the green GYLDIGT */}
      {raise > 0.02 && m.k <= 0 ? (
        <group position={[m.x + 0.95, 0.55 + raise * 1.25 + joy * 0.08, m.z + 0.35]} rotation={[-0.04, 0.32, 0.04]} scale={8.6 * raise}>
          <Phone screen={ok ? tex.valid : tex.phone.card0} />
        </group>
      ) : null}
      {ok && id === 'rule' ? <pointLight position={[m.x + 1, 1.8, m.z + 1]} color={C.win} intensity={pulse(t, CUE.okCard, 0.6) * 6} distance={4} decay={1.5} /> : null}
    </Station>
  );
};

/* ---------------------------------------------------------------- inside the train */
const TrainShots: React.FC<{ tex: Tex; t: number; id: string }> = ({ tex, t, id }) => {
  const P = tex.phone;
  if (id === 'expired') {
    const screen = t < CUE.udloebet ? P.card0 : t < CUE.nyt ? P.card1 : P.card2;
    const tap = ring(t, CUE.udloebet, 0.003, 9, 12) + ring(t, CUE.nyt, 0.002, 9, 12);
    return (
      <TrainInside tex={tex} t={t}>
        <group position={[PHONE_AT[0], PHONE_AT[1] + tap, PHONE_AT[2]]} rotation={[0, -Math.PI / 2 + 0.06, 0]}>
          <group rotation={[-0.12, 0, drift(t, 8, 0.012)]}><Phone screen={screen} /></group>
        </group>
        {t >= CUE.udloebet && t < CUE.nyt ? <pointLight position={[0.2, 1.2, 0.6]} color={C.lose} intensity={pulse(t, CUE.udloebet, 0.5) * 1.2} distance={2} decay={1.5} /> : null}
        {t >= CUE.nyt ? <pointLight position={[0.2, 1.2, 0.6]} color={C.win} intensity={pulse(t, CUE.nyt + 0.1, 0.5) * 1.0} distance={2} decay={1.5} /> : null}
      </TrainInside>
    );
  }
  /* 'control' and 'scan': the inspector comes down the aisle from the front of the car, stops at your seat */
  const go = CUE.inspIn, stop = Math.max(go + 0.6, CUE.scanUp - 0.15);
  const k = seg(t, go, stop); const ix = lerp(4.3, 1.4, E.inOut(k));
  const ih = k > 0 && k < 1 ? hop(t, go, stop, 5) : 0;
  const settle = ring(t, stop, 0.04, 3, 6);
  const scan = id === 'scan';
  return (
    <TrainInside tex={tex} t={t}>
      {!scan ? <Person {...YOU} x={SEAT[0] + 0.04} z={SEAT[2]} y={SEAT[1]} scale={0.8} turn={Math.PI / 2} /> : null}
      <Person inspector wear={['scanner']} x={ix} z={scan ? 0.42 : 0.12} y={ih * 0.16} squash={(1 - ih) * 0.05 * (k < 1 ? 1 : 0) + settle} turn={-Math.PI / 2 + (scan ? 0.35 : 0)} lean={k < 1 ? 0.12 : 0} />
      {/* your phone, held out to the inspector: no valid card */}
      {/* POV: you hold the phone up; the inspector stands beyond it */}
      {scan ? (
        <group position={[0.36, 1.155 + E.back(seg(t, CUE.scanUp, CUE.scanUp + 0.3)) * 0.035, 0.55]} rotation={[0, -Math.PI / 2 + 0.1, 0]}>
          <group rotation={[0.05, 0, drift(t, 9, 0.01)]}><Phone screen={t >= CUE.noCard ? tex.noCard : P.card1} /></group>
        </group>
      ) : null}
      {scan && t >= CUE.noCard ? <pointLight position={[0.15, 1.2, 0.6]} color={C.lose} intensity={pulse(t, CUE.noCard, 0.6) * 2.5} distance={2.5} decay={1.5} /> : null}
    </TrainInside>
  );
};

/* ---------------------------------------------------------------- the dark desk */
export const SLIP = { w: 0.18, h: 0.252 };
const HookShots: React.FC<{ tex: Tex; t: number }> = ({ tex, t }) => {
  const wob = ring(t, CUE.slam, 0.03, 9, 12);
  const k = E.out5(seg(t, CUE.phoneIn, CUE.phoneIn + 0.4));
  const ok = pulse(t, CUE.bestilt, 0.7);
  const SL = { x: -0.06, z: 0.07, s: 1.45 }, PH = { x: 0.135, z: 0.07, s: 1.85 };
  return (
    <Desk tex={tex} red={0.4} lamp={13}>
      <Card map={tex.slip} w={SLIP.w * SL.s} h={SLIP.h * SL.s} thick={0.003} p={[SL.x, 0.004, SL.z]} r={[-Math.PI / 2, 0, -0.05 + wob]} emissive={0.06} />
      {k > 0 ? (
        <group position={[PH.x + (1 - k) * 0.35, 0.012, PH.z]} rotation={[-Math.PI / 2, 0, 0.08 + (1 - k) * 0.5]} scale={PH.s}>
          <Phone screen={tex.phone.ordered} />
        </group>
      ) : null}
      <Glow tex={tex} p={[PH.x, 0.05, PH.z]} size={0.62} color="#3fe08e" o={(0.12 + ok * 0.25) * k} />
      <pointLight position={[PH.x, 0.22, PH.z]} color="#58e6a0" intensity={(0.3 + ok * 0.8) * k} distance={1.2} decay={1.6} />
      <pointLight position={[-0.1, 0.4, -0.2]} color="#ff5a48" intensity={0.9} distance={1.6} decay={1.5} />
    </Desk>
  );
};
/* the order: the phone flat on the desk; "Plastikkort" lights up on the word; the envelope drops in */
const PlasticShot: React.FC<{ tex: Tex; t: number }> = ({ tex, t }) => {
  const hi = t >= CUE.flip;
  const env = seg(t, CUE.envelope, CUE.envelope + 0.28); const e = E.in(env);
  const wob = ring(t, CUE.envelope + 0.28, 0.04, 9, 12);
  return (
    <Desk tex={tex} red={0} lamp={11}>
      <group position={[-0.005, 0.006, -0.01]} rotation={[-Math.PI / 2, 0, -0.04]} scale={1.85}>
        <Phone screen={hi ? tex.orderHi : tex.order} />
      </group>
      <Glow tex={tex} p={[0, 0.05, -0.02]} size={0.5} color="#ffb02e" o={hi ? 0.1 + pulse(t, CUE.flip, 0.6) * 0.3 : 0} />
      {env > 0 ? <Card map={tex.envelope} w={0.16} h={0.103} thick={0.003} p={[0.07 + (1 - e) * 0.2, 0.02 + (1 - e) * 0.5, 0.115 + (1 - e) * 0.1]} r={[-Math.PI / 2 + (1 - e) * 0.8, 0, 0.12 + (1 - e) * 0.9 + wob]} emissive={0.08} /> : null}
    </Desk>
  );
};
const ComplainShot: React.FC<{ tex: Tex; t: number }> = ({ tex, t }) => {
  const k = E.out5(seg(t, CUE.letter, CUE.letter + 0.4));
  return (
    <Desk tex={tex} red={0.2}>
      <Card map={tex.slip} w={SLIP.w} h={SLIP.h} thick={0.003} p={[0.1, 0.004, -0.07]} r={[-Math.PI / 2, 0, 0.2]} emissive={0.05} />
      <Card map={tex.letter} w={0.2} h={0.284} thick={0.002} p={[-0.03 - (1 - k) * 0.3, 0.008, 0.02 + (1 - k) * 0.05]} r={[-Math.PI / 2, 0, -0.06 + (1 - k) * 0.4]} emissive={0.07} />
    </Desk>
  );
};

/* ---------------------------------------------------------------- the calendar
   'days': the 8th (the train) lights first. Then the envelope hops one day at a time from the 6th to the 20th;
   every day it passes before the card is valid goes dark red. The 20th turns green.
   'fixed': the same calendar: the 9th gets its tag (corrected), the slip lands on the 8th, the stamp. */
const PATH = Array.from({ length: 15 }, (_, i) => 6 + i);      // 6, 7, ... 20
const envAt = (t: number) => {
  const k = seg(t, CUE.walk0, CUE.walk1); const f = k * (PATH.length - 1); const i = Math.min(PATH.length - 2, Math.floor(f)); const u = f - i;
  const [x0, z0] = calPos(PATH[i]), [x1, z1] = calPos(PATH[i + 1]);
  const at = k >= 1 ? 20 : PATH[i];
  return { x: lerp(x0, x1, E.inOut(u)), z: lerp(z0, z1, E.inOut(u)), y: k > 0 && k < 1 ? 0.5 * 4 * u * (1 - u) : 0, at, k };
};
const CalendarShots: React.FC<{ tex: Tex; t: number; id: string }> = ({ tex, t, id }) => {
  const fixed = id === 'fixed';
  const env = envAt(t);
  const look = (d: number): TileLook => {
    const base: TileLook = { color: '#2a343c' };
    if (d === 8) { const on = fixed ? 1 : seg(t, S.days.start + 0.15, S.days.start + 0.35); return { color: on > 0.5 ? C.lose : base.color, lift: (fixed ? 0 : hop(t, S.days.start + 0.15, S.days.start + 0.5, 1) * 0.3), glow: on }; }
    if (d === 6) return { color: '#c98a1c', glow: 0.5 };
    if (d === 20) { const g = fixed ? 1 : seg(t, CUE.arrive, CUE.arrive + 0.1); return { color: g > 0.5 ? '#1f9a5c' : base.color, glow: g, lift: fixed ? 0 : hop(t, CUE.arrive, CUE.arrive + 0.35, 1) * 0.25 }; }
    if (d === 9 && fixed) { const g = seg(t, CUE.rettet, CUE.rettet + 0.1); return { color: g > 0.5 ? '#2d6f8f' : '#4a1e1c', glow: g * 0.8, lift: hop(t, CUE.rettet, CUE.rettet + 0.35, 1) * 0.2 }; }
    if (d > 8 && d < 20) { const passed = fixed || (env.k > 0 && PATH.indexOf(d) <= (env.k * (PATH.length - 1))); return { color: passed ? '#4a1e1c' : base.color, glow: passed ? 0.12 : 0 }; }
    return base;
  };
  const [x8, z8] = calPos(8);
  const st = fixed ? seg(t, CUE.staar - 0.1, CUE.staar) : 0;
  const slipK = fixed ? seg(t, CUE.staar - 0.32, CUE.staar - 0.1) : 0;
  return (
    <Calendar tex={tex} look={look}>
      {/* the envelope with the plastic card */}
      {!fixed && t >= CUE.walk0 - 0.35 ? (
        <Card map={tex.envelope} w={1.08} h={0.694} thick={0.02} p={[env.x, 0.16 + env.y + (1 - E.out(seg(t, CUE.walk0 - 0.35, CUE.walk0))) * 1.2, env.z]} r={[-Math.PI / 2, 0, 0.08 + ring(t, CUE.arrive, 0.08, 6, 8)]} emissive={0.12} />
      ) : null}
      {fixed ? <Card map={tex.envelope} w={0.86} h={0.553} thick={0.02} p={calPos(20).length ? [calPos(20)[0], 0.16, calPos(20)[1]] : [0, 0, 0]} r={[-Math.PI / 2, 0, 0.08]} emissive={0.12} /> : null}
      {/* the train day: a small figure on the 8th */}
      <Person {...YOU} x={x8 - 0.18} z={z8 + 0.12} y={0.08 + (fixed ? 0 : hop(t, S.days.start + 0.15, S.days.start + 0.5, 1) * 0.3)} scale={0.34} turn={0.3} />
      {fixed && slipK > 0 ? <Card map={tex.slip} w={0.56} h={0.78} thick={0.01} p={[x8 + 0.1, 0.1 + (1 - E.in(slipK)) * 1.5, z8 + 0.05]} r={[-Math.PI / 2 + (1 - E.in(slipK)) * 0.7, 0, 0.12 + ring(t, CUE.staar - 0.1, 0.06, 9, 12)]} emissive={0.1} /> : null}
      {st > 0 ? <Decal map={tex.staar} w={2.1} h={0.583} p={[x8 + 0.95, 0.32 + (1 - E.in(st)) * 0.8, z8 + 0.8]} r={[-Math.PI / 2, 0, 0.1]} sx={lerp(2.2, 1, E.in(st))} sy={lerp(2.2, 1, E.in(st))} o={clamp(st * 2)} /> : null}
    </Calendar>
  );
};
void CAL;

const SET: Record<string, 'hook' | 'station' | 'train' | 'plastic' | 'cal' | 'complain'> = {
  hook: 'hook', board: 'station', expired: 'train', control: 'train', scan: 'train', plastic: 'plastic', days: 'cal', complain: 'complain', fixed: 'cal', rule: 'station', tip: 'station', send: 'station',
};
/* every kit model, mounted on every frame but out of sight: each render tab loads all the files on its first frame,
   so a figure that appears later never starts a load mid-shot (a load started by a figure that is then taken off
   the stage left its delayRender open and stopped the render) */
const Preload: React.FC = () => (
  <group position={[0, -500, 0]} visible={false}>
    <Person /><Person inspector /><RailCar kind="train" /><RailCar kind="train" mid /><Platform />
  </group>
);
export const Story: React.FC<{ tex: Tex }> = ({ tex }) => {
  const t = useCurrentFrame() / FPS;
  const id = shotAt(t).id; const set = SET[id];
  return (
    <>
      <Cam t={t} />
      <Preload />
      {set === 'hook' ? <HookShots tex={tex} t={t} /> : set === 'station' ? <StationShots tex={tex} t={t} id={id} /> : set === 'train' ? <TrainShots tex={tex} t={t} id={id} />
        : set === 'plastic' ? <PlasticShot tex={tex} t={t} /> : set === 'cal' ? <CalendarShots tex={tex} t={t} id={id} /> : <ComplainShot tex={tex} t={t} />}
    </>
  );
};
export { PHONE_AT, SEAT };
