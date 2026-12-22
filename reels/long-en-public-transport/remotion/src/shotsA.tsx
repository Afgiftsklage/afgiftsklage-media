/* Shots, part A: intro to rule 5. Each shot = a camera, what the actors do (3D) and what is written on top (flat).
   Every time is a spoken word: W(section, line, 'word') or L(section, line).start. */
import React from 'react';
import { PhoneClose, walk, metroIn, busIn, type WP } from './longform';
import * as THREE from 'three';
import { C, E, L, PLATES, S, W, clamp, hop, lerp, lerp3, pulse, ring, seg, tw } from './lib';
import { useCurrentFrame } from 'remotion';
import { BusSet, CarSet, DarkSet, Field, Glow, HAND, Held, HeroPhone, Hex, Machine, Person, Phone, PlatformSet, Sheet, T, Tourist, type CamState, type V3 } from './props';
import { Big, Case, Chip, Dot, List, PopChip, SHADOW, abs, pop } from './ui';

export type Def = { look: 'day' | 'dark'; cam: (t: number, k: number) => CamState; three: React.FC<{ t: number; c: CamState }>; flat?: React.FC<{ t: number }> };
/* the 3 seconds as a stopwatch: the bus has left, then the check-in lands */
const Late: React.FC<{ t: number; a: number; b: number }> = ({ t, a, b }) => {
  if (t < a || t > b) return null;
  const inn = E.out5(seg(t, a, a + 0.35)); const out = clamp((b - t) / 0.25);
  const run = seg(t, a + 0.3, a + 1.6); const sec = 3 * E.out(run); const done = run >= 1;
  const r = 54, cir = 2 * Math.PI * r;
  return (
    <div style={{ ...abs, left: 56, top: 150, display: 'flex', alignItems: 'center', gap: 26, padding: '20px 30px 20px 20px', borderRadius: 22, background: 'rgba(8,14,19,.78)', border: `2px solid ${done ? '#ff7a6b' : 'rgba(255,255,255,.2)'}`, opacity: inn * out, translate: `${(1 - inn) * -30}px 0` }}>
      <svg width={2 * r + 20} height={2 * r + 20}>
        <circle cx={r + 10} cy={r + 10} r={r} fill="none" stroke="rgba(255,255,255,.16)" strokeWidth={12} />
        <circle cx={r + 10} cy={r + 10} r={r} fill="none" stroke="#ff7a6b" strokeWidth={12} strokeLinecap="round" strokeDasharray={`${cir * (sec / 3) * 0.999} ${cir}`} transform={`rotate(-90 ${r + 10} ${r + 10})`} />
      </svg>
      <div>
        <div style={{ fontSize: 84, fontWeight: 900, lineHeight: 1, fontVariantNumeric: 'tabular-nums', color: done ? '#ff7a6b' : '#fff' }}>+{sec.toFixed(1)} s</div>
        <div style={{ marginTop: 8, fontSize: 30, fontWeight: 700, color: C.muted }}>after the bus left the stop</div>
      </div>
    </div>
  );
};

export const cs = (p: V3, l: V3, fov = 30, roll = 0): CamState => ({ p, l, fov, roll });
export const mix = (a: CamState, b: CamState, k: number): CamState => ({ p: lerp3(a.p, b.p, k), l: lerp3(a.l, b.l, k), fov: lerp(a.fov, b.fov, k), roll: lerp(a.roll, b.roll, k) });
/* a figure hopping from a to b between t0 and t1 */
export const go = (t: number, t0: number, t1: number, a: number[], b: number[], n = 4) => {
  const k = seg(t, t0, t1); const e = E.inOut(k); const h = hop(t, t0, t1, n); const moving = k > 0 && k < 1;
  return { x: lerp(a[0], b[0], e), z: lerp(a[1], b[1], e), y: h * 0.18, squash: moving ? (1 - h) * 0.07 : 0, leanX: moving ? -0.1 : 0, k };
};
export const Mark: React.FC<{ p: V3; ok: boolean; s?: number; at: number; t: number }> = ({ p, ok, s = 0.5, at, t }) => {
  const k = pop(t, at, 0.3); if (k <= 0) return null;
  return <sprite position={p} scale={[s * k, s * k, 1]}><spriteMaterial map={T.mark(ok)} transparent toneMapped={false} depthTest={false} /></sprite>;
};
/* Her phone. With a traveller in the scene the camera swings in over her shoulder (`up` 0..1) and the phone in her hand
   becomes the readable one. With nobody in the scene (`far`), the phone is held up at the right of the frame instead. */
export const Hold: React.FC<{ c: CamState; up?: number; x?: number; children: React.ReactNode; s?: number; far?: boolean; side?: number; t?: number }> = ({ c, up = 1, x = 0.17, children, s = 1, far = false, side = 1 }) => {
  const frame = useCurrentFrame(); const linked = !far && HAND.frame === frame;
  React.useLayoutEffect(() => { if (linked && HAND.mini) HAND.mini.visible = up <= 0.001; });
  if (linked) return <PhoneClose who={HAND.who} up={clamp(up)} t={frame / 30} side={side}>{children}</PhoneClose>;
  const f = Math.tan((c.fov * Math.PI) / 360) / Math.tan(Math.PI / 12);   // keeps the same size on screen at any lens
  return <Held c={c} x={x * f} y={lerp(-0.42, -0.012, E.out(clamp(up))) * f} d={0.62} yaw={-0.22} roll={0.04}><group scale={1.45 * f * s}>{children}</group></Held>;
};
/* a sheet that drops onto the desk at time `at` */
export const Drop: React.FC<{ t: number; at: number; map: THREE.Texture; w: number; h: number; p: V3; rz?: number }> = ({ t, at, map, w, h, p, rz = 0 }) => {
  if (t < at - 0.2) return null; const k = E.in(seg(t, at - 0.2, at));
  return <Sheet map={map} w={w} h={h} p={[p[0], p[1] + (1 - k) * 1.3, p[2] + (1 - k) * 0.5]} rz={rz + (1 - k) * 0.3} s={lerp(1.5, 1, k)} />;
};
export const Stamp: React.FC<{ t: number; at: number; label: string; color?: string; p: V3; rz?: number; w?: number }> = ({ t, at, label, color = C.lose, p, rz = -0.2, w = 0.62 }) => {
  if (t < at - 0.12) return null; const k = E.in(seg(t, at - 0.12, at));
  return <Sheet map={T.stamp(label, color)} w={w} h={w * 0.29} p={[p[0], p[1] + 0.02 + (1 - k) * 0.5, p[2]]} rz={rz} s={lerp(1.7, 1, k)} lit o={clamp(k * 1.5)} />;
};
const PLAT = cs([5.8, 1.9, 6.8], [-0.6, 1.2, -0.6], 30);
const BUS = cs([10.6, 2.2, 8.8], [3.0, 1.35, 1.0], 30);
const DESK = cs([0, 3.3, 1.9], [0, 0, 0.1], 30);
const CAR = cs([0.9, 1.55, 0.32], [-4, 1.15, -0.05], 44);
const AT_DOOR = [0, 1.5], IN_CAR = [0, -1.25], AT_STOP = [4.3, 2.35];
const others = (t: number) => <><Person x={-5.2} z={2.4} color={C.p2} wear={['scarf']} turn={2.4} /><Person x={-6.1} z={2.1} color={C.p4} wear={['bag', 'hair_long']} turn={-2.2} /></>;
/* the visitor steps on (0 = on the platform, 1 = inside); the car floor is 6 cm up */
const Boarder: React.FC<{ t: number; t0: number; dur?: number; back?: boolean; x?: number; color?: string; withCase?: boolean }> = ({ t, t0, dur = 1.6, back, x = 0, color, withCase = true }) => {
  const inP: WP[] = [[x, AT_DOOR[1], 0], [x, 0.25, 0], [x, -0.45, 0.06], [x + 0.55, -1.3, 0.06]];
  const m = walk(t, t0, back ? [...inP].reverse() : inP, { speed: 3.1 / Math.max(0.6, dur - 0.25), face0: back ? -2.5 : Math.PI, face1: back ? 0 : -2.2 });
  return <Tourist x={m.x} z={m.z} y={m.hopY} ground={m.ground} squash={m.squash} leanX={m.leanX} turn={m.turn} case={withCase} color={color} />;
};

export const A: Record<string, Def> = {
  /* ------------------------------------------------------------ intro */
  i_board: {
    look: 'day',
    cam: (t, k) => mix(cs([6.6, 2.0, 7.6], [-0.6, 1.2, -0.6], 30), cs([5.2, 1.8, 6.2], [-0.5, 1.2, -0.7], 30), E.out(k)),
    three: ({ t, c }) => {
      const a = W('intro', 0, 'feels') - 0.3;
      return (
        <PlatformSet>
          <Boarder t={t} t0={0.5} dur={1.7} />{others(t)}
          <Hold far c={c} up={seg(t, a, a + 0.45)}><HeroPhone kind="buy" k={seg(t, a + 0.9, a + 1.5)} t={t} /></Hold>
        </PlatformSet>
      );
    },
    flat: ({ t }) => {
      const k = E.out5(seg(t, 0.1, 0.6)); const o = k * clamp((S.i_board.end - 0.15 - t) / 0.25);
      return (
        <div style={{ ...abs, left: 70, top: 56, opacity: o, translate: `${(1 - k) * -30}px 0`, textShadow: SHADOW }}>
          <div style={{ display: 'inline-block', fontSize: 28, fontWeight: 850 as any, letterSpacing: '.12em', color: '#11161b', background: C.signal, padding: '7px 15px', borderRadius: 7, textShadow: 'none' }}>VISITOR GUIDE</div>
          <div style={{ marginTop: 14, fontSize: 76, fontWeight: 880 as any, fontStretch: '106%', letterSpacing: '-.03em', lineHeight: 1.02 }}>Using public transport<br />in Denmark?</div>
        </div>
      );
    },
  },
  i_slips: {
    look: 'dark',
    cam: (t, k) => {
      const c = mix(cs([0, 3.5, 2.0], [0, 0, 0.1], 30), cs([0, 3.2, 1.8], [0, 0, 0.1], 30), E.out(k));
      const sk = ring(t, W('intro', 1, '750'), 0.03, 11, 10) + ring(t, W('intro', 1, '1,000'), 0.03, 11, 10); c.p[1] += sk; c.roll += sk * 0.6; return c;
    },
    three: ({ t }) => (
      <DarkSet spot={[0, 6, 2.5]} power={170}>
        <Drop t={t} at={W('intro', 1, '750')} map={T.slip('750 kr.', 'Metro')} w={0.95} h={1.33} p={[-0.72, 0.01, 0.0]} rz={0.08} />
        <Drop t={t} at={W('intro', 1, '1,000')} map={T.slip('1,000 kr.', 'City bus')} w={0.95} h={1.33} p={[0.72, 0.012, -0.03]} rz={-0.07} />
        <Glow p={[0, 0.3, -0.6]} s={3.6} color={C.signal} o={0.1 + 0.12 * seg(t, W('intro', 1, '750'), W('intro', 1, '750') + 0.3)} />
      </DarkSet>
    ),
  },
  i_rules: {
    look: 'dark',
    cam: (t, k) => mix(cs([0, 3.5, 2.0], [0, 0, 0.0], 30), cs([0, 3.25, 1.85], [0, 0, 0.0], 30), E.out(k)),
    three: ({ t }) => {
      const a = W('intro', 2, '6') - 0.15; const up = E.inOut(seg(t, L('intro', 3).start - 0.2, L('intro', 3).start + 0.4));
      return (
        <DarkSet spot={[0, 6, 2.5]} power={150}>
          {[1, 2, 3, 4, 5, 6].map((n, i) => { const k = pop(t, a + i * 0.11, 0.34); return k > 0 ? <Sheet key={n} map={T.pip(String(n))} w={0.4} h={0.4} p={[(i - 2.5) * 0.5, 0.02, lerp(0.15, -0.42, up)]} s={k * lerp(1, 0.8, up)} lit /> : null; })}
          <Glow p={[0, 0.2, 0]} s={4} color={C.signal} o={0.12} />
        </DarkSet>
      );
    },
    flat: ({ t }) => (
      <>
        <Big t={t} a={W('intro', 2, '6') - 0.1} b={L('intro', 3).start - 0.1} x={960} y={150} align="center" size={130}>6 rules</Big>
        <List t={t} x={520} y={600} width={880} size={46} rows={[{ at: W('intro', 3, 'what') - 0.1, text: 'What an inspection looks like', mark: '+' }, { at: W('intro', 3, 'what', 1) - 0.1, text: 'What to do if you get a fine', mark: '+' }]} />
      </>
    ),
  },
  /* ------------------------------------------------------------ rule 1 */
  r1_stop: {
    look: 'day',
    cam: (t, k) => mix(cs([11.6, 2.5, 9.6], [3.0, 1.35, 1.0], 30), BUS, E.out(k)),
    three: ({ t, c }) => {
      const sh = S.r1_stop; const k = E.out(seg(t, sh.start + 0.6, sh.end - 0.5));
      return (
        <BusSet busX={lerp(-34, 0, k)} doors={seg(t, sh.end - 0.45, sh.end)}>
          <Tourist x={AT_STOP[0]} z={AT_STOP[1]} ground={0.14} />
          <Hold c={c} up={seg(t, sh.start + 1.4, sh.start + 1.9)}><HeroPhone kind="ticket" t={t} /></Hold>
        </BusSet>
      );
    },
  },
  r1_open: {
    look: 'day',
    cam: (t, k) => mix(cs([10.5, 6.2, 11.5], [-1.5, 0.4, 0.2], 32), cs([8.8, 5.2, 10], [-1.5, 0.5, 0.2], 32), E.out(k)),
    three: ({ t }) => {
      const s0 = S.r1_open.start; const cols = [C.you, C.p2, C.p3, C.p4, C.p5, '#7fc28a', C.p2, C.p3];
      const doorX = [0, 0, -6.5, -6.5, 6.8, 0, -6.5, 6.8];
      return (
        <PlatformSet>
          {cols.map((col, i) => {
            const from = [doorX[i] + (i % 3 - 1) * 1.6 + 0.8, 2.6 + (i % 4) * 0.55]; const t0 = s0 + 0.8 + i * 0.95;
            const m = walk(t, t0, metroIn(from as [number, number], doorX[i], [doorX[i] + (i % 2 ? -0.6 : 0.6), -1.3 - (i % 2) * 0.25]), { speed: 1.35 + (i % 3) * 0.12, face0: Math.PI + 0.3 * ((i % 3) - 1), face1: i % 2 ? Math.PI / 2 : -Math.PI / 2 });
            return <Person key={i} x={m.x} z={m.z} y={m.y} color={col} squash={m.squash} leanX={m.leanX} turn={m.turn} wear={i % 3 === 0 ? ['backpack'] : i % 3 === 1 ? ['scarf', 'hair_long'] : ['beanie']} />;
          })}
        </PlatformSet>
      );
    },
    flat: ({ t }) => <PopChip t={t} a={L('r1', 2).start - 0.05} x={56} y={150} size={40}><Dot c={C.signal} /><span>Often no gates</span></PopChip>,
  },
  r1_buy: {
    look: 'day',
    cam: (t, k) => mix(cs([3.4, 2.0, 7.4], [-3.0, 1.1, 4.1], 30), cs([2.8, 1.9, 6.9], [-3.0, 1.1, 4.1], 30), E.out(k)),
    three: ({ t, c }) => {
      const a = W('r1', 4, 'machines') - 0.2, b = W('r1', 4, 'apps') - 0.5; const k = pop(t, a + 0.3, 0.4);
      return (
        <PlatformSet trainX={null} machine active={seg(t, a - 0.4, a)} print={seg(t, a + 0.1, a + 1.1)} take={seg(t, a + 1.6, a + 2.2)}>
          <Tourist x={-2.7} z={4.9} turn={Math.PI + 0.5} y={pulse(t, a + 1.6, 0.4) * 0.05} leanX={-0.12 * pulse(t, a + 1.5, 0.7)} />
          <Hold c={c} up={seg(t, b, b + 0.45)}><HeroPhone kind="ticket" t={t} /></Hold>
        </PlatformSet>
      );
    },
  },
  r1_checkin: {
    look: 'day',
    cam: (t, k) => mix(BUS, cs([9.8, 2.0, 8.0], [3.2, 1.35, 1.0], 30), E.out(k)),
    three: ({ t, c }) => {
      const a = W('r1', 6, 'check-in', 1) - 0.4; const b = W('r1', 6, 'finished') - 0.05;
      const m = walk(t, b, busIn(AT_STOP as [number, number]), { speed: 1.4, face0: Math.PI, face1: Math.PI / 2 }); const leave = m.t1 + 0.35; const busX = tw(t, leave, leave + 3, 0, 42, E.in);
      const inside = m.k >= 1;
      return (
        <BusSet busX={busX} doors={1 - seg(t, leave - 0.5, leave)}>
          <group position={[inside ? busX : 0, 0, 0]}><Tourist off={[inside ? busX : 0, 0, 0]} x={m.x} z={m.z} y={m.hopY} ground={m.ground} squash={m.squash} leanX={m.leanX} turn={m.turn} /></group>
          <Hold c={c} up={seg(t, S.r1_checkin.start + 0.4, S.r1_checkin.start + 0.41) * (1 - seg(t, b - 0.15, b - 0.14))}><HeroPhone kind="checkin" k={seg(t, a, a + 1.1)} t={t} /></Hold>
        </BusSet>
      );
    },
    flat: ({ t }) => <PopChip t={t} a={W('r1', 6, 'finished') - 0.1} b={S.r1_checkin.end - 0.2} x={56} y={150} size={40} border={C.win}><Dot c={C.win} /><span>Checked in first. Then board.</span></PopChip>,
  },
  /* ------------------------------------------------------------ the 253 decisions */
  st_field: {
    look: 'dark',
    cam: (t, k) => mix(cs([0, 12.5, 12.5], [0, 0, 2.2], 30), cs([0, 10.8, 11], [0, 0, 2.0], 30), E.out(k)),
    three: ({ t }) => {
      const a = W('stat', 1, '72');
      return <DarkSet spot={[0, 14, 6]} power={520} warm={null}><Field color={C.signal} lit={(i) => (i < 72 ? E.out(seg(t, a + i * 0.018, a + i * 0.018 + 0.3)) : 0)} hop={(i) => (i < 72 ? pulse(t, a + i * 0.018, 0.3) * 0.25 : 0)} /></DarkSet>;
    },
    flat: ({ t }) => (
      <>
        <PopChip t={t} a={S.st_field.start + 1.2} right={56} y={46} size={30}><span style={{ color: C.muted }}>Complaints board decisions</span><span>Aug 2025 to Oct 2026</span></PopChip>
        <Big t={t} a={W('stat', 1, '72') - 0.05} x={90} y={PLATES ? 175 : 120} size={140} label="checked in too late in the app">72 of 253</Big>
      </>
    ),
  },
  st_3sec: {
    look: 'day',
    cam: (t, k) => mix(BUS, cs([11.4, 2.3, 9.4], [3.6, 1.35, 1.0], 30), E.inOut(k)),
    three: ({ t, c }) => {
      const leave = L('stat', 3).start - 0.3; const busX = tw(t, leave, leave + 3.2, 0, 46, E.in); const a = W('stat', 3, 'registered') - 0.2;
      return (
        <BusSet busX={busX} doors={1 - seg(t, leave - 0.6, leave - 0.1)}>
          <group position={[busX, 0, 0]}><Tourist off={[busX, 0, 0]} x={4.15} z={0.55} ground={0.4} /></group>
          <Hold far c={c} up={seg(t, S.st_3sec.start + 0.3, S.st_3sec.start + 0.8)}><HeroPhone kind="late" k={seg(t, a, a + 1.5)} t={t} /></Hold>
        </BusSet>
      );
    },
    flat: ({ t }) => (
      <>
        <Case t={t} a={L('stat', 3).start} no="26-0169" who="bus" />
        <Late t={t} a={W('stat', 3, 'bus') - 0.1} b={W('stat', 4, 'stood') - 0.3} />
        <Big t={t} a={W('stat', 4, 'stood') - 0.15} x={90} y={170} size={120} color="#ff7a6b" label="1,000 kr. for 3 seconds">Fine upheld</Big>
      </>
    ),
  },
  st_wait: {
    look: 'day',
    /* the app fails: she walks to the machine and the camera goes in on it (what you CAN do, shown) */
    cam: (t, k) => { const a = W('stat', 6, 'buy') - 0.2; return mix(mix(cs([5.2, 2.5, 10.2], [-1.6, 1.1, 1.2], 32), cs([4.6, 2.3, 9.4], [-1.8, 1.1, 1.4], 32), E.out(k)), cs([1.3, 2.1, 7.6], [-3.3, 1.25, 3.7], 30), E.inOut(seg(t, a + 0.7, a + 2.3))); },
    three: ({ t, c }) => {
      const a = W('stat', 6, 'buy') - 0.2; const dep = W('stat', 6, 'wait') - 0.6; const m = walk(t, a, [[AT_DOOR[0], AT_DOOR[1]], [-1.2, 3.6], [-2.6, 4.75]], { speed: 1.5, face1: -2.6 });
      return (
        <PlatformSet trainX={tw(t, dep, dep + 3, 0, 44, E.in)} doors={1 - seg(t, dep - 0.7, dep - 0.2)} machine active={seg(t, m.t1 - 0.2, m.t1)}>
          <Tourist x={m.x} z={m.z} y={m.hopY} squash={m.squash} leanX={m.leanX} turn={m.turn} />
          <Hold c={c} up={Math.min(seg(t, S.st_wait.start + 0.2, S.st_wait.start + 0.7), 1 - seg(t, a + 0.4, a + 0.8))}><HeroPhone kind="error" t={t} /></Hold>
        </PlatformSet>
      );
    },
  },
  /* ------------------------------------------------------------ rule 2 */
  r2_spin: {
    look: 'day',
    cam: (t, k) => mix(cs([4.6, 1.9, 6.0], [-0.5, 1.2, -0.4], 30), cs([3.6, 1.75, 5.0], [-0.4, 1.22, -0.4], 30), E.out(k)),
    three: ({ t, c }) => {
      const got = W('r2', 2, 'received') + 0.1; const board = W('r2', 2, 'get') - 0.45; const imp = W('r2', 1, 'Starting');
      const m = walk(t, board, [[0, AT_DOOR[1], 0], [0, 0.25, 0], [0, -0.45, 0.06], [0.55, -1.3, 0.06]], { speed: 1.75, face0: Math.PI, face1: -2.2 });
      return (
        <PlatformSet>
          <Tourist x={m.x} z={m.z} y={m.hopY + hop(t, imp, imp + 0.9, 2) * 0.1} ground={m.ground} squash={m.squash} leanX={m.leanX} turn={m.turn} />
          <Hold c={c} up={seg(t, S.r2_spin.start + 1.6, S.r2_spin.start + 2.1) * (1 - seg(t, board - 0.2, board - 0.19))}><HeroPhone kind={t < got ? 'spinner' : 'ticket'} t={t} /></Hold>
        </PlatformSet>
      );
    },
    flat: ({ t }) => {
      const got = W('r2', 2, 'received') + 0.1;
      return (
        <>
          <PopChip t={t} a={W('r2', 1, 'Starting')} b={got} x={56} y={150} size={40} border={C.lose}><Dot c={C.lose} /><span>Purchase started: not enough</span></PopChip>
          <PopChip t={t} a={got} b={S.r2_spin.end - 0.2} x={56} y={150} size={40} border={C.win}><Dot c={C.win} /><span>Ticket received: now you can board</span></PopChip>
        </>
      );
    },
  },
  r2_slow: {
    look: 'day',
    cam: (t, k) => mix(cs([4.0, 1.8, 6.6], [-0.2, 1.2, 0.6], 30), cs([3.6, 1.75, 6.0], [-0.2, 1.2, 0.6], 30), E.out(k)),
    three: ({ t, c }) => <PlatformSet trainX={null}><Tourist x={0} z={1.5} turn={0.6} /><Hold c={c}><HeroPhone kind="spinner" t={t * 0.35} /></Hold></PlatformSet>,
    flat: ({ t }) => (
      <PopChip t={t} a={S.r2_slow.start + 0.3} x={56} y={150} size={40}>
        <span style={{ display: 'inline-flex', alignItems: 'flex-end', gap: 5, height: 34 }}>{[12, 19, 26, 33].map((h, i) => <span key={i} style={{ width: 9, height: h, borderRadius: 3, background: i === 0 ? C.signal : 'rgba(255,255,255,.25)' }} />)}</span>
        <span>Slow connection? Buy on the platform</span>
      </PopChip>
    ),
  },
  r2_fwd: {
    look: 'dark',
    cam: (t, k) => mix(cs([0, 2.5, 1.75], [0, 0.1, 0.05], 30), cs([0, 2.25, 1.6], [0, 0.1, 0.05], 30), E.out(k)),
    three: ({ t }) => {
      const a = W('r2', 6, 'forward'); const b = L('r2', 7).start - 0.1; const k2 = E.inOut(seg(t, b, b + 0.5));
      const arrow = seg(t, a - 0.5, a);
      return (
        <DarkSet spot={[0, 6, 2.5]} power={150}>
          <HeroPhone kind={t < b + 0.25 ? 'ticket' : 'group'} t={t} p={[lerp(-0.72, -0.95, k2), 0.03, 0.05]} r={[-Math.PI / 2, 0, 0.08]} s={4.6} />
          {k2 < 1 ? <group position={[k2 * 2.6, 0, 0]}><HeroPhone kind="forward" k={seg(t, a, a + 0.3)} t={t} p={[0.72, 0.03, 0.05]} r={[-Math.PI / 2, 0, -0.08]} s={4.6} /></group> : null}
          {arrow > 0 && k2 < 0.5 ? [0, 1, 2].map((i) => <Glow key={i} p={[-0.25 + i * 0.25 * arrow, 0.1, 0.05]} s={0.22} color={t > a ? C.lose : C.signal} o={0.9} />) : null}
          {[0, 1, 2].map((i) => { const k = pop(t, b + 0.5 + i * 0.14, 0.35); return k > 0 ? <Person key={i} x={0.3 + i * 0.36} z={-0.1 - (i % 2) * 0.2} color={[C.you, C.p2, C.p3][i]} scale={0.3 * k} turn={-0.3} wear={i === 0 ? ['backpack', 'hair_short'] : []} /> : null; })}
        </DarkSet>
      );
    },
    flat: ({ t }) => (
      <>
        <PopChip t={t} a={W('r2', 6, 'forward') + 0.1} b={L('r2', 7).start - 0.1} x={56} y={150} size={40} border={C.lose}><Dot c={C.lose} /><span>A forwarded ticket is not valid</span></PopChip>
        <PopChip t={t} a={W('r2', 7, 'travel') - 0.1} x={56} y={150} size={40} border={C.win}><Dot c={C.win} /><span>The buyer travels with the group</span></PopChip>
      </>
    ),
  },
  /* ------------------------------------------------------------ rule 3: zones */
  r3_map: {
    look: 'dark',
    cam: (t, k) => mix(cs([0.4, 8.6, 7.2], [0, 0, 0.4], 30), cs([0.2, 7.4, 6.2], [0, 0, 0.3], 30), E.out(k)),
    three: ({ t }) => {
      const tiles: V3[] = []; for (let i = -4; i <= 4; i++) for (let j = -2; j <= 2; j++) tiles.push([i * 1.5, 0, j * 1.732 + (Math.abs(i) % 2) * 0.866]);
      const route: V3[] = [[-1.5, 0, 0.866], [0, 0, 0], [1.5, 0, 0.866]];
      const cover = W('r3', 1, 'priced') - 0.1; const run0 = L('r3', 2).start, far = W('r3', 2, 'farthest') - 0.1; const mv = E.inOut(seg(t, run0, far + 0.4));
      const pos = mv < 0.5 ? lerp3(route[0], route[1], mv * 2) : lerp3(route[1], route[2], (mv - 0.5) * 2);
      return (
        <DarkSet spot={[0, 12, 5]} power={420} warm={null}>
          {tiles.map((p, n) => {
            const r = route.findIndex((q) => q[0] === p[0] && Math.abs(q[2] - p[2]) < 0.01);
            const covered = r === 0 || r === 1; const kc = covered ? E.out(seg(t, cover + r * 0.15, cover + r * 0.15 + 0.3)) : 0; const kf = r === 2 ? E.out(seg(t, far, far + 0.3)) : 0;
            const col = kf > 0 ? C.lose : kc > 0 ? C.win : '#234853';
            return <Hex key={n} p={p} color={col} glow={kc * 0.55 + kf * (0.6 + 0.3 * Math.sin(t * 9))} lift={(kc + kf) * 0.08} />;
          })}
          <mesh position={[pos[0], 0.34, pos[2]]} castShadow><boxGeometry args={[0.62, 0.3, 0.3]} /><meshStandardMaterial color={C.signal} emissive={C.signal} emissiveIntensity={0.35} roughness={0.4} /></mesh>
          {route.slice(0, 2).map((p, i) => <mesh key={i} position={[(p[0] + route[i + 1][0]) / 2, 0.16, (p[2] + route[i + 1][2]) / 2]} rotation={[0, i === 0 ? 0.524 : -0.524, 0]}><boxGeometry args={[1.7, 0.03, 0.07]} /><meshBasicMaterial color="#ffffff" toneMapped={false} /></mesh>)}
        </DarkSet>
      );
    },
    flat: ({ t }) => (
      <>
        <PopChip t={t} a={W('r3', 1, 'priced') - 0.1} x={56} y={150} size={40} border={C.win}><Dot c={C.win} /><span>Your ticket: 2 zones</span></PopChip>
        <PopChip t={t} a={W('r3', 2, 'farthest') - 0.1} x={56} y={236} size={40} border={C.lose}><Dot c={C.lose} /><span>Your trip: 3 zones</span></PopChip>
      </>
    ),
  },
  r3_air: {
    look: 'dark',
    cam: (t, k) => mix(cs([0, 7.2, 7.8], [0, 0.2, -0.2], 30), cs([0, 6.6, 7.1], [0, 0.2, -0.2], 30), E.out(k)),
    three: () => <DarkSet spot={[0, 12, 5]} power={260} warm={null} />,
    flat: ({ t }) => {
      /* a simplified map of the real trip: airport (zone 4) through zone 3 to the centre (zone 1). Same drawing style as the Danish video. */
      const a1 = W('r3', 5, 'Airport') - 0.1, a2 = W('r3', 6, 'city') - 0.1, g3 = W('r3', 7, 'three-zone') - 0.1, short = W('r3', 8, 'two') - 0.1;
      const go = E.inOut(seg(t, a2 + 0.6, g3 + 0.8)); const bad = E.out(seg(t, short + 0.5, short + 0.8));
      const Z = [
        { n: '4', sub: 'Airport', pts: '1040,120 1380,90 1460,300 1340,470 1060,430 980,280', lx: 1230, ly: 200, at: a1 },
        { n: '3', sub: '', pts: '560,150 1040,120 980,280 1060,430 620,470 520,320', lx: 790, ly: 215, at: a1 + 0.3 },
        { n: '1', sub: 'City centre', pts: '80,200 300,90 560,150 520,320 620,470 240,500 60,380', lx: 310, ly: 215, at: a2 },
      ];
      const route: [number, number][] = [[1240, 330], [1050, 300], [820, 340], [560, 310], [330, 340]];
      const len = route.slice(1).map((p, i) => Math.hypot(p[0] - route[i][0], p[1] - route[i][1])); const total = len.reduce((x, y) => x + y, 0);
      const at = (k: number): [number, number] => { let d = k * total; for (let i = 0; i < len.length; i++) { if (d <= len[i]) return [route[i][0] + (route[i + 1][0] - route[i][0]) * d / len[i], route[i][1] + (route[i + 1][1] - route[i][1]) * d / len[i]]; d -= len[i]; } return route[route.length - 1]; };
      const car = at(go); const path = 'M' + route.map((p) => p.join(',')).join(' L');
      return (
        <>
          <PopChip t={t} a={W('r3', 7, 'Metro') - 0.2} right={56} y={46} size={30}><span style={{ color: C.muted }}>Source</span><span>the Metro's own guide, m.dk</span></PopChip>
          {/* 2027 airport surcharge (Mads yes 22 Dec; TV2 Kosmopol + m.dk: 20 kr., adults, bus/metro/train to and from the airport, from 17 Jan 2027). Re-check m.dk before the render. */}
          <PopChip t={t} a={W('r3', 7, 'three-zone') + 0.6} right={56} y={112} size={30}><span style={{ color: C.muted }}>From 17 Jan 2027</span><span>+ 20 kr. airport surcharge for adults · m.dk</span></PopChip>
          {PLATES ? null : <svg width={1500} height={560} viewBox="0 0 1500 560" style={{ ...abs, left: 210, top: 250, opacity: seg(t, a1 - 0.5, a1 - 0.1), overflow: 'visible' }}>
            {Z.map((z, i) => {
              const on = E.out(seg(t, g3 + i * 0.14, g3 + i * 0.14 + 0.3)); const red = i === 2 ? bad : 0; const col = red > 0.5 ? C.lose : on > 0.5 ? C.win : '#8d99a3';
              return (
                <g key={z.n} opacity={seg(t, z.at - 0.1, z.at + 0.2)}>
                  <polygon points={z.pts} fill={col} fillOpacity={0.1 + 0.18 * Math.max(on, red)} stroke={col} strokeWidth={5} strokeLinejoin="round" />
                  <text x={z.lx} y={z.ly} fontSize={50} fontWeight={900} fill="#fff" textAnchor="middle">Zone {z.n}</text>
                  <text x={z.lx} y={z.ly + 40} fontSize={30} fontWeight={700} fill={col} textAnchor="middle">{red > 0.5 ? 'not on a 2-zone ticket' : on > 0.5 ? 'on the ticket' : ''}</text>
                </g>);
            })}
            <path d={path} fill="none" stroke="rgba(255,255,255,.3)" strokeWidth={10} strokeLinecap="round" strokeLinejoin="round" strokeDasharray="2 22" />
            <path d={path} fill="none" stroke={C.signal} strokeWidth={10} strokeLinecap="round" strokeLinejoin="round" pathLength={1} strokeDasharray={`${go} 1`} />
            {([[route[0], 'Airport', a1], [route[route.length - 1], 'City centre', a2]] as [[number, number], string, number][]).map(([p, n, when]) => (
              <g key={n} opacity={seg(t, when, when + 0.25)}><circle cx={p[0]} cy={p[1]} r={20} fill="#fff" stroke={C.signal} strokeWidth={8} /><rect x={p[0] - 105} y={p[1] + 34} width={210} height={46} rx={10} fill="#0b1217" /><text x={p[0]} y={p[1] + 67} fontSize={30} fontWeight={800} fill="#fff" textAnchor="middle">{n}</text></g>))}
            <g transform={`translate(${car[0]},${car[1]})`} opacity={seg(t, a2 + 0.3, a2 + 0.6)}><rect x={-40} y={-20} width={80} height={36} rx={9} fill="#f2f4f5" stroke="#11161b" strokeWidth={4} /><rect x={-40} y={2} width={80} height={8} fill="#1e9a8a" /></g>
            <text x={750} y={548} fontSize={24} fontWeight={600} fill="#8d99a3" textAnchor="middle">Simplified map, not to scale</text>
          </svg>}
          <PopChip t={t} a={g3} b={short + 0.4} x={56} y={150} size={44} border={C.win}><Dot c={C.win} /><span>You need a 3-zone ticket</span></PopChip>
          <PopChip t={t} a={short + 0.4} x={56} y={150} size={44} border={C.lose}><Dot c={C.lose} /><span>2-zone ticket: one zone short</span></PopChip>
        </>
      );
    },
  },
  r3_plan: {
    look: 'day',
    cam: (t, k) => mix(cs([4.0, 1.8, 6.6], [-0.2, 1.2, 0.6], 30), cs([3.6, 1.75, 6.0], [-0.2, 1.2, 0.6], 30), E.out(k)),
    three: ({ t, c }) => <PlatformSet trainX={null}><Tourist x={0} z={1.5} turn={0.6} /><Hold c={c} up={seg(t, S.r3_plan.start, S.r3_plan.start + 0.4)}><HeroPhone kind="route" k={seg(t, S.r3_plan.start + 0.8, S.r3_plan.start + 2.6)} t={t} /></Hold></PlatformSet>,
  },
  /* ------------------------------------------------------------ rule 4: the phone */
  r4_batt: {
    look: 'dark',
    cam: (t, k) => mix(cs([1.2, 1.6, 0.34], [-4, 1.15, -0.05], 44), CAR, E.out(k)),
    three: ({ t, c }) => {
      const dead = W('r4', 1, 'out'); const a = W('r4', 1, 'counts') - 1.6; const m = go(t, a, a + 1.6, [-6.2, -0.1], [-2.6, -0.1], 4); const fine = W('r4', 2, 'fined') - 0.2;
      return (
        <CarSet>
          <Tourist x={-1.5} z={0.42} ground={0.06} turn={-1.2} case={false} />
          <Person x={m.x} z={m.z} y={0.06 + m.y} inspector wear={['scanner']} turn={Math.PI / 2} squash={m.squash} />
          <Person x={-4.4} z={0.6} y={0.06} color={C.p2} turn={-1.6} wear={['headphones']} /><Person x={-5.3} z={-0.62} y={0.06} color={C.p4} turn={1.5} wear={['hair_long']} />
          <Hold c={c} up={seg(t, S.r4_batt.start + 1.5, S.r4_batt.start + 2)}><HeroPhone kind="battery" k={seg(t, dead - 2.2, dead) + seg(t, dead, dead + 0.3) * 0.3} t={t} lit={t > dead + 0.3 ? 0.25 : 1} /></Hold>
          {t > fine ? <Held c={c} x={-0.02} y={lerp(-0.3, -0.03, E.out(seg(t, fine, fine + 0.4)))} d={0.62} yaw={0.15} roll={-0.06}><Sheet map={T.slip('750 kr.', 'Metro')} w={0.13} h={0.18} p={[0, 0, 0]} flat={false} lit /></Held> : null}
        </CarSet>
      );
    },
    flat: ({ t }) => <PopChip t={t} a={W('r4', 1, 'counts') - 0.1} x={56} y={150} size={40} border={C.lose}><Dot c={C.lose} /><span>Dead phone = no ticket</span></PopChip>,
  },
  r4_crack: {
    look: 'dark',
    cam: (t, k) => mix(CAR, cs([0.8, 1.52, 0.3], [-4, 1.15, -0.05], 44), E.out(k)),
    three: ({ t, c }) => {
      const s0 = S.r4_crack.start; const scan = W('r4', 4, 'scanned') - 0.3;
      return (
        <CarSet>
          <Tourist x={-1.5} z={0.42} ground={0.06} turn={-1.2} case={false} />
          <Person x={-2.6} z={-0.1} y={0.06} inspector wear={['scanner']} turn={Math.PI / 2} />
          <Hold c={c}><HeroPhone kind="crack" k={E.out(seg(t, s0 + 0.5, s0 + 0.75))} t={t} /><Glow p={[0, 0.02, 0.02]} s={0.16} color={C.lose} o={pulse(t, scan, 0.5) * 0.9 + pulse(t, scan + 0.6, 0.5) * 0.9} /></Hold>
        </CarSet>
      );
    },
    flat: ({ t }) => <PopChip t={t} a={W('r4', 4, 'scanned') - 0.2} x={56} y={150} size={40} border={C.lose}><Dot c={C.lose} /><span>Can't be scanned</span></PopChip>,
  },
  /* ------------------------------------------------------------ rule 5: afterwards is too late */
  r5_later: {
    look: 'dark',
    cam: (t, k) => { const c = mix(cs([0, 3.5, 2.0], [0, 0, 0.1], 30), DESK, E.out(k)); const sk = ring(t, W('r5', 1, "doesn't"), 0.03, 10, 9); c.p[1] += sk; c.roll += sk; return c; },
    three: ({ t }) => {
      const a = W('r5', 1, 'showing') - 0.2; const k = E.out(seg(t, a, a + 0.6));
      return (
        <DarkSet spot={[0, 6, 2.5]} power={160}>
          <Sheet map={T.slip('750 kr.', 'Metro')} w={0.66} h={0.92} p={[-0.55, 0.01, 0.05]} rz={0.07} />
          <HeroPhone kind="ticket" t={t} p={[lerp(2.6, 0.62, k), 0.03, 0.05]} r={[-Math.PI / 2, 0, -0.1]} s={4.6} />
          <Stamp t={t} at={W('r5', 1, "doesn't")} label="FINE STANDS" p={[-0.55, 0.02, 0.0]} />
        </DarkSet>
      );
    },
    flat: ({ t }) => <PopChip t={t} a={W('r5', 1, 'showing')} x={56} y={150} size={40}><Dot c={C.signal} /><span>Shown later: too late</span></PopChip>,
  },
  r5_copies: {
    look: 'dark',
    cam: (t, k) => mix(cs([0, 3.5, 2.0], [0, 0, 0.1], 30), DESK, E.out(k)),
    three: ({ t }) => {
      const a = W('r5', 3, 'Screenshots'), b = W('r5', 3, 'copies'), d = W('r5', 3, 'print-at-home');
      return (
        <DarkSet spot={[0, 6, 2.5]} power={160}>
          <HeroPhone kind="ticket" t={t} p={[-1.05, 0.03, 0.05]} r={[-Math.PI / 2, 0, 0.06]} s={4.4} />
          <Sheet map={T.copy()} w={0.62} h={0.8} p={[0, 0.01, 0.05]} rz={-0.04} />
          <Sheet map={T.printhome()} w={0.62} h={0.8} p={[1.05, 0.01, 0.05]} rz={0.05} />
          <Mark t={t} at={a + 0.25} ok={false} p={[-1.05, 0.2, 0.05]} /><Mark t={t} at={b + 0.25} ok={false} p={[0, 0.2, 0.05]} /><Mark t={t} at={d + 0.4} ok p={[1.05, 0.2, 0.05]} />
        </DarkSet>
      );
    },
    flat: ({ t }) => {
      const s0 = S.r5_copies.start + 0.2;
      if (PLATES) return null;   // the cards in the plate carry their own labels
      return <>{[['Screenshot', 372], ['Copy', 960], ['Print-at-home ticket', 1548]].map(([s, x], i) => <div key={i} style={{ ...abs, left: x as number, top: 150, translate: '-50% 0', opacity: clamp((t - s0 - i * 0.12) / 0.2), fontSize: 40, fontWeight: 800, textShadow: SHADOW, whiteSpace: 'nowrap' }}>{s}</div>)}</>;
    },
  },
  r5_pass: {
    look: 'dark',
    cam: (t, k) => { const c = mix(cs([0, 2.7, 3.0], [0, 0.42, -0.25], 30), cs([0, 2.45, 2.75], [0, 0.42, -0.25], 30), E.out(k)); const sk = ring(t, W('r5', 6, 'Both'), 0.025, 10, 9); c.p[1] += sk; return c; },
    three: ({ t }) => {
      const a = L('r5', 5).start - 0.1; const k = E.out(seg(t, a, a + 0.6)); const b = W('r5', 6, 'Both');
      return (
        <DarkSet spot={[0, 6, 2.5]} power={160}>
          <Sheet map={T.card('CITY PASS', '#1e7b87', 'forgotten')} w={0.62} h={0.39} p={[-1.15, 0.01, -0.2]} rz={0.1} />
          {[0, 1].map((i) => <Person key={i} x={-0.3 + i * 0.62} z={-0.62 - i * 0.1} color={[C.p2, C.p4][i]} scale={0.62} turn={0.15 - i * 0.3} y={pulse(t, S.r5_pass.start + 0.35 + i * 0.15, 0.3) * 0.12} wear={i ? ['hair_long'] : ['bag']} />)}
          {k > 0 ? <><Sheet map={T.copy()} w={0.5} h={0.64} p={[lerp(3, -0.2, k), 0.012, 0.1]} rz={-0.1} /><Sheet map={T.receipt()} w={0.36} h={0.64} p={[lerp(3.4, 0.22, k), 0.02, 0.16]} rz={0.12} /></> : null}
          <Drop t={t} at={b} map={T.slip('750 kr.', 'Metro')} w={0.5} h={0.7} p={[0.95, 0.01, 0.0]} rz={-0.06} />
          <Drop t={t} at={b + 0.25} map={T.slip('750 kr.', 'Metro')} w={0.5} h={0.7} p={[1.38, 0.014, 0.12]} rz={0.09} />
          <Stamp t={t} at={W('r5', 6, 'stood')} label="FINES STAND" p={[1.15, 0.03, 0.05]} w={0.7} />
        </DarkSet>
      );
    },
    flat: ({ t }) => <Case t={t} a={S.r5_pass.start + 0.6} no="26-0182 and 26-0183" who="metro" />,
  },
};
