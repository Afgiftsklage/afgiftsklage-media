/* Everything flat on top of the Blender plate: captions (word by word, timed to the voice), speech bubbles pinned to
   the figures (pins.json, written by blender/shots.py -- pins), chips, the split-screen labels, the rewind, the end
   card and the grade. Instagram safe zone: text stays between y 250 and 1520, and left of x 960 between y 1100 and 1700. */
import React from 'react';
import { AbsoluteFill, useCurrentFrame } from 'remotion';
import { C, CUE, E, FPS, LINES, S, WORDS, clamp, lerp, rnd, seg, shotAt } from './lib';
import PINS from './pins.json';

const abs: React.CSSProperties = { position: 'absolute' };
const SHADOW = '0 2px 0 rgba(3,7,12,.7), 0 6px 26px rgba(3,7,12,.95), 0 0 70px rgba(3,7,12,.7)';
const pop = (t: number, a: number, d = 0.3) => (t < a ? 0 : E.back(seg(t, a, a + d)));

/* ---------------------------------------------------------------- captions */
const hue = (line: number, w: string) => {
  const bare = w.replace(/[.,:?]/g, '');
  if ((line === 3 || line === 15) && bare === 'ja') return C.signal;   // the same yellow ja in the hook and in the answer
  if (line === 14 && bare === 'notatet') return '#ff7a6b';
  if (line === 15 && bare === 'næste') return '#7fe0a8';
  if (/\d/.test(w) || w === 'kr.') return C.signal;
  return '#fff';
};
const Word: React.FC<{ t: number; w: { line: number; w: string; s: number }; size?: number }> = ({ t, w, size }) => {
  const k = w.line === 1 ? 1 : seg(t, w.s - 0.04, w.s + 0.05);   // the whole first line is up on frame 0: the cover frame, and most people start muted
  return <span style={{ display: 'inline-block', opacity: k, translate: `0 ${(1 - E.out(k)) * 14}px`, color: hue(w.line, w.w), fontSize: size, marginRight: '0.24em', whiteSpace: 'nowrap' }}>{w.w}</span>;
};
const TEXT: React.CSSProperties = { ...abs, left: 76, width: 930, fontWeight: 800, fontStretch: '106%', lineHeight: 1.1, letterSpacing: '-.018em', textShadow: SHADOW };
/* where a caption sits: at the top, except in the split (over the line, in the lower half's sky: the conductor's head and
   the hand with the card stay free) and over the scale (the clock is at the top). At most two lines, so long lines are smaller. */
const place = (t: number, n: number): { top: number; size: number } => {
  if (shotAt(t).id === 'split') return { top: 984, size: 60 };
  if (n === 13 || n === 14) return { top: 1372, size: n === 14 ? 78 : 74 };
  return { top: 322, size: n === 1 ? 82 : n === 8 || n === 10 ? 62 : n === 16 ? 66 : 74 };
};
const Captions: React.FC<{ t: number }> = ({ t }) => {
  /* line 2 ("850 kr.") stays up as a headline under line 3 */
  if (t >= LINES[1].start - 0.05 && t < LINES[3].start - 0.05) {
    const k = E.out5(seg(t, LINES[1].start - 0.05, LINES[1].start + 0.17));
    const words2 = WORDS.filter((w) => w.line === 3);
    const o = clamp(((LINES[3].start - 0.05) - t) / 0.1);
    return (
      <div style={{ ...TEXT, top: 306, opacity: o }}>
        <div style={{ fontSize: 200, fontWeight: 900, fontStretch: '110%', letterSpacing: '-.045em', lineHeight: 0.92, color: C.signal, scale: String(lerp(0.93, 1, k)), transformOrigin: '0% 60%', whiteSpace: 'nowrap', fontVariantNumeric: 'tabular-nums' }}>850 kr.</div>
        <div style={{ marginTop: 16, fontSize: 72 }}>{words2.map((w, n) => <Word key={n} t={t} w={w} />)}</div>
      </div>
    );
  }
  if (shotAt(t).id === 'scan') return null;           // her face and the handheld's own words fill the frame; line 10's caption starts with the desk
  const i = LINES.findIndex((l, n) => t >= l.start - 0.05 && t < (LINES[n + 1]?.start ?? 999) - 0.05);
  if (i < 0) return null;
  const line = LINES[i]; const next = LINES[i + 1];
  const to = Math.min((next?.start ?? 999) - 0.05, line.end + 0.95);
  const o = clamp((to - t) / 0.1);
  const words = WORDS.filter((w) => w.line === line.n);
  const p = place(t, line.n);
  return <div style={{ ...TEXT, top: p.top, opacity: o, fontSize: p.size }}>{words.map((w, n) => <Word key={n} t={t} w={w} />)}</div>;
};

/* ---------------------------------------------------------------- small pieces */
/* corner tag (Reels 18-27, Mads 7 Dec 2026): from 3.0 s, gone when the end card comes */
const StoryTag: React.FC<{ t: number }> = ({ t }) => (
  <div style={{ ...abs, right: 76, top: 256, opacity: (shotAt(t).id === 'scan' || (t > LINES[12].start - 0.4 && t < S.scale.end) ? 0 : 0.62) * seg(t, 3.0, 3.4) * (1 - seg(t, END - 0.1, END + 0.2)), fontSize: 26, fontWeight: 650 as any, letterSpacing: '.04em', color: 'rgba(255,255,255,.9)', textShadow: SHADOW, whiteSpace: 'nowrap' }}>Afgiftsklage · historie 25</div>
);
const END = CUE.sendIn + 0.85;            // the end card
const Chip: React.FC<{ x: number; y: number; o?: number; s?: number; children: React.ReactNode; border?: string; size?: number; origin?: string }> = ({ x, y, o = 1, s = 1, children, border = 'rgba(255,255,255,.22)', size = 38, origin = '0% 50%' }) => (
  <div style={{ ...abs, left: x, top: y, opacity: o, scale: String(s), transformOrigin: origin, display: 'inline-flex', alignItems: 'center', gap: 14, padding: '11px 22px', borderRadius: 14, background: 'rgba(8,14,19,.86)', border: `2px solid ${border}`, fontSize: size, fontWeight: 700, color: '#fff', whiteSpace: 'nowrap', boxShadow: '0 12px 34px rgba(2,6,10,.6)', fontVariantNumeric: 'tabular-nums' }}>{children}</div>
);
const Dot: React.FC<{ c: string }> = ({ c }) => <span style={{ width: 16, height: 16, borderRadius: 99, background: c, display: 'inline-block', boxShadow: `0 0 18px ${c}` }} />;

/* a speech bubble whose tail tip sits at (x, y). Scribbles = words you can't make out */
const Scribble: React.FC<{ t: number; w?: number }> = ({ t, w = 200 }) => {
  const ph = Math.floor(t * 12);
  const path = (row: number) => {
    let d = `M 0 ${row * 26 + 14}`;
    for (let i = 1; i <= 8; i++) d += ` Q ${i * (w / 8) - w / 16} ${row * 26 + 14 + (rnd(i + row * 9 + ph) - 0.5) * 22} ${i * (w / 8)} ${row * 26 + 14}`;
    return d;
  };
  return <svg width={w} height={70} style={{ display: 'block' }}>{[0, 1].map((r) => <path key={r} d={path(r)} stroke="#55606d" strokeWidth={7} fill="none" strokeLinecap="round" />)}</svg>;
};
const Bubble: React.FC<{ x: number; y: number; s: number; children: React.ReactNode; flip?: boolean; color?: string }> = ({ x, y, s, children, flip, color = '#fff' }) => {
  if (s <= 0) return null;
  return (
    <div style={{ ...abs, left: x, top: y, scale: String(s), transformOrigin: '0 0', opacity: clamp(s * 2) }}>
      <div style={{ ...abs, left: flip ? -260 : -40, top: -150, minWidth: 220, padding: '22px 30px', borderRadius: 46, background: color, boxShadow: '0 14px 40px rgba(2,6,10,.45)', whiteSpace: 'nowrap', fontSize: 78, fontWeight: 900, color: C.ink, lineHeight: 1 }}>{children}</div>
      <svg width={60} height={50} style={{ ...abs, left: flip ? -40 : -8, top: -48, transform: flip ? 'scaleX(-1)' : undefined }}><path d="M 8 0 L 0 50 L 44 0 Z" fill={color} /></svg>
    </div>
  );
};
/* three short strokes: the whistle */
const Whistle: React.FC<{ x: number; y: number; k: number }> = ({ x, y, k }) => {
  if (k <= 0 || k >= 1) return null;
  const o = Math.sin(k * Math.PI);
  return (
    <svg width={160} height={140} style={{ ...abs, left: x - 10, top: y - 110, opacity: o }}>
      {[0, 1, 2].map((i) => { const a = -0.9 + i * 0.6; const r0 = 30 + k * 30, r1 = 62 + k * 40; return <line key={i} x1={20 + Math.cos(a) * r0} y1={100 + Math.sin(a) * r0} x2={20 + Math.cos(a) * r1} y2={100 + Math.sin(a) * r1} stroke="#fff" strokeWidth={8} strokeLinecap="round" />; })}
    </svg>
  );
};

/* the pinned head of a figure (px in the shot's own picture), for the frame at t */
const pin = (key: keyof typeof PINS, t: number): [number, number] | null => {
  const list = PINS[key] as ([number, number] | null)[]; const f0 = Math.round(S[key.split('.')[0]].start * FPS);
  return list[clamp(Math.round(t * FPS) - f0, 0, list.length - 1)];
};
const Extras: React.FC<{ t: number }> = ({ t }) => {
  const id = shotAt(t).id;
  const out: React.ReactNode[] = [];
  if (id === 'open') {
    /* the whistle, then what she thought she heard: first a word you can't make out, then "Ja?" */
    const p = pin('open', t);
    if (p) {
      out.push(<Whistle key="w" x={p[0] + 34} y={p[1] + 60} k={t < 0.62 ? 0.3 + seg(t, 0, 0.62) * 0.7 : seg(t, 0.62, 1.1)} />);
      const s = pop(t, CUE.bubble, 0.3); const ja = t >= CUE.ja - 0.02;
      out.push(<Bubble key="b" x={p[0] + 70} y={p[1] + 26} s={s * (ja ? lerp(1.15, 1, E.out(seg(t, CUE.ja - 0.02, CUE.ja + 0.2))) : 1)}>{ja ? <span>Ja<span style={{ color: C.you }}>?</span></span> : <Scribble t={t} />}</Bubble>);
    }
  }
  if (id === 'board') {
    /* her account: labelled as hers for as long as the picture tells it */
    const s = pop(t, S.board.start + 0.3, 0.3), end = 1 - seg(t, S.board.end - 0.12, S.board.end);
    if (s > 0) out.push(<Chip key="hers" x={76} y={1436} s={s} o={clamp(s * 2) * end} border="rgba(239,106,78,.75)"><Dot c={C.you} /><span>Hendes forklaring</span></Chip>);
    const s2 = pop(t, S.board.start + 0.55, 0.3);
    if (s2 > 0) out.push(<Chip key="where" x={76} y={1346} s={s2} o={clamp(s2 * 2) * (1 - seg(t, CUE.hopOut - 0.2, CUE.hopOut - 0.05))} size={33}><span>DSB</span><span style={{ color: C.muted }}>Haslev → Næstved · 27. aug. 2025</span></Chip>);
    const p = pin('board', t);
    if (p && t > CUE.whistle - 0.4) {
      out.push(<Whistle key="w" x={p[0] + 30} y={p[1] + 56} k={seg(t, CUE.whistle - 0.05, CUE.whistle + 0.6)} />);
      /* gone before she is inside the train; never past the right edge */
      const b = pop(t, CUE.shout, 0.3) * (1 - seg(t, CUE.doorsClose, CUE.doorsClose + 0.2));
      out.push(<Bubble key="b" x={Math.min(p[0], 720) + 34} y={p[1] + 10} s={b * 0.8}><Scribble t={t} w={180} /></Bubble>);
    }
  }
  if (id === 'scale') {
    const a = pop(t, S.scale.start + 0.12, 0.3), b = pop(t, CUE.sweepEnd - 0.1, 0.3); const o = 1 - seg(t, LINES[12].start - 0.25, LINES[12].start - 0.1);
    if (a > 0) out.push(<Chip key="c1" x={76} y={1436} s={a} o={clamp(a * 2) * o}><Dot c={C.lose} /><span>Kontrol</span><span style={{ color: C.muted }}>kl. 16:37</span></Chip>);
    if (b > 0) out.push(<Chip key="c2" x={540} y={1436} s={b} o={clamp(b * 2) * o} border="rgba(246,196,25,.7)"><Dot c={C.signal} /><span>Notat</span><span style={{ color: C.signal }}>kl. 16:44</span></Chip>);
  }
  return <>{out}</>;
};

const EndCard: React.FC<{ t: number }> = ({ t }) => {
  if (t < END) return null;
  const k = E.out(seg(t, END, END + 0.4));
  return (
    <div style={{ ...abs, left: 60, top: 500, width: 880, opacity: k, translate: `0 ${(1 - k) * 24}px`, background: 'rgba(7,12,18,.9)', border: '2px solid rgba(255,255,255,.16)', borderRadius: 28, padding: '24px 36px 26px', boxShadow: '0 18px 50px rgba(2,6,10,.5)' }}>
      <div style={{ fontSize: 40, fontWeight: 750 as any, color: C.signal, lineHeight: 1.2, marginBottom: 4 }}>Læs mere på</div>
      <div style={{ fontSize: 98, fontWeight: 900, fontStretch: '108%', letterSpacing: '-.035em', lineHeight: 1 }}>afgiftsklage.dk</div>
      <div style={{ marginTop: 12, fontSize: 32, fontWeight: 650 as any, color: 'rgba(255,255,255,.9)', lineHeight: 1.25 }}>Flere rigtige sager om kontrolafgifter · @afgiftsklage</div>
      <div style={{ marginTop: 14, fontSize: 28, fontWeight: 600, color: 'rgba(255,255,255,.8)', lineHeight: 1.32 }}>Kilde: Ankenævnet for Bus, Tog og Metro, sag 25-0462.<br />DSB: 750 kr. + 100 kr. i rykkergebyr.</div>
    </div>
  );
};

/* the split: a line between the two halves, a label on each, and the shout in her half */
const Split: React.FC<{ t: number }> = ({ t }) => {
  if (shotAt(t).id !== 'split') return null;
  const k = E.out(seg(t, S.split.start, S.split.start + 0.3));
  const a = pop(t, S.split.start + 0.1, 0.3), b = pop(t, S.split.start + 0.25, 0.3);
  const p = pin('split.her', t); const sb = pop(t, S.split.start + 0.35, 0.3);
  return (
    <>
      <div style={{ ...abs, left: 0, top: 960, width: 1080, height: 230, background: 'linear-gradient(to bottom, rgba(10,34,74,.78) 0%, rgba(10,34,74,.62) 60%, rgba(10,34,74,0) 100%)' }} />
      <div style={{ ...abs, left: 0, top: 956, width: 1080 * k, height: 8, background: C.signal, boxShadow: `0 0 26px ${C.signal}` }} />
      {p ? <Bubble x={p[0] - 34} y={p[1] + 60} s={sb * 0.6} flip><Scribble t={t} w={150} /></Bubble> : null}
      <Chip x={76} y={872} s={a} o={clamp(a * 2)} border="rgba(239,106,78,.85)" size={36}><Dot c={C.you} /><span>Hendes forklaring</span></Chip>
      <Chip x={76} y={1446} s={b} o={clamp(b * 2)} border="rgba(246,196,25,.85)" size={36}><Dot c={C.signal} /><span>Kontrollørens notat</span></Chip>
    </>
  );
};

/* the rewind: 0.3 s of streaks and a glyph, so the cut back in time is read without a spoken "spol tilbage" */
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
  const id = shotAt(t).id;
  const day = !['note', 'scan', 'complaint', 'scale'].includes(id); const top = id !== 'scan';
  return (
    <>
      {/* the caption scrim; heavier in daylight, where the sky is bright behind the captions */}
      <div style={{ ...abs, inset: 0, background: day ? 'linear-gradient(to bottom, rgba(10,34,74,.56) 0%, rgba(10,34,74,.46) 20%, rgba(10,34,74,.15) 33%, rgba(10,34,74,0) 42%)' : !top ? 'none' : 'linear-gradient(to bottom, rgba(5,9,13,.86) 0%, rgba(5,9,13,.62) 20%, rgba(5,9,13,0) 36%)' }} />
      <div style={{ ...abs, inset: 0, background: day ? 'linear-gradient(to top, rgba(5,9,13,.4) 0%, rgba(5,9,13,0) 20%)' : 'linear-gradient(to top, rgba(5,9,13,.62) 0%, rgba(5,9,13,0) 24%)' }} />
      <div style={{ ...abs, inset: 0, background: 'radial-gradient(120% 80% at 50% 52%, rgba(0,0,0,0) 55%, rgba(0,0,0,.26) 100%)' }} />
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
      {clean ? null : <><Rewind t={t} /><Split t={t} /><StoryTag t={t} /><Captions t={t} /><Extras t={t} /><EndCard t={t} /></>}
    </AbsoluteFill>
  );
};
