/* Everything flat on top of the 3D picture: captions (word by word, timed to the voice), the tag, chips with the
   facts that are not spoken (date, time, the board), the end card, the rewind, and the grade (scrims, vignette, grain).
   Instagram safe zone: text stays between y 250 and 1520, and left of x 960 between y 1100 and 1700. */
import React from 'react';
import { AbsoluteFill, useCurrentFrame } from 'remotion';
import { C, CUE, E, FPS, LINES, S, WORDS, clamp, lerp, rnd, seg, shotAt } from './lib';
import { setOf } from './story';

const abs: React.CSSProperties = { position: 'absolute' };
const SHADOW = '0 2px 0 rgba(3,7,12,.7), 0 6px 26px rgba(3,7,12,.95), 0 0 70px rgba(3,7,12,.7)';
const fade = (t: number, a: number, b: number, d = 0.12) => clamp(Math.min((t - a) / d, (b - t) / d));
const pop = (t: number, a: number, d = 0.3) => (t < a ? 0 : E.back(seg(t, a, a + d)));

/* ---------------------------------------------------------------- captions */
const hue = (line: number, w: string) => {
  const bare = w.replace(/[.,:]/g, '');
  if (bare === '+1') return '#ff6f5e';
  if (line === 12 && bare === 'tabte') return '#ff7a6b';
  if (line === 8 && bare === 'én') return C.signal;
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
        <div style={{ fontSize: 190, fontWeight: 900, fontStretch: '110%', letterSpacing: '-.045em', lineHeight: 0.92, color: C.signal, scale: String(lerp(0.93, 1, k)), transformOrigin: '0% 60%', whiteSpace: 'nowrap', fontVariantNumeric: 'tabular-nums' }}>750 kr.</div>
        <div style={{ marginTop: 14, fontSize: 86 }}>{words.slice(2).map((w, n) => <Word key={n} t={t} w={w} />)}</div>
      </div>
    );
  }
  const big = line.n === 2 || line.n === 14;
  // at most 2 lines on screen (PC check, 9 Dec 2026): a long line is shown in pages, each page as its words are spoken
  // line 10 sits over the complaint paper (its top edge is ~110 px under the caption top): one line per page there
  const pages = line.n === 10 ? byPunct(words) : paginate(words, big ? 38 : 46);
  let pi = 0; pages.forEach((pg, k) => { if (t >= pg[0].s - 0.05) pi = k; });
  return <div style={{ ...base, fontSize: big ? 84 : 74 }}>{pages[pi].map((w, n) => <Word key={pi + '-' + n} t={t} w={w} />)}</div>;
};
type W = { line: number; w: string; s: number };
const byPunct = (words: W[]): W[][] => words.reduce<W[][]>((acc, w) => { acc[acc.length - 1].push(w); if (/[.,:]$/.test(w.w)) acc.push([]); return acc; }, [[]]).filter((p) => p.length);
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
  <div style={{ ...abs, right: 76, top: 262, opacity: 0.62 * seg(t, 3.0, 3.4) * (1 - seg(t, S.send.end - 2.2, S.send.end - 1.9)), fontSize: 26, fontWeight: 650 as any, letterSpacing: '.04em', color: 'rgba(255,255,255,.9)', textShadow: SHADOW, whiteSpace: 'nowrap' }}>Afgiftsklage · historie 19</div>
);
const Chip: React.FC<{ x: number; y: number; o?: number; s?: number; children: React.ReactNode; border?: string; size?: number }> = ({ x, y, o = 1, s = 1, children, border = 'rgba(255,255,255,.22)', size = 38 }) => (
  <div style={{ ...abs, left: x, top: y, opacity: o, scale: String(s), transformOrigin: '0% 50%', display: 'inline-flex', alignItems: 'center', gap: 14, padding: '11px 22px', borderRadius: 14, background: 'rgba(8,14,19,.86)', border: `2px solid ${border}`, fontSize: size, fontWeight: 700, color: '#fff', whiteSpace: 'nowrap', boxShadow: '0 12px 34px rgba(2,6,10,.6)', fontVariantNumeric: 'tabular-nums' }}>{children}</div>
);
const Dot: React.FC<{ c: string }> = ({ c }) => <span style={{ width: 16, height: 16, borderRadius: 99, background: c, display: 'inline-block', boxShadow: `0 0 18px ${c}` }} />;

const Extras: React.FC<{ t: number }> = ({ t }) => {
  const sh = shotAt(t); const id = sh.id;
  const out: React.ReactNode[] = [];
  const chip = (key: string, start: number, end: number, body: React.ReactNode, border?: string, y = 1420, size?: number) => {
    const s = pop(t, start, 0.3); if (s <= 0) return;
    out.push(<Chip key={key} x={76} y={y} s={s} o={clamp(s * 2) * (1 - seg(t, end - 0.12, end))} border={border} size={size}>{body}</Chip>);
  };
  if (id === 'platform') chip('where', S.platform.start + 0.35, S.platform.end, <><Dot c={C.cool} /><span>Metroen</span><span style={{ color: C.muted }}>lørdag 28. juni 2025</span></>);
  if (id === 'yesterday') chip('y', S.yesterday.start + 0.15, S.yesterday.end, <><Dot c={C.amber} /><span>I går</span><span style={{ color: C.muted }}>fredag 27. juni</span></>, C.amber, 1500);
  if (id === 'today') chip('d', S.today.start + 0.1, S.today.end, <><Dot c={C.cool} /><span>I dag</span><span style={{ color: C.muted }}>lørdag 28. juni</span></>, undefined, 1500);   // v6: Mads 10 Dec, the jump back to today must read
  if (id === 'reset') chip('r', S.reset.start + 0.15, S.reset.end, <><Dot c={C.amber} /><span>I går</span><span style={{ color: C.muted }}>check ud</span></>, C.amber, 1500);
  if (id === 'kontrol') chip('k', S.kontrol.start + 0.2, S.kontrol.end + 2, <><Dot c={C.lose} /><span>Billetkontrol</span><span style={{ color: C.muted }}>kl. 10.25</span></>);
  if (id === 'scan') chip('k2', S.scan.start - 1, S.scan.end, <><Dot c={C.lose} /><span>Billetkontrol</span><span style={{ color: C.muted }}>kl. 10.25</span></>);
  if (id === 'fine') {   // v6 (Mads 10 Dec: "who had the ticket and who got the fine, colors arent enough"): name tags in the wide
    const tag = (key: string, cx: number, bottom: number, start: number, body: React.ReactNode, border: string) => {
      const s = pop(t, start, 0.3); if (s <= 0) return;
      const o = clamp(s * 2) * (1 - seg(t, S.fine.end - 0.55, S.fine.end - 0.4));
      out.push(<div key={key} style={{ ...abs, left: cx, top: bottom, opacity: o, translate: '-50% -100%', scale: String(s), transformOrigin: '50% 100%' }}>
        <div style={{ display: 'inline-flex', alignItems: 'center', gap: 12, padding: '10px 20px', borderRadius: 14, background: 'rgba(8,14,19,.88)', border: `2px solid ${border}`, fontSize: 36, fontWeight: 700, whiteSpace: 'nowrap', boxShadow: '0 12px 34px rgba(2,6,10,.6)' }}>{body}</div>
        <div style={{ width: 0, height: 0, margin: '0 auto', borderLeft: '13px solid transparent', borderRight: '13px solid transparent', borderTop: `14px solid ${border}` }} />
      </div>);
    };
    tag('han', 250, 668, CUE.fine + 0.3, <><Dot c={C.win} /><span>Han</span><span style={{ color: C.muted }}>checket ind</span></>, 'rgba(53,194,122,.75)');
    tag('hun', 742, 764, CUE.fine + 0.45, <><Dot c={C.lose} /><span>Hun</span><span style={{ color: C.muted }}>ingen billet</span></>, 'rgba(234,75,60,.8)');
  }
  if (id === 'board') chip('b', S.board.start + 0.4, S.board.end, <><span>Ankenævnet for Bus, Tog og Metro</span></>, undefined, 1420, 34);
  if (id === 'board') chip('b2', S.board.start + 0.6, S.board.end, <><span style={{ color: C.muted }}>afgør klager over kontrolafgifter</span></>, undefined, 1496, 30);
  if (id === 'verdict') {
    const s = pop(t, CUE.vote + 0.5, 0.3);
    if (s > 0) out.push(<div key="vote" style={{ ...abs, left: 76, top: 1390, display: 'inline-flex', alignItems: 'baseline', gap: 20, padding: '10px 28px 14px', borderRadius: 18, background: 'rgba(8,14,19,.9)', border: '2px solid rgba(234,75,60,.7)', whiteSpace: 'nowrap', opacity: clamp(s * 2), scale: String(s), transformOrigin: '0% 60%' }}>
      <span style={{ fontSize: 80, fontWeight: 900, color: '#ff7a6b' }}>3</span><span style={{ fontSize: 46, fontWeight: 700, color: '#fff' }}>mod</span><span style={{ fontSize: 80, fontWeight: 900, color: '#c3ccd8' }}>2</span>
      <span style={{ fontSize: 32, fontWeight: 650 as any, color: C.muted, marginLeft: 10 }}>afgiften står</span>
    </div>);
  }
  if (id === 'send') {
    const a = S.send.end - 2.1; const k = E.out(seg(t, a, a + 0.4));
    out.push(
      <div key="end" style={{ ...abs, left: 52, right: 52, top: 1236, padding: '26px 28px 30px', borderRadius: 28, background: 'rgba(8,14,19,.86)', opacity: k, translate: `0 ${(1 - k) * 24}px` }}>
        <div style={{ fontSize: 42, fontWeight: 750 as any, color: C.signal, lineHeight: 1.2, marginBottom: 6 }}>Læs mere på</div>
        <div style={{ fontSize: 88, fontWeight: 900, fontStretch: '108%', letterSpacing: '-.035em', lineHeight: 1 }}>afgiftsklage.dk</div>
        <div style={{ marginTop: 12, fontSize: 32, fontWeight: 650 as any, color: 'rgba(255,255,255,.9)', lineHeight: 1.25 }}>Flere rigtige sager om kontrolafgifter · @afgiftsklage</div>
        <div style={{ marginTop: 14, fontSize: 30, fontWeight: 600, color: 'rgba(255,255,255,.82)', lineHeight: 1.3 }}>Kilde: Ankenævnet for Bus, Tog og Metro,<br />afgørelse 25-0323. Metro, 750 kr.</div>
      </div>);
  }
  return <>{out}</>;
};

/* the rewind: 0.25 s of streaks and a glyph, so the cut back in time is read without a spoken "spol tilbage" */
const Rewind: React.FC<{ t: number }> = ({ t }) => {
  const a = CUE.rewind, b = S.platform.start + 0.22;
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
  const id = shotAt(t).id; const set = setOf(id);
  const heavy = set === 'car' || set === 'platform' || set === 'hero';
  const warm = id === 'yesterday' || id === 'reset';
  return (
    <>
      {/* yesterday: a warm, slightly faded look, so the jump back a day reads without a word */}
      {warm ? <div style={{ ...abs, inset: 0, background: 'rgba(255,165,80,.2)', mixBlendMode: 'multiply' as any }} /> : null}
      {warm ? <div style={{ ...abs, inset: 0, background: 'radial-gradient(90% 70% at 50% 55%, rgba(0,0,0,0) 45%, rgba(60,30,5,.5) 100%)' }} /> : null}
      {/* the caption scrim; heavier on bright sets, where pale walls sit behind the captions */}
      <div style={{ ...abs, inset: 0, background: heavy ? 'linear-gradient(to bottom, rgba(5,9,13,.9) 0%, rgba(5,9,13,.74) 22%, rgba(5,9,13,0) 40%)' : 'linear-gradient(to bottom, rgba(5,9,13,.86) 0%, rgba(5,9,13,.62) 20%, rgba(5,9,13,0) 36%)' }} />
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
      {clean ? null : <><Rewind t={t} /><Tag t={t} /><StoryTag t={t} /><Captions t={t} /><Extras t={t} /></>}
    </AbsoluteFill>
  );
};
