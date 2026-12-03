/* Everything flat on top of the 3D picture: the seconds dial, captions (word by word, timed to the voice), chips with
   the facts that are not spoken (explanation, case number, clock times), the 216 counter, the end card, and the grade.
   Instagram safe zone: text stays between y 250 and 1520, and left of x 960 between y 1100 and 1700.

   THE DIAL (the "meter") shows one thing only: seconds from when the bus left the stop to the check-in, as the board
   counted them. It never shows a chance, has no green zone and never rests on 0. Reusable: <Dial /> takes a number and a size. */
import React from 'react';
import { AbsoluteFill, useCurrentFrame } from 'remotion';
import { C, CUE, E, FPS, L, LINES, RUNGS, S, WORDS, clamp, lerp, rnd, seg, shotAt } from './lib';
import { SLIP, SLIPS, THE_ONE, project } from './story';
import { gridPos } from './parts';

const abs: React.CSSProperties = { position: 'absolute' };
const SHADOW = '0 2px 0 rgba(3,7,12,.7), 0 6px 26px rgba(3,7,12,.95), 0 0 70px rgba(3,7,12,.7)';
const pop = (t: number, a: number, d = 0.3) => (t < a ? 0 : E.back(seg(t, a, a + d)));
const FACE = 'rgba(7,12,18,.93)';

/* ---------------------------------------------------------------- the dial */
type DialProps = { cx: number; cy: number; R: number; num: string | null; frac: number; hot?: number; o?: number; s?: number; unit?: boolean; kick?: number; spin?: number; glow?: number };
export const Dial: React.FC<DialProps> = ({ cx, cy, R, num, frac, hot = 0, o = 1, s = 1, unit = true, kick = 0, spin = 0, glow = 0 }) => {
  const r = R * 0.86; const circ = 2 * Math.PI * r;
  const col = hot > 0.5 ? '#ff5a48' : C.signal;
  const ticks = Array.from({ length: 60 }, (_, i) => {
    const a = (i / 60) * Math.PI * 2 - Math.PI / 2; const big = i % 5 === 0; const r0 = R * (big ? 0.7 : 0.75), r1 = R * 0.79;
    return <line key={i} x1={Math.cos(a) * r0} y1={Math.sin(a) * r0} x2={Math.cos(a) * r1} y2={Math.sin(a) * r1} stroke={i / 60 < frac ? col : 'rgba(255,255,255,.34)'} strokeWidth={big ? R * 0.022 : R * 0.011} strokeLinecap="round" />;
  });
  const digits = num ? num.length : 1;
  return (
    <div style={{ ...abs, left: cx - R, top: cy - R, width: R * 2, height: R * 2, opacity: o, scale: String(s * (1 + kick * 0.06)), transformOrigin: '50% 50%' }}>
      {/* the glow: the dial is a light source. Strong on the dark sets, a hint in daylight. */}
      {glow > 0 ? <div style={{ ...abs, left: -R * 0.9, top: -R * 0.9, width: R * 3.8, height: R * 3.8, borderRadius: '50%', background: `radial-gradient(circle, ${col}70 0%, ${col}3a 34%, ${col}12 54%, ${col}00 70%)`, opacity: glow * (1 + kick * 0.5), mixBlendMode: 'screen' }} /> : null}
      <svg width={R * 2} height={R * 2} viewBox={`${-R} ${-R} ${R * 2} ${R * 2}`} style={{ overflow: 'visible', filter: 'drop-shadow(0 14px 34px rgba(2,6,10,.6))' }}>
        <circle r={R} fill={FACE} stroke="rgba(255,255,255,.2)" strokeWidth={R * 0.012} />
        <circle r={r} fill="none" stroke="rgba(255,255,255,.1)" strokeWidth={R * 0.075} />
        {spin > 0 ? <circle r={r} fill="none" stroke={col} strokeWidth={R * 0.075} strokeDasharray={`${circ * 0.08} ${circ * 0.17}`} strokeLinecap="round" transform={`rotate(${-spin * 360})`} opacity={0.75} />
          : <circle r={r} fill="none" stroke={col} strokeWidth={R * 0.075} strokeDasharray={`${circ * clamp(frac)} ${circ}`} strokeLinecap="round" transform="rotate(-90)" style={glow > 0 ? { filter: `drop-shadow(0 0 ${R * 0.06 * glow}px ${col})` } : undefined} />}
        {ticks}
        {/* the crown of a stopwatch, so it reads as a clock at a glance */}
        <rect x={-R * 0.07} y={-R * 1.12} width={R * 0.14} height={R * 0.14} rx={R * 0.03} fill={FACE} stroke="rgba(255,255,255,.2)" strokeWidth={R * 0.012} />
      </svg>
      <div style={{ ...abs, inset: 0, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', color: '#fff' }}>
        <div style={{ fontSize: R * (digits >= 2 ? 0.86 : 0.98), fontWeight: 900, fontStretch: '108%', letterSpacing: '-.05em', lineHeight: 0.86, color: num === '?' ? '#fff' : col, textShadow: glow > 0 ? `0 0 ${R * 0.22}px ${col}${glow > 0.7 ? '99' : '55'}` : undefined, fontVariantNumeric: 'tabular-nums', marginTop: unit ? -R * 0.04 : 0, minHeight: R * 0.8, display: 'flex', alignItems: 'center' }}>{num ?? ''}</div>
        {unit ? <div style={{ fontSize: R * 0.2, fontWeight: 800, letterSpacing: '.18em', color: 'rgba(255,255,255,.86)', marginTop: R * 0.02 }}>SEK.</div> : null}
      </div>
    </div>
  );
};
/* the result of a case, stamped across the lower edge of the dial: always the same words, from the first case on */
const Stamp: React.FC<{ cx: number; cy: number; R: number; k: number; text: string; sub?: string }> = ({ cx, cy, R, k, text, sub }) => {
  if (k <= 0) return null;
  const e = E.in(clamp(k)); const sc = lerp(2.3, 1, e);
  return (
    <div style={{ ...abs, left: cx, top: cy + R * 0.66, translate: '-50% -50%', rotate: '-7deg', scale: String(sc), opacity: clamp(k * 2.5), transformOrigin: '50% 50%' }}>
      <div style={{ display: 'inline-flex', alignItems: 'baseline', gap: R * 0.07, padding: `${R * 0.04}px ${R * 0.13}px ${R * 0.05}px`, borderRadius: R * 0.08, border: `${Math.max(5, R * 0.03)}px solid #ff5a48`, background: 'rgba(40,6,4,.9)', color: '#ff6f5e', whiteSpace: 'nowrap', boxShadow: '0 10px 30px rgba(2,6,10,.6)' }}>
        {sub ? <span style={{ fontSize: R * 0.2, fontWeight: 800, letterSpacing: '.12em' }}>{sub}</span> : null}
        <span style={{ fontSize: R * 0.36, fontWeight: 900, fontStretch: '108%', letterSpacing: '-.01em', fontVariantNumeric: 'tabular-nums' }}>{text}</span>
      </div>
    </div>
  );
};
const Pill: React.FC<{ cx: number; y: number; o?: number; size?: number; children: React.ReactNode; border?: string }> = ({ cx, y, o = 1, size = 27, children, border = 'rgba(255,255,255,.2)' }) => (
  <div style={{ ...abs, left: cx, top: y, translate: '-50% 0', opacity: o, padding: '8px 20px 7px', borderRadius: 99, background: FACE, border: `2px solid ${border}`, fontSize: size, fontWeight: 750 as any, letterSpacing: '.09em', textTransform: 'uppercase', color: 'rgba(255,255,255,.92)', whiteSpace: 'nowrap', fontVariantNumeric: 'tabular-nums' }}>{children}</div>
);

/* what the dial shows at time t. One function, so the picture can never disagree with itself. */
const rollTo = (t: number, a: number, b: number, from: number, to: number) => Math.round(lerp(from, to, E.out(seg(t, a, b))));
/* the silent count: the picture closes in around the dial and the phone (a vignette, not a night: the case is at 13:38) */
const focusAt = (t: number) => (shotAt(t).id === 'count' ? E.inOut(seg(t, S.count.start + 0.1, S.count.start + 0.8)) * (1 - seg(t, CUE.stamp4 + 0.55, S.count.end)) : 0);
const dialAt = (t: number) => {
  const id = shotAt(t).id;
  const base = { cx: 540, cy: 706, R: 172, num: null as string | null, frac: 0, hot: 0, o: 1, s: 1, kick: 0, spin: 0, stamp: 0, stampText: '1.000 kr.', stampSub: 'Movia' as string | undefined, clock: null as null | { left: string; now: string; inn: boolean }, label: true, glow: 0.4 };
  const rung = (key: string) => RUNGS.find((r) => r.key === key)!;
  if (id === 'hook') {
    const k = E.out5(seg(t, 0, 0.22));
    return { ...base, glow: 1, cy: 760, R: 214, label: false, num: '41', frac: 41 / 60, s: lerp(1.28, 1, k), hot: t >= CUE.stamp0 ? 1 : 0, stamp: seg(t, CUE.stamp0 - 0.1, CUE.stamp0), kick: Math.exp(-Math.max(0, t - CUE.stamp0) * 9) * (t >= CUE.stamp0 ? 1 : 0) };
  }
  if (id === 'ask') {
    const k = seg(t, CUE.spin, CUE.spin + 0.45); const q = t >= CUE.spin + 0.3;
    return { ...base, glow: 1, cy: 760, R: 214, num: q ? '?' : String(Math.max(5, rollTo(t, CUE.spin, CUE.spin + 0.3, 41, 5))), frac: lerp(41 / 60, 0.06, E.out(k)), spin: q ? (t - CUE.spin) * 0.55 : 0, s: 1 + (q ? Math.exp(-(t - CUE.spin - 0.3) * 8) * 0.08 : 0), o: 1 - seg(t, CUE.rewind, CUE.rewind + 0.15), label: false };
  }
  if (id === 'board') return null;
  if (id === 'leave' || id === 'swipe') {
    if (t < CUE.go1) return null;
    const k = seg(t, CUE.go1, CUE.swipe41); const n = Math.max(1, Math.round(41 * k)); const done = t >= CUE.swipe41;
    const r = rung('r41');
    return { ...base, cy: id === 'leave' ? 706 : 655, R: id === 'leave' ? 172 : 150, num: String(n), frac: (41 * k) / 60, s: pop(t, CUE.go1, 0.25), kick: done ? Math.exp(-(t - CUE.swipe41) * 8) : 0, clock: { left: r.left, now: done ? r.inn : '', inn: done } };
  }
  if (id === 'r41' || id === 'r13' || id === 'r8' || id === 'r6') {
    const r = rung(id); const i = RUNGS.indexOf(r); const st = CUE['stamp' + r.n]; const land = i === 0 ? S.r41.start : CUE['n' + r.n];
    const n = i === 0 ? 41 : rollTo(t, S[id].start, land + 0.1, RUNGS[i - 1].n, r.n);
    return { ...base, label: i === 0, num: String(n), frac: n / 60, hot: t >= st ? 1 : 0, stamp: seg(t, st - 0.1, st), kick: (t >= land ? Math.exp(-(t - land) * 9) : 0) + (t >= st ? Math.exp(-(t - st) * 9) : 0), clock: { left: r.left, now: r.inn, inn: true } };
  }
  if (id === 'run' || id === 'count') {
    const r = rung('r4'); const dt = t - CUE.T0; const done = t >= CUE.tick4;
    const n = dt < 1 ? null : String(Math.min(4, Math.floor(dt + 1e-6)));
    const sec = Math.min(4, Math.max(0, Math.floor(dt + 1e-6)));
    const beat = dt >= 1 ? Math.exp(-((dt + 1e-6) % 1) * 7) * (done && dt > 4.0 ? 0 : 1) : 0;
    return { ...base, glow: id === 'count' ? 0.4 + 0.5 * focusAt(t) : 0.4, cy: id === 'run' ? 706 : 655, R: id === 'run' ? 172 : 150, num: n, frac: clamp(Math.min(4, Math.max(0, dt)) / 60), hot: t >= CUE.stamp4 ? 1 : 0, stamp: seg(t, CUE.stamp4 - 0.1, CUE.stamp4), kick: beat + (t >= CUE.stamp4 ? Math.exp(-(t - CUE.stamp4) * 9) : 0), s: id === 'run' ? pop(t, S.run.start + 0.05, 0.25) : 1,
      clock: dt < 0 ? null : { left: r.left, now: '13:38:' + String(25 + sec), inn: done } };
  }
  return null;
};
const DialLayer: React.FC<{ t: number }> = ({ t }) => {
  const d = dialAt(t); if (!d) return null;
  const y0 = d.cy + d.R * d.s + 16;
  return (
    <>
      <Dial cx={d.cx} cy={d.cy} R={d.R} num={d.num} frac={d.frac} hot={d.hot} o={d.o} s={d.s} kick={d.kick} spin={d.spin} unit={d.num !== '?'} glow={d.glow} />
      {d.label ? <Pill cx={d.cx} y={y0} o={d.o * clamp(d.s)} size={30}>sekunder efter, at bussen kørte</Pill> : null}
      {d.clock ? (
        <Pill cx={d.cx} y={y0 + 60} o={d.o * clamp(d.s)} border={d.clock.inn ? 'rgba(255,90,72,.7)' : 'rgba(246,196,25,.6)'}>
          <span style={{ color: 'rgba(255,255,255,.7)' }}>Bus kørte </span><span style={{ color: C.signal }}>{d.clock.left}</span>
          {d.clock.now ? <><span style={{ color: 'rgba(255,255,255,.7)' }}>{d.clock.inn ? ' · check-in ' : ' · nu '}</span><span style={{ color: d.clock.inn ? '#ff7a6b' : '#fff' }}>{d.clock.now}</span></> : null}
        </Pill>
      ) : null}
      <Stamp cx={d.cx} cy={d.cy} R={d.R} k={d.stamp} text={d.stampText} sub={d.stampSub} />
    </>
  );
};

/* ---------------------------------------------------------------- captions */
const HIDE = new Set(['n41', 'n13', 'n8', 'n6', 'n4', 'field']);   // the dial says these numbers; the 216 scene sets its own line large
const hue = (key: string, w: string) => {
  const bare = w.replace(/[.,?:]/g, '').toLowerCase();
  if (key === 'stand' && bare === 'stå') return '#ff7a6b';
  if (key === 'tip' && bare === 'før') return C.signal;
  if (/\d/.test(w) || w === 'kr.') return C.signal;
  return '#fff';
};
const Word: React.FC<{ t: number; w: { key: string; w: string; s: number }; size?: number }> = ({ t, w, size }) => {
  const k = w.key === 'hook1' ? 1 : seg(t, w.s - 0.04, w.s + 0.05);   // the whole hook line is up on frame 0: the cover frame, and most people start muted
  return <span style={{ display: 'inline-block', opacity: k, translate: `0 ${(1 - E.out(k)) * 14}px`, color: hue(w.key, w.w), fontSize: size, marginRight: '0.24em', whiteSpace: 'nowrap' }}>{w.w}</span>;
};
const Captions: React.FC<{ t: number }> = ({ t }) => {
  const shown = LINES.filter((l) => !HIDE.has(l.key));
  const i = shown.findIndex((l, n) => t >= l.start - 0.05 && t < (shown[n + 1]?.start ?? 999) - 0.05);
  if (i < 0) return null;
  const line = shown[i]; const next = shown[i + 1];
  const after = LINES[LINES.findIndex((l) => l.key === line.key) + 1];   // the next line, shown or not: a caption never hangs over the next case
  if (shotAt(t).id === 'field') return null;
  const to = Math.min((next?.start ?? 999) - 0.05, (after?.start ?? 999) - 0.05, line.end + (line.key === 'r4' ? 0.5 : 0.95));
  const o = clamp((to - t) / 0.1);
  const words = WORDS.filter((w) => w.key === line.key);
  const big = line.key === 'hook1' || line.key === 'hook2';
  return <div style={{ ...abs, left: 76, top: 322, width: 930, fontWeight: 800, fontStretch: '106%', lineHeight: 1.1, letterSpacing: '-.018em', textShadow: SHADOW, opacity: o, fontSize: big ? 86 : line.key === 'send' ? 66 : 74 }}>{words.map((w, n) => <Word key={n} t={t} w={w} />)}</div>;
};

/* ---------------------------------------------------------------- small pieces */
const Tag: React.FC<{ t: number }> = ({ t }) => (
  <div style={{ ...abs, left: 76, top: 252, opacity: 1 - seg(t, S.fix.start - 0.1, S.fix.start + 0.1) }}>
    <div style={{ display: 'inline-block', fontSize: 29, fontWeight: 750 as any, letterSpacing: '.14em', textTransform: 'uppercase', color: '#11161b', background: C.signal, padding: '8px 16px 7px', borderRadius: 6 }}>Ægte sager fra Ankenævnet</div>
  </div>
);
const Chip: React.FC<{ x: number; y: number; o?: number; s?: number; children: React.ReactNode; border?: string; size?: number }> = ({ x, y, o = 1, s = 1, children, border = 'rgba(255,255,255,.22)', size = 38 }) => (
  <div style={{ ...abs, left: x, top: y, opacity: o, scale: String(s), transformOrigin: '0% 50%', display: 'inline-flex', alignItems: 'center', gap: 14, padding: '11px 22px', borderRadius: 14, background: 'rgba(8,14,19,.88)', border: `2px solid ${border}`, fontSize: size, fontWeight: 700, color: '#fff', whiteSpace: 'nowrap', boxShadow: '0 12px 34px rgba(2,6,10,.6)', fontVariantNumeric: 'tabular-nums' }}>{children}</div>
);
const Dot: React.FC<{ c: string }> = ({ c }) => <span style={{ width: 16, height: 16, borderRadius: 99, background: c, display: 'inline-block', boxShadow: `0 0 18px ${c}` }} />;

/* each case: the passenger's own explanation (labelled as one) and where the case comes from */
const CaseChips: React.FC<{ t: number }> = ({ t }) => {
  const id = shotAt(t).id;
  const r = id === 'run' ? RUNGS[4] : RUNGS.find((x) => x.key === id);
  if (!r) return null;
  const from = S[id].start;
  const a = pop(t, from + 0.18, 0.28);
  return <Chip x={76} y={1452} s={a} o={clamp(a * 2)} size={31}><span style={{ color: C.signal, fontWeight: 800 }}>Klagerens forklaring</span><span style={{ color: C.muted }}>· sag {r.sag}</span></Chip>;
};

/* the verdict: a small dial on each of the five slips */
const Verdict: React.FC<{ t: number }> = ({ t }) => {
  if (shotAt(t).id !== 'verdict') return null;
  return (
    <>
      {SLIPS.map(([x, z], i) => {
        const at = CUE.slip1 + i * 0.11 + 0.08; const s = pop(t, at, 0.24); if (s <= 0) return null;
        const [px, py] = project([x, 0.02, z - SLIP.h / 2 - 0.012], t);
        return <Dial key={i} cx={px} cy={py} R={62} num={String(RUNGS[i].n)} frac={RUNGS[i].n / 60} hot={1} s={s} o={clamp(s * 2)} glow={0.8} />;
      })}
    </>
  );
};

/* the 216: how common this is. Counts from the checked case list (Aug 2025 to Sep 2026). */
const Field: React.FC<{ t: number }> = ({ t }) => {
  if (shotAt(t).id !== 'field') return null;
  const ws = WORDS.filter((w) => w.key === 'field');   // 63 | af | 216 | sager i Ankenævnet handler om det samme.
  const n = Math.round(63 * E.out(seg(t, ws[0].s - 0.05, ws[0].s + 0.7)));
  const a = pop(t, ws[0].s - 0.08, 0.3), b = pop(t, ws[1].s - 0.04, 0.25), c = pop(t, CUE.split + 0.05, 0.3), d = pop(t, CUE.split + 0.3, 0.3), src = pop(t, ws[3].s + 0.3, 0.3);
  const [x1, z1] = gridPos(THE_ONE); const [ox, oy] = project([x1, 1.25, z1], t);
  return (
    <>
      <div style={{ ...abs, left: 70, top: 318, textShadow: SHADOW, opacity: clamp(a * 2), scale: String(a), transformOrigin: '0% 60%', whiteSpace: 'nowrap' }}>
        <span style={{ fontSize: 250, fontWeight: 900, fontStretch: '110%', letterSpacing: '-.05em', lineHeight: 0.9, color: C.signal, fontVariantNumeric: 'tabular-nums' }}>{n}</span>
        <span style={{ fontSize: 104, fontWeight: 850 as any, fontStretch: '108%', marginLeft: 22, opacity: clamp(b * 2) }}>af <span style={{ opacity: seg(t, ws[2].s - 0.04, ws[2].s + 0.05) }}>216</span></span>
      </div>
      <div style={{ ...abs, left: 76, top: 566, width: 930, fontSize: 62, fontWeight: 800, fontStretch: '106%', lineHeight: 1.12, letterSpacing: '-.018em', textShadow: SHADOW }}>{ws.slice(3).map((w, i) => <Word key={i} t={t} w={w} />)}</div>
      <Chip x={76} y={1372} s={c} o={clamp(c * 2)} size={38} border="rgba(234,75,60,.7)"><Dot c={C.lose} /><span>62 fastholdt</span></Chip>
      <Chip x={clamp(ox - 130, 76, 600)} y={oy - 96} s={d} o={clamp(d * 2)} size={36}><Dot c="#fff" /><span>1 annulleret</span></Chip>
      <Chip x={76} y={1452} s={src} o={clamp(src * 2)} size={28}><span style={{ color: C.muted }}>For sent check-in i app · Ankenævnet · aug. 2025 til sep. 2026</span></Chip>
    </>
  );
};

const EndCard: React.FC<{ t: number }> = ({ t }) => {
  const id = shotAt(t).id;
  if (id === 'fix') {
    const s = pop(t, CUE.swipeOk + 0.05, 0.3);
    return s > 0 ? <Chip x={76} y={520} s={s} o={clamp(s * 2) * (1 - seg(t, S.fix.end - 0.12, S.fix.end))} border="rgba(53,194,122,.8)"><Dot c={C.win} /><span>Checket ind</span><span style={{ color: C.muted }}>før påstigning</span></Chip> : null;
  }
  if (id !== 'send') return null;
  const k = E.out(seg(t, CUE.endCard, CUE.endCard + 0.4));
  return (
    <div style={{ ...abs, left: 60, top: 560, width: 880, opacity: k, translate: `0 ${(1 - k) * 24}px`, background: 'rgba(7,12,18,.9)', border: '2px solid rgba(255,255,255,.16)', borderRadius: 28, padding: '30px 36px 32px', boxShadow: '0 18px 50px rgba(2,6,10,.5)' }}>
      <div style={{ fontSize: 42, fontWeight: 750 as any, color: C.signal, lineHeight: 1.2, marginBottom: 6 }}>Læs mere på</div>
      <div style={{ fontSize: 98, fontWeight: 900, fontStretch: '108%', letterSpacing: '-.035em', lineHeight: 1 }}>afgiftsklage.dk</div>
      <div style={{ marginTop: 18, fontSize: 28, fontWeight: 600, color: 'rgba(255,255,255,.8)', lineHeight: 1.32 }}>Kilde: Ankenævnet for Bus, Tog og Metro,<br />afgørelse 25-0294, 25-0331, 25-0352, 26-0119<br />og 25-0411. Rejsereglerne pkt. 2.4.3.</div>
    </div>
  );
};

/* the rewind: 0.25 s of streaks and a glyph, so the cut back in time is read without a spoken "spol tilbage" */
const Rewind: React.FC<{ t: number }> = ({ t }) => {
  const a = CUE.rewind, b = S.board.start + 0.22;
  if (t < a || t > b) return null;
  const k = (t - a) / (b - a); const o = Math.sin(k * Math.PI);
  const bars = Array.from({ length: 16 }, (_, i) => {
    const y = rnd(i + Math.floor(t * 30) * 7) * 1920; const h = 4 + rnd(i * 3 + Math.floor(t * 30)) * 26;
    return <div key={i} style={{ ...abs, left: 0, right: 0, top: y, height: h, background: `rgba(255,255,255,${0.05 + rnd(i * 5 + Math.floor(t * 30) * 3) * 0.22})`, translate: `${(rnd(i + Math.floor(t * 30)) - 0.5) * 80}px 0` }} />;
  });
  return (
    <AbsoluteFill style={{ opacity: o }}>
      {bars}
      <div style={{ ...abs, left: 0, right: 0, top: 860, textAlign: 'center', fontSize: 210, fontWeight: 900, letterSpacing: '-.12em', color: '#fff', textShadow: SHADOW, translate: `${-k * 60}px 0` }}>◀◀</div>
    </AbsoluteFill>
  );
};

const Grade: React.FC<{ t: number; grain: string }> = ({ t, grain }) => {
  const f = Math.round(t * FPS);
  const id = shotAt(t).id; const dark = id === 'hook' || id === 'ask' || id === 'verdict' || id === 'field';
  const focus = focusAt(t);
  return (
    <>
      {/* the caption scrim: the sky goes deep blue behind the text. Lighter on the two dark sets. */}
      <div style={{ ...abs, inset: 0, background: dark ? 'linear-gradient(to bottom, rgba(5,9,13,.86) 0%, rgba(5,9,13,.62) 20%, rgba(5,9,13,0) 36%)' : 'linear-gradient(to bottom, rgba(10,38,84,.72) 0%, rgba(10,38,84,.56) 20%, rgba(10,38,84,.2) 34%, rgba(10,38,84,0) 46%)' }} />
      <div style={{ ...abs, inset: 0, background: dark ? 'linear-gradient(to top, rgba(5,9,13,.62) 0%, rgba(5,9,13,0) 24%)' : 'linear-gradient(to top, rgba(5,9,13,.4) 0%, rgba(5,9,13,0) 20%)' }} />
      <div style={{ ...abs, inset: 0, background: `radial-gradient(120% 80% at 50% 52%, rgba(0,0,0,0) 55%, rgba(0,0,0,${dark ? 0.4 : 0.2}) 100%)` }} />
      {focus > 0 ? <div style={{ ...abs, inset: 0, background: `radial-gradient(86% 52% at 50% 55%, rgba(3,6,10,0) 46%, rgba(3,6,10,${0.62 * focus}) 100%)` }} /> : null}
      <div style={{ ...abs, inset: -64, backgroundImage: `url(${grain})`, backgroundSize: '256px 256px', backgroundPosition: `${Math.floor(rnd(f) * 256)}px ${Math.floor(rnd(f + 99) * 256)}px`, opacity: 0.05, mixBlendMode: 'overlay' }} />
    </>
  );
};

export const makeGrain = () => {
  const cv = document.createElement('canvas'); cv.width = cv.height = 256; const c = cv.getContext('2d')!;
  const im = c.createImageData(256, 256);
  for (let i = 0; i < 256 * 256; i++) { const v = Math.floor(rnd(i * 1.37 + 5) * 255); im.data[i * 4] = im.data[i * 4 + 1] = im.data[i * 4 + 2] = v; im.data[i * 4 + 3] = 255; }
  c.putImageData(im, 0, 0); return cv.toDataURL('image/png');
};

export const Overlay: React.FC<{ grain: string; clean?: boolean }> = ({ grain, clean }) => {
  const t = useCurrentFrame() / FPS;
  return (
    <AbsoluteFill style={{ fontFamily: 'Archivo', color: '#fff' }}>
      <Grade t={t} grain={grain} />
      {clean ? null : <><Rewind t={t} /><Tag t={t} /><Captions t={t} /><DialLayer t={t} /><CaseChips t={t} /><Verdict t={t} /><Field t={t} /><EndCard t={t} /></>}
    </AbsoluteFill>
  );
};
void L;
