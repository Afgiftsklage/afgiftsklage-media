/* Everything flat on top of the 3D picture: captions (word by word, timed to the voice), the tag, the machine's log,
   the totals, the source line, the rewind, and the grade (scrims, vignette, grain).
   Instagram safe zone: text stays between y 250 and 1520, and left of x 960 between y 1100 and 1700. */
import React from 'react';
import { AbsoluteFill, useCurrentFrame } from 'remotion';
import { C, CUE, E, FPS, LINES, S, WORDS, clamp, lerp, rnd, seg, shotAt } from './lib';
import { project } from './story';

const abs: React.CSSProperties = { position: 'absolute' };
const SHADOW = '0 2px 0 rgba(3,7,12,.7), 0 6px 26px rgba(3,7,12,.95), 0 0 70px rgba(3,7,12,.7)';
const fade = (t: number, a: number, b: number, d = 0.12) => clamp(Math.min((t - a) / d, (b - t) / d));
const pop = (t: number, a: number, d = 0.3) => (t < a ? 0 : E.back(seg(t, a, a + d)));

/* ---------------------------------------------------------------- captions */
const hue = (line: number, w: string) => {
  const bare = w.replace(/[.,]/g, '');
  if (line === 2 && bare === 'betalt') return C.win;
  if (line === 13 && bare === 'stå') return '#ff7a6b';
  if (line === 9 && bare === 'én') return C.signal;
  if (/\d/.test(w) || w === 'kr.') return C.signal;
  return '#fff';
};
const Word: React.FC<{ t: number; w: { line: number; w: string; s: number }; size?: number }> = ({ t, w, size }) => {
  const k = seg(t, w.s - 0.04, w.s + 0.05);
  return <span style={{ display: 'inline-block', opacity: k, translate: `0 ${(1 - E.out(k)) * 14}px`, color: hue(w.line, w.w), fontSize: size, marginRight: '0.24em', whiteSpace: 'nowrap' }}>{w.w}</span>;
};
const Captions: React.FC<{ t: number }> = ({ t }) => {
  const i = LINES.findIndex((l, n) => t >= l.start - 0.05 && t < (LINES[n + 1]?.start ?? 999) - 0.05);
  if (i < 0) return null;
  const line = LINES[i]; const next = LINES[i + 1];
  const to = Math.min((next?.start ?? 999) - 0.05, line.end + 0.95);
  const o = clamp((to - t) / 0.1);
  const words = WORDS.filter((w) => w.line === line.n);
  const base: React.CSSProperties = { ...abs, left: 76, top: 322, width: 930, fontWeight: 800, fontStretch: '106%', lineHeight: 1.1, letterSpacing: '-.018em', textShadow: SHADOW, opacity: o };
  if (line.n === 1) {   // the hook: the amount is the picture
    const k = E.out5(seg(t, 0, 0.22));
    return (
      <div style={{ ...base, top: 318 }}>
        <div style={{ fontSize: 190, fontWeight: 900, fontStretch: '110%', letterSpacing: '-.045em', lineHeight: 0.92, color: C.signal, scale: String(lerp(0.93, 1, k)), transformOrigin: '0% 60%', whiteSpace: 'nowrap', fontVariantNumeric: 'tabular-nums' }}>3.000 kr.</div>
        <div style={{ marginTop: 14, fontSize: 86 }}>{words.slice(2).map((w, n) => <Word key={n} t={t} w={w} />)}</div>
      </div>
    );
  }
  const big = line.n === 2 || line.n === 15;
  return <div style={{ ...base, fontSize: big ? 84 : 74 }}>{words.map((w, n) => <Word key={n} t={t} w={w} />)}</div>;
};

/* ---------------------------------------------------------------- small pieces */
const Tag: React.FC<{ t: number }> = ({ t }) => (
  <div style={{ ...abs, left: 76, top: 252, opacity: 1 - seg(t, S.send.start - 0.1, S.send.start + 0.1) }}>
    <div style={{ display: 'inline-block', fontSize: 29, fontWeight: 750 as any, letterSpacing: '.14em', textTransform: 'uppercase', color: '#11161b', background: C.signal, padding: '8px 16px 7px', borderRadius: 6 }}>Ægte sag fra Ankenævnet</div>
  </div>
);
const Chip: React.FC<{ x: number; y: number; o?: number; s?: number; children: React.ReactNode; border?: string; size?: number }> = ({ x, y, o = 1, s = 1, children, border = 'rgba(255,255,255,.22)', size = 38 }) => (
  <div style={{ ...abs, left: x, top: y, opacity: o, scale: String(s), transformOrigin: '0% 50%', display: 'inline-flex', alignItems: 'center', gap: 14, padding: '11px 22px', borderRadius: 14, background: 'rgba(8,14,19,.86)', border: `2px solid ${border}`, fontSize: size, fontWeight: 700, color: '#fff', whiteSpace: 'nowrap', boxShadow: '0 12px 34px rgba(2,6,10,.6)', fontVariantNumeric: 'tabular-nums' }}>{children}</div>
);
const Dot: React.FC<{ c: string }> = ({ c }) => <span style={{ width: 16, height: 16, borderRadius: 99, background: c, display: 'inline-block', boxShadow: `0 0 18px ${c}` }} />;

/* the machine's own log: the five print times from the decision (18:22:40 to 18:22:54) */
const LOG = ['18:22:40', '18:22:43', '18:22:47', '18:22:50', '18:22:54'];
const DROPS = [CUE.drop1, CUE.drop2, CUE.drop3, CUE.drop4, CUE.drop5];
const Log: React.FC<{ t: number }> = ({ t }) => {
  const sh = shotAt(t).id;
  if (sh === 'take') {
    const [x, y] = project([0.0, 0.76, 0.6], t);
    const s = pop(t, CUE.drop1, 0.25);
    return s > 0 ? <Chip x={clamp(x - 250, 60, 600)} y={y + 70} s={s} o={clamp(s * 2)} border={C.amber}><Dot c={C.amber} /><span>Billet 1 af 5</span><span style={{ color: C.amber }}>kl. {LOG[0]}</span></Chip> : null;
  }
  if (sh !== 'tray' && sh !== 'moment') return null;
  if (sh === 'moment') {
    const s = pop(t, CUE.drop2, 0.25);
    return s > 0 ? <Chip x={76} y={1436} s={s} o={clamp(s * 2)} border={C.amber}><Dot c={C.amber} /><span>Billet 2 af 5</span><span style={{ color: C.amber }}>kl. {LOG[1]}</span></Chip> : null;
  }
  return (
    <div style={{ ...abs, left: 76, top: 1176, width: 850, padding: '18px 26px 20px', borderRadius: 18, background: 'rgba(8,14,19,.9)', border: '2px solid rgba(255,171,46,.55)', boxShadow: '0 16px 40px rgba(2,6,10,.6)', opacity: fade(t, S.tray.start, S.tray.end + 1, 0.12) }}>
      <div style={{ fontSize: 26, fontWeight: 750 as any, letterSpacing: '.14em', color: C.amber }}>AUTOMATENS LOG</div>
      {LOG.map((time, i) => {
        const on = t >= DROPS[i]; const s = i < 2 ? 1 : pop(t, DROPS[i], 0.22);
        const taken = i === 0;
        return (
          <div key={i} style={{ display: 'flex', alignItems: 'baseline', gap: 20, marginTop: 7, fontSize: 41, fontWeight: 800, fontVariantNumeric: 'tabular-nums', whiteSpace: 'nowrap', opacity: on ? 1 : 0.16, scale: String(on ? lerp(1.1, 1, clamp(s)) : 1), transformOrigin: '0% 60%', color: '#fff' }}>
            <span style={{ color: on ? C.amber : '#fff' }}>{time}</span>
            <span>Billet {i + 1}</span>
            <span style={{ fontSize: 33, fontWeight: 650 as any, color: taken ? C.win : '#ff8a7c', marginLeft: 'auto', opacity: on ? 1 : 0 }}>{taken ? 'taget med' : 'ikke taget med'}</span>
          </div>
        );
      })}
    </div>
  );
};

const Extras: React.FC<{ t: number }> = ({ t }) => {
  const sh = shotAt(t); const id = sh.id;
  const out: React.ReactNode[] = [];
  if (id === 'station' || id === 'screen') {
    const s = pop(t, S.station.start + 0.35, 0.3);
    if (s > 0) out.push(<Chip key="where" x={76} y={1420} s={s} o={clamp(s * 2) * (1 - seg(t, S.screen.end - 0.15, S.screen.end))}><Dot c={C.cool} /><span>Metroen</span><span style={{ color: C.muted }}>lørdag kl. 18.22</span></Chip>);
  }
  if (id === 'kontrol') {
    const s = pop(t, S.kontrol.start + 0.2, 0.3);
    if (s > 0) out.push(<Chip key="chr" x={76} y={1420} s={s} o={clamp(s * 2)}><Dot c={C.lose} /><span>Billetkontrol</span><span style={{ color: C.muted }}>efter Christianshavn St.</span></Chip>);
  }
  if (id === 'fines') {
    const a = pop(t, CUE.fine4 + 0.1, 0.28), b = pop(t, CUE.total, 0.3);
    out.push(
      <div key="total" style={{ ...abs, left: 76, top: 1352, display: 'inline-flex', alignItems: 'baseline', gap: 22, padding: '10px 28px 14px', borderRadius: 18, background: 'rgba(8,14,19,.9)', border: '2px solid rgba(234,75,60,.7)', boxShadow: '0 16px 40px rgba(2,6,10,.6)', whiteSpace: 'nowrap', fontVariantNumeric: 'tabular-nums', opacity: clamp(a * 2), scale: String(a), transformOrigin: '0% 60%' }}>
        <span style={{ fontSize: 64, fontWeight: 800, color: '#fff' }}>4 × 750 kr.</span>
        <span style={{ fontSize: 98, fontWeight: 900, fontStretch: '110%', letterSpacing: '-.035em', color: '#ff7a6b', opacity: clamp(b * 2), scale: String(lerp(1.25, 1, clamp(b))), transformOrigin: '0% 70%', display: 'inline-block' }}>= 3.000 kr.</span>
      </div>);
  }
  if (id === 'verdict') {
    const s = pop(t, S.verdict.start + 0.5, 0.3);
    if (s > 0) out.push(<Chip key="src" x={76} y={1428} s={s} o={clamp(s * 2)} size={34}><span style={{ color: C.muted }}>Ankenævnet for Bus, Tog og Metro</span><span>sag 25-0459</span></Chip>);
  }
  if (id === 'send') {
    const a = S.send.start + 1.9; const k = E.out(seg(t, a, a + 0.4));   // after the group has started walking, so the end card is not on top of the tickets
    out.push(
      <div key="end" style={{ ...abs, left: 76, top: 1262, opacity: k, translate: `0 ${(1 - k) * 24}px`, textShadow: SHADOW }}>
        <div style={{ fontSize: 42, fontWeight: 750 as any, color: C.signal, lineHeight: 1.2, marginBottom: 6 }}>Læs mere på</div>
        <div style={{ fontSize: 88, fontWeight: 900, fontStretch: '108%', letterSpacing: '-.035em', lineHeight: 1 }}>afgiftsklage.dk</div>
        <div style={{ marginTop: 14, fontSize: 30, fontWeight: 600, color: 'rgba(255,255,255,.82)', lineHeight: 1.3 }}>Kilde: Ankenævnet for Bus, Tog og Metro,<br />afgørelse 25-0459. Metro, 4 × 750 kr.</div>
      </div>);
  }
  return <>{out}</>;
};

/* the rewind: 0.25 s of streaks and a glyph, so the cut back in time is read without a spoken "spol tilbage" */
const Rewind: React.FC<{ t: number }> = ({ t }) => {
  const a = CUE.rewind, b = S.station.start + 0.22;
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
  const car = ['kontrol', 'ticket', 'fines', 'holder'].includes(shotAt(t).id);
  return (
    <>
      {/* the caption scrim; heavier in the metro car, where bright heads sit behind the captions */}
      <div style={{ ...abs, inset: 0, background: car ? 'linear-gradient(to bottom, rgba(5,9,13,.92) 0%, rgba(5,9,13,.8) 22%, rgba(5,9,13,0) 42%)' : 'linear-gradient(to bottom, rgba(5,9,13,.86) 0%, rgba(5,9,13,.62) 20%, rgba(5,9,13,0) 36%)' }} />
      <div style={{ ...abs, inset: 0, background: 'linear-gradient(to top, rgba(5,9,13,.6) 0%, rgba(5,9,13,0) 22%)' }} />
      <div style={{ ...abs, inset: 0, background: 'radial-gradient(120% 80% at 50% 52%, rgba(0,0,0,0) 55%, rgba(0,0,0,.42) 100%)' }} />
      <div style={{ ...abs, inset: -64, backgroundImage: `url(${grain})`, backgroundSize: '256px 256px', backgroundPosition: `${Math.floor(rnd(f) * 256)}px ${Math.floor(rnd(f + 99) * 256)}px`, opacity: 0.055, mixBlendMode: 'overlay' }} />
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
      {clean ? null : <><Rewind t={t} /><Tag t={t} /><Captions t={t} /><Log t={t} /><Extras t={t} /></>}
    </AbsoluteFill>
  );
};
