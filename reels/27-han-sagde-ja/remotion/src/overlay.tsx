/* Everything flat on top of the 3D picture: captions (word by word, timed to the voice), the two speech bubbles,
   chips with the facts that are not spoken (place and date, case number, the vote), the end card, and the grade.
   Instagram safe zone: text stays between y 250 and 1520, and left of x 960 between y 1100 and 1700. */
import React from 'react';
import { AbsoluteFill, useCurrentFrame } from 'remotion';
import { C, CUE, E, FPS, LINES, S, WORDS, clamp, lerp, rnd, seg, shotAt } from './lib';
import { IN, PHONE_IN, POS, ST, UPHOLD, VOTE_X, VOTE_Z, project } from './story';
import { FINED } from './parts';

const abs: React.CSSProperties = { position: 'absolute' };
const SHADOW = '0 2px 0 rgba(3,7,12,.7), 0 6px 26px rgba(3,7,12,.95), 0 0 70px rgba(3,7,12,.7)';
const pop = (t: number, a: number, d = 0.3) => (t < a ? 0 : E.back(seg(t, a, a + d)));
const FACE = 'rgba(7,12,18,.92)';

/* ---------------------------------------------------------------- captions */
const hue = (key: string, w: string) => {
  const bare = w.replace(/[.,?:]/g, '').toLowerCase();
  if (bare === 'ja') return C.win;
  if (bare === 'orange' || bare === 'orange-billetter') return C.orange;
  if (key === 'notvalid' && bare === 'ikke') return '#ff7a6b';
  if (key === 'lost' && bare === 'tabte') return '#ff7a6b';
  if (key === 'tip' && bare === 'vis') return C.signal;
  if (/\d/.test(w) || w === 'kr.') return C.signal;
  return '#fff';
};
const Word: React.FC<{ t: number; w: { key: string; w: string; s: number }; size?: number }> = ({ t, w, size }) => {
  const k = w.key === 'hook1' ? 1 : seg(t, w.s - 0.04, w.s + 0.05);   // the whole first line is up on frame 0: the cover frame, and most people start muted
  return <span style={{ display: 'inline-block', opacity: k, translate: `0 ${(1 - E.out(k)) * 14}px`, color: hue(w.key, w.w), fontSize: size, marginRight: '0.24em', whiteSpace: 'nowrap' }}>{w.w}</span>;
};
/* lines shown together as one caption (short lines that belong to one thought) */
const JOIN: Record<string, string> = { hook2: 'hook2', hook3: 'hook2', ask: 'ask', q: 'ask', vote: 'vote', should: 'vote', lost: 'lost' };
const Captions: React.FC<{ t: number }> = ({ t }) => {
  const groups: { keys: string[]; start: number; end: number }[] = [];
  for (const l of LINES) {
    const g = JOIN[l.key] ?? l.key; const last = groups[groups.length - 1];
    if (last && JOIN[last.keys[0]] === g && JOIN[l.key] === g) { last.keys.push(l.key); last.end = l.end; }
    else groups.push({ keys: [l.key], start: l.start, end: l.end });
  }
  const i = groups.findIndex((g, n) => t >= g.start - 0.05 && t < (groups[n + 1]?.start ?? 999) - 0.05);
  if (i < 0) return null;
  const g = groups[i]; const next = groups[i + 1];
  const to = Math.min((next?.start ?? 999) - 0.05, g.end + 0.9);
  const o = clamp((to - t) / 0.1);
  const words = WORDS.filter((w) => g.keys.includes(w.key));
  const big = g.keys[0] === 'hook1' || g.keys[0] === 'hook2';
  return <div style={{ ...abs, left: 76, top: 322, width: 930, fontWeight: 800, fontStretch: '106%', lineHeight: 1.1, letterSpacing: '-.018em', textShadow: SHADOW, opacity: o, fontSize: big ? 80 : g.keys[0] === 'send' ? 66 : 74 }}>{words.map((w, n) => <Word key={n} t={t} w={w} />)}</div>;
};

/* ---------------------------------------------------------------- small pieces */
const Tag: React.FC<{ t: number }> = ({ t }) => (
  <div style={{ ...abs, left: 76, top: 252, opacity: 1 - seg(t, S.tip.start - 0.1, S.tip.start + 0.1) }}>
    <div style={{ display: 'inline-block', fontSize: 29, fontWeight: 750 as any, letterSpacing: '.14em', textTransform: 'uppercase', color: '#11161b', background: C.signal, padding: '8px 16px 7px', borderRadius: 6 }}>Ægte sag fra Ankenævnet</div>
  </div>
);
const Chip: React.FC<{ x: number; y: number; o?: number; s?: number; children: React.ReactNode; border?: string; size?: number; origin?: string }> = ({ x, y, o = 1, s = 1, children, border = 'rgba(255,255,255,.22)', size = 38, origin = '0% 50%' }) => (
  <div style={{ ...abs, left: x, top: y, opacity: o, scale: String(s), transformOrigin: origin, display: 'inline-flex', alignItems: 'center', gap: 14, padding: '11px 22px', borderRadius: 14, background: 'rgba(8,14,19,.88)', border: `2px solid ${border}`, fontSize: size, fontWeight: 700, color: '#fff', whiteSpace: 'nowrap', boxShadow: '0 12px 34px rgba(2,6,10,.6)', fontVariantNumeric: 'tabular-nums' }}>{children}</div>
);
const Dot: React.FC<{ c: string }> = ({ c }) => <span style={{ width: 16, height: 16, borderRadius: 99, background: c, display: 'inline-block', boxShadow: `0 0 18px ${c}` }} />;
/* a chip centred on a point (for labels pinned to things in the 3D picture) */
const Pin: React.FC<{ at: [number, number]; s: number; children: React.ReactNode; border?: string; size?: number; dy?: number; minX?: number }> = ({ at, s, children, border, size = 34, dy = 0, minX = 330 }) => (
  s <= 0 ? null : <div style={{ ...abs, left: clamp(at[0], minX, 750), top: clamp(at[1] + dy, 560, 1480), translate: '-50% -50%' }}><Chip x={0} y={0} s={s} o={clamp(s * 2)} border={border} size={size} origin="50% 50%"><>{children}</></Chip></div>
);

/* the speech bubbles: the question (white) and the answer (green). Pinned over the speaker's head. */
const Bubble: React.FC<{ at: [number, number]; s: number; text: React.ReactNode; color?: string; ink?: string; tail?: 'left' | 'right'; size?: number }> = ({ at, s, text, color = '#f4f0e6', ink = '#142030', tail = 'left', size = 54 }) => {
  if (s <= 0) return null;
  return (
    <div style={{ ...abs, left: clamp(at[0], tail === 'left' ? 110 : 560, tail === 'left' ? 560 : 970), top: Math.max(at[1], 700), translate: tail === 'left' ? '-18% -100%' : '-82% -100%', scale: String(s), transformOrigin: tail === 'left' ? '18% 100%' : '82% 100%', opacity: clamp(s * 2) }}>
      <div style={{ position: 'relative', padding: '18px 30px 20px', borderRadius: 34, background: color, color: ink, fontSize: size, fontWeight: 900, fontStretch: '106%', letterSpacing: '-.01em', whiteSpace: 'nowrap', boxShadow: `0 14px 40px rgba(2,6,10,.45)${color === C.win ? `, 0 0 60px ${C.win}88` : ''}` }}>
        {text}
        <div style={{ ...abs, [tail]: 44, bottom: -22, width: 0, height: 0, borderLeft: '18px solid transparent', borderRight: '18px solid transparent', borderTop: `26px solid ${color}` }} />
      </div>
    </div>
  );
};
const Bubbles: React.FC<{ t: number }> = ({ t }) => {
  const id = shotAt(t).id;
  const head = (x: number, z: number, y = 1.72): [number, number, number] => [x, y, z];
  if (id === 'hook' || id === 'hookB') {
    const q = id === 'hook' ? 1 : 0;
    const a = pop(t, CUE.ja0 - 0.02, 0.3);
    return (
      <>
        {q ? <Bubble at={project(head(POS.you[0], POS.you[1], 1.78), t)} s={1 - seg(t, S.hookB.start - 0.06, S.hookB.start)} text={<>Gælder <b>DSB-billetter</b>?</>} tail="left" size={50} /> : null}
        {id === 'hookB' ? <Bubble at={project(head(ST[0], ST[2], 1.86), t)} s={a} text="JA ✓" color={C.win} ink="#fff" tail="right" size={84} /> : null}
      </>
    );
  }
  if (id === 'ask' || id === 'yes') {
    const q = pop(t, CUE.askQ - 0.04, 0.3) * (1 - seg(t, CUE.ja1 + 0.02, CUE.ja1 + 0.16));
    const a = pop(t, CUE.ja1 - 0.02, 0.3) * (1 - seg(t, CUE.board + 0.25, CUE.board + 0.4));
    return (
      <>
        <Bubble at={project(head(POS.you[0], POS.you[1], 1.8), t)} s={q} text={<>Gælder <b>DSB-billetter</b> her?</>} tail="right" size={46} />
        <Bubble at={project(head(ST[0], ST[2], 1.86), t)} s={a} text="JA ✓" color={C.win} ink="#fff" tail="left" size={76} />
      </>
    );
  }
  return null;
};

const Chips: React.FC<{ t: number }> = ({ t }) => {
  const id = shotAt(t).id;
  const out: React.ReactNode[] = [];
  /* frame 0: the amount is on screen (opening type 1: an everyday moment plus the amount) */
  if (id === 'hook' || id === 'hookB') out.push(<Chip key="amt" x={76} y={1430} border="rgba(234,75,60,.8)" size={44}><Dot c={C.lose} /><span>Kontrolafgift</span><span style={{ color: C.signal, fontWeight: 900 }}>750 kr.</span></Chip>);
  if (id === 'hall') { const a = pop(t, S.hall.start + 0.45, 0.3); out.push(<Chip key="where" x={76} y={1452} s={a} o={clamp(a * 2)} size={31}><span>Københavns Lufthavn</span><span style={{ color: C.muted }}>· lør. 8. nov. 2025</span></Chip>); }
  if (id === 'check') {
    const [x, y] = project([IN.st[0], 1.95, IN.st[1]], t);
    out.push(<Pin key="same" at={[x, y]} s={pop(t, CUE.samme, 0.3)} border="rgba(246,196,25,.8)" size={34} dy={-40} minX={180}><span style={{ color: C.signal }}>samme ansat</span></Pin>);
  }
  if (id === 'red') {
    const [x, y] = project([PHONE_IN[0], PHONE_IN[1] + 0.32, PHONE_IN[2]], t);
    out.push(<Pin key="bad" at={[x, y]} s={pop(t, CUE.red + 0.05, 0.3)} border="rgba(234,75,60,.9)" size={38} dy={-30}><Dot c={C.lose} /><span>Gælder ikke i metroen</span></Pin>);
  }
  if (id === 'two') {
    (['you', 'p2'] as const).forEach((k, i) => {
      const [x, y] = project([IN[k][0], 1.98, IN[k][1]], t);
      out.push(<Pin key={k} at={[x, y]} s={pop(t, i ? CUE.slipB : CUE.slipA, 0.3)} border="rgba(234,75,60,.9)" size={40} dy={-30}><span style={{ color: C.signal, fontWeight: 900 }}>750 kr.</span></Pin>);
    });
    void FINED;
  }
  if (id === 'klage') { const a = pop(t, CUE.chipNaevn, 0.3); out.push(<Chip key="n" x={76} y={1430} s={a} o={clamp(a * 2)} size={31}><span style={{ color: C.muted }}>=</span><span>Ankenævnet for Bus, Tog og Metro</span></Chip>); }
  if (id === 'vote') {
    const a = pop(t, CUE.three + 0.15, 0.3), b = pop(t, CUE.twoV + 0.15, 0.3), src = pop(t, CUE.stand + 0.25, 0.3);
    const [x3] = project([VOTE_X[2], 0.2, VOTE_Z], t);
    out.push(<Chip key="a" x={76} y={1212} s={a} o={clamp(a * 2)} size={34} border="rgba(234,75,60,.8)"><Dot c={C.lose} /><span>3: afgiften står</span></Chip>);
    out.push(<Chip key="b" x={76} y={1288} s={b} o={clamp(b * 2)} size={34}><Dot c="#f2efe6" /><span>2: ville frafalde den</span></Chip>);
    out.push(<Chip key="s" x={76} y={1364} s={src} o={clamp(src * 2)} size={28}><span style={{ color: C.muted }}>Sag 25-0497 og 25-0500 · 22. april 2026</span></Chip>);
    void x3; void UPHOLD;
  }
  if (id === 'tip') { const a = pop(t, CUE.show + 0.12, 0.3); out.push(<Chip key="tip" x={76} y={1430} s={a} o={clamp(a * 2)} border="rgba(53,194,122,.8)"><Dot c={C.win} /><span>Vis billetten</span><span style={{ color: C.muted }}>når du spørger</span></Chip>); }
  return <>{out}</>;
};

const EndCard: React.FC<{ t: number }> = ({ t }) => {
  if (shotAt(t).id !== 'send') return null;
  const k = E.out(seg(t, CUE.endCard, CUE.endCard + 0.4));
  return (
    <div style={{ ...abs, left: 60, top: 600, width: 880, opacity: k, translate: `0 ${(1 - k) * 24}px`, background: 'rgba(7,12,18,.9)', border: '2px solid rgba(255,255,255,.16)', borderRadius: 28, padding: '30px 36px 32px', boxShadow: '0 18px 50px rgba(2,6,10,.5)' }}>
      <div style={{ fontSize: 42, fontWeight: 750 as any, color: C.signal, lineHeight: 1.2, marginBottom: 6 }}>Læs mere på</div>
      <div style={{ fontSize: 98, fontWeight: 900, fontStretch: '108%', letterSpacing: '-.035em', lineHeight: 1 }}>afgiftsklage.dk</div>
      <div style={{ marginTop: 18, fontSize: 28, fontWeight: 600, color: 'rgba(255,255,255,.8)', lineHeight: 1.32 }}>Kilde: Ankenævnet for Bus, Tog og Metro,<br />afgørelse 25-0497 og 25-0500 (22. april 2026).</div>
    </div>
  );
};

/* the rewind: 0.25 s of streaks and a glyph, so the cut back in time is read without a spoken "spol tilbage" */
const Rewind: React.FC<{ t: number }> = ({ t }) => {
  const a = CUE.rewind, b = S.hall.start + 0.22;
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

const DARK = new Set(['fine', 'hall', 'ticket', 'klage', 'vote']);
const Grade: React.FC<{ t: number; grain: string }> = ({ t, grain }) => {
  const f = Math.round(t * FPS);
  const id = shotAt(t).id; const dark = DARK.has(id);
  return (
    <>
      {/* the caption scrim. Daylight shots get a deep slate top, so white text holds on a pale sky */}
      <div style={{ ...abs, inset: 0, background: dark ? 'linear-gradient(to bottom, rgba(5,9,13,.86) 0%, rgba(5,9,13,.62) 20%, rgba(5,9,13,0) 36%)' : 'linear-gradient(to bottom, rgba(12,22,34,.82) 0%, rgba(12,22,34,.62) 20%, rgba(12,22,34,.22) 34%, rgba(12,22,34,0) 46%)' }} />
      <div style={{ ...abs, inset: 0, background: dark ? 'linear-gradient(to top, rgba(5,9,13,.62) 0%, rgba(5,9,13,0) 24%)' : 'linear-gradient(to top, rgba(5,9,13,.45) 0%, rgba(5,9,13,0) 22%)' }} />
      <div style={{ ...abs, inset: 0, background: `radial-gradient(120% 80% at 50% 52%, rgba(0,0,0,0) 55%, rgba(0,0,0,${dark ? 0.4 : 0.22}) 100%)` }} />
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
      {clean ? null : <><Rewind t={t} /><Tag t={t} /><Captions t={t} /><Bubbles t={t} /><Chips t={t} /><EndCard t={t} /></>}
    </AbsoluteFill>
  );
};
void lerp;
