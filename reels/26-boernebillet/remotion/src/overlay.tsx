/* Everything flat on top of the 3D picture: captions (word by word, timed to the voice), chips with the facts that
   are not spoken (prices, clock times, the deadline, the board's name, the result), the 25 day tiles, the end card,
   and the grade. Instagram safe zone: text stays between y 250 and 1520, and left of x 960 between y 1100 and 1700. */
import React from 'react';
import { AbsoluteFill, useCurrentFrame } from 'remotion';
import { C, CASE, CUE, E, FPS, LINES, S, WORDS, clamp, lerp, rnd, seg, shotAt } from './lib';

const abs: React.CSSProperties = { position: 'absolute' };
const SHADOW = '0 2px 0 rgba(3,7,12,.7), 0 6px 26px rgba(3,7,12,.95), 0 0 70px rgba(3,7,12,.7)';
const pop = (t: number, a: number, d = 0.3) => (t < a ? 0 : E.back(seg(t, a, a + d)));

/* ---------------------------------------------------------------- captions */
const hue = (key: string, w: string) => {
  const bare = w.replace(/[.,?:]/g, '').toLowerCase();
  if (key === 'hook3' && bare === 'chaufføren') return C.signal;
  if (key === 'ticket' && bare === 'børnebillet') return '#ff7a6b';
  if (key === 'adult' && bare === 'voksenbillet') return C.signal;
  if (key === 'gone' && bare === 'sent') return '#ff7a6b';
  if (key === 'lose' && bare === 'taber') return '#ff7a6b';
  if (key === 'tip' && bare === 'læs') return C.signal;
  if (/\d/.test(w) || w === 'kr.') return C.signal;
  return '#fff';
};
const Word: React.FC<{ t: number; w: { key: string; w: string; s: number }; size?: number }> = ({ t, w, size }) => {
  const k = w.key === 'hook1' ? 1 : seg(t, w.s - 0.04, w.s + 0.05);   // the whole hook line is up on frame 0: the cover frame, and most people start muted
  return <span style={{ display: 'inline-block', opacity: k, translate: `0 ${(1 - E.out(k)) * 14}px`, color: hue(w.key, w.w), fontSize: size, marginRight: '0.24em', whiteSpace: 'nowrap' }}>{w.w}</span>;
};
const Captions: React.FC<{ t: number }> = ({ t }) => {
  const i = LINES.findIndex((l, n) => t >= l.start - 0.05 && t < (LINES[n + 1]?.start ?? 999) - 0.05);
  if (i < 0) return null;
  const line = LINES[i]; const next = LINES[i + 1];
  const to = Math.min((next?.start ?? 999) - 0.05, line.end + 0.95);
  const o = clamp((to - t) / 0.1);
  const words = WORDS.filter((w) => w.key === line.key);
  const big = line.key === 'hook1' || line.key === 'hook2' || line.key === 'hook3';
  /* the font size keeps every line within two rows */
  return <div style={{ ...abs, left: 76, top: 322, width: 930, fontWeight: 800, fontStretch: '106%', lineHeight: 1.1, letterSpacing: '-.018em', textShadow: SHADOW, opacity: o, fontSize: big ? (line.shown.length > 34 ? 74 : 86) : line.shown.length > 40 ? 60 : line.shown.length > 30 ? 66 : 74 }}>{words.map((w, n) => <Word key={n} t={t} w={w} />)}</div>;
};

/* ---------------------------------------------------------------- small pieces */
const Tag: React.FC<{ t: number }> = ({ t }) => (
  <div style={{ ...abs, left: 76, top: 252, opacity: 1 - seg(t, S.tip.start - 0.1, S.tip.start + 0.1) }}>
    <div style={{ display: 'inline-block', fontSize: 29, fontWeight: 750 as any, letterSpacing: '.14em', textTransform: 'uppercase', color: '#11161b', background: C.signal, padding: '8px 16px 7px', borderRadius: 6 }}>Ægte sag fra Ankenævnet</div>
  </div>
);
/* our own running number (Mads 7 Dec 2026): small, low contrast, from 3.0 s, never "Sag"/"nr." */
const StoryTag: React.FC<{ t: number; story?: boolean }> = ({ t, story }) => (
  <div style={{ ...abs, right: 76, top: 262, opacity: 0.62 * seg(t, 3.0, 3.4) * (1 - seg(t, S.send.end - 2.2, S.send.end - 1.9)), fontSize: 26, fontWeight: 650 as any, letterSpacing: '.04em', color: 'rgba(255,255,255,.9)', textShadow: SHADOW, whiteSpace: 'nowrap' }}>{story ? 'Historie 26' : 'Afgiftsklage · historie 26'}</div>
);
const Chip: React.FC<{ x: number; y: number; o?: number; s?: number; children: React.ReactNode; border?: string; size?: number }> = ({ x, y, o = 1, s = 1, children, border = 'rgba(255,255,255,.22)', size = 38 }) => (
  <div style={{ ...abs, left: x, top: y, opacity: o, scale: String(s), transformOrigin: '0% 50%', display: 'inline-flex', alignItems: 'center', gap: 14, padding: '11px 22px', borderRadius: 14, background: 'rgba(8,14,19,.88)', border: `2px solid ${border}`, fontSize: size, fontWeight: 700, color: '#fff', whiteSpace: 'nowrap', boxShadow: '0 12px 34px rgba(2,6,10,.6)', fontVariantNumeric: 'tabular-nums' }}>{children}</div>
);
const Dot: React.FC<{ c: string }> = ({ c }) => <span style={{ width: 16, height: 16, borderRadius: 99, background: c, display: 'inline-block', boxShadow: `0 0 18px ${c}` }} />;
const M: React.FC<{ children: React.ReactNode }> = ({ children }) => <span style={{ color: C.muted, fontWeight: 600 }}>{children}</span>;

/* the facts that are not spoken, one or two per shot, low in the frame (y 1300 to 1460) */
const Chips: React.FC<{ t: number }> = ({ t }) => {
  const id = shotAt(t).id; const sh = S[id];
  const out = (k: number) => clamp(k * 2) * (1 - seg(t, sh.end - 0.1, sh.end));
  if (id === 'board') { const a = pop(t, CUE.hopOn - 0.2); return <Chip x={76} y={1420} s={a} o={out(a)}><span style={{ color: C.signal }}>16 år</span><M>· Movia · bus</M></Chip>; }
  if (id === 'driver') { const a = pop(t, CUE.coins + 0.2); return <Chip x={76} y={1420} s={a} o={out(a)}><M>Betalt kontant</M><span>50 kr.</span></Chip>; }
  if (id === 'ticket') {
    const a = pop(t, CUE.printed - 0.15), b = pop(t, CUE.printed + 0.15);
    return <><Chip x={76} y={1340} s={a} o={out(a)} border="rgba(255,122,107,.7)"><Dot c={C.lose} /><span>Børnebillet 12 kr.</span></Chip><Chip x={76} y={1430} s={b} o={out(b)}><M>Voksenbillet</M><span>24 kr.</span></Chip></>;
  }
  if (id === 'check') {
    const k = E.inOut(seg(t, CUE.clock, CUE.clockDone)); const mins = Math.round(lerp(13, 40, k));
    const a = pop(t, CUE.clock - 0.15);
    return <Chip x={76} y={1420} s={a} o={out(a)} size={44}><M>Billet {CASE.bought}</M><span style={{ color: k >= 1 ? '#ff7a6b' : '#fff' }}>· nu 14:{String(mins).padStart(2, '0')}</span></Chip>;
  }
  if (id === 'adult') {
    const b = pop(t, CUE.slip + 0.2);   // above the ticket (22 Dec framing: the ticket's top edge is at about y 1460)
    return <Chip x={76} y={1300} s={b} o={out(b)} border="rgba(255,122,107,.7)"><M>Kontrolafgift</M><span>1.000 kr.</span></Chip>;
  }
  if (id === 'gone') { const a = pop(t, S.gone.start + 0.3); return <Chip x={76} y={1420} s={a} o={out(a)}><M>Movias klagefrist</M><span>14 dage</span></Chip>; }
  if (id === 'naevn') { const a = pop(t, CUE.panel + 0.2); return <Chip x={76} y={1420} s={a} o={out(a)} size={32}><M>Ankenævnet for Bus, Tog og Metro</M></Chip>; }
  if (id === 'vote') {
    const a = pop(t, CUE.two + 0.25), b = pop(t, CUE.three + 0.25), c = pop(t, CUE.stamp + 0.2);
    return (
      <>
        <Chip x={76} y={1250} s={a} o={out(a)} size={32} border="rgba(168,228,238,.6)"><Dot c={C.cool} /><span>2 stemmer</span><M>· chaufførens fejl</M></Chip>
        <Chip x={76} y={1330} s={b} o={out(b)} size={32} border="rgba(234,75,60,.7)"><Dot c={C.lose} /><span>3 stemmer</span><M>· tjek selv billetten</M></Chip>
        <Chip x={76} y={1430} s={c} o={out(c)} size={32}><span>1.000 kr. + 100 kr. rykkergebyr</span></Chip>
      </>
    );
  }
  if (id === 'tip') {
    const a = pop(t, CUE.swap + 0.08);
    return <Chip x={76} y={1420} s={a} o={out(a)} border="rgba(53,194,122,.8)"><Dot c={C.win} /><span>1 voksen</span><M>· fra 16 år</M></Chip>;
  }
  return null;
};

/* the 25 days: the tiles are in the Blender picture (5 x 5 on the desk, 1-14 amber, 15-25 red); the overlay adds
   the two facts. Facts: 25 days (decision), 14 days (Movia's deadline, as the board quotes it) */
const Days: React.FC<{ t: number }> = ({ t }) => {
  if (shotAt(t).id !== 'late') return null;
  const d = pop(t, CUE.days + 0.9 * (CASE.deadline / CASE.days) * (CUE.days25 - CUE.days)), e = pop(t, CUE.days25);
  return (
    <>
      <Chip x={76} y={1350} s={d} o={clamp(d * 2)} size={34}><span>Movias klagefrist: 14 dage</span></Chip>
      <Chip x={76} y={1440} s={e} o={clamp(e * 2)} size={34} border="rgba(255,122,107,.7)"><Dot c={C.lose} /><span>Klagen kom efter 25 dage</span></Chip>
    </>
  );
};

/* story = the TikTok version (Mads 30 Dec 2026: "the reels on TikTok shouldn't be promotional content"): the source only, nothing about us */
const EndCard: React.FC<{ t: number; story?: boolean }> = ({ t, story }) => {
  if (shotAt(t).id !== 'send') return null;
  const k = E.out(seg(t, CUE.endCard, CUE.endCard + 0.4));
  if (story) return (
    <div style={{ ...abs, left: 60, top: 560, opacity: k, translate: `0 ${(1 - k) * 24}px`, background: 'rgba(7,12,18,.86)', border: '2px solid rgba(255,255,255,.16)', borderRadius: 20, padding: '20px 28px 22px', fontSize: 30, fontWeight: 600, color: 'rgba(255,255,255,.88)', lineHeight: 1.34 }}>Kilde: Ankenævnet for Bus, Tog og Metro,<br />afgørelse 25-0345 (17. december 2025).</div>
  );
  return (
    <div style={{ ...abs, left: 60, top: 560, width: 880, opacity: k, translate: `0 ${(1 - k) * 24}px`, background: 'rgba(7,12,18,.9)', border: '2px solid rgba(255,255,255,.16)', borderRadius: 28, padding: '30px 36px 32px', boxShadow: '0 18px 50px rgba(2,6,10,.5)' }}>
      <div style={{ fontSize: 42, fontWeight: 750 as any, color: C.signal, lineHeight: 1.2, marginBottom: 6 }}>Læs mere på</div>
      <div style={{ fontSize: 98, fontWeight: 900, fontStretch: '108%', letterSpacing: '-.035em', lineHeight: 1 }}>afgiftsklage.dk</div>
      <div style={{ marginTop: 14, fontSize: 32, fontWeight: 650 as any, color: 'rgba(255,255,255,.9)', lineHeight: 1.25 }}>Flere rigtige sager om kontrolafgifter · @afgiftsklage</div>
      <div style={{ marginTop: 16, fontSize: 28, fontWeight: 600, color: 'rgba(255,255,255,.8)', lineHeight: 1.32 }}>Kilde: Ankenævnet for Bus, Tog og Metro,<br />afgørelse 25-0345 (17. december 2025).</div>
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
  const id = shotAt(t).id; const dark = id === 'late' || id === 'gone' || id === 'naevn' || id === 'vote';
  const inside = id === 'hook' || id === 'driver' || id === 'ticket' || id === 'check' || id === 'adult' || id === 'tip';   // the bus interior: a neutral scrim, not the sky's blue (22 Dec review)
  const focus = 0;
  return (
    <>
      {/* the caption scrim: the sky goes deep blue behind the text. Lighter on the two dark sets. */}
      <div style={{ ...abs, inset: 0, background: dark ? 'linear-gradient(to bottom, rgba(5,9,13,.86) 0%, rgba(5,9,13,.62) 20%, rgba(5,9,13,0) 36%)' : inside ? 'linear-gradient(to bottom, rgba(8,12,16,.7) 0%, rgba(8,12,16,.5) 20%, rgba(8,12,16,0) 32%)' : 'linear-gradient(to bottom, rgba(10,38,84,.72) 0%, rgba(10,38,84,.56) 20%, rgba(10,38,84,.2) 34%, rgba(10,38,84,0) 46%)' }} />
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

export const Overlay: React.FC<{ grain: string; clean?: boolean; story?: boolean }> = ({ grain, clean, story }) => {
  const t = useCurrentFrame() / FPS;
  return (
    <AbsoluteFill style={{ fontFamily: 'Archivo', color: '#fff' }}>
      <Grade t={t} grain={grain} />
      {clean ? null : <><Rewind t={t} /><Tag t={t} /><StoryTag t={t} story={story} /><Captions t={t} /><Chips t={t} /><Days t={t} /><EndCard t={t} story={story} /></>}
    </AbsoluteFill>
  );
};
