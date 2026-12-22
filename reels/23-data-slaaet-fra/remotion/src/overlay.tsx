/* Everything flat on top of the 3D picture: captions (word by word, timed to the voice), chips with the facts that
   are not spoken (route and date, where the check was, the source), the route map, the end card, and the grade.
   Instagram safe zone: text stays between y 250 and 1520, and left of x 960 between y 1100 and 1700. */
import React from 'react';
import { AbsoluteFill, useCurrentFrame } from 'remotion';
import { C, CUE, E, FPS, LINES, S, WORDS, clamp, lerp, rnd, seg, shotAt } from './lib';
import { setOf } from './story';

const abs: React.CSSProperties = { position: 'absolute' };
const SHADOW = '0 2px 0 rgba(3,7,12,.7), 0 6px 26px rgba(3,7,12,.95), 0 0 70px rgba(3,7,12,.7)';
const pop = (t: number, a: number, d = 0.3) => (t < a ? 0 : E.back(seg(t, a, a + d)));

/* ---------------------------------------------------------------- captions */
const hue = (key: string, w: string) => {
  const bare = w.replace(/[.,?:"]/g, '').toLowerCase();
  if (/\d/.test(w) || w === 'kr.') return C.signal;
  if (key === 'hook2' && bare === 'checket') return '#7fe3ab';
  if (key === 'off' && (bare === 'data' || bare === 'gps' || bare === 'fra')) return C.signal;
  if (key === 'out' && (bare === 'ud' || bare === 'uden' || bare === 'besked')) return '#ff7a6b';
  if (key === 'lose' && bare === 'taber') return '#ff7a6b';
  if (key === 'terms' && (bare === 'gps' || bare === 'hele' || bare === 'turen')) return C.signal;
  if (key === 'tip' && (bare === 'tændt')) return '#7fe3ab';
  return '#fff';
};
const Word: React.FC<{ t: number; w: { key: string; w: string; s: number } }> = ({ t, w }) => {
  const k = seg(t, w.s - 0.04, w.s + 0.05);
  return <span style={{ display: 'inline-block', opacity: k, translate: `0 ${(1 - E.out(k)) * 14}px`, color: hue(w.key, w.w), marginRight: '0.24em', whiteSpace: 'nowrap' }}>{w.w}</span>;
};
const Captions: React.FC<{ t: number }> = ({ t }) => {
  const i = LINES.findIndex((l, n) => t >= l.start - 0.05 && t < (LINES[n + 1]?.start ?? 999) - 0.05);
  if (i < 0) return null;
  const line = LINES[i]; const next = LINES[i + 1];
  // 22 Dec review: the inspector line leaves before the camera pushes into the slip, so no caption sits on the slip's heading
  const to = Math.min((next?.start ?? 999) - 0.05, line.end + (line.key === 'check' ? 0.25 : 0.95));
  const o = clamp((to - t) / 0.1);
  const words = WORDS.filter((w) => w.key === line.key);
  if (line.key === 'hook1') {
    /* the hook (new line 1, Mads yes 22 Dec 2026): "Lavt batteri." is up on frame 0 (cover frame, muted start),
       "Du slår mobildata fra." comes word by word, then 750 kr. lands big on its word (CUE.stake) */
    const k = E.out5(seg(t, CUE.stake - 0.02, CUE.stake + 0.2));
    return (
      <div style={{ ...abs, left: 76, top: 318, width: 930, fontWeight: 800, fontStretch: '106%', lineHeight: 1.1, letterSpacing: '-.018em', textShadow: SHADOW, opacity: o }}>
        <div style={{ fontSize: 74 }}>{words.slice(0, 2).map((w, n) => <span key={n} style={{ display: 'inline-block', marginRight: '0.24em', whiteSpace: 'nowrap' }}>{w.w}</span>)}</div>
        <div style={{ marginTop: 10, fontSize: 74, whiteSpace: 'nowrap' }}>{words.slice(2, 6).map((w, n) => <Word key={n} t={t} w={w} />)}</div>
        <div style={{ marginTop: 6, fontSize: 196, fontWeight: 900, fontStretch: '110%', letterSpacing: '-.045em', lineHeight: 0.92, color: C.signal, opacity: k, scale: String(lerp(0.94, 1, k)), transformOrigin: '0% 60%', whiteSpace: 'nowrap' }}>750 kr.</div>
      </div>
    );
  }
  const big = line.key === 'hook2' || line.key === 'lose';
  return <div style={{ ...abs, left: 76, top: 322, width: 930, fontWeight: 800, fontStretch: '106%', lineHeight: 1.1, letterSpacing: '-.018em', textShadow: SHADOW, opacity: o, fontSize: big ? 88 : line.key === 'send' || line.key === 'klage' || line.key === 'terms' || line.key === 'tip' ? 66 : 74 }}>{words.map((w, n) => <Word key={n} t={t} w={w} />)}</div>;
};

/* ---------------------------------------------------------------- small pieces */
const Tag: React.FC<{ t: number }> = ({ t }) => (
  <div style={{ ...abs, left: 76, top: 252, opacity: 1 - seg(t, S.tip.start - 0.1, S.tip.start + 0.1) }}>
    <div style={{ display: 'inline-block', fontSize: 29, fontWeight: 750 as any, letterSpacing: '.14em', textTransform: 'uppercase', color: '#11161b', background: C.signal, padding: '8px 16px 7px', borderRadius: 6 }}>Ægte sag fra Ankenævnet</div>
  </div>
);
/* our own running number (Mads 7 Dec 2026): small, low contrast, from 3.0 s, never "Sag"/"nr." */
const StoryTag: React.FC<{ t: number }> = ({ t }) => (
  <div style={{ ...abs, right: 76, top: 262, opacity: 0.62 * seg(t, 3.0, 3.4) * (1 - seg(t, S.send.end - 2.6, S.send.end - 2.3)), fontSize: 26, fontWeight: 650 as any, letterSpacing: '.04em', color: 'rgba(255,255,255,.9)', textShadow: SHADOW, whiteSpace: 'nowrap' }}>Afgiftsklage · historie 23</div>
);
const Chip: React.FC<{ x: number; y: number; o?: number; s?: number; children: React.ReactNode; border?: string; size?: number }> = ({ x, y, o = 1, s = 1, children, border = 'rgba(255,255,255,.22)', size = 38 }) => (
  <div style={{ ...abs, left: x, top: y, opacity: o, scale: String(s), transformOrigin: '0% 50%', display: 'inline-flex', alignItems: 'center', gap: 14, padding: '11px 22px', borderRadius: 14, background: 'rgba(8,14,19,.88)', border: `2px solid ${border}`, fontSize: size, fontWeight: 700, color: '#fff', whiteSpace: 'nowrap', boxShadow: '0 12px 34px rgba(2,6,10,.6)', fontVariantNumeric: 'tabular-nums' }}>{children}</div>
);
const Dot: React.FC<{ c: string }> = ({ c }) => <span style={{ width: 16, height: 16, borderRadius: 99, background: c, display: 'inline-block', boxShadow: `0 0 18px ${c}` }} />;

/* the facts that are not spoken: the trip (decision: 22 Aug 2025, Havneholmen to Nordhavn), where the check was
   (after Østerport), and that he got no notice. The big "750 kr." in the hook is the stake on frame 0. */
const Chips: React.FC<{ t: number }> = ({ t }) => {
  const id = shotAt(t).id; const out: React.ReactNode[] = [];
  const fade = (end: number) => 1 - seg(t, end - 0.12, end);
  if (id === 'crew') { const a = pop(t, S.crew.start + 0.35); out.push(<Chip key="trip" x={76} y={1430} s={a} o={clamp(a * 2) * fade(S.crew.end)} size={32}><span>Havneholmen</span><span style={{ color: C.signal }}>→</span><span>Nordhavn</span><span style={{ color: C.muted }}>· fre. 22. aug. 2025</span></Chip>); }
  if (id === 'check') {
    // 22 Dec review: gone before the push into the slip; the old "Kontrolafgift 750 kr." chip (a 0.2 s flash over the slip's own 750 kr.) is dropped
    const a = pop(t, S.check.start + 0.2); out.push(<Chip key="ost" x={76} y={1350} s={a} o={clamp(a * 2) * fade(CUE.slip + 0.15)} size={32}><span style={{ color: C.muted }}>Kontrol efter</span><span>Østerport St.</span></Chip>);
  }
  // 22 Dec: the voice now says "Ankenævnet for Bus, Tog og Metro", so the old "Klagenævnet = ..." chip is gone
  if (id === 'lose') { const a = pop(t, CUE.stamp + 0.2); out.push(<Chip key="src" x={76} y={1430} s={a} o={clamp(a * 2)} size={28}><span style={{ color: C.muted }}>Ankenævnet for Bus, Tog og Metro · sag 25-0350</span></Chip>); }
  return <>{out}</>;
};

/* ---------------------------------------------------------------- the route map (line 8: the app cannot follow the trip)
   A schematic of the trip: Havneholmen to Nordhavn with the stations in between as plain dots (only the three the
   decision names are labelled). The train dot runs on; the line the app draws stops where the data went off. */
const STOPS = 8;   // Havneholmen, København H, Rådhuspladsen, Gammel Strand, Kongens Nytorv, Marmorkirken, Østerport, Nordhavn
const RouteMap: React.FC<{ t: number }> = ({ t }) => {
  const id = shotAt(t).id; if (id !== 'lost') return null;
  const a = pop(t, S.lost.start + 0.1, 0.35);
  const x0 = 120, x1 = 840, y = 120; const step = (x1 - x0) / (STOPS - 1);
  const train = E.inOut(seg(t, CUE.go, S.lost.end + 0.4)) * 0.62;   // 0..1 along the route
  const app = Math.min(train, 0.07 + 0.0 * t);                     // the app's line: only the first stretch, then it stops
  const stopped = t >= CUE.trackStop;
  const tx = lerp(x0, x1, train), ax = lerp(x0, x1, stopped ? 0.07 : app);
  return (
    <div style={{ ...abs, left: 60, top: 600, width: 960, height: 300, opacity: clamp(a * 2), scale: String(0.9 + 0.1 * a), transformOrigin: '50% 50%', background: 'rgba(7,12,18,.9)', border: '2px solid rgba(255,255,255,.16)', borderRadius: 28, boxShadow: '0 18px 50px rgba(2,6,10,.5)' }}>
      <svg width={960} height={300} style={{ overflow: 'visible' }}>
        <line x1={x0} y1={y} x2={x1} y2={y} stroke="rgba(255,255,255,.22)" strokeWidth={10} strokeLinecap="round" />
        {Array.from({ length: STOPS }, (_, i) => <circle key={i} cx={x0 + i * step} cy={y} r={i === 0 || i >= STOPS - 2 ? 13 : 8} fill="#0b1217" stroke="rgba(255,255,255,.55)" strokeWidth={4} />)}
        <line x1={x0} y1={y} x2={ax} y2={y} stroke="#8fd3e8" strokeWidth={10} strokeLinecap="round" />
        {stopped ? <g transform={`translate(${ax + 34}, ${y - 44})`} opacity={clamp((t - CUE.trackStop) * 5)}><circle r={24} fill="rgba(234,75,60,.18)" stroke={C.lose} strokeWidth={4} /><line x1={-11} y1={-11} x2={11} y2={11} stroke={C.lose} strokeWidth={5} strokeLinecap="round" /><line x1={11} y1={-11} x2={-11} y2={11} stroke={C.lose} strokeWidth={5} strokeLinecap="round" /></g> : null}
        <circle cx={tx} cy={y} r={18} fill={C.signal} style={{ filter: `drop-shadow(0 0 12px ${C.signal})` }} />
        <text x={x0} y={y + 64} fill="#fff" fontSize={30} fontWeight={700} textAnchor="middle">Havneholmen</text>
        <text x={x0 + step * 6} y={y + 64} fill="rgba(255,255,255,.75)" fontSize={28} fontWeight={700} textAnchor="middle">Østerport</text>
        <text x={x1} y={y + 110} fill="rgba(255,255,255,.75)" fontSize={28} fontWeight={700} textAnchor="middle">Nordhavn</text>
        <g transform={`translate(${x0 - 6}, 236)`}><rect width={18} height={6} rx={3} fill="#8fd3e8" /><text x={30} y={9} fill="#cfe9f1" fontSize={25} fontWeight={650}>appens rute</text></g>
        <g transform={`translate(${x0 + 250}, 236)`}><circle cx={9} cy={3} r={9} fill={C.signal} /><text x={30} y={9} fill="#cfe9f1" fontSize={25} fontWeight={650}>metroen</text></g>
      </svg>
    </div>
  );
};

const EndCard: React.FC<{ t: number }> = ({ t }) => {
  if (shotAt(t).id !== 'send') return null;
  const k = E.out(seg(t, CUE.endCard, CUE.endCard + 0.4));
  return (
    <div style={{ ...abs, left: 60, top: 1300, width: 880, opacity: k, translate: `0 ${(1 - k) * 24}px`, background: 'rgba(7,12,18,.9)', border: '2px solid rgba(255,255,255,.16)', borderRadius: 28, padding: '30px 36px 32px', boxShadow: '0 18px 50px rgba(2,6,10,.5)' }}>
      <div style={{ fontSize: 42, fontWeight: 750 as any, color: C.signal, lineHeight: 1.2, marginBottom: 6 }}>Læs mere på</div>
      <div style={{ fontSize: 98, fontWeight: 900, fontStretch: '108%', letterSpacing: '-.035em', lineHeight: 1 }}>afgiftsklage.dk</div>
      <div style={{ marginTop: 12, fontSize: 32, fontWeight: 650 as any, color: 'rgba(255,255,255,.9)', lineHeight: 1.25 }}>Flere rigtige sager om kontrolafgifter · @afgiftsklage</div>
      <div style={{ marginTop: 18, fontSize: 28, fontWeight: 600, color: 'rgba(255,255,255,.8)', lineHeight: 1.32 }}>Kilde: Ankenævnet for Bus, Tog og Metro,<br />afgørelse 25-0350 (17. dec. 2025).</div>
    </div>
  );
};

/* the rewind: 0.25 s of streaks and a glyph, so the cut back in time is read without a spoken "spol tilbage" */
const Rewind: React.FC<{ t: number }> = ({ t }) => {
  const a = CUE.rewind, b = S.crew.start + 0.22;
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
  const id = shotAt(t).id; const set = setOf(id); const dark = set === 'void' || set === 'desk' || id === 'out';
  /* the moment: the picture closes in around the phone */
  const focus = id === 'out' ? E.inOut(seg(t, S.out.start + 0.1, CUE.flip)) : 0;
  return (
    <>
      <div style={{ ...abs, inset: 0, background: dark ? 'linear-gradient(to bottom, rgba(5,9,13,.86) 0%, rgba(5,9,13,.62) 20%, rgba(5,9,13,0) 36%)' : 'linear-gradient(to bottom, rgba(5,10,14,.82) 0%, rgba(5,10,14,.55) 20%, rgba(5,10,14,.15) 34%, rgba(5,10,14,0) 44%)' }} />
      <div style={{ ...abs, inset: 0, background: 'linear-gradient(to top, rgba(5,9,13,.55) 0%, rgba(5,9,13,0) 24%)' }} />
      <div style={{ ...abs, inset: 0, background: `radial-gradient(120% 80% at 50% 52%, rgba(0,0,0,0) 55%, rgba(0,0,0,${dark ? 0.42 : 0.24}) 100%)` }} />
      {focus > 0 ? <div style={{ ...abs, inset: 0, background: `radial-gradient(80% 50% at 50% 60%, rgba(3,6,10,0) 40%, rgba(3,6,10,${0.6 * focus}) 100%)` }} /> : null}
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
      {clean ? null : <><Rewind t={t} /><Tag t={t} /><StoryTag t={t} /><Captions t={t} /><Chips t={t} /><RouteMap t={t} /><EndCard t={t} /></>}
    </AbsoluteFill>
  );
};
