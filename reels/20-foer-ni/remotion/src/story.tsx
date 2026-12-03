/* The story: 13 shots on two sets. DAYLIGHT (the street at 08:25 with the yellow bus, and inside it) for everything
   that happened on the bus; DARK with glow (the desk) for the rule, the fine, the complaint and the verdict.
   Each shot is a camera (camAt) and what the actors do at time t.
   Times come from timeline.json (tools/timeline.py); nothing here has a number of seconds that the voice decides. */
import React from 'react';
import * as THREE from 'three';
import { useThree } from '@react-three/fiber';
import { useCurrentFrame } from 'remotion';
import { C, CUE, E, FPS, S, clamp, drift, hop, lerp, lerp3, pulse, ring, seg, shotAt } from './lib';
import { BUS, Bus, Card, Decal, Desk, Glow, Person, SEAT, Seats, Street, WALK_Y } from './parts';
import { Phone } from './kit';
import { CARD, type Tex } from './tex';

type V3 = [number, number, number];
export type CamState = { p: V3; l: V3; fov: number; roll: number };
const mix = (a: CamState, b: CamState, k: number): CamState => ({ p: lerp3(a.p, b.p, k), l: lerp3(a.l, b.l, k), fov: lerp(a.fov, b.fov, k), roll: lerp(a.roll, b.roll, k) });
const cs = (p: V3, l: V3, fov = 30, roll = 0): CamState => ({ p, l, fov, roll });

/* the stop, from the pavement: the front door in the middle, the figure below it. Used for boarding and again for the
   last two shots: same place, other ending. */
const STOP_A = cs([3.4, 1.5, 12.6], [0.2, 2.7, 0], 34), STOP_B = cs([2.9, 1.48, 11.8], [0.2, 2.62, 0], 34);
/* the hook: low on the pavement ahead of the stop, the bus comes in towards the camera and stops */
const HOOK_A = cs([9.6, 1.05, 8.6], [-1.2, 2.35, -0.6], 36), HOOK_B = cs([9.0, 1.08, 8.1], [-1.0, 2.3, -0.6], 36);
/* inside the bus (coordinates = the bus at the stop: origin = middle of the front door at the kerb, doors face +Z).
   The aisle runs along x at z = -1.27 (clear between z -1.58 and -0.97); her window seat is at SEAT (x -2.1, z -0.3).
   A portrait frame is narrow, so the inside shots use a wide lens (50-58). */
const PAID_A = cs([-2.45, 1.82, -2.25], [-2.08, 1.5, -0.35], 66), PAID_B = cs([-2.5, 1.8, -2.15], [-2.08, 1.5, -0.35], 66);   // across the aisle, above the seat backs
const SIT_A = cs([-2.5, 1.86, -2.25], [-0.7, 1.35, -1.1], 66), SIT_B = cs([-2.55, 1.84, -2.2], [-2.08, 1.48, -0.35], 66);   // the same place: a pan that follows her down the aisle to her seat
const CTRL_A = cs([-3.3, 2.05, -0.8], [0.0, 1.5, -0.5], 52), CTRL_B = cs([-3.15, 2.03, -0.8], [0.0, 1.48, -0.5], 52);   // over her shoulder, towards the front door
/* her card, held up beside her, turned to the aisle camera: the look shot pushes along the same line, down to the small print */
const CARD_AT: V3 = [SEAT.x + 0.22, 1.66, SEAT.z - 0.5];
const CARD_FACE = Math.atan2(PAID_B.p[0] - CARD_AT[0], PAID_B.p[2] - CARD_AT[2]);   // the card's face (+Z) turned towards the camera
/* in the paid shot the card is held out towards the camera, about a third of the way from her */
const PAID_CARD: V3 = [-2.3, 1.5, -1.38];
const CARD_S = 2.2;   // how much bigger than life the card is drawn (a Reel 17 habit: props must read at phone size)
const cw = CARD.w * CARD_S, ch = CARD.h * CARD_S;
const toCam: V3 = [Math.sin(CARD_FACE), 0, Math.cos(CARD_FACE)];
const at = (d: number, dy = 0): V3 => [CARD_AT[0] + toCam[0] * d, CARD_AT[1] + dy, CARD_AT[2] + toCam[2] * d];
const xdir: V3 = [Math.cos(CARD_FACE), 0, -Math.sin(CARD_FACE)];   // the card's own left-to-right
const on = (dx: number, dy: number): V3 => [CARD_AT[0] + xdir[0] * dx, CARD_AT[1] + dy, CARD_AT[2] + xdir[2] * dx];
const LOOK_A = cs(at(0.78, 0.06), on(0, 0.05), 34);
/* the small print is the band y 404..476 of 520 on the card texture */
const printY = CARD_AT[1] + ch * (0.5 - 440 / 520);
const PX = (270 / 832 - 0.5) * cw;   // the middle of the printed line, left of the card's middle
const LOOK_B = cs([on(PX, 0)[0] + toCam[0] * 0.46, printY + 0.03, on(PX, 0)[2] + toCam[2] * 0.46], on(PX, printY - CARD_AT[1] + 0.025), 34);
/* the desk */
const DESK_A = cs([0, 1.25, 0.62], [0, 0, -0.08], 30), DESK_B = cs([0, 1.16, 0.58], [0, 0, -0.07], 30);
const DESK_L = cs([0.05, 0.98, 0.5], [0.05, 0, -0.05], 30, -0.01), DESK_LB = cs([0.05, 0.9, 0.46], [0.05, 0, -0.04], 30, 0.0);

/* ---------------------------------------------------------------- camera per shot */
export const camAt = (t: number): CamState => {
  const sh = shotAt(t); const k = seg(t, sh.start, sh.end); let c: CamState;
  switch (sh.id) {
    case 'hook': {
      c = mix(HOOK_A, HOOK_B, E.out(k));
      const sk = ring(t, CUE.brake, 0.012, 4, 6); c.p[1] += sk; break;
    }
    case 'paid': {
      c = mix(PAID_A, PAID_B, E.out(k));
      const w = E.in(seg(t, CUE.rewind, sh.end));              // the rewind: the camera is pulled up and away
      c.p[1] += w * 1.2; c.p[0] += w * 0.6; c.roll -= w * 0.5; break;
    }
    case 'board': {
      c = mix(STOP_A, STOP_B, E.out(k));
      const w = 1 - E.out5(seg(t, sh.start, sh.start + 0.4));   // ...and lands here
      c.p[0] += w * 2.2; c.p[2] += w * 4; c.roll += w * 0.25; break;
    }
    case 'sit': {
      /* the camera follows her: it looks at her head as she walks down the aisle, then settles on her seat */
      c = mix(SIT_A, SIT_B, E.inOut(seg(t, sh.start, CUE.sitDown + 0.2)));
      const m = toSeat(t, S.sit.start + 0.05, CUE.sitDown); const f = 1 - E.inOut(seg(t, CUE.sitDown - 0.3, CUE.sitDown + 0.4));
      c.l = lerp3(c.l, [m.x, 1.45, m.z], f * 0.85); break;
    }
    case 'ctrl': { c = mix(CTRL_A, CTRL_B, E.out(k)); const sk = ring(t, CUE.clock, 0.006, 9, 10); c.p[1] += sk; break; }
    case 'look': {
      c = mix(LOOK_A, LOOK_B, E.inOut(seg(t, CUE.push, CUE.mark + 0.1)));
      break;
    }
    case 'rule': {
      c = mix(DESK_A, DESK_B, E.out(k));
      const sk = ring(t, CUE.land, 0.02, 11, 10); c.p[1] += sk; c.roll += sk * 0.8; break;
    }
    case 'fine': {
      c = mix(DESK_B, cs([0, 1.1, 0.56], [0, 0, -0.06], 30), E.out(k));
      const sk = ring(t, CUE.slip, 0.025, 11, 11); c.p[1] += sk; c.roll += sk * 0.8; break;
    }
    case 'klage': c = mix(cs([0.2, 1.08, 0.56], [0.12, 0, -0.06], 30), DESK_L, E.inOut(seg(t, sh.start, sh.start + 0.7))); break;
    case 'naevn': c = mix(DESK_L, DESK_LB, E.inOut(k)); break;
    case 'lost': { c = mix(DESK_LB, cs([0.05, 0.86, 0.44], [0.05, 0, -0.04], 30), E.out(k)); const sk = ring(t, CUE.stamp, 0.03, 10, 9); c.p[1] += sk; c.roll += sk; break; }
    case 'tip': c = mix(STOP_A, STOP_B, E.out(k)); break;
    default: c = mix(STOP_B, cs([3.6, 1.5, 11.6], [2.4, 2.62, 0], 34), E.inOut(k));   // 'send'
  }
  const inside = sh.id === 'paid' || sh.id === 'sit' || sh.id === 'ctrl';
  const desk = sh.id === 'rule' || sh.id === 'fine' || sh.id === 'klage' || sh.id === 'naevn' || sh.id === 'lost';
  const a = sh.id === 'look' ? 0.0008 : desk ? 0.003 : inside ? 0.005 : 0.012;   // hand-held life, scaled to the size of the set
  c.p = [c.p[0] + drift(t, 1, a), c.p[1] + drift(t, 2, a * 0.7), c.p[2] + drift(t, 3, a)];
  c.roll += drift(t, 4, 0.003);
  return c;
};
const applyCam = (cam: THREE.PerspectiveCamera, c: CamState) => {
  cam.position.set(...c.p); cam.up.set(0, 1, 0); cam.lookAt(...c.l); cam.rotateZ(c.roll);
  cam.fov = c.fov; cam.near = 0.02; cam.far = 160; cam.updateProjectionMatrix(); cam.updateMatrixWorld();
};
/* where a point in the scene lands on the 1080 x 1920 frame: lets the text sit on 3D things with no tracking step */
const pc = new THREE.PerspectiveCamera(30, 1080 / 1920, 0.02, 160);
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

/* ---------------------------------------------------------------- her
   plum figure, short hair, a heavy bag on her shoulder (the decision: she had a heavy bag that day). */
const Her: React.FC<{ x: number; z: number; y?: number; turn?: number; squash?: number; lean?: number; leanX?: number; scale?: number }> = (p) => (
  <Person {...p} color={C.you} wear={['hair_short', 'bag']} colors={{ hair: '#d9d4cc', bag: C.bag }} />
);

/* stepping onto the bus: from the pavement to the kerb, up into the doorway, then inside. go = when the first hop starts. */
const stepOn = (t: number, go: number, from: [number, number], dur = 0.75) => {
  const k = seg(t, go, go + dur); const e = E.inOut(k);
  const pts: V3[] = [[from[0], WALK_Y, from[1]], [0.05, WALK_Y, 0.85], [0, BUS.floor, -0.5], [-0.3, BUS.floor, -1.2]];
  const cut = [0, 0.45, 0.8, 1]; let n = 0; while (n < 2 && e > cut[n + 1]) n++;
  const f = (e - cut[n]) / (cut[n + 1] - cut[n]);
  const h = k > 0 && k < 1 ? hop(t, go, go + dur, 3) : 0;
  return { x: lerp(pts[n][0], pts[n + 1][0], f), y: lerp(pts[n][1], pts[n + 1][1], f) + h * 0.2, z: lerp(pts[n][2], pts[n + 1][2], f), squash: k > 0 && k < 1 ? (1 - h) * 0.07 : 0, leanX: k > 0 && k < 1 ? -0.14 : 0, k };
};
/* from the doorway down the aisle to the window seat, then turn forward and sit. Waypoints, not a straight line. */
const toSeat = (t: number, go: number, land: number) => {
  const pts: V3[] = [[-0.3, BUS.floor, -1.0], [-1.25, BUS.floor, -1.22], [-1.85, BUS.floor, -0.95], [SEAT.x, SEAT.y, SEAT.z]];
  const k = seg(t, go, land); const e = E.inOut(k);
  const cut = [0, 0.4, 0.72, 1]; let n = 0; while (n < 2 && e > cut[n + 1]) n++;
  const f = (e - cut[n]) / (cut[n + 1] - cut[n]);
  const h = k > 0 && k < 1 ? hop(t, go, land, 4) : 0;
  const turn = lerp(-Math.PI / 2 - 0.3, Math.PI / 2, E.inOut(seg(t, go + (land - go) * 0.55, land)));   // faces down the aisle, then forward
  const settle = ring(t, land, 0.09, 3, 7);
  return { x: lerp(pts[n][0], pts[n + 1][0], f), y: lerp(pts[n][1], pts[n + 1][1], f) + h * 0.16, z: lerp(pts[n][2], pts[n + 1][2], f), turn, squash: t >= land ? Math.max(0, settle) : k > 0 ? (1 - h) * 0.06 : 0, k };
};
/* she sits: a smaller figure on the seat, facing forward (+X) */
const SIT_S = 0.8;
const seated = (extra: Partial<{ y: number; squash: number; lean: number }> = {}) => ({ x: SEAT.x, z: SEAT.z, y: SEAT.y + (extra.y ?? 0), turn: Math.PI / 2, scale: SIT_S, squash: extra.squash ?? 0, lean: extra.lean ?? 0 });

/* the card in her hand (no hands on the figures: it floats where a hand would hold it, like the phone in Reel 17) */
const HeldCard: React.FC<{ tex: Tex; t: number; up: number; at?: V3; face?: number; glow?: number; big?: number }> = ({ tex, t, up, at: pos = CARD_AT, face = CARD_FACE, glow = 0, big = 1 }) => {
  if (up <= 0.01) return null;
  const s = E.back(clamp(up));
  return (
    <group position={[pos[0], pos[1] - (1 - s) * 0.25 + drift(t, 9, 0.004), pos[2]]} rotation={[drift(t, 5, 0.02), face, drift(t, 6, 0.02)]} scale={s * big}>
      <Card map={tex.card} w={cw} h={ch} thick={0.002} p={[0, 0, 0]} emissive={0.14 + glow * 0.3} />
    </group>
  );
};

/* ---------------------------------------------------------------- the street and the bus */
const busAt = (t: number, stopT: number, from: number) => -from * (1 - E.out(seg(t, stopT - 1.6, stopT)));   // drives in and stops at x = 0 at stopT
const StreetShots: React.FC<{ tex: Tex; t: number; id: string }> = ({ tex, t, id }) => {
  if (id === 'hook') {
    /* 08:25, the stop where the check happened: the bus comes in and stops. She is in her window seat. */
    const x = busAt(t, CUE.brake, 9);
    const nose = ring(t, CUE.brake, 0.012, 1.4, 3.5);
    return (
      <Street tex={tex} stopX={0}>
        <Bus tex={tex} x={x} sign={tex.sign} roll={x / 0.5} lean={nose} brake={1 - seg(t, CUE.brake, CUE.brake + 0.8)} inside={<Her {...seated()} />} />
      </Street>
    );
  }
  if (id === 'board') {
    const open = E.inOut(seg(t, CUE.doors1, CUE.doors1 + 0.26));
    const m = stepOn(t, CUE.hopOn - 0.3, [0.5, 1.6]);
    const wait = Math.sin(t * 2.2) * 0.008;
    const her = <Her x={m.x} z={m.z} y={m.y + (m.k <= 0 ? wait : 0)} turn={Math.PI + 0.1} leanX={m.leanX} squash={m.squash} />;
    return (
      <Street tex={tex} stopX={0}>
        <Bus tex={tex} x={0} sign={tex.sign} open={open} inside={m.k >= 0.8 ? her : null} />
        {m.k < 0.8 ? her : null}
      </Street>
    );
  }
  /* 'tip' and 'send': the same stop. This time a ticket first, then on board, then the bus leaves. */
  const m = stepOn(t, CUE.hopOn2 - 0.28, [0.5, 1.6]);
  const ok = t >= CUE.ticket;
  const joy = hop(t, CUE.ticket + 0.08, CUE.ticket + 0.42, 1);
  const open = id === 'send' ? 1 - E.inOut(seg(t, CUE.doors3, CUE.doors3 + 0.26)) : 1;
  const dt = Math.max(0, t - CUE.go); const x = id === 'send' ? 1.7 * dt * dt + 0.3 * dt : 0;
  const raise = E.back(seg(t, S.tip.start + 0.15, S.tip.start + 0.5)) * (1 - seg(t, CUE.hopOn2 - 0.35, CUE.hopOn2 - 0.12));
  const her = <Her x={m.x} z={m.z} y={m.y + joy * 0.16} turn={Math.PI + 0.1} leanX={m.leanX} squash={m.squash - joy * 0.04} />;
  return (
    <Street tex={tex} stopX={0}>
      <Bus tex={tex} x={x} sign={tex.sign} open={open} roll={x / 0.5} lean={id === 'send' ? -ring(t, CUE.go, 0.006, 1.6, 3) : 0} inside={m.k >= 0.8 ? her : null} />
      {m.k < 0.8 ? her : null}
      {raise > 0.02 && m.k <= 0 ? (
        <Phone p={[m.x - 0.95, WALK_Y + 0.6 + raise * 1.15 + joy * 0.1, m.z + 0.2]} r={[-0.04, 0.12, -0.04]} s={8.5 * raise} screen={ok ? tex.phone.bought : tex.phone.buy} />
      ) : null}
      {ok && id === 'tip' ? <pointLight position={[m.x - 0.4, 1.8, m.z + 0.9]} color={C.win} intensity={pulse(t, CUE.ticket, 0.6) * 5} distance={4} decay={1.5} /> : null}
    </Street>
  );
};

/* ---------------------------------------------------------------- inside the bus (parked at the stop: world = bus coordinates) */
const InsideShots: React.FC<{ tex: Tex; t: number; id: string }> = ({ tex, t, id }) => {
  let her: React.ReactNode = null; let card: React.ReactNode = null; let insp: React.ReactNode = null; let open = 0;
  if (id === 'paid') {
    her = <Her {...seated({ y: Math.sin(t * 9) * 0.003 })} />;
    card = <HeldCard tex={tex} t={t} up={seg(t, S.paid.start - 0.2, S.paid.start + 0.12)} glow={pulse(t, CUE.paidOk, 0.5)} at={PAID_CARD} big={1.5} face={Math.atan2(PAID_B.p[0] - PAID_CARD[0], PAID_B.p[2] - PAID_CARD[2])} />;
  } else if (id === 'sit') {
    const m = toSeat(t, S.sit.start + 0.05, CUE.sitDown);
    const sitK = seg(t, CUE.sitDown - 0.18, CUE.sitDown);
    her = <Her x={m.x} z={m.z} y={m.y} turn={m.turn} squash={m.squash} scale={lerp(1, SIT_S, E.inOut(sitK))} />;
    card = <HeldCard tex={tex} t={t} up={seg(t, CUE.card - 0.1, CUE.card + 0.2) * (1 - seg(t, CUE.sitDown - 0.4, CUE.sitDown - 0.1))} at={[m.x + 0.25, m.y + 1.25, m.z - 0.1]} face={0.9} glow={0.3} />;
  } else {
    /* 'ctrl': the next stop. The doors open, the inspector steps up into the bus and turns down the aisle. */
    her = <Her {...seated({ lean: ring(t, CUE.inspIn + 0.3, 0.05, 2, 4) })} />;
    open = E.inOut(seg(t, CUE.doors2, CUE.doors2 + 0.28));
    const k = seg(t, CUE.inspIn, CUE.inspIn + 0.8); const e = E.inOut(k); const h = k > 0 && k < 1 ? hop(t, CUE.inspIn, CUE.inspIn + 0.8, 3) : 0;
    const x = lerp(0.15, -0.35, e), z = lerp(1.25, -0.85, e), y = lerp(WALK_Y, BUS.floor, clamp(e * 1.8)) + h * 0.18;
    const turn = lerp(Math.PI, -Math.PI / 2 - 0.25, E.inOut(seg(t, CUE.inspIn + 0.5, CUE.inspIn + 1.1)));
    insp = <Person x={x} z={z} y={y} inspector wear={['scanner']} turn={turn} squash={k > 0 && k < 1 ? (1 - h) * 0.06 : 0} />;
  }
  return (
    <Street tex={tex} stopX={0}>
      <Bus tex={tex} x={0} sign={tex.sign} open={open} driver interior={false} inside={<><Seats />{her}{card}</>} />
      {insp}
      {/* the morning sun through the windows: a warm fill inside, so the figure is not a silhouette */}
      <pointLight position={[-1.4, 2.3, -0.4]} color="#ffe2bc" intensity={2.2} distance={4.5} decay={1.5} />
    </Street>
  );
};

/* the look shot: her card, close, with the bus around it. A marker sweeps over the small print. */
const LookShot: React.FC<{ tex: Tex; t: number }> = ({ tex, t }) => {
  const mk = E.inOut(seg(t, CUE.mark, CUE.mark + 0.45));
  const face = CARD_FACE;
  return (
    <Street tex={tex} stopX={0}>
      <Bus tex={tex} x={0} sign={tex.sign} interior={false} inside={<><Seats /><Her {...seated()} /></>} />
      <group position={CARD_AT} rotation={[0, face, 0]}>
        <Card map={tex.card} w={cw} h={ch} thick={0.002} p={[0, 0, 0]} emissive={0.16} />
        {mk > 0 ? <Decal map={tex.marker} w={cw * 0.66} h={ch * 0.13} p={[-cw / 2 + 0.005 + (cw * 0.66) / 2, printY - CARD_AT[1], 0.0015]} sx={mk} anchorLeft /> : null}
      </group>
    </Street>
  );
};

/* ---------------------------------------------------------------- the dark desk
   the card lies under the lamp; the clock (flat, overlay.tsx) hangs above it. Then the slip, the letter, the stamp. */
export const DESK_CARD: V3 = [-0.045, 0.003, 0.075];
export const DESK_SLIP: V3 = [0.085, 0.006, -0.01];
export const DESK_LETTER: V3 = [0.05, 0.01, -0.02];
const SLIP_WH = { w: 0.15, h: 0.21 };
const LETTER_WH = { w: 0.2, h: 0.267 };
const DCARD = 2.4;   // the card on the desk, drawn bigger than life
const DeskShots: React.FC<{ tex: Tex; t: number; id: string }> = ({ tex, t, id }) => {
  const landHit = pulse(t, CUE.land, 0.6);
  const sk = seg(t, CUE.slip - 0.16, CUE.slip);
  const lk = seg(t, CUE.letter, CUE.letter + 0.45);
  const st = seg(t, CUE.stamp - 0.1, CUE.stamp);
  const glowLine = id === 'rule' ? 1 - seg(t, CUE.lift + 0.3, CUE.lift + 0.9) * 0.6 : 0.3;
  const dl = 0.1 * DCARD * CARD.h * (0.5 - 440 / 520);
  return (
    <Desk tex={tex} red={landHit * 1.4 + pulse(t, CUE.slip, 0.4) * 0.8 + pulse(t, CUE.stamp, 0.6) * 1.4} lamp={14}>
      <group position={DESK_CARD} rotation={[-Math.PI / 2, 0, -0.06]}>
        <Card map={tex.card} w={CARD.w * DCARD} h={CARD.h * DCARD} thick={0.002} p={[0, 0, 0]} emissive={0.1} />
        {/* the small print still marked from the look shot, glowing: it is what the clock above is made of */}
        <Decal map={tex.marker} w={CARD.w * DCARD * 0.66} h={CARD.h * DCARD * 0.13} p={[-CARD.w * DCARD / 2 + 0.006 + (CARD.w * DCARD * 0.66) / 2, CARD.h * DCARD * (0.5 - 440 / 520), 0.0015]} o={0.5 + glowLine * 0.5} />
      </group>
      <Glow tex={tex} p={[DESK_CARD[0], 0.03, DESK_CARD[2] + dl]} size={0.32} color={C.signal} o={0.22 * glowLine} />
      {sk > 0 ? (() => { const e = E.in(sk); const wob = ring(t, CUE.slip, 0.05, 9, 14);
        return <Card map={tex.slip} w={SLIP_WH.w} h={SLIP_WH.h} thick={0.003} p={[DESK_SLIP[0] + (1 - e) * 0.3, DESK_SLIP[1] + (1 - e) * 1.0, DESK_SLIP[2] - (1 - e) * 0.2]} r={[-Math.PI / 2 + (1 - e) * 0.8, 0, 0.12 + (1 - e) * -0.7 + wob]} emissive={0.12} />; })() : null}
      {lk > 0 ? (() => { const e = E.out(lk);
        return (
          <group position={[DESK_LETTER[0] + (1 - e) * 0.5, DESK_LETTER[1], DESK_LETTER[2] + (1 - e) * 0.1]} rotation={[-Math.PI / 2, 0, -0.05 + (1 - e) * 0.3]}>
            <Card map={tex.letter} w={LETTER_WH.w} h={LETTER_WH.h} thick={0.002} p={[0, 0, 0]} emissive={0.12} />
            {/* her two points light up as she says them */}
            {[CUE.argNy, CUE.argStop].map((a, i) => { const m = E.inOut(seg(t, a, a + 0.35)); return m > 0 ? <Decal key={i} map={tex.marker} w={LETTER_WH.w * 0.72} h={LETTER_WH.h * 0.07} p={[-LETTER_WH.w / 2 + 0.008 + (LETTER_WH.w * 0.72) / 2, LETTER_WH.h * (0.5 - (i ? 438 : 372) / 800), 0.0015]} sx={m} anchorLeft /> : null; })}
            {st > 0 ? <Decal map={tex.tabt} w={0.17} h={0.047} p={[0.0, -0.05, 0.003 + (1 - E.in(st)) * 0.4]} r={[0, 0, 0.12]} sx={lerp(2.2, 1, E.in(st))} sy={lerp(2.2, 1, E.in(st))} o={clamp(st * 2)} /> : null}
          </group>
        ); })() : null}
      <pointLight position={[0, 0.5, -0.25]} color={t >= CUE.land ? '#ff5a48' : C.signal} intensity={0.5 + landHit * 2} distance={2} decay={1.5} />
    </Desk>
  );
};

const SET: Record<string, 'street' | 'inside' | 'look' | 'desk'> = { paid: 'inside', sit: 'inside', ctrl: 'inside', look: 'look', rule: 'desk', fine: 'desk', klage: 'desk', naevn: 'desk', lost: 'desk' };
export const Story: React.FC<{ tex: Tex }> = ({ tex }) => {
  const t = useCurrentFrame() / FPS;
  const id = shotAt(t).id; const set = SET[id] ?? 'street';
  return (
    <>
      <Cam t={t} />
      {set === 'desk' ? <DeskShots tex={tex} t={t} id={id} /> : set === 'inside' ? <InsideShots tex={tex} t={t} id={id} /> : set === 'look' ? <LookShot tex={tex} t={t} /> : <StreetShots tex={tex} t={t} id={id} />}
    </>
  );
};
export { DCARD };
