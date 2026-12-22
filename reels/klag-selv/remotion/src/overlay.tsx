/* Everything flat on top of the Blender plate: captions (word by word, timed to the voice), the amount at the hook,
   the source chip on the wall of 253 slips, the end card and the grade (scrims, vignette, grain).
   The site screens, the slips and the 6 lit decisions are in the 3D picture itself, so nothing here repeats them.
   Instagram safe zone: text stays between y 250 and 1520, and left of x 960 between y 1100 and 1700.
   Faces: captions sit at the top (y 322) except in the end shot, where her head is in the top third, so they drop
   below her hands (CAP_Y). */
import React from 'react';
import { AbsoluteFill, useCurrentFrame } from 'remotion';
import { C, CUE, E, FPS, LINES, S, WORDS, clamp, lerp, rnd, seg, shotAt } from './lib';

/* dark wall shots (same list as the plate's look) */
export const isDark = (id: string) => ['grid', 'match'].includes(id);
/* caption top per shot */
const CAP_Y: Record<string, number> = { end: 860 };

const abs: React.CSSProperties = { position: 'absolute' };
const SHADOW = '0 2px 0 rgba(3,7,12,.7), 0 6px 26px rgba(3,7,12,.95), 0 0 70px rgba(3,7,12,.7)';
const pop = (t: number, a: number, d = 0.3) => (t < a ? 0 : E.back(seg(t, a, a + d)));

/* ---------------------------------------------------------------- captions */
/* one coloured keyword per caption line at most (DIGEST 15 Dec) */
const hue = (line: number, w: string) => {
  const bare = w.replace(/[.,?]/g, '');
  if (line === 1 && bare === 'rødt') return '#ff7a6b';
  if (line === 4 && bare === 'gratis') return C.win;
  if (line === 5 && bare === 'første') return C.signal;
  if (line === 6 && bare === '6') return C.signal;
  if (line === 8 && bare === 'afgiftsklage.dk') return C.signal;
  if (line === 10 && bare === 'Gratis') return C.win;
  if (line === 11 && (bare === '49' || bare === 'kr')) return C.signal;
  return '#fff';
};
type W = { line: number; w: string; s: number };
const Word: React.FC<{ t: number; w: W; size?: number }> = ({ t, w, size }) => {
  const k = seg(t, w.s - 0.04, w.s + 0.05);
  return <span style={{ display: 'inline-block', opacity: k, translate: `0 ${(1 - E.out(k)) * 14}px`, color: hue(w.line, w.w), fontSize: size, marginRight: '0.24em', whiteSpace: 'nowrap' }}>{w.w}</span>;
};
const paginate = (words: W[], maxc: number): W[][] => {
  const len = (ws: W[]) => ws.reduce((a, w) => a + w.w.length + 1, -1);
  if (len(words) <= maxc) return [words];
  let best = -1, score = 1e9;
  for (let i = 1; i < words.length; i++) {
    const a = len(words.slice(0, i)), b = len(words.slice(i));
    const punct = /[.:;?]$/.test(words[i - 1].w) ? 0 : /,$/.test(words[i - 1].w) ? 4 : 12;
    const over = Math.max(0, a - maxc) + Math.max(0, b - maxc);
    const sc = over * 10 + punct + Math.abs(a - b) * 0.1;
    if (sc < score) { score = sc; best = i; }
  }
  return [...paginate(words.slice(0, best), maxc), ...paginate(words.slice(best), maxc)];
};
const Captions: React.FC<{ t: number }> = ({ t }) => {
  let i = LINES.findIndex((l, n) => t >= l.start - 0.05 && t < (LINES[n + 1]?.start ?? 999) - 0.05);
  if (i < 0 && t > 0.5) return null;
  i = Math.max(0, i);
  // the hook: "Scanneren bipper rødt." is up whole from frame one and stays while the amount is spoken (the amount
  // itself is the big plate lower down, away from her face)
  if (LINES[i].n === 2) i = 0;
  const line = LINES[i]; const next = LINES[i + 1];
  const to = line.n === 1 ? LINES[2].start - 0.05 : Math.min((next?.start ?? 999) - 0.05, line.end + 0.95);
  const o = clamp((to - t) / 0.1);
  const words = WORDS.filter((w) => w.line === line.n);
  const id = shotAt(t).id;
  const top = id === 'scan' && line.n >= 3 ? 1180 : CAP_Y[id] ?? 322;
  const base: React.CSSProperties = { ...abs, left: 76, top, width: 930, fontWeight: 800, fontStretch: '106%', lineHeight: 1.1, letterSpacing: '-.018em', textShadow: SHADOW, opacity: o };
  if (line.n === 1) return <div style={{ ...base, fontSize: 70, whiteSpace: 'nowrap' }}>{words.map((w, n) => <span key={n} style={{ display: 'inline-block', marginRight: '0.24em', whiteSpace: 'nowrap', color: hue(1, w.w) }}>{w.w}</span>)}</div>;
  const pages = paginate(words, 44);   // at most 2 lines on screen: a long line is shown in pages, each as it is spoken
  let pi = 0; pages.forEach((pg, k) => { if (t >= pg[0].s - 0.05) pi = k; });
  return <div style={{ ...base, fontSize: 74 }}>{pages[pi].map((w, n) => <Word key={pi + '-' + n} t={t} w={w} />)}</div>;
};

/* ---------------------------------------------------------------- the amount at the hook */
const Amount: React.FC<{ t: number }> = ({ t }) => {
  const a = LINES[1].start - 0.03;                       // lands on the spoken "tusind"
  const b = LINES[2].start - 0.05;                       // gives way to the question, which takes its place
  if (t < a || t >= b) return null;
  const k = pop(t, a, 0.28); const out = 1 - seg(t, b - 0.12, b);
  return (
    <div style={{ ...abs, left: 76, top: 1170, display: 'inline-flex', alignItems: 'baseline', padding: '6px 30px 14px', borderRadius: 20, background: 'rgba(8,14,19,.9)', border: '2px solid rgba(234,75,60,.75)', boxShadow: '0 16px 40px rgba(2,6,10,.6)', whiteSpace: 'nowrap', opacity: clamp(k * 2) * out, scale: String(lerp(0.9, 1, clamp(k))), transformOrigin: '0% 60%' }}>
      <span style={{ fontSize: 168, fontWeight: 900, fontStretch: '110%', letterSpacing: '-.045em', lineHeight: 1, color: C.signal, fontVariantNumeric: 'tabular-nums' }}>1.000 kr.</span>
    </div>
  );
};

/* ---------------------------------------------------------------- chips and the end card */
const Chip: React.FC<{ x: number; y: number; o?: number; s?: number; children: React.ReactNode; border?: string; size?: number }> = ({ x, y, o = 1, s = 1, children, border = 'rgba(255,255,255,.22)', size = 38 }) => (
  <div style={{ ...abs, left: x, top: y, opacity: o, scale: String(s), transformOrigin: '0% 50%', display: 'inline-flex', alignItems: 'center', gap: 14, padding: '11px 22px', borderRadius: 14, background: 'rgba(8,14,19,.86)', border: `2px solid ${border}`, fontSize: size, fontWeight: 700, color: '#fff', whiteSpace: 'nowrap', boxShadow: '0 12px 34px rgba(2,6,10,.6)', fontVariantNumeric: 'tabular-nums' }}>{children}</div>
);

const Extras: React.FC<{ t: number }> = ({ t }) => {
  const id = shotAt(t).id;
  const out: React.ReactNode[] = [];
  if (id === 'grid') {
    // the source of "6 af 253", while the 6 are lit (checked sheet of 17 Dec 2026: 20 Aug 2025 to 28 Oct 2026)
    const s = pop(t, CUE.all253 + 0.15, 0.3);
    if (s > 0) out.push(<Chip key="src" x={76} y={1420} s={s} o={clamp(s * 2) * (1 - seg(t, S.grid.end - 0.2, S.grid.end))} size={32}><span>Ankenævnet for Bus, Tog og Metro</span><span style={{ color: C.muted }}>aug. 2025-okt. 2026</span></Chip>);
  }
  if (id === 'end') {
    const a = CUE.endCard; const k = E.out(seg(t, a, a + 0.45));
    out.push(
      <div key="end" style={{ ...abs, left: 76, top: 1120, width: 930, opacity: k, translate: `0 ${(1 - k) * 24}px`, textShadow: SHADOW }}>
        <div style={{ fontSize: 46, fontWeight: 750 as any, color: C.signal, lineHeight: 1.15 }}>Fået en kontrolafgift?</div>
        <div style={{ marginTop: 6, fontSize: 52, fontWeight: 800, lineHeight: 1.15 }}>Se gratis, om du har en sag</div>
        <div style={{ marginTop: 6, fontSize: 92, fontWeight: 900, fontStretch: '108%', letterSpacing: '-.035em', lineHeight: 1 }}>afgiftsklage.dk</div>
        <div style={{ marginTop: 18, fontSize: 28, fontWeight: 600, color: 'rgba(255,255,255,.84)', lineHeight: 1.3 }}>Kilde: 253 afgørelser fra Ankenævnet for Bus, Tog og Metro,<br />aug. 2025-okt. 2026. Vi er ikke tilknyttet DSB, Movia eller Metroen.</div>
      </div>);
  }
  return <>{out}</>;
};

/* ---------------------------------------------------------------- grade */
const Grade: React.FC<{ t: number; grain: string }> = ({ t, grain }) => {
  const f = Math.round(t * FPS);
  const id = shotAt(t).id; const dark = isDark(id);
  return (
    <>
      <div style={{ ...abs, inset: 0, background: dark ? 'linear-gradient(to bottom, rgba(5,9,13,.86) 0%, rgba(5,9,13,.62) 20%, rgba(5,9,13,0) 36%)' : 'linear-gradient(to bottom, rgba(5,9,13,.78) 0%, rgba(5,9,13,.55) 21%, rgba(5,9,13,0) 38%)' }} />
      {/* the end card sits on the lower half: a deeper bottom scrim there */}
      <div style={{ ...abs, inset: 0, background: `linear-gradient(to top, rgba(5,9,13,${id === 'end' ? 0.8 : 0.55}) 0%, rgba(5,9,13,0) ${id === 'end' ? 52 : 24}%)`, opacity: id === 'end' ? lerp(0.69, 1, seg(t, CUE.endCard - 0.3, CUE.endCard + 0.3)) : 1 }} />
      <div style={{ ...abs, inset: 0, background: `radial-gradient(120% 80% at 50% 52%, rgba(0,0,0,0) 55%, rgba(0,0,0,${dark ? 0.42 : 0.28}) 100%)` }} />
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
      {clean ? null : <><Captions t={t} /><Amount t={t} /><Extras t={t} /></>}
    </AbsoluteFill>
  );
};
