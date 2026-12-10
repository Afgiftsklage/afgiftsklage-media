/* The story: 16 shots on three sets (the dark desk, the street at a stop, inside the bus on the seat).
   Dark and daylight take turns: the stake, the complaint and the verdict are told on the dark desk with glow; the trip
   is daylight (the check was at 09:36 in the morning, 13 March 2026).
   Each shot is a camera (camAt) and what the actors do at time t.
   Times come from timeline.json (tools/timeline.py); nothing here has a number of seconds that the voice decides. */
import React from 'react';
import * as THREE from 'three';
import { useThree } from '@react-three/fiber';
import { useCurrentFrame } from 'remotion';
import { C, CUE, E, FPS, S, clamp, drift, hop, lerp, lerp3, pulse, ring, seg, shotAt } from './lib';
import { BUS, Bus, Card, Decal, Desk, Glow, Street, WALK_Y } from './parts';
import { Dog, DogBag, Person } from './kit';
import type { Tex } from './tex';

type V3 = [number, number, number];
export type CamState = { p: V3; l: V3; fov: number; roll: number };
const mix = (a: CamState, b: CamState, k: number): CamState => ({ p: lerp3(a.p, b.p, k), l: lerp3(a.l, b.l, k), fov: lerp(a.fov, b.fov, k), roll: lerp(a.roll, b.roll, k) });
const cs = (p: V3, l: V3, fov = 30, roll = 0): CamState => ({ p, l, fov, roll });
const add = (a: V3, b: V3): V3 => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];

/* ---------------------------------------------------------------- where things are
   Inside the bus, coordinates are the street's with x measured from the bus's front door (see parts.tsx: Bus).
   The seat is the window seat behind the middle door on the door side (kit bus seat x -1.95). You face forward (+X). */
const YOU = { x: -6.10, y: 0.89, z: -0.40, s: 0.85 };
const BAG_LAP: V3 = [-5.78, 0.93, -0.36];      // the bag on your lap
const BAG_SEAT: V3 = [-6.05, 0.94, -0.84];     // ... and after the dog is out: on the seat beside you, open
const DOG_LAP: V3 = [-5.80, 0.98, -0.38];      // the dog, sitting on your lap
const INSP_AT: V3 = [-5.12, BUS.floor, -0.56]; // the inspector, in front of you in the aisle
const MID_DOOR = -4.05;                         // the middle door (kit bus x 0.10)
const DESK_SLIP = { x: -0.005, z: 0.095, s: 1.2 }, DESK_BAG: V3 = [0.035, 0, -0.17];
export const SLIP = { w: 0.18, h: 0.252 };

/* the bus: where it is (x of the front door) and how far it has driven, for each set.
   Inside: it drives, slows for the stop at Ishøj St. in the check shot, waits while the inspector steps in, drives on. */
const SPEED = 8.0;
const insideTravel = (t: number) => {
  const a = CUE.brake, b = CUE.stopped, c = CUE.doors2c + 0.15;
  const brakeD = SPEED * (b - a) / 2;
  if (t < a) return SPEED * (t - a);                                   // negative before the brake: it was still on its way
  if (t < b) { const k = (t - a) / (b - a); return SPEED * (b - a) * (k - k * k / 2); }
  if (t < c) return brakeD;
  const dt = t - c; return brakeD + 0.9 * dt * dt + 0.2 * dt;           // pulls away again
};
const STOP_OX = 0;   // the street is scrolled so the stop is at the doors when the bus stands

/* ---------------------------------------------------------------- cameras */
const IN = {
  free: [cs([-3.6, 1.7, -1.35], [-5.95, 1.28, -0.5], 46), cs([-3.8, 1.66, -1.3], [-5.95, 1.26, -0.5], 44)],
  lap: [cs([-4.25, 1.48, -1.55], [-5.85, 1.1, -0.42], 42), cs([-4.4, 1.44, -1.48], [-5.85, 1.08, -0.42], 41)],
  check: [cs([-6.95, 1.9, -1.3], [-4.3, 1.25, -0.45], 50), cs([-6.9, 1.88, -1.27], [-4.3, 1.2, -0.48], 48)],
  uneasy: [cs([-5.45, 1.78, -2.25], [-5.88, 1.15, -0.45], 46), cs([-5.5, 1.74, -2.18], [-5.88, 1.12, -0.45], 45)],
  photo: [cs([-4.55, 2.02, -1.8], [-5.85, 1.22, -0.45], 46), cs([-4.62, 1.98, -1.74], [-5.85, 1.2, -0.45], 45)],
  slip: [cs([-5.3, 1.8, -2.2], [-5.62, 1.15, -0.5], 46), cs([-5.35, 1.76, -2.12], [-5.62, 1.12, -0.5], 45)],
} as const;
/* the photo: the inspector's view, held still (the inspector is left out of this one picture) */
const FREEZE = cs([-4.0, 1.78, -0.66], [-5.95, 1.02, -0.6], 44);
const ST_A = cs([2.5, 1.35, 5.4], [0.1, 1.15, 0.3], 40), ST_B = cs([2.3, 1.32, 5.0], [0.1, 1.12, 0.3], 40);
const DK = {
  hook: [cs([0.0, 1.16, 0.42], [0.01, 0, -0.06], 30, 0.01), cs([0.0, 1.1, 0.4], [0.01, 0, -0.06], 30, 0)],
  bag: [cs([0.02, 0.86, 0.34], [0.03, 0.04, -0.13], 30, 0), cs([0.03, 0.74, 0.28], [0.035, 0.06, -0.15], 30, -0.01)],
  complain: [cs([0.0, 1.24, 0.48], [0.0, 0, -0.06], 30, 0), cs([0.0, 1.17, 0.45], [0.0, 0, -0.06], 30, 0)],
  rule: [cs([0.0, 1.25, 0.55], [0.0, 0, -0.04], 30, 0), cs([0.0, 1.18, 0.5], [0.0, 0, -0.04], 30, 0)],
  lost: [cs([-0.06, 0.78, 0.36], [-0.07, 0, 0.0], 30, 0), cs([-0.06, 0.72, 0.33], [-0.07, 0, 0.0], 30, 0)],
} as const;

/* which bus position each inside shot uses (the camera rides along) */
const INSIDE = new Set(['free', 'lap', 'check', 'uneasy', 'photo', 'freeze', 'slip']);
const DESK = new Set(['hook', 'bagshot', 'complain', 'rule', 'route', 'lost']);
/* the picture holds still from the flash until the slip starts printing */
const freezeT = (t: number) => (t >= CUE.flash && t < S.slip.start ? CUE.flash : t);

/* a fixed camera for looking around the set while building (stills.mjs CAM=px,py,pz,lx,ly,lz,fov) */
export const debugCam: { c: CamState | null } = { c: null };
export const camAt = (t0: number): CamState => {
  if (debugCam.c) return { ...debugCam.c, p: [...debugCam.c.p] as V3, l: [...debugCam.c.l] as V3 };
  const sh = shotAt(t0); const k = seg(t0, sh.start, sh.end); let c: CamState;
  const t = freezeT(t0);
  switch (sh.id) {
    case 'hook': {
      c = mix(DK.hook[0], DK.hook[1], E.out(k));
      const sk = ring(t, 0, 0.01, 11, 10); c.p[1] += sk; break;
    }
    case 'bagshot': {
      c = mix(DK.bag[0], DK.bag[1], E.out(k));
      const w = E.in(seg(t, CUE.rewind, sh.end));           // the rewind: pulled up and away, into daylight
      c.p[1] += w * 0.9; c.p[2] += w * 0.3; c.roll -= w * 0.5; break;
    }
    case 'board': {
      c = mix(ST_A, ST_B, E.out(k));
      const w = 1 - E.out5(seg(t, sh.start, sh.start + 0.4));  // ... and lands here
      c.p[0] += w * 1.4; c.p[2] += w * 2.6; c.roll += w * 0.25; break;
    }
    case 'free': case 'lap': case 'check': case 'uneasy': case 'slip': {
      const [a, b] = IN[sh.id]; c = mix(a, b, E.out(k));
      if (sh.id === 'slip') { const sk = ring(t, CUE.slipLand, 0.006, 11, 12) + ring(t, CUE.amount, 0.008, 11, 11); c.p[1] += sk; c.roll += sk; }
      if (sh.id === 'uneasy') { const sk = ring(t, CUE.land, 0.005, 10, 12); c.p[1] += sk; }
      break;
    }
    case 'photo': {
      if (t0 >= CUE.flash) { c = { ...FREEZE, p: [...FREEZE.p] as V3, l: [...FREEZE.l] as V3 }; break; }   // the flash hides the cut to the inspector's view
      const [a, b] = IN.photo; c = mix(a, b, E.out(seg(t, S.photo.start, S.photo.end)));
      const sk = ring(t0, CUE.flash, 0.01, 12, 14); c.p[1] += sk; break;
    }
    case 'freeze': c = { ...FREEZE, p: [...FREEZE.p] as V3, l: [...FREEZE.l] as V3 }; break;
    case 'complain': c = mix(DK.complain[0], DK.complain[1], E.out(k)); break;
    case 'rule': case 'route': {
      const kk = seg(t, S.rule.start, S.route.end); c = mix(DK.rule[0], DK.rule[1], E.out(kk)); break;
    }
    case 'lost': { c = mix(DK.lost[0], DK.lost[1], E.out(k)); const sk = ring(t, CUE.stand, 0.02, 10, 9); c.p[1] += sk; c.roll += sk * 0.6; break; }
    case 'tip': c = mix(ST_A, ST_B, E.out(k)); break;
    default: c = mix(ST_B, cs([2.6, 1.4, 5.2], [-0.6, 1.1, 1.2], 40), E.inOut(k));    // 'send': the bus pulls away, the camera turns to you
  }
  /* inside, the camera rides with the bus */
  if (INSIDE.has(sh.id)) { const bx = 0; c = { ...c, p: add(c.p, [bx, 0, 0]), l: add(c.l, [bx, 0, 0]) }; }
  const a = DESK.has(sh.id) ? 0.0025 : INSIDE.has(sh.id) ? 0.004 : 0.01;   // hand-held life, scaled to the set
  const frozen = sh.id === 'freeze' || (sh.id === 'photo' && t0 >= CUE.flash);
  const td = frozen ? CUE.flash : t0;
  c.p = [c.p[0] + drift(td, 1, a), c.p[1] + drift(td, 2, a * 0.7), c.p[2] + drift(td, 3, a)];
  c.roll += drift(td, 4, 0.003);
  /* the bus rocks a little while it drives: the camera inside rocks with it */
  if (INSIDE.has(sh.id) && !frozen) { const moving = t0 < CUE.stopped || t0 > CUE.doors2c ? 1 : 0; c.p[1] += Math.sin(t0 * 7.3) * 0.004 * moving; c.roll += Math.sin(t0 * 3.1) * 0.003 * moving; }
  return c;
};
const applyCam = (cam: THREE.PerspectiveCamera, c: CamState) => {
  cam.position.set(...c.p); cam.up.set(0, 1, 0); cam.lookAt(...c.l); cam.rotateZ(c.roll);
  cam.fov = c.fov; cam.near = 0.03; cam.far = 160; cam.updateProjectionMatrix(); cam.updateMatrixWorld();
};
/* where a point in the scene lands on the 1080 x 1920 frame: lets the text sit on 3D things with no tracking step */
const pc = new THREE.PerspectiveCamera(30, 1080 / 1920, 0.03, 160);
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

/* ---------------------------------------------------------------- the dog's head: alive
   It looks around in small turns (never still for long), pricks up when something happens. */
const dogHead = (t: number, alert = 0): V3 => [
  -0.08 + Math.sin(t * 1.7) * 0.06 - alert * 0.12,
  Math.sin(t * 0.9 + 1) * 0.45 + Math.sin(t * 2.3) * 0.12,
  Math.sin(t * 1.3 + 2) * 0.12,
];

/* ---------------------------------------------------------------- stepping on and off the bus
   from the pavement to the kerb, up into the doorway, then inside (or the same path backwards). */
const stepPath = (k: number, from: [number, number]) => {
  const pts: V3[] = [[from[0], WALK_Y, from[1]], [0.05, WALK_Y, 0.85], [0, BUS.floor, -0.5], [-0.3, BUS.floor, -1.2]];
  const cut = [0, 0.45, 0.8, 1]; let n = 0; while (n < 2 && k > cut[n + 1]) n++;
  const f = (k - cut[n]) / (cut[n + 1] - cut[n]);
  return lerp3(pts[n], pts[n + 1], f);
};
/* the bag, carried at your side (the figures have no arms: it rides beside the body), the dog's head out of the hole */
const Carried: React.FC<{ p: V3; turn: number; t: number; swing?: number; side?: number }> = ({ p, turn, t, swing = 0, side = 1 }) => (
  <group position={p} rotation={[0, turn, 0]}>
    <group position={[0.42 * side, 0.46 + Math.abs(swing) * 0.02, 0.0]} rotation={[swing * 0.08, Math.PI / 2, swing * 0.05]}>
      <DogBag shadow={false}><Dog p={[0, 0.06, 0.01]} s={0.9} hideTail shadow={false} head={dogHead(t)} /></DogBag>
    </group>
  </group>
);

/* ---------------------------------------------------------------- the street shots */
const StreetShots: React.FC<{ tex: Tex; t: number; id: string }> = ({ tex, t, id }) => {
  if (id === 'board') {
    const go = CUE.hopOn - 0.3, dur = 0.8; const k = seg(t, go, go + dur); const e = E.inOut(k);
    const p = stepPath(e, [0.5, 1.6]); const h = k > 0 && k < 1 ? hop(t, go, go + dur, 3) : 0;
    const open = 1 - E.inOut(seg(t, CUE.doors1, CUE.doors1 + 0.26));
    const wait = Math.sin(t * 2.2) * 0.008;
    const you = { ...p, y: p[1] + h * 0.18 + (k <= 0 ? wait : 0) };
    const fig = (
      <group>
        <Person x={you[0]} y={you[1]} z={you[2]} color={C.you} wear={['scarf']} colors={{ scarf: '#f1c75a' }} turn={Math.PI} leanX={k > 0 && k < 1 ? 0.12 : 0} squash={k > 0 && k < 1 ? (1 - h) * 0.07 : 0} shadow={you[1] < 0.2} />
        <Carried p={[you[0], you[1], you[2]]} turn={Math.PI} t={t} swing={Math.sin(t * 9) * h} side={-1} />
      </group>
    );
    return (
      <Street tex={tex} stopX={0}>
        <Bus tex={tex} x={0} driver sign={tex.sign} open={open} inside={e >= 0.8 ? fig : null} />
        {e < 0.8 ? fig : null}
      </Street>
    );
  }
  /* 'tip' and 'send': another stop. The doors open, you step OFF with the dog still in its bag, the bus leaves. */
  const open = id === 'tip' ? E.inOut(seg(t, CUE.doors3, CUE.doors3 + 0.26)) : 1 - E.inOut(seg(t, CUE.doors3c, CUE.doors3c + 0.26));
  const go = CUE.hopOff - 0.35, dur = 0.8; const k = seg(t, go, go + dur); const e = E.inOut(k);
  const out = stepPath(1 - e, [0.6, 1.7]);
  const h = k > 0 && k < 1 ? hop(t, go, go + dur, 3) : 0;
  /* then you walk off along the pavement, and turn to look back once */
  const wk = seg(t, CUE.go3 + 0.2, S.send.end); const walk = id === 'send' ? E.inOut(wk) : 0;
  const wx = lerp(out[0], -2.2, walk), wz = lerp(out[2], 2.4, walk);
  const wh = id === 'send' && wk > 0 && wk < 1 ? hop(t, CUE.go3 + 0.2, S.send.end, 6) : 0;
  const you: V3 = [wx, out[1] + h * 0.18 + wh * 0.12, wz];
  const turn = id === 'send' && walk > 0 ? lerp(0, -1.9, E.out(seg(t, CUE.go3 + 0.2, CUE.go3 + 0.6))) : 0;
  const dt = Math.max(0, t - CUE.go3); const bx = id === 'send' ? 1.6 * dt * dt + 0.3 * dt : 0;
  const fig = (
    <group>
      <Person x={you[0]} y={you[1]} z={you[2]} color={C.you} wear={['scarf']} colors={{ scarf: '#f1c75a' }} turn={turn} leanX={k > 0 && k < 1 ? 0.12 : 0} squash={(k > 0 && k < 1 ? (1 - h) * 0.07 : 0) + (wh > 0 ? (1 - wh) * 0.05 : 0)} shadow={you[1] < 0.2} />
      <Carried p={you} turn={turn} t={t} swing={Math.sin(t * 9) * (h + wh)} />
    </group>
  );
  const onBus = e < 0.2 && id === 'tip';
  return (
    <Street tex={tex} stopX={0}>
      <Bus tex={tex} x={bx} driver sign={tex.sign} open={open} roll={bx / 0.5} lean={id === 'send' ? -ring(t, CUE.go3, 0.006, 1.6, 3) : 0} inside={onBus ? fig : null} />
      {onBus ? null : fig}
    </Street>
  );
};

/* ---------------------------------------------------------------- inside the bus, on the seat */
const InsideShots: React.FC<{ tex: Tex; t0: number; id: string }> = ({ tex, t0, id }) => {
  const t = freezeT(t0);
  const travel = insideTravel(t);
  const ox = STOP_OX + travel - insideTravel(CUE.stopped);   // the stop is at the doors when the bus stands
  const moving = t < CUE.stopped || t > CUE.doors2c;
  const bob = moving ? Math.sin(t * 9) * 0.004 : 0;
  /* the middle door: opens at the stop, closes again after the inspector */
  const door = E.inOut(seg(t, CUE.doors2, CUE.doors2 + 0.26)) * (1 - E.inOut(seg(t, CUE.doors2c, CUE.doors2c + 0.26)));
  /* the inspector: waiting on the pavement at the middle door, steps in, walks to you, raises the scanner */
  const ik = seg(t, CUE.inspIn, CUE.inspIn + 0.75); const ie = E.inOut(ik);
  const ipts: V3[] = [[MID_DOOR, WALK_Y, 1.4], [MID_DOOR, WALK_Y, 0.75], [MID_DOOR - 0.05, BUS.floor, -0.3], INSP_AT];
  const icut = [0, 0.3, 0.6, 1]; let n = 0; while (n < 2 && ie > icut[n + 1]) n++;
  const ip = lerp3(ipts[n], ipts[n + 1], (ie - icut[n]) / (icut[n + 1] - icut[n]));
  const ih = ik > 0 && ik < 1 ? hop(t, CUE.inspIn, CUE.inspIn + 0.75, 3) : 0;
  const iturn = lerp(Math.PI, -Math.PI / 2, E.inOut(seg(t, CUE.inspIn + 0.35, CUE.inspIn + 0.85)));
  const inBus = ie > 0.45;
  /* the dog: in the bag on your lap; it gets restless; on "op" the flap opens, it comes up and sits on your lap */
  const wrig = t >= CUE.wriggle && t < CUE.flap ? Math.sin((t - CUE.wriggle) * 38) * 0.035 * Math.exp(-(t - CUE.wriggle) * 1.2) : 0;
  const flap = E.out(seg(t, CUE.flap, CUE.flap + 0.3));
  const lk = seg(t, CUE.lift, CUE.land); const le = E.inOut(lk);
  const out = t >= CUE.lift;
  const bagMove = E.inOut(seg(t, CUE.lift + 0.05, CUE.land - 0.02));   // the bag goes onto the seat beside you while the dog is in the air
  const bagP = lerp3(BAG_LAP, BAG_SEAT, bagMove);
  const inBagDog: V3 = add(BAG_LAP, [0, 0.06 * 1, 0]);
  const dogP: V3 = [lerp(inBagDog[0], DOG_LAP[0], le), lerp(inBagDog[1], DOG_LAP[1], le) + Math.sin(lk * Math.PI) * 0.28, lerp(inBagDog[2], DOG_LAP[2], le)];
  const landSq = t >= CUE.land ? ring(t, CUE.land, 0.12, 5, 9) : 0;
  const alert = clamp(seg(t, CUE.inspIn, CUE.inspIn + 0.3)) - seg(t, CUE.land + 0.5, CUE.land + 1.2) * 0.5;
  const head = id === 'freeze' ? [0.05, -0.55, 0.1] as V3 : dogHead(t, alert);
  /* you: a small lean towards the dog when you lift it, a startle at the flash */
  const youLean = pulse(t, CUE.lift - 0.1, 0.5) * 0.08 + (t0 >= CUE.flash && id === 'photo' ? ring(t0, CUE.flash, 0.04, 6, 8) : 0);
  /* the scanner: comes up to eye height and points at you; click */
  const up = E.out(seg(t, CUE.raise, CUE.raise + 0.5));
  const scanP: V3 = add(INSP_AT, [lerp(-0.18, -0.30, up), lerp(0.85, 1.38, up), lerp(-0.2, 0.02, up)]);
  const printK = seg(t, CUE.print, CUE.slipLand); const slipIn = t >= CUE.print;
  const slipP: V3 = printK < 0.45 ? lerp3(add(scanP, [-0.02, 0.0, 0]), add(scanP, [-0.06, -0.06, 0]), printK / 0.45) : lerp3(add(scanP, [-0.06, -0.06, 0]), [-5.78, 0.905, -0.6], E.in((printK - 0.45) / 0.55));
  const flashI = id === 'photo' && t0 >= CUE.flash ? Math.exp(-(t0 - CUE.flash) * 9) : 0;
  const atStop = !moving;
  const pov = id === 'freeze' || (id === 'photo' && t0 >= CUE.flash);   // the photo: seen from the inspector, so the inspector is not in it
  return (
    <Street tex={tex} ox={ox} stopX={atStop || Math.abs(ox) < 40 ? 0 : null}>
      <group position={[0, bob, 0]}>
        <Bus tex={tex} x={0} driver sign={tex.sign} open={door} roll={travel / 0.5} brake={t > CUE.brake && t < CUE.stopped ? 1 : 0} inside={
          <>
            <Person x={YOU.x} y={YOU.y} z={YOU.z} scale={YOU.s} color={C.you} wear={['scarf']} colors={{ scarf: '#f1c75a' }} turn={Math.PI / 2} leanX={youLean} shadow={false} />
            {/* the bag: on your lap, then put down beside you, open */}
            <DogBag p={out ? bagP : add(BAG_LAP, [0, Math.abs(wrig) * 0.3, 0])} turn={Math.PI / 2 + wrig} flap={flap} shadow={false}>
              {!out ? <Dog p={[0, 0.06, 0.01]} s={0.9} hideTail shadow={false} head={head} /> : null}
            </DogBag>
            {out ? <Dog p={dogP} turn={Math.PI / 2 + Math.sin(lk * Math.PI) * 0.3} head={head} wag={Math.sin(t * 14) * 0.5 * (t > CUE.land ? 1 : 0)} squash={landSq} shadow={false} /> : null}
            {/* the inspector */}
            {inBus && !pov ? <Person x={ip[0]} y={ip[1] + ih * 0.18} z={ip[2]} inspector turn={iturn} squash={ik > 0 && ik < 1 ? (1 - ih) * 0.06 : 0} shadow={false} /> : null}
            {ie > 0.4 && t >= CUE.raise - 0.4 && !pov ? (
              <group position={scanP} rotation={[0, -Math.PI / 2 + 0.25 * up, -0.1 + 0.1 * up]}>
                <mesh castShadow><boxGeometry args={[0.04, 0.17, 0.09]} /><meshStandardMaterial color="#15191d" roughness={0.4} /></mesh>
                <mesh position={[0.021, 0.02, 0]} rotation={[0, Math.PI / 2, 0]}><planeGeometry args={[0.07, 0.1]} /><meshBasicMaterial map={tex.scanner} toneMapped={false} /></mesh>
                {flashI > 0 ? <pointLight position={[-0.1, 0, 0]} color="#ffffff" intensity={flashI * 25} distance={4} decay={1.6} /> : null}
              </group>
            ) : null}
            {slipIn && id === 'slip' ? <Card map={tex.slip} w={SLIP.w * 0.75} h={SLIP.h * 0.75} thick={0.002} p={slipP} r={[-Math.PI / 2 + (1 - printK) * 1.2, 0, Math.PI / 2 + 0.2]} emissive={0.1} /> : null}
          </>
        } />
      </group>
      {!inBus ? <Person x={ip[0]} y={ip[1]} z={ip[2]} inspector turn={Math.PI} /> : null}
    </Street>
  );
};

/* ---------------------------------------------------------------- the dark desk: slip, bag, letter, photo, stamp */
const DeskShots: React.FC<{ tex: Tex; t: number; id: string }> = ({ tex, t, id }) => {
  const hook = id === 'hook' || id === 'bagshot';
  const bagLight = hook ? E.out(seg(t, CUE.hound - 0.1, CUE.hound + 0.4)) : 0.3;
  const holeLight = id === 'bagshot' ? E.out(seg(t, CUE.bagLit - 0.1, CUE.bagLit + 0.3)) : 0;
  const lk = seg(t, CUE.letter - 0.1, CUE.letter + 0.3); const le = E.out(lk);
  const showLetter = !hook;
  const st = seg(t, CUE.stand - 0.1, CUE.stand);
  const slipX = hook ? DESK_SLIP.x : -0.12, slipZ = hook ? DESK_SLIP.z : 0.075;
  return (
    <Desk tex={tex} red={pulse(t, CUE.stand, 0.6) * 1.4} lamp={hook ? 14 : 12}>
      <Card map={tex.slip} w={SLIP.w * DESK_SLIP.s} h={SLIP.h * DESK_SLIP.s} thick={0.003} p={[slipX, 0.004, slipZ]} r={[-Math.PI / 2, 0, -0.05]} emissive={0.07} />
      {hook ? (
        <>
          <DogBag p={DESK_BAG} s={0.5} turn={-0.3} flap={0} />
          <pointLight position={[DESK_BAG[0] + 0.12, 0.35, DESK_BAG[2] + 0.2]} color="#ffd9a8" intensity={bagLight * 0.9 + holeLight * 0.6} distance={1.1} decay={1.6} />
          <Glow tex={tex} p={[DESK_BAG[0], 0.2, DESK_BAG[2]]} size={0.5} color="#ffcf8a" o={0.12 * bagLight + 0.12 * holeLight} />
        </>
      ) : null}
      {showLetter ? (
        <>
          <Card map={tex.letter} w={SLIP.w * 1.2} h={SLIP.h * 1.2} thick={0.003} p={[0.13 + (1 - le) * 0.5, 0.006, 0.04]} r={[-Math.PI / 2, 0, 0.06 + (1 - le) * 0.4]} emissive={0.08} />
          <Card map={tex.photo} w={0.19} h={0.152} thick={0.002} p={[0.02 + (1 - le) * 0.6, 0.012, -0.17]} r={[-Math.PI / 2, 0, -0.1 + (1 - le) * 0.3]} emissive={0.1} />
        </>
      ) : null}
      {st > 0 ? <Decal map={tex.staar} w={0.24} h={0.067} p={[slipX, 0.03 + (1 - E.in(st)) * 0.3, slipZ + 0.06]} r={[-Math.PI / 2, 0, 0.12]} sx={lerp(2.2, 1, E.in(st))} sy={lerp(2.2, 1, E.in(st))} o={clamp(st * 2)} /> : null}
    </Desk>
  );
};

export const Story: React.FC<{ tex: Tex }> = ({ tex }) => {
  const t = useCurrentFrame() / FPS;
  const id = shotAt(t).id;
  return (
    <>
      <Cam t={t} />
      {DESK.has(id) ? <DeskShots tex={tex} t={t} id={id} /> : INSIDE.has(id) ? <InsideShots tex={tex} t0={t} id={id} /> : <StreetShots tex={tex} t={t} id={id} />}
    </>
  );
};
export { DOG_LAP, BAG_SEAT, BAG_LAP, YOU, DESK_SLIP, DESK_BAG };
