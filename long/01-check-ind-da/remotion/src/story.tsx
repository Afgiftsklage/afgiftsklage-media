/* The story: a camera (camAt) and what the actors do at time t, shot by shot.
   Times come from timeline.json (tools/timeline.py), which is built from the edited voice.
   A shot's layout is 'main' (one picture), 'tri' (three panels: bus | tog | metro) or 'cmp' (two columns).
   Each panel is its own canvas showing the same moment in its own set: `view` says which one. */
import React from 'react';
import * as THREE from 'three';
import { useThree } from '@react-three/fiber';
import { useCurrentFrame } from 'remotion';
import { C, CUE, E, FPS, S, drift, hop, lerp, lerp3, seg, shotAt } from './lib';
import { BUS, Bus, Card, Crowd, Desk, Glow, Street, WALK_Y } from './parts';
import { MetroStation, TrainStation } from './sets';
import { Person, Phone as KitPhone, Reader } from './kit';
import type { Tex } from './tex';

type V3 = [number, number, number];
export type View = 'main' | 'bus' | 'train' | 'metro' | 'L' | 'R';
export type Mode = 'bus' | 'train' | 'metro';
export type CamState = { p: V3; l: V3; fov: number; roll: number };
const mix = (a: CamState, b: CamState, k: number): CamState => ({ p: lerp3(a.p, b.p, k), l: lerp3(a.l, b.l, k), fov: lerp(a.fov, b.fov, k), roll: lerp(a.roll, b.roll, k) });
const cs = (p: V3, l: V3, fov = 30, roll = 0): CamState => ({ p, l, fov, roll });

/* wide (16:9) and tall (one third of the frame) views of the three boarding places: the doorway is at x = 0 in all of them */
const WIDE: Record<Mode, [CamState, CamState]> = {
  bus: [cs([5.6, 1.72, 8.2], [-1.5, 1.6, -0.4], 33), cs([5.0, 1.68, 7.5], [-1.3, 1.6, -0.4], 33)],
  train: [cs([6.4, 1.75, 7.6], [-1.6, 1.5, -0.6], 34), cs([5.8, 1.7, 7.0], [-1.4, 1.5, -0.6], 34)],
  metro: [cs([6.0, 1.7, 6.6], [-1.6, 1.45, -0.6], 36), cs([5.4, 1.66, 6.1], [-1.4, 1.45, -0.6], 36)],
};
const TALL: Record<Mode, [CamState, CamState]> = {
  bus: [cs([2.6, 1.75, 8.6], [0.45, 1.7, 0], 40), cs([2.4, 1.72, 8.1], [0.45, 1.7, 0], 40)],
  train: [cs([2.8, 1.7, 8.0], [0.45, 1.55, -0.3], 40), cs([2.6, 1.67, 7.5], [0.45, 1.55, -0.3], 40)],
  metro: [cs([2.8, 1.65, 7.4], [0.45, 1.5, -0.3], 42), cs([2.6, 1.62, 6.9], [0.45, 1.5, -0.3], 42)],
};
const RIDE: [CamState, CamState] = [cs([6.6, 1.9, 8.6], [-0.6, 1.5, -0.4], 34), cs([6.0, 1.85, 8.0], [-0.5, 1.5, -0.4], 34)];
const DOOR: [CamState, CamState] = [cs([2.9, 1.62, 5.6], [0.45, 1.4, -0.4], 34), cs([2.6, 1.6, 5.2], [0.45, 1.4, -0.4], 34)];
const STAGE: [CamState, CamState] = [cs([0, 0.74, 2.75], [0, 0.66, 0], 30), cs([0.05, 0.72, 2.6], [0, 0.66, 0], 30)];
const FIELD: [CamState, CamState] = [cs([0, 12.5, 13.2], [0, 0, -1.4], 42), cs([0, 11.6, 12.4], [0, 0, -1.4], 42)];
const CMPL: [CamState, CamState] = [cs([2.5, 1.62, 6.6], [0.35, 1.4, -0.4], 36), cs([2.3, 1.6, 6.2], [0.35, 1.4, -0.4], 36)];
const CMPR: [CamState, CamState] = [cs([3.4, 1.62, 7.4], [0.7, 1.35, 0], 38), cs([3.2, 1.6, 7.0], [0.7, 1.35, 0], 38)];
const TRAINW: [CamState, CamState] = [cs([7.2, 1.9, 8.4], [-1.6, 1.5, -0.6], 34), cs([6.4, 1.8, 7.6], [-1.4, 1.5, -0.6], 34)];
const TIPS: [CamState, CamState] = [cs([-1.0, 1.72, 3.7], [0.0, 1.5, -0.6], 32), cs([-0.9, 1.7, 3.3], [0.0, 1.5, -0.6], 32)];
const BY: Record<string, [CamState, CamState]> = {
  hook: WIDE.bus, tr1: WIDE.train, me1: WIDE.metro, no2a: DOOR, no2b: RIDE, yes2: WIDE.bus, caseA: RIDE, caseB: RIDE, caseC: RIDE, case1: RIDE, caseD: DOOR,
  field3: FIELD, field4: FIELD, field5: FIELD, field6: FIELD, field7: FIELD, field8: FIELD, field10: FIELD,
  late4: DOOR, won4: DOOR, lost4: DOOR, tips4: TIPS, glemt8: TRAINW, bus11: WIDE.bus,
};
/* over the shoulder, like in the Reels: the camera stands behind you and looks at the phone in your hand, the vehicle beyond */
const OTSID: Record<string, Mode> = { tr1: 'train', me1: 'metro', yes2: 'bus', glemt8: 'train' };
const ots = (m: Mode): [CamState, CamState] => { const [x, y, z] = PATH[m][0]; return [cs([x + 0.95, y + 1.86, z + 1.9], [x + 0.1, y + 1.18, z - 1.0], 40), cs([x + 0.82, y + 1.78, z + 1.55], [x + 0.1, y + 1.18, z - 1.0], 40)]; };
/* close on the card reader's screen inside the bus door */
const ZOOMR = cs([-0.45, 1.74, 2.0], [0.42, 1.7, -0.2], 15);
/* which set a view shows during a shot */
export const modeOf = (id: string, view: View): Mode | null => {
  if (view === 'bus' || view === 'train' || view === 'metro') return view;
  if (id === 'tr1') return 'train'; if (id === 'me1') return 'metro';
  return null;
};
export const camAt = (t: number, view: View = 'main'): CamState => {
  const sh = shotAt(t); const k = seg(t, sh.start, sh.end); let c: CamState;
  const m = modeOf(sh.id, view);
  const e = sh.end - sh.start < 3 ? k : E.out(k);
  if (view === 'L') c = mix(CMPL[0], CMPL[1], e);
  else if (view === 'R') c = mix(CMPR[0], CMPR[1], e);
  else if (view !== 'main' && m) c = mix(TALL[m][0], TALL[m][1], e);
  else { const pair = OTSID[sh.id] ? ots(OTSID[sh.id]) : BY[sh.id] ?? STAGE; c = mix(pair[0], pair[1], e); }
  if (view === 'main' && sh.id === 'won4') c = mix(c, ZOOMR, E.inOut(seg(t, CUE.err4 - 0.25, CUE.err4 + 0.45)) - E.inOut(seg(t, CUE.app4 - 0.5, CUE.app4 + 0.2)));
  if (view === 'main' && sh.id === 'lost4') c = mix(c, ZOOMR, E.inOut(seg(t, CUE.start4 - 0.35, CUE.start4 + 0.35)) - E.inOut(seg(t, CUE.logOk4 - 0.3, CUE.logOk4 + 0.4)));
  c.p = [c.p[0] + drift(t, 1, 0.012), c.p[1] + drift(t, 2, 0.008), c.p[2] + drift(t, 3, 0.012)];
  c.roll += drift(t, 4, 0.002);
  return c;
};
const applyCam = (cam: THREE.PerspectiveCamera, c: CamState) => {
  cam.position.set(...c.p); cam.up.set(0, 1, 0); cam.lookAt(...c.l); cam.rotateZ(c.roll);
  cam.fov = c.fov; cam.near = 0.05; cam.far = 200; cam.updateProjectionMatrix(); cam.updateMatrixWorld();
};
const Cam: React.FC<{ t: number; view: View }> = ({ t, view }) => {
  const camera = useThree((s) => s.camera) as THREE.PerspectiveCamera;
  React.useLayoutEffect(() => { applyCam(camera, camAt(t, view)); });
  return null;
};

/* ---------------------------------------------------------------- boarding, the same move in all three places
   From where you wait, to the edge, into the doorway, then inside. go = when the first hop starts. */
const PATH: Record<Mode, V3[]> = {
  bus: [[0.5, WALK_Y, 1.6], [0.05, WALK_Y, 0.85], [0, BUS.floor, -0.5], [-0.3, BUS.floor, -1.2]],
  train: [[0.5, 0, 1.7], [0.1, 0, 0.5], [0, 0.06, -0.75], [-0.3, 0.06, -1.5]],
  metro: [[0.5, 0, 1.7], [0.1, 0, 0.5], [0, 0.06, -0.7], [-0.3, 0.06, -1.4]],
};
const stepOn = (mode: Mode, t: number, go: number, dur = 0.75) => {
  const k = Number.isFinite(go) ? seg(t, go, go + dur) : 0; const e = E.inOut(k); const pts = PATH[mode];   // go = Infinity: you wait (seg would give NaN and hide you)
  const cut = [0, 0.45, 0.8, 1]; let n = 0; while (n < 2 && e > cut[n + 1]) n++;
  const f = (e - cut[n]) / (cut[n + 1] - cut[n]);
  const h = k > 0 && k < 1 ? hop(t, go, go + dur, 3) : 0;
  return { x: lerp(pts[n][0], pts[n + 1][0], f), y: lerp(pts[n][1], pts[n + 1][1], f) + h * 0.2, z: lerp(pts[n][2], pts[n + 1][2], f), squash: k > 0 && k < 1 ? (1 - h) * 0.07 : 0, leanX: k > 0 && k < 1 ? -0.14 : 0, k };
};
/* a figure standing on something at height y0 (the kit figure keeps its shadow at y = 0 of its own group) */
export const Fig: React.FC<{ x: number; y0: number; z: number; hopY?: number } & Omit<React.ComponentProps<typeof Person>, 'x' | 'y' | 'z'>> = ({ x, y0, z, hopY = 0, ...rest }) => (
  <group position={[0, y0, 0]}><Person x={x} z={z} y={hopY} {...rest} /></group>
);
const YOU = { color: C.you, wear: ['backpack'] as any, colors: { backpack: '#2b3e52' } };
/* One boarding place with you in it. go = when you step on (Infinity = you wait); screen = what the phone beside you shows;
   pop = a time when the phone gives a little jump (the swipe lands). */
/* the arm that holds the phone in the over-the-shoulder shots (Mads 2 Dec: the phone must look held, not floating) */
const HoldArm: React.FC<{ from: V3; to: V3; color: string }> = ({ from, to, color }) => {
  const a = new THREE.Vector3(...from), b = new THREE.Vector3(...to); const d = b.clone().sub(a); const len = d.length();
  const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.clone().normalize());
  const mid = a.clone().add(b).multiplyScalar(0.5);
  return (
    <group>
      <mesh position={mid} quaternion={q} castShadow><capsuleGeometry args={[0.075, len, 6, 14]} /><meshStandardMaterial color={color} roughness={0.55} /></mesh>
      <mesh position={[to[0], to[1], to[2]]} scale={[1.25, 0.9, 0.7]} castShadow><sphereGeometry args={[0.115, 20, 14]} /><meshStandardMaterial color={color} roughness={0.55} /></mesh>
      <mesh position={[to[0] - 0.13, to[1] + 0.09, to[2] + 0.05]} rotation={[0, 0, -0.5]} castShadow><capsuleGeometry args={[0.04, 0.12, 4, 10]} /><meshStandardMaterial color={color} roughness={0.55} /></mesh>
    </group>);
};
export const Board: React.FC<{ tex: Tex; t: number; mode: Mode; go?: number; screen: THREE.Texture | null; pop?: number; others?: boolean; doors?: number; phone?: number; prop?: React.ReactNode; tall?: boolean; ots?: boolean }> =
  ({ tex, t, mode, go = Infinity, screen, pop = -9, others = true, doors = 1, phone = 7.5, prop, tall, ots }) => {
    const m = stepOn(mode, t, go - 0.3);
    const you = <Fig x={m.x} z={m.z} y0={m.y} {...YOU} leanX={m.leanX} squash={m.squash} turn={Math.PI} />;
    const j = 1 + 0.12 * Math.max(0, Math.sin(seg(t, pop, pop + 0.3) * Math.PI));
    const gy = mode === 'bus' ? WALK_Y : 0;
    const p0 = PATH[mode][0];
    const ph = prop ?? (ots ? <><KitPhone p={[m.x + 0.6, m.y + 1.3, m.z + 0.25]} r={[-0.2, 0.28, 0.03]} s={4.4 * j} screen={screen} /><HoldArm from={[m.x + 0.3, m.y + 0.98, m.z + 0.05]} to={[m.x + 0.63, m.y + 0.96, m.z + 0.3]} color={C.you} /></> : tall ? <KitPhone p={[p0[0] + 0.72, p0[1] + 1.95, p0[2] + 1.6]} r={[-0.05, 0.3, 0.04]} s={6.6 * j} screen={screen} /> : <KitPhone p={[p0[0] + 0.95, p0[1] + 1.3, p0[2] + 0.45]} r={[-0.05, 0.42, 0.05]} s={phone * j} screen={screen} />);
    const crowd = others ? (
      <>
        <Fig x={-3.3} z={2.5} y0={gy} color={C.p2} wear={['scarf']} turn={-0.5} />
        <Fig x={-5.4} z={3.0} y0={gy} color={C.p3} wear={['headphones']} turn={0.3} />
        {mode !== 'bus' ? <Fig x={-7.6} z={3.6} y0={gy} color={C.p4} wear={['bag']} turn={0.9} /> : null}
      </>
    ) : null;
    if (mode === 'bus') return (
      <Street tex={tex} stopX={0} lightAt={[0, 0, 0]}>
        <Bus tex={tex} x={0} driver sign={tex.signs.Centrum} open={doors} inside={m.k >= 0.8 ? you : null} />
        {m.k < 0.8 ? you : null}{crowd}{ph}
      </Street>
    );
    const St = mode === 'train' ? TrainStation : MetroStation;
    return <St tex={tex} doors={doors}>{you}{crowd}{ph}</St>;
  };

/* ---------------------------------------------------------------- the dark stage: a desk in a dark room, for props and numbers */
const Stage: React.FC<{ tex: Tex; t: number; red?: number; children?: React.ReactNode }> = ({ tex, t, red = 0, children }) => (
  <Desk tex={tex} red={red} lamp={46}>
    <Glow tex={tex} p={[-2.4 + drift(t, 7, 0.2), 1.1, -2.2]} size={5} color={C.cool} o={0.07} />
    <Glow tex={tex} p={[2.6 + drift(t, 8, 0.2), 0.9, -2.6]} size={5.5} color={C.signal} o={0.05} />
    {children}
  </Desk>
);
/* a big phone standing on the desk, left of centre; the numbers go to its right */
const PhoneStage: React.FC<{ tex: Tex; t: number; screen: THREE.Texture | null; pop?: number; lit?: number; red?: number; x?: number }> = ({ tex, t, screen, pop = -9, lit = 1, red = 0, x = -0.76 }) => {
  const j = 1 + 0.08 * Math.max(0, Math.sin(seg(t, pop, pop + 0.3) * Math.PI));
  return (
    <Stage tex={tex} t={t} red={red}>
      <KitPhone p={[x, 0.66, 0]} r={[-0.06, 0.32 + drift(t, 5, 0.02), 0.02]} s={8.4 * j} screen={screen} lit={lit} />
      <Glow tex={tex} p={[x, 0.7, -0.3]} size={2.6} color={red > 0.5 ? C.lose : C.cool} o={0.12 * lit} />
    </Stage>
  );
};
const CardStage: React.FC<{ tex: Tex; t: number; map: THREE.Texture; dim?: number }> = ({ tex, t, map, dim = 0 }) => (
  <Stage tex={tex} t={t}>
    <Card map={map} w={0.95} h={0.6} p={[-0.74, 0.66 + drift(t, 3, 0.01), 0]} r={[-0.1, 0.3 + drift(t, 5, 0.02), 0.04]} thick={0.012} emissive={0.25 * (1 - dim)} />
    <Glow tex={tex} p={[-0.74, 0.7, -0.3]} size={2.6} color={C.cool} o={0.1} />
  </Stage>
);
/* four slips fall onto the desk and stand in a row */
const SlipStage: React.FC<{ tex: Tex; t: number; t0: number }> = ({ tex, t, t0 }) => (
  <Stage tex={tex} t={t} red={0.3}>
    {[0, 1, 2, 3].map((i) => { const k = E.bounce(seg(t, t0 + i * 0.22, t0 + i * 0.22 + 0.6)); return <Card key={i} map={tex.slip} w={0.5} h={0.7} p={[-1.02 + i * 0.68, 0.5 + (1 - k) * 2.2, 0.1 - Math.abs(i - 1.5) * 0.08]} r={[-0.12, (1.5 - i) * 0.1, (i % 2 ? -1 : 1) * 0.03]} emissive={0.3} />; })}
  </Stage>
);

/* ---------------------------------------------------------------- the bus drives: the camera rides along
   t0 = when it pulls away. The stop slides back; the phone floats beside the bus so its screen can be read. */
const Ride: React.FC<{ tex: Tex; t: number; t0: number; sign: THREE.Texture; screen: THREE.Texture | null; pop?: number; you?: React.ReactNode; out?: React.ReactNode; open?: number }> = ({ tex, t, t0, sign, screen, pop = -9, you, out, open = 0 }) => {
  const dt = Math.max(0, t - t0); const d = dt < 2.4 ? 0.9 * dt * dt : 0.9 * 5.76 + 4.32 * (dt - 2.4);
  const j = 1 + 0.12 * Math.max(0, Math.sin(seg(t, pop, pop + 0.3) * Math.PI));
  return (
    <Street tex={tex} ox={d} stopX={0} lightAt={[0, 0, 0]}>
      <Bus tex={tex} x={0} driver sign={sign} open={open} roll={d / 0.5} lean={dt > 0 && dt < 1.2 ? -0.012 * Math.sin((dt / 1.2) * Math.PI) : 0} inside={you} />
      {out}
      <KitPhone p={[2.5, 1.75, 2.6]} r={[-0.05, 0.5, 0.03]} s={9 * j} screen={screen} />
    </Street>
  );
};
/* the bus stands at the stop with its front door open and a card reader just inside it */
const ReaderBus: React.FC<{ tex: Tex; t: number; rscreen: THREE.Texture; ring: string; fig: V3; tap?: number; extra?: React.ReactNode; phone?: THREE.Texture | null; pop?: number; figTurn?: number; phoneAt?: V3; phoneS?: number }> = ({ tex, t, rscreen, ring, fig, tap = -9, extra, phone, pop = -9, figTurn = Math.PI * 0.75, phoneAt = [1.7, 1.55, 1.5], phoneS = 6.2 }) => {
  const lean = -0.22 * Math.max(0, Math.sin(seg(t, tap - 0.25, tap + 0.35) * Math.PI));
  const j = 1 + 0.12 * Math.max(0, Math.sin(seg(t, pop, pop + 0.3) * Math.PI));
  return (
    <Street tex={tex} stopX={0} lightAt={[0, 0, 0]}>
      <Bus tex={tex} x={0} driver sign={tex.signs['12']} open={1} inside={
        <>
          <Reader x={0.32} y={BUS.floor} z={-0.2} turn={0.25} screen={rscreen} ring={ring} ringPower={2.4} s={1.15} />
          <Fig x={fig[0]} y0={fig[1]} z={fig[2]} {...YOU} turn={figTurn} lean={lean} />
          {extra}
        </>} />
      {phone !== undefined ? <KitPhone p={phoneAt} r={[-0.05, phoneAt[0] > 1 ? 0.45 : -0.2, 0.03]} s={phoneS * j} screen={phone} /> : null}
    </Street>
  );
};

/* ---------------------------------------------------------------- the 216 decisions
   Each reason group is a band of neighbours (column by column), the same place in every chapter. */
export const FG = { late: [0, 63], mobil: [63, 92], exp: [92, 114], show: [114, 129], zone: [129, 143], card: [143, 154], other: [154, 216] } as const;
const LATE_CANCELLED = 31;                        // 25-0353: cancelled because Movia could not reopen the case, not on the seconds
const LATE_METRO = [3, 8, 14, 19, 22, 27, 35, 40, 46, 51, 56, 60];   // 12 of the 63 are Metro cases (which figures is arbitrary)
const SHOW_REDUCED = [118, 124];                  // 25-0405 FynBus, 25-0119 Metro: reduced to 125 kr.
const OTHER_CANCELLED = [170, 190];               // 26-0012 Movia (reader), 25-0127 Midttrafik (procedure)
const DIM = '#3a4650', LIT = '#f4f0e6', AMBER = '#ffab2e';
const inG = (i: number, g: readonly [number, number]) => i >= g[0] && i < g[1];
const fieldLook = (id: string, t: number) => (i: number) => {
  let color = DIM, y = 0, scale = 1, glow = 0;
  const wave = (t0: number, g: readonly [number, number]) => { const k = seg(t, t0 + (i - g[0]) * 0.012, t0 + (i - g[0]) * 0.012 + 0.35); return { k, h: k > 0 && k < 1 ? Math.sin(k * Math.PI) * 0.5 : 0 }; };
  const group = (g: readonly [number, number], tLit: number, tRed: number, special?: (i: number) => string | null) => {
    if (!inG(i, g)) return;
    const a = wave(tLit, g); if (a.k > 0) { color = LIT; y = a.h; scale = 1.08; glow = 0.6; }
    const b = wave(tRed, g); if (b.k > 0) { color = special?.(i) ?? C.lose; y = Math.max(y, b.h * 0.6); glow = 0.8; }
  };
  switch (id) {
    case 'field3':
      group(FG.late, CUE.f63, CUE.f62, (n) => (n === LATE_CANCELLED ? C.win : null));
      if (t > CUE.fMetro && LATE_METRO.includes(i)) { const k = seg(t, CUE.fMetro, CUE.fMetro + 0.4); scale = 1.08 + 0.3 * E.back(k); y = 0.5 * Math.sin(k * Math.PI); color = '#ff7a66'; glow = 1.6; }
      break;
    case 'field4': group(FG.card, CUE.f11, CUE.f11red); break;
    case 'field5': group(FG.mobil, CUE.f29, CUE.f29red); break;
    case 'field6': group(FG.show, CUE.f15, CUE.f2, (n) => (SHOW_REDUCED.includes(n) ? AMBER : null)); if (t > CUE.f2 && SHOW_REDUCED.includes(i)) { scale = 1.35; glow = 1.6; } break;
    case 'field7': group(FG.zone, CUE.f14, CUE.f14red); break;
    case 'field8': group(FG.exp, CUE.f22, CUE.f22red); break;
    case 'field10': {
      const five = [LATE_CANCELLED, ...OTHER_CANCELLED].includes(i) ? C.win : SHOW_REDUCED.includes(i) ? AMBER : null;
      if (five) { const k = seg(t, CUE.f5, CUE.f5 + 0.5); if (k > 0) { color = five; scale = 1 + 0.45 * E.back(k); y = 0.6 * Math.sin(k * Math.PI); glow = 1.8; } }
      else if (inG(i, FG.late)) { const b = wave(CUE.f63b, FG.late); if (b.k > 0) { color = C.lose; y = b.h * 0.5; glow = 0.7; } }
      break;
    }
  }
  return { color, y, scale, glow };
};

export const Story: React.FC<{ tex: Tex; view?: View }> = ({ tex, view = 'main' }) => {
  const t = useCurrentFrame() / FPS;
  const sh = shotAt(t); const id = sh.id;
  const P = tex.phone;
  const idle = { bus: P.idleBus, train: P.idleTog, metro: P.idleMetro };
  const m = view as Mode;
  const inside = (scale = 1, x = -0.3) => <Fig x={x} y0={BUS.floor} z={-1.2} {...YOU} turn={Math.PI} scale={scale} />;
  let scene: React.ReactNode = <Stage tex={tex} t={t} />;
  switch (id) {
    /* ---- 1 Reglen */
    case 'hook': scene = <Board tex={tex} t={t} mode="bus" go={CUE.hopOn} screen={t < CUE.swipe1 ? P.idleBus : P.done} pop={CUE.swipe1} />; break;
    case 'tr1': scene = <Board tex={tex} t={t} mode="train" screen={P.idleTog} ots />; break;
    case 'me1': scene = <Board tex={tex} t={t} mode="metro" screen={P.idleMetro} ots />; break;
    case 'tri1': scene = <Board tex={tex} t={t} mode={m} go={CUE.triHop} screen={t < CUE.triOk ? idle[m] : P.done} pop={CUE.triOk} others={false} tall />; break;
    /* ---- 2 Hvad tæller som "før" */
    case 'no2a': scene = <ReaderBus tex={tex} t={t} rscreen={tex.reader.idle} ring="#2aa6b4" fig={[-0.9, BUS.floor, -1.5]} phone={P.idleBus} />; break;
    case 'no2b': scene = <Ride tex={tex} t={t} t0={sh.start - 2.2} sign={tex.signs.Centrum} screen={P.idleBus} you={inside()} />; break;
    case 'yes2': scene = <Board tex={tex} t={t} mode="bus" screen={t < CUE.ok2 ? P.idleBus : P.done} pop={CUE.ok2} ots />; break;
    /* ---- 3 Sekunderne: four Movia bus cases */
    case 'slips3': scene = <SlipStage tex={tex} t={t} t0={sh.start + 0.5} />; break;
    case 'caseA': {
      const b = stepOn('bus', t, CUE.aOn - 0.3); const you = <Fig x={b.x} z={b.z} y0={b.y} {...YOU} leanX={b.leanX} squash={b.squash} turn={Math.PI} />;
      scene = <Ride tex={tex} t={t} t0={CUE.aGo} sign={tex.signs['7A']} screen={t < CUE.aStop ? P.idle41 : P.done41} pop={CUE.aStop} open={1 - seg(t, CUE.aGo - 0.7, CUE.aGo - 0.25)} you={b.k >= 0.8 ? you : null} out={b.k < 0.8 ? you : null} />; break;
    }
    case 'caseB': scene = <Ride tex={tex} t={t} t0={CUE.bGo} sign={tex.signs['600S']} screen={t < CUE.bStop ? P.idle8 : P.done8} pop={CUE.bStop} open={1 - seg(t, CUE.bGo - 0.7, CUE.bGo - 0.25)} you={inside(0.86)} />; break;
    case 'caseC': case 'case1': {
      const Q = id === 'case1' ? { go: CUE.hGo, run: CUE.hRun, stop: CUE.hStop } : { go: CUE.cGo, run: CUE.cRun, stop: CUE.cStop };
      const on = Q.go - 1.0; const run = seg(t, Q.run, on); const b = stepOn('bus', t, on, 0.6);
      const x = b.k > 0 ? b.x : lerp(-7.5, 0.5, E.lin(run)); const hh = b.k > 0 ? 0 : hop(t, Q.run, on, 7) * 0.16;
      const you = <Fig x={x} z={b.k > 0 ? b.z : 1.6} y0={b.k > 0 ? b.y : WALK_Y} hopY={hh} {...YOU} leanX={b.leanX} lean={b.k > 0 ? 0 : -0.2} squash={b.squash} turn={b.k > 0 ? Math.PI : Math.PI / 2} />;
      scene = <Ride tex={tex} t={t} t0={Q.go} sign={tex.signs['2A']} screen={t < Q.stop ? P.idle4 : P.done4} pop={Q.stop} open={1 - seg(t, Q.go - 0.35, Q.go - 0.05)} you={b.k >= 0.8 ? you : null} out={b.k < 0.8 ? you : null} />; break;
    }
    case 'caseD': {
      const b = stepOn('bus', t, CUE.dOn - 0.3);
      const insp = <Fig x={b.x} z={b.z} y0={b.y} inspector leanX={b.leanX} squash={b.squash} turn={Math.PI} />;
      scene = (
        <Street tex={tex} stopX={0} lightAt={[0, 0, 0]}>
          <Bus tex={tex} x={0} driver sign={tex.signs['12']} open={1} inside={<>{<Fig x={-1.5} y0={BUS.floor} z={-1.6} {...YOU} turn={Math.PI * 0.6} />}{b.k >= 0.8 ? insp : null}</>} />
          {b.k < 0.8 ? insp : null}
          <KitPhone p={[1.75, 1.55, 1.5]} r={[-0.05, 0.45, 0.03]} s={6.2 * (1 + 0.12 * Math.max(0, Math.sin(seg(t, CUE.dStop, CUE.dStop + 0.3) * Math.PI)))} screen={t < CUE.dStop ? P.idleD : P.doneD} />
        </Street>
      ); break;
    }
    case 'field3': case 'field4': case 'field5': case 'field6': case 'field7': case 'field8': case 'field10': scene = <Crowd tex={tex} look={fieldLook(id, t)} />; break;
    case 'slow3': scene = <PhoneStage tex={tex} t={t} screen={P.slow} red={seg(t, CUE.x3, CUE.x3 + 0.3)} />; break;
    /* ---- 4 Basiskort og kortlæseren */
    case 'kort4': scene = <CardStage tex={tex} t={t} map={tex.cards.basis} />; break;
    case 'cmp4':
      if (view === 'L') { const ok = t > CUE.tap4a; scene = <ReaderBus tex={tex} t={t} rscreen={ok ? tex.reader.ok : tex.reader.idle} ring={ok ? C.win : '#2aa6b4'} fig={[-0.3, BUS.floor, -0.6]} tap={CUE.tap4a} />; }
      else { const ok = t > CUE.tap4b; const b = stepOn('metro', t, CUE.tap4b + 0.9);
        scene = <MetroStation tex={tex} reader={ok ? tex.reader.ok : tex.reader.idle} ring={ok ? C.win : '#2aa6b4'}><Fig x={b.k > 0 ? b.x : 0.5} z={b.k > 0 ? b.z : 1.7} y0={b.k > 0 ? b.y : 0} {...YOU} turn={b.k > 0 ? Math.PI : 1.2} lean={-0.2 * Math.max(0, Math.sin(seg(t, CUE.tap4b - 0.25, CUE.tap4b + 0.35) * Math.PI))} leanX={b.leanX} squash={b.squash} /></MetroStation>; }
      break;
    case 'late4': { const k = E.inOut(seg(t, sh.start + 0.2, sh.start + 1.6)); scene = <ReaderBus tex={tex} t={t} rscreen={tex.reader.idle} ring="#2aa6b4" fig={[lerp(-0.2, -1.9, k), BUS.floor, lerp(-0.6, -1.6, k)]} />; break; }
    case 'won4': { const err = t > CUE.err4; scene = <ReaderBus tex={tex} t={t} rscreen={err ? tex.reader.fejl : tex.reader.idle} ring={err ? C.lose : '#2aa6b4'} fig={[-0.3, BUS.floor, -0.6]} tap={CUE.err4 - 0.1} phone={t < CUE.app4 ? P.idleBus : P.done} pop={CUE.app4} />; break; }
    case 'lost4': scene = <ReaderBus tex={tex} t={t} rscreen={tex.reader.starter} ring="#8a949a" fig={[-0.3, BUS.floor, -0.6]} tap={CUE.start4 - 0.2} />; break;
    case 'tips4': {   // the three things you CAN do, shown: another reader, tell the driver, write it down
      const a = E.inOut(seg(t, CUE.tip1 - 0.1, CUE.tip1 + 0.5)), b = E.inOut(seg(t, CUE.tip2 - 0.15, CUE.tip2 + 0.45)); const ok = t > CUE.tip1 + 0.6;
      const x = lerp(lerp(-0.3, -1.15, a), 0.2, b), z = lerp(lerp(-0.6, -0.75, a), -1.15, b);
      scene = <ReaderBus tex={tex} t={t} rscreen={tex.reader.fejl} ring={C.lose} fig={[x, BUS.floor, z]} tap={CUE.tip1 + 0.55} figTurn={lerp(Math.PI * 0.75, Math.PI * 0.42, b)}
        extra={<Reader x={-1.35} y={BUS.floor} z={-0.2} turn={0.25} screen={ok ? tex.reader.ok : tex.reader.idle} ring={ok ? C.win : '#2aa6b4'} ringPower={2.4} s={1.15} />}
        phone={t > CUE.tip3 - 0.1 ? P.note : undefined} pop={CUE.tip3} phoneAt={[0.5, 1.48, 1.3]} phoneS={3.6} />; break;
    }
    /* ---- 5 Mobilbillet */
    case 'buy5': scene = <PhoneStage tex={tex} t={t} screen={P.buying} pop={CUE.buy5} />; break;
    case 'tri5': scene = <Board tex={tex} t={t} mode={m} screen={P.ticket} pop={sh.start + 0.5} others={false} tall />; break;
    case 'land5': scene = <PhoneStage tex={tex} t={t} screen={t < CUE.land5 ? P.buying : P.ticket} pop={CUE.land5} />; break;
    /* ---- 6 Telefonen døde */
    case 'dead6': scene = <PhoneStage tex={tex} t={t} screen={t < CUE.die6 ? P.ticket : P.dead} lit={t < CUE.die6 ? 1 : 0.5} red={seg(t, CUE.die6, CUE.die6 + 0.4)} />; break;
    case 'tri6': scene = <Board tex={tex} t={t} mode={m} screen={P.dead} others={false} tall />; break;
    case 'after6': scene = <PhoneStage tex={tex} t={t} screen={P.ticket} red={seg(t, CUE.x6, CUE.x6 + 0.3)} />; break;
    case 'fyn6': scene = <PhoneStage tex={tex} t={t} screen={t < CUE.paid6 ? P.dead : P.paid} lit={t < CUE.paid6 ? 0.5 : 1} pop={CUE.paid6} />; break;
    /* ---- 7 Zoner */
    case 'tri7': scene = <Board tex={tex} t={t} mode={m} screen={P.zones} others={false} tall />; break;
    /* ---- 8 Pendlerkort */
    case 'pend8': scene = <CardStage tex={tex} t={t} map={tex.cards.pendler} />; break;
    case 'tri8': scene = <Board tex={tex} t={t} mode={m} screen={P.pendler} others={false} tall />; break;
    case 'glemt8': scene = <Board tex={tex} t={t} mode="train" screen={P.lock} ots />; break;
    case 'exp8': scene = <CardStage tex={tex} t={t} map={tex.cards.pendler} dim={seg(t, CUE.exp8, CUE.exp8 + 0.4)} />; break;
    /* ---- 10 Kan du klage? */
    case 'tri10': scene = <Board tex={tex} t={t} mode={m} screen={null} others={false} tall prop={<Card map={tex.slip} w={0.62} h={0.87} p={[1.45, (m === 'bus' ? WALK_Y : 0) + 1.3, 2.1]} r={[-0.05, 0.42, 0.04]} emissive={0.15} />} />; break;
    /* ---- 11 Det vigtigste */
    case 'tri11': scene = <Board tex={tex} t={t} mode={m} go={CUE.endHop} screen={t < CUE.endOk ? idle[m] : P.done} pop={CUE.endOk} others={false} tall />; break;
    case 'bus11': scene = <Ride tex={tex} t={t} t0={CUE.endGo} sign={tex.signs.Centrum} screen={P.done} open={1 - seg(t, CUE.endGo - 0.6, CUE.endGo - 0.15)} you={inside()} />; break;
  }
  return (<><Cam t={t} view={view} />{scene}</>);
};
