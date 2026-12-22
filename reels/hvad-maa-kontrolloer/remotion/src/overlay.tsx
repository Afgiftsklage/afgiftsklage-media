/* Everything flat on top of the Blender plate: the hook line (whole from frame one), captions (word by word, timed
   to the voice), the source tags of the rules, the end card and the grade (scrims, vignette, grain).
   The terminal's screens, the reader, the ID card, the ticket, the letter and the complaint form are in the 3D picture
   itself, so nothing here repeats them.
   Instagram safe zone: text stays between y 250 and 1520, and left of x 960 between y 1100 and 1700.
   Faces and the terminal: captions sit at the top (y 290), except in the opening, where his head is in the top third
   and the terminal in the bottom third (they sit on his chest, y 1000), and at the reader (under his hand, y 1250). */
import React from 'react';
import { AbsoluteFill, useCurrentFrame } from 'remotion';
import { C, CUE, E, FPS, LINES, S, WORDS, clamp, lerp, rnd, seg, shotAt } from './lib';

/* caption top per shot */
const CAP_Y: Record<string, number> = { hook: 1000, reader: 1250 };
const CAP_TOP = 290;

const abs: React.CSSProperties = { position: 'absolute' };
const SHADOW = '0 2px 0 rgba(3,7,12,.7), 0 6px 26px rgba(3,7,12,.95), 0 0 70px rgba(3,7,12,.7)';
const pop = (t: number, a: number, d = 0.3) => (t < a ? 0 : E.back(seg(t, a, a + d)));

/* ---------------------------------------------------------------- captions */
/* one coloured keyword per caption line at most: the word that carries the stake */
const KEY: Record<number, string[]> = {
  1: ['hvem'], 2: ['politiet'], 4: ['penge'], 5: ['ID'], 6: ['CPR-registret'], 7: ['fotografere'], 8: ['politiet'],
  9: ['rejsereglerne'], 10: ['1.000', 'kr'], 11: ['Midttrafik'], 12: ['bagefter'], 13: ['onklen'],
};
const hue = (line: number, w: string) => ((KEY[line] ?? []).includes(w.replace(/[.,?]/g, '')) ? C.signal : '#fff');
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
  const line = LINES[i]; const next = LINES[i + 1];
  // a caption is gone by the cut of the shot its line ends in: it never fades over the next picture at another height
  const to = Math.min((next?.start ?? 999) - 0.05, line.end + 0.95, shotAt(line.end).end, CUE.endCard + 0.1);
  const o = clamp((to - t) / 0.1);
  const words = WORDS.filter((w) => w.line === line.n);
  const id = shotAt(t).id;
  const top = CAP_Y[id] ?? CAP_TOP;
  const low = top >= 1100;                                 // under y 1100 the right edge belongs to Instagram's buttons
  const base: React.CSSProperties = { ...abs, left: 76, top, width: low ? 870 : 930, fontWeight: 800, fontStretch: '106%', lineHeight: 1.1, letterSpacing: '-.018em', textShadow: SHADOW, opacity: o };
  // the hook: the whole first line is up from frame one (most people start muted)
  if (line.n === 1) return <div style={{ ...base, fontSize: 78 }}>{words.map((w, n) => <span key={n} style={{ display: 'inline-block', marginRight: '0.24em', whiteSpace: 'nowrap', color: hue(1, w.w) }}>{w.w}</span>)}</div>;
  // "Må han det?": the question of the Reel, big, on its own
  if (line.n === 3) { const k = pop(t, line.start - 0.04, 0.3); return <div style={{ ...base, fontSize: 124, fontWeight: 900, letterSpacing: '-.03em', color: C.signal, opacity: o * clamp(k * 2), scale: String(lerp(0.92, 1, clamp(k))), transformOrigin: '0% 50%' }}>{line.shown}</div>; }
  const pages = paginate(words, low ? 40 : 44);            // at most 2 lines on screen: a long line is shown in pages, each as it is spoken
  let pi = 0; pages.forEach((pg, k) => { if (t >= pg[0].s - 0.05) pi = k; });
  return <div style={{ ...base, fontSize: 74 }}>{pages[pi].map((w, n) => <Word key={pi + '-' + n} t={t} w={w} />)}</div>;
};

/* ---------------------------------------------------------------- chips and the end card */
const Chip: React.FC<{ x: number; y: number; o?: number; s?: number; children: React.ReactNode; border?: string; size?: number }> = ({ x, y, o = 1, s = 1, children, border = 'rgba(255,255,255,.22)', size = 38 }) => (
  <div style={{ ...abs, left: x, top: y, opacity: o, scale: String(s), transformOrigin: '0% 50%', display: 'inline-flex', alignItems: 'center', gap: 14, padding: '11px 22px', borderRadius: 14, background: 'rgba(8,14,19,.86)', border: `2px solid ${border}`, fontSize: size, fontWeight: 700, color: '#fff', whiteSpace: 'nowrap', boxShadow: '0 12px 34px rgba(2,6,10,.6)', fontVariantNumeric: 'tabular-nums' }}>{children}</div>
);

const L = (n: number) => LINES[n - 1];
const Extras: React.FC<{ t: number }> = ({ t }) => {
  const id = shotAt(t).id;
  const out: React.ReactNode[] = [];
  if (id === 'rules') {
    // where each rule stands, under the things, while it is spoken (checked 22 Dec 2026: LBK 537 of 19/05/2025 par. 29
    // stk. 2; Faelles landsdaekkende rejseregler pkt. 2.7.4, the same words in the 22 Oct 2026 and 1 Jan 2027 versions)
    const tag = (key: string, a: number, b: number, txt: React.ReactNode) => {
      const s = pop(t, a, 0.3); if (s <= 0 || t >= b) return;
      out.push(<Chip key={key} x={76} y={1440} s={s} o={clamp(s * 2) * (1 - seg(t, b - 0.15, b))} size={34} border="rgba(246,196,25,.6)">{txt}</Chip>);
    };
    tag('law', L(5).start + 0.5, L(6).start - 0.05, <span>Lov om trafikselskaber § 29</span>);
    tag('rule', L(6).start + 0.5, L(8).start - 0.05, <span>Rejsereglerne pkt. 2.7.4</span>);
    tag('pol', L(8).start + 0.2, L(9).start - 0.05, <span>Politiet, hvis han skønner det nødvendigt</span>);
    tag('all', L(9).start + 0.4, S.rules.end, <span>Fælles landsdækkende rejseregler pkt. 2.7.4</span>);
  }
  if (id === 'uncle') {
    // the end card sits above his head (hair top y 570-700 during the pull-back): never over the face, never over the terminal
    const a = CUE.endCard; const k = E.out(seg(t, a, a + 0.45));
    if (k > 0) out.push(
      <div key="end" style={{ ...abs, left: 60, top: 236, width: 960, padding: '26px 30px 28px', borderRadius: 26, background: 'rgba(8,14,19,.84)', boxShadow: '0 18px 50px rgba(2,6,10,.6)', opacity: k, translate: `0 ${(1 - k) * 24}px` }}>
        <div style={{ fontSize: 52, fontWeight: 800, lineHeight: 1.15 }}>Tjek din sag <span style={{ color: C.win }}>gratis</span> på</div>
        <div style={{ marginTop: 4, fontSize: 104, fontWeight: 900, fontStretch: '108%', letterSpacing: '-.035em', lineHeight: 1, color: C.signal }}>afgiftsklage.dk</div>
        <div style={{ marginTop: 18, fontSize: 27, fontWeight: 600, color: 'rgba(255,255,255,.84)', lineHeight: 1.3 }}>Kilde: Ankenævnet for Bus, Tog og Metro, sag 25-0340,<br />og rejsereglerne pkt. 2.7.4. Vi er ikke tilknyttet Midttrafik.</div>
      </div>);
  }
  return <>{out}</>;
};

/* ---------------------------------------------------------------- grade */
const Grade: React.FC<{ t: number; grain: string }> = ({ t, grain }) => {
  const f = Math.round(t * FPS);
  const id = shotAt(t).id; const top = (CAP_Y[id] ?? CAP_TOP) < 600;
  return (
    <>
      {/* a top scrim where the captions sit at the top; a soft bottom one always */}
      <div style={{ ...abs, inset: 0, background: 'linear-gradient(to bottom, rgba(5,9,13,.78) 0%, rgba(5,9,13,.55) 21%, rgba(5,9,13,0) 38%)', opacity: top ? 1 : 0.35 }} />
      <div style={{ ...abs, inset: 0, background: 'linear-gradient(to top, rgba(5,9,13,.5) 0%, rgba(5,9,13,0) 24%)' }} />
      <div style={{ ...abs, inset: 0, background: 'radial-gradient(120% 80% at 50% 52%, rgba(0,0,0,0) 55%, rgba(0,0,0,.28) 100%)' }} />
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
      {clean ? null : <><Captions t={t} /><Extras t={t} /></>}
    </AbsoluteFill>
  );
};
