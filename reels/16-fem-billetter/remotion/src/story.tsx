/* The story: 17 shots on three sets. Each shot is a camera (camAt) and what the actors do at time t.
   Times come from timeline.json (tools/timeline.py); nothing here has a number of seconds that the voice decides. */
import React from 'react';
import * as THREE from 'three';
import { useThree } from '@react-three/fiber';
import { useCurrentFrame } from 'remotion';
import { C, CUE, E, FPS, S, clamp, drift, hop, lerp, lerp3, pulse, ring, rnd, seg, shotAt, tw } from './lib';
import { Box, Car, Card, Decal, Desk, Glow, Machine, Pawn, Station, TICKET, Train, TRAY, TrayTicket, ticketRest } from './parts';
import type { Tex } from './tex';

type V3 = [number, number, number];
export type CamState = { p: V3; l: V3; fov: number; roll: number };
const mix = (a: CamState, b: CamState, k: number): CamState => ({ p: lerp3(a.p, b.p, k), l: lerp3(a.l, b.l, k), fov: lerp(a.fov, b.fov, k), roll: lerp(a.roll, b.roll, k) });
const cs = (p: V3, l: V3, fov = 30, roll = 0): CamState => ({ p, l, fov, roll });
const DROPS = [CUE.drop1, CUE.drop2, CUE.drop3, CUE.drop4, CUE.drop5];
const SLAMS = [CUE.slam1, CUE.slam2, CUE.slam3, CUE.slam4];
const FINES = [CUE.fine1, CUE.fine2, CUE.fine3, CUE.fine4];
const trayPt: V3 = [0, 0.82, 0.42];
/* straight on: the machine in the middle, the train behind it. Used for boarding AND for the last shot */
const BOARD_A = cs([0.4, 1.45, 7.0], [0.4, 1.34, 0], 36), BOARD_B = cs([0.36, 1.4, 6.5], [0.36, 1.32, 0], 36);

/* ---------------------------------------------------------------- camera per shot
   Rule for the cuts: the thing the next shot is about sits where the eye already is (the tray, the slips, the ticket). */
export const camAt = (t: number): CamState => {
  const sh = shotAt(t); const k = seg(t, sh.start, sh.end); let c: CamState;
  switch (sh.id) {
    case 'hook': {
      c = mix(cs([0, 2.42, 0.84], [0, 0, -0.14], 30), cs([0, 2.24, 0.8], [0, 0, -0.14], 30), E.out(k));
      const sk = SLAMS.reduce((a, s) => a + ring(t, s, 0.02, 11, 12), 0);
      c.p[1] += sk; c.roll += sk * 0.8; break;
    }
    case 'paid': {
      c = mix(cs([0.16, 2.02, 0.3], [0.0, 0, -0.42], 30, -0.03), cs([0.1, 1.9, 0.26], [0.0, 0, -0.42], 30, 0), E.out(k));
      const w = E.in(seg(t, CUE.rewind, sh.end));              // the rewind: the camera is pulled up and away
      c.p[1] += w * 2.6; c.p[2] += w * 1.2; c.roll -= w * 0.5; break;
    }
    case 'station': {
      c = mix(cs([1.9, 2.1, 9.4], [-0.1, 1.15, 0.9], 30), cs([1.7, 1.95, 8.6], [-0.1, 1.15, 0.9], 30), E.out(k));
      const w = 1 - E.out5(seg(t, sh.start, sh.start + 0.4));   // ...and lands here
      c.p[0] += w * 1.6; c.p[2] += w * 2.2; c.roll += w * 0.3; break;
    }
    case 'screen': c = mix(cs([0.56, 1.56, 2.6], [0.03, 1.3, 0.3], 30), cs([0.52, 1.54, 2.38], [0.03, 1.31, 0.3], 30), E.out(k)); break;
    case 'take': c = mix(cs([0.82, 1.5, 0.82], [0, 0.83, 0.43], 46), cs([0.76, 1.46, 0.8], [0, 0.83, 0.43], 46), E.out(k)); break;
    case 'board': c = mix(BOARD_A, BOARD_B, k); break;
    case 'moment': c = mix(cs([0.2, 1.4, 6.2], [0.2, 1.3, 0.3], 36), cs([0, 1.3, 4.9], [0, 1.38, 0.3], 36), E.inOut(k)); break;
    case 'tray': {
      c = mix(cs([0.0, 2.24, 1.76], [0, 0.67, 0.38], 38), cs([0.0, 2.15, 1.65], [0, 0.67, 0.38], 38), E.out(k));
      const sk = DROPS.slice(2).reduce((a, s) => a + ring(t, s, 0.006, 12, 14), 0); c.p[1] += sk; break;
    }
    case 'kontrol': c = mix(cs([-2.7, 1.64, 0.05], [4.5, 1.0, 0.0], 34), cs([-2.4, 1.62, 0.05], [4.5, 1.0, 0.0], 34), E.out(k)); break;
    case 'ticket': c = mix(cs([2.45, 1.3, 0.04], [3.55, 1.25, 0.0], 28, 0.03), cs([2.56, 1.3, 0.02], [3.55, 1.25, 0.0], 28, 0.01), E.out(k)); break;
    case 'fines': {
      c = mix(cs([1.0, 1.58, 0.0], [4.5, 0.76, 0.0], 32), cs([1.3, 1.54, 0.0], [4.5, 0.76, 0.0], 32), E.out(k));
      const sk = FINES.reduce((a, s) => a + ring(t, s, 0.016, 11, 12), 0); c.p[1] += sk; c.roll += sk; break;
    }
    case 'complaint': c = mix(cs([0.1, 2.0, 0.77], [0.0, 0, -0.18], 30, 0.04), cs([0.05, 1.88, 0.71], [0.0, 0, -0.18], 30, 0), E.out(k)); break;
    case 'alone': c = mix(cs([0.0, 2.1, 1.7], [0, 0.7, 0.38], 38), cs([0.0, 1.3, 5.2], [0, 1.38, 0.3], 36), E.inOut(k)); break;
    case 'holder': c = mix(cs([2.1, 1.5, 1.1], [4.8, 1.25, 0.5], 36), cs([2.35, 1.48, 1.05], [4.8, 1.25, 0.5], 36), E.out(k)); break;
    case 'verdict': {
      c = mix(cs([-0.2, 2.5, 1.06], [0, 0, -0.14], 30, -0.05), cs([-0.08, 2.26, 0.88], [0, 0, -0.14], 30, -0.01), E.out(k));
      const sk = ring(t, CUE.stamp, 0.035, 10, 9); c.p[1] += sk; c.roll += sk; break;
    }
    case 'count': c = mix(cs([0.0, 2.2, 1.72], [0, 0.67, 0.38], 38), cs([0.0, 2.15, 1.65], [0, 0.67, 0.38], 38), E.out(k)); break;
    default: c = mix(BOARD_A, BOARD_B, E.out(k));   // 'send': the same view as 'board', on purpose: same place, other ending
  }
  const a = 0.01;   // hand-held life: tiny, slow, never the same on two axes
  c.p = [c.p[0] + drift(t, 1, a), c.p[1] + drift(t, 2, a * 0.7), c.p[2] + drift(t, 3, a)];
  c.roll += drift(t, 4, 0.003);
  return c;
};
const applyCam = (cam: THREE.PerspectiveCamera, c: CamState) => {
  cam.position.set(...c.p); cam.up.set(0, 1, 0); cam.lookAt(...c.l); cam.rotateZ(c.roll);
  cam.fov = c.fov; cam.near = 0.05; cam.far = 80; cam.updateProjectionMatrix(); cam.updateMatrixWorld();
};
/* where a point in the scene lands on the 1080 x 1920 frame: lets the text sit on 3D things with no tracking step */
const pc = new THREE.PerspectiveCamera(30, 1080 / 1920, 0.05, 80);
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

/* ---------------------------------------------------------------- the five travellers */
const WHO = [
  { c: C.you, st: [-0.25, 1.05], go: 8.86, car: [4.0, 0.0] },    // you: the one who buys
  { c: C.p2, st: [-0.85, 1.55], go: 8.76, car: [4.8, -0.5] },
  { c: C.p3, st: [0.55, 1.5], go: 8.7, car: [4.8, 0.5] },       // the one the single ticket covers
  { c: C.p4, st: [-0.6, 2.3], go: 8.62, car: [5.6, -0.25] },
  { c: C.p5, st: [0.35, 2.4], go: 8.56, car: [5.6, 0.3] },
];
const DOORX = 1.55;   // a door of the waiting train
const walk = (i: number, t: number, from: number[], go: number, dur = 1.6) => {
  const k = seg(t, go, go + dur); const e = E.inOut(k);
  /* in front of the machine -> round its side -> the door -> inside */
  const pts = [from, [1.3 + (i % 2) * 0.2, 0.55], [DOORX + (i - 2) * 0.13, -6.2], [DOORX + (i - 2) * 0.2, -7.3 - (i % 2) * 0.5]];
  const cut = [0, 0.2, 0.84, 1];
  let n = 0; while (n < 2 && e > cut[n + 1]) n++;
  const f = (e - cut[n]) / (cut[n + 1] - cut[n]);
  const h = hop(t, go, go + dur, 6);
  return { x: lerp(pts[n][0], pts[n + 1][0], f), z: lerp(pts[n][1], pts[n + 1][1], f), y: h * 0.2, squash: k > 0 && k < 1 ? (1 - h) * 0.08 : 0, leanX: k > 0 && k < 1 ? -0.12 : 0 };
};

/* ---------------------------------------------------------------- the shots */
const sendWalk = (i: number, t: number, from: number[], go: number, dur = 1.2) => {
  const k = seg(t, go, go + dur); const e = E.inOut(k); const h = hop(t, go, go + dur, 4);
  const via = [1.3 + (i % 2) * 0.2, 0.55]; const to = [DOORX + (i - 2) * 0.13, -5.4];
  const f = e < 0.3 ? e / 0.3 : (e - 0.3) / 0.7; const a = e < 0.3 ? from : via, b = e < 0.3 ? via : to;
  return { x: lerp(a[0], b[0], f), z: lerp(a[1], b[1], f), y: h * 0.2, squash: k > 0 && k < 1 ? (1 - h) * 0.08 : 0, leanX: k > 0 && k < 1 ? -0.12 : 0 };
};
const StationShots: React.FC<{ tex: Tex; t: number; id: string }> = ({ tex, t, id }) => {
  const replay = id === 'count' || id === 'send';
  const printing = !replay && t >= CUE.print1 && t < CUE.drop5 + 0.3;
  const blink = printing ? clamp(0.5 + 0.9 * Math.sin(t * Math.PI * 2 * 3.1)) : 0;
  const trayLight = id === 'alone' ? 0.3 : id === 'count' ? 0.75 : id === 'send' ? 0.06 : printing ? 0.15 + blink * 0.85 : 0.2;
  let screen = tex.screenIdle;
  if (!replay && id !== 'alone') {
    if (t >= CUE.print1) screen = t < CUE.drop5 + 0.3 ? (blink > 0.5 ? tex.screenPrintOn : tex.screenPrintOff) : tex.screenIdle;
    else if (t >= CUE.paidDing) screen = tex.screenPaid;
    else if (t >= S.station.start + 0.7) screen = tex.screenBuy;
  }
  const screenLight = !replay && t >= CUE.print1 && t < CUE.drop5 + 0.3 ? '#ff5a48' : t >= CUE.paidDing && t < CUE.print1 ? C.win : C.amber;
  /* tickets in the tray */
  const tickets: React.ReactNode[] = [];
  if (replay) {
    const up = id === 'count' ? E.in(seg(t, CUE.countOk, CUE.countOk + 0.32)) : 1;
    if (id === 'count') for (let i = 0; i < 5; i++) tickets.push(<TrayTicket key={i} tex={tex} i={i} k={1} lift={up * 0.7} glow={0.3} />);
  } else {
    for (let i = 0; i < 5; i++) {
      const k = seg(t, DROPS[i] - 0.36, DROPS[i] + 0.065);
      const lift = i === 0 ? E.in(seg(t, CUE.takeUp, CUE.takeUp + 0.3)) * 0.8 : 0;
      if (i === 0 && t > CUE.takeUp + 0.3) continue;
      tickets.push(<TrayTicket key={i} tex={tex} i={i} k={k} lift={lift} glow={id === 'alone' ? 0.4 : 0.42} />);
    }
  }
  /* pips for the count */
  const pips = id === 'count' ? [0, 1, 2, 3, 4].map((i) => {
    const a = CUE.count1 + i * 0.2; const r = ticketRest(i); const s = t < a ? 0 : E.back(seg(t, a, a + 0.18));
    const up = E.in(seg(t, CUE.countOk, CUE.countOk + 0.32)) * 0.7;
    return s > 0 ? <sprite key={i} position={[r.x, r.y + 0.085 + up, r.z + 0.02]} scale={[0.07 * s, 0.07 * s, 1]}><spriteMaterial map={tex.pips[i]} transparent depthTest={false} toneMapped={false} /></sprite> : null;
  }) : null;
  /* travellers */
  let people: React.ReactNode = null;
  if (id === 'send') {
    const base = [[-0.2, 1.7], [-0.95, 1.2], [0.75, 1.3], [-0.75, 2.5], [0.6, 2.6]];
    const go = CUE.sendIn + 1.0;
    people = WHO.map((w, i) => {
      const joy = hop(t, CUE.sendIn + i * 0.09, CUE.sendIn + i * 0.09 + 0.42, 1);
      const m = sendWalk(i, t, base[i], go + (4 - i) * 0.1);
      return <Pawn key={i} x={m.x} z={m.z} y={m.y + joy * 0.26} squash={m.squash - joy * 0.06} leanX={m.leanX} color={w.c} />;
    });
    /* the five tickets, fanned above the buyer */
    const m0 = sendWalk(0, t, base[0], go + 0.4);
    const joy0 = hop(t, CUE.sendIn, CUE.sendIn + 0.42, 1);
    const fanIn = E.back(seg(t, CUE.sendIn + 0.1, CUE.sendIn + 0.55));
    const lift = E.inOut(seg(t, go + 0.7, go + 1.4));   // held at the chest while they stand near the camera (clear of the caption), over the head once they walk
    people = <>{people}{[0, 1, 2, 3, 4].map((i) => {
      const a = (i - 2) * 0.27 * fanIn;
      return <group key={i} position={[m0.x, lerp(0.62, 1.72, lift) + m0.y + joy0 * 0.26, m0.z + lerp(0.34, 0, lift)]}>
        <group rotation={[0, 0, -a]}><Card map={tex.ticket} w={TICKET.w * 2.3} h={TICKET.h * 2.3} p={[0, 0.34 * fanIn + 0.02, i * 0.004]} emissive={0.6} /></group>
      </group>;
    })}</>;
  } else if (id !== 'alone' && id !== 'count' && id !== 'tray') {
    people = WHO.map((w, i) => {
      if (id === 'screen' && i > 0) return null;   // the camera stands among the others here
      const bob = Math.sin(t * 2.2 + i * 1.7) * 0.008;
      const press = i === 0 ? pulse(t, CUE.press1 - 0.06, 0.3) + pulse(t, CUE.press2 - 0.06, 0.3) : 0;
      const reach = i === 0 ? pulse(t, CUE.takeUp - 0.12, 0.5) : 0;
      const m = walk(i, t, w.st, w.go);
      return <Pawn key={i} x={m.x} z={m.z - press * 0.1 - reach * 0.12} y={m.y + bob + (i === 0 ? pulse(t, CUE.paidDing, 0.3) * 0.12 : 0)} squash={m.squash} leanX={m.leanX - press * 0.2 - reach * 0.22} color={w.c} />;
    });
  }
  /* the train: waits with doors shut, opens for boarding, leaves at 'depart'; back for the last shot */
  const dt = Math.max(0, t - CUE.depart);
  const trainX = DOORX + (id === 'send' || id === 'count' ? 0 : id === 'alone' ? 400 : -(3.4 * dt * dt + 0.4 * dt));
  const open = id === 'send' ? 1 : E.inOut(seg(t, CUE.doorsOpen, CUE.doorsOpen + 0.5)) * (1 - E.inOut(seg(t, CUE.doorsClose, CUE.doorsClose + 0.55)));
  const dim = id === 'alone' ? 0.62 : id === 'tray' ? lerp(1, 0.72, seg(t, S.tray.start, S.tray.end)) : 1;
  return (
    <Station tex={tex} dim={dim}>
      <Machine tex={tex} screen={screen} trayLight={trayLight} screenLight={screenLight}>{tickets}{pips}</Machine>
      {id === 'count' ? <pointLight position={[0, 1.3, 1.0]} color="#ffe2b0" intensity={2.2} distance={4} decay={1.6} /> : null}
      {id === 'tray' || id === 'take' || id === 'alone' ? <pointLight position={[0.5, 1.4, 1.1]} color="#cfe9ff" intensity={0.9} distance={3} decay={1.6} /> : null}
      <Train tex={tex} x={trainX} z={-8.0} open={open} face={1} />
      {people}
    </Station>
  );
};

const CarShots: React.FC<{ tex: Tex; t: number; id: string }> = ({ tex, t, id }) => {
  const startle = pulse(t, CUE.inspector + 0.45, 0.4);
  const fineK = (i: number) => seg(t, FINES[i] - 0.2, FINES[i]);
  const fined = [0, 1, 3, 4];   // the buyer and three of the others; the single ticket covers one (as in the decision)
  const showFines = id === 'fines' || id === 'holder';
  const people = WHO.map((w, i) => {
    const fi = fined.indexOf(i);
    const hit = showFines && fi >= 0 && id === 'fines' ? Math.abs(ring(t, FINES[fi], 0.12, 5, 9)) : 0;
    return <Pawn key={i} x={w.car[0]} z={w.car[1]} y={startle * 0.1 * (0.6 + rnd(i) * 0.6) + Math.sin(t * 2 + i) * 0.006} leanX={0} lean={0} turn={0} squash={hit} color={w.c} />;
  });
  const ix = tw(t, CUE.inspector, CUE.inspector + 0.85, -2.05, -0.95, E.out);
  const iy = id === 'kontrol' ? hop(t, CUE.inspector, CUE.inspector + 0.85, 3) * 0.12 : 0;
  const iz = -0.2;
  /* the one ticket, held up: first by the buyer, later it covers one traveller */
  const tk = id === 'ticket' ? { p: [3.55, 1.25, 0.0] as V3, s: 1 } : id === 'kontrol' ? null : { p: [WHO[2].car[0] - 0.38, id === 'holder' ? 0.98 : 0.9, WHO[2].car[1]] as V3, s: 1.5 + (id === 'holder' ? E.back(seg(t, CUE.ring, CUE.ring + 0.35)) * 0.45 : 0) };
  const mark = E.out(seg(t, CUE.mark, CUE.mark + 0.28));
  const ringK = id === 'holder' ? seg(t, CUE.ring, CUE.ring + 0.4) : id === 'fines' ? seg(t, FINES[0] - 0.1, FINES[0] + 0.3) : 0;
  return (
    <Car tex={tex} t={t}>
      {people}
      {id === 'kontrol' ? <Pawn x={ix} z={iz} y={iy} color={C.navy} inspector turn={Math.PI} /> : null}
      {tk ? (
        <group position={tk.p} rotation={[0, -Math.PI / 2, id === 'ticket' ? 0.05 : 0]} scale={tk.s}>
          <Card map={tex.ticket} w={TICKET.w} h={TICKET.h} p={[0, 0, 0]} emissive={0.5} />
          {id === 'ticket' ? <Decal color={C.signal} w={0.2} h={0.041} p={[0.0, 0.0075, 0.004]} o={0.42} sx={Math.max(0.001, mark)} anchorLeft /> : null}
        </group>
      ) : null}
      {id === 'ticket' ? <pointLight position={[3.1, 1.4, 0.3]} color="#fff3dd" intensity={0.8} distance={2.5} decay={1.6} /> : null}
      {/* a green ring around the one traveller the ticket covers */}
      {ringK > 0 ? (
        <mesh position={[WHO[2].car[0], 0.02, WHO[2].car[1]]} rotation={[-Math.PI / 2, 0, 0]} scale={E.back(ringK)}>
          <ringGeometry args={[0.4, 0.47, 48]} /><meshBasicMaterial color={C.win} toneMapped={false} transparent opacity={0.95} />
        </mesh>
      ) : null}
      {ringK > 0 ? <pointLight position={[WHO[2].car[0] - 0.3, 0.5, WHO[2].car[1]]} color={C.win} intensity={1.6 * ringK} distance={2.2} decay={1.5} /> : null}
      {/* four slips, one in front of each traveller without a ticket */}
      {showFines ? fined.map((who, n) => {
        const k = id === 'holder' ? 1 : fineK(n); if (k <= 0) return null;
        const w = WHO[who]; const y = 0.84 + (1 - E.in(k)) * 1.5 + (id === 'fines' ? ring(t, FINES[n], 0.03, 7, 10) : 0);
        return <group key={n} position={[w.car[0] - 0.37, y, w.car[1]]} rotation={[0, -Math.PI / 2, (rnd(n + 2) - 0.5) * 0.16]}>
          <Card map={tex.slip} w={0.3} h={0.42} p={[0, 0, 0]} emissive={0.42} />
        </group>;
      }) : null}
      {showFines && id === 'fines' ? <pointLight position={[3.2, 1.6, 0]} color={C.lose} intensity={FINES.reduce((a, s) => a + pulse(t, s, 0.35), 0) * 5} distance={5} decay={1.5} /> : null}
    </Car>
  );
};

const SLIP_REST = [[-0.135, -0.18, 0.13], [0.125, -0.22, -0.09], [-0.1, 0.0, -0.05], [0.14, 0.04, 0.11]];   // x, z, yaw
const DeskShots: React.FC<{ tex: Tex; t: number; id: string }> = ({ tex, t, id }) => {
  const slips = (times: number[] | null, spread = 1) => SLIP_REST.map(([x, z, yaw], i) => {
    const k = times ? (i === 0 && times[0] === 0 ? 1 : seg(t, times[i] - 0.16, times[i])) : 1;
    if (k <= 0) return null;
    const e = E.in(k); const wob = times ? ring(t, times[i], 0.05, 9, 14) : 0;
    return <Card key={i} map={tex.slip} w={0.26} h={0.364} thick={0.003} p={[x * spread + (1 - e) * (i % 2 ? 0.5 : -0.5), 0.004 + i * 0.004 + (1 - e) * 1.3, z + (1 - e) * 0.3]} r={[-Math.PI / 2 + (1 - e) * 0.9, 0, yaw + (1 - e) * (i % 2 ? -0.8 : 0.8) + wob]} emissive={0.1} />;
  });
  if (id === 'hook' || id === 'paid') {
    const fan = [0, 1, 2, 3, 4].map((i) => {
      const a = CUE.paidTickets + i * 0.09; const k = seg(t, a - 0.18, a); if (id !== 'paid' || k <= 0) return null;
      const e = E.out(k); const ang = (i - 2) * 0.25;
      /* a hand of five: fanned around a point below the tickets */
      const px = Math.sin(ang) * 0.3, pz = -0.2 - Math.cos(ang) * 0.3;
      return <Card key={i} map={tex.ticket} w={TICKET.w} h={TICKET.h} thick={0.003} p={[px, 0.03 + i * 0.004 + (1 - e) * 0.9, pz - (1 - e) * 0.4]} r={[-Math.PI / 2 + (1 - e) * 0.7, 0, -ang + Math.PI / 2 * 0 + (1 - e) * 0.6]} emissive={0.16} />;
    });
    const st = seg(t, CUE.paidStamp, CUE.paidStamp + 0.14);
    return (
      <Desk tex={tex} red={SLAMS.reduce((a, s) => a + pulse(t, s, 0.3), 0)}>
        {slips(SLAMS)}{fan}
        {id === 'paid' && st > 0 ? <Decal map={tex.betalt} w={0.4} h={0.132} p={[0.0, 0.07, -0.5]} r={[-Math.PI / 2, 0, 0.12]} sx={lerp(1.7, 1, E.out(st))} sy={lerp(1.7, 1, E.out(st))} o={st} /> : null}
        {id === 'paid' ? <pointLight position={[0, 0.8, -0.5]} color={C.win} intensity={pulse(t, CUE.paidStamp, 0.5) * 0.7} distance={2} decay={1.5} /> : null}
      </Desk>
    );
  }
  if (id === 'complaint') {
    const lk = E.out(seg(t, CUE.letter - 0.25, CUE.letter + 0.1));
    const bk = E.out(seg(t, CUE.bank - 0.3, CUE.bank + 0.05));
    const mk = E.out(seg(t, CUE.bankMark, CUE.bankMark + 0.25));
    return (
      <Desk tex={tex}>
        <Card map={tex.letter} w={0.39} h={0.5} thick={0.003} p={[-0.03, 0.004, -0.2 + (1 - lk) * 0.9]} r={[-Math.PI / 2, 0, 0.05]} emissive={0.08} />
        <group position={[0.03 + (1 - bk) * 0.9, 0.012, 0.07]} rotation={[-Math.PI / 2, 0, -0.07]} scale={0.94}>
          <Card map={tex.bank} w={0.5} h={0.183} thick={0.003} p={[0, 0, 0]} emissive={0.12} />
          <Decal color={C.signal} w={0.37} h={0.05} p={[0.053, -0.012, 0.003]} o={0.45} sx={Math.max(0.001, mk)} anchorLeft />
        </group>
      </Desk>
    );
  }
  /* verdict: the four slips again, and the stamp */
  const st = seg(t, CUE.stamp - 0.1, CUE.stamp);
  return (
    <Desk tex={tex} red={pulse(t, CUE.stamp, 0.6) * 1.4}>
      {slips(null)}
      {st > 0 ? <Decal map={tex.fastholdt} w={0.56} h={0.184} p={[0.0, 0.03 + (1 - E.in(st)) * 0.5, -0.08]} r={[-Math.PI / 2, 0, 0.16]} sx={lerp(2.2, 1, E.in(st))} sy={lerp(2.2, 1, E.in(st))} o={clamp(st * 2)} /> : null}
    </Desk>
  );
};

const SET: Record<string, 'desk' | 'station' | 'car'> = { hook: 'desk', paid: 'desk', complaint: 'desk', verdict: 'desk', kontrol: 'car', ticket: 'car', fines: 'car', holder: 'car' };
export const Story: React.FC<{ tex: Tex }> = ({ tex }) => {
  const t = useCurrentFrame() / FPS;
  const id = shotAt(t).id; const set = SET[id] ?? 'station';
  return (
    <>
      <Cam t={t} />
      {set === 'desk' ? <DeskShots tex={tex} t={t} id={id} /> : set === 'car' ? <CarShots tex={tex} t={t} id={id} /> : <StationShots tex={tex} t={t} id={id} />}
    </>
  );
};
export { Box, Glow, TRAY };
