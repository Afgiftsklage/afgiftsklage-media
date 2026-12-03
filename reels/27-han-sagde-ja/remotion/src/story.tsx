/* The story: 14 shots on five sets (the platform at the airport, the dark desk, the arrival hall, the phone,
   inside the metro car). Dark and daylight take turns: the stake, the board and the verdict are dark with glow,
   the platform and the train are an overcast November afternoon (the case is about 15:10).
   Each shot is a camera (camAt) and what the actors do at time t.
   Times come from timeline.json (tools/timeline.py); nothing here has a number of seconds that the voice decides. */
import React from 'react';
import * as THREE from 'three';
import { useThree } from '@react-three/fiber';
import { useCurrentFrame } from 'remotion';
import { C, CUE, E, FPS, S, clamp, drift, hop, lerp, lerp3, pulse, ring, seg, shotAt } from './lib';
import { Box, Card, CarInside, Decal, Desk, FINED, Fig, GROUP, Glow, Hall, PhoneSet, PlatformSet, Steward, Suitcase, TRAIN_X } from './parts';
import { Person, Phone as KitPhone } from './kit';
import type { Tex } from './tex';

type V3 = [number, number, number];
export type CamState = { p: V3; l: V3; fov: number; roll: number };
const mix = (a: CamState, b: CamState, k: number): CamState => ({ p: lerp3(a.p, b.p, k), l: lerp3(a.l, b.l, k), fov: lerp(a.fov, b.fov, k), roll: lerp(a.roll, b.roll, k) });
const cs = (p: V3, l: V3, fov = 30, roll = 0): CamState => ({ p, l, fov, roll });

/* ---------------------------------------------------------------- where everybody stands on the platform */
export const ST: V3 = [0.8, 0, 1.0];                       // the man in uniform, by the open door (x = 0)
export const POS: Record<string, [number, number]> = { you: [-0.5, 1.3], p2: [-1.35, 2.05], p3: [-1.75, 0.95], p4: [-2.35, 1.85] };
const faceSt = (x: number, z: number) => Math.atan2(ST[0] - x, ST[2] - z);   // turn that faces him
/* inside the car (the car's own space; floor at y = 0.06, doors on +Z at x = +-3.25) */
const FLOOR = 0.06;
export const IN: Record<string, [number, number]> = { you: [2.45, 0.42], p2: [2.0, -0.55], p3: [1.25, 0.45], p4: [1.05, -0.45], st: [3.8, 0.3] };
export const PHONE_IN: V3 = [3.08, 1.12, 0.36];
/* the desk: phone and slip (the stake), letter and two slips (the complaint), five members (the vote) */
export const VOTE_X = [-0.17, -0.085, 0, 0.085, 0.17]; export const VOTE_ZS = [-0.24, -0.33, -0.24, -0.33, -0.24]; export const VOTE_Z = -0.28;
export const UPHOLD = [0, 2, 4];   // which of the five pieces are the majority (3); the other two would drop the fines

/* ---------------------------------------------------------------- camera per shot */
const HOOK_A = cs([-3.2, 1.95, 3.45], [0.2, 1.05, 1.1], 30), HOOK_B = cs([-2.95, 1.92, 3.3], [0.22, 1.07, 1.1], 30);
const ASK_A = cs([4.2, 1.95, 1.95], [-1.0, 0.95, 1.5], 32), ASK_B = cs([3.95, 1.93, 1.95], [-1.0, 0.97, 1.5], 32);
const DESK_A = cs([0, 1.25, 0.32], [0, 0, -0.08], 30, 0.01), DESK_B = cs([0, 1.16, 0.3], [0, 0, -0.08], 30, 0);
export const camAt = (t: number): CamState => {
  const sh = shotAt(t); const k = seg(t, sh.start, sh.end); let c: CamState;
  switch (sh.id) {
    case 'hook': c = mix(HOOK_A, HOOK_B, E.out(k)); break;
    case 'hookB': c = mix(cs([-1.55, 1.75, 2.35], [0.8, 1.22, 0.95], 30), cs([-1.4, 1.73, 2.28], [0.8, 1.24, 0.95], 30), E.out(k)); break;
    case 'fine': {
      c = mix(DESK_A, DESK_B, E.out(k));
      const sk = ring(t, CUE.slam, 0.014, 11, 11); c.p[1] += sk; c.roll += sk * 1.4;
      const w = E.in(seg(t, CUE.rewind, sh.end)); c.p[1] += w * 1.4; c.p[2] += w * 0.4; c.roll -= w * 0.5; break;   // the rewind: pulled up and away
    }
    case 'hall': {
      c = mix(cs([0.15, 2.0, 6.8], [0, 2.55, -3.3], 34), cs([0.12, 2.0, 6.3], [0, 2.57, -3.3], 34), E.out(k));
      const w = 1 - E.out5(seg(t, sh.start, sh.start + 0.4)); c.p[0] += w * 1.6; c.p[2] += w * 3; c.roll += w * 0.25;   // ...and lands here
      c.p[1] += ring(t, CUE.aflyst, 0.01, 10, 10); break;
    }
    case 'ticket': {
      const zk = E.inOut(seg(t, CUE.kun - 0.35, CUE.kun + 0.25));
      c = mix(mix(cs([0, 0.05, 1.62], [0, 0.03, 0], 30), cs([0, 0.05, 1.48], [0, 0.03, 0], 30), E.out(k)), cs([0, 0.05, 1.4], [0, 0.04, 0], 30), zk); break;
    }
    case 'ask': c = mix(ASK_A, ASK_B, E.out(k)); break;
    case 'yes': c = mix(cs([2.9, 2.0, 5.9], [-0.7, 0.95, 0.9], 34), cs([2.7, 1.98, 5.6], [-0.6, 0.95, 0.7], 34), E.inOut(k)); break;
    case 'check': c = mix(cs([5.7, 2.12, -0.9], [2.6, 1.1, 0.4], 44), cs([5.55, 2.1, -0.88], [2.6, 1.12, 0.4], 44), E.out(k)); break;
    case 'red': {
      c = mix(cs([4.15, 1.34, 0.98], [3.08, 1.12, 0.36], 30), cs([3.95, 1.3, 0.9], [3.08, 1.12, 0.36], 30), E.out(k));
      const sk = ring(t, CUE.red, 0.01, 10, 10); c.p[1] += sk; c.roll += sk; break;
    }
    case 'two': c = mix(cs([6.2, 2.0, -0.95], [1.9, 1.0, 0.1], 40), cs([6.0, 1.98, -0.92], [1.95, 1.0, 0.1], 40), E.out(k)); break;
    case 'klage': c = mix(DESK_B, cs([0, 1.06, 0.3], [0, 0, -0.06], 30), E.out(k)); break;
    case 'vote': {
      c = mix(cs([0, 0.74, 1.38], [0, 0.11, -0.2], 30), cs([0, 0.71, 1.3], [0, 0.11, -0.2], 30), E.out(k));
      const sk = ring(t, CUE.stand, 0.02, 10, 9); c.p[1] += sk; c.roll += sk * 0.6; break;
    }
    case 'tip': c = mix(cs([2.3, 1.78, 4.7], [0.05, 1.05, 1.15], 34), cs([2.2, 1.76, 4.5], [0.05, 1.07, 1.15], 34), E.out(k)); break;
    default: c = mix(cs([2.2, 1.76, 4.5], [0.05, 1.07, 1.15], 34), cs([4.6, 3.4, 8.2], [-0.6, 1.3, 0.6], 36), E.inOut(k));   // 'send': up and away
  }
  const a = sh.id === 'ticket' || sh.id === 'red' ? 0.0015 : sh.id === 'fine' || sh.id === 'klage' || sh.id === 'vote' ? 0.003 : 0.01;   // hand-held life, scaled to the set
  c.p = [c.p[0] + drift(t, 1, a), c.p[1] + drift(t, 2, a * 0.7), c.p[2] + drift(t, 3, a)];
  c.roll += drift(t, 4, 0.003);
  return c;
};
const applyCam = (cam: THREE.PerspectiveCamera, c: CamState) => {
  cam.position.set(...c.p); cam.up.set(0, 1, 0); cam.lookAt(...c.l); cam.rotateZ(c.roll);
  cam.fov = c.fov; cam.near = 0.03; cam.far = 220; cam.updateProjectionMatrix(); cam.updateMatrixWorld();
};
/* where a point in the scene lands on the 1080 x 1920 frame: lets the text sit on 3D things with no tracking step */
const pc = new THREE.PerspectiveCamera(30, 1080 / 1920, 0.03, 220);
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

/* ---------------------------------------------------------------- the platform shots */
/* stepping on: from where you stand to the door (x = 0, z = 0.25), over the gap, into the car (z = -1.1) */
const stepOn = (t: number, go: number, from: [number, number], dur = 0.62) => {
  const k = seg(t, go, go + dur); const e = E.inOut(k);
  const pts: V3[] = [[from[0], 0, from[1]], [0.05, 0, 0.3], [0, 0.06, -1.1]]; const cut = [0, 0.7, 1];
  const n = e > cut[1] ? 1 : 0; const f = (e - cut[n]) / (cut[n + 1] - cut[n]);
  const h = k > 0 && k < 1 ? hop(t, go, go + dur, 3) : 0;
  return { x: lerp(pts[n][0], pts[n + 1][0], f), y: lerp(pts[n][1], pts[n + 1][1], f) + h * 0.16, z: lerp(pts[n][2], pts[n + 1][2], f), squash: k > 0 && k < 1 ? (1 - h) * 0.07 : 0, k, turn: Math.atan2(0 - from[0], 0.3 - from[1]) };
};
const PlatformShots: React.FC<{ tex: Tex; t: number; id: string }> = ({ tex, t, id }) => {
  const nod = id === 'hookB' ? pulse(t, CUE.ja0 - 0.05, 0.35) : id === 'yes' ? pulse(t, CUE.ja1 - 0.05, 0.35) : 0;    // he nods: a small dip forward
  const ask = id === 'hook' ? pulse(t, 0.25, 0.4) * 0.6 + pulse(t, 2.0, 0.35) * 0.4 : id === 'ask' ? pulse(t, CUE.askQ - 0.1, 0.4) : 0;   // you lean in to ask
  const boarding = id === 'yes';
  const order = ['you', 'p2', 'p3', 'p4'];
  /* the train: at the platform, doors open; in 'send' the doors close and it pulls out to the left */
  const doors = id === 'send' ? 1 - E.inOut(seg(t, CUE.doors, CUE.doors + 0.4)) : 1;
  const dt = id === 'send' ? Math.max(0, t - CUE.go) : 0; const trainX = TRAIN_X - (1.1 * dt * dt + 0.2 * dt);
  const raise = id === 'tip' || id === 'send' ? E.back(seg(t, (id === 'tip' ? CUE.show : S.send.start - 1) - 0.05, (id === 'tip' ? CUE.show : S.send.start - 1) + 0.3)) : 0;
  return (
    <PlatformSet tex={tex} trainX={trainX} doors={doors}>
      {GROUP.filter((w) => !(id === 'hook' || id === 'hookB') || w.key === 'you').map((who, i) => {
        const [x, z] = POS[who.key]; const base = faceSt(x, z);
        if (boarding) {
          const m = stepOn(t, CUE.board + i * 0.12, [x, z]);
          if (m.k >= 1) return null;
          return <group key={who.key}><Fig who={who} x={m.x} z={m.z} y={m.y} turn={m.k > 0 ? m.turn : base} squash={m.squash} />{m.k <= 0 ? <Suitcase p={[x + 0.35, 0, z + 0.1]} color={who.bag} turn={base} /> : null}</group>;
        }
        const me = who.key === 'you';
        return (
          <group key={who.key}>
            <Fig who={who} x={x} z={z} turn={base + (me ? 0 : Math.sin(t * 0.9 + i) * 0.05)} leanX={me ? ask * 0.12 : 0} />
            <Suitcase p={[x + 0.36, 0, z + 0.12]} color={who.bag} turn={base} />
          </group>
        );
      })}
      {boarding && t > CUE.board + 0.55 ? (() => { const m = stepOn(t, CUE.board + 0.55, [ST[0], ST[2]], 0.5); return m.k < 1 ? <Steward x={m.x} z={m.z} y={m.y} turn={m.turn} squash={m.squash} /> : null; })()
        : <Steward x={ST[0]} z={ST[2]} turn={Math.atan2(POS.you[0] - ST[0], POS.you[1] - ST[2])} leanX={nod * 0.16} />}
      {/* the bookend: this time the phone goes up, the ticket turned to him */}
      {raise > 0.02 ? <KitPhone p={[POS.you[0] + 0.42, 1.1 + raise * 0.14, POS.you[1] + 0.12]} r={[0, 0.62, 0]} s={3.6 * raise} screen={tex.ticket} /> : null}
    </PlatformSet>
  );
};

/* ---------------------------------------------------------------- the desk shots (dark) */
const SLIP = { w: 0.18, h: 0.252 };
const DeskShots: React.FC<{ tex: Tex; t: number; id: string }> = ({ tex, t, id }) => {
  if (id === 'fine') {
    const k = seg(t, CUE.slam - 0.16, CUE.slam); const e = E.in(k); const wob = ring(t, CUE.slam, 0.04, 9, 12);
    const hit = pulse(t, CUE.slam, 0.6);
    return (
      <Desk tex={tex} red={hit * 1.6} lamp={14}>
        <group position={[0.07, 0.008, 0.0]} rotation={[-Math.PI / 2, 0, 0.12]}><KitPhone s={1.5} screen={tex.ticket} /></group>
        <Glow tex={tex} p={[0.07, 0.04, 0]} size={0.5} color={C.orange} o={0.16} />
        {k > 0 ? <Card map={tex.slip} w={SLIP.w * 1.15} h={SLIP.h * 1.15} thick={0.003} p={[-0.06 + (1 - e) * -0.3, 0.02 + (1 - e) * 1.0, 0.0 + (1 - e) * 0.2]} r={[-Math.PI / 2 + (1 - e) * 0.8, 0, -0.08 + (1 - e) * 0.7 + wob]} emissive={0.08} /> : null}
        <pointLight position={[0, 0.45, -0.3]} color={t >= CUE.slam ? '#ff5a48' : C.signal} intensity={0.8 + hit * 2.2} distance={2} decay={1.5} />
      </Desk>
    );
  }
  if (id === 'klage') {
    const k = E.out(seg(t, CUE.letter, CUE.letter + 0.45));
    return (
      <Desk tex={tex} lamp={16}>
        <Card map={tex.slip} w={SLIP.w} h={SLIP.h} thick={0.003} p={[-0.2, 0.004, -0.1]} r={[-Math.PI / 2, 0, 0.14]} emissive={0.06} />
        <Card map={tex.slip} w={SLIP.w} h={SLIP.h} thick={0.003} p={[-0.16, 0.008, 0.02]} r={[-Math.PI / 2, 0, -0.05]} emissive={0.06} />
        <Card map={tex.letter} w={0.24} h={0.33} thick={0.003} p={[0.09, 0.012, 0.02 + (1 - k) * 0.6]} r={[-Math.PI / 2, 0, -0.04]} emissive={0.1} />
      </Desk>
    );
  }
  /* the vote: five pieces stand behind the letter; three go red (they let the fines stand), two go white (they would drop them) */
  const st = seg(t, CUE.stand - 0.1, CUE.stand);
  return (
    <Desk tex={tex} lamp={14} red={pulse(t, CUE.stand, 0.6) * 1.4}>
      {VOTE_X.map((x, i) => {
        const up = UPHOLD.includes(i); const at = up ? CUE.three + UPHOLD.indexOf(i) * 0.09 : CUE.twoV + (i === 1 ? 0 : 0.09);
        const on = seg(t, at, at + 0.15); const col = on <= 0 ? '#5d6870' : up ? C.lose : '#f2efe6';
        return (
          <group key={i}>
            <Person x={x} z={VOTE_ZS[i]} y={hop(t, at, at + 0.3, 1) * 0.05} color={col} scale={0.13} shadow />
            {on > 0 ? <Glow tex={tex} p={[x, 0.1, VOTE_ZS[i]]} size={0.32} color={col} o={0.35 * on} /> : null}
            {on > 0 ? <pointLight position={[x, 0.12, VOTE_ZS[i] + 0.06]} color={col} intensity={0.25 * on} distance={0.5} decay={1.6} /> : null}
          </group>
        );
      })}
      {st > 0 ? <Decal map={tex.staar} w={0.32} h={0.089} p={[0.0, 0.01 + (1 - E.in(st)) * 0.3, 0.13]} r={[-Math.PI / 2, 0, 0.1]} sx={lerp(2.2, 1, E.in(st))} sy={lerp(2.2, 1, E.in(st))} o={clamp(st * 2)} /> : null}
    </Desk>
  );
};

/* ---------------------------------------------------------------- the arrival hall */
const HallShot: React.FC<{ tex: Tex; t: number }> = ({ tex, t }) => {
  const flip = seg(t, CUE.aflyst - 0.04, CUE.aflyst + 0.02);
  const xs = [-0.95, -0.3, 0.35, 1.0];
  return (
    <Hall tex={tex} cancelled={flip}>
      {GROUP.map((who, i) => {
        const z = 0.9 + (i % 2) * 0.35; const startle = ring(t, CUE.aflyst + i * 0.06, 0.05, 4, 6);
        return <group key={who.key}><Fig who={who} x={xs[i]} z={z} turn={Math.PI + (i - 1.5) * 0.08} leanX={-startle} /><Suitcase p={[xs[i] + 0.34, 0, z + 0.15]} color={who.bag} turn={Math.PI} /></group>;
      })}
    </Hall>
  );
};

/* ---------------------------------------------------------------- the phone */
const TicketShot: React.FC<{ tex: Tex; t: number }> = ({ tex, t }) => {
  const hot = t >= CUE.kun;
  const o = 0.42 + pulse(t, CUE.orange, 0.5) * 0.35;
  return <PhoneSet tex={tex} screen={hot ? tex.ticketHot : tex.ticket} glowCol={C.orange} glowO={o} />;
};

/* ---------------------------------------------------------------- inside the train: the moment */
const InsideShots: React.FC<{ tex: Tex; t: number; id: string }> = ({ tex, t, id }) => {
  const red = id === 'red' || id === 'two' ? seg(t, CUE.red - 0.02, CUE.red + 0.12) * (id === 'two' ? 0.35 : 1) : 0;
  const reach = E.inOut(seg(t, CUE.scan - 0.35, CUE.scan));          // the scanner goes to the phone
  const sc = lerp3([3.55, 1.16, 0.3], [3.2, 1.12, 0.66], reach);
  const sway = Math.sin(t * 6.5) * 0.004;                              // the car rocks a little
  const flinch = ring(t, CUE.red, 0.06, 4, 6);
  const bad = t >= CUE.red;
  return (
    <CarInside tex={tex} t={t} red={red}>
      <group position={[0, sway, 0]}>
        {GROUP.map((who) => {
          const [x, z] = IN[who.key]; const fined = FINED.has(who.key);
          const look = Math.atan2(IN.st[0] - x, IN.st[1] - z);
          return <Fig key={who.key} who={who} x={x} z={z} y={FLOOR} turn={look} leanX={who.key === 'you' ? -flinch : fined ? -flinch * 0.5 : 0} />;
        })}
        <Steward x={IN.st[0]} z={IN.st[1]} y={FLOOR} turn={Math.atan2(IN.you[0] - IN.st[0], IN.you[1] - IN.st[1])} leanX={reach * 0.06} />
        {/* your phone, held out, the ticket turned to him */}
        <KitPhone p={PHONE_IN} r={[0, Math.PI / 2, 0]} s={2.0} screen={bad ? tex.ticketHot : tex.ticket} />
        {/* his scanner: a plain hand-held unit with a small screen */}
        <group position={sc} rotation={[0, 0.9, 0]}>
          <Box p={[0, 0, 0]} s={[0.1, 0.17, 0.035]} color="#1d2328" rough={0.4} metal={0.3} />
          <mesh position={[0, 0.02, 0.019]}><planeGeometry args={[0.08, 0.06]} /><meshBasicMaterial map={bad ? tex.scanBad : tex.scanIdle} toneMapped={false} /></mesh>
        </group>
        {bad ? <Glow tex={tex} p={[3.15, 1.12, 0.36]} size={0.9} color={C.lose} o={0.3 * (0.7 + 0.3 * Math.sin(t * 14))} /> : null}
        {/* the suitcases stand by the door */}
        <Suitcase p={[2.7, FLOOR, 1.0]} color={GROUP[0].bag} turn={0.3} /><Suitcase p={[2.15, FLOOR, -1.0]} color={GROUP[1].bag} turn={-0.2} />
      </group>
    </CarInside>
  );
};

const SET: Record<string, 'platform' | 'desk' | 'hall' | 'ticket' | 'inside'> = {
  hook: 'platform', hookB: 'platform', fine: 'desk', hall: 'hall', ticket: 'ticket', ask: 'platform', yes: 'platform',
  check: 'inside', red: 'inside', two: 'inside', klage: 'desk', vote: 'desk', tip: 'platform', send: 'platform',
};
export const Story: React.FC<{ tex: Tex }> = ({ tex }) => {
  const t = useCurrentFrame() / FPS;
  const id = shotAt(t).id; const set = SET[id];
  return (
    <>
      <Cam t={t} />
      {set === 'platform' ? <PlatformShots tex={tex} t={t} id={id} /> : set === 'desk' ? <DeskShots tex={tex} t={t} id={id} /> : set === 'hall' ? <HallShot tex={tex} t={t} /> : set === 'ticket' ? <TicketShot tex={tex} t={t} /> : <InsideShots tex={tex} t={t} id={id} />}
    </>
  );
};
export { Box };
