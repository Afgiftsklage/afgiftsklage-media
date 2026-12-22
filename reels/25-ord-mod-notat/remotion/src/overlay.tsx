/* Everything flat on top of the 3D picture: captions (word by word, timed to the voice), the tag, speech bubbles
   pinned to the figures, chips, the split-screen labels, the source line, the rewind, and the grade.
   Instagram safe zone: text stays between y 250 and 1520, and left of x 960 between y 1100 and 1700. */
import React from 'react';
import { AbsoluteFill, useCurrentFrame } from 'remotion';
import { C, CUE, E, FPS, LINES, S, WORDS, clamp, lerp, rnd, seg, shotAt } from './lib';
import { SC, project } from './story';
import { CON_DOOR, HER_DOOR } from './parts';

type V3 = [number, number, number];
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
  const k = seg(t, w.s - 0.04, w.s + 0.05);
  return <span style={{ display: 'inline-block', opacity: k, translate: `0 ${(1 - E.out(k)) * 14}px`, color: hue(w.line, w.w), fontSize: size, marginRight: '0.24em', whiteSpace: 'nowrap' }}>{w.w}</span>;
};
const Captions: React.FC<{ t: number }> = ({ t }) => {
  /* line 2 ("850 kr.") stays up as a headline under line 3 (line 1, the whistle, is an ordinary caption since 22 Dec) */
  if (t >= LINES[1].start - 0.05 && t < (LINES[3]?.start ?? 99) - 0.05) {
    const k = E.out5(seg(t, LINES[1].start - 0.05, LINES[1].start + 0.17));
    const words2 = WORDS.filter((w) => w.line === 3);
    const o = clamp(((LINES[3].start - 0.05) - t) / 0.1);
    return (
      <div style={{ ...abs, left: 76, top: 300, width: 930, fontWeight: 800, fontStretch: '106%', lineHeight: 1.1, letterSpacing: '-.018em', textShadow: SHADOW, opacity: o }}>
        <div style={{ fontSize: 200, fontWeight: 900, fontStretch: '110%', letterSpacing: '-.045em', lineHeight: 0.92, color: C.signal, scale: String(lerp(0.93, 1, k)), transformOrigin: '0% 60%', whiteSpace: 'nowrap', fontVariantNumeric: 'tabular-nums' }}>850 kr.</div>
        <div style={{ marginTop: 16, fontSize: 76 }}>{words2.map((w, n) => <Word key={n} t={t} w={w} />)}</div>
      </div>
    );
  }
  const i = LINES.findIndex((l, n) => t >= l.start - 0.05 && t < (LINES[n + 1]?.start ?? 999) - 0.05);
  if (i < 0) return null;
  const line = LINES[i]; const next = LINES[i + 1];
  const to = Math.min((next?.start ?? 999) - 0.05, line.end + 0.95);
  const o = clamp((to - t) / 0.1);
  const words = WORDS.filter((w) => w.line === line.n);
  const split = shotAt(t).id === 'split';
  const big = line.n === 14 || line.n === 16;
  return <div style={{ ...abs, left: 76, top: split ? 300 : 322, width: 930, fontWeight: 800, fontStretch: '106%', lineHeight: 1.1, letterSpacing: '-.018em', textShadow: SHADOW, opacity: o, fontSize: big ? 82 : split ? 70 : 74 }}>{words.map((w, n) => <Word key={n} t={t} w={w} />)}</div>;
};

/* ---------------------------------------------------------------- small pieces */
const Tag: React.FC<{ t: number }> = ({ t }) => (
  <div style={{ ...abs, left: 76, top: 236, opacity: 1 - seg(t, S.send.start - 0.1, S.send.start + 0.1) }}>
    <div style={{ display: 'inline-block', fontSize: 27, fontWeight: 750 as any, letterSpacing: '.14em', textTransform: 'uppercase', color: '#11161b', background: C.signal, padding: '7px 15px 6px', borderRadius: 6 }}>Ægte sag fra Ankenævnet</div>
  </div>
);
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

const HEAD = 1.62;
const Extras: React.FC<{ t: number }> = ({ t }) => {
  const id = shotAt(t).id;
  const out: React.ReactNode[] = [];
  /* her account: labelled as hers on every shot that tells it */
  if (['board', 'remember', 'reader', 'out', 'whistle', 'hopon'].includes(id)) {
    const s = pop(t, S.board.start + 0.3, 0.3);
    const o = clamp(s * 2) * (1 - seg(t, S.hopon.end - 0.12, S.hopon.end));
    if (s > 0) out.push(<Chip key="hers" x={76} y={1430} s={s} o={o} border="rgba(239,106,78,.75)"><Dot c={C.you} /><span>Hendes forklaring</span></Chip>);
  }
  if (id === 'board' || id === 'remember') {
    const s = pop(t, S.board.start + 0.55, 0.3);
    if (s > 0) out.push(<Chip key="where" x={76} y={1338} s={s} o={clamp(s * 2) * (1 - seg(t, S.remember.end - 0.12, S.remember.end))} size={34}><span>DSB</span><span style={{ color: C.muted }}>Haslev → Næstved · 27. aug. 2025</span></Chip>);
  }
  if (id === 'thought') {
    const [x, y] = project([0.05, HEAD + 0.15, 0], t);
    const s = pop(t, CUE.bubble, 0.3);
    const ja = t >= CUE.ja - 0.02;
    out.push(<Bubble key="b" x={x + 30} y={y - 10} s={s * (ja ? lerp(1.15, 1, E.out(seg(t, CUE.ja - 0.02, CUE.ja + 0.2))) : 1)}>{ja ? <span>Ja<span style={{ color: C.you }}>?</span></span> : <Scribble t={t} />}</Bubble>);
  }
  if (id === 'remember') {
    const [x, y] = project([HER_DOOR, 0.06 + HEAD + 0.25, -0.42], t);
    const s = pop(t, CUE.startle, 0.25);
    if (s > 0) out.push(<div key="ex" style={{ ...abs, left: x + 120, top: y - 10, scale: String(s), fontSize: 150, fontWeight: 900, color: C.signal, textShadow: SHADOW }}>!</div>);
  }
  if (id === 'whistle') {
    const [x, y] = project([CON_DOOR, HEAD + 0.1, -0.3], t);
    out.push(<Whistle key="w" x={x + 10} y={y} k={seg(t, CUE.whistle - 0.05, CUE.whistle + 0.55)} />);
    const s = pop(t, CUE.shout, 0.3) * (1 - seg(t, S.whistle.end - 0.15, S.whistle.end));
    out.push(<Bubble key="b" x={x + 6} y={y - 30} s={s * 0.8} flip><Scribble t={t} w={180} /></Bubble>);
  }
  if (id === 'complaint') {
    const w = WORDS.find((x) => x.line === 10 && x.w.toLowerCase().startsWith('ankenævnet'));
    const s = pop(t, (w?.s ?? S.complaint.start + 1) + 0.1, 0.3);
    if (s > 0) out.push(<Chip key="abtm" x={76} y={1380} s={s} o={clamp(s * 2)} size={36} border="rgba(246,196,25,.6)"><Dot c={C.signal} /><span>Ankenævnet for Bus, Tog og Metro</span></Chip>);
  }
  if (id === 'clock') {
    const a = pop(t, S.clock.start + 0.15, 0.3), b = pop(t, CUE.sweep + 0.95, 0.3);
    out.push(<Chip key="c1" x={76} y={1330} s={a} o={clamp(a * 2)}><Dot c={C.lose} /><span>Kontrol</span><span style={{ color: C.muted }}>kl. 16.37</span></Chip>);
    if (b > 0) out.push(<Chip key="c2" x={76} y={1430} s={b} o={clamp(b * 2)} border="rgba(246,196,25,.7)"><Dot c={C.signal} /><span>Notat</span><span style={{ color: C.signal }}>kl. 16.44</span></Chip>);
  }
  if (id === 'scale') {
    const [lx, ly] = project([-1.05 * SC, 0.25, 0.4], t);
    const [rx, ry] = project([1.05 * SC, 0.25, 0.4], t);
    const a = pop(t, CUE.ord, 0.3), b = pop(t, CUE.notat, 0.3);
    if (a > 0) out.push(<Chip key="l" x={lx - 120} y={ly} s={a} o={clamp(a * 2)} origin="50% 50%" size={40}><Dot c={C.you} /><span>Dit ord</span></Chip>);
    if (b > 0) out.push(<Chip key="r" x={rx - 120} y={ry} s={b} o={clamp(b * 2)} origin="50% 50%" size={40} border="rgba(246,196,25,.7)"><Dot c={C.signal} /><span>Notatet</span></Chip>);
    const c = pop(t, CUE.tip + 0.35, 0.3);
    if (c > 0) out.push(<Chip key="src" x={76} y={1440} s={c} o={clamp(c * 2)} size={32}><span style={{ color: C.muted }}>Ankenævnet for Bus, Tog og Metro</span><span>sag 25-0462</span></Chip>);
  }
  if (id === 'send') {
    const a = S.send.start + 0.9; const k = E.out(seg(t, a, a + 0.4));
    out.push(<div key="endScrim" style={{ ...abs, left: 0, right: 0, top: 1060, bottom: 0, opacity: k, background: 'linear-gradient(180deg, rgba(7,12,16,0) 0%, rgba(7,12,16,.62) 38%, rgba(7,12,16,.78) 100%)' }} />);
    out.push(
      <div key="end" style={{ ...abs, left: 76, top: 1240, opacity: k, translate: `0 ${(1 - k) * 24}px`, textShadow: SHADOW }}>
        <div style={{ fontSize: 42, fontWeight: 750 as any, color: C.signal, lineHeight: 1.2, marginBottom: 6 }}>Læs mere på</div>
        <div style={{ fontSize: 88, fontWeight: 900, fontStretch: '108%', letterSpacing: '-.035em', lineHeight: 1 }}>afgiftsklage.dk</div>
        <div style={{ marginTop: 14, fontSize: 30, fontWeight: 600, color: 'rgba(255,255,255,.86)', lineHeight: 1.3 }}>Kilde: Ankenævnet for Bus, Tog og Metro,<br />afgørelse 25-0462. DSB, 750 kr. + 100 kr. rykkergebyr.</div>
      </div>);
  }
  return <>{out}</>;
};

/* the split: a line between the two halves, a label on each, and her shout in both */
const Split: React.FC<{ t: number }> = ({ t }) => {
  if (shotAt(t).id !== 'split') return null;
  const k = E.out(seg(t, S.split.start, S.split.start + 0.3));
  const a = pop(t, S.split.start + 0.1, 0.3), b = pop(t, S.split.start + 0.25, 0.3);
  /* her shout: in her account from the platform; in the note from the door */
  const [hx, hy] = project([-3.25, HEAD + 0.15, 1.25], t, 958, 'her');
  const [nx, ny] = project([HER_DOOR, HEAD + 0.2, 0.05], t, 958);
  const sb = pop(t, S.split.start + 0.35, 0.3) * (1 - seg(t, CUE.goIn - 0.1, CUE.goIn + 0.05) * 0);
  const sbN = pop(t, S.split.start + 0.35, 0.3) * (1 - seg(t, CUE.goIn, CUE.goIn + 0.15));
  return (
    <>
      <div style={{ ...abs, left: 0, top: 956, width: 1080 * k, height: 8, background: C.signal, boxShadow: `0 0 26px ${C.signal}` }} />
      <Bubble x={hx + 16} y={hy} s={sb * 0.62}><Scribble t={t} w={150} /></Bubble>
      <Bubble x={nx + 16} y={962 + ny} s={sbN * 0.62}><Scribble t={t + 0.3} w={150} /></Bubble>
      <Chip x={76} y={888} s={a} o={clamp(a * 2)} border="rgba(239,106,78,.85)"><Dot c={C.you} /><span>Hendes forklaring</span></Chip>
      <Chip x={76} y={1440} s={b} o={clamp(b * 2)} border="rgba(246,196,25,.85)"><Dot c={C.signal} /><span>Kontrollørens notat</span><span style={{ color: C.muted }}>kl. 16.44</span></Chip>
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
  const day = !['open', 'thought', 'note', 'complaint', 'clock', 'scale'].includes(id);
  return (
    <>
      {/* the caption scrim; heavier in daylight, where the sky is bright behind the captions */}
      <div style={{ ...abs, inset: 0, background: day ? 'linear-gradient(to bottom, rgba(5,9,13,.9) 0%, rgba(5,9,13,.7) 21%, rgba(5,9,13,0) 38%)' : 'linear-gradient(to bottom, rgba(5,9,13,.86) 0%, rgba(5,9,13,.62) 20%, rgba(5,9,13,0) 36%)' }} />
      <div style={{ ...abs, inset: 0, background: 'linear-gradient(to top, rgba(5,9,13,.62) 0%, rgba(5,9,13,0) 24%)' }} />
      <div style={{ ...abs, inset: 0, background: 'radial-gradient(120% 80% at 50% 52%, rgba(0,0,0,0) 55%, rgba(0,0,0,.38) 100%)' }} />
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
      {clean ? null : <><Rewind t={t} /><Split t={t} /><Tag t={t} /><Captions t={t} /><Extras t={t} /></>}
    </AbsoluteFill>
  );
};
export type { V3 };
