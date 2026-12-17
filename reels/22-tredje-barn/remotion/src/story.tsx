/* The story: 12 shots on three sets (the street with the bus stop, inside the bus at the back bench, the dark desk).
   Case 25-0152: one adult and three children under 12 on Movia bus 14, one adult checked in, 500 kr. at child rate to
   the adult, upheld. Daylight: the check was at 15:22 on a March afternoon.
   Each shot is a camera (camAt) and what the actors do at time t.
   Times come from timeline.json (tools/timeline.py); nothing here has a number of seconds that the voice decides. */
import React from 'react';
import * as THREE from 'three';
import { useThree } from '@react-three/fiber';
import { useCurrentFrame } from 'remotion';
import { C, CUE, E, FPS, S, clamp, drift, hop, lerp, lerp3, pulse, ring, seg, shotAt } from './lib';
import { BENCH, BUS, Bus, Card, ClipInterior, Decal, Desk, FAMILY, Fig, Glow, Inspector, Street, WALK_Y, type Pose } from './parts';
import { Reader } from './kit';
import type { Tex } from './tex';

type V3 = [number, number, number];
export type CamState = { p: V3; l: V3; fov: number; roll: number };
const mix = (a: CamState, b: CamState, k: number): CamState => ({ p: lerp3(a.p, b.p, k), l: lerp3(a.l, b.l, k), fov: lerp(a.fov, b.fov, k), roll: lerp(a.roll, b.roll, k) });
const cs = (p: V3, l: V3, fov = 30, roll = 0): CamState => ({ p, l, fov, roll });

/* the stop, from the pavement: the front door in the middle, the four of you on the pavement below it.
   Used for boarding and again for the last two shots: same place, other ending. */
const STOP_A = cs([2.3, 1.3, 9.4], [1.0, 2.08, 0], 36), STOP_B = cs([2.05, 1.3, 8.7], [0.95, 2.04, 0], 36);
/* the back bench, from the aisle. The seats in between are cut away (ClipInterior), walls and windows stay. */
const BENCH_W = cs([-4.75, 2.06, -0.98], [-8.9, 1.98, -1.06], 62), BENCH_W2 = cs([-5.0, 2.03, -0.98], [-8.9, 1.98, -1.06], 62);
const BENCH_M = cs([-5.1, 1.9, -1.15], [-8.9, 2.1, -1.22], 60), BENCH_M2 = cs([-5.32, 1.88, -1.16], [-8.9, 2.1, -1.23], 60);
const KID3 = cs([-6.3, 1.75, -1.55], [-8.9, 1.72, -1.95], 50);
const YOU_C = cs([-5.5, 1.9, -0.85], [-8.9, 1.9, -0.82], 54), YOU_C2 = cs([-5.85, 1.88, -0.8], [-8.9, 1.9, -0.78], 54);
const SLIP_A = cs([-5.3, 1.9, -1.3], [-8.9, 1.95, -1.35], 58), SLIP_B = cs([-5.65, 1.88, -0.95], [-8.9, 1.9, -0.85], 56);
/* the card reader by the front door, close */
const TAP_A = cs([-0.6, 1.66, -0.12], [-0.95, 1.5, -0.7], 42), TAP_B = cs([-0.64, 1.64, -0.17], [-0.95, 1.5, -0.7], 42);
const CLIP_X = -8.72;
const TAP_AT: V3 = [-0.95, 0, -0.7];   // the card reader just inside the front door (moved off the kit's mount so no pole stands in front of it)   // world x: the interior in front of this is not drawn in the bench shots

/* ---------------------------------------------------------------- camera per shot */
export const camAt = (t: number): CamState => {
  const sh = shotAt(t); const k = seg(t, sh.start, sh.end); let c: CamState;
  switch (sh.id) {
    case 'hook': {
      /* the slip lands in your lap; on "barn" the camera leans towards the third child; then the rewind pulls away */
      c = mix(BENCH_W, BENCH_W2, E.out(seg(t, 0, CUE.barn)));
      const b = E.inOut(seg(t, CUE.barn - 0.1, CUE.barn + 0.7));
      c = mix(c, cs([-6.1, 1.74, -1.45], [-8.9, 1.36, -1.7], 50), b * 0.75);
      const sk = ring(t, CUE.slipLand, 0.012, 11, 10); c.p[1] += sk; c.roll += sk * 1.2;
      const w = E.in(seg(t, CUE.rewind, sh.end));
      c.p[1] += w * 1.1; c.p[0] += w * 0.8; c.roll -= w * 0.45; break;
    }
    case 'board': {
      c = mix(STOP_A, STOP_B, E.out(k));
      const w = 1 - E.out5(seg(t, sh.start, sh.start + 0.4));   // the rewind lands here
      c.p[0] += w * 2.2; c.p[2] += w * 4; c.roll += w * 0.25; break;
    }
    case 'tap': c = mix(TAP_A, TAP_B, E.out(k)); c.p[1] += ring(t, CUE.cardTap, 0.006, 10, 12); break;
    case 'think': c = mix(BENCH_W2, BENCH_M, E.out(k)); break;
    case 'ctrl': c = mix(cs([3.2, 1.3, 9.0], [1.0, 2.1, 0], 36), cs([2.8, 1.3, 8.4], [0.8, 2.07, 0], 36), E.out(k)); break;
    case 'rule': {
      /* THE moment: slow and even, the count runs left to right; a small shake when the third tag turns red */
      c = mix(BENCH_M, BENCH_M2, E.inOut(k));
      const sk = ring(t, CUE.cKid3, 0.02, 10, 9); c.p[1] += sk; c.roll += sk * 0.6; break;
    }
    case 'slip': {
      c = mix(KID3, SLIP_A, E.inOut(seg(t, CUE.print + 0.35, CUE.slipToYou - 0.1)));
      c = mix(c, SLIP_B, E.inOut(seg(t, CUE.slipToYou - 0.1, CUE.slipToYou + 0.6)));
      const sk = ring(t, CUE.slipToYou + 0.42, 0.012, 11, 11); c.p[1] += sk; break;
    }
    case 'pay': c = mix(YOU_C, YOU_C2, E.out(k)); break;
    case 'klage': c = mix(cs([-0.02, 1.42, 0.5], [0.01, 0, -0.07], 30, -0.03), cs([-0.01, 1.3, 0.46], [0.01, 0, -0.07], 30, -0.01), E.out(k)); break;
    case 'lose': {
      c = mix(cs([-0.01, 1.3, 0.46], [0.01, 0, -0.07], 30, -0.01), cs([-0.03, 1.12, 0.4], [-0.02, 0, -0.06], 30, 0.0), E.out(k));
      const sk = ring(t, CUE.stamp, 0.03, 10, 9); c.p[1] += sk; c.roll += sk; break;
    }
    case 'fix': c = mix(STOP_A, STOP_B, E.out(k)); break;
    default: c = mix(STOP_B, cs([3.6, 1.3, 9.2], [3.4, 1.95, 0], 36), E.inOut(k));   // 'send'
  }
  const inside = ['hook', 'think', 'rule', 'slip', 'pay'].includes(sh.id);
  const a = sh.id === 'tap' ? 0.0025 : sh.id === 'klage' || sh.id === 'lose' ? 0.003 : inside ? 0.006 : 0.012;   // hand-held life, scaled to the set
  c.p = [c.p[0] + drift(t, 1, a), c.p[1] + drift(t, 2, a * 0.7), c.p[2] + drift(t, 3, a)];
  c.roll += drift(t, 4, 0.003);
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

/* ---------------------------------------------------------------- moving the figures
   path(): hop along waypoints with an ease, n hops; the figure leans into the walk and squashes when it lands. */
type P3 = [number, number, number];
const along = (pts: P3[], e: number): P3 => {
  const lens = pts.slice(1).map((p, i) => Math.hypot(p[0] - pts[i][0], p[2] - pts[i][2]) + Math.abs(p[1] - pts[i][1]));
  const tot = lens.reduce((a, b) => a + b, 0); let d = e * tot; let i = 0;
  while (i < lens.length - 1 && d > lens[i]) { d -= lens[i]; i++; }
  const f = lens[i] > 0 ? clamp(d / lens[i]) : 1;
  return lerp3(pts[i], pts[i + 1], f);
};
const walk = (t: number, t0: number, t1: number, pts: P3[], hops: number, height = 0.2, turn = 0): Pose => {
  const k = seg(t, t0, t1); const e = E.inOut(k); const [x, y, z] = along(pts, e);
  const h = k > 0 && k < 1 ? hop(t, t0, t1, hops) : 0;
  return { x, y: y + h * height, z, squash: k > 0 && k < 1 ? (1 - h) * 0.07 : 0, leanX: k > 0 && k < 1 ? -0.12 : 0, turn };
};
/* where each of the four waits on the pavement, and the way in through the front door */
const WAIT: P3[] = [[0.65, WALK_Y, 1.2], [1.2, WALK_Y, 1.7], [1.68, WALK_Y, 1.25], [2.15, WALK_Y, 1.72]];
const DOOR: P3[] = [[0.1, WALK_Y, 0.85], [0, BUS.floor, -0.4], [-0.35, BUS.floor, -1.1]];
const SEAT = (i: number): P3 => [BENCH.x, BENCH.y, BENCH.z[i]];
const seated = (i: number): Pose => ({ x: BENCH.x, y: BENCH.y, z: BENCH.z[i], turn: Math.PI / 2 });
const kidFidget = (t: number, i: number) => (i === 0 ? 0 : Math.max(0, Math.sin(t * (5.1 + i) + i * 2.1)) * 0.018);

/* ---------------------------------------------------------------- the street shots */
const StreetShots: React.FC<{ tex: Tex; t: number; id: string }> = ({ tex, t, id }) => {
  const sign = tex.signs['14'];
  if (id === 'board') {
    /* the bus rolls in and stops; doors open; you step on first, the children one after another */
    const k = seg(t, CUE.busIn - 0.6, CUE.busStop); const x = -24 * Math.pow(1 - k, 2.2);
    const open = E.inOut(seg(t, CUE.doors1, CUE.doors1 + 0.3));
    const brake = 1 - seg(t, CUE.busStop, CUE.busStop + 0.4);
    const figs = FAMILY.map((_, i) => {
      const go = CUE.hopOn + i * 0.22; const p = walk(t, go, go + 0.85, [WAIT[i], ...DOOR], 3, 0.18, Math.PI * 0.85);
      const waiting = t < go;
      const bob = waiting ? Math.max(0, Math.sin(t * (7 + i) + i)) * (i ? 0.05 : 0.0) : 0;   // the children hop on the spot
      const pose = waiting ? { x: WAIT[i][0], y: WALK_Y + bob, z: WAIT[i][2], turn: -0.5 + i * 0.05 } : p;
      const inBus = !waiting && seg(t, go, go + 0.85) > 0.55;
      return { i, pose, inBus };
    });
    return (
      <Street tex={tex} stopX={0}>
        <Bus tex={tex} x={x} driver sign={sign} open={open} roll={x / 0.5} lean={ring(t, CUE.busStop, 0.012, 1.4, 3)} brake={brake}
          inside={<>{figs.filter((f) => f.inBus).map((f) => <Fig key={f.i} who={f.i} p={{ ...f.pose, x: f.pose.x - x }} />)}</>} />
        {figs.filter((f) => !f.inBus).map((f) => <Fig key={f.i} who={f.i} p={f.pose} />)}
      </Street>
    );
  }
  if (id === 'ctrl') {
    /* the same stop, a moment later: the inspector comes along the pavement and steps on; the doors close */
    const p = walk(t, CUE.ctrlIn - 1.5, CUE.ctrlIn + 0.55, [[4.2, WALK_Y, 2.2], [0.9, WALK_Y, 1.3], ...DOOR.slice(0, 2)], 6, 0.12, -Math.PI * 0.62);
    const close = 1 - E.inOut(seg(t, CUE.doors2, CUE.doors2 + 0.3));
    const on = seg(t, CUE.ctrlIn - 1.5, CUE.ctrlIn + 0.55) > 0.82;
    return (
      <Street tex={tex} stopX={0}>
        <Bus tex={tex} x={0} driver sign={sign} open={close} inside={on ? <Inspector p={p} /> : null} />
        {on ? null : <Inspector p={p} />}
      </Street>
    );
  }
  /* 'fix' and 'send': the same stop, the same four. This time you lean in at the front door and ask the driver for one
     child extra. The reader says 1 voksen + 1 barn; then all four step on and the bus leaves. */
  const fixStart = S.fix.start;
  const lean = id === 'fix' ? E.out(seg(t, CUE.addKid - 0.2, CUE.addKid + 0.25)) * (1 - E.inOut(seg(t, CUE.hopOn2 - 0.25, CUE.hopOn2))) : 0;
  const open = id === 'send' ? 1 - E.inOut(seg(t, CUE.doors3, CUE.doors3 + 0.3)) : 1;
  const dt = Math.max(0, t - CUE.go); const x = id === 'send' ? 1.6 * dt * dt + 0.2 * dt : 0;
  const figs = FAMILY.map((_, i) => {
    const near: P3 = i === 0 ? [0.3, WALK_Y, 1.0] : WAIT[i];
    const go = CUE.hopOn2 + i * 0.2; const p = walk(t, go, go + 0.8, [near, ...DOOR], 3, 0.18, Math.PI * 0.85);
    const before = t < go;
    const pose: Pose = before ? { x: near[0] - lean * 0.12, y: WALK_Y + (i ? Math.max(0, Math.sin(t * (7 + i) + i)) * 0.04 : 0), z: near[2] - lean * 0.25, turn: i === 0 ? Math.PI * 0.85 : -0.5, leanX: i === 0 ? -lean * 0.22 : 0 } : p;
    const inBus = !before && seg(t, go, go + 0.8) > 0.55;
    return { i, pose, inBus };
  });
  void fixStart;
  return (
    <Street tex={tex} stopX={0}>
      <Bus tex={tex} x={x} driver sign={sign} open={open} roll={x / 0.5} lean={id === 'send' ? -ring(t, CUE.go, 0.006, 1.6, 3) : 0}
        inside={<>{figs.filter((f) => f.inBus).map((f) => <Fig key={f.i} who={f.i} p={{ ...f.pose, x: f.pose.x }} />)}</>} />
      {figs.filter((f) => !f.inBus).map((f) => <Fig key={f.i} who={f.i} p={f.pose} />)}
      {id === 'fix' && t > CUE.okScreen ? <pointLight position={[0.2, 1.6, 0.6]} color={C.win} intensity={pulse(t, CUE.okScreen, 0.7) * 4} distance={4} decay={1.5} /> : null}
    </Street>
  );
};

/* ---------------------------------------------------------------- the card reader (inside, by the front door) */
const TapShot: React.FC<{ tex: Tex; t: number }> = ({ tex, t }) => {
  const k = seg(t, S.tap.start, CUE.cardTap); const e = E.out(k);
  const away = E.in(seg(t, CUE.oneAdult + 0.35, S.tap.end));
  const ok = t >= CUE.cardTap;
  /* the card comes in from your side, touches the reader, and goes again */
  const cp: V3 = [lerp(-0.5, TAP_AT[0] + 0.044, e) + away * 0.3, lerp(1.32, 1.47, e) - away * 0.15, lerp(-0.61, TAP_AT[2] + 0.08, e) - away * 0.15];
  const tap = ok ? ring(t, CUE.cardTap, 0.01, 8, 12) : 0;
  /* the children pass behind on their way to the back */
  const kids = [1, 2, 3].map((i) => {
    const go = S.tap.start + 0.5 + (i - 1) * 0.28; return walk(t, go, go + 1.7, [[0.0, BUS.floor, -0.6], [-0.7, BUS.floor, -1.35], [-3.4, BUS.floor, -1.3]], 6, 0.12, -Math.PI / 2);
  });
  return (
    <Street tex={tex} stopX={0}>
      <Bus tex={tex} x={0} driver sign={tex.signs['14']} open={1}
        inside={<>
          <Reader x={TAP_AT[0]} z={TAP_AT[2]} y={BUS.floor} turn={0.5} screen={ok ? tex.reader.one : tex.reader.idle} ring={ok ? C.win : undefined} ringPower={ok ? 1.4 + pulse(t, CUE.cardTap, 0.5) * 2 : 1.2} lit={1 + (ok ? pulse(t, CUE.oneAdult, 0.4) * 0.5 : 0)} />
          <Card map={tex.card} w={0.0856 * 1.4} h={0.054 * 1.4} thick={0.002} p={[cp[0], cp[1] + tap, cp[2]]} r={[-0.3, 0.5 + (1 - e) * 0.5, 0.05 - (1 - e) * 0.35]} emissive={0.05} />
          {kids.map((p, n) => (seg(t, S.tap.start + 0.5 + n * 0.28, S.tap.start + 2.2 + n * 0.28) > 0 ? <Fig key={n} who={n + 1} p={p} /> : null))}
          {ok ? <pointLight position={[TAP_AT[0] + 0.15, 1.5, TAP_AT[2] + 0.3]} color={C.win} intensity={pulse(t, CUE.cardTap, 0.6) * 1.6} distance={1.6} decay={1.5} /> : null}
        </>} />
    </Street>
  );
};

/* ---------------------------------------------------------------- the back bench */
export const SLIP_LAP: V3 = [BENCH.x + 0.36, BENCH.y + 0.42, BENCH.z[0] - 0.04];   // on your lap, in world coordinates (the bus stands at x = 0)
export const SCANNER: V3 = [-8.04, 1.32, -0.4];
const INSP: Pose = { x: -7.8, z: -0.3, turn: -1.86 };
const BenchShots: React.FC<{ tex: Tex; t: number; id: string }> = ({ tex, t, id }) => {
  const figs: React.ReactNode[] = [];
  let insp: Pose | null = { ...INSP };
  let slip: { p: V3; r: V3; s: number } | null = null;
  if (id === 'hook') {
    /* the stake, before anything else: the slip lands in your lap on "500" */
    FAMILY.forEach((_, i) => { const p = seated(i); figs.push(<Fig key={i} who={i} p={{ ...p, y: p.y! + kidFidget(t, i), squash: i === 0 ? -ring(t, CUE.slipLand, 0.04, 6, 8) : 0 }} />); });
    const k = E.in(seg(t, CUE.slipLand - 0.3, CUE.slipLand));
    const wob = ring(t, CUE.slipLand, 0.08, 7, 9);
    slip = { p: lerp3([SCANNER[0], SCANNER[1] + 0.25, SCANNER[2]], SLIP_LAP, k), r: [-0.35 + (1 - k) * 0.6, Math.PI / 2 - 0.2 + (1 - k) * 0.8, wob], s: 1.5 };
    insp = { ...INSP, turn: INSP.turn! + 0.2, lean: 0.06 * (1 - seg(t, CUE.slipLand, CUE.slipLand + 0.5)) };
  } else if (id === 'think') {
    /* you and the children arrive from the aisle and sit down, one after another; the inspector is not there yet */
    insp = null;
    FAMILY.forEach((_, i) => {
      const go = CUE.sitDown + [0.0, 0.12, 0.24, 0.34][i] - 0.3;
      const from: P3 = [-7.95 + i * 0.1, BUS.floor, -1.27];
      const p = walk(t, go, go + 0.6, [from, [BENCH.x + 0.45, BUS.floor, lerp(-1.27, BENCH.z[i], 0.7)], SEAT(i)], 2, 0.18, Math.PI / 2);
      const land = go + 0.6; const sq = t > land ? ring(t, land, 0.08, 5, 9) : 0;
      figs.push(<Fig key={i} who={i} p={{ ...p, squash: (p.squash ?? 0) + Math.max(0, sq), y: p.y! + (t > land + 0.3 ? kidFidget(t, i) : 0) }} />);
    });
  } else {
    FAMILY.forEach((_, i) => {
      const p = seated(i);
      const red = id === 'rule' && i === 3 ? ring(t, CUE.cKid3, 0.06, 6, 7) : 0;
      const look = id === 'rule' ? (i === 0 ? 0 : -0.25 * E.inOut(seg(t, CUE.cKid3, CUE.cKid3 + 0.4))) : 0;
      figs.push(<Fig key={i} who={i} p={{ ...p, y: p.y! + kidFidget(t, i) * (id === 'pay' ? 0.4 : 1), squash: red, turn: p.turn! + look * (i === 3 ? 0 : 1) }} />);
    });
    if (id === 'slip') {
      /* the scanner prints; the slip hangs over the third child, then goes to YOU */
      const out = E.out(seg(t, CUE.print, CUE.print + 0.45));
      const over: V3 = [BENCH.x + 0.7, 2.05, BENCH.z[3] + 0.1];
      const k1 = E.inOut(seg(t, CUE.print + 0.45, CUE.print + 0.9));
      const k2 = E.inOut(seg(t, CUE.slipToYou - 0.05, CUE.slipToYou + 0.45));
      const from: V3 = [SCANNER[0] - 0.05, SCANNER[1] + 0.05 + out * 0.08, SCANNER[2]];
      const a = lerp3(from, over, k1); const p = lerp3(a, SLIP_LAP, k2);
      const arc = Math.sin(k2 * Math.PI) * 0.25;
      slip = out > 0 ? { p: [p[0], p[1] + arc, p[2]], r: [lerp(0, -0.35, k2), Math.PI / 2 - 0.2, ring(t, CUE.slipToYou + 0.45, 0.08, 7, 9)], s: lerp(0.4, 1.5, Math.max(out * 0.5, k1)) } : null;
      insp = { ...INSP, turn: INSP.turn! + lerp(-0.25, 0.2, k2), lean: pulse(t, CUE.print, 0.4) * 0.05 };
    } else if (id === 'pay') {
      /* you hold up your card; the inspector shakes his head */
      slip = { p: SLIP_LAP, r: [-0.35, Math.PI / 2 - 0.2, 0], s: 1.5 };
      insp = { ...INSP, turn: INSP.turn! + 0.15 + Math.sin(Math.max(0, t - CUE.no) * 22) * 0.22 * Math.exp(-Math.max(0, t - CUE.no) * 2.4) * (t > CUE.no ? 1 : 0) };
    } else {
      insp = { ...INSP, turn: INSP.turn! + lerp(0.2, -0.3, E.inOut(seg(t, CUE.cAdult - 0.2, CUE.cKid3))) };   // 'rule': he looks along the row as it is counted
    }
  }
  const cardUp = id === 'pay' ? E.back(seg(t, CUE.cardUp, CUE.cardUp + 0.4)) : 0;
  const shake = id === 'pay' && t > CUE.no ? ring(t, CUE.no, 0.02, 5, 4) : 0;
  return (
    <Street tex={tex} stopX={0}>
      <Bus tex={tex} x={0} driver sign={tex.signs['14']} open={id === 'think' ? 1 : 0}
        inside={<>
          {figs}
          {insp ? <Inspector p={insp} /> : null}
          {slip ? <Card map={tex.slip} w={0.15 * slip.s} h={0.21 * slip.s} thick={0.002} p={slip.p} r={slip.r} emissive={0.04} /> : null}
          {cardUp > 0.01 ? <Card map={tex.card} w={0.0856 * 2.2} h={0.054 * 2.2} thick={0.002} p={[BENCH.x + 0.5, 1.45 + cardUp * 0.5 + shake, BENCH.z[0] - 0.3]} r={[0, Math.PI / 2 - 0.15, 0.08]} emissive={0.08} /> : null}
          {id === 'rule' && t > CUE.cKid3 ? <pointLight position={[BENCH.x + 0.6, 2.0, BENCH.z[3]]} color={C.lose} intensity={pulse(t, CUE.cKid3, 0.8) * 2.2} distance={2.2} decay={1.5} /> : null}
        </>} />
    </Street>
  );
};

/* ---------------------------------------------------------------- the desk: the slip, your complaint, the stamp */
export const DESK_SLIP: V3 = [-0.06, 0.006, -0.06], DESK_LETTER: V3 = [0.08, 0.004, -0.03];
const DeskShots: React.FC<{ tex: Tex; t: number; id: string }> = ({ tex, t, id }) => {
  const lk = id === 'klage' ? E.out5(seg(t, CUE.letter, CUE.letter + 0.45)) : 1;
  const st = id === 'lose' ? seg(t, CUE.stamp - 0.1, CUE.stamp) : 0;
  const red = id === 'lose' ? pulse(t, CUE.stamp, 0.6) * 1.6 : 0;
  return (
    <Desk tex={tex} red={red} lamp={16}>
      <Card map={tex.slip} w={0.15} h={0.21} thick={0.003} p={DESK_SLIP} r={[-Math.PI / 2, 0, 0.06 + ring(t, CUE.stamp, 0.02, 9, 12)]} emissive={0.07} />
      <Card map={tex.letter} w={0.15} h={0.21} thick={0.003} p={[DESK_LETTER[0] + (1 - lk) * 0.35, DESK_LETTER[1], DESK_LETTER[2] + (1 - lk) * 0.12]} r={[-Math.PI / 2, 0, -0.07 - (1 - lk) * 0.5]} emissive={0.07} />
      {st > 0 ? <Decal map={tex.staar} w={0.15} h={0.042} p={[DESK_SLIP[0], 0.012 + (1 - E.in(st)) * 0.3, DESK_SLIP[2] + 0.02]} r={[-Math.PI / 2, 0, 0.16]} sx={lerp(2.2, 1, E.in(st))} sy={lerp(2.2, 1, E.in(st))} o={clamp(st * 2)} /> : null}
      <Glow tex={tex} p={[DESK_SLIP[0], 0.02, DESK_SLIP[2]]} size={0.5} color={st > 0 ? C.lose : C.signal} o={0.08 + red * 0.1} />
    </Desk>
  );
};

const SET: Record<string, 'street' | 'tap' | 'bench' | 'desk'> = { hook: 'bench', board: 'street', tap: 'tap', think: 'bench', ctrl: 'street', rule: 'bench', slip: 'bench', pay: 'bench', klage: 'desk', lose: 'desk', fix: 'street', send: 'street' };
export const Story: React.FC<{ tex: Tex }> = ({ tex }) => {
  const t = useCurrentFrame() / FPS;
  const id = shotAt(t).id; const set = SET[id];
  return (
    <>
      <Cam t={t} />
      <ClipInterior keepBelow={set === 'bench' ? CLIP_X : set === 'tap' ? -0.8 : null} />
      {set === 'bench' ? <BenchShots tex={tex} t={t} id={id} /> : set === 'tap' ? <TapShot tex={tex} t={t} /> : set === 'desk' ? <DeskShots tex={tex} t={t} id={id} /> : <StreetShots tex={tex} t={t} id={id} />}
    </>
  );
};
