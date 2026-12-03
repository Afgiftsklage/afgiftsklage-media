/* The story: 14 shots on four sets (the dark desk, the day-lit platform, the phone close up, inside the metro).
   Each shot is a camera (camAt) and what the actors do at time t. Times come from timeline.json (tools/timeline.py);
   nothing here has a number of seconds that the voice decides. */
import React from 'react';
import * as THREE from 'three';
import { useThree } from '@react-three/fiber';
import { useCurrentFrame } from 'remotion';
import { C, CUE, E, FPS, S, clamp, drift, hop, lerp, lerp3, pulse, ring, rnd, seg, shotAt, tw } from './lib';
import { Box, Card, Decal, Desk, Glow, Underground } from './parts';
import { Person, Phone, RailCar, KitEnv } from './kit';
import { APP, makeLiveScreen, makeBadgeTex, type AppState } from './app';
import type { Tex } from './tex';

type V3 = [number, number, number];
export type CamState = { p: V3; l: V3; fov: number; roll: number };
const mix = (a: CamState, b: CamState, k: number): CamState => ({ p: lerp3(a.p, b.p, k), l: lerp3(a.l, b.l, k), fov: lerp(a.fov, b.fov, k), roll: lerp(a.roll, b.roll, k) });
const cs = (p: V3, l: V3, fov = 30, roll = 0): CamState => ({ p, l, fov, roll });

/* ---------------------------------------------------------------- where things are
   Desk: the slip and the phone lie flat. Phone scale 2.2 (screen about 15 x 32 cm) so the badge reads from above. */
const DESK_PHONE: V3 = [0.13, 0.009, -0.07]; const DESK_PHONE_S = 2.2; const DESK_PHONE_YAW = -0.1;
const DESK_SLIP: V3 = [-0.13, 0.004, -0.11];
/* screen pixel (460 x 1000 canvas) -> the phone's own space (metres, scale 1). The screen is 68 x 146 mm at z = 4 mm */
export const scr = (px: number, py: number, z = 0.0046): V3 => [(px / APP.W - 0.5) * 0.068, (0.5 - py / APP.H) * 0.146, z];
const BADGE = scr(APP.badge.x, APP.badge.y, 0.0052);
/* platform: you (the one with the phone) and her. Front of a figure = +Z at turn 0; the track is at -Z */
const YOU = { c: C.you, wear: ['hair_short'] as const };
const HER = { c: C.p2, wear: ['hair_long', 'bag'] as const, colors: { hair: '#d9d4c8', bag: '#7a4a3a' } };
const STAND = { you: [2.4, 1.3] as [number, number], her: [3.1, 1.6] as [number, number] };
/* the phone held up in front of you, screen towards you (+Z), tipped back a little */
/* bigger than life (x2.2): the figures have no hands and huge heads, so a real-size phone would be a speck */
const HELD = (x: number, z: number): { p: V3; r: V3 } => ({ p: [x + 0.02, 1.12, z - 0.5], r: [-1.12, 0.06, 0] });
const HELD_S = 2.2;
/* the hero phone: big in frame against the platform */
/* inside the metro: the two stand in the aisle facing +X, the inspector comes from the far end */
const CYOU: [number, number] = [-2.0, 0.42], CHER: [number, number] = [-2.05, -0.42];
const CPH: V3 = [CYOU[0] + 0.4, 1.1, CYOU[1] - 0.04];
const HERO: { p: V3; r: V3 } = { p: [0.9, 1.15, 1.2], r: [-0.08, -0.06, 0] };

/* ---------------------------------------------------------------- camera per shot */
const PLAT_A = cs([-1.9, 1.42, 2.95], [3.0, 0.9, 1.2], 34), PLAT_B = cs([-1.6, 1.38, 2.85], [3.0, 0.9, 1.2], 34);
const HERO_A = cs([HERO.p[0] + 0.03, HERO.p[1] + 0.03, HERO.p[2] + 0.53], [HERO.p[0], HERO.p[1] + 0.016, HERO.p[2]], 30, 0.02);
const HERO_B = cs([HERO.p[0] + 0.015, HERO.p[1] + 0.025, HERO.p[2] + 0.48], [HERO.p[0], HERO.p[1] + 0.016, HERO.p[2]], 30, 0);
export const camAt = (t: number): CamState => {
  const sh = shotAt(t); const k = seg(t, sh.start, sh.end); let c: CamState;
  switch (sh.id) {
    case 'hook': {
      c = mix(cs([-0.03, 1.9, 0.52], [-0.02, 0, -0.1], 30), cs([-0.02, 1.8, 0.49], [-0.02, 0, -0.1], 30), E.out(k));
      const sk = ring(t, CUE.slam, 0.02, 11, 12) + ring(t, CUE.phoneIn + 0.3, 0.008, 11, 12); c.p[1] += sk; c.roll += sk * 0.8; break;
    }
    case 'missing': {
      const bx = DESK_PHONE[0] + 0.02, bz = DESK_PHONE[2] + 0.0;
      c = mix(cs([bx + 0.03, 1.02, bz + 0.3], [bx, 0, bz - 0.02], 30, -0.03), cs([bx + 0.01, 0.88, bz + 0.26], [bx, 0, bz - 0.02], 30, 0), E.out(k));
      const w = E.in(seg(t, CUE.rewind, sh.end)); c.p[1] += w * 2.0; c.p[2] += w * 0.8; c.roll -= w * 0.5; break;
    }
    case 'platform': {
      c = mix(PLAT_A, PLAT_B, E.out(k));
      const w = 1 - E.out5(seg(t, sh.start, sh.start + 0.4)); c.p[0] -= w * 1.4; c.p[2] += w * 1.8; c.roll += w * 0.3; break;
    }
    case 'yesterday': case 'reset': case 'tip': {
      c = mix(HERO_A, HERO_B, E.out(k));
      if (sh.id === 'reset') { const sk = ring(t, CUE.badgeOff, 0.004, 10, 10); c.p[1] += sk; c.roll += sk * 2; }
      if (sh.id === 'tip') { const sk = ring(t, CUE.badgeTip, 0.003, 10, 10); c.p[1] += sk; }
      break;
    }
    case 'today': {
      const [x, z] = STAND.you; const h = HELD(x, z);
      /* over his shoulder, looking down at the phone; the train slides in at the top of the frame */
      c = mix(cs([x + 0.33, 2.42, z - 0.02], [h.p[0], h.p[1] + 0.02, h.p[2] - 0.05], 30, -0.03), cs([x + 0.3, 2.34, z - 0.04], [h.p[0], h.p[1] + 0.02, h.p[2] - 0.05], 30, 0), E.out(k));
      break;
    }
    case 'kontrol': c = mix(cs([-5.5, 1.5, 0.08], [1.0, 1.0, 0.0], 40), cs([-5.2, 1.47, 0.06], [1.0, 1.0, 0.0], 40), E.out(k)); break;
    case 'scan': c = mix(cs([CPH[0] + 0.62, CPH[1] + 0.1, CPH[2] + 0.2], [CPH[0], CPH[1] + 0.02, CPH[2]], 30), cs([CPH[0] + 0.54, CPH[1] + 0.09, CPH[2] + 0.17], [CPH[0], CPH[1] + 0.02, CPH[2]], 30), E.out(k)); break;
    case 'fine': {
      c = mix(cs([0.95, 1.5, -1.05], [CHER[0], 0.98, CHER[1]], 32), cs([0.7, 1.46, -1.0], [CHER[0], 0.98, CHER[1]], 32), E.out(k));
      const sk = ring(t, CUE.fine, 0.016, 11, 12); c.p[1] += sk; c.roll += sk; break;
    }
    case 'complaint': c = mix(cs([0.05, 1.76, 0.5], [0.03, 0, -0.02], 30, 0.03), cs([0.04, 1.66, 0.47], [0.03, 0, -0.02], 30, 0), E.out(k)); break;
    case 'board': {
      const bx = DESK_PHONE[0], bz = DESK_PHONE[2];
      c = mix(cs([bx - 0.02, 0.92, bz + 0.34], [bx, 0, bz - 0.02], 30, 0.02), cs([bx, 0.74, bz + 0.28], [bx, 0, bz - 0.02], 30, 0), E.out(k));
      break;
    }
    case 'verdict': {
      c = mix(cs([-0.05, 1.85, 0.66], [0.02, 0, -0.08], 30, -0.04), cs([-0.02, 1.7, 0.6], [0.02, 0, -0.08], 30, -0.01), E.out(k));
      const sk = ring(t, CUE.stamp, 0.035, 10, 9); c.p[1] += sk; c.roll += sk; break;
    }
    case 'send': c = mix(cs([2.8, 1.62, 4.75], [2.7, 1.05, 0.0], 50), cs([2.78, 1.56, 4.45], [2.7, 1.05, 0.0], 50), E.out(k)); break;   // straight at the open door: both hop on
    default: c = mix(PLAT_A, PLAT_B, E.out(k));
  }
  const a = 0.008;   // hand-held life: tiny, slow, never the same on two axes
  const close = ['yesterday', 'reset', 'tip', 'missing', 'board', 'scan'].includes(sh.id) ? 0.25 : 1;
  c.p = [c.p[0] + drift(t, 1, a * close), c.p[1] + drift(t, 2, a * 0.7 * close), c.p[2] + drift(t, 3, a * close)];
  c.roll += drift(t, 4, 0.003);
  return c;
};
const applyCam = (cam: THREE.PerspectiveCamera, c: CamState) => {
  cam.position.set(...c.p); cam.up.set(0, 1, 0); cam.lookAt(...c.l); cam.rotateZ(c.roll);
  cam.fov = c.fov; cam.near = 0.02; cam.far = 90; cam.updateProjectionMatrix(); cam.updateMatrixWorld();
};
/* where a point in the scene lands on the 1080 x 1920 frame: lets the text sit on 3D things with no tracking step */
const pc = new THREE.PerspectiveCamera(30, 1080 / 1920, 0.02, 90);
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

/* ---------------------------------------------------------------- the phone's state at time t, per shot */
const swipe = (t: number, t0: number, d = 0.42) => E.inOut(seg(t, t0, t0 + d));
const tapK = (t: number, t0: number) => seg(t, t0, t0 + 0.35);
const appAt = (t: number, id: string): AppState => {
  switch (id) {
    case 'hook': case 'board': return { mode: 'home', clock: '10.25', extra: 0, ghost: id === 'board' ? 1 : 0 };
    case 'missing': {
      const g = Math.max(pulse(t, CUE.ghost - 0.05, 0.5), pulse(t, CUE.ghost2 - 0.05, 0.5), seg(t, CUE.ghost2 + 0.2, CUE.ghost2 + 0.4));
      return { mode: 'home', clock: '10.25', extra: 0, ghost: g };
    }
    case 'yesterday': {
      const sheet = E.out(seg(t, CUE.sheetUp, CUE.sheetUp + 0.3)) * (1 - E.in(seg(t, CUE.sheetDown, CUE.sheetDown + 0.25)));
      const count = t >= CUE.tapPlus + 0.05 ? 1 : 0;
      const badge = t < CUE.badgeOn ? 0 : E.back(seg(t, CUE.badgeOn, CUE.badgeOn + 0.3));
      const kn = swipe(t, CUE.swipeY, 0.26);
      if (t > CUE.swipeY + 0.3) return { mode: 'in', clock: '', extra: 1 };
      const tap = t < CUE.tapPlus ? { x: APP.icon.x, y: APP.icon.y, k: tapK(t, CUE.tapIcon) } : t < CUE.swipeY ? { x: 414, y: 1000 - 560 + 180, k: tapK(t, CUE.tapPlus) } : null;
      return { mode: 'home', clock: '', extra: count && t >= CUE.badgeOn ? 1 : 0, badge, sheet, sheetCount: count, knob: kn, tap };
    }
    case 'today': {
      const kn = swipe(t, CUE.swipeT);
      if (t > CUE.swipeT + 0.5) return { mode: 'in', clock: '', extra: 0 };
      return { mode: 'home', clock: '', extra: 0, knob: kn };
    }
    case 'reset': {
      /* yesterday evening: checked in as two -> swipe out -> the front page; the badge leaves the screen as a 3D piece */
      if (t < CUE.outSwipe) return { mode: 'in', clock: '', extra: 1 };
      return { mode: 'out', clock: '', extra: 0, badge: 0, ghost: seg(t, CUE.badgeOff + 0.7, CUE.badgeOff + 1.0) * 0.85 };
    }
    case 'scan': return { mode: 'in', clock: '10.25', extra: 0 };
    case 'tip': {
      const badge = t < CUE.badgeTip ? 0 : E.back(seg(t, CUE.badgeTip, CUE.badgeTip + 0.3));
      if (t > CUE.swipeTip + 0.36) return { mode: 'in', clock: '', extra: 1 };
      return { mode: 'home', clock: '', extra: t >= CUE.badgeTip ? 1 : 0, badge, knob: swipe(t, CUE.swipeTip, 0.32), tap: t < CUE.badgeTip + 0.4 ? { x: APP.icon.x, y: APP.icon.y, k: tapK(t, CUE.tapTip) } : null };
    }
    default: return { mode: 'home', clock: '', extra: 1 };
  }
};

/* ---------------------------------------------------------------- the phone, with the badge as its own 3D piece when it flies */
const LivePhone: React.FC<{ tex: Tex; t: number; id: string; p: V3; r: V3; s?: number; lit?: number }> = ({ tex, t, id, p, r, s = 1, lit = 1 }) => {
  const live = React.useMemo(() => makeLiveScreen(), []);
  const badgeTex = React.useMemo(() => makeBadgeTex(), []);
  const st = appAt(t, id);
  const map = live.draw(st);
  /* glows: the badge pops on (red), the missing badge (red), the tip (green halo) */
  const popOn = (id === 'yesterday' && t >= CUE.badgeOn && t < CUE.swipeY + 0.4) ? pulse(t, CUE.badgeOn, 0.5) : (id === 'tip' && t >= CUE.badgeTip && t < CUE.swipeTip + 0.3) ? pulse(t, CUE.badgeTip, 0.6) : 0;
  const ghostGlow = (id === 'missing' || id === 'board') ? (st.ghost ?? 0) : 0;
  /* the fly-off: from the badge's place, out towards the camera and up, then it drops out of the frame, spinning */
  let fly: React.ReactNode = null;
  if (id === 'reset' && t >= CUE.outSwipe && t < CUE.badgeOff + 1.2) {
    const f = Math.max(0, t - CUE.badgeOff);
    const pre = t < CUE.badgeOff ? pulse(t, CUE.badgeOff - 0.25, 0.25) * 0.25 : 0;   // a twitch before it goes: anticipation
    /* it jumps out at the camera (and grows by perspective and a little extra), then gravity takes it out of the frame */
    const x = BADGE[0] + f * 0.05, y = BADGE[1] + f * 0.34 - 0.5 * 1.3 * f * f, z = BADGE[2] + f * 0.36 - f * f * 0.1;
    const sc = (0.0118 + pre * 0.004) * (1 + Math.min(f, 0.4) * 2.5);
    fly = (
      <group position={[x, y, z]} rotation={[f * f * 3, f * f * 4, f * f * 9]}>
        <mesh scale={[sc, sc, 1]}><planeGeometry args={[1, 1]} /><meshBasicMaterial map={badgeTex} transparent depthWrite={false} toneMapped={false} side={THREE.DoubleSide} /></mesh>
        <Glow tex={tex} p={[0, 0, -0.001]} size={sc * 3} color={C.lose} o={0.5 * (1 - seg(f, 0.3, 1.1))} />
      </group>
    );
  }
  const badgeShown = id === 'reset' && t < CUE.badgeOff && t >= CUE.outSwipe;
  return (
    <group position={p} rotation={r} scale={s}>
      <Phone screen={map} lit={lit} />
      {badgeShown ? <mesh position={BADGE} scale={[0.0118, 0.0118, 1]}><planeGeometry args={[1, 1]} /><meshBasicMaterial map={badgeTex} transparent depthWrite={false} toneMapped={false} /></mesh> : null}
      {fly}
      {popOn > 0 ? <Glow tex={tex} p={[BADGE[0], BADGE[1], BADGE[2] + 0.002]} size={0.05 * (0.6 + popOn)} color={id === 'tip' ? C.win : C.lose} o={0.75 * popOn} /> : null}
      {ghostGlow > 0 ? <Glow tex={tex} p={[BADGE[0], BADGE[1], BADGE[2] + 0.002]} size={0.045} color={C.lose} o={0.55 * ghostGlow} /> : null}
      {id === 'tip' && t >= CUE.badgeTip && t < CUE.swipeTip + 0.3 ? (
        <mesh position={[BADGE[0], BADGE[1], BADGE[2] + 0.001]} scale={E.back(seg(t, CUE.badgeTip, CUE.badgeTip + 0.35)) * 0.0105}>
          <ringGeometry args={[0.85, 1, 48]} /><meshBasicMaterial color={C.win} transparent opacity={0.9} toneMapped={false} />
        </mesh>
      ) : null}
    </group>
  );
};

/* ---------------------------------------------------------------- the two travellers */
const Two: React.FC<{ t: number; you: { x: number; z: number; y?: number; turn?: number; squash?: number; leanX?: number }; her: { x: number; z: number; y?: number; turn?: number; squash?: number; leanX?: number }; hideYou?: boolean }> = ({ you, her, hideYou }) => (
  <>
    {hideYou ? null : <Person x={you.x} z={you.z} y={you.y ?? 0} turn={you.turn ?? 0} squash={you.squash ?? 0} leanX={you.leanX ?? 0} color={YOU.c} wear={[...YOU.wear]} />}
    <Person x={her.x} z={her.z} y={her.y ?? 0} turn={her.turn ?? 0} squash={her.squash ?? 0} leanX={her.leanX ?? 0} color={HER.c} wear={[...HER.wear]} colors={HER.colors} />
  </>
);
/* a hopping walk from a to b */
const walkTo = (t: number, t0: number, dur: number, a: [number, number], b: [number, number], hops: number) => {
  const k = seg(t, t0, t0 + dur); const e = E.inOut(k); const h = hop(t, t0, t0 + dur, hops);
  const moving = k > 0 && k < 1;
  return { x: lerp(a[0], b[0], e), z: lerp(a[1], b[1], e), y: h * 0.16, squash: moving ? (1 - h) * 0.07 : 0, leanX: 0, lean: moving ? 0.08 : 0 };
};

const PlatformShots: React.FC<{ tex: Tex; t: number; id: string }> = ({ tex, t, id }) => {
  let you = { x: STAND.you[0], z: STAND.you[1], y: 0, turn: Math.PI, squash: 0, leanX: 0 };
  let her = { x: STAND.her[0], z: STAND.her[1], y: 0, turn: Math.PI, squash: 0, leanX: 0 };
  let trainX: number | null = null; let doors = 0; let phone: React.ReactNode = null;
  if (id === 'platform') {
    /* they walk in from the right, along the platform, and stop facing the track; the track is empty */
    const a = walkTo(t, CUE.walk + 0.1, 1.3, [7.4, 1.0], STAND.you, 5); const b = walkTo(t, CUE.walk, 1.4, [8.2, 1.3], STAND.her, 5);
    const turnK = E.inOut(seg(t, CUE.walk + 1.1, CUE.walk + 1.6));
    you = { ...you, x: a.x, z: a.z, y: a.y, squash: a.squash, turn: lerp(-Math.PI / 2, Math.PI, turnK) };
    her = { ...her, x: b.x, z: b.z, y: b.y, squash: b.squash, turn: lerp(-Math.PI / 2, Math.PI, turnK) };
  }
  if (id === 'today') {
    /* the train glides in behind the phone while he swipes; she gives a little hop on "husker" */
    const arr = S.today.start + 0.1, stop = S.today.end - 0.3;
    trainX = lerp(-30, -0.6, E.out(seg(t, arr, stop)));
    doors = 0;
    const nod = hop(t, CUE.nod, CUE.nod + 0.35, 1);
    her = { ...her, y: nod * 0.12, squash: -nod * 0.05 };
    const h = HELD(STAND.you[0], STAND.you[1]);
    const press = pulse(t, CUE.swipeT - 0.08, 0.3);
    phone = <LivePhone tex={tex} t={t} id={id} p={[h.p[0], h.p[1] - press * 0.01, h.p[2]]} r={h.r} s={HELD_S} />;
  }
  if (id === 'send') {
    /* the same platform, this time she is on the check-in too: the +1 rides above her head. Both hop onto the train */
    trainX = -0.6; doors = E.inOut(seg(t, S.send.start - 0.2, S.send.start + 0.35)) * (1 - E.inOut(seg(t, S.send.end - 0.95, S.send.end - 0.45)));
    const go = S.send.end - 2.45;   // they stay in frame through the line, then hop on; the doors close behind them
    const doorX = -0.6 + 3.25;   // right door of the middle car (car centred on the train's x)
    const ya = walkTo(t, go + 0.14, 1.2, STAND.you, [doorX - 0.22, -0.75], 5);
    const hb = walkTo(t, go, 1.2, STAND.her, [doorX + 0.22, -0.95], 5);
    const turnK = E.inOut(seg(t, go - 0.25, go + 0.1));
    you = { ...you, x: ya.x, z: ya.z, y: ya.y, squash: ya.squash, turn: Math.PI + lerp(0, 0.05, turnK) };
    her = { ...her, x: hb.x, z: hb.z, y: hb.y, squash: hb.squash, turn: Math.PI - lerp(0, 0.15, turnK) };
  }
  const plusAbove = id === 'send' ? E.back(seg(t, CUE.sendIn, CUE.sendIn + 0.35)) : 0;
  const badgeTex = React.useMemo(() => makeBadgeTex(), []);
  return (
    <Underground tex={tex} trainX={trainX} doors={doors}>
      <Two t={t} you={you} her={her} />
      {phone}
      {plusAbove > 0 ? (
        <sprite position={[her.x, 1.8 + her.y, her.z]} scale={[0.32 * plusAbove, 0.32 * plusAbove, 1]}><spriteMaterial map={badgeTex} transparent depthTest={false} toneMapped={false} /></sprite>
      ) : null}
      {plusAbove > 0 ? <Glow tex={tex} p={[her.x, 1.8 + her.y, her.z]} size={0.7} color={C.lose} o={0.25 * plusAbove} /> : null}
    </Underground>
  );
};

const HeroShots: React.FC<{ tex: Tex; t: number; id: string }> = ({ tex, t, id }) => {
  /* the phone big in frame on the platform; yesterday is a different trip, so no station sign, and a warmer light */
  const press = id === 'yesterday' ? pulse(t, CUE.tapIcon - 0.05, 0.25) + pulse(t, CUE.tapPlus - 0.05, 0.25) + pulse(t, CUE.swipeY, 0.35) * 0.6
    : id === 'tip' ? pulse(t, CUE.tapTip - 0.05, 0.25) + pulse(t, CUE.swipeTip, 0.35) * 0.6 : pulse(t, CUE.outSwipe, 0.35) * 0.6;
  const warm = id !== 'tip';
  return (
    <Underground tex={tex} warm={warm ? 1 : 0} trainX={null} sign={false}>
      <Two t={t} you={{ x: 2.6, z: -0.2, turn: 0.4 }} her={{ x: -1.6, z: -0.6, turn: 0.2 }} />
      <LivePhone tex={tex} t={t} id={id} p={[HERO.p[0], HERO.p[1], HERO.p[2] - press * 0.006]} r={[HERO.r[0] - press * 0.03, HERO.r[1], HERO.r[2]]} />
      <pointLight position={[HERO.p[0] + 0.3, HERO.p[1] + 0.4, HERO.p[2] + 0.6]} color="#fff" intensity={0.6} distance={2} decay={1.6} />
    </Underground>
  );
};

/* ---------------------------------------------------------------- inside the metro: the kit car, a dark tunnel outside */
const CarShots: React.FC<{ tex: Tex; t: number; id: string }> = ({ tex, t, id }) => {
  const youP = { x: CYOU[0], z: CYOU[1] }, herP = { x: CHER[0], z: CHER[1] };
  const startle = pulse(t, CUE.inspector + 0.5, 0.4);
  const ix = id === 'kontrol' ? tw(t, CUE.inspector, CUE.inspector + 1.0, 3.4, -0.7, E.out) : -0.7;
  const iy = id === 'kontrol' ? hop(t, CUE.inspector, CUE.inspector + 1.0, 4) * 0.12 : 0;
  const fineK = id === 'fine' ? seg(t, CUE.fine - 0.2, CUE.fine) : 0;
  const hit = id === 'fine' ? Math.abs(ring(t, CUE.fine, 0.12, 5, 9)) : 0;
  const lamps = [];
  for (const sgn of [-1, 1]) for (let i = 0; i < 6; i++) {
    const x = ((i * 4.3 - t * 16) % 26 + 26) % 26 - 13;
    lamps.push(<Box key={sgn + '_' + i} p={[x, 1.55, sgn * 1.9]} s={[1.6, 0.06, 0.02]} color="#000" emissive="#ffe9c4" ei={3} cast={false} receive={false} />);
  }
  const redRing = id === 'scan' ? seg(t, CUE.one + 0.15, CUE.one + 0.5) : id === 'fine' ? 1 : 0;
  return (
    <group>
      <color attach="background" args={['#05080a']} />
      <KitEnv mode="night" intensity={0.6} />
      <hemisphereLight args={['#fff1d8', '#2a3236', 0.9]} />
      <pointLight position={[-1.5, 2.15, 0]} color="#fff3dd" intensity={9} distance={8} decay={1.5} />
      <pointLight position={[1.8, 2.15, 0]} color="#fff3dd" intensity={7} distance={8} decay={1.5} />
      <RailCar kind="metro" mid cabin={1.4} />
      {lamps}
      <Person x={youP.x} z={youP.z} turn={Math.PI / 2} y={startle * 0.08} color={YOU.c} wear={[...YOU.wear]} />
      <Person x={herP.x} z={herP.z} turn={Math.PI / 2} y={startle * 0.06} squash={hit} color={HER.c} wear={[...HER.wear]} colors={HER.colors} />
      <Person x={ix} z={0.0} y={iy} turn={-Math.PI / 2} inspector wear={['scanner']} />
      {/* the phone, shown to the inspector */}
      {id !== 'kontrol' ? <LivePhone tex={tex} t={t} id="scan" p={CPH} r={[0, Math.PI / 2 + 0.3, 0]} s={1.15} /> : null}
      {redRing > 0 ? (
        <mesh position={[herP.x, 0.08, herP.z]} rotation={[-Math.PI / 2, 0, 0]} scale={E.back(redRing)}>
          <ringGeometry args={[0.4, 0.47, 48]} /><meshBasicMaterial color={C.lose} toneMapped={false} transparent opacity={0.95} />
        </mesh>
      ) : null}
      {fineK > 0 ? (
        <group position={[herP.x + 0.36, 0.95 + (1 - E.in(fineK)) * 1.3 + ring(t, CUE.fine, 0.03, 7, 10), herP.z]} rotation={[0, Math.PI / 2 - 0.35, (1 - E.in(fineK)) * 0.6 - 0.05]}>
          <Card map={tex.slip} w={0.3} h={0.42} p={[0, 0, 0]} emissive={0.4} />
        </group>
      ) : null}
      {id === 'fine' ? <pointLight position={[herP.x + 0.8, 1.4, herP.z]} color={C.lose} intensity={pulse(t, CUE.fine, 0.5) * 5} distance={4} decay={1.5} /> : null}
    </group>
  );
};

/* ---------------------------------------------------------------- the dark desk: hook, missing, complaint, board, verdict */
const DeskShots: React.FC<{ tex: Tex; t: number; id: string }> = ({ tex, t, id }) => {
  if (id === 'hook' || id === 'missing' || id === 'board') {
    const k = id === 'hook' ? E.out(seg(t, CUE.phoneIn, CUE.phoneIn + 0.35)) : 1;
    const wob = id === 'hook' ? ring(t, CUE.slam, 0.04, 9, 12) : 0;
    const circ = id === 'board' ? E.out(seg(t, CUE.circle - 0.1, CUE.circle + 0.3)) : 0;
    const bw = (() => { const v = new THREE.Vector3(...BADGE).multiplyScalar(DESK_PHONE_S); v.applyEuler(new THREE.Euler(-Math.PI / 2, 0, DESK_PHONE_YAW)); return [v.x + DESK_PHONE[0], v.y + DESK_PHONE[1], v.z + DESK_PHONE[2]] as V3; })();
    return (
      <Desk tex={tex} red={id === 'missing' ? (appAt(t, id).ghost ?? 0) * 0.8 : id === 'board' ? circ * 0.6 : pulse(t, 0, 0.4)}>
        <Card map={tex.slip} w={0.26} h={0.364} thick={0.003} p={DESK_SLIP} r={[-Math.PI / 2, 0, 0.12 + wob]} emissive={0.1} />
        <LivePhone tex={tex} t={t} id={id} p={[DESK_PHONE[0] + (1 - k) * 0.5, DESK_PHONE[1], DESK_PHONE[2] + (1 - k) * 0.1]} r={[-Math.PI / 2, 0, DESK_PHONE_YAW + (1 - k) * 0.4]} s={DESK_PHONE_S} lit={0.95} />
        {circ > 0 ? <Decal map={tex.ring} color={C.signal} w={0.075} h={0.075} p={[bw[0], 0.03, bw[2]]} r={[-Math.PI / 2, 0, 0.3]} o={circ} sx={lerp(1.5, 1, circ)} sy={lerp(1.5, 1, circ)} /> : null}
      </Desk>
    );
  }
  if (id === 'complaint') {
    const lk = E.out(seg(t, CUE.letter - 0.25, CUE.letter + 0.1));
    const gk = E.out(seg(t, CUE.log - 0.3, CUE.log + 0.05));
    const m1 = E.out(seg(t, CUE.mark1, CUE.mark1 + 0.22)), m2 = E.out(seg(t, CUE.mark2, CUE.mark2 + 0.22));
    const frame = E.back(seg(t, CUE.mark2 + 0.35, CUE.mark2 + 0.65));
    const LW = 0.5, LH = 0.311; const rowY = (py: number) => (0.5 - py / 560) * LH;
    return (
      <Desk tex={tex}>
        <Card map={tex.letter} w={0.39} h={0.5} thick={0.003} p={[-0.04, 0.004, 0.035 + (1 - lk) * 0.9]} r={[-Math.PI / 2, 0, 0.06]} emissive={0.08} />
        <group position={[0.05 + (1 - gk) * 0.9, 0.012, 0.215]} rotation={[-Math.PI / 2, 0, -0.06]} scale={0.88}>
          <Card map={tex.log} w={LW} h={LH} thick={0.003} p={[0, 0, 0]} emissive={0.12} />
          <Decal color={C.signal} w={0.46} h={0.046} p={[0, rowY(176), 0.003]} o={0.45} sx={Math.max(0.001, m1)} anchorLeft />
          <Decal color={C.signal} w={0.46} h={0.046} p={[0, rowY(304), 0.003]} o={0.45} sx={Math.max(0.001, m2)} anchorLeft />
          {frame > 0 ? <mesh position={[0, rowY(432), 0.004]} scale={[frame, frame, 1]}><planeGeometry args={[0.47, 0.062]} /><meshBasicMaterial color="#8e5bd6" transparent opacity={0.22} toneMapped={false} /></mesh> : null}
        </group>
      </Desk>
    );
  }
  /* verdict: five tokens, 3 "stå" and 2 "drop", then the stamp */
  const st = seg(t, CUE.stamp - 0.1, CUE.stamp);
  const tokens = [0, 1, 2, 3, 4].map((i) => {
    const a = CUE.vote + i * 0.12; const k = seg(t, a - 0.18, a); if (k <= 0) return null;
    const e = E.in(k); const x = -0.22 + i * 0.11 + (i > 2 ? 0.03 : 0); const z = -0.02 + (rnd(i) - 0.5) * 0.02;
    return <Decal key={i} map={i < 3 ? tex.tokenUp : tex.tokenDrop} w={0.085} h={0.085} p={[x, 0.006 + i * 0.0005 + (1 - e) * 0.6, z]} r={[-Math.PI / 2, 0, (rnd(i + 4) - 0.5) * 0.5]} />;
  });
  return (
    <Desk tex={tex} red={pulse(t, CUE.stamp, 0.6) * 1.4}>
      <Card map={tex.slip} w={0.26} h={0.364} thick={0.003} p={[0.02, 0.004, -0.22]} r={[-Math.PI / 2, 0, 0.1]} emissive={0.08} />
      {tokens}
      {st > 0 ? <Decal map={tex.fastholdt} w={0.5} h={0.164} p={[0.0, 0.03 + (1 - E.in(st)) * 0.5, -0.17]} r={[-Math.PI / 2, 0, 0.16]} sx={lerp(2.2, 1, E.in(st))} sy={lerp(2.2, 1, E.in(st))} o={clamp(st * 2)} /> : null}
    </Desk>
  );
};

const SET: Record<string, 'desk' | 'platform' | 'hero' | 'car'> = {
  hook: 'desk', missing: 'desk', complaint: 'desk', board: 'desk', verdict: 'desk',
  platform: 'platform', today: 'platform', send: 'platform',
  yesterday: 'hero', reset: 'hero', tip: 'hero',
  kontrol: 'car', scan: 'car', fine: 'car',
};
export const setOf = (id: string) => SET[id] ?? 'platform';
export const Story: React.FC<{ tex: Tex }> = ({ tex }) => {
  const t = useCurrentFrame() / FPS;
  const id = shotAt(t).id; const set = setOf(id);
  return (
    <>
      <Cam t={t} />
      {set === 'desk' ? <DeskShots tex={tex} t={t} id={id} /> : set === 'car' ? <CarShots tex={tex} t={t} id={id} /> : set === 'hero' ? <HeroShots tex={tex} t={t} id={id} /> : <PlatformShots tex={tex} t={t} id={id} />}
    </>
  );
};
export { Box, Glow };
