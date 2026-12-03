/* The story: 15 shots on four sets. Each shot is a camera (camAt) and what the actors do at time t.
   Times come from timeline.json (tools/timeline.py); nothing here has a number of seconds that the voice decides.
   Sets: home (daylight, the card on the desk), the platform at Aalborg St. with the train (asset kit), inside the
   train (asset kit car with fields running past), the dark desk (the glow look: fine, letters, reminders, verdict). */
import React from 'react';
import * as THREE from 'three';
import { useThree } from '@react-three/fiber';
import { useCurrentFrame } from 'remotion';
import { C, CUE, E, FPS, S, clamp, drift, hop, lerp, lerp3, pulse, ring, rnd, seg, shotAt, tw } from './lib';
import { Box, Card, DESK_Y, Decal, Desk, Glow, Home, Machine, TravelCard, Wallet } from './parts';
import { DayLight, KitEnv, Person, Phone, Platform, RAIL, RailCar, Trainset, lineSign, stationSign } from './kit';
import type { Tex } from './tex';

type V3 = [number, number, number];
export type CamState = { p: V3; l: V3; fov: number; roll: number };
const mix = (a: CamState, b: CamState, k: number): CamState => ({ p: lerp3(a.p, b.p, k), l: lerp3(a.l, b.l, k), fov: lerp(a.fov, b.fov, k), roll: lerp(a.roll, b.roll, k) });
const cs = (p: V3, l: V3, fov = 30, roll = 0): CamState => ({ p, l, fov, roll });

/* where things are */
const CARD_P: V3 = [0.1, DESK_Y + 0.0006, 0.06];        // the blue card on the desk at home
const TRAIN_X = 4.25;                                    // train position when it stands: puts a door centre at x = 0
const DOOR_X = 0;
const MACHINE: V3 = [-3.4, 0, 2.5];
const YOU = '#ef6a4e';

/* the wide platform view: used for the arrival AND for the last shot (same place, other ending) */
const WIDE_A = cs([9.6, 1.75, 3.6], [-6, 1.0, 0.2], 40), WIDE_B = cs([9.0, 1.7, 3.45], [-6, 1.0, 0.2], 40);
/* the door, low: used for the rule AND the bookend */
const DOOR_A = cs([0.95, 1.32, 4.5], [0.25, 0.78, 0], 34), DOOR_B = cs([0.9, 1.28, 4.2], [0.25, 0.78, 0], 34);

/* ---------------------------------------------------------------- camera per shot */
export const camAt = (t: number): CamState => {
  const sh = shotAt(t); const k = seg(t, sh.start, sh.end); let c: CamState;
  switch (sh.id) {
    case 'hook': {
      /* frame one: the desk and the card in morning light; a slow push down onto the card */
      c = mix(cs([0.02, 1.24, 1.02], [0.1, 0.79, -0.06], 30), cs([0.07, 1.02, 0.46], [0.1, 0.75, 0.02], 30), E.inOut(k));
      const w = E.in(seg(t, CUE.rewind, sh.end));              // the rewind: pulled up and away
      c.p[1] += w * 1.6; c.p[2] += w * 0.8; c.roll -= w * 0.4; break;
    }
    case 'platform': {
      c = mix(WIDE_A, WIDE_B, E.out(k));
      const w = 1 - E.out5(seg(t, sh.start, sh.start + 0.4));   // ...and lands here
      c.p[0] += w * 2.0; c.p[2] += w * 2.4; c.roll += w * 0.3; break;
    }
    case 'wallet': c = mix(cs([0.5, 1.42, 3.3], [0.44, 1.12, 2.4], 30, 0.03), cs([0.49, 1.39, 3.14], [0.44, 1.13, 2.4], 30, 0), E.out(k)); break;
    case 'desk2': c = mix(cs([0.13, 1.12, 0.27], [0.1, 0.75, 0.05], 30, 0.25), cs([0.12, 1.04, 0.24], [0.1, 0.75, 0.055], 30, 0.2), E.out(k)); break;
    case 'queue': c = mix(cs([1.1, 1.95, 8.9], [-3.0, 1.0, 3.0], 32), cs([0.9, 1.9, 8.55], [-3.0, 1.0, 3.0], 32), E.out(k)); break;
    case 'board': c = mix(cs([2.5, 1.55, 4.4], [-0.1, 1.15, -0.9], 32), cs([2.3, 1.5, 4.1], [-0.1, 1.15, -0.9], 32), E.out(k)); break;
    case 'app': c = mix(cs([4.64, 1.36, 0.82], [4.42, 1.23, 0.34], 30, 0.02), cs([4.61, 1.35, 0.76], [4.42, 1.23, 0.34], 30, 0), E.out(k)); break;
    case 'kontrol': c = mix(cs([7.4, 1.7, -0.9], [0.5, 1.0, 0.3], 34), cs([7.1, 1.68, -0.85], [0.5, 1.0, 0.3], 34), E.out(k)); break;
    case 'fine': {
      c = mix(cs([0, 1.5, 0.62], [0, 0, -0.08], 30), cs([0, 1.36, 0.58], [0, 0, -0.08], 30), E.out(k));
      const sk = ring(t, CUE.slam, 0.024, 11, 10); c.p[1] += sk; c.roll += sk * 0.8; break;
    }
    case 'complaint': c = mix(cs([0.1, 2.0, 0.8], [0.0, 0, -0.16], 30, 0.04), cs([0.05, 1.86, 0.72], [0.0, 0, -0.16], 30, 0), E.out(k)); break;
    case 'reminders': {
      c = mix(cs([0.05, 1.86, 0.72], [0.0, 0, -0.16], 30, 0), cs([0.0, 1.78, 0.66], [0.0, 0, -0.14], 30, -0.01), E.out(k));
      const sk = ring(t, CUE.rem1, 0.012, 11, 12) + ring(t, CUE.rem2, 0.016, 11, 12); c.p[1] += sk; c.roll += sk; break;
    }
    case 'verdict': {
      c = mix(cs([-0.2, 2.3, 1.0], [0, 0, -0.12], 30, -0.05), cs([-0.08, 2.05, 0.84], [0, 0, -0.12], 30, -0.01), E.out(k));
      const sk = ring(t, CUE.stamp, 0.035, 10, 9); c.p[1] += sk; c.roll += sk; break;
    }
    case 'rule': c = mix(DOOR_A, DOOR_B, E.out(k)); break;
    case 'first': c = mix(DOOR_B, cs([0.86, 1.25, 3.95], [0.22, 0.8, 0], 34), E.out(k)); break;
    default: c = mix(WIDE_A, WIDE_B, E.out(k));   // 'send': the arrival view again
  }
  const a = 0.008;
  c.p = [c.p[0] + drift(t, 1, a), c.p[1] + drift(t, 2, a * 0.7), c.p[2] + drift(t, 3, a)];
  c.roll += drift(t, 4, 0.003);
  return c;
};
const applyCam = (cam: THREE.PerspectiveCamera, c: CamState) => {
  cam.position.set(...c.p); cam.up.set(0, 1, 0); cam.lookAt(...c.l); cam.rotateZ(c.roll);
  cam.fov = c.fov; cam.near = 0.02; cam.far = 200; cam.updateProjectionMatrix(); cam.updateMatrixWorld();
};
/* where a point in the scene lands on the 1080 x 1920 frame: lets the text sit on 3D things with no tracking step */
const pc = new THREE.PerspectiveCamera(30, 1080 / 1920, 0.02, 200);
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

/* ---------------------------------------------------------------- home */
const HomeShots: React.FC<{ tex: Tex; t: number; id: string }> = ({ tex, t, id }) => {
  const glint = id === 'desk2' ? pulse(t, CUE.deskGlint - 0.3, 1.0) : id === 'hook' ? pulse(t, 0.9, 0.8) * 0.6 : 0;
  return (
    <Home tex={tex} sunK={id === 'desk2' ? 1.1 : 1}>
      <TravelCard map={tex.blueCard} p={CARD_P} r={[-Math.PI / 2, 0, 0.22]} emissive={0.04 + glint * 0.25} />
      {glint > 0 ? <Glow tex={tex} p={[CARD_P[0] + 0.03, CARD_P[1] + 0.01, CARD_P[2] - 0.01]} size={0.12 + glint * 0.05} color="#fff6e0" o={glint * 0.55} /> : null}
    </Home>
  );
};

/* ---------------------------------------------------------------- the platform at Aalborg St. */
const Ground: React.FC<{ tex: Tex }> = ({ tex }) => {
  const far = React.useMemo(() => { const t = tex.fields.clone(); t.repeat.set(3, 1); t.needsUpdate = true; return t; }, [tex]);
  return (
    <>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -1.2, -10]} receiveShadow><planeGeometry args={[220, 40]} /><meshStandardMaterial color="#6f6a62" roughness={0.95} /></mesh>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.0, 22]} receiveShadow><planeGeometry args={[220, 34]} /><meshStandardMaterial color="#8f8b84" roughness={0.9} /></mesh>
      <mesh position={[0, 6, -42]}><planeGeometry args={[240, 18]} /><meshBasicMaterial map={far} toneMapped={false} fog={false} /></mesh>
      {/* a far platform roof on the other side, to give the station some depth */}
      <Box p={[0, 3.6, -7.2]} s={[60, 0.18, 4.2]} color="#c9cdd0" rough={0.6} />
      {[-24, -12, 0, 12, 24].map((x) => <Box key={x} p={[x, 1.2, -6.4]} s={[0.22, 4.8, 0.22]} color="#5b6168" rough={0.5} metal={0.3} />)}
      <Box p={[0, -0.6, -7.6]} s={[60, 1.2, 3.6]} color="#a8a49c" rough={0.9} />
    </>
  );
};
type Walker = { x: number; z: number; y: number; squash: number; leanX: number; turn: number };
const hopTo = (t: number, t0: number, t1: number, a: number[], b: number[], n: number, h = 0.16): Walker => {
  const k = seg(t, t0, t1); const e = E.inOut(k); const hh = hop(t, t0, t1, n);
  const moving = k > 0 && k < 1;
  return { x: lerp(a[0], b[0], e), z: lerp(a[1], b[1], e), y: hh * h, squash: moving ? (1 - hh) * 0.08 : 0, leanX: moving ? 0.12 : 0, turn: Math.atan2(b[0] - a[0], b[1] - a[1]) };
};
const PlatformShots: React.FC<{ tex: Tex; t: number; id: string }> = ({ tex, t, id }) => {
  const sSign = React.useMemo(() => stationSign('Aalborg St.'), []);
  /* the side sign faces +Z and shows its texture mirrored, so it gets a flipped copy */
  const tSign = React.useMemo(() => { const s = lineSign('Lyntog'); s.wrapS = THREE.RepeatWrapping; s.repeat.x = -1; s.offset.x = 1; return s; }, []);
  /* the train: stands with doors open; closes them after you board; leaves in the last shot */
  let doors = 1; let trainX = TRAIN_X;
  if (id === 'board') doors = 1 - E.inOut(seg(t, CUE.doorsClose, CUE.doorsClose + 0.6));
  if (id === 'first') doors = 1 - E.inOut(seg(t, CUE.hopIn2 + 0.55, CUE.hopIn2 + 1.1));
  if (id === 'send') { doors = 0; const dt = Math.max(0, t - CUE.depart); trainX = TRAIN_X - (1.6 * dt * dt + 0.2 * dt); }
  /* you */
  let you: Walker | null = null; let youWear: ('backpack' | 'hair_long')[] = ['backpack', 'hair_long'];
  if (id === 'platform') you = hopTo(t, S.platform.start, S.platform.end + 0.3, [6.6, 2.4], [1.4, 1.7], 7, 0.17);
  if (id === 'wallet') you = { x: 0.5, z: 2.1, y: 0, squash: 0, leanX: 0.05, turn: 0.15 };
  if (id === 'queue') { const sway = Math.sin(t * 5.5) * 0.04; you = { x: MACHINE[0] + 1.0 + sway, z: MACHINE[2] + 2.4, y: hop(t, CUE.queueStep, CUE.queueStep + 0.3, 1) * 0.08, squash: 0, leanX: 0.06, turn: Math.PI + 0.25 }; }
  if (id === 'board') {
    const k = seg(t, CUE.hopIn - 0.3, CUE.hopIn + 0.5);
    you = hopTo(t, CUE.hopIn - 0.3, CUE.hopIn + 0.5, [0.7, 1.7], [DOOR_X, -1.2], 3, 0.22);
    if (k >= 1) you = null;
  }
  if (id === 'rule' || id === 'first') {
    you = { x: 0.78, z: 1.2, y: 0, squash: 0, leanX: 0.04, turn: -2.55 };
    if (id === 'first') { const k = seg(t, CUE.hopIn2 - 0.05, CUE.hopIn2 + 0.6); if (k > 0) you = hopTo(t, CUE.hopIn2 - 0.05, CUE.hopIn2 + 0.6, [0.78, 1.2], [DOOR_X, -1.3], 3, 0.22); if (k >= 1) you = null; }
  }
  if (id === 'send') you = null;
  /* the queue at the machine */
  const queue = id === 'queue' || id === 'platform' || id === 'send' ? [
    <Person key="q1" x={MACHINE[0]} z={MACHINE[2] + 0.75} color="#5fb0c4" wear={['bag', 'hair_short']} turn={Math.PI} lean={pulse(t, CUE.queueStep - 0.2, 0.6) * 0.06} />,
    <Person key="q2" x={MACHINE[0] - 0.15} z={MACHINE[2] + 1.6} color="#a595de" wear={['beanie']} turn={Math.PI + 0.1} />,
  ] : null;
  /* the threshold line at the door: red with no ticket, green with one */
  const lineOn = id === 'rule' ? E.out(seg(t, CUE.redLine, CUE.redLine + 0.25)) : id === 'first' ? 1 : 0;
  const green = id === 'first' ? E.out(seg(t, CUE.buyOk, CUE.buyOk + 0.25)) : 0;
  const lineCol = new THREE.Color(C.lose).lerp(new THREE.Color(C.win), green).getStyle();
  /* the phone in the rule shots, held up beside you */
  const phone = id === 'rule' || id === 'first' ? (
    <Phone p={[0.62, 1.12 + Math.sin(t * 2.4) * 0.006, 2.35]} r={[-0.12, 0.15, 0.05]} s={1.25} screen={green > 0.5 ? tex.appOk : tex.appBuy} lit={1.05} />
  ) : null;
  return (
    <group>
      <color attach="background" args={['#cfe2f0']} />
      <fog attach="fog" args={['#d9e7f0', 30, 90]} />
      <KitEnv mode="day" intensity={0.9} />
      <DayLight sun={[-10, 16, 12]} target={[0, 0, 1]} power={3.0} fill={0.5} area={14} />
      <Ground tex={tex} />
      {[-26, 0, 26].map((x) => <Platform key={x} x={x} sign={x === 0 ? sSign : null} lamps={0.2} hide={x === 0 ? ['bench'] : ['sign', 'bench']} />)}
      <Trainset kind="train" cars={4} x={trainX} z={RAIL.train.trackZ} doors={{ r: doors }} sign={tSign} cabin={0.5} />
      <group position={MACHINE}><Machine tex={tex} screen={id === 'queue' ? tex.screenBusy : tex.screenIdle} /></group>
      {queue}
      {you ? <Person x={you.x} y={you.y} z={you.z} color={YOU} wear={youWear} colors={{ backpack: '#2b4a6a', hair: '#5a3a24' }} squash={you.squash} leanX={you.leanX} turn={you.turn} /> : null}
      {id === 'wallet' ? <Wallet tex={tex} p={[0.5, 1.12, 2.4]} r={[-0.25, 0.05, 0]} s={1.25} open={E.out(seg(t, CUE.walletOpen, CUE.walletOpen + 0.45))} cardUp={E.back(seg(t, CUE.cardOut, CUE.cardOut + 0.4))} /> : null}
      {id === 'wallet' ? <pointLight position={[0.7, 1.5, 2.9]} color="#fff3e0" intensity={0.8} distance={2} decay={1.6} /> : null}
      {lineOn > 0 ? (
        <>
          <Box p={[DOOR_X, 0.014, 0.12]} s={[1.7 * lineOn, 0.018, 0.13]} color="#000" emissive={lineCol} ei={6} cast={false} receive={false} />
          <Glow tex={tex} p={[DOOR_X, 0.08, 0.16]} size={[3.0 * lineOn, 0.7]} color={lineCol} o={0.95} />
          <pointLight position={[DOOR_X, 0.5, 0.5]} color={lineCol} intensity={3.2 * lineOn} distance={2.5} decay={1.5} />
        </>
      ) : null}
      {phone}
    </group>
  );
};

/* ---------------------------------------------------------------- inside the train: one middle car, fields running past */
const InsideShots: React.FC<{ tex: Tex; t: number; id: string }> = ({ tex, t, id }) => {
  const run = React.useMemo(() => { const a = tex.fields.clone(); a.repeat.set(2, 1); a.needsUpdate = true; return a; }, [tex]);
  run.offset.x = (t * 0.22) % 1;   // the landscape slides past: speed gives the ride
  const ix = id === 'kontrol' ? tw(t, CUE.inspector, S.kontrol.end + 0.2, -1.2, 3.2, E.out) : 0;
  const iy = id === 'kontrol' ? hop(t, CUE.inspector, S.kontrol.end + 0.2, 4) * 0.08 : 0;
  const startle = id === 'kontrol' ? pulse(t, CUE.inspector + 0.55, 0.4) : 0;
  const sway = Math.sin(t * 3.1) * 0.006;
  return (
    <group>
      <color attach="background" args={['#cfe2f0']} />
      <KitEnv mode="day" intensity={0.8} />
      <hemisphereLight args={['#eaf2fa', '#7a7466', 0.9]} />
      <directionalLight position={[-6, 9, 8]} intensity={1.6} color="#fff1da" />
      <pointLight position={[4.4, 1.9, 0.2]} color="#fff4e0" intensity={1.6} distance={6} decay={1.6} />
      <RailCar kind="train" mid x={0} cabin={1.1} doors={0} shadow={false} />
      {/* the world outside the windows, on both sides */}
      {[-1, 1].map((sgn) => <mesh key={sgn} position={[0, 1.0, sgn * 9]} rotation={[0, sgn > 0 ? Math.PI : 0, 0]}><planeGeometry args={[60, 8]} /><meshBasicMaterial map={run} toneMapped={false} /></mesh>)}
      <Person x={4.42 + sway} z={0.05} y={startle * 0.08} color={YOU} wear={['backpack', 'hair_long']} colors={{ backpack: '#2b4a6a', hair: '#5a3a24' }} turn={id === 'kontrol' ? -Math.PI / 2 - 0.25 : -0.3} />
      <Phone p={id === 'app' ? [4.42, 1.22, 0.34] : [4.1, 1.22, 0.32]} r={id === 'app' ? [-0.18, 0.5, 0.02] : [-0.1, 1.2, 0]} s={1} screen={tex.appBuy} lit={1.05} />
      {id === 'kontrol' ? <Person x={ix} y={iy} z={-0.05} inspector wear={['scanner']} turn={Math.PI / 2} /> : null}
    </group>
  );
};

/* ---------------------------------------------------------------- the dark desk: fine, letters, reminders, verdict */
const DeskShots: React.FC<{ tex: Tex; t: number; id: string }> = ({ tex, t, id }) => {
  const flat = (k: number): V3 => [-Math.PI / 2 + (1 - k) * 0.8, 0, 0];
  const drop = (cue: number, len = 0.16) => (id === 'fine' || id === 'complaint' || id === 'reminders' ? E.in(seg(t, cue - len, cue)) : 1);
  const slide = (cue: number) => E.out(seg(t, cue - 0.25, cue + 0.08));
  if (id === 'fine') {
    const k = drop(CUE.slam); const wob = ring(t, CUE.slam, 0.05, 9, 14);
    return (
      <Desk red={pulse(t, CUE.slam, 0.5) * 1.2}>
        <Card map={tex.slip} w={0.26} h={0.364} thick={0.003} p={[0, 0.004 + (1 - k) * 1.2, -0.06 + (1 - k) * 0.3]} r={[-Math.PI / 2 + (1 - k) * 0.9, 0, 0.08 + (1 - k) * 0.7 + wob]} emissive={0.1} />
      </Desk>
    );
  }
  /* the slip stays in the corner while the letters arrive */
  const slip = <Card key="slip" map={tex.slip} w={0.26} h={0.364} thick={0.003} p={[-0.17, 0.004, -0.3]} r={[-Math.PI / 2, 0, 0.12]} emissive={0.08} />;
  if (id === 'complaint' || id === 'reminders') {
    const l1 = slide(CUE.letter1), l2 = slide(CUE.letter2), r1 = slide(CUE.reply1), r2 = slide(CUE.reply2);
    const hi = E.out(seg(t, CUE.deadline, CUE.deadline + 0.3));
    const rems = id === 'reminders' ? [[CUE.rem1, tex.rem1, [-0.04, 0.02, -0.17], -0.08], [CUE.rem2, tex.rem2, [0.05, 0.026, -0.05], 0.07]] as const : [];
    return (
      <Desk red={id === 'reminders' ? pulse(t, CUE.rem1, 0.35) + pulse(t, CUE.rem2, 0.35) : 0}>
        {slip}
        <Card map={tex.complaint} w={0.21} h={0.27} thick={0.002} p={[-0.13 - (1 - l1) * 0.8, 0.008, -0.12]} r={[-Math.PI / 2, 0, 0.1]} emissive={0.06} />
        <Card map={tex.complaint} w={0.21} h={0.27} thick={0.002} p={[-0.1 - (1 - l2) * 0.8, 0.011, -0.07]} r={[-Math.PI / 2, 0, -0.05]} emissive={0.06} />
        <Card map={tex.reply1} w={0.21} h={0.27} thick={0.002} p={[0.12 + (1 - r1) * 0.8, 0.008, -0.14]} r={[-Math.PI / 2, 0, -0.08]} emissive={0.07} />
        <group position={[0.15 + (1 - r2) * 0.8, 0.012, -0.08]} rotation={[-Math.PI / 2, 0, 0.06]}>
          <Card map={tex.reply2} w={0.21} h={0.27} thick={0.002} p={[0, 0, 0]} emissive={0.07} />
          {hi > 0 ? <Decal color={C.signal} w={0.19} h={0.04} p={[0, -0.043, 0.0016]} o={0.35 * hi} sx={Math.max(0.001, hi)} anchorLeft /> : null}
        </group>
        {rems.map(([cue, map, p, yaw], i) => {
          const k = E.in(seg(t, cue - 0.16, cue)); if (k <= 0) return null; const wob = ring(t, cue, 0.04, 9, 14);
          return <Card key={i} map={map} w={0.25} h={0.18} thick={0.002} p={[p[0] + (1 - k) * (i ? 0.4 : -0.4), p[1] + (1 - k) * 1.1, p[2] + (1 - k) * 0.3]} r={[-Math.PI / 2 + (1 - k) * 0.9, 0, yaw + (1 - k) * 0.6 + wob]} emissive={0.1} />;
        })}
      </Desk>
    );
  }
  /* verdict: the slip and both reminders, and the stamp across them */
  const st = seg(t, CUE.stamp - 0.1, CUE.stamp);
  return (
    <Desk red={pulse(t, CUE.stamp, 0.6) * 1.4}>
      {[[tex.slip, 0.26, 0.364, [-0.06, 0.004, -0.1], 0.06, [-0.5, 0]], [tex.rem1, 0.21, 0.15, [0.11, 0.009, -0.2], -0.12, [0.5, -0.2]], [tex.rem2, 0.21, 0.15, [0.13, 0.013, 0.02], 0.1, [0.5, 0.3]]].map(([map, w, h, p, yaw, from], i) => {
        const k = E.out(seg(t, S.verdict.start + i * 0.12, S.verdict.start + 0.45 + i * 0.12));
        const pp = p as number[], ff = from as number[];
        return <Card key={i} map={map as THREE.Texture} w={w as number} h={h as number} thick={0.003} p={[pp[0] + (1 - k) * ff[0], pp[1], pp[2] + (1 - k) * ff[1]]} r={[-Math.PI / 2, 0, (yaw as number) + (1 - k) * 0.4]} emissive={0.1} />;
      })}
      {st > 0 ? <Decal map={tex.fastholdt} w={0.5} h={0.164} p={[0.02, 0.03 + (1 - E.in(st)) * 0.5, -0.08]} r={[-Math.PI / 2, 0, 0.16]} sx={lerp(2.2, 1, E.in(st))} sy={lerp(2.2, 1, E.in(st))} o={clamp(st * 2)} /> : null}
    </Desk>
  );
};

const SET: Record<string, 'home' | 'platform' | 'inside' | 'desk'> = {
  hook: 'home', desk2: 'home', platform: 'platform', wallet: 'platform', queue: 'platform', board: 'platform', rule: 'platform', first: 'platform', send: 'platform',
  app: 'inside', kontrol: 'inside', fine: 'desk', complaint: 'desk', reminders: 'desk', verdict: 'desk',
};
export const Story: React.FC<{ tex: Tex }> = ({ tex }) => {
  const t = useCurrentFrame() / FPS;
  const id = shotAt(t).id; const set = SET[id];
  return (
    <>
      <Cam t={t} />
      {set === 'home' ? <HomeShots tex={tex} t={t} id={id} /> : set === 'platform' ? <PlatformShots tex={tex} t={t} id={id} /> : set === 'inside' ? <InsideShots tex={tex} t={t} id={id} /> : <DeskShots tex={tex} t={t} id={id} />}
    </>
  );
};
export const isDark = (id: string) => SET[id] === 'desk';
export { rnd };
