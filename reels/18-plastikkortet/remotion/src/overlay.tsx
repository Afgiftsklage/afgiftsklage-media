/* Everything flat on top of the 3D picture: captions (word by word, timed to the voice), chips with the facts that
   are not spoken (date, route, why the card ran out, the source), the calendar labels, the end card, and the grade.
   Instagram safe zone: text stays between y 250 and 1520, and left of x 960 between y 1100 and 1700. */
import React from 'react';
import { AbsoluteFill, useCurrentFrame } from 'remotion';
import { C, CUE, E, FPS, LINES, S, WORDS, clamp, rnd, seg, shotAt } from './lib';
import { project } from './story';
import { calPos } from './parts';

const abs: React.CSSProperties = { position: 'absolute' };
const SHADOW = '0 2px 0 rgba(3,7,12,.7), 0 6px 26px rgba(3,7,12,.95), 0 0 70px rgba(3,7,12,.7)';
const pop = (t: number, a: number, d = 0.3) => (t < a ? 0 : E.back(seg(t, a, a + d)));

/* ---------------------------------------------------------------- captions */
const hue = (key: string, w: string) => {
  const bare = w.replace(/[.,?:]/g, '').toLowerCase();
  if (key === 'hook2' && bare === 'bestilt') return C.win;
  if (key === 'plastic' && bare === 'plastikkort') return C.amber;
  if (key === 'fixed' && bare === 'står') return '#ff7a6b';
  if (key === 'tip' && bare === 'bestilt') return C.amber;
  if (key === 'tip' && bare === 'gyldigt') return C.win;
  if (key === 'rule' && bare === 'før') return C.signal;
  if (key === 'expired' && bare === 'udløbet') return '#ff7a6b';
  if (/\d/.test(w) || w === 'kr.') return C.signal;
  return '#fff';
};
const Word: React.FC<{ t: number; w: { key: string; w: string; s: number }; size?: number }> = ({ t, w, size }) => {
  const k = w.key === 'hook1' ? 1 : seg(t, w.s - 0.04, w.s + 0.05);   // the whole first line is up on frame 0: the cover frame, and most people start muted
  return <span style={{ display: 'inline-block', opacity: k, translate: `0 ${(1 - E.out(k)) * 14}px`, color: hue(w.key, w.w), fontSize: size, marginRight: '0.24em', whiteSpace: 'nowrap' }}>{w.w}</span>;
};
const Captions: React.FC<{ t: number }> = ({ t }) => {
  const i = LINES.findIndex((l, n) => t >= l.start - 0.05 && t < (LINES[n + 1]?.start ?? 999) - 0.05);
  if (i < 0) return null;
  const line = LINES[i]; const next = LINES[i + 1];
  const to = Math.min((next?.start ?? 999) - 0.05, line.end + 0.95);
  const o = clamp((to - t) / 0.1);
  const words = WORDS.filter((w) => w.key === line.key);
  const big = line.key === 'hook1' || line.key === 'hook2' || line.key === 'tip';
  const long = line.shown.length > 52;
  return <div style={{ ...abs, left: 76, top: 322, width: 930, fontWeight: 800, fontStretch: '106%', lineHeight: 1.1, letterSpacing: '-.018em', textShadow: SHADOW, opacity: o, fontSize: big ? 86 : long ? 64 : 74 }}>{words.map((w, n) => <Word key={n} t={t} w={w} />)}</div>;
};

/* ---------------------------------------------------------------- small pieces */
const Tag: React.FC<{ t: number }> = ({ t }) => (
  <div style={{ ...abs, left: 76, top: 252, opacity: 1 - seg(t, S.rule.start - 0.1, S.rule.start + 0.1) }}>
    <div style={{ display: 'inline-block', fontSize: 29, fontWeight: 750 as any, letterSpacing: '.14em', textTransform: 'uppercase', color: '#11161b', background: C.signal, padding: '8px 16px 7px', borderRadius: 6 }}>Ægte sag fra klagenævnet</div>
  </div>
);
const Chip: React.FC<{ x: number; y: number; o?: number; s?: number; children: React.ReactNode; border?: string; size?: number; origin?: string; center?: boolean }> = ({ x, y, o = 1, s = 1, children, border = 'rgba(255,255,255,.22)', size = 38, origin = '0% 50%', center }) => (
  <div style={{ ...abs, left: x, top: y, translate: center ? '-50% 0' : undefined, opacity: o, scale: String(s), transformOrigin: origin, display: 'inline-flex', alignItems: 'center', gap: 14, padding: '11px 22px', borderRadius: 14, background: 'rgba(8,14,19,.88)', border: `2px solid ${border}`, fontSize: size, fontWeight: 700, color: '#fff', whiteSpace: 'nowrap', boxShadow: '0 12px 34px rgba(2,6,10,.6)', fontVariantNumeric: 'tabular-nums' }}>{children}</div>
);
const Dot: React.FC<{ c: string }> = ({ c }) => <span style={{ width: 16, height: 16, borderRadius: 99, background: c, display: 'inline-block', boxShadow: `0 0 18px ${c}` }} />;

/* facts that are on screen but not spoken, one per shot */
const Chips: React.FC<{ t: number }> = ({ t }) => {
  const id = shotAt(t).id;
  const fade = (a: number, b: number) => clamp((t - a) / 0.01) * (1 - seg(t, b - 0.12, b));
  if (id === 'board') { const a = pop(t, S.board.start + 0.45, 0.3); return <Chip x={76} y={1430} s={a} o={clamp(a * 2)} size={32}><span style={{ color: C.signal, fontWeight: 800 }}>Mandag 8. december 2025</span><span style={{ color: C.muted }}>· Maribo – Nykøbing F.</span></Chip>; }
  if (id === 'expired') { const a = pop(t, CUE.udloebet + 0.25, 0.3); return a > 0 ? <Chip x={76} y={1452} s={a} o={clamp(a * 2) * fade(0, S.expired.end)} size={30}><Dot c={C.lose} /><span>Fornyelsen var ikke betalt inden fristen</span></Chip> : null; }
  if (id === 'control' || id === 'scan') { const a = pop(t, CUE.clock, 0.3); return a > 0 ? <Chip x={76} y={1452} s={a} o={clamp(a * 2)} size={40} border="rgba(234,75,60,.7)"><span style={{ color: C.muted }}>Kontrol kl.</span><span style={{ color: '#ff7a6b', fontWeight: 900 }}>07.40</span></Chip> : null; }
  if (id === 'fixed') { const a = pop(t, CUE.staar + 0.35, 0.3); return a > 0 ? <Chip x={76} y={1452} s={a} o={clamp(a * 2)} size={28}><span style={{ color: C.muted }}>Ankenævnet for Bus, Tog og Metro · sag 26-0002 · 2. sep. 2026</span></Chip> : null; }
  if (id === 'rule') { const a = pop(t, CUE.okCard + 0.1, 0.3); return a > 0 ? <Chip x={76} y={1452} s={a} o={clamp(a * 2)} border="rgba(53,194,122,.8)"><Dot c={C.win} /><span>Kortet er kommet og gælder</span></Chip> : null; }
  return null;
};

/* the calendar: three labels pinned to their days */
const CalLabels: React.FC<{ t: number }> = ({ t }) => {
  const id = shotAt(t).id;
  if (id !== 'days' && id !== 'fixed') return null;
  const tag = (d: number, at: number, label: React.ReactNode, col: string, dy = -100) => {
    const s = id === 'fixed' ? 1 : pop(t, at, 0.3); if (s <= 0) return null;
    const [x, z] = calPos(d); const [px, py] = project([x, 0.1, z], t);
    return <Chip x={px} y={py + dy} s={s} o={clamp(s * 2)} size={34} border={col} origin="50% 100%" center><Dot c={col} />{label}</Chip>;
  };
  const centre = (el: React.ReactNode) => el;
  if (id === 'days') return (
    <>
      {centre(tag(8, S.days.start + 0.25, <span>Kontrol</span>, C.lose))}
      {centre(tag(6, CUE.walk0 - 0.3, <span>Bestilt</span>, C.amber))}
      {centre(tag(20, CUE.arrive + 0.05, <span>Gyldig fra</span>, C.win))}
    </>
  );
  const s9 = pop(t, CUE.rettet + 0.05, 0.3);
  const [x9, z9] = calPos(9); const [px, py] = project([x9, 0.1, z9], t);
  return s9 > 0 ? <Chip x={px} y={py - 140} s={s9} o={clamp(s9 * 2)} size={34} border="#5fb0c4" origin="50% 100%" center><Dot c="#5fb0c4" /><span>Rettet</span></Chip> : null;
};

const EndCard: React.FC<{ t: number }> = ({ t }) => {
  if (shotAt(t).id !== 'send') return null;
  const k = E.out(seg(t, CUE.endCard, CUE.endCard + 0.4));
  return (
    <div style={{ ...abs, left: 60, top: 600, width: 880, opacity: k, translate: `0 ${(1 - k) * 24}px`, background: 'rgba(7,12,18,.9)', border: '2px solid rgba(255,255,255,.16)', borderRadius: 28, padding: '30px 36px 32px', boxShadow: '0 18px 50px rgba(2,6,10,.5)' }}>
      <div style={{ fontSize: 42, fontWeight: 750 as any, color: C.signal, lineHeight: 1.2, marginBottom: 6 }}>Læs mere på</div>
      <div style={{ fontSize: 98, fontWeight: 900, fontStretch: '108%', letterSpacing: '-.035em', lineHeight: 1 }}>afgiftsklage.dk</div>
      <div style={{ marginTop: 18, fontSize: 28, fontWeight: 600, color: 'rgba(255,255,255,.8)', lineHeight: 1.32 }}>Kilde: Ankenævnet for Bus, Tog og Metro,<br />afgørelse 26-0002 (2. september 2026).</div>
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
  const id = shotAt(t).id; const day = id === 'rule' || id === 'tip' || id === 'send';
  return (
    <>
      {/* the caption scrim: dark on the dark sets, deep blue over the daylight sky */}
      <div style={{ ...abs, inset: 0, background: day ? 'linear-gradient(to bottom, rgba(10,38,84,.72) 0%, rgba(10,38,84,.56) 20%, rgba(10,38,84,.2) 34%, rgba(10,38,84,0) 46%)' : 'linear-gradient(to bottom, rgba(5,9,13,.86) 0%, rgba(5,9,13,.62) 20%, rgba(5,9,13,0) 36%)' }} />
      <div style={{ ...abs, inset: 0, background: day ? 'linear-gradient(to top, rgba(5,9,13,.4) 0%, rgba(5,9,13,0) 20%)' : 'linear-gradient(to top, rgba(5,9,13,.62) 0%, rgba(5,9,13,0) 24%)' }} />
      <div style={{ ...abs, inset: 0, background: `radial-gradient(120% 80% at 50% 52%, rgba(0,0,0,0) 55%, rgba(0,0,0,${day ? 0.2 : 0.4}) 100%)` }} />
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
      {clean ? null : <><Rewind t={t} /><Tag t={t} /><Captions t={t} /><Chips t={t} /><CalLabels t={t} /><EndCard t={t} /></>}
    </AbsoluteFill>
  );
};
