/* Shots, part B: rule 6 to the end card. Same grammar as shotsA.tsx. */
import React from 'react';
import { C, E, L, PLATES, S, W, clamp, lerp, pulse, ring, seg, tw } from './lib';
import { Bus, BusSet, CarSet, DarkSet, Field, Glow, Held, HeroPhone, Machine, Person, PlatformSet, RailCar, Sheet, Suitcase, T, Tourist } from './props';
import { Reader } from './kit';
import { walk, metroIn } from './longform';
import { Big, Case, Dot, List, Meter, NOTE_Y2, Note, PopChip, SHADOW, abs, pop } from './ui';
import { Drop, Hold, Mark, Stamp, cs, go, mix, type Def } from './shotsA';

const PLAT = cs([5.8, 1.9, 6.8], [-0.6, 1.2, -0.6], 30);
const DESK = cs([0, 3.3, 1.9], [0, 0, 0.1], 30);
const CAR = cs([0.9, 1.55, 0.32], [-4, 1.15, -0.05], 44);
const FIVE = [C.you, C.p2, C.p3, C.p4, C.p5];
const SHOW = cs([0, 4.2, 23], [0, 4.1, 0], 30);
/* the dark showroom: a train and a metro on the left, a bus on the right */
const Showroom: React.FC<{ dim?: number }> = ({ dim = 1 }) => (
  <DarkSet spot={[0, 16, 10]} power={900 * dim} warm={null} far={90}>
    <pointLight position={[-7, 3, 6]} intensity={60 * dim} color="#9fd8e6" distance={22} /><pointLight position={[8, 3, 6]} intensity={60 * dim} color={C.signal} distance={22} />
    <RailCar kind="train" x={-8.2} y={0.95} z={-3.2} heading={0.42} cabin={1.6} head={2.5} />
    <RailCar kind="metro" x={-4.6} y={0.95} z={2.6} heading={0.42} cabin={1.6} head={2.5} />
    <Bus x={7.2} z={0.6} heading={0.42 - Math.PI / 2 + 1.15} cabin={1.6} head={2.5} />
  </DarkSet>
);

export const B: Record<string, Def> = {
  /* ------------------------------------------------------------ cold open: the group of five (the question the film answers in rule 6) */
  c_five: {
    look: 'day',
    cam: (t, k) => mix(cs([3.9, 2.4, 11.6], [-1.4, 1.1, 2.6], 30), cs([3.0, 2.1, 10.2], [-1.6, 1.1, 2.6], 30), E.out(k)),
    three: ({ t }) => {
      const paid = W('cold', 0, 'paid'); const took = W('cold', 1, 'took'); const got = W('cold', 1, 'got') - 0.2; const dep = got + 1.1 + 3.6;
      const spots = [[-2.7, 4.9], [-3.4, 5.5], [-2.0, 5.5], [-3.0, 6.2], [-2.2, 6.3]];
      const k1 = pop(t, took - 0.5, 0.3); const taken = E.inOut(seg(t, took, took + 0.5));
      return (
        <PlatformSet trainX={tw(t, dep, dep + 3.2, 0, 46, E.in)} doors={1 - seg(t, dep - 0.7, dep - 0.2)} machine active={seg(t, paid - 0.6, paid)} print={seg(t, paid + 0.3, took - 0.3)} take={seg(t, took, took + 0.5)}>
          {FIVE.map((col, i) => {
            const m = walk(t, got + [0, 0.5, 0.25, 0.85, 1.1][i], metroIn(spots[i] as [number, number], 0, [[-0.7, 0.5, 0.1, -0.3, 0.7][i], [-1.2, -1.5, -1.0, -1.45, -1.25][i]]), { speed: 2.0, face1: [1.6, 2.6, -2.4, 3.0, -1.6][i] });
            return <Person key={i} x={m.x} z={m.z} y={m.y + pulse(t, 0.25 + i * 0.1, 0.3) * 0.12} color={col} squash={m.squash} leanX={m.leanX} turn={m.k > 0 ? m.turn : Math.PI + 0.5 - (i - 2) * 0.1} wear={i === 0 ? ['backpack', 'hair_short'] : i === 2 ? ['scarf'] : i === 3 ? ['hair_long'] : []} />;
          })}
        </PlatformSet>
      );
    },
    flat: ({ t }) => (
      <>
        <Case t={t} a={0.5} no="25-0459" who="metro" />
        <Note t={t} a={W('cold', 0, 'paid') - 0.05} b={S.c_five.end - 0.2} c={C.win}><span>5 tickets paid</span></Note>
        <Big t={t} a={W('cold', 2, '750') - 0.1} x={70} y={70} size={150} color="#ff7a6b" label="in fines">4 × 750 kr.</Big>
      </>
    ),
  },
  c_why: {
    look: 'day',
    cam: (t, k) => mix(cs([0.4, 2.0, 9.0], [-3.6, 1.1, 3.9], 30), cs([-0.6, 1.9, 8.0], [-4.2, 1.1, 3.9], 30), E.out(k)),
    three: ({ t }) => <PlatformSet trainX={null} machine tray={0.5 + 0.4 * Math.sin(t * 16)} />,
    flat: ({ t }) => <Big t={t} a={W('cold', 3, 'Why?') - 0.1} x={90} y={150} size={200} color="#fff">Why?</Big>,
  },
  /* ------------------------------------------------------------ rule 6: one ticket per person */
  r6_own: {
    look: 'day',
    cam: (t, k) => mix(cs([0.4, 1.9, 10.4], [0, 1.35, 1.5], 30), cs([0.2, 1.8, 9.4], [0, 1.35, 1.5], 30), E.out(k)),
    three: ({ t }) => {
      const a = W('r6', 0, 'own') - 0.2;
      return (
        <PlatformSet doors={0}>
          {FIVE.map((col, i) => {
            const k = pop(t, a + i * 0.12, 0.35); const x = (i - 2) * 0.95;
            return <group key={i}><Person x={x} z={2.6 + (i % 2) * 0.3} color={col} turn={0} wear={i === 0 ? ['backpack', 'hair_short'] : i === 2 ? ['scarf'] : i === 3 ? ['hair_long'] : []} y={pulse(t, a + i * 0.12, 0.3) * 0.15} />
              {k > 0 ? <Sheet map={T.ticket()} w={0.62} h={0.345} p={[x, 2.05, 2.6 + (i % 2) * 0.3]} flat={false} r={[0, 0, (i - 2) * 0.05]} s={k} /> : null}</group>;
          })}
        </PlatformSet>
      );
    },
  },
  r6_five: {
    look: 'day',
    cam: (t, k) => {
      const a = cs([3.6, 2.3, 11.2], [-1.4, 1.1, 2.6], 30), b = cs([-0.9, 1.9, 8.0], [-4.7, 1.05, 3.9], 30);
      return mix(a, b, E.inOut(seg(t, L('r6', 3).start - 0.6, L('r6', 3).start + 0.8)));
    },
    three: ({ t }) => {
      const paid = W('r6', 1, 'paid'); const took = W('r6', 2, 'took'); const got = W('r6', 2, 'got') - 0.2; const dep = got + 1.1 + 3.6; const log = L('r6', 3).start;
      const spots = [[-2.7, 4.9], [-3.4, 5.5], [-2.0, 5.5], [-3.0, 6.2], [-2.2, 6.3]];
      const k1 = pop(t, took - 0.5, 0.3); const taken = E.inOut(seg(t, took, took + 0.5));
      return (
        <PlatformSet trainX={tw(t, dep, dep + 3.2, 0, 46, E.in)} doors={1 - seg(t, dep - 0.7, dep - 0.2)} machine active={seg(t, paid - 0.6, paid) + (t > log ? 1 : 0)} print={t > log ? seg(t, log + 0.3, log + 1.0) : seg(t, paid + 0.3, took - 0.3)} take={t > log ? 0 : seg(t, took, took + 0.5)}>
          {FIVE.map((col, i) => {
            const m = walk(t, got + [0, 0.5, 0.25, 0.85, 1.1][i], metroIn(spots[i] as [number, number], 0, [[-0.7, 0.5, 0.1, -0.3, 0.7][i], [-1.2, -1.5, -1.0, -1.45, -1.25][i]]), { speed: 2.0, face1: [1.6, 2.6, -2.4, 3.0, -1.6][i] });
            return <Person key={i} x={m.x} z={m.z} y={m.y} color={col} squash={m.squash} leanX={m.leanX} turn={m.k > 0 ? m.turn : Math.PI + 0.5 - (i - 2) * 0.1} wear={i === 0 ? ['backpack', 'hair_short'] : i === 2 ? ['scarf'] : i === 3 ? ['hair_long'] : []} />;
          })}
          {[0, 1, 2, 3].map((i) => { const k = pop(t, log + 0.5 + i * 0.32, 0.35); return k > 0 ? <Sheet key={i} map={T.ticket()} w={0.42} h={0.235} p={[-3.05 + (i - 1.5) * 0.3, 1.2 + k * 0.42 + (i % 2) * 0.1, 4.25 + (i - 1.5) * 0.16]} flat={false} r={[0, 0.5, (i - 1.5) * 0.12]} s={k} /> : null; })}
        </PlatformSet>
      );
    },
    flat: ({ t }) => {
      const each = W('r6', 4, '750') - 0.1, tot = W('r6', 5, '3,000') - 0.1, st = L('r6', 6).start - 0.05;   // the verdict lands with its line (2.5 s, was 1.0 s)
      return (
        <>
          <Case t={t} a={S.r6_five.start + 0.5} no="25-0459" who="metro" />
          <Note t={t} a={W('r6', 1, 'paid') - 0.05} b={L('r6', 3).start - 0.2} c={C.win}><span>5 tickets paid</span></Note>
          <Note t={t} a={W('r6', 3, 'log') - 0.1} b={each - 0.1} c={C.amber}><span>Log: all 5 printed</span></Note>
          <Big t={t} a={each} x={90} y={150} size={120} color="#fff">4 × 750 kr.</Big>
          <Big t={t} a={tot} x={90} y={290} size={150} color="#ff7a6b" label="every ticket was paid">= 3,000 kr.</Big>
          <Note t={t} a={st} c={C.lose}><span>All 4 fines stood</span></Note>
        </>
      );
    },
  },
  r6_kids: {
    look: 'day',
    cam: (t, k) => mix(cs([10.2, 2.1, 8.6], [4.3, 1.0, 2.4], 30), cs([9.4, 1.9, 7.8], [4.3, 1.0, 2.4], 30), E.out(k)),
    three: ({ t }) => {
      const free = W('r6', 8, 'free') - 0.2; const third = W('r6', 9, 'third') - 0.4; const need = W('r6', 9, 'need'); const fine = W('r6', 9, 'adult');
      const m = walk(t, third - 0.3, [[8.9, 3.7], [5.6, 3.1]], { speed: 2.6, face1: -0.9 });
      return (
        <BusSet doors={1}>
          <Person x={3.6} z={2.5} y={0.14} color={C.p3} turn={0.4} wear={['scarf', 'hair_long']} />
          <Person x={4.4} z={2.9} y={0.14} color={C.p2} scale={0.62} turn={0.4} wear={['beanie']} /><Person x={5.0} z={2.6} y={0.14} color={C.p4} scale={0.62} turn={0.4} />
          {t > third ? <Person x={m.x} z={m.z} y={0.14 + m.hopY} color="#7fc28a" scale={0.62} turn={m.turn} squash={m.squash} wear={['backpack']} /> : null}
          <Mark t={t} at={free} ok p={[4.4, 1.5, 2.9]} s={0.42} /><Mark t={t} at={free + 0.15} ok p={[5.0, 1.5, 2.6]} s={0.42} />
          {pop(t, need, 0.3) > 0 ? <Sheet map={T.ticket()} w={0.5} h={0.28} p={[5.6, 1.55, 3.1]} flat={false} r={[0, 0.5, 0.06]} s={pop(t, need, 0.3)} /> : null}
          {pop(t, fine, 0.3) > 0 ? <Sheet map={T.slip('500 kr.', 'Bus · child rate')} w={0.42} h={0.59} p={[3.6, 2.45, 2.5]} flat={false} r={[0, 0.5, -0.05]} s={pop(t, fine, 0.3)} /> : null}
        </BusSet>
      );
    },
    flat: ({ t }) => (
      <>
        <Note t={t} a={W('r6', 8, 'children') - 0.1} b={W('r6', 9, 'third') - 0.1} c={C.win}><span>Under 12: 2 ride free</span></Note>
        <Note t={t} a={W('r6', 9, 'third') - 0.1} c={C.amber}><span>3rd child needs a ticket</span></Note>
      </>
    ),
  },
  /* ------------------------------------------------------------ the inspection */
  in_car: {
    look: 'dark',
    cam: (t, k) => mix(cs([1.3, 1.62, 0.34], [-4, 1.15, -0.05], 46), CAR, E.out(k)),
    three: ({ t, c }) => {
      const s0 = S.in_car.start; const m = walk(t, s0 + 1.2, [[-6.4, -0.1], [-2.4, -0.1]], { speed: 1.1, face0: Math.PI / 2, face1: Math.PI / 2 + 0.25 });
      return (
        <CarSet>
          <Person x={m.x} z={m.z} y={0.06 + m.hopY} inspector wear={['scanner']} turn={m.turn} squash={m.squash} leanX={m.leanX} />
          <Tourist x={-1.4} z={0.45} ground={0.06} turn={-1.2} case={false} />
          <Person x={-4.4} z={0.6} y={0.06} color={C.p2} turn={-1.6} wear={['headphones']} /><Person x={-5.3} z={-0.62} y={0.06} color={C.p4} turn={1.5} wear={['hair_long']} /><Person x={-3.4} z={-0.62} y={0.06} color={C.p5} turn={1.5} wear={['beanie']} />
          <Hold c={c} up={seg(t, s0 + 3.6, s0 + 4.1)}><HeroPhone kind="ticket" t={t} /><Glow p={[0, 0.02, 0.02]} s={0.16} color={C.win} o={pulse(t, s0 + 5, 0.6)} /></Hold>
        </CarSet>
      );
    },
  },
  in_off: {
    look: 'day',
    cam: (t, k) => mix(PLAT, cs([5.0, 1.8, 6.0], [-0.2, 1.2, 0.2], 30), E.out(k)),
    three: ({ t }) => {
      const a = W('insp', 2, 'after') - 0.9; const m = walk(t, a, [[0.55, -1.3, 0.06], [0, -0.45, 0.06], [0, 0.25, 0], [0.2, 1.6, 0]], { speed: 1.6, face0: -2.2, face1: 0.4 });
      return (
        <PlatformSet>
          <Tourist x={m.x} z={m.z} y={m.hopY} ground={m.ground} squash={m.squash} leanX={m.leanX} turn={m.turn} />
          <Person x={1.7} z={2.0} inspector wear={['scanner']} turn={-1.2} y={pulse(t, a + 1.7, 0.3) * 0.08} />
        </PlatformSet>
      );
    },
    flat: ({ t }) => <Note t={t} a={W('insp', 2, 'until') - 0.1}><span>On the platform too</span></Note>,
  },
  in_id: {
    look: 'dark',
    cam: (t, k) => { const c = mix(cs([0, 3.4, 2.0], [0, 0, 0.1], 30), cs([0, 3.1, 1.8], [0, 0, 0.1], 30), E.out(k)); return c; },
    three: ({ t }) => {
      const a = W('insp', 4, 'ID') - 0.2; const f = W('insp', 5, 'photo'); const fl = pulse(t, f, 0.25);
      return (
        <DarkSet spot={[0, 6, 2.5]} power={160 + fl * 1400}>
          <Sheet map={T.slip('750 kr.', 'Metro')} w={0.6} h={0.84} p={[-0.95, 0.01, 0.0]} rz={0.1} />
          <Drop t={t} at={a} map={T.id()} w={1.0} h={0.625} p={[0.35, 0.012, 0.05]} rz={-0.05} />
          {t > f ? [[-1, -1], [1, -1], [-1, 1], [1, 1]].map(([x, z], i) => <mesh key={i} position={[0.35 + x * 0.56, 0.03, 0.05 + z * 0.38]} rotation={[-Math.PI / 2, 0, 0]}><ringGeometry args={[0.05, 0.075, 4, 1, ((i === 0 ? 2 : i === 1 ? 3 : i === 2 ? 1 : 0) * Math.PI) / 2 + Math.PI / 4, Math.PI / 2]} /><meshBasicMaterial color="#fff" toneMapped={false} /></mesh>) : null}
          <Glow p={[0.35, 0.5, 0.05]} s={4 * fl} color="#ffffff" o={fl} />
        </DarkSet>
      );
    },
    flat: ({ t }) => (
      <>
        <Note t={t} a={W('insp', 4, 'ID') - 0.1}><span>Show official ID</span></Note>
        <div style={{ ...abs, inset: 0, background: '#fff', opacity: pulse(t, W('insp', 5, 'photo'), 0.22) * 0.55 }} />
      </>
    ),
  },
  in_slip: {
    look: 'dark',
    cam: (t, k) => mix(CAR, cs([0.8, 1.52, 0.3], [-4, 1.15, -0.05], 44), E.out(k)),
    three: ({ t, c }) => {
      const s0 = S.in_slip.start; const ok = W('insp', 7, 'ticket') - 0.1;
      return (
        <CarSet>
          <Tourist x={-1.5} z={0.42} ground={0.06} turn={-1.2} case={false} />
          <Person x={-5.6} z={-0.1} y={0.06} inspector wear={['scanner']} turn={-Math.PI / 2} />
          <Person x={-4.4} z={0.6} y={0.06} color={C.p2} turn={-1.6} wear={['headphones']} />
          <Held c={c} x={0.15} y={lerp(-0.34, -0.01, E.out(seg(t, s0 + 0.3, s0 + 0.8)))} d={0.62} yaw={-0.2} roll={0.05}><Sheet map={T.slip('750 kr.', 'Metro')} w={0.155} h={0.217} p={[0, 0, 0]} flat={false} lit /><Glow p={[0, 0, 0.01]} s={0.3} color={C.win} o={pulse(t, ok, 0.8) * 0.7} /></Held>
        </CarSet>
      );
    },
    flat: ({ t }) => <Note t={t} a={W('insp', 7, 'works') - 0.1} c={C.win}><span>Fine = your ticket</span><span style={{ color: C.muted }}>this trip</span></Note>,
  },
  /* ------------------------------------------------------------ what it costs */
  co_board: {
    look: 'dark',
    cam: (t, k) => mix(cs([0, 4.8, 25], [0, 4.1, 0], 30), SHOW, E.out(k)),
    three: () => <Showroom />,
    flat: ({ t }) => {
      const a = W('cost', 2, '750') - 0.1, b = W('cost', 3, '1,000') - 0.1, c = W('cost', 3, '1,100') - 0.1;
      return (
        <>
          <PopChip t={t} a={L('cost', 1).start - 0.1} right={56} y={46} size={30}><span style={{ color: C.muted }}>Adults</span><span>travel rules, section 2.7.2</span></PopChip>
          {PLATES ? null : <>
          <Big t={t} a={a} x={110} y={150} size={170} label={<>DSB trains · Copenhagen metro<br />Greater Copenhagen light rail</>}>750 kr.</Big>
          <Big t={t} a={b} x={1060} y={150} size={170} label={<>Movia buses</>}>1,000 kr.</Big>
          <Big t={t} a={c} x={1060} y={520} size={170} label={<>buses in Jutland and on Funen (from 1 Jan 2027)</>}>1,100 kr.</Big></>}
        </>
      );
    },
  },
  /* ------------------------------------------------------------ if you don't pay */
  np_remind: {
    look: 'dark',
    cam: (t, k) => mix(cs([0, 3.6, 2.1], [0, 0, 0.0], 30), cs([0, 3.2, 1.85], [0, 0, 0.0], 30), E.out(k)),
    three: ({ t }) => {
      const r = W('nopay', 2, 'reminders') - 0.1; const pa = W('nopay', 3, 'passed') - 0.3; const k = E.out(seg(t, pa, pa + 0.6));
      return (
        <DarkSet spot={[0, 6, 2.5]} power={160}>
          <Sheet map={T.slip('750 kr.', 'Metro')} w={0.6} h={0.84} p={[-1.15, 0.01, 0.1]} rz={0.08} />
          <Drop t={t} at={r} map={T.envelope('REMINDER')} w={0.8} h={0.52} p={[-0.1, 0.012, 0.25]} rz={-0.06} />
          <Drop t={t} at={r + 0.55} map={T.envelope('REMINDER 2')} w={0.8} h={0.52} p={[0.2, 0.02, 0.05]} rz={0.07} />
          {k > 0 ? <Sheet map={T.plaque()} w={1.5} h={0.525} p={[lerp(3.4, 0.95, k), 0.03, -0.42]} rz={-0.03} lit /> : null}
        </DarkSet>
      );
    },
    flat: ({ t }) => (
      <>
        {PLATES ? null : <Big t={t} a={W('nopay', 1, '14') - 0.1} b={W('nopay', 2, 'reminders') - 0.2} x={90} y={150} size={150} label="to pay, normally">14 days</Big>}
        {PLATES ? null : <>
        <PopChip t={t} a={W('nopay', 2, 'fee') - 0.1} b={W('nopay', 3, 'passed') - 0.3} x={56} y={150} size={40} border={C.amber}><Dot c={C.amber} /><span>Reminders, often with a fee</span></PopChip>
        <PopChip t={t} a={W('nopay', 3, 'adds') - 0.1} x={56} y={150} size={40} border={C.lose}><Dot c={C.lose} /><span>Passed on for collection, plus its own fee</span></PopChip></>}
      </>
    ),
  },
  np_home: {
    look: 'dark',
    cam: (t, k) => mix(cs([2.6, 1.3, 4.2], [0.3, 0.55, 0], 30), cs([2.2, 1.2, 3.7], [0.3, 0.55, 0], 30), E.out(k)),
    three: () => <DarkSet spot={[1, 6, 2]} power={140} warm={[-1.2, 0.8, 0.8]}><Suitcase p={[0, 0, 0]} turn={0.5} /><Sheet map={T.slip('750 kr.', 'Metro')} w={0.3} h={0.42} p={[0.75, 0.005, 0.25]} rz={0.4} /></DarkSet>,
    /* the voice and the caption say it; the plate's question mark shows it (no chip over the picture with PLATES) */
    flat: ({ t }) => PLATES ? null : <PopChip t={t} a={W('nopay', 5, "don't") - 0.1} x={56} y={150} size={40}><Dot c={C.signal} /><span>Back home? We don't know, so we won't guess</span></PopChip>,
  },
  /* ------------------------------------------------------------ if you get a fine anyway */
  sp_list: {
    look: 'dark',
    cam: (t, k) => mix(cs([0.75, 3.6, 2.1], [0.75, 0, 0.05], 30), cs([0.75, 3.2, 1.9], [0.75, 0, 0.05], 30), E.out(k)),
    three: ({ t }) => {
      const s1 = L('steps', 1).start, s2 = L('steps', 2).start, s3 = L('steps', 4).start, s4 = L('steps', 6).start;
      return (
        <DarkSet spot={[0, 6, 2.5]} power={160}>
          <Drop t={t} at={s1 + 0.2} map={T.slip('750 kr.', 'Metro')} w={0.52} h={0.73} p={[-0.85, 0.01, -0.25]} rz={0.1} />
          <Drop t={t} at={s2 + 0.3} map={T.letter('Complaint')} w={0.58} h={0.75} p={[-0.2, 0.014, 0.2]} rz={-0.06} />
          <Drop t={t} at={W('steps', 5, 'receipt')} map={T.receipt()} w={0.3} h={0.54} p={[-1.0, 0.02, 0.45]} rz={0.2} />
          {t > W('steps', 5, 'screenshots') - 0.2 ? <HeroPhone kind="ticket" t={t} p={[-0.62, 0.05, 0.62]} r={[-Math.PI / 2, 0, -0.25]} s={2.6 * pop(t, W('steps', 5, 'screenshots') - 0.2, 0.3)} /> : null}
          {t > W('steps', 5, 'photo') - 0.2 ? <HeroPhone kind="error" t={t} p={[-0.2, 0.06, 0.7]} r={[-Math.PI / 2, 0, 0.2]} s={2.6 * pop(t, W('steps', 5, 'photo') - 0.2, 0.3)} /> : null}
          <Glow p={[-0.5, 0.3, 0]} s={3} color={C.signal} o={0.08 + 0.05 * seg(t, s4, s4 + 0.5)} />
        </DarkSet>
      );
    },
    flat: ({ t }) => (
      <>
        <List t={t} x={1010} y={170} width={640} size={42} rows={[
          { at: L('steps', 1).start - 0.05, text: <>Keep the slip <span style={{ color: C.muted, fontWeight: 600 }}>· time, place</span></> },
          { at: L('steps', 2).start - 0.05, text: <>Complain in writing</> },
          { at: L('steps', 4).start - 0.05, text: 'Attach proof' },
          { at: L('steps', 6).start - 0.05, text: "Only what you're sure of" },
        ]} />
        <PopChip t={t} a={L('steps', 3).start - 0.1} b={L('steps', 4).start - 0.1} x={1010} y={500} size={36} border={C.signal}><Dot c={C.signal} /><span>Ask: deadline on hold</span></PopChip>
        <PopChip t={t} a={L('steps', 7).start - 0.1} x={1010} y={500} size={36}><Dot c={C.cool} /><span>They have the logs</span></PopChip>
        <PopChip t={t} a={W('steps', 2, 'complain') - 0.1} x={1010} y={640} size={36} border={C.signal}><span style={{ color: C.muted }}>Free step-by-step guide</span><span style={{ color: C.signal }}>afgiftsklage.dk</span></PopChip>
      </>
    ),
  },
  wk_kinds: {
    look: 'dark',
    cam: (t, k) => mix(cs([0, 2.6, 4.6], [0, 0.55, 0], 30), cs([0, 2.3, 4.2], [0, 0.55, 0], 30), E.out(k)),
    three: ({ t }) => {
      const a = W('works', 2, 'valid') - 0.2, b = W('works', 3, 'equipment') - 0.2; const ka = pop(t, a, 0.35), kb = pop(t, b, 0.35);
      return (
        <DarkSet spot={[0, 7, 3]} power={220}>
          {ka > 0 ? <group position={[-1.25, 0, 0]} scale={ka}><HeroPhone kind="ticket" t={t} p={[0, 0.72, 0]} r={[-0.25, 0.2, 0]} s={7.5} /><Sheet map={T.receipt()} w={0.4} h={0.72} p={[0.55, 0.01, 0.45]} rz={0.3} /></group> : null}
          {kb > 0 ? <Reader x={1.25} z={0} s={kb * 1.0} turn={-0.25} ring={C.lose} ringPower={1.5 + Math.sin(t * 9)} /> : null}
          <Mark t={t} at={W('works', 2, 'prove')} ok p={[-0.5, 0.95, 0.5]} s={0.4} />
          <Glow p={[1.25, 1.2, 0.3]} s={1.6} color={C.lose} o={kb * 0.25} />
        </DarkSet>
      );
    },
    flat: ({ t }) => (
      <>
        <Note t={t} a={W('works', 2, 'valid') - 0.1} c={C.win}><span>Valid ticket + proof</span></Note>
        <Note t={t} a={W('works', 3, 'equipment') - 0.1} y={NOTE_Y2} c={C.win}><span>Their equipment failed</span></Note>
      </>
    ),
  },
  wk_card: {
    look: 'day',
    cam: (t, k) => mix(cs([4.6, 1.9, 6.0], [-0.5, 1.2, 0.4], 30), cs([3.8, 1.75, 5.2], [-0.4, 1.22, 0.4], 30), E.out(k)),
    three: ({ t, c }) => {
      const s0 = S.wk_card.start; const fine = W('works', 5, 'fine') - 0.2;
      return (
        <PlatformSet>
          <Tourist x={0} z={1.5} turn={0.5} /><Tourist x={-1.0} z={1.9} turn={0.9} color={C.p2} case={false} />
          <Hold c={c} up={seg(t, s0 + 1.2, s0 + 1.7)}><HeroPhone kind="cards" t={t} /></Hold>
          {t > fine ? <Held c={c} x={-0.02} y={lerp(-0.3, -0.03, E.out(seg(t, fine, fine + 0.4)))} d={0.62} yaw={0.15} roll={-0.06}><Sheet map={T.slip('750 kr.', 'Metro')} w={0.13} h={0.18} p={[0, 0, 0]} flat={false} lit /></Held> : null}
        </PlatformSet>
      );
    },
    flat: ({ t }) => (
      <>
        <Case t={t} a={S.wk_card.start + 0.6} no="25-0119" who="metro" />
        {/* both notes leave before the inspector shot (326.2): top right would sit on his face there */}
        <Note t={t} a={W('works', 4, 'bought') - 0.1} b={W('works', 4, 'only') - 0.1} c={C.signal}><span>2 cards paid</span></Note>
        <Note t={t} a={W('works', 4, 'only') - 0.1} b={L('works', 5).start - 0.1} c={C.amber}><span>Only 1 in the app</span></Note>
        {PLATES ? <Note t={t} a={W('works', 6, 'cut') - 0.1} c={C.win}><span>Cut to 125 kr.</span></Note>
          : <Big t={t} a={W('works', 6, '125') - 0.1} x={90} y={150} size={130} color={C.win} label="the board reduced the fine">750 → 125 kr.</Big>}
      </>
    ),
  },
  wk_never: {
    look: 'dark',
    cam: (t, k) => mix(cs([0.75, 3.5, 2.0], [0.75, 0, 0.05], 30), cs([0.75, 3.2, 1.9], [0.75, 0, 0.05], 30), E.out(k)),
    three: ({ t }) => (
      <DarkSet spot={[0, 6, 2.5]} power={150}>
        <HeroPhone kind="error" t={t} p={[-0.2, 0.03, 0.05]} r={[-Math.PI / 2, 0, 0.12]} s={5} />
        <Sheet map={T.slip('1,000 kr.', 'City bus')} w={0.5} h={0.7} p={[-0.85, 0.01, 0.2]} rz={-0.1} />
      </DarkSet>
    ),
    flat: ({ t }) => PLATES ? null : (
      <List t={t} x={1010} y={220} width={850} size={46} rows={[
        { at: W('works', 7, 'bad') - 0.1, text: 'Bad signal', mark: '✕', color: C.lose },
        { at: W('works', 7, 'being') - 0.1, text: 'Being in a hurry', mark: '✕', color: C.lose },
        { at: W('works', 7, 'not') - 0.1, text: 'Not knowing the rules', mark: '✕', color: C.lose },
      ]} />
    ),
  },
  /* ------------------------------------------------------------ the honest odds */
  od_first: {
    look: 'dark',
    cam: (t, k) => mix(cs([0, 5.4, 27], [0, 5.8, 0], 30), cs([0, 4.8, 25], [0, 5.8, 0], 30), E.out(k)),
    three: () => <Showroom dim={0.45} />,
    flat: ({ t }) => (
      <>
        <PopChip t={t} a={W('odds', 1, '2025') - 0.2} right={56} y={46} size={28}><span style={{ color: C.muted }}>Source</span><span>Movia and DSB, access-to-documents replies, Oct 2026</span></PopChip>
        {/* one company at a time, never side by side: the two numbers measure different things (council, 2 Dec 2026) */}
        {t < W('odds', 2, '64') - 0.7 ? <Meter t={t} a={W('odds', 1, '39') - 0.4} x={700} y={130} pct={39} color={C.signal} title="Movia" sub="of the complaints it answered in 2025: fine cancelled or reduced" r={150} /> : null}
        {t >= W('odds', 2, '64') - 0.7 && t < L('odds', 3).start - 0.15 ? <Meter t={t} a={W('odds', 2, '64') - 0.5} x={700} y={130} pct={64} color={C.cool} title="DSB" sub="of complaints about its own fines in 2025: cancelled or reduced. Many were forgotten commuter passes" r={150} /> : null}
        <Note t={t} a={W('odds', 1, '39') + 0.6} b={L('odds', 3).start - 0.15} size={34} c={C.amber}><span>For those who complained. Not your chance.</span></Note>
        <Note t={t} a={L('odds', 3).start - 0.05} size={34} c={C.amber}><span>All kinds of cases. Not your own odds.</span></Note>
      </>
    ),
  },
  od_board: {
    look: 'dark',
    cam: (t, k) => mix(cs([0, 3.5, 2.0], [0, 0, 0.1], 30), DESK, E.out(k)),
    three: ({ t }) => {
      const a = W('odds', 5, 'after') - 0.2; const k = E.inOut(seg(t, a, a + 0.8));
      return (
        <DarkSet spot={[0, 6, 2.5]} power={160}>
          <Sheet map={T.letter('Complaint')} w={0.6} h={0.78} p={[lerp(-0.95, 0.95, k), 0.012 + Math.sin(k * Math.PI) * 0.25, 0.1]} rz={lerp(0.08, -0.06, k)} />
          <Sheet map={T.label('1. The company', '#16212b', '#fff')} w={1.1} h={0.275} p={[-0.95, 0.008, -0.62]} lit />
          <Sheet map={T.label('2. Complaints board', '#16212b', '#fff')} w={1.1} h={0.275} p={[0.95, 0.008, -0.62]} lit o={0.35 + 0.65 * k} />
        </DarkSet>
      );
    },
    flat: ({ t }) => <Big t={t} a={W('odds', 6, '160') - 0.1} x={90} y={150} size={130} label="back if you win, fully or partly">160 kr.</Big>,
  },
  od_field: {
    look: 'dark',
    cam: (t, k) => mix(cs([0, 12.5, 12.5], [0, 0, 2.2], 30), cs([0, 10.8, 11], [0, 0, 2.0], 30), E.out(k)),
    three: ({ t }) => {
      const a = W('odds', 7, '6') - 0.1; const WIN = [4, 9, 13, 17, 21, 25];
      return <DarkSet spot={[0, 14, 6]} power={520} warm={null}><Field color={C.win} lit={(i) => (WIN.includes(i) ? E.out(seg(t, a + WIN.indexOf(i) * 0.12, a + WIN.indexOf(i) * 0.12 + 0.3)) : 0)} hop={(i) => (WIN.includes(i) ? pulse(t, a + WIN.indexOf(i) * 0.12, 0.35) * 0.4 : 0)} /></DarkSet>;
    },
    flat: ({ t }) => (
      <>
        <PopChip t={t} a={S.od_field.start + 0.6} right={56} y={46} size={30}><span style={{ color: C.muted }}>Complaints board decisions</span><span>Aug 2025 to Oct 2026</span></PopChip>
        <Big t={t} a={W('odds', 7, '6') - 0.05} x={90} y={150} size={170} color={C.win} label="won by the passenger, fully or partly">6 of 253</Big>
      </>
    ),
  },
  /* ------------------------------------------------------------ summary and end card */
  su_plat: {
    look: 'day',
    cam: (t, k) => mix(cs([6.4, 2.0, 7.4], [-0.6, 1.2, -0.4], 30), cs([5.6, 1.85, 6.6], [-0.6, 1.2, -0.5], 30), E.out(k)),
    three: ({ t, c }) => {
      const ok = W('sum', 0, 'worked') - 0.3; const on = ok + 0.9; const m = walk(t, on, [[0, 1.5, 0], [0, 0.25, 0], [0, -0.45, 0.06], [0.55, -1.3, 0.06]], { speed: 1.5, face0: Math.PI, face1: -2.2 });
      return (
        <PlatformSet>
          <Tourist x={m.x} z={m.z} y={m.hopY} ground={m.ground} squash={m.squash} leanX={m.leanX} turn={m.turn} />
          <Person x={-5.2} z={2.4} color={C.p2} wear={['scarf']} turn={2.4} />
          <Hold c={c} up={seg(t, S.su_plat.start + 1.5, S.su_plat.start + 1.51) * (1 - seg(t, on - 0.25, on - 0.24))}><HeroPhone kind="checkin" k={seg(t, ok - 1.2, ok)} t={t} /></Hold>
        </PlatformSet>
      );
    },
    /* the five points as one card, not read aloud (council, 2 Dec 2026) */
    flat: ({ t }) => (
      <>
        <div style={{ ...abs, left: 56, top: 46, opacity: E.out5(seg(t, S.su_plat.start + 0.15, S.su_plat.start + 0.6)), textShadow: SHADOW }}>
          <div style={{ display: 'inline-block', fontSize: 27, fontWeight: 850 as any, letterSpacing: '.12em', textTransform: 'uppercase', color: '#11161b', background: C.signal, padding: '6px 14px', borderRadius: 7, textShadow: 'none' }}>Before you board</div>
        </div>
        <List t={t} x={56} y={118} width={620} size={40} rows={['Buy or check in first', 'Wait for "it worked"', 'Cover every zone', 'Phone charged', 'One ticket each'].map((text, i) => ({ at: S.su_plat.start + 0.45 + i * 0.28, text, mark: '✓', color: C.win }))} />
      </>
    ),
  },
  su_end: {
    look: 'day',
    cam: (t, k) => mix(cs([5.6, 1.85, 6.6], [-0.6, 1.2, -0.5], 30), cs([7.6, 2.8, 9.2], [0.6, 1.0, -0.5], 30), E.inOut(clamp(k * 2.2))),
    three: ({ t }) => {
      const dep = S.su_end.start + 0.6;
      return <PlatformSet trainX={tw(t, dep, dep + 3.4, 0, 48, E.in)} doors={1 - seg(t, dep - 0.55, dep - 0.1)}><Person x={-5.2} z={2.4} color={C.p2} wear={['scarf']} turn={2.4} /></PlatformSet>;
    },
    /* the address sits in the top third: the rest is a clean plate for YouTube's end-screen elements */
    flat: ({ t }) => {
      const a = S.su_end.start + 0.4; const k = E.out(seg(t, a, a + 0.6));
      return (
        <>
          <div style={{ ...abs, inset: 0, background: `rgba(5,9,13,${0.66 * k})` }} />
          <div style={{ ...abs, left: 0, right: 0, top: 70, textAlign: 'center', opacity: k, translate: `0 ${(1 - k) * 26}px`, textShadow: SHADOW }}>
            <div style={{ fontSize: 40, fontWeight: 750 as any, color: C.signal }}>More plain-English guides at</div>
            <div style={{ marginTop: 4, fontSize: 132, fontWeight: 900, fontStretch: '108%', letterSpacing: '-.04em', lineHeight: 1 }}>afgiftsklage.dk</div>
            <div style={{ margin: '20px auto 0', maxWidth: 1500, fontSize: 24, fontWeight: 600, color: 'rgba(255,255,255,.8)', lineHeight: 1.35 }}>Not legal advice. Sources: Danish joint travel rules (Fælles landsdækkende rejseregler), valid from 1 Jan 2027. Ankenævnet for Bus, Tog og Metro, decisions Aug 2025 to Oct 2026. DSB and Movia, access-to-documents replies, Oct 2026. 2027 fines: Midttrafik, 16 Nov 2026. Airport surcharge: m.dk.</div>
          </div>
        </>
      );
    },
  },
};
