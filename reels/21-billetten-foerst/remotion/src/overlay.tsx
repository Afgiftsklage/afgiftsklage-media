/* Everything flat on top of the 3D picture: captions (word by word, timed to the voice), the tag, chips with the
   facts that are not spoken (company, date, route, deadline, reminder dates, source), the running total, the rewind,
   the end card and the grade (scrims, vignette, grain).
   Instagram safe zone: text stays between y 250 and 1520, and left of x 960 between y 1100 and 1700. */
import React from 'react';
import { AbsoluteFill, useCurrentFrame } from 'remotion';
import { C, CUE, E, FPS, LINES, S, WORDS, clamp, lerp, rnd, seg, shotAt } from './lib';
/* dark glow look in the fine, complaint, reminders and verdict (same list as the Blender plate) */
export const isDark = (id: string) => ['fine', 'complaint', 'reminders', 'verdict'].includes(id);
/* council 19 Dec 2026: end card says what a viewer gets (needs Mads's yes before use) */
export const FREE_LINE = true;

const abs: React.CSSProperties = { position: 'absolute' };
const SHADOW = '0 2px 0 rgba(3,7,12,.7), 0 6px 26px rgba(3,7,12,.95), 0 0 70px rgba(3,7,12,.7)';
const pop = (t: number, a: number, d = 0.3) => (t < a ? 0 : E.back(seg(t, a, a + d)));

/* ---------------------------------------------------------------- captions */
const hue = (line: number, w: string) => {
  const bare = w.replace(/[.,]/g, '');
  if (line === 11 && bare === 'stå') return '#ff7a6b';
  if (line === 9 && bare === 'nej') return '#ff7a6b';
  if (line === 13 && bare === 'først') return C.win;
  if (line === 12 && bare === 'før') return C.signal;
  if (line === 3 && bare === 'forkerte') return C.signal;
  if (line === 10 && bare === '2') return '#fff';   // one yellow keyword per caption line (DIGEST 15 Dec): "100 kr." carries it
  if (/\d/.test(w) || w === 'kr.') return C.signal;
  return '#fff';
};
const Word: React.FC<{ t: number; w: { line: number; w: string; s: number }; size?: number }> = ({ t, w, size }) => {
  const k = seg(t, w.s - 0.04, w.s + 0.05);
  return <span style={{ display: 'inline-block', opacity: k, translate: `0 ${(1 - E.out(k)) * 14}px`, color: hue(w.line, w.w), fontSize: size, marginRight: '0.24em', whiteSpace: 'nowrap' }}>{w.w}</span>;
};
const Captions: React.FC<{ t: number }> = ({ t }) => {
  const i = LINES.findIndex((l, n) => t >= l.start - 0.05 && t < (LINES[n + 1]?.start ?? 999) - 0.05);
  if (i < 0 && t > 0.5) return null;
  const line = LINES[Math.max(0, i)]; const next = LINES[Math.max(0, i) + 1];
  const to = Math.min((next?.start ?? 999) - 0.05, line.end + 0.95);
  const o = clamp((to - t) / 0.1);
  const words = WORDS.filter((w) => w.line === line.n);
  const base: React.CSSProperties = { ...abs, left: 76, top: 322, width: 930, fontWeight: 800, fontStretch: '106%', lineHeight: 1.1, letterSpacing: '-.018em', textShadow: SHADOW, opacity: o };
  if (line.n <= 2) {   // the hook (22 Dec 2026 opening on the platform): line 1 is up from frame one, "Det ender med" on its words, 950 kr. lands big on its word
    const l1 = WORDS.filter((w) => w.line === 1), l2 = WORDS.filter((w) => w.line === 2);
    // 22 Dec 2026: off before the push in on her (from walletOpen - 0.9 s), so the big 950 kr. never sits over her head
    const to2 = Math.min(LINES[2].start - 0.05, LINES[1].end + 0.95, (CUE.walletOpen ?? 99) - 0.7);
    const k = E.out5(seg(t, CUE.stake - 0.02, CUE.stake + 0.2));
    return (
      <div style={{ ...base, top: 318, opacity: clamp((to2 - t) / 0.2) }}>
        <div style={{ fontSize: 74 }}>{l1.map((w, n) => <span key={n} style={{ display: 'inline-block', marginRight: '0.24em', whiteSpace: 'nowrap' }}>{w.w}</span>)}</div>
        <div style={{ marginTop: 14, fontSize: 74 }}>{l2.slice(0, 3).map((w, n) => <Word key={n} t={t} w={w} />)}</div>
        <div style={{ marginTop: 6, fontSize: 210, fontWeight: 900, fontStretch: '110%', letterSpacing: '-.045em', lineHeight: 0.92, color: C.signal, opacity: k, scale: String(lerp(0.94, 1, k)), transformOrigin: '0% 60%', whiteSpace: 'nowrap', fontVariantNumeric: 'tabular-nums' }}>950 kr.</div>
      </div>
    );
  }
  const big = line.n === 13 || line.n === 8;
  // at most 2 lines on screen (brief checklist): a long line is shown in pages, each page as its words are spoken
  const pages = paginate(words, big ? 38 : 46);
  let pi = 0; pages.forEach((pg, k) => { if (t >= pg[0].s - 0.05) pi = k; });
  return <div style={{ ...base, fontSize: big ? 86 : 74 }}>{pages[pi].map((w, n) => <Word key={pi + '-' + n} t={t} w={w} />)}</div>;
};
type W = { line: number; w: string; s: number };
const paginate = (words: W[], maxc: number): W[][] => {
  const len = (ws: W[]) => ws.reduce((a, w) => a + w.w.length + 1, -1);
  if (len(words) <= maxc) return [words];
  // the best break: after punctuation, as near the middle as possible, both halves within maxc if it can be
  let best = -1, score = 1e9;
  for (let i = 1; i < words.length; i++) {
    const a = len(words.slice(0, i)), b = len(words.slice(i));
    const punct = /[.:;]$/.test(words[i - 1].w) ? 0 : /,$/.test(words[i - 1].w) ? 4 : 12;
    const over = Math.max(0, a - maxc) + Math.max(0, b - maxc);
    const sc = over * 10 + punct + Math.abs(a - b) * 0.1;
    if (sc < score) { score = sc; best = i; }
  }
  return [...paginate(words.slice(0, best), maxc), ...paginate(words.slice(best), maxc)];
};

/* ---------------------------------------------------------------- small pieces */
const Tag: React.FC<{ t: number }> = ({ t }) => (
  <div style={{ ...abs, left: 76, top: 252, opacity: 1 - seg(t, S.send.start - 0.1, S.send.start + 0.1) }}>
    <div style={{ display: 'inline-block', fontSize: 29, fontWeight: 750 as any, letterSpacing: '.14em', textTransform: 'uppercase', color: '#11161b', background: C.signal, padding: '8px 16px 7px', borderRadius: 6 }}>Ægte sag fra Ankenævnet</div>
  </div>
);
/* our own running number (Mads 7 Dec 2026): small, low contrast, from 3.0 s, never "Sag"/"nr." */
const StoryTag: React.FC<{ t: number }> = ({ t }) => (
  <div style={{ ...abs, right: 76, top: 262, opacity: 0.62 * seg(t, 3.0, 3.4) * (1 - seg(t, S.send.end - 2.2, S.send.end - 1.9)), fontSize: 26, fontWeight: 650 as any, letterSpacing: '.04em', color: 'rgba(255,255,255,.9)', textShadow: SHADOW, whiteSpace: 'nowrap' }}>Afgiftsklage · historie 21</div>
);
const Chip: React.FC<{ x: number; y: number; o?: number; s?: number; children: React.ReactNode; border?: string; size?: number }> = ({ x, y, o = 1, s = 1, children, border = 'rgba(255,255,255,.22)', size = 38 }) => (
  <div style={{ ...abs, left: x, top: y, opacity: o, scale: String(s), transformOrigin: '0% 50%', display: 'inline-flex', alignItems: 'center', gap: 14, padding: '11px 22px', borderRadius: 14, background: 'rgba(8,14,19,.86)', border: `2px solid ${border}`, fontSize: size, fontWeight: 700, color: '#fff', whiteSpace: 'nowrap', boxShadow: '0 12px 34px rgba(2,6,10,.6)', fontVariantNumeric: 'tabular-nums' }}>{children}</div>
);
const Dot: React.FC<{ c: string }> = ({ c }) => <span style={{ width: 16, height: 16, borderRadius: 99, background: c, display: 'inline-block', boxShadow: `0 0 18px ${c}` }} />;

/* the running total in the reminders: 750 -> 850 -> 950 */
const Total: React.FC<{ t: number }> = ({ t }) => {
  const id = shotAt(t).id;
  if (id !== 'reminders') return null;
  const a = pop(t, S.reminders.start + 0.05, 0.28);
  const n = t >= CUE.rem2 ? 950 : t >= CUE.rem1 ? 850 : 750;
  const kick = t >= CUE.rem2 ? pop(t, CUE.rem2, 0.3) : t >= CUE.rem1 ? pop(t, CUE.rem1, 0.3) : 1;
  return (
    <div style={{ ...abs, left: 76, top: 1352, display: 'inline-flex', alignItems: 'baseline', gap: 22, padding: '10px 28px 14px', borderRadius: 18, background: 'rgba(8,14,19,.9)', border: '2px solid rgba(234,75,60,.7)', boxShadow: '0 16px 40px rgba(2,6,10,.6)', whiteSpace: 'nowrap', fontVariantNumeric: 'tabular-nums', opacity: clamp(a * 2), scale: String(a), transformOrigin: '0% 60%' }}>
      <span style={{ fontSize: 46, fontWeight: 700, color: C.muted }}>I alt</span>
      <span style={{ fontSize: 98, fontWeight: 900, fontStretch: '110%', letterSpacing: '-.035em', color: n > 750 ? '#ff7a6b' : '#fff', scale: String(lerp(1.22, 1, clamp(kick))), transformOrigin: '0% 70%', display: 'inline-block' }}>{n} kr.</span>
    </div>
  );
};

const Extras: React.FC<{ t: number }> = ({ t }) => {
  const sh = shotAt(t); const id = sh.id;
  const out: React.ReactNode[] = [];
  if (id === 'platform') {
    const s = pop(t, S.platform.start + 0.35, 0.3), s2 = pop(t, S.platform.start + 0.6, 0.3);
    if (s > 0) out.push(<Chip key="who" x={76} y={1350} s={s} o={clamp(s * 2)}><Dot c={C.lose} /><span>DSB</span><span style={{ color: C.muted }}>Aalborg St. → Hobro St.</span></Chip>);
    if (s2 > 0) out.push(<Chip key="when" x={76} y={1442} s={s2} o={clamp(s2 * 2)}><Dot c={C.cool} /><span>Tirsdag 22. juli 2025</span></Chip>);
  }
  if (id === 'wallet') {
    const s = pop(t, CUE.cardOut + 0.2, 0.3);
    if (s > 0) out.push(<Chip key="yc" x={76} y={1420} s={s} o={clamp(s * 2)} border={C.amber}><Dot c={C.amber} /><span>Ungdomskort</span><span style={{ color: C.muted }}>ikke fornyet i juli</span></Chip>);
  }
  if (id === 'complaint') {
    const a = pop(t, CUE.reply1 + 0.1, 0.28), b = pop(t, CUE.reply2 + 0.1, 0.28);
    if (a > 0) out.push(<Chip key="r1" x={76} y={1350} s={a} o={clamp(a * 2)}><Dot c={C.lose} /><span>DSB fastholder</span><span style={{ color: C.muted }}>6. aug.</span></Chip>);
    if (b > 0) out.push(<Chip key="r2" x={76} y={1442} s={b} o={clamp(b * 2)}><Dot c={C.lose} /><span>DSB fastholder</span><span style={{ color: C.muted }}>3. sep.</span></Chip>);
  }
  if (id === 'verdict') {
    const s = pop(t, CUE.stamp + 0.35, 0.3), s2 = pop(t, S.verdict.start + 0.4, 0.3);
    if (s2 > 0) out.push(<Chip key="sum" x={76} y={1336} s={s2} o={clamp(s2 * 2)} border="rgba(234,75,60,.7)" size={40}><span>750 + 100 + 100</span><span style={{ color: '#ff7a6b', fontWeight: 900 }}>= 950 kr.</span></Chip>);
    if (s > 0) out.push(<Chip key="src" x={76} y={1436} s={s} o={clamp(s * 2)} size={33}><span style={{ color: C.muted }}>Ankenævnet for Bus, Tog og Metro</span><span>sag 25-0413</span></Chip>);
  }
  if (id === 'send') {
    const a = S.send.start + 1.0; const k = E.out(seg(t, a, a + 0.4));
    out.push(
      <div key="end" style={{ ...abs, left: 76, top: FREE_LINE ? 1178 : 1262, opacity: k, translate: `0 ${(1 - k) * 24}px`, textShadow: SHADOW }}>
        <div style={{ fontSize: 42, fontWeight: 750 as any, color: C.signal, lineHeight: 1.2, marginBottom: 6 }}>Læs mere på</div>
        <div style={{ fontSize: 88, fontWeight: 900, fontStretch: '108%', letterSpacing: '-.035em', lineHeight: 1 }}>afgiftsklage.dk</div>
        {FREE_LINE && <div style={{ marginTop: 12, fontSize: 35, fontWeight: 800, color: '#fff', lineHeight: 1.2 }}>Gratis, ærlig vurdering af din sag, før du betaler.</div>}
        <div style={{ marginTop: 12, fontSize: 32, fontWeight: 650 as any, color: 'rgba(255,255,255,.9)', lineHeight: 1.25 }}>Flere rigtige sager om kontrolafgifter · @afgiftsklage</div>
        <div style={{ marginTop: 14, fontSize: 30, fontWeight: 600, color: 'rgba(255,255,255,.82)', lineHeight: 1.3 }}>Kilde: Ankenævnet for Bus, Tog og Metro,<br />afgørelse 25-0413. DSB, 950 kr.</div>
      </div>);
  }
  return <>{out}</>;
};

/* the rewind: streaks and a glyph, so the cut back in time is read without a spoken "spol tilbage" */
const Rewind: React.FC<{ t: number }> = ({ t }) => {
  const a = CUE.rewind, b = CUE.rewind + 0.55;   // 16 Dec: brief, at the start of the pull out (then she walks out in the clear)
  if (t < a || t > b) return null;
  const k = (t - a) / (b - a); const o = Math.sin(k * Math.PI);
  const f = Math.floor(t * 30);
  const bars = Array.from({ length: 16 }, (_, i) => {
    const y = rnd(i + f * 7) * 1920; const h = 4 + rnd(i * 3 + f) * 26;
    return <div key={i} style={{ ...abs, left: 0, right: 0, top: y, height: h, background: `rgba(255,255,255,${0.05 + rnd(i * 5 + f * 3) * 0.22})`, translate: `${(rnd(i + f) - 0.5) * 80}px 0` }} />;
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
  const dark = isDark(shotAt(t).id);
  return (
    <>
      {/* the caption scrim: a bit heavier in daylight, where the sky and walls are bright behind the captions */}
      <div style={{ ...abs, inset: 0, background: dark ? 'linear-gradient(to bottom, rgba(5,9,13,.86) 0%, rgba(5,9,13,.62) 20%, rgba(5,9,13,0) 36%)' : 'linear-gradient(to bottom, rgba(5,9,13,.78) 0%, rgba(5,9,13,.55) 21%, rgba(5,9,13,0) 38%)' }} />
      <div style={{ ...abs, inset: 0, background: 'linear-gradient(to top, rgba(5,9,13,.55) 0%, rgba(5,9,13,0) 24%)' }} />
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
      {clean ? null : <><Rewind t={t} /><Tag t={t} /><StoryTag t={t} /><Captions t={t} /><Total t={t} /><Extras t={t} /></>}
    </AbsoluteFill>
  );
};
