/* Everything flat on top of the 3D picture, laid out for 16:9: subtitles at the bottom (word by word, timed to the
   voice), the chapter label top left, the rule reference top right, chips with facts, and the grade.
   YouTube draws its own controls and progress bar over the bottom 110 px while paused: subtitles stay above y = 950. */
import React from 'react';
import { AbsoluteFill, useCurrentFrame } from 'remotion';
import { C, E, FPS, LINES, WORDS, clamp, rnd, seg } from './lib';

const abs: React.CSSProperties = { position: 'absolute' };
const SHADOW = '0 2px 0 rgba(3,7,12,.7), 0 6px 26px rgba(3,7,12,.95), 0 0 70px rgba(3,7,12,.7)';
const FACE = 'rgba(7,12,18,.9)';

const hue = (w: string) => (/\d/.test(w) || w === 'kr.' || w === 'kroner' ? C.signal : /^før[.,]?$/i.test(w) ? C.signal : '#fff');
const Captions: React.FC<{ t: number }> = ({ t }) => {
  const i = LINES.findIndex((l, n) => t >= l.start - 0.05 && t < (LINES[n + 1]?.start ?? 999) - 0.05);
  if (i < 0) return null;
  const line = LINES[i]; const to = Math.min((LINES[i + 1]?.start ?? 999) - 0.05, line.end + 0.9);
  const o = clamp((to - t) / 0.1);
  const words = WORDS.filter((w) => w.key === line.key);
  return (
    <div style={{ ...abs, left: 210, right: 210, bottom: 118, textAlign: 'center', fontSize: 62, fontWeight: 800, fontStretch: '106%', lineHeight: 1.14, letterSpacing: '-.016em', textShadow: SHADOW, opacity: o }}>
      {words.map((w, n) => { const k = seg(t, w.s - 0.04, w.s + 0.05); return <span key={n} style={{ display: 'inline-block', opacity: 0.32 + 0.68 * k, translate: `0 ${(1 - E.out(k)) * 6}px`, color: k > 0.5 ? hue(w.w) : '#fff', marginRight: '0.24em' }}>{w.w}</span>; })}
    </div>
  );
};
const Chapter: React.FC<{ n: number; title: string; rule?: string }> = ({ n, title, rule }) => (
  <>
    <div style={{ ...abs, left: 64, top: 52, display: 'flex', alignItems: 'center', gap: 16 }}>
      <div style={{ fontSize: 30, fontWeight: 900, color: '#11161b', background: C.signal, borderRadius: 8, padding: '7px 15px 6px', fontVariantNumeric: 'tabular-nums' }}>{n}</div>
      <div style={{ fontSize: 32, fontWeight: 750 as any, letterSpacing: '.1em', textTransform: 'uppercase', textShadow: SHADOW }}>{title}</div>
    </div>
    {rule ? <div style={{ ...abs, right: 64, top: 48, padding: '10px 22px 9px', borderRadius: 12, background: FACE, border: '2px solid rgba(255,255,255,.2)', fontSize: 30, fontWeight: 700, whiteSpace: 'nowrap' }}><span style={{ color: C.muted }}>Rejsereglerne </span><span style={{ color: C.signal }}>pkt. {rule}</span></div> : null}
  </>
);
const Grade: React.FC<{ t: number; grain: string; dark?: boolean }> = ({ t, grain, dark }) => {
  const f = Math.round(t * FPS);
  return (
    <>
      <div style={{ ...abs, inset: 0, background: dark ? 'linear-gradient(to top, rgba(5,9,13,.8) 0%, rgba(5,9,13,.45) 18%, rgba(5,9,13,0) 36%)' : 'linear-gradient(to top, rgba(6,14,26,.82) 0%, rgba(6,14,26,.5) 17%, rgba(6,14,26,0) 36%)' }} />
      <div style={{ ...abs, inset: 0, background: dark ? 'linear-gradient(to bottom, rgba(5,9,13,.6) 0%, rgba(5,9,13,0) 16%)' : 'linear-gradient(to bottom, rgba(10,38,84,.5) 0%, rgba(10,38,84,0) 17%)' }} />
      <div style={{ ...abs, inset: 0, background: `radial-gradient(110% 110% at 50% 50%, rgba(0,0,0,0) 58%, rgba(0,0,0,${dark ? 0.4 : 0.22}) 100%)` }} />
      <div style={{ ...abs, inset: -64, backgroundImage: `url(${grain})`, backgroundSize: '256px 256px', backgroundPosition: `${Math.floor(rnd(f) * 256)}px ${Math.floor(rnd(f + 99) * 256)}px`, opacity: 0.045, mixBlendMode: 'overlay' }} />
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
      {clean ? null : <><Chapter n={1} title="Reglen" rule="2.4.3" /><Captions t={t} /></>}
    </AbsoluteFill>
  );
};
