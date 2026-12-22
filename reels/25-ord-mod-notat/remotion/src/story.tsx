/* The story: 16 shots on three sets (the dark desk, the dark stage, Haslev station in daylight).
   The case shots keep the real time of day: the check was at 16.37 on 27 August 2025, so the station is in
   afternoon sun. The stake, the note, the complaint, the clock and the verdict are on the dark sets with glow.
   One shot (split) is drawn twice, side by side in time: her account on top, the conductor's note below.
   Each shot is a camera (camAt) and what the actors do at time t.
   Times come from timeline.json (tools/timeline.py); nothing here has a number of seconds that the voice decides. */
import React from 'react';
import * as THREE from 'three';
import { useThree } from '@react-three/fiber';
import { useCurrentFrame } from 'remotion';
import { C, CUE, E, FPS, S, clamp, drift, hop, lerp, lerp3, pulse, ring, seg, shotAt, tw } from './lib';
import { CON_DOOR, Card, Clock, Decal, Desk, HER_DOOR, Handheld, READER, Scale, Stage, Station, Train, TravelCard, Glow } from './parts';
import { Person, Phone, Platform, RailCar, Reader } from './kit';
import type { Tex } from './tex';

type V3 = [number, number, number];
export type CamState = { p: V3; l: V3; fov: number; roll: number };
export type Variant = 'main' | 'her' | 'note';
const mix = (a: CamState, b: CamState, k: number): CamState => ({ p: lerp3(a.p, b.p, k), l: lerp3(a.l, b.l, k), fov: lerp(a.fov, b.fov, k), roll: lerp(a.roll, b.roll, k) });
const cs = (p: V3, l: V3, fov = 30, roll = 0): CamState => ({ p, l, fov, roll });

/* her: coral with a dark bag. The conductor: the kit inspector (generic cap, collar, badge) with a handheld. */
const HER = { color: C.you, wear: ['bag'] as 'bag'[], colors: { bag: '#2c3e5c' } };
const CON = { inspector: true, wear: ['scanner'] as 'scanner'[] };
const CON_AT: V3 = [CON_DOOR, 0.06, -0.3];        // the conductor in her doorway, leaning out to look down the platform
const OUT_AT: V3 = [-3.25, 0, 1.25];              // where she stands on the platform, in her account
const NEAR_READER: V3 = [READER[0] + 0.62, 0, READER[2] + 0.32];
const ALONG = (k: number) => mix(cs([-9.6, 2.35, 5.6], [2.6, 0.95, -0.2], 28), cs([-9.0, 2.3, 5.3], [2.6, 0.97, -0.2], 28), k);
const SIDE_A = cs([-1.6, 1.85, 9.6], [-3.6, 0.95, 0.4], 32), SIDE_B = cs([-1.85, 1.8, 8.8], [-3.6, 0.95, 0.4], 32);
const READ_A = cs([-3.6, 1.85, 9.8], [-1.35, 1.0, 1.9], 32), READ_B = cs([-3.4, 1.8, 9.0], [-1.35, 1.0, 1.9], 32);
const SPLIT_CAM = (k: number) => mix(cs([-8.2, 2.6, 9.4], [0.2, 0.85, 0.2], 30), cs([-7.9, 2.55, 9.0], [0.2, 0.86, 0.2], 30), k);
const SCAN_CAM: V3 = [4.05, 1.36, -1.42];
const HANDHELD_AT: V3 = [4.5, 1.24, -0.95];

/* ---------------------------------------------------------------- camera per shot
   Rule for the cuts: the thing the next shot is about sits where the eye already is. */
export const camAt = (t: number, v: Variant = 'main'): CamState => {
  const sh = shotAt(t); const k = seg(t, sh.start, sh.end); let c: CamState;
  switch (sh.id) {
    case 'open': {
      c = mix(cs([0.0, 0.92, 0.2], [0.0, 0, -0.055], 30, 0.015), cs([0.0, 0.84, 0.18], [0.0, 0, -0.05], 30, 0), E.out(k));
      const sk = ring(t, 0, 0.012, 11, 10) + ring(t, CUE.amount, 0.008, 11, 11); c.p[1] += sk; c.roll += sk * 1.2; break;
    }
    case 'thought': c = mix(cs([1.9, 1.95, 8.6], [-0.2, 0.92, 0.6], 30, 0.01), cs([1.7, 1.9, 7.8], [-0.2, 0.95, 0.6], 30, 0), E.out(k)); break;
    case 'note': {
      c = mix(cs([0.02, 0.56, 0.12], [0.0, 0, -0.025], 30, -0.02), cs([0.02, 0.5, 0.11], [0.0, 0, -0.022], 30, 0), E.out(k));
      const w = E.in(seg(t, CUE.rewind, sh.end));              // the rewind: the camera is pulled up and away
      c.p[1] += w * 1.4; c.p[2] += w * 0.5; c.roll -= w * 0.5; break;
    }
    case 'board': {
      c = mix(SIDE_A, SIDE_B, E.out(k));
      const w = 1 - E.out5(seg(t, sh.start, sh.start + 0.4));   // ...and lands here
      c.p[0] += w * 2.4; c.p[2] += w * 4; c.roll += w * 0.25; break;
    }
    case 'remember': c = mix(cs([-2.9, 1.6, 5.4], [-4.2, 1.02, -0.4], 30), cs([-3.05, 1.58, 4.9], [-4.2, 1.04, -0.4], 30), E.out(k)); c.p[1] += ring(t, CUE.startle, 0.01, 10, 12); break;
    case 'reader': c = mix(cs([-4.42, 1.5, -1.0], [READER[0], 0.95, READER[2]], 32), cs([-4.38, 1.49, -0.88], [READER[0], 0.95, READER[2]], 32), E.out(k)); break;
    case 'out': c = mix(SIDE_A, SIDE_B, E.out(k)); break;
    case 'whistle': c = ALONG(E.out(k)); c.p[1] += ring(t, CUE.whistle, 0.006, 12, 10); break;
    case 'hopon': c = mix(cs([-0.2, 1.62, 5.4], [3.7, 1.0, -0.15], 33), cs([0.2, 1.6, 5.0], [3.9, 1.0, -0.2], 33), E.out(k)); break;
    case 'scan': c = mix(cs(SCAN_CAM, HANDHELD_AT, 34), cs([SCAN_CAM[0] + 0.05, SCAN_CAM[1], SCAN_CAM[2] + 0.06], HANDHELD_AT, 34), E.out(k)); c.p[1] += ring(t, CUE.scanBeep, 0.004, 12, 12); break;
    case 'complaint': c = mix(cs([0.06, 1.3, 0.42], [0.0, 0, -0.1], 30, 0.03), cs([0.03, 1.2, 0.38], [0.0, 0, -0.1], 30, 0), E.out(k)); break;
    case 'split': c = SPLIT_CAM(E.inOut(k)); if (v === 'her') c.l = [c.l[0], c.l[1] + 1.9, c.l[2]]; break;   // top half: her a little lower, clear of the caption
    case 'clock': c = mix(cs([0.35, 1.5, 7.4], [0, 1.38, 0], 30, -0.01), cs([0.2, 1.48, 6.7], [0, 1.4, 0], 30, 0), E.out(k)); c.p[1] += ring(t, CUE.sweep + 0.95, 0.008, 10, 10); break;
    case 'scale': {
      c = mix(cs([0.0, 1.35, 7.6], [0, 0.98, 0], 30), cs([0.0, 1.3, 6.9], [0, 0.98, 0], 30), E.out(k));
      const sk = ring(t, CUE.ord + 0.15, 0.01, 10, 12) + ring(t, CUE.notat + 0.15, 0.01, 10, 12) + ring(t, CUE.tip + 0.2, 0.025, 9, 9); c.p[1] += sk; c.roll += sk * 0.8; break;
    }
    case 'next': c = mix(READ_A, READ_B, E.out(k)); c.p[1] += ring(t, CUE.tapOk, 0.004, 12, 12); break;
    default: c = mix(READ_B, cs([-3.2, 1.78, 8.3], [-1.35, 1.02, 1.9], 32), E.out(k));   // 'send': same place as 'next', the next train comes in
  }
  const a = 0.008;   // hand-held life: tiny, slow, never the same on two axes
  const desk = ['open', 'note', 'complaint'].includes(sh.id) ? 0.12 : 1;
  c.p = [c.p[0] + drift(t, 1, a * desk), c.p[1] + drift(t, 2, a * 0.7 * desk), c.p[2] + drift(t, 3, a * desk)];
  c.roll += drift(t, 4, 0.003);
  return c;
};
const applyCam = (cam: THREE.PerspectiveCamera, c: CamState) => {
  cam.position.set(...c.p); cam.up.set(0, 1, 0); cam.lookAt(...c.l); cam.rotateZ(c.roll);
  cam.fov = c.fov; cam.near = 0.02; cam.far = 260; cam.updateProjectionMatrix(); cam.updateMatrixWorld();
};
/* where a point in the scene lands on the frame (w x h): lets the text sit on 3D things with no tracking step */
const pc = new THREE.PerspectiveCamera(30, 1080 / 1920, 0.02, 260);
export const project = (w: V3, t: number, h = 1920, variant: Variant = 'main'): [number, number] => {
  pc.aspect = 1080 / h; applyCam(pc, camAt(t, variant));
  const v = new THREE.Vector3(...w).project(pc);
  return [(v.x * 0.5 + 0.5) * 1080, (1 - (v.y * 0.5 + 0.5)) * h];
};
const Cam: React.FC<{ t: number; v: Variant }> = ({ t, v }) => {
  const camera = useThree((s) => s.camera) as THREE.PerspectiveCamera;
  const size = useThree((s) => s.size);
  React.useLayoutEffect(() => { camera.aspect = size.width / size.height; applyCam(camera, camAt(t, v)); });
  return null;
};

/* ---------------------------------------------------------------- her moves on the platform (pure functions of t) */
type Pose = { x: number; z: number; y: number; turn: number; squash: number; leanX: number; lean: number };
const still = (p: V3, turn: number): Pose => ({ x: p[0], z: p[2], y: p[1], turn, squash: 0, leanX: 0, lean: 0 });
/* a walk along waypoints with little hops (how the game pieces walk), leaning into the walk */
const walkTo = (t: number, t0: number, t1: number, pts: number[][], hops: number, turnFrom: number, turnTo: number): Pose | null => {
  const k = seg(t, t0, t1); if (t < t0 || t > t1) return null;
  const e = E.inOut(k); const n = pts.length - 1; const i = Math.min(n - 1, Math.floor(e * n)); const f = e * n - i;
  const h = hop(t, t0, t1, hops);
  return { x: lerp(pts[i][0], pts[i + 1][0], f), z: lerp(pts[i][1], pts[i + 1][1], f), y: h * 0.2 + lerp(pts[i][2] ?? 0, pts[i + 1][2] ?? 0, f), turn: lerp(turnFrom, turnTo, E.out(clamp(k * 3))), squash: (1 - h) * 0.07, leanX: -0.13, lean: 0 };
};
const her = (t: number, id: string, variant: Variant): Pose => {
  const DOOR_IN: V3 = [HER_DOOR, 0.06, -0.42];
  if (id === 'board') {
    return walkTo(t, CUE.walk, CUE.stepIn + 0.05, [[-2.5, 3.3], [-3.7, 1.2], [HER_DOOR, 0.15], [HER_DOOR, -0.42, 0.06]], 6, Math.PI * 0.85, Math.PI) ?? (t < CUE.walk ? still([-2.5, 0, 3.3], Math.PI * 0.85) : still(DOOR_IN, Math.PI));
  }
  if (id === 'remember') {
    const s = pulse(t, CUE.startle, 0.32);
    return { ...still(DOOR_IN, lerp(Math.PI, 0.25, E.out(seg(t, CUE.startle + 0.05, CUE.startle + 0.4)))), y: 0.06 + s * 0.14, squash: -s * 0.05 };
  }
  if (id === 'out') {
    const w = walkTo(t, CUE.hopOut, CUE.hopOut + 0.55, [[HER_DOOR, -0.42, 0.06], [HER_DOOR + 0.3, 0.5], [OUT_AT[0], OUT_AT[2]]], 2, 0.25, Math.PI / 2);
    if (w) return w;
    if (t < CUE.hopOut) return still(DOOR_IN, 0.25);
    return { ...still(OUT_AT, Math.PI / 2), lean: Math.sin(t * 9) * 0.03 * seg(t, CUE.wave, CUE.wave + 0.2) };
  }
  if (id === 'whistle') {
    /* on her way to the card reader, still waving */
    const k = E.inOut(seg(t, CUE.shout, CUE.doorsClose + 0.3));
    return { ...still([lerp(OUT_AT[0], -2.7, k), 0, lerp(OUT_AT[2], 1.75, k)], Math.PI / 2 - k * 0.4), y: hop(t, CUE.shout, CUE.doorsClose + 0.3, 3) * 0.12 };
  }
  if (id === 'hopon') {
    const w = walkTo(t, CUE.run, CUE.jump + 0.32, [[-2.7, 1.75], [0.5, 1.0], [CON_DOOR - 0.35, 0.3], [CON_DOOR - 0.35, -0.5, 0.06]], 7, Math.PI / 2 - 0.4, Math.PI * 0.75);
    if (w) return { ...w, leanX: -0.2 };
    return t < CUE.run ? still([-2.7, 0, 1.75], Math.PI / 2 - 0.4) : still([CON_DOOR - 0.35, 0.06, -0.5], Math.PI * 0.75);
  }
  if (id === 'split') {
    if (variant === 'her') return { ...still(OUT_AT, Math.PI / 2), lean: Math.sin(t * 9) * 0.03 };
    /* the note: she stands in the door and shouts, then goes in */
    const w = walkTo(t, CUE.goIn, CUE.goIn + 0.45, [[HER_DOOR, 0.05, 0.06], [HER_DOOR, -0.95, 0.06]], 2, 0.9, Math.PI);
    return w ?? (t < CUE.goIn ? still([HER_DOOR, 0.06, 0.05], 0.9) : still([HER_DOOR, 0.06, -0.95], Math.PI));
  }
  if (id === 'next') return { ...still(NEAR_READER, -Math.PI / 2 - 0.45), leanX: -pulse(t, CUE.tapOk - 0.15, 0.35) * 0.18 };
  /* send: checked in, she turns to the train that comes in */
  const k = E.inOut(seg(t, S.send.end - 1.3, S.send.end - 0.8));
  return { ...still(NEAR_READER, lerp(-Math.PI / 2 - 0.45, -Math.PI * 0.95, k)), y: hop(t, S.send.end - 0.9, S.send.end - 0.5, 1) * 0.15 };
};
const HerFig: React.FC<{ p: Pose }> = ({ p }) => <Person x={p.x} y={p.y} z={p.z} turn={p.turn} squash={p.squash} leanX={p.leanX} lean={p.lean} color={HER.color} wear={HER.wear} colors={HER.colors} />;
/* the card she waves: held up at her side, rocking */
const WavingCard: React.FC<{ tex: Tex; p: Pose; t: number; on: number }> = ({ tex, p, t, on }) => {
  if (on <= 0) return null;
  const a = Math.sin(t * Math.PI * 2 * 2.4) * 0.45 * on;
  const side = 0.42;   // to her right as she faces +X: towards the camera (+Z)
  const fx = Math.sin(p.turn), fz = Math.cos(p.turn);      // her facing
  const rx = fz, rz = -fx;                                  // her right
  return (
    <group position={[p.x + rx * side * 0.6 + fx * 0.15, 1.55 + p.y + on * 0.12, p.z + rz * -side * 0.6 + fz * 0.15]} rotation={[0, 0.35, a]}>
      <TravelCard tex={tex} p={[0, 0.06, 0]} s={3.2} />
    </group>
  );
};

/* the reader shot: her card, held up in front of the camera (placed from the camera so it is always in frame) */
const HeldCard: React.FC<{ tex: Tex; t: number }> = ({ tex, t }) => {
  const c = camAt(t); const d = new THREE.Vector3(c.l[0] - c.p[0], c.l[1] - c.p[1], c.l[2] - c.p[2]).normalize();
  const right = new THREE.Vector3().crossVectors(d, new THREE.Vector3(0, 1, 0)).normalize(); const up = new THREE.Vector3().crossVectors(right, d);
  const up0 = E.out(seg(t, CUE.cardUp, CUE.cardUp + 0.35));
  const pos = new THREE.Vector3(...c.p).addScaledVector(d, 0.42).addScaledVector(right, -0.04).addScaledVector(up, -0.052 - (1 - up0) * 0.12);
  const yaw = Math.atan2(-d.x, -d.z);
  return <TravelCard tex={tex} p={[pos.x, pos.y, pos.z]} r={[-0.12, yaw + 0.3, 0.12 + Math.sin(t * 2.3) * 0.02]} s={1.0} />;
};

/* the conductor at her door: leans out, whistles, calls */
const conductor = (t: number, id: string) => {
  const wh = pulse(t, CUE.whistle - 0.05, 0.45), sh = pulse(t, CUE.shout, 0.5);
  const lean = id === 'whistle' || id === 'split' ? -0.12 - sh * 0.1 : -0.05;
  return { y: 0.06 + wh * 0.06, squash: -wh * 0.05 + sh * 0.03, leanX: lean, turn: -Math.PI / 2 + 0.25 };
};

/* ---------------------------------------------------------------- the station shots */
const StationShots: React.FC<{ tex: Tex; t: number; id: string; variant: Variant }> = ({ tex, t, id, variant }) => {
  /* the train: both cars open at the start; car B (hers) shuts after the whistle, car A (the conductor's) shuts
     after she is in. For 'next' and 'send' it is the next train. */
  let trainX: number | null = 0, dA = 1, dB = 1;
  if (id === 'whistle') dB = 1 - E.inOut(seg(t, CUE.doorsClose - 0.35, CUE.doorsClose + 0.25));
  if (id === 'hopon') { dB = 0; dA = 1; }
  if (id === 'split') { dB = 1; dA = 1; }
  if (id === 'next') { dA = 0; dB = 0; const dt = Math.max(0, t - CUE.depart); trainX = 1.6 * dt * dt + 0.2 * dt; }
  if (id === 'send') {
    /* the next train runs in and stops with a door by her: x from -70 to 0, soft stop */
    const k = seg(t, S.send.start, S.send.end - 1.0); trainX = lerp(-30, 0, 1 - Math.pow(1 - k, 3));
    const o = E.inOut(seg(t, S.send.end - 0.9, S.send.end - 0.4)); dA = o; dB = o;
  }
  const p = her(t, id, variant);
  const conP = conductor(t, id);
  const showCon = id !== 'reader' && id !== 'next' && id !== 'send';
  const conPos: V3 = id === 'hopon' ? [lerp(CON_AT[0], CON_AT[0] + 0.55, E.inOut(seg(t, CUE.jump - 0.35, CUE.jump + 0.05))), 0.06, lerp(CON_AT[2], -0.8, E.inOut(seg(t, CUE.jump - 0.35, CUE.jump + 0.05)))] : CON_AT;
  const waveOn = id === 'out' ? E.back(seg(t, CUE.wave - 0.1, CUE.wave + 0.2)) : id === 'whistle' ? 1 - E.in(seg(t, CUE.doorsClose, CUE.doorsClose + 0.3)) * 0 : id === 'split' && variant === 'her' ? 1 : 0;
  /* the reader: idle teal; in 'next' it turns green when she checks in */
  const ok = id === 'next' ? seg(t, CUE.tapOk, CUE.tapOk + 0.08) : id === 'send' ? 1 : 0;
  const readerTurn = id === 'reader' ? Math.atan2(-4.42 - READER[0], -1.0 - READER[2]) : 0;
  return (
    <Station tex={tex}>
      {trainX !== null ? <Train x={trainX} doorsA={dA} doorsB={dB} /> : null}
      <Reader x={READER[0]} z={READER[2]} turn={readerTurn} ring={ok > 0.5 ? C.win : '#3fc6d4'} ringPower={ok > 0.5 ? 2.6 + pulse(t, CUE.tapOk, 0.4) * 3 : 1.2 + Math.sin(t * 3) * 0.2} />
      {ok > 0.5 ? <Glow tex={tex} p={[READER[0], 1.15, READER[2] + 0.15]} size={0.9} color={C.win} o={0.5} /> : null}
      {id !== 'reader' && id !== 'scan' ? <HerFig p={p} /> : null}
      <WavingCard tex={tex} p={p} t={t} on={waveOn} />
      {id === 'reader' ? <HeldCard tex={tex} t={t} /> : null}
      {id === 'next' ? <TravelCard tex={tex} p={[READER[0] + 0.02, 1.05 + (1 - E.out(seg(t, CUE.tapOk - 0.35, CUE.tapOk))) * 0.1, READER[2] + 0.2 + (1 - E.out(seg(t, CUE.tapOk - 0.35, CUE.tapOk))) * 0.18]} r={[-0.9, 0, 0]} s={1.4} /> : null}
      {showCon ? <Person x={conPos[0]} y={conP.y} z={conPos[2]} turn={id === 'hopon' && t > CUE.jump ? -Math.PI * 0.75 : conP.turn} squash={conP.squash} leanX={conP.leanX} {...CON} /> : null}
      {id === 'scan' ? (
        <>
          <Person x={CON_DOOR - 0.3} y={0.06} z={-0.45} turn={Math.PI * 0.85} color={HER.color} wear={HER.wear} colors={HER.colors} />
          <Handheld screen={tex.scan} p={HANDHELD_AT} r={[-0.1, Math.atan2(SCAN_CAM[0] - HANDHELD_AT[0], SCAN_CAM[2] - HANDHELD_AT[2]), 0.05]} s={1.5} lit={1 + pulse(t, CUE.scanBeep, 0.3) * 0.6} />
          <pointLight position={[HANDHELD_AT[0] - 0.1, HANDHELD_AT[1] + 0.1, HANDHELD_AT[2] - 0.15]} color={C.lose} intensity={0.6 + pulse(t, CUE.scanBeep, 0.35) * 2.5} distance={1.6} decay={1.5} />
        </>
      ) : null}
    </Station>
  );
};

/* ---------------------------------------------------------------- the dark sets */
const DeskShots: React.FC<{ tex: Tex; t: number; id: string }> = ({ tex, t, id }) => {
  if (id === 'open') {
    return (
      <Desk red={pulse(t, CUE.amount, 0.5) * 1.2}>
        <Phone p={[0.0, 0.006, -0.06]} r={[-Math.PI / 2, 0, 0.05]} s={1.6} screen={tex.reminder} lit={0.95 + pulse(t, CUE.amount, 0.4) * 0.25} />
        <TravelCard tex={tex} p={[0.13, 0.002, 0.02]} r={[-Math.PI / 2, 0, -0.35]} s={1.2} />
      </Desk>
    );
  }
  if (id === 'note') {
    return (
      <Desk lamp={18}>
        <Handheld screen={tex.note} p={[0.0, 0.014, -0.02]} r={[-Math.PI / 2, 0, -0.08]} s={1.4} />
        <Glow tex={tex} p={[0, 0.03, -0.02]} size={0.32} color="#7fd6e6" o={0.18} />
      </Desk>
    );
  }
  /* complaint: the letter slides in over the reminder */
  const lk = E.out(seg(t, CUE.letter - 0.25, CUE.letter + 0.15));
  return (
    <Desk>
      <Phone p={[0.17, 0.006, -0.05]} r={[-Math.PI / 2, 0, 0.18]} s={1.4} screen={tex.reminder} lit={0.7} />
      <Card map={tex.letter} w={0.27} h={0.347} thick={0.002} p={[-0.03 + (1 - lk) * -0.6, 0.012, -0.08]} r={[-Math.PI / 2, 0, 0.06 + (1 - lk) * 0.4]} emissive={0.1} />
    </Desk>
  );
};

const StageShots: React.FC<{ tex: Tex; t: number; id: string }> = ({ tex, t, id }) => {
  if (id === 'thought') {
    const sh = pulse(t, CUE.bubble, 0.5);
    return (
      <Stage tex={tex} spotAt={[0, 0, 0]}>
        <Person x={0} y={sh * 0.05} z={0} turn={0.35} leanX={-0.08 - sh * 0.08} squash={sh * 0.03} {...CON} />
        <Person x={-0.85} z={2.0} turn={Math.PI + 0.35} color={HER.color} wear={HER.wear} colors={HER.colors} />
      </Stage>
    );
  }
  if (id === 'clock') {
    const m = 37 + 7 * E.inOut(seg(t, CUE.sweep, CUE.sweep + 0.95));
    return (
      <Stage tex={tex} spotAt={[0, 0, 0.6]} warm={0.8}>
        <group position={[0, 1.4, 0]} scale={0.8}><Clock tex={tex} minutes={m} from={37} wedge={seg(t, CUE.sweep, CUE.sweep + 0.1)} /></group>
        <Glow tex={tex} p={[0, 1.4, -0.3]} size={3.2} color={C.signal} o={0.12 + pulse(t, CUE.sweep + 0.95, 0.5) * 0.2} />
      </Stage>
    );
  }
  /* the scale: her word (a speech bubble) and the note (the handheld) land, and it tips to the note on "vandt" */
  const dropL = seg(t, CUE.ord - 0.2, CUE.ord + 0.05), dropR = seg(t, CUE.notat - 0.2, CUE.notat + 0.05);
  const wob = ring(t, CUE.ord + 0.05, 0.06, 1.6, 4) - ring(t, CUE.notat + 0.05, 0.06, 1.6, 4);
  const tip = E.back(seg(t, CUE.tip, CUE.tip + 0.45));
  const tilt = wob * (1 - tip) - 0.3 * tip;
  return (
    <Stage tex={tex} spotAt={[0, 0, 0]} warm={0.9}>
      <group scale={SC}><Scale tex={tex} tilt={tilt} glowR={tip}
        left={dropL > 0 ? <group position={[0, 0.3 + (1 - E.in(dropL)) * 1.5, 0]}><Decal map={tex.bubble} w={0.62} h={0.48} p={[0, 0, 0]} /></group> : null}
        right={dropR > 0 ? <group position={[0, 0.13 + (1 - E.in(dropR)) * 1.5, 0]}><Handheld screen={tex.note} p={[0, 0, 0]} r={[0, 0, 0]} s={2.2} /></group> : null} /></group>
    </Stage>
  );
};

export const SC = 0.62;   // the scale's size on the stage
/* every kit model is loaded once at the start (hidden), so no load starts in the middle of a shot */
const Preload: React.FC = () => (
  <group position={[0, -500, 0]} visible={false}>
    <Person /><Person inspector /><RailCar kind="train" /><Platform /><Reader /><Phone />
  </group>
);
const SET: Record<string, 'desk' | 'stage' | 'station'> = { open: 'desk', note: 'desk', complaint: 'desk', thought: 'stage', clock: 'stage', scale: 'stage' };
export const Story: React.FC<{ tex: Tex; variant?: Variant }> = ({ tex, variant = 'main' }) => {
  const t = useCurrentFrame() / FPS;
  const id = shotAt(t).id; const set = SET[id] ?? 'station';
  return (
    <>
      <Cam t={t} v={variant} />
      <Preload />
      {set === 'desk' ? <DeskShots tex={tex} t={t} id={id} /> : set === 'stage' ? <StageShots tex={tex} t={t} id={id} /> : <StationShots tex={tex} t={t} id={id} variant={variant} />}
    </>
  );
};
export { tw };
