/* The story: 15 shots on four sets (the dark phone/desk set, the underground platform, inside the metro car, the desk).
   Dark and lit take turns: the stake, the moment and the verdict are dark with glow; the platform and the car are lit.
   Each shot is a camera (camAt) and what the actors do at time t.
   Times come from timeline.json (tools/timeline.py); nothing here has a number of seconds that the voice decides. */
import React from 'react';
import * as THREE from 'three';
import { useThree } from '@react-three/fiber';
import { useCurrentFrame } from 'remotion';
import { C, CUE, E, FPS, S, clamp, drift, hop, lerp, lerp3, pulse, ring, seg, shotAt } from './lib';
import { CarInside, Card, Decal, Desk, Glow, PhoneRig, Station } from './parts';
import { Person } from './kit';
import { TERMS_MARK, type Tex } from './tex';

type V3 = [number, number, number];
export type CamState = { p: V3; l: V3; fov: number; roll: number };
const mix = (a: CamState, b: CamState, k: number): CamState => ({ p: lerp3(a.p, b.p, k), l: lerp3(a.l, b.l, k), fov: lerp(a.fov, b.fov, k), roll: lerp(a.roll, b.roll, k) });
const cs = (p: V3, l: V3, fov = 30, roll = 0): CamState => ({ p, l, fov, roll });

/* ---------------------------------------------------------------- where things are */
/* the platform: you (coral) and the two colleagues stand here, facing the track (-Z) */
const SPOT = { you: [0.0, 1.0] as [number, number], c1: [-1.0, 1.15] as [number, number], c2: [-0.35, 1.85] as [number, number] };
/* the phone in the close shots on the platform: held at chest height in front of you, screen to the camera (+Z) */
const PH: V3 = [0, 1.32, 2.2];
const PH_A = cs([0.03, 1.375, 2.84], [0, 1.35, PH[2]], 30, 0.015), PH_B = cs([0.01, 1.365, 2.78], [0, 1.347, PH[2]], 30, 0);
/* the wide platform view: used for 'crew' and again for 'send' (same place, other ending) */
const WIDE_A = cs([5.0, 1.95, 2.9], [-1.6, 0.95, 0.5], 40), WIDE_B = cs([4.6, 1.9, 2.75], [-1.6, 0.95, 0.5], 40);
/* the dark set: the phone in the dark, upright as if held */
const VOID_PH: V3 = [0, 1.3, 0];
const HOOK_A = cs([0.0, 1.335, 0.62], [0, 1.338, 0], 30, 0.012), HOOK_B = cs([0.0, 1.33, 0.55], [0, 1.333, 0], 30, 0);
/* the car: the phone lies on your knee */

/* ---------------------------------------------------------------- camera per shot */
export const camAt = (t: number): CamState => {
  const sh = shotAt(t); const k = seg(t, sh.start, sh.end); let c: CamState;
  switch (sh.id) {
    case 'hook': c = mix(HOOK_A, HOOK_B, E.out(k)); c.p[1] += ring(t, CUE.dataOff0, 0.003, 10, 12); break;
    case 'para': {
      c = mix(HOOK_B, cs([0.0, 1.328, 0.5], [0, 1.33, 0], 30, 0), E.out(k));
      const w = E.in(seg(t, CUE.rewind, sh.end));              // the rewind: pulled up and away
      c.p[1] += w * 0.9; c.p[2] += w * 0.5; c.roll -= w * 0.5; break;
    }
    case 'crew': {
      c = mix(WIDE_A, WIDE_B, E.out(k));
      const w = 1 - E.out5(seg(t, sh.start, sh.start + 0.4));   // ...and lands here
      c.p[0] += w * 1.6; c.p[2] -= w * 1.2; c.roll += w * 0.22; break;
    }
    case 'batt': c = mix(cs([0.05, 1.4, 2.7], [0.02, 1.35, PH[2]], 30, 0.02), cs([0.06, 1.39, 2.62], [0.03, 1.35, PH[2]], 30, 0.01), E.out(k)); break;
    case 'swipe': c = mix(cs([4.0, 1.95, 3.2], [-0.4, 1.35, 1.0], 38), cs([3.7, 1.92, 3.05], [-0.4, 1.35, 1.0], 38), E.out(k)); break;
    case 'off': c = mix(PH_A, PH_B, E.out(k)); c.p[1] += ring(t, CUE.dataOff, 0.002, 10, 12) + ring(t, CUE.gpsOff, 0.002, 10, 12); break;
    case 'popup': c = mix(PH_B, cs([0.0, 1.36, 2.68], [0, 1.352, PH[2]], 30, 0), E.out(k)); break;
    case 'lost': c = mix(cs([-3.0, 1.5, 4.6], [2.0, 1.1, -1.4], 34), cs([-2.6, 1.5, 4.4], [3.0, 1.1, -1.4], 34), E.inOut(k)); break;
    case 'out': c = mix(cs([1.15, 1.5, 0.3], [0.15, 1.23, 0.25], 40, 0.01), cs([0.97, 1.5, 0.27], [0.56, 1.22, 0.25], 32, 0), E.inOut(k)); break;
    case 'check': {
      const a = cs([4.7, 1.72, -0.55], [-0.4, 1.15, 0.2], 34), b = cs([4.4, 1.7, -0.52], [-0.4, 1.15, 0.2], 34);
      c = mix(a, b, E.out(k)); const sk = ring(t, CUE.slip, 0.015, 11, 12); c.p[1] += sk; c.roll += sk; break;
    }
    case 'klage': c = mix(cs([-0.05, 1.25, 0.55], [0, 0, -0.08], 30, -0.03), cs([-0.02, 1.12, 0.5], [0, 0, -0.08], 30, -0.01), E.out(k)); break;
    case 'terms': c = mix(cs([0.02, 1.0, 0.42], [0.0, 0, -0.08], 30, 0.01), cs([0.03, 0.9, 0.38], [0.0, 0, -0.07], 30, 0), E.out(k)); break;
    case 'lose': { c = mix(cs([0.03, 0.9, 0.38], [0.0, 0, -0.07], 30, 0), cs([0.03, 0.96, 0.4], [0.0, 0, -0.07], 30, 0), E.out(k)); const sk = ring(t, CUE.stamp, 0.03, 10, 9); c.p[1] += sk; c.roll += sk * 0.6; break; }
    case 'tip': c = mix(PH_A, PH_B, E.out(k)); break;
    default: c = mix(WIDE_A, WIDE_B, E.out(k));   // 'send'
  }
  const small = sh.id === 'hook' || sh.id === 'para' || sh.id === 'batt' || sh.id === 'off' || sh.id === 'popup' || sh.id === 'tip' || sh.id === 'out';
  const a = small ? 0.0012 : sh.id === 'klage' || sh.id === 'terms' || sh.id === 'lose' ? 0.003 : 0.01;   // hand-held life, scaled to the size of the set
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

/* ---------------------------------------------------------------- the three figures */
const Crew: React.FC<{ t: number; walk?: number | null; lean?: number; gone?: boolean }> = ({ t, walk = null, lean = 0, gone }) => {
  if (gone) return null;
  /* walk = the time the walk starts: they come in from the right, one after another, and stop at their spots */
  const pose = (key: 'you' | 'c1' | 'c2', i: number) => {
    const [x, z] = SPOT[key];
    if (walk === null) return { x, z, y: 0, sq: 0, lz: 0 };
    const go = walk + i * 0.14; const dur = 1.1; const kk = seg(t, go, go + dur); const e = E.out(kk);
    const h = kk > 0 && kk < 1 ? hop(t, go, go + dur, 4) : 0;
    return { x: lerp(x - 4.6, x, e), z: lerp(z + 0.5, z, e), y: h * 0.12, sq: kk > 0 && kk < 1 ? (1 - h) * 0.06 : 0, lz: kk < 1 ? -0.16 * (1 - kk) : 0 };
  };
  const y = pose('you', 1), a = pose('c1', 0), b = pose('c2', 2);
  const idle = (n: number) => Math.sin(t * 2.1 + n) * 0.006;
  return (
    <>
      <Person x={y.x} z={y.z} y={y.y + idle(0)} squash={y.sq} lean={y.lz} color={C.you} wear={['backpack']} turn={Math.PI} />
      <Person x={a.x} z={a.z} y={a.y + idle(1)} squash={a.sq} lean={a.lz - lean * 0.18} color={C.p2} wear={['hair_short', 'bag']} turn={Math.PI + 0.5 - lean * 0.3} />
      <Person x={b.x} z={b.z} y={b.y + idle(2)} squash={b.sq} lean={b.lz + lean * 0.18} color={C.p3} wear={['hair_long']} turn={Math.PI - 0.6 + lean * 0.3} />
    </>
  );
};

/* ---------------------------------------------------------------- the dark phone set (hook, para) */
const Void: React.FC<{ tex: Tex; children?: React.ReactNode; glowColor?: string; glowO?: number }> = ({ tex, children, glowColor = C.cool, glowO = 0.25 }) => (
  <group>
    <color attach="background" args={['#05080b']} />
    <hemisphereLight args={['#8aa3b3', '#05080b', 0.35]} />
    <pointLight position={[-0.4, 1.6, 0.5]} color={C.cool} intensity={0.9} distance={3} decay={1.6} />
    <pointLight position={[0.5, 1.1, 0.3]} color={C.signal} intensity={0.5} distance={3} decay={1.6} />
    <Glow tex={tex} p={[VOID_PH[0], VOID_PH[1], VOID_PH[2] - 0.05]} size={0.5} color={glowColor} o={glowO} />
    {children}
  </group>
);
const HookShots: React.FC<{ tex: Tex; t: number; id: string }> = ({ tex, t, id }) => {
  const P = tex.phone;
  if (id === 'hook') {
    /* the everyday moment: battery red, a thumb on Mobildata, off it goes (on its word) */
    const off = t >= CUE.dataOff0;
    const touch = { at: [113, 253] as [number, number], k: seg(t, CUE.dataOff0 - 0.35, CUE.dataOff0 - 0.1) * (1 - seg(t, CUE.dataOff0 + 0.1, CUE.dataOff0 + 0.35)) };
    const tap = off ? ring(t, CUE.dataOff0, 0.002, 9, 12) : 0;
    return (
      <Void tex={tex} glowColor={off ? '#7f8c94' : '#8fd3e8'} glowO={0.3}>
        <group position={[VOID_PH[0], VOID_PH[1] + tap, VOID_PH[2]]} rotation={[-0.05, 0.08 + drift(t, 7, 0.01), drift(t, 8, 0.01)]}>
          <PhoneRig screen={off ? P.quickData : P.quickOn} touch={touch} />
        </group>
      </Void>
    );
  }
  /* para: the app comes up: checked in, green. Then the rewind pulls away. */
  const on = t >= CUE.appIn;
  return (
    <Void tex={tex} glowColor={on ? '#3fe08e' : '#7f8c94'} glowO={on ? 0.16 * (0.85 + 0.15 * Math.sin(t * 3)) : 0.2}>
      <group position={VOID_PH} rotation={[-0.05, 0.08 + drift(t, 7, 0.01), drift(t, 8, 0.01)]}>
        <PhoneRig screen={on ? P.doneOff : P.quickData} />
      </group>
    </Void>
  );
};

/* ---------------------------------------------------------------- the platform */
const PlatformShots: React.FC<{ tex: Tex; t: number; id: string }> = ({ tex, t, id }) => {
  const P = tex.phone;
  if (id === 'crew') return <Station tex={tex} trainX={null}><Crew t={t} walk={CUE.walk} /></Station>;
  if (id === 'swipe') {
    /* medium: the three of them, your phone held up big beside you; on "ser" the colleagues lean in */
    const done = t >= CUE.swipeDone;
    const knob = done ? null : E.inOut(seg(t, CUE.swipeDone - 0.45, CUE.swipeDone));
    const raise = E.back(seg(t, S.swipe.start + 0.05, S.swipe.start + 0.4));
    const lean = E.out(seg(t, CUE.see, CUE.see + 0.35));
    const joy = done ? ring(t, CUE.swipeDone, 0.02, 3, 6) : 0;
    return (
      <Station tex={tex} trainX={null}>
        <Crew t={t} lean={lean} />
        <group position={[SPOT.you[0] + 0.5, 1.72 + joy, SPOT.you[1] + 0.45]} rotation={[-0.06, 1.05, -0.03]} scale={5.2 * raise}>
          <PhoneRig screen={done ? P.done : P.idle} knob={knob} />
        </group>
        {done ? <pointLight position={[SPOT.you[0] + 1.0, 1.8, SPOT.you[1] + 0.7]} color={C.win} intensity={pulse(t, CUE.swipeDone, 0.7) * 6} distance={4} decay={1.5} /> : null}
      </Station>
    );
  }
  if (id === 'lost') {
    /* the doors close, the train pulls out to the right with the three on board */
    const doors = 1 - E.inOut(seg(t, CUE.doors, CUE.doors + 0.35));
    const dt = Math.max(0, t - CUE.go); const x = 2.2 * dt * dt + 0.4 * dt;
    return <Station tex={tex} trainX={x} doors={doors} />;
  }
  if (id === 'send') {
    /* the same view as 'crew': the train is in, they step on one after another, the doors close, it leaves.
       This time the app keeps working (the 'tip' shot before showed it). */
    const doors = 1 - E.inOut(seg(t, CUE.go2 - 0.45, CUE.go2 - 0.1));
    const dt = Math.max(0, t - CUE.go2); const x = 2.2 * dt * dt + 0.4 * dt;
    const DOOR: [number, number] = [-3.25, -0.2];
    const walker = (key: 'you' | 'c1' | 'c2', i: number, color: string, wear: any) => {
      const [sx, sz] = SPOT[key]; const go = CUE.board + i * 0.16; const kk = seg(t, go, go + 0.75); const e = E.inOut(kk);
      if (kk >= 1) return null;
      const h = kk > 0 ? hop(t, go, go + 0.75, 3) : 0;
      const turn = kk > 0 ? Math.PI + Math.atan2(DOOR[0] - sx, DOOR[1] - sz) - Math.PI : Math.PI;
      return <Person key={key} x={lerp(sx, DOOR[0], e)} z={lerp(sz, DOOR[1], e)} y={h * 0.12} squash={kk > 0 ? (1 - h) * 0.06 : 0} color={color} wear={wear} turn={turn} />;
    };
    return (
      <Station tex={tex} trainX={x} doors={doors}>
        {walker('c1', 0, C.p2, ['hair_short', 'bag'])}{walker('c2', 1, C.p3, ['hair_long'])}{walker('you', 2, C.you, ['backpack'])}
      </Station>
    );
  }
  /* the close phone shots: batt, off, popup, tip. The phone in front of you, the platform and track behind. */
  let screen = P.lowBatt; let touch: { at: [number, number]; k: number } | null = null; let dialog = 0;
  if (id === 'batt') screen = P.lowBatt;
  if (id === 'off') {
    screen = t >= CUE.gpsOff ? P.quickOff : t >= CUE.dataOff ? P.quickData : P.quickOn;
    const at = t < CUE.dataOff + 0.15 ? CUE.dataOff : CUE.gpsOff;
    touch = { at: at === CUE.dataOff ? [113, 253] : [295, 253], k: seg(t, at - 0.3, at - 0.08) * (1 - seg(t, at + 0.08, at + 0.25)) };
  }
  if (id === 'popup') { screen = P.quickOff; dialog = E.out(seg(t, CUE.popup, CUE.popup + 0.35)); }
  if (id === 'tip') screen = t >= CUE.tipOk ? P.quickOn : P.done;
  const tap = id === 'off' ? ring(t, CUE.dataOff, 0.0015, 9, 12) + ring(t, CUE.gpsOff, 0.0015, 9, 12) : 0;
  const mk = seg(t, CUE.better, CUE.better + 0.45);
  return (
    <Station tex={tex} trainX={0} doors={1}>
      <group position={[PH[0], PH[1] + tap, PH[2]]} rotation={[-0.08, 0.06 + drift(t, 7, 0.012), drift(t, 8, 0.01)]}>
        <PhoneRig screen={screen} touch={touch} lit={id === 'batt' ? 1 : 1}>
          {dialog > 0 ? (
            <group position={[0, -0.03 + (1 - dialog) * -0.04, 0.0075]} scale={0.92 + dialog * 0.08}>
              <Decal map={tex.dialog} w={0.0632} h={0.0499} p={[0, 0, 0]} o={clamp(dialog * 1.5)} />
              {/* the marker on "For a better experience": the words line 7 quotes */}
              {mk > 0 ? <Decal color={C.signal} w={0.05} h={0.016} p={[-0.0057, 0.0095, 0.0004]} o={0.4} sx={mk} anchorLeft /> : null}
            </group>
          ) : null}
        </PhoneRig>
      </group>
      {id === 'batt' ? <pointLight position={[0.0, 1.3, 2.4]} color={C.lose} intensity={0.3 + pulse(t, CUE.battPulse, 0.5) * 1.2} distance={1.5} decay={1.6} /> : null}
      {id === 'tip' && t >= CUE.tipOk ? <pointLight position={[0.0, 1.3, 2.4]} color="#8fd3e8" intensity={pulse(t, CUE.tipOk, 0.6) * 1.2} distance={1.5} decay={1.6} /> : null}
    </Station>
  );
};

/* ---------------------------------------------------------------- inside the car
   The aisle runs along X; the benches are along the sides (z = +-0.97). The three stand in the aisle near a door. */
const IN = { you: [0.6, 0.25] as [number, number], c1: [-3.0, -0.35] as [number, number], c2: [-3.6, 0.3] as [number, number] };
export const HAND: V3 = [0.6, 1.2, 0.25];   // your phone, held low, screen up (POV in 'out')
const CarShots: React.FC<{ tex: Tex; t: number; id: string }> = ({ tex, t, id }) => {
  const P = tex.phone;
  const talk = (n: number) => Math.sin(t * 3.1 + n * 2) * 0.03;    // the colleagues chat: small turns and bobs
  if (id === 'out') {
    /* THE moment. You look down at the phone in your hand. Green, then, with no banner and no sound, the empty
       check-in screen. The colleagues keep talking: nobody notices. */
    const flipped = t >= CUE.flip;
    const dim = 1 - 0.25 * seg(t, CUE.flip, CUE.flip + 0.4);
    return (
      <CarInside tex={tex} t={t} light={0.6}>
        <Person x={IN.c1[0]} z={IN.c1[1]} y={Math.abs(talk(1)) * 0.6} color={C.p2} wear={['hair_short', 'bag']} turn={Math.PI / 2 - 0.5 + talk(1)} />
        <Person x={IN.c2[0]} z={IN.c2[1]} y={Math.abs(talk(2)) * 0.6} color={C.p3} wear={['hair_long']} turn={Math.PI / 2 + 0.3 + talk(2)} />
        {/* flat, screen up, top pointing away from you (-X), then tipped towards your eyes */}
        <group position={HAND} rotation={[0, 0, -0.55 + drift(t, 9, 0.02)]}><group rotation={[0, Math.PI / 2 + 0.08, 0]}><group rotation={[-Math.PI / 2, 0, 0]}>
          <PhoneRig screen={flipped ? P.idleOff : P.doneOff} lit={0.95 * dim} />
        </group></group></group>
        <Glow tex={tex} p={[HAND[0], HAND[1] + 0.02, HAND[2]]} size={0.35} color={flipped ? '#7f8c94' : '#3fe08e'} o={flipped ? 0.06 : 0.16} />
      </CarInside>
    );
  }
  /* check: the inspector comes down the aisle; your screen is turned to him; the slip */
  const ins = E.out(seg(t, CUE.inspector, CUE.inspector + 0.9));
  const showK = E.back(seg(t, CUE.show, CUE.show + 0.35));
  const sl = seg(t, CUE.slip - 0.18, CUE.slip);
  return (
    <CarInside tex={tex} t={t} light={1}>
      <Person x={0.45} z={0.35} color={C.you} wear={['backpack']} turn={-Math.PI / 2 + 0.2} squash={t >= CUE.slip ? ring(t, CUE.slip, 0.05, 6, 8) : 0} />
      <Person x={0.2} z={0.85} y={Math.abs(talk(1)) * 0.3} color={C.p2} wear={['hair_short', 'bag']} turn={-Math.PI / 2 - 0.5} />
      <Person x={-0.35} z={0.78} color={C.p3} wear={['hair_long']} turn={-Math.PI / 2 - 0.9} />
      <Person x={lerp(-4.6, -0.6, ins)} z={-0.05} y={hop(t, CUE.inspector, CUE.inspector + 0.9, 4) * 0.07} inspector wear={['scanner']} turn={Math.PI / 2} lean={ins < 1 ? -0.06 : 0} />
      {showK > 0 ? (
        <group position={[0.05, 1.42, 0.05]} rotation={[0, Math.PI / 2 - 0.12, 0]} scale={3.4 * showK}><PhoneRig screen={P.idleOff} /></group>
      ) : null}
      {sl > 0 ? <Card map={tex.slip} w={0.18} h={0.252} thick={0.003} p={[-0.2, 1.05 + (1 - E.out(sl)) * 0.3, -0.2]} r={[0, 1.35, (1 - E.out(sl)) * 0.5 + ring(t, CUE.slip, 0.06, 8, 10)]} scale={1.6} emissive={0.15} /> : null}
    </CarInside>
  );
};

/* ---------------------------------------------------------------- the desk: complaint, terms, stamp */
const DeskShots: React.FC<{ tex: Tex; t: number; id: string }> = ({ tex, t, id }) => {
  const inL = E.out5(seg(t, CUE.letter - 0.1, CUE.letter + 0.4));
  const tIn = E.out5(seg(t, S.terms.start - 0.05, S.terms.start + 0.35));
  const st = seg(t, CUE.stamp - 0.1, CUE.stamp);
  const showTerms = id !== 'klage';
  /* the marker sweeps the two lines, one after the other */
  const m1 = seg(t, CUE.mark, CUE.mark + 0.35), m2 = seg(t, CUE.mark + 0.3, CUE.mark + 0.7);
  const TW = 0.26, TH = TW * (1000 / 760); const px2 = (x: number, y: number): [number, number] => [(x / 760 - 0.5) * TW, (0.5 - y / 1000) * TH];
  return (
    <Desk tex={tex} red={pulse(t, CUE.stamp, 0.6) * 1.6} lamp={18}>
      <Card map={tex.letter} w={0.21} h={0.297} thick={0.003} p={[-0.05 + (1 - inL) * -0.4, 0.004, 0.0 + (1 - inL) * 0.2]} r={[-Math.PI / 2, 0, 0.06 - (1 - inL) * 0.5]} emissive={0.06} />
      <Card map={tex.slip} w={0.14} h={0.196} thick={0.003} p={[0.1, 0.002, 0.07]} r={[-Math.PI / 2, 0, -0.15]} emissive={0.06} />
      {showTerms ? (
        <group position={[0.0 + (1 - tIn) * 0.45, 0.009, -0.07]} rotation={[-Math.PI / 2, 0, -0.02 + (1 - tIn) * 0.4]}>
          <Card map={tex.terms} w={TW} h={TH} thick={0.002} p={[0, 0, 0]} r={[0, 0, 0]} emissive={0.08} />
          {[m1, m2].map((m, i) => {
            if (m <= 0) return null; const mk = TERMS_MARK[i]; const [x, y] = px2(mk.x, mk.y - 13);
            return <Decal key={i} color={C.signal} w={(mk.w / 760) * TW} h={0.0145} p={[x + ((mk.w / 760) * TW) / 2, y, 0.0022]} o={0.42} sx={m} anchorLeft />;
          })}
          {st > 0 ? <Decal map={tex.staar} w={0.2} h={0.0556} p={[0.0, -0.05, 0.003 + (1 - E.in(st)) * 0.2]} r={[0, 0, 0.12]} sx={lerp(2.2, 1, E.in(st))} sy={lerp(2.2, 1, E.in(st))} o={clamp(st * 2)} /> : null}
        </group>
      ) : null}
    </Desk>
  );
};

const SET: Record<string, 'void' | 'platform' | 'car' | 'desk'> = {
  hook: 'void', para: 'void', crew: 'platform', batt: 'platform', swipe: 'platform', off: 'platform', popup: 'platform', lost: 'platform',
  out: 'car', check: 'car', klage: 'desk', terms: 'desk', lose: 'desk', tip: 'platform', send: 'platform',
};
export const setOf = (id: string) => SET[id];
export const Story: React.FC<{ tex: Tex }> = ({ tex }) => {
  const t = useCurrentFrame() / FPS;
  const id = shotAt(t).id; const set = SET[id];
  return (
    <>
      <Cam t={t} />
      {set === 'void' ? <HookShots tex={tex} t={t} id={id} /> : set === 'car' ? <CarShots tex={tex} t={t} id={id} /> : set === 'desk' ? <DeskShots tex={tex} t={t} id={id} /> : <PlatformShots tex={tex} t={t} id={id} />}
    </>
  );
};
