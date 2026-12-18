/* Everything flat on top of the 3D picture: captions (word by word, timed to the voice), the one-stop strip, chips with
   the facts that are not spoken (line, date, the period, case number), THE CLOCK, the end card, the grade.
   Instagram safe zone: text stays between y 250 and 1520, and left of x 960 between y 1100 and 1700.

   THE CLOCK shows the card's own rule: weekdays 07:00 to 09:00 in red (the line printed on her card), and the time of
   the check, 08:25 (the inspector boarded at 08:25:18; the board: "kl. 08:25"). Nothing else. */
import React from 'react';
import { AbsoluteFill, useCurrentFrame } from 'remotion';
import { C, CASE, CUE, E, FPS, L, LINES, S, WORDS, clamp, lerp, rnd, seg, shotAt } from './lib';

const abs: React.CSSProperties = { position: 'absolute' };
const SHADOW = '0 2px 0 rgba(3,7,12,.7), 0 6px 26px rgba(3,7,12,.95), 0 0 70px rgba(3,7,12,.7)';
const pop = (t: number, a: number, d = 0.3) => (t < a ? 0 : E.back(seg(t, a, a + d)));
const FACE = 'rgba(7,12,18,.93)';
const RED = '#ff5a48';

/* ---------------------------------------------------------------- the clock */
const clockAt = (t: number) => {
  const id = shotAt(t).id;
  if (id !== 'rule' && id !== 'fine') return null;
  const s = id === 'rule' ? pop(t, CUE.lift + 0.05, 0.4) : 1;
  const wedge = E.inOut(seg(t, CUE.wedge, CUE.wedge + 0.55));
  const k = E.inOut(seg(t, CUE.sweep, CUE.land));          // 07:00 -> 08:25
  const mins = 7 * 60 + 85 * k;
  const landed = t >= CUE.land;
  const kick = landed ? Math.exp(-(t - CUE.land) * 8) : 0;
  const shrink = id === 'fine' ? E.inOut(seg(t, S.fine.start, S.fine.start + 0.5)) : 0;   // makes room for the slip
  return { s, wedge, mins, landed, kick, cx: 540, cy: lerp(780, 560, shrink), R: lerp(236, 160, shrink), o: 1 - seg(t, S.fine.end - 0.15, S.fine.end) };
};
const Clock: React.FC<{ t: number }> = ({ t }) => {
  const c = clockAt(t); if (!c || c.s <= 0) return null;
  const { R } = c;
  const ang = (deg: number) => ((deg - 90) * Math.PI) / 180;
  const pt = (deg: number, r: number) => [Math.cos(ang(deg)) * r, Math.sin(ang(deg)) * r];
  const wr = R * 0.8; const a0 = 210, a1 = 210 + 60 * c.wedge;
  const [x0, y0] = pt(a0, wr), [x1, y1] = pt(a1, wr);
  const hourDeg = (c.mins / 60) * 30, minDeg = (c.mins % 60) * 6;
  const hot = c.landed ? 1 : 0;
  const rim = hot ? RED : 'rgba(255,255,255,.28)';
  const hh = Math.floor(c.mins / 60), mm = Math.floor(c.mins % 60);
  const label = `${String(hh).padStart(2, '0')}:${String(mm).padStart(2, '0')}`;
  return (
    <div style={{ ...abs, left: c.cx - R, top: c.cy - R, width: R * 2, height: R * 2, opacity: c.o * clamp(c.s * 2), scale: String(c.s * (1 + c.kick * 0.07)), transformOrigin: '50% 50%' }}>
      {/* the glow: the clock is a light source on the dark set */}
      <div style={{ ...abs, left: -R * 0.9, top: -R * 0.9, width: R * 3.8, height: R * 3.8, borderRadius: '50%', background: `radial-gradient(circle, ${hot ? RED : C.signal}66 0%, ${hot ? RED : C.signal}30 34%, ${hot ? RED : C.signal}10 54%, transparent 70%)`, opacity: 0.8 + c.kick * 0.6, mixBlendMode: 'screen' }} />
      <svg width={R * 2} height={R * 2} viewBox={`${-R} ${-R} ${R * 2} ${R * 2}`} style={{ overflow: 'visible', filter: 'drop-shadow(0 14px 34px rgba(2,6,10,.6))' }}>
        <circle r={R} fill={FACE} stroke={rim} strokeWidth={R * (hot ? 0.03 : 0.014)} />
        {/* 07:00 to 09:00: the time the card is not valid on weekdays */}
        {c.wedge > 0 ? <path d={`M0 0 L${x0} ${y0} A${wr} ${wr} 0 0 1 ${x1} ${y1} Z`} fill={RED} opacity={0.32 + hot * 0.2} /> : null}
        {c.wedge > 0 ? <path d={`M${x0} ${y0} A${wr} ${wr} 0 0 1 ${x1} ${y1}`} fill="none" stroke={RED} strokeWidth={R * 0.05} strokeLinecap="round" style={{ filter: `drop-shadow(0 0 ${R * 0.05}px ${RED})` }} /> : null}
        {Array.from({ length: 60 }, (_, i) => {
          const big = i % 5 === 0; const [ax, ay] = pt(i * 6, R * (big ? 0.84 : 0.88)); const [bx, by] = pt(i * 6, R * 0.93);
          return <line key={i} x1={ax} y1={ay} x2={bx} y2={by} stroke="rgba(255,255,255,.55)" strokeWidth={big ? R * 0.022 : R * 0.009} strokeLinecap="round" />;
        })}
        {[12, 3, 6, 9, 7].map((h) => { const [x, y] = pt((h % 12) * 30, R * 0.66); const red = (h === 7 || h === 9) && c.wedge > 0.2;
          return <text key={h} x={x} y={y + R * 0.07} textAnchor="middle" fontFamily="Archivo" fontWeight={900} fontSize={R * 0.2} fill={red ? '#ff8a7c' : 'rgba(255,255,255,.85)'}>{h}</text>; })}
        {/* the hands */}
        <line x1={0} y1={0} x2={pt(hourDeg, R * 0.46)[0]} y2={pt(hourDeg, R * 0.46)[1]} stroke="#fff" strokeWidth={R * 0.06} strokeLinecap="round" />
        <line x1={0} y1={0} x2={pt(minDeg, R * 0.72)[0]} y2={pt(minDeg, R * 0.72)[1]} stroke={hot ? '#ff8a7c' : '#fff'} strokeWidth={R * 0.032} strokeLinecap="round" />
        <circle r={R * 0.05} fill={hot ? RED : C.signal} />
      </svg>
      {/* the time, under the clock */}
      <div style={{ ...abs, left: '50%', top: R * 2 + 18, translate: '-50% 0', padding: '8px 22px 7px', borderRadius: 99, background: FACE, border: `2px solid ${hot ? 'rgba(255,90,72,.8)' : 'rgba(246,196,25,.5)'}`, fontSize: 34, fontWeight: 800, letterSpacing: '.08em', color: '#fff', whiteSpace: 'nowrap', fontVariantNumeric: 'tabular-nums', opacity: clamp(seg(t, CUE.sweep - 0.1, CUE.sweep + 0.1)) }}>
        <span style={{ color: 'rgba(255,255,255,.7)' }}>TORSDAG </span><span style={{ color: hot ? '#ff8a7c' : '#fff' }}>{label}</span>
      </div>
    </div>
  );
};

/* ---------------------------------------------------------------- the hook: "ét stop" as a strip, the bus dot runs from one stop to the next */
const StopStrip: React.FC<{ t: number }> = ({ t }) => {
  if (shotAt(t).id !== 'hook') return null;
  const k = E.out(seg(t, -0.9, CUE.brake));
  const W = 420, x0 = 540 - W / 2;
  const land = t >= CUE.brake ? Math.exp(-(t - CUE.brake) * 8) : 0;
  return (
    <div style={{ ...abs, left: x0 - 40, top: 610, width: W + 80, height: 96, borderRadius: 48, background: FACE, border: '2px solid rgba(255,255,255,.18)', boxShadow: '0 12px 34px rgba(2,6,10,.5)' }}>
      <div style={{ ...abs, left: 40, right: 40, top: 46, height: 4, background: 'rgba(255,255,255,.35)', borderRadius: 2 }} />
      <div style={{ ...abs, left: 40, top: 46, height: 4, width: W * k, background: C.signal, borderRadius: 2 }} />
      {[0, 1].map((i) => <div key={i} style={{ ...abs, left: 40 + i * W - 14, top: 34, width: 28, height: 28, borderRadius: 99, background: i === 1 && t >= CUE.brake ? C.signal : '#0b1217', border: `5px solid ${C.signal}` }} />)}
      <div style={{ ...abs, left: 40 + W * k - 26, top: 22, width: 52, height: 52, borderRadius: 14, background: C.signal, boxShadow: `0 0 ${20 + land * 30}px ${C.signal}`, scale: String(1 + land * 0.15), display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
        <svg width="34" height="30" viewBox="0 0 34 30"><rect x="3" y="2" width="28" height="20" rx="5" fill="#11161b" /><rect x="7" y="6" width="20" height="8" rx="2" fill={C.signal} /><circle cx="10" cy="25" r="3.5" fill="#11161b" /><circle cx="24" cy="25" r="3.5" fill="#11161b" /></svg>
      </div>
    </div>
  );
};

/* ---------------------------------------------------------------- captions */
const hue = (key: string, w: string) => {
  const bare = w.replace(/[.,?:]/g, '').toLowerCase();
  if (bare === 'betalt') return '#5fe39a';
  if (key === 'rule' && bare === '7-9') return '#ff8a7c';
  if (key === 'lost' && bare === 'tabte') return '#ff8a7c';
  if (key === 'tip' && bare === 'før') return C.signal;
  if (/\d/.test(w) || w === 'kr.') return C.signal;
  return '#fff';
};
const Word: React.FC<{ t: number; w: { key: string; w: string; s: number } }> = ({ t, w }) => {
  const k = w.key === 'hook1' ? 1 : seg(t, w.s - 0.04, w.s + 0.05);   // the whole hook line is up on frame 0: the cover frame, and most people start muted
  return <span style={{ display: 'inline-block', opacity: k, translate: `0 ${(1 - E.out(k)) * 14}px`, color: hue(w.key, w.w), marginRight: '0.24em', whiteSpace: 'nowrap' }}>{w.w}</span>;
};
/* CAPTION RULE (16 Dec 2026 check of the PC final): never more than 2 rows. A line that would wrap to 3+ rows is shown in
   pages of at most 2 rows, broken after a comma or full stop where it can be; a page appears with its first word. Widths
   are measured on a canvas in the real font (Archivo 800, +6 % for the 106 % stretch, the -0.018em tracking and the
   0.24em word gap), with 4 % to spare. */
const CAP_W = 930 * 0.96;
let _cv: CanvasRenderingContext2D | null = null;
const wordW = (w: string, size: number) => {
  if (!_cv && typeof document !== 'undefined') _cv = document.createElement('canvas').getContext('2d');
  let px = w.length * size * 0.58;
  if (_cv) { _cv.font = `800 ${size}px Archivo`; px = _cv.measureText(w).width * 1.06; }
  return px - w.length * size * 0.018 + size * 0.24;
};
const rows = (ws: { w: string }[], size: number) => { let n = 0, x = Infinity; for (const w of ws) { const d = wordW(w.w, size); if (x + d > CAP_W) { n++; x = d; } else x += d; } return n; };
type W = (typeof WORDS)[number];
const pages = (ws: W[], size: number): W[][] => {
  const clauses: W[][] = []; let c: W[] = [];
  for (const w of ws) { c.push(w); if (/[,.:;?]$/.test(w.w)) { clauses.push(c); c = []; } }
  if (c.length) clauses.push(c);
  const out: W[][] = []; let cur: W[] = [];
  const add = (part: W[]) => { for (const w of part) { if (rows([...cur, w], size) > 2) { out.push(cur); cur = []; } cur.push(w); } };
  for (const cl of clauses) {
    if (rows([...cur, ...cl], size) <= 2) cur = [...cur, ...cl];
    else if (rows(cl, size) <= 2) { if (cur.length) out.push(cur); cur = [...cl]; }
    else add(cl);
  }
  if (cur.length) out.push(cur);
  return out;
};
const Captions: React.FC<{ t: number }> = ({ t }) => {
  const i = LINES.findIndex((l, n) => t >= l.start - 0.05 && t < (LINES[n + 1]?.start ?? 999) - 0.05);
  if (i < 0) return null;
  const line = LINES[i]; const next = LINES[i + 1];
  const to = Math.min((next?.start ?? 999) - 0.05, line.end + 0.95);
  // v4 (18 Dec): the card shot ends pushing in until the fine fills the frame; its caption goes right after the line so
  // it never sits on the fine's KONTROLAFGIFT heading
  const to2 = line.key === 'fine' ? Math.min(to, line.end + 0.1) : to;
  const o = clamp((to2 - t) / 0.1);
  const big = line.key === 'hook1';
  const size = big ? 92 : line.key === 'naevn' ? 64 : line.key === 'send' || line.key === 'tip' || line.key === 'klage' ? 68 : 74;
  const pg = pages(WORDS.filter((w) => w.key === line.key), size);
  let words = pg[0];
  for (const p of pg) if (t >= p[0].s - 0.05) words = p;
  return <div style={{ ...abs, left: 76, top: 322, width: 930, fontWeight: 800, fontStretch: '106%', lineHeight: 1.1, letterSpacing: '-.018em', textShadow: SHADOW, opacity: o, fontSize: size }}>{words.map((w, n) => <Word key={n} t={t} w={w} />)}</div>;
};

/* ---------------------------------------------------------------- small pieces */
const Tag: React.FC<{ t: number }> = ({ t }) => (
  <div style={{ ...abs, left: 76, top: 252, opacity: 1 - seg(t, S.tip.start - 0.1, S.tip.start + 0.1) }}>
    <div style={{ display: 'inline-block', fontSize: 29, fontWeight: 750 as any, letterSpacing: '.14em', textTransform: 'uppercase', color: '#11161b', background: C.signal, padding: '8px 16px 7px', borderRadius: 6 }}>Ægte sag fra Ankenævnet</div>
  </div>
);
/* the series tag (Mads 7 Dec 2026): small, top right, from 3.0 s, never on the opening; gone before the end card */
const StoryTag: React.FC<{ t: number }> = ({ t }) => (
  <div style={{ ...abs, right: 76, top: 262, opacity: 0.62 * seg(t, 3.0, 3.4) * (1 - seg(t, S.send.end - 2.2, S.send.end - 1.9)), fontSize: 26, fontWeight: 650 as any, letterSpacing: '.04em', color: 'rgba(255,255,255,.9)', textShadow: SHADOW, whiteSpace: 'nowrap' }}>Afgiftsklage · historie 20</div>
);
const Chip: React.FC<{ x: number; y: number; o?: number; s?: number; children: React.ReactNode; border?: string; size?: number }> = ({ x, y, o = 1, s = 1, children, border = 'rgba(255,255,255,.22)', size = 38 }) => (
  <div style={{ ...abs, left: x, top: y, opacity: o, scale: String(s), transformOrigin: '0% 50%', display: 'inline-flex', alignItems: 'center', gap: 14, padding: '11px 22px', borderRadius: 14, background: 'rgba(8,14,19,.88)', border: `2px solid ${border}`, fontSize: size, fontWeight: 700, color: '#fff', whiteSpace: 'nowrap', boxShadow: '0 12px 34px rgba(2,6,10,.6)', fontVariantNumeric: 'tabular-nums' }}>{children}</div>
);
const Dot: React.FC<{ c: string }> = ({ c }) => <span style={{ width: 16, height: 16, borderRadius: 99, background: c, display: 'inline-block', boxShadow: `0 0 18px ${c}` }} />;

const Chips: React.FC<{ t: number; plate?: boolean }> = ({ t, plate }) => {
  const id = shotAt(t).id; const sh = S[id];
  const out = (o: number) => o * (1 - seg(t, sh.end - 0.12, sh.end));
  if (id === 'paid') { const s = pop(t, CUE.paidOk, 0.3); return s > 0 ? <Chip x={76} y={1372} s={s} o={out(clamp(s * 2))} border="rgba(53,194,122,.8)"><Dot c={C.win} /><span>Betalt</span><span style={{ color: C.muted }}>{CASE.period[0].slice(0, 5)}–{CASE.period[1]}</span></Chip> : null; }
  if (id === 'board') { const s = pop(t, sh.start + 0.45, 0.3); return s > 0 ? <Chip x={76} y={1452} s={s} o={out(clamp(s * 2))} size={31}><span style={{ color: C.signal, fontWeight: 800 }}>{CASE.company} · linje {CASE.line}</span><span style={{ color: C.muted }}>· {CASE.day} {CASE.date}</span></Chip> : null; }
  if (plate && id === 'ctrl') return null;      // the stop's display in the picture shows 4A 08:25
  if (plate && id === 'paid') { const s = pop(t, CUE.paidOk, 0.3); return s > 0 ? <Chip x={76} y={1560} s={s} o={out(clamp(s * 2))} size={34} border="rgba(53,194,122,.8)"><Dot c={C.win} /><span>Betalt</span><span style={{ color: C.muted }}>{CASE.period[0].slice(0, 5)}–{CASE.period[1]}</span></Chip> : null; }
  if (id === 'ctrl') { const s = pop(t, CUE.clock - 0.05, 0.3); return s > 0 ? <Chip x={76} y={540} s={s} o={out(clamp(s * 2))} size={64} border="rgba(246,196,25,.7)"><span style={{ fontSize: 30, color: C.muted, letterSpacing: '.1em' }}>KL.</span><span style={{ fontWeight: 900 }}>{CASE.time}</span></Chip> : null; }
  if (id === 'klage') { const s = pop(t, CUE.letter + 0.3, 0.3); return s > 0 ? <Chip x={76} y={1452} s={s} o={out(clamp(s * 2))} size={31}><span style={{ color: C.signal, fontWeight: 800 }}>Klagerens forklaring</span></Chip> : null; }
  if (id === 'naevn') { const s = pop(t, CUE.naevnChip, 0.3); return s > 0 ? <Chip x={76} y={plate ? 1552 : 1452} s={s} o={out(clamp(s * 2))} size={31}><span>Ankenævnet for Bus, Tog og Metro</span></Chip> : null; }
  if (id === 'lost') { const s = pop(t, CUE.stamp + 0.15, 0.3); return s > 0 ? <Chip x={76} y={plate ? 1552 : 1452} s={s} o={clamp(s * 2)} size={31} border="rgba(234,75,60,.7)"><Dot c={C.lose} /><span>Sag {CASE.sag}</span><span style={{ color: C.muted }}>· afgjort {CASE.decided}</span></Chip> : null; }
  if (id === 'tip') { const s = pop(t, CUE.ticket + 0.05, 0.3); return s > 0 ? <Chip x={76} y={560} s={s} o={out(clamp(s * 2))} border="rgba(53,194,122,.8)"><Dot c={C.win} /><span>Billet</span><span style={{ color: C.muted }}>før påstigning</span></Chip> : null; }
  return null;
};

const EndCard: React.FC<{ t: number }> = ({ t }) => {
  if (shotAt(t).id !== 'send') return null;
  const k = E.out(seg(t, CUE.endCard, CUE.endCard + 0.4));
  return (
    <div style={{ ...abs, left: 60, top: 600, width: 880, opacity: k, translate: `0 ${(1 - k) * 24}px`, background: 'rgba(7,12,18,.9)', border: '2px solid rgba(255,255,255,.16)', borderRadius: 28, padding: '30px 36px 32px', boxShadow: '0 18px 50px rgba(2,6,10,.5)' }}>
      <div style={{ fontSize: 42, fontWeight: 750 as any, color: C.signal, lineHeight: 1.2, marginBottom: 6 }}>Læs mere på</div>
      <div style={{ fontSize: 98, fontWeight: 900, fontStretch: '108%', letterSpacing: '-.035em', lineHeight: 1 }}>afgiftsklage.dk</div>
      <div style={{ marginTop: 12, fontSize: 32, fontWeight: 650 as any, color: 'rgba(255,255,255,.9)', lineHeight: 1.25 }}>Flere rigtige sager om kontrolafgifter · @afgiftsklage</div>
      <div style={{ marginTop: 16, fontSize: 26, fontWeight: 600, color: 'rgba(255,255,255,.7)', lineHeight: 1.32 }}>Kilde: Ankenævnet for Bus, Tog og Metro,<br />afgørelse {CASE.sag} ({CASE.decided}).</div>
    </div>
  );
};

/* the rewind: 0.25 s of streaks and a glyph, so the cut back in time is read without a spoken "spol tilbage" */
const Rewind: React.FC<{ t: number }> = ({ t }) => {
  const a = CUE.rewind, b = S.board.start + 0.22;
  if (t < a || t > b) return null;
  const k = (t - a) / (b - a); const o = Math.sin(k * Math.PI);
  const f = Math.floor(t * 30);
  const bars = Array.from({ length: 16 }, (_, i) => {
    const y = rnd(i + f * 7) * 1920; const h = 4 + rnd(i * 3 + f) * 26;
    return <div key={i} style={{ ...abs, left: 0, right: 0, top: y, height: h, background: `rgba(255,255,255,${0.05 + rnd(i * 5 + f * 3) * 0.22})`, translate: `${(rnd(i + f) - 0.5) * 80}px 0` }} />;
  });
  return (
    <AbsoluteFill style={{ opacity: o }}>
      {bars}
      <div style={{ ...abs, left: 0, right: 0, top: 860, textAlign: 'center', fontSize: 210, fontWeight: 900, letterSpacing: '-.12em', color: '#fff', textShadow: SHADOW, translate: `${-k * 60}px 0` }}>◀◀</div>
    </AbsoluteFill>
  );
};

const DARK = new Set(['rule', 'fine', 'klage', 'naevn', 'lost']);
const DARK_PLATE = new Set(['klage', 'naevn', 'lost']);       // the plate: only the desk is dark; look/rule/fine are the card in the bus
const Grade: React.FC<{ t: number; grain: string; plate?: boolean }> = ({ t, grain, plate }) => {
  const f = Math.round(t * FPS);
  const id = shotAt(t).id; const dark = (plate ? DARK_PLATE : DARK).has(id);
  const look = plate ? (id === 'look' || id === 'rule' || id === 'fine') : id === 'look';
  return (
    <>
      {/* the caption scrim: deep blue behind the text in daylight, near black on the dark set */}
      <div style={{ ...abs, inset: 0, background: dark || look ? 'linear-gradient(to bottom, rgba(5,9,13,.86) 0%, rgba(5,9,13,.62) 20%, rgba(5,9,13,0) 36%)' : 'linear-gradient(to bottom, rgba(10,38,84,.72) 0%, rgba(10,38,84,.56) 20%, rgba(10,38,84,.2) 34%, rgba(10,38,84,0) 46%)' }} />
      <div style={{ ...abs, inset: 0, background: dark ? 'linear-gradient(to top, rgba(5,9,13,.62) 0%, rgba(5,9,13,0) 24%)' : 'linear-gradient(to top, rgba(5,9,13,.4) 0%, rgba(5,9,13,0) 20%)' }} />
      <div style={{ ...abs, inset: 0, background: `radial-gradient(120% 80% at 50% 52%, rgba(0,0,0,0) 55%, rgba(0,0,0,${dark ? 0.4 : look ? 0.5 : 0.2}) 100%)` }} />
      {/* a warm morning wash on the daylight shots */}
      {!dark ? <div style={{ ...abs, inset: 0, background: 'linear-gradient(115deg, rgba(255,190,110,.10) 0%, rgba(255,190,110,0) 55%)', mixBlendMode: 'screen' }} /> : null}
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

export const Overlay: React.FC<{ grain: string; clean?: boolean; plate?: boolean }> = ({ grain, clean, plate }) => {
  const t = useCurrentFrame() / FPS;
  return (
    <AbsoluteFill style={{ fontFamily: 'Archivo', color: '#fff' }}>
      <Grade t={t} grain={grain} plate={plate} />
      {clean ? null : plate
        ? <><Rewind t={t} /><Tag t={t} /><StoryTag t={t} /><Captions t={t} /><Chips t={t} plate /><EndCard t={t} /></>
        : <><Rewind t={t} /><Tag t={t} /><Captions t={t} /><StopStrip t={t} /><Clock t={t} /><Chips t={t} /><EndCard t={t} /></>}
    </AbsoluteFill>
  );
};
void L;
