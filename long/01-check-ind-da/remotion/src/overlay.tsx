/* Everything flat on top of the 3D picture, laid out for 16:9.
   - bottom: subtitles, word by word, timed to the voice (YouTube draws its controls over the bottom 110 px: stay above y = 950)
   - top left: chapter number and title, and the rule reference (Rejsereglerne pkt. X)
   - top right: WHERE IT APPLIES. Four words, BUS · TOG · METRO · LETBANE, lit when the rule on screen applies there,
     or one plain sentence when the picture is about one company or one case. (Council, 2 Dec 2026.)
   - per shot: the numbers. Stopwatch for seconds, headings over the field of 253, price tags, a calendar, check lists.
   Rules for numbers: only counted units and the literal outcome; no meters or odds for the 39 % and 64 %; never "1 ud af 3". */
import React from 'react';
import { AbsoluteFill, useCurrentFrame } from 'remotion';
import T from './timeline.json';
import { C, CUE, E, FPS, LINES, S, SHOTS, WORDS, clamp, lerp, rnd, seg, shotAt } from './lib';

const abs: React.CSSProperties = { position: 'absolute' };
const SHADOW = '0 2px 0 rgba(3,7,12,.7), 0 6px 26px rgba(3,7,12,.95), 0 0 70px rgba(3,7,12,.7)';
const FACE = 'rgba(7,12,18,.88)';
const EDGE = '2px solid rgba(255,255,255,.16)';
const ap = (t: number, t0: number, d = 0.32) => E.out(seg(t, t0, t0 + d));
const CHAPTERS = (T as any).chapters as { n: number; title: string; start: number; end: number; card: number }[];
/* the voice's own clock: a line's first word, or one word of it (edit pass 22 Dec: every overlay lands on its spoken word) */
const LS = (key: string) => { const l = LINES.find((x) => x.key === key); if (!l) throw new Error('no line ' + key); return l.start; };
const WT = (key: string, word: string, n = 0) => {
  const ws = WORDS.filter((w) => w.key === key && w.w.replace(/[.,:;?!"“”]+$/, '').replace(/^["“”]+/, '') === word);
  if (!ws[n]) throw new Error(`no word ${key}/${word}`);
  return ws[n].s;
};
const F3 = 3 / FPS;   // the stagger step inside a group (3-6 frames, video-craft 3.6)

/* ------------------------------------------------------------------ small building blocks */
/* keep: the element is laid out (invisible) before it comes in, so the box around it never changes size or jumps */
const Pop: React.FC<{ t: number; at: number; out?: number; dy?: number; dx?: number; keep?: boolean; style?: React.CSSProperties; children: React.ReactNode }> = ({ t, at, out = 1e9, dy = 22, dx = 0, keep, style, children }) => {
  const k = ap(t, at) * (1 - seg(t, out, out + 0.2));
  if (k <= 0 && !keep) return null;
  return <div style={{ opacity: k, translate: `${(1 - k) * dx}px ${(1 - k) * dy}px`, ...style }}>{children}</div>;
};
/* a later row in a box: its slot opens smoothly (0 -> its own height, eased) in the 0.3 s before the row fades in, so the
   dark box grows calmly instead of jumping a row's height in one frame, and no half-cut letters show while it opens.
   The row is laid out from the start, so the box keeps its width. */
const Grow: React.FC<{ t: number; at: number; d?: number; children: React.ReactNode }> = ({ t, at, d = 0.3, children }) => {
  const k = E.inOut(seg(t, at - d, at));
  return (
    <div style={{ display: 'grid', gridTemplateRows: `${k}fr` }}>
      <div style={{ minHeight: 0, overflow: k < 1 ? 'hidden' : 'visible' }}>{children}</div>
    </div>
  );
};
const Panel: React.FC<{ style?: React.CSSProperties; children: React.ReactNode; tone?: string }> = ({ style, children, tone }) => (
  <div style={{ background: FACE, border: tone ? `3px solid ${tone}` : EDGE, borderRadius: 22, padding: '26px 34px', boxShadow: '0 20px 60px rgba(0,0,0,.5)', ...style }}>{children}</div>
);
const Mark: React.FC<{ ok?: boolean; size?: number; k?: number }> = ({ ok, size = 64, k = 1 }) => (
  /* k < 1: the mark is still coming (its slot holds a faint ring, so the text beside it never moves) */
  <div style={{ width: size, height: size, flex: 'none', position: 'relative' }}>
    <div style={{ ...abs, inset: 0, borderRadius: size, border: `${Math.max(2, size * 0.05)}px solid rgba(255,255,255,${0.22 * (1 - k)})` }} />
    <div style={{ ...abs, inset: 0, borderRadius: size, background: ok ? C.win : C.lose, display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: `0 0 34px ${ok ? C.win : C.lose}88`, opacity: k, scale: String(lerp(0.7, 1, k)) }}>
      <svg width={size * 0.56} height={size * 0.56} viewBox="0 0 24 24" fill="none" stroke="#fff" strokeWidth={4} strokeLinecap="round" strokeLinejoin="round">{ok ? <path d="M4 12.5l5 5L20 6.5" /> : <path d="M5 5l14 14M19 5L5 19" />}</svg>
    </div>
  </div>
);
/* a row: the words come in on the first spoken word of their line (at); the check or cross lands on its own cue (markAt).
   grow: a later row in a box, whose slot opens smoothly (Grow) */
const Row: React.FC<{ t: number; at: number; markAt?: number; ok?: boolean; mark?: boolean; size?: number; color?: string; grow?: boolean; gap?: number; children: React.ReactNode; sub?: string }> = ({ t, at, markAt, ok, mark = true, size = 52, color = '#fff', grow, gap = 22, children, sub }) => {
  const mk = markAt === undefined || markAt <= at ? 1 : E.out(seg(t, markAt, markAt + 0.26));
  const row = (
    <Pop t={t} at={at} keep={grow} style={{ display: 'flex', alignItems: 'center', gap: 24, paddingBottom: gap }}>
      {mark ? <Mark ok={ok} size={size * 1.15} k={mk} /> : null}
      <div><div style={{ fontSize: size, fontWeight: 800, lineHeight: 1.12, color, textShadow: SHADOW, textWrap: 'balance' } as React.CSSProperties}>{children}</div>{sub ? <div style={{ fontSize: size * 0.56, fontWeight: 600, color: C.muted, marginTop: 6, textShadow: SHADOW }}>{sub}</div> : null}</div>
    </Pop>
  );
  return grow ? <Grow t={t} at={at}>{row}</Grow> : row;
};
/* the decision stamp: lands once, settles once (no wobble: nothing at 7-15 Hz, house rule) */
const Stamp: React.FC<{ t: number; at: number; label: string; color: string; x: number; y: number; rot?: number; size?: number }> = ({ t, at, label, color, x, y, rot = -8, size = 78 }) => {
  if (t < at) return null;
  const k = seg(t, at, at + 0.2); const sc = lerp(1.32, 1, E.out(k)) - 0.025 * Math.sin(seg(t, at + 0.2, at + 0.5) * Math.PI);
  return <div style={{ ...abs, left: x, top: y, rotate: `${rot}deg`, scale: String(sc), opacity: clamp(k * 2.5), border: `9px solid ${color}`, borderRadius: 18, padding: '6px 26px 2px', color, fontSize: size, fontWeight: 900, letterSpacing: '.05em', background: 'rgba(7,12,18,.55)', textShadow: '0 0 30px rgba(0,0,0,.6)', whiteSpace: 'nowrap' }}>{label}</div>;
};
/* a column on the right of the stage shots (the prop stands on the left) and a centred block for the empty stage */
const Right: React.FC<{ children: React.ReactNode; top?: number }> = ({ children, top = 230 }) => <div style={{ ...abs, left: 800, right: 90, top }}>{children}</div>;
const Mid: React.FC<{ children: React.ReactNode; top?: number; w?: number }> = ({ children, top = 220, w = 1400 }) => <div style={{ ...abs, left: (1920 - w) / 2, width: w, top }}>{children}</div>;
const Head: React.FC<{ t: number; at: number; children: React.ReactNode; size?: number; color?: string }> = ({ t, at, children, size = 84, color = '#fff' }) => (
  <Pop t={t} at={at} style={{ fontSize: size, fontWeight: 900, fontStretch: '108%', letterSpacing: '-.02em', lineHeight: 1.05, color, textShadow: SHADOW, marginBottom: 18, textWrap: 'balance' } as React.CSSProperties}>{children}</Pop>
);
const Sub: React.FC<{ t: number; at: number; children: React.ReactNode; size?: number; color?: string }> = ({ t, at, children, size = 44, color = C.muted }) => (
  <Pop t={t} at={at} style={{ fontSize: size, fontWeight: 650 as any, lineHeight: 1.2, color, textShadow: SHADOW, marginBottom: 14, textWrap: 'balance' } as React.CSSProperties}>{children}</Pop>
);
const Tag: React.FC<{ amount: string; struck?: number; color?: string; size?: number }> = ({ amount, struck = 0, color = C.signal, size = 120 }) => (
  <div style={{ display: 'inline-block', position: 'relative', background: color, color: '#11161b', borderRadius: 20, padding: `${size * 0.08}px ${size * 0.3}px ${size * 0.02}px ${size * 0.42}px`, fontSize: size, fontWeight: 900, fontStretch: '108%', letterSpacing: '-.03em', fontVariantNumeric: 'tabular-nums', boxShadow: '0 16px 50px rgba(0,0,0,.5)', opacity: 1 - struck * 0.45 }}>
    <div style={{ ...abs, left: size * 0.14, top: '50%', width: size * 0.15, height: size * 0.15, marginTop: -size * 0.075, borderRadius: size, background: '#0b1217' }} />
    {amount}
    {struck > 0 ? <div style={{ ...abs, left: '6%', top: '50%', height: size * 0.07, width: `${88 * struck}%`, background: C.lose, rotate: '-7deg', borderRadius: 9 }} /> : null}
  </div>
);

/* ------------------------------------------------------------------ subtitles: a sentence is shown a part at a time
   Each page is laid out whole (so nothing moves), but a word only appears on its own spoken onset: one or two new words
   at a time, never a full line ahead of the voice (edit pass 22 Dec; was: the whole page dimmed in at once). */
const hue = (w: string) => (/\d/.test(w) || /^(kr\.|kroner|procent)[.,]?$/.test(w) ? C.signal : /^før[.,]?$/i.test(w) ? C.signal : '#fff');
const PAGES = (() => {
  const out: Record<string, { s: number; e: number; words: typeof WORDS }[]> = {};
  for (const l of LINES) {
    const ws = WORDS.filter((w) => w.key === l.key); const pages: (typeof WORDS)[] = [[]]; let len = 0;
    ws.forEach((w, i) => {
      const cur = pages[pages.length - 1]; const rest = ws.slice(i).reduce((a, x) => a + x.w.length + 1, 0);
      const prev = cur[cur.length - 1]?.w ?? '';
      if (cur.length && (len + w.w.length > 46 || (len > 22 && /[,:]$/.test(prev) && rest > 14))) { pages.push([]); len = 0; }
      pages[pages.length - 1].push(w); len += w.w.length + 1;
    });
    out[l.key] = pages.map((p, i) => ({ s: i ? p[0].s - 0.06 : l.start - 0.08, e: 0, words: p }));
    out[l.key].forEach((p, i, a) => { p.e = a[i + 1]?.s ?? l.end + 0.9; });
  }
  return out;
})();
/* Lines whose words an overlay already carries on screen, on their spoken words and at least as big: no caption for them,
   so the same sentence is never on screen twice and the eye has one thing to read (video-craft 6.1-6.2: one focus at a
   time; "keep captions off if a title replaces them"). Muted viewers still read every word, in the overlay. The hook's
   stake line goes too: its seconds are the match cut through her phone into the slip, and the slip itself reads
   "KONTROLAFGIFT 1.000 kr." (never text over the phone or the slip). Empty this set to bring every caption back. */
const CAPTION_OFF = new Set([
  'c1_1', 'c1_3',                                   // hook title; the match cut (phone -> slip)
  'c2_2', 'c2_3', 'c2_4', 'c2_5',                   // rule quote; "Ikke når ..." / "Ikke mens ..." / "FØR"
  'c3_1', 'c3_2', 'c3_3', 'c3_16', 'c3_17', 'c3_24',   // slips3 heading; the board's reason; "Ændrede ikke udfaldet"
  'c4_4', 'c4_5', 'c4_16',                          // late4 rows; tips4 list
  'c6_4', 'c6_8',                                   // after6; fyn6 (match cut through her dead phone)
  'c8_1', 'c8_4', 'c8_8', 'c8_9',                   // pendlerkort heading, 14 days, the exp8 rows
  'c10_1', 'c10_2', 'c10_3b', 'c10_4', 'c10_5', 'c10_7', 'c10_8', 'c10_9', 'c10_10', 'c10_14', 'c10_15', 'c10_16', 'c10_17', 'c10_21',
  'c11_6',                                          // the end card says it
]);
const Captions: React.FC<{ t: number }> = ({ t }) => {
  const i = LINES.findIndex((l, n) => t >= l.start - 0.08 && t < (LINES[n + 1]?.start ?? 999) - 0.08);
  if (i < 0 || CAPTION_OFF.has(LINES[i].key)) return null;
  /* not over the three panels (1 Jan 2027): their phones reach down to the subtitles, and the yellow box above them says the
     same words; the subtitle before them is gone when they come in */
  if (shotAt(t).id.startsWith('tri')) return null;
  const tri = SHOTS.find((x) => x.id.startsWith('tri') && x.start > t)?.start ?? 999;
  const page = PAGES[LINES[i].key].find((p) => t >= p.s && t < p.e); if (!page) return null;
  const o = clamp((Math.min(tri, page.e, (LINES[i + 1]?.start ?? 999) - 0.08, LINES[i].end + 0.4) - t) / 0.1);   // gone before a chapter card comes in
  return (
    <div style={{ ...abs, left: 150, right: 150, bottom: 122, textAlign: 'center', fontSize: 60, fontWeight: 800, fontStretch: '106%', lineHeight: 1.14, letterSpacing: '-.016em', textShadow: SHADOW, opacity: o }}>
      {page.words.map((w, n) => { const k = seg(t, w.s - 0.05, w.s + 0.07); return <span key={n} style={{ display: 'inline-block', opacity: k, translate: `0 ${(1 - E.out(k)) * 6}px`, color: k > 0.5 ? hue(w.w) : '#fff', marginRight: '0.24em' }}>{w.w}</span>; })}
    </div>
  );
};

/* ------------------------------------------------------------------ top bar: chapter, rule, where it applies */
type Meta = { strip?: string; rule?: string };
const ALL = 'all', BUSONLY = 'bus';
const caseStrip = (sag: string, who = 'Movia · bus · 1.000 kr.') => `Sag ${sag} · ${who}`;
const META: Record<string, Meta> = {
  hook: { strip: 'Eksemplet: Movia · bus · 1.000 kr.' }, tr1: { strip: ALL, rule: '2.4.3' }, me1: { strip: ALL, rule: '2.4.3' }, tri1: { strip: ALL, rule: '2.4.3' },
  rule2: { strip: ALL, rule: '2.4.3' }, no2a: { strip: ALL, rule: '2.4.3' }, no2b: { strip: ALL, rule: '2.4.3' }, yes2: { strip: ALL, rule: '2.4.3' }, log2: { strip: ALL },
  slips3: { strip: 'De fire sager: Movia · bus · 1.000 kr.' }, caseA: { strip: caseStrip('25-0294') }, caseB: { strip: caseStrip('25-0352') }, caseC: { strip: caseStrip('25-0411') }, case1: { strip: caseStrip('25-0411') }, caseD: { strip: caseStrip('26-0192') },
  why3: { strip: ALL, rule: '2.4.3' }, slow3: { strip: 'Bl.a. sag 26-0119 og 25-0489' },
  kort4: { strip: ALL, rule: '2.4.3' }, late4: { strip: 'Gælder, når kortlæseren sidder inde i køretøjet', rule: '2.4.3' }, won4: { strip: caseStrip('26-0012') }, lost4: { strip: caseStrip('25-0081') }, tips4: { strip: BUSONLY },
  buy5: { strip: ALL, rule: '2.4.2' }, tri5: { strip: ALL, rule: '2.4.2' }, land5: { strip: ALL, rule: '2.4.2' },
  dead6: { strip: ALL, rule: '2.7.1' }, tri6: { strip: ALL, rule: '2.7.1' }, after6: { strip: ALL, rule: '2.6' }, fyn6: { strip: 'Sag 25-0405 · FynBus · bus · 1.000 kr.' },
  zone7: { strip: ALL, rule: '2.4.1' }, tri7: { strip: ALL, rule: '2.4.1' }, add7: { strip: ALL, rule: '2.4' },
  pend8: { strip: ALL, rule: '2.7.5' }, tri8: { strip: ALL, rule: '2.7.5' }, cal8: { strip: ALL, rule: '2.7.5' }, glemt8: { strip: 'Kun i DSB’s tog · kræver tilmelding', rule: '2.7.5' }, exp8: { strip: ALL, rule: '2.7.5' },
  route10: { strip: ALL, rule: '16' }, tri10: { strip: ALL, rule: '16' }, form10: { strip: ALL, rule: '16' }, write10: { strip: ALL }, reason10: { strip: ALL },
  movia10: { strip: 'Kun Movia · klager til selskabet i 2025' }, dsb10: { strip: 'Kun DSB · klager til selskabet i 2025' }, fee10: { strip: ALL }, gaeld10: { strip: ALL, rule: '2.7.6' },
  tri11: { strip: ALL, rule: '2.4.3' }, bus11: { strip: 'Eksemplet: Movia · bus · 1.000 kr.' },
};
for (const f of ['field3', 'field4', 'field5', 'field6', 'field7', 'field8', 'field10']) META[f] = { strip: '253 af Ankenævnets afgørelser · aug. 2025 til okt. 2026' };   // shorter: the long one ran into the field heading
const MODES = ['BUS', 'TOG', 'METRO', 'LETBANE'];
const Strip: React.FC<{ t: number; id: string; start: number }> = ({ t, id, start }) => {
  const m = META[id]?.strip; if (!m || m === ALL || m === BUSONLY) return null;   // less text over the picture (Mads 6 Dec)
  // the same strip on the shot before (one case told over two shots, the field of 253 shot after shot): it stays, no
  // new fade; a new strip fades in from nothing (was: popped in at 40 %)
  const si = SHOTS.findIndex((x) => x.id === id); const same = si > 0 && META[SHOTS[si - 1].id]?.strip === m;
  const k = same ? 1 : ap(t, start + 0.05, 0.3);
  const pills = m === ALL || m === BUSONLY;
  return (
    <div style={{ ...abs, right: 56, top: 44, display: 'flex', alignItems: 'center', gap: 12, padding: '10px 16px 10px 20px', borderRadius: 16, background: FACE, border: EDGE, opacity: k, whiteSpace: 'nowrap' }}>
      {pills ? (
        <>
          <span style={{ fontSize: 26, fontWeight: 800, letterSpacing: '.1em', color: C.muted, marginRight: 4 }}>{m === ALL ? 'GÆLDER OVERALT' : 'GÆLDER'}</span>
          {MODES.map((n, i) => { const on = m === ALL || i === 0; const kk = on ? ap(t, start + 0.1 + i * 0.07, 0.2) : 0; return <span key={n} style={{ fontSize: 27, fontWeight: 900, letterSpacing: '.06em', padding: '6px 13px 4px', borderRadius: 9, background: on ? C.signal : 'rgba(255,255,255,.08)', color: on ? '#11161b' : 'rgba(255,255,255,.3)', scale: String(1 + 0.12 * Math.sin(kk * Math.PI)) }}>{n}</span>; })}
        </>
      ) : <span style={{ fontSize: 29, fontWeight: 750 as any, color: '#fff' }}>{m}</span>}
    </div>
  );
};
const ChapterChip: React.FC<{ t: number; id: string }> = ({ t, id }) => {
  const ch = [...CHAPTERS].reverse().find((c) => t >= c.card) ?? CHAPTERS[0];
  const rule = META[id]?.rule;
  return (
    <>
      <div style={{ ...abs, left: 56, top: 46, display: 'flex', alignItems: 'center', gap: 16 }}>
        <div style={{ fontSize: 30, fontWeight: 900, color: '#11161b', background: C.signal, borderRadius: 8, padding: '7px 15px 5px', fontVariantNumeric: 'tabular-nums' }}>{ch.n}</div>
        <div style={{ fontSize: 31, fontWeight: 750 as any, letterSpacing: '.09em', textTransform: 'uppercase', textShadow: SHADOW }}>{ch.title.replace(/"/g, '').replace(': den skal være modtaget', '')}</div>
      </div>
      {false && rule ? <div style={{ ...abs, left: 56, top: 108, padding: '7px 16px 6px', borderRadius: 10, background: FACE, border: EDGE, fontSize: 26, fontWeight: 700, whiteSpace: 'nowrap' }}><span style={{ color: C.muted }}>Rejsereglerne </span><span style={{ color: C.signal }}>pkt. {rule}</span></div> : null}
    </>
  );
};
/* the card between two chapters, with the question the chapter answers (review 22 Dec B7: a hand-over, no voice change) */
const CARD_Q: Record<number, string> = {
  2: 'Hvornår er det for sent?', 3: 'Hvor lidt skal der til?', 4: 'Gælder det også med Basiskort?',
  5: 'Og hvis du køber billetten på telefonen?', 6: 'Hvad hvis telefonen dør?', 7: 'Hvad hvis billetten mangler en zone?',
  8: 'Og hvis du ikke kunne vise dit pendlerkort?', 9: 'Hvad koster en kontrolafgift?', 10: 'Og hvad er chancen?',
  11: 'Hvad skal du huske?',
};
const ChapterCard: React.FC<{ t: number; id: string; start: number; end: number }> = ({ t, id, start, end }) => {
  const n = Number(id.replace('card', '')); const ch = CHAPTERS.find((c) => c.n === n)!;
  const k = ap(t, start, 0.3) * (1 - seg(t, end - 0.25, end));
  return (
    <AbsoluteFill style={{ background: `rgba(6,9,12,${0.94 * k})`, alignItems: 'center', justifyContent: 'center', flexDirection: 'row', gap: 44 }}>
      <div style={{ fontSize: 240, fontWeight: 900, color: C.signal, opacity: k, translate: `${(1 - k) * -60}px 0`, fontVariantNumeric: 'tabular-nums', lineHeight: 1 }}>{n}</div>
      <div style={{ opacity: k, translate: `${(1 - k) * 60}px 0`, maxWidth: 1100 }}>
        <div style={{ fontSize: 30, fontWeight: 800, letterSpacing: '.2em', color: C.muted }}>KAPITEL {n} AF 11</div>
        <div style={{ fontSize: 104, fontWeight: 900, fontStretch: '108%', letterSpacing: '-.02em', lineHeight: 1.04 }}>{ch.title.replace(/"/g, '”').replace('”før”', '“før”')}</div>
        {CARD_Q[n] ? <div style={{ fontSize: 46, fontWeight: 700, color: C.signal, marginTop: 18, opacity: ap(t, start + 0.25, 0.3) }}>{CARD_Q[n]}</div> : null}
      </div>
    </AbsoluteFill>
  );
};

/* ------------------------------------------------------------------ three panels: the same rule everywhere */
const BANNER: Record<string, [string, string]> = {
  tri1: ['SAMME REGEL OVERALT', 'Check ind i appen, før du stiger på'], tri5: ['SAMME REGEL OVERALT', 'Billetten skal være modtaget, før du stiger på'],
  tri6: ['SAMME REGEL OVERALT', 'Død telefon giver også en kontrolafgift'], tri7: ['SAMME REGEL OVERALT', 'Billetten skal gælde i alle zoner på turen'],
  tri8: ['SAMME REGEL HOS ALLE SELSKABER', '125 kr., hvis du sender en kopi inden 14 dage'], tri10: ['SAMME KLAGEVEJ OVERALT', 'Først selskabet, så Ankenævnet'],
  tri11: ['PÅ PERRONEN ELLER VED STOPPESTEDET', 'Check ind · vent på fluebenet · stig på'],
};
const Tri: React.FC<{ t: number; id: string; start: number; fade?: number }> = ({ t, id, start, fade = 0 }) => {
  const b = BANNER[id]; const w = (1920 - 12) / 3;
  return (
    <>
      {['BUS', 'TOG', 'METRO'].map((n, i) => (
        <div key={n} style={{ ...abs, left: i * (w + 6), width: w, top: 168, textAlign: 'center', opacity: ap(t, start + 0.05 + i * 0.08) }}>
          <span style={{ fontSize: 44, fontWeight: 900, letterSpacing: '.12em', padding: '8px 26px 5px', borderRadius: 12, background: FACE, border: `3px solid ${C.signal}`, color: '#fff' }}>{n}</span>
        </div>
      ))}
      <div style={{ ...abs, left: 0, right: 0, top: 258, textAlign: 'center', opacity: ap(t, start + 0.3) * (1 - fade), translate: `0 ${(1 - ap(t, start + 0.3)) * 20}px` }}>
        <div style={{ display: 'inline-block', background: C.signal, color: '#11161b', borderRadius: 18, padding: '12px 40px 10px', boxShadow: '0 16px 50px rgba(0,0,0,.55)' }}>
          <div style={{ fontSize: 25, fontWeight: 900, letterSpacing: '.18em' }}>{b[0]}</div>
          <div style={{ fontSize: 50, fontWeight: 900, fontStretch: '106%', letterSpacing: '-.01em', lineHeight: 1.1 }}>{id === 'tri11' ? (
            /* the box is laid out whole from the start; each step comes in on its spoken word (Check, Vent, Stig) */
            b[1].split(' · ').map((x, i) => { const k = ap(t, [WT('c11_2', 'Check'), WT('c11_3', 'Vent'), WT('c11_4', 'Stig')][i] - 0.08, 0.35);
              return <span key={i} style={{ opacity: k }}>{i ? <span style={{ opacity: 0.55 }}> · </span> : null}{x}</span>; })
          ) : b[1]}</div>
        </div>
      </div>
    </>
  );
};

/* ------------------------------------------------------------------ the stopwatch (chapter 3)
   Counts whole seconds from a logged moment to the check-in. Two different clocks exist in the decisions:
   from when the bus left the stop (25-0294, 25-0352, 25-0411) and from when the inspector boarded (26-0192). */
const Stopwatch: React.FC<{ t: number; go: number; stop: number; n: number; from: string; a: string; b: string; why: string; stamp: number; at: number; low?: boolean }> = ({ t, go, stop, n, from, a, b, why, stamp, at, low }) => {
  const k = seg(t, go, stop); const v = t < go ? 0 : Math.min(n, Math.floor(k * n + (k >= 1 ? 0.5 : 0)));
  const R = 150, done = t >= stop; const ang = (t < go ? 0 : done ? n : k * n) / 60 * 360;
  const o = ap(t, at + 0.15);
  const tag = <Pop t={t} at={at + 0.5} keep={low} /* its room is there from the start, so the clock under it doesn't jump down (2 Jan 2027) */ style={{ marginTop: low ? 0 : 14, marginBottom: low ? 14 : 0, display: 'inline-block', background: FACE, border: EDGE, borderRadius: 14, padding: '9px 18px 7px', fontSize: 31, fontWeight: 700, whiteSpace: 'nowrap' }}>{why}</Pop>;
  return (   /* low: the man of the case sits behind the usual place, so the panel stands under his face and the tag on top of it (1 Jan 2027) */
    <div style={{ ...abs, left: 64, top: low ? 376 : 176, width: 560, opacity: o, translate: `${(1 - o) * -40}px 0` }}>
      {low ? tag : null}
      <Panel style={{ padding: '22px 26px 24px' }} tone={done ? C.lose : undefined}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 26 }}>
          <svg width={2 * R + 20} height={2 * R + 20} viewBox={`${-R - 10} ${-R - 10} ${2 * R + 20} ${2 * R + 20}`} style={{ flex: 'none', width: 250, height: 250 }}>
            <circle r={R} fill="#0b1217" stroke="rgba(255,255,255,.2)" strokeWidth={6} />
            {Array.from({ length: 60 }, (_, i) => <line key={i} x1={0} y1={-R + 10} x2={0} y2={-R + (i % 5 ? 20 : 32)} stroke={i % 5 ? 'rgba(255,255,255,.3)' : '#fff'} strokeWidth={i % 5 ? 3 : 6} transform={`rotate(${i * 6})`} />)}
            <path d={`M0 ${-R + 46} A ${R - 46} ${R - 46} 0 ${ang > 180 ? 1 : 0} 1 ${Math.sin(ang * Math.PI / 180) * (R - 46)} ${-Math.cos(ang * Math.PI / 180) * (R - 46)}`} fill="none" stroke={done ? C.lose : C.signal} strokeWidth={16} strokeLinecap="round" />
            <line x1={0} y1={14} x2={0} y2={-R + 30} stroke={done ? C.lose : C.signal} strokeWidth={7} strokeLinecap="round" transform={`rotate(${ang})`} />
            <circle r={11} fill="#fff" />
          </svg>
          <div>
            <div style={{ fontSize: 150, fontWeight: 900, lineHeight: 0.92, fontVariantNumeric: 'tabular-nums', color: done ? C.lose : C.signal, scale: String(1 + 0.1 * Math.max(0, Math.sin(seg(t, stop, stop + 0.36) * Math.PI))), transformOrigin: 'left center' }}>{v}</div>
            <div style={{ fontSize: 30, fontWeight: 800, letterSpacing: '.06em' }}>SEKUNDER</div>
          </div>
        </div>
        <div style={{ fontSize: 29, fontWeight: 700, color: C.muted, marginTop: 12 }}>{from}</div>
        <div style={{ fontSize: 30, fontWeight: 700, marginTop: 8, fontVariantNumeric: 'tabular-nums' }}><span style={{ color: C.muted }}>{a.split('|')[0]} </span>{a.split('|')[1]}<span style={{ color: C.muted }}> · Check-in </span><span style={{ color: done ? C.lose : '#fff' }}>{done ? b : '··:··:··'}</span></div>
      </Panel>
      {low ? null : tag}
      <Stamp t={t} at={stamp} label="FASTHOLDT" color={C.lose} x={low ? 604 : 10} y={low ? 262 : 520} size={74} />{/* beside the panel, so the times stay readable (2 Jan 2027; it lay over them) */}
    </div>
  );
};

/* ------------------------------------------------------------------ headings over the field of 253 */
type FLine = { at: number; big?: string; text: string; color?: string; small?: boolean };
/* The heading box over the field: it fades in with its first line, keeps its width from the start (every line is laid
   out, unseen) and opens a slot smoothly for each later line (Grow), so it never jumps. A number comes in first, calm (a
   small rise and settle, no pop); its words follow 4 frames later from the left (stagger, video-craft 3.6). */
const FieldHead: React.FC<{ t: number; lines: FLine[] }> = ({ t, lines }) => (
  <>
    <div style={{ ...abs, left: 0, right: 0, top: 118, textAlign: 'center' }}><div style={{ display: 'inline-block', background: 'rgba(8,12,16,.72)', borderRadius: 20, padding: '10px 34px 10px', opacity: ap(t, lines[0].at) }}>
      {lines.map((l, i) => {
        const kn = ap(t, l.at, 0.42), kt = ap(t, l.at + (l.big ? 4 / FPS : 0), 0.36);
        const line = (
          <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'baseline', gap: 22, paddingBottom: l.small ? 2 : 4, textShadow: SHADOW }}>
            {l.big ? <span style={{ fontSize: l.small ? 44 : 84, fontWeight: 900, fontStretch: '108%', letterSpacing: '-.03em', color: l.color ?? C.signal, fontVariantNumeric: 'tabular-nums', lineHeight: 1, opacity: kn, translate: `0 ${(1 - kn) * 14}px`, scale: String(lerp(0.94, 1, kn)), transformOrigin: 'center bottom' }}>{l.big}</span> : null}
            <span style={{ fontSize: l.small ? 28 : 38, fontWeight: l.small ? 650 as any : 800, color: l.big ? '#fff' : l.color ?? '#fff', opacity: kt, translate: `${(1 - kt) * -12}px 0` }}>{l.text}</span>
          </div>);
        return i ? <Grow key={i} t={t} at={l.at}>{line}</Grow> : <div key={i}>{line}</div>;
      })}
    </div></div>
    {/* the key sits at the right edge, mid-height: at the bottom it ran into long subtitle lines (22 Dec) */}
    <div style={{ ...abs, right: 40, top: 470, display: 'flex', flexDirection: 'column', gap: 10, fontSize: 21, fontWeight: 700, background: FACE, border: EDGE, borderRadius: 10, padding: '6px 14px 5px', opacity: .85 }}>
      {[[C.lose, 'afgiften blev stående'], ['#ffab2e', 'sat ned'], [C.win, 'annulleret']].map(([c, n]) => <span key={n} style={{ display: 'flex', alignItems: 'center', gap: 9 }}><span style={{ width: 18, height: 18, borderRadius: 18, background: c }} />{n}</span>)}
    </div>
  </>
);

/* ------------------------------------------------------------------ chapter 7: the zones */
const Zones: React.FC<{ t: number; lit: number; far: number; add?: number; compact?: boolean; show?: number }> = ({ t, lit, far, add = 1e9, compact = false, show }) => {
  /* A map with one example trip: home in zone A, work in zone D, a ticket for three zones. Made-up zones, so no real fare is claimed. */
  const farK = ap(t, far), addK = ap(t, add); const go = ap(t, lit, 2.2);
  const Z = [
    { n: 'A', pts: '40,250 150,70 400,50 470,210 390,400 140,430', lx: 250, ly: 150 },
    { n: 'B', pts: '400,50 700,30 800,190 720,380 470,210', lx: 610, ly: 130 },
    { n: 'C', pts: '470,210 720,380 800,190 1080,230 1100,440 800,500 390,400', lx: 800, ly: 420 },
    { n: 'D', pts: '800,190 700,30 1120,20 1420,120 1440,380 1100,440 1080,230', lx: 1230, ly: 130 },
  ];
  const route: [number, number][] = [[210, 290], [430, 240], [620, 230], [830, 330], [1010, 320], [1260, 270]];
  const len = route.slice(1).map((p, i) => Math.hypot(p[0] - route[i][0], p[1] - route[i][1])); const total = len.reduce((a, b) => a + b, 0);
  const at = (k: number): [number, number] => { let d = k * total; for (let i = 0; i < len.length; i++) { if (d <= len[i]) return [route[i][0] + (route[i + 1][0] - route[i][0]) * d / len[i], route[i][1] + (route[i + 1][1] - route[i][1]) * d / len[i]]; d -= len[i]; } return route[route.length - 1]; };
  const sh = show ?? lit - 0.6;   // the map comes in with its sentence (zone7: "Billetten skal gælde ..."), the zones light later
  const bus = at(go); const path = 'M' + route.map((p) => p.join(',')).join(' L');
  const dCol = addK > 0.5 ? C.win : farK > 0.5 ? C.lose : '#8d99a3';
  return (
    <div style={compact ? { ...abs, left: 60, top: 150, width: 1500, scale: '0.8', transformOrigin: 'top left' } : { ...abs, left: 210, top: 150, width: 1500 }}>
      <div style={{ ...abs, left: 6, right: 20, top: -18, height: 606, borderRadius: 26, background: 'rgba(8,12,16,.72)', opacity: ap(t, sh) }} />   {/* a plate: the small words on the map were hard to read on the picture (1 Jan 2027) */}
      <div style={{ position: 'relative' }}>
      <Sub t={t} at={sh + 0.1} size={40} color="#fff"><span style={{ display: 'block', textAlign: 'center', marginBottom: 8 }}>Eksempel: fra hjem til arbejde gennem fire zoner. Billetten gælder til tre.</span></Sub>
      <svg width={1500} height={540} viewBox="0 0 1500 540" style={{ display: 'block', opacity: ap(t, sh), overflow: 'visible' }}>
        {Z.map((z, i) => {
          const on = i < 3 ? ap(t, lit + i * 0.55) : 0; const col = i < 3 ? (on > 0.5 ? C.win : '#8d99a3') : dCol;
          return (
            <g key={z.n}>
              <polygon points={z.pts} fill={col} fillOpacity={i < 3 ? 0.1 + 0.16 * on : 0.1 + 0.2 * Math.max(farK, addK)} stroke={col} strokeWidth={5} strokeLinejoin="round" />
              <text x={z.lx} y={z.ly} fontSize={46} fontWeight={900} fill="#fff" textAnchor="middle">Zone {z.n}</text>
              <text x={z.lx} y={z.ly + 42} fontSize={34} fontWeight={800} fill={col === C.win ? '#7ff0b0' : col === C.lose ? '#ffb3aa' : col} stroke="#0b1217" strokeWidth={6} strokeLinejoin="round" paintOrder="stroke" textAnchor="middle">{i < 3 ? (on > 0.5 ? 'på billetten' : '') : addK > 0.5 ? 'tilkøb købt i tide' : farK > 0.5 ? 'ikke på billetten' : ''}</text>
            </g>);
        })}
        <path d={path} fill="none" stroke="rgba(255,255,255,.3)" strokeWidth={10} strokeLinecap="round" strokeLinejoin="round" strokeDasharray="2 22" />
        <path d={path} fill="none" stroke={C.signal} strokeWidth={10} strokeLinecap="round" strokeLinejoin="round" pathLength={1} strokeDasharray={`${go} 1`} />
        {route.slice(1, -1).map((p, i) => <circle key={i} cx={p[0]} cy={p[1]} r={9} fill="#11161b" stroke="#fff" strokeWidth={4} />)}
        {[[route[0], 'Hjem'], [route[route.length - 1], 'Arbejde']].map(([p, n]: any) => (
          <g key={n}><circle cx={p[0]} cy={p[1]} r={20} fill="#fff" stroke={C.signal} strokeWidth={8} /><rect x={p[0] - 74} y={p[1] + 34} width={148} height={44} rx={10} fill="#0b1217" /><text x={p[0]} y={p[1] + 66} fontSize={30} fontWeight={800} fill="#fff" textAnchor="middle">{n}</text></g>))}
        <g transform={`translate(${bus[0]},${bus[1]})`} opacity={ap(t, lit)}><rect x={-34} y={-22} width={68} height={38} rx={9} fill={C.signal} stroke="#11161b" strokeWidth={4} /><rect x={-26} y={-15} width={52} height={14} rx={3} fill="#11161b" /><circle cx={-18} cy={18} r={7} fill="#11161b" /><circle cx={18} cy={18} r={7} fill="#11161b" /></g>
        {farK > 0.5 && addK < 0.5 ? <g opacity={farK}><rect x={1090} y={300} width={330} height={62} rx={14} fill={C.lose} /><text x={1255} y={343} fontSize={34} fontWeight={900} fill="#fff" textAnchor="middle">Kontrolafgift her</text></g> : null}
      </svg></div>
    </div>
  );
};

/* ------------------------------------------------------------------ what each shot shows */
const Shot: React.FC<{ t: number; id: string; start: number; end: number }> = ({ t, id, start, end }) => {
  const s0 = start + 0.2;
  switch (id) {
    case 'hook': return (
      <>
        <Pop t={t} at={WT('c1_1', 'Du') - 0.1} out={CUE.slip1 - 1.1} style={{ ...abs, left: 0, right: 0, top: 150, textAlign: 'center', fontSize: 64, fontWeight: 900, textShadow: SHADOW }}>Du stiger på bussen</Pop>
        {/* gone (3.93 s) before the push into her phone starts (slip1 - 0.9): the match cut runs on a clean picture */}
        {/* the fine itself is the 3D slip on the desk (Blender); no second, drawn one on top (Mads 6 Dec) */}
      </>);
    case 'tr1': case 'me1': return <div style={{ ...abs, left: 0, right: 0, top: 118,   /* clear of the phone's top edge (~226) */ textAlign: 'center', fontSize: 64, fontWeight: 900, textShadow: SHADOW, opacity: ap(t, start, 0.15) }}>{id === 'tr1' ? 'Du stiger på toget' : 'Du stiger på metroen'}</div>;
    case 'tri1': {
      const a = ap(t, CUE.agenda, 0.4);
      return (
        <>
          <Tri t={t} id={id} start={start} fade={a} />
          <AbsoluteFill style={{ background: `rgba(6,9,12,${0.72 * a})` }} />
          <div style={{ ...abs, left: 70, right: 70, top: 262, display: 'flex', gap: 24 }}>   {/* above the phones in the panes (they start at ~425) */}
            {[['1', 'Reglen', CUE.agenda + 0.15], ['2', 'De rigtige sager', CUE.ag2], ['3', 'Hvad du kan gøre', CUE.ag3]].map(([n, txt, at]) => (
              <Pop key={n as string} t={t} at={at as number} keep style={{ flex: 1 }}><Panel style={{ height: 120, display: 'flex', alignItems: 'center', gap: 24 }}><div style={{ fontSize: 84, fontWeight: 900, color: C.signal, lineHeight: 1 }}>{n}</div><div style={{ fontSize: 46, fontWeight: 900, lineHeight: 1.05 }}>{txt}</div></Panel></Pop>
            ))}
          </div>
        </>);
    }
    case 'rule2': return (
      <div style={{ ...abs, left: 70, width: 1320, top: 210 }}>
        <Pop t={t} at={s0}><Panel style={{ padding: '38px 50px 44px' }}>
          <div style={{ fontSize: 29, fontWeight: 800, letterSpacing: '.09em', color: C.muted, whiteSpace: 'nowrap' }}>FÆLLES LANDSDÆKKENDE REJSEREGLER · GÆLDER FRA 1. JAN. 2027</div>
          <div style={{ fontSize: 60, fontWeight: 900, color: C.signal, margin: '10px 0 18px' }}>Punkt 2.4.3</div>
          <div style={{ fontSize: 58, fontWeight: 750 as any, lineHeight: 1.22, opacity: 0.35 + 0.65 * ap(t, LINES.find((l) => l.key === 'c2_2')!.start) }}>
            “Det er kundens ansvar, at check-ind i apps er gennemført <span style={{ background: ap(t, LINES.find((l) => l.key === 'c2_2')!.end - 0.9) > 0.5 ? C.signal : 'transparent', color: ap(t, LINES.find((l) => l.key === 'c2_2')!.end - 0.9) > 0.5 ? '#11161b' : '#fff', borderRadius: 8, padding: '0 10px' }}>før påstigning</span> …”
          </div>
        </Panel></Pop>
      </div>);
    /* the words come with the voice ("Ikke ..."), the cross on the word that decides it: they were up for only 0.5 s */
    case 'no2a': return <div style={{ ...abs, left: 90, top: 210 }}><Row t={t} at={LS('c2_3')} markAt={CUE.x2a} size={64}>Ikke når du har sat dig</Row></div>;
    case 'no2b': return <div style={{ ...abs, left: 90, top: 210 }}><Row t={t} at={LS('c2_4')} markAt={CUE.x2b} size={64}>Ikke mens bussen kører</Row></div>;
    case 'yes2': return <div style={{ ...abs, left: 90, top: 210 }}><Row t={t} at={CUE.ok2} ok size={110} color={C.signal}>FØR</Row></div>;
    case 'log2': {
      // while the phone, the bus and the inspector are on screen: three small chips in the top band (they cover nothing);
      // on the empty stage (logLine) they become the big stack, side by side with the line through the seconds
      const al = ap(t, CUE.logLine, 0.6), sw = ap(t, CUE.logLine - 0.5, 0.35);
      const rows: [string, string, number, number][] = [['Appen', 'dit check-in', CUE.log1, 0], ['Bussen', 'forlod stoppestedet', CUE.log2, 1], ['Kontrolløren', 'steg selv på', CUE.log3, 2]];
      const clock = (sz: number) => <svg width={sz} height={sz} viewBox="0 0 24 24" fill="none" stroke={C.signal} strokeWidth={2.4} strokeLinecap="round"><circle cx={12} cy={12} r={9} /><path d="M12 7v5l3.2 2" /></svg>;
      return (<>
        <div style={{ ...abs, left: 60, top: 104, display: 'flex', gap: 18, opacity: 1 - sw }}>
          {rows.map(([who, , at]) => (
            <Pop key={who} t={t} at={at}><Panel style={{ display: 'flex', alignItems: 'center', gap: 14, padding: '10px 22px' }}>{clock(40)}<div style={{ fontSize: 36, fontWeight: 900 }}>{who}</div><div style={{ fontSize: 34, fontWeight: 800, fontVariantNumeric: 'tabular-nums', color: C.signal }}>kl. tt:mm:<span style={{ color: '#fff' }}>ss</span></div></Panel></Pop>
          ))}
        </div>
        <div style={{ opacity: sw }}>
        <Mid top={200} w={1300}>
          <Head t={t} at={CUE.logLine - 0.5} size={70}>Det bliver målt på sekundet</Head>
          <div style={{ position: 'relative' }}>
            {rows.map(([who, what, at, i]) => (
              <div key={who} style={{ marginBottom: 16, translate: `${(1 - al) * (i - 1) * 46}px 0` }}>
                <Panel style={{ display: 'flex', alignItems: 'center', gap: 28, padding: '18px 30px' }}>
                  {clock(62)}
                  <div style={{ fontSize: 50, fontWeight: 900, width: 380 }}>{who}</div>
                  <div style={{ fontSize: 40, fontWeight: 650 as any, color: C.muted, flex: 1 }}>{what}</div>
                  <div style={{ fontSize: 50, fontWeight: 800, fontVariantNumeric: 'tabular-nums', color: C.signal }}>kl. tt:mm:<span style={{ color: '#fff' }}>ss</span></div>
                </Panel>
              </div>
            ))}
            <div style={{ ...abs, right: 96, top: -8, bottom: 8, width: 6, borderRadius: 6, background: C.signal, opacity: al, scale: `1 ${al}`, boxShadow: `0 0 24px ${C.signal}` }} />
          </div>
          <Sub t={t} at={CUE.logLine + 0.3} size={38}>Ved en klage bliver tidspunkterne lagt ved siden af hinanden.</Sub>
        </Mid>
        </div>
      </>);
    }
    case 'slips3': return (
      <Mid top={150} w={1500}>
        <Head t={t} at={s0} size={74}>Hvor lidt skal der til?</Head>
        <Sub t={t} at={LINES.find((l) => l.key === 'c3_2')!.start} size={44} color="#fff">4 afgørelser fra Ankenævnet for Bus, Tog og Metro</Sub>
        <Sub t={t} at={LINES.find((l) => l.key === 'c3_3')!.start} size={44} color={C.signal}>Alle fire: Movias busser · 1.000 kr.</Sub>
      </Mid>);
    case 'caseA': return <Stopwatch t={t} at={start} go={CUE.aGo} stop={CUE.aStop} n={41} from="efter, at bussen forlod stoppestedet" a="Bussen kørte|09:06:15" b="09:06:56" why="Talte i telefon med sin mor" stamp={CUE.aStamp} />;
    case 'caseB': return <Stopwatch t={t} at={start} go={CUE.bGo} stop={CUE.bStop} n={8} from="efter, at bussen forlod stoppestedet" a="Bussen kørte|13:38:23" b="13:38:31" why="16 år · vant til det fysiske kort" stamp={CUE.bStamp} />;
    // the Blender plate holds the bus 0.75 s longer so he can be seen running in (shots.py: go1 = hGo + 0.75)
    case 'case1': return <Stopwatch t={t} at={start} go={CUE.hGo + 0.75} stop={CUE.hStop + 0.75} n={4} from="efter, at bussen kørte" a="Bussen kørte|13:38:25" b="13:38:29" why="Løb for at nå bussen" stamp={CUE.hStamp} />;
    case 'caseC': return <Stopwatch t={t} at={start} go={CUE.cGo} stop={CUE.cStop} n={4} from="efter, at bussen kørte" a="Bussen kørte|13:38:25" b="13:38:29" why="Løb for at nå bussen" stamp={CUE.cStamp} />;
    case 'caseD': return (
      <>
        <Stopwatch t={t} at={start} go={CUE.dOn} stop={CUE.dStop} n={4} from="efter, at kontrolløren steg på" a="Kontrolløren steg på|15:25:51" b="15:25:55" why="Sad i bussen, da kontrolløren steg på" stamp={CUE.dStamp} low />
        <Pop t={t} at={LINES.find((l) => l.key === 'c3_14')!.start} style={{ ...abs, left: 648, top: 806, background: FACE, border: EDGE, borderRadius: 14, padding: '9px 18px 7px', fontSize: 31, fontWeight: 700 }}>Nævnet lagde kontrollørens notat til grund</Pop>
      </>);
    case 'why3': return (
      <Mid top={674} w={1400}>   {/* under the people: at the top it lay over their faces (1 Jan 2027) */}
        <Sub t={t} at={LS('c3_16')} size={32} color="#fff"><span style={{ letterSpacing: '.12em', fontWeight: 800 }}>NÆVNETS BEGRUNDELSE, HVER GANG (GENGIVET)</span></Sub>
        <Pop t={t} at={WT('c3_16', 'Checker') - 0.1}>   {/* on the quoted words, not 2 s ahead of them */}<Panel tone={C.signal} style={{ padding: '34px 46px' }}><div style={{ fontSize: 64, fontWeight: 850 as any, lineHeight: 1.18 }}>Checker du først ind <span style={{ color: C.signal }}>efter</span> påstigning, har du ikke gyldig billet.</div></Panel></Pop>
        <div style={{ height: 22 }} />
        <Row t={t} at={LS('c3_17')} mark={false} size={45}>Også selv om du er checket ind, når kontrollen når hen til dig.</Row>
      </Mid>);
    // 1 Jan 2027: the last one used to say Movia did not get its case reopened. 25-0353 WAS reopened and the board kept its decision;
    // it and 25-0127 fell because it was not proven that the fine was rightly issued ("ikke godtgjort")
    case 'field3': return <FieldHead t={t} lines={[
      { at: s0, text: 'Den mest almindelige grund til at tabe i Ankenævnet', small: true },
      { at: CUE.f63, big: '72 af 253', text: 'for sent check-in i appen' },
      { at: CUE.f62, big: '69', text: 'afgiften blev stående', color: C.lose, small: true },
      { at: CUE.f62 + 0.9, text: '3 annulleret: i 1 fejlede kortlæserne · i 2 var det ikke bevist, at afgiften var rigtig', color: C.win, small: true },
      { at: CUE.fMetro, big: '12', text: 'fra metroen', color: '#ff7a66', small: true },
    ]} />;
    case 'slow3': return <Right><Head t={t} at={WT('c3_23', 'appen') - 0.1} size={66}>“Appen var langsom”</Head><Head t={t} at={WT('c3_23', 'nettet') - 0.1} size={66}>“Nettet var langsomt”</Head><div style={{ height: 20 }} /><Row t={t} at={LS('c3_24')} markAt={CUE.x3} size={54}>Ændrede ikke udfaldet</Row></Right>;
    case 'kort4': return (   /* a band at the top: the card lands at y 396-693, x 633-1313 (the old right column ran over it) */
      <div style={{ ...abs, left: 110, top: 112 }}><Head t={t} at={WT('c4_1', 'Basiskort') - 0.1} size={72}>Basiskort</Head><Sub t={t} at={WT('c4_1', 'Basiskort') + 0.1} size={38}>Det fysiske kort (rejsekort.dk)</Sub><Row t={t} at={WT('c4_1', 'inden') - 0.1} ok size={44}>Check ind, inden rejsen starter</Row></div>);
    case 'cmp4': {
      const col = (left: boolean, at: number, h: string, s: string, ok: number) => (
        <div style={{ ...abs, left: left ? 40 : 1003, width: 877, top: 164 }}>
          <div style={{ height: 198 }}><Pop t={t} at={at}><Panel style={{ padding: '14px 26px 14px', boxSizing: 'border-box' }}>   {/* as low as its words: with both the same height, the left one lay over the second man's head (1 Jan 2027) */}<div style={{ fontSize: 27, fontWeight: 800, letterSpacing: '.14em', color: C.signal }}>{left ? 'I BUSSEN' : 'PÅ STATIONEN ELLER PERRONEN'}</div><div style={{ fontSize: 46, fontWeight: 900, lineHeight: 1.1, marginTop: 4 }}>{h}</div></Panel></Pop></div>
          <div style={{ height: 388 }} />
          <Pop t={t} at={ok}><div style={{ display: 'inline-flex', alignItems: 'center', gap: 18, background: FACE, border: `3px solid ${C.win}`, borderRadius: 16, padding: '12px 22px', fontSize: 40, fontWeight: 800 }}><Mark ok size={50} />{s}</div></Pop>
        </div>);
      return (
        <>
          <div style={{ ...abs, left: 957, top: 0, bottom: 190, width: 6, background: `linear-gradient(to bottom, ${C.signal} 85%, transparent)`, opacity: ap(t, start, 0.25) }} />   {/* stops above the subtitles */}
          <div style={{ ...abs, left: 0, right: 0, top: 100, textAlign: 'center', opacity: ap(t, s0) }}><span style={{ background: C.signal, color: '#11161b', fontSize: 34, fontWeight: 900, letterSpacing: '.16em', borderRadius: 12, padding: '9px 26px 6px' }}>HER ER FORSKELLEN</span></div>
          {col(true, s0, 'Kortlæseren sidder inde i bussen', 'Check ind med det samme', CUE.tap4a)}
          {col(false, LINES.find((l) => l.key === 'c4_3')!.start, 'Kortlæseren står på perronen, f.eks. i metroen', 'Check ind dér, før du stiger på', CUE.tap4b)}
        </>);
    }
    case 'late4': return <div style={{ ...abs, left: 60, top: 846 /* below her: at the top it lay over her head (1 Jan 2027) */, opacity: ap(t, LS('c4_4'), 0.2), background: 'rgba(8,12,16,.74)', borderRadius: 22, padding: '22px 30px 2px' }}><Row t={t} at={LS('c4_4')} markAt={CUE.x4a} size={56}>Ikke når du har sat bagagen</Row><Row t={t} at={LS('c4_5')} markAt={CUE.x4b} grow size={56}>Ikke når du har fundet kortet frem på sædet</Row></div>;
    case 'field4': return <FieldHead t={t} lines={[{ at: CUE.f11, big: '8 af 253', text: 'kort ikke checket ind med det samme' }, { at: CUE.f11red, big: 'Alle 8', text: 'afgiften blev stående', color: C.lose, small: true }]} />;
    case 'won4': return (
      <div style={{ ...abs, left: 1100, top: 180, width: 760, opacity: ap(t, LINES.find((l) => l.key === 'c4_9')!.start, 0.15), background: 'rgba(8,12,16,.74)', borderRadius: 22, padding: '22px 30px 24px' }}>
        <Sub t={t} at={LINES.find((l) => l.key === 'c4_9')!.start} size={34} color={C.signal}><span style={{ letterSpacing: '.1em', fontWeight: 800 }}>EN AF DE FÅ SAGER, PASSAGEREN VANDT</span></Sub>
        <Row t={t} at={CUE.err4} grow size={46}>Kortlæseren fejlede</Row>
        <Row t={t} at={CUE.app4} ok grow size={46}>Checkede ind i appen i stedet</Row>
        <Row t={t} at={CUE.doc4} ok grow size={46}>Movia kunne ikke dokumentere, at kortlæseren virkede</Row>
        <Stamp t={t} at={CUE.stamp4} label="ANNULLERET" color={C.win} x={60} y={505} size={70} />   {/* inside the frame (at 84 it ran off the right edge) */}
      </div>);
    case 'lost4': return (
      <div style={{ ...abs, left: 1100, top: 180, width: 760, opacity: ap(t, CUE.start4, 0.15), background: 'rgba(8,12,16,.74)', borderRadius: 22, padding: '22px 30px 24px' }}>
        <Row t={t} at={CUE.start4} size={46} mark={false}>Kortlæseren viste “Starter”</Row>
        <Row t={t} at={WT('c4_14', 'Loggen') - 0.05} markAt={CUE.logOk4} grow size={46}>Loggen: læseren ved fordøren virkede</Row>
        <Stamp t={t} at={CUE.stamp4b} label="FASTHOLDT" color={C.lose} x={120} y={500} size={84} />   {/* under the word on the reader (at 300 it covered the last letter) */}
      </div>);
    case 'tips4': return (   /* panel low on the left: higher up it lay over her head as she walks (1 Jan 2027); her point of view puts the phone right */
      <div style={{ ...abs, left: 70, top: 590, width: 940, opacity: ap(t, s0, 0.2), background: 'rgba(8,12,16,.74)', borderRadius: 22, padding: '22px 30px 24px' }}>
        <Head t={t} at={s0} size={56}>Kortlæseren er i stykker?</Head>
        {[['Prøv en anden læser', CUE.tip1], ['Sig det til chaufføren', CUE.tip2], ['Skriv tid og buslinje ned', CUE.tip3]].map(([x, at], i) => <Row key={i} t={t} at={at as number} ok grow size={50}>{x}</Row>)}
        <Grow t={t} at={CUE.tip3 + 0.7}><Pop t={t} at={CUE.tip3 + 0.7} keep style={{ fontSize: 30, fontWeight: 700, color: C.muted, paddingTop: 10 }}>Det er dokumentation, ikke en garanti</Pop></Grow>
        <Pop t={t} at={CUE.tip2 + 0.35} style={{ ...abs, left: 1130, top: -480, opacity: 1 - seg(t, CUE.tip3 - 0.4, CUE.tip3 - 0.22) /* gone when the picture cuts to the phone */ }}>
          <div style={{ position: 'relative', background: '#fff', color: '#11161b', borderRadius: 26, padding: '14px 26px 12px', fontSize: 40, fontWeight: 800, boxShadow: '0 14px 40px rgba(0,0,0,.45)', whiteSpace: 'nowrap' }}>Kortlæseren virker ikke
            <div style={{ ...abs, left: 60, bottom: -20, width: 0, height: 0, borderLeft: '16px solid transparent', borderRight: '16px solid transparent', borderTop: '24px solid #fff' }} /></div>
        </Pop>
      </div>);
    case 'buy5': return <Right><Head t={t} at={s0}>Mobilbillet</Head><Sub t={t} at={CUE.buy5}>Samme regel, når du køber billetten på telefonen</Sub></Right>;
    case 'land5': {
      const lk = ap(t, CUE.land5), xk = ap(t, CUE.x5);
      return (
        <div style={{ ...abs, left: 1180, right: 56, top: 96, opacity: ap(t, s0, 0.2), background: 'rgba(8,12,16,.72)', borderRadius: 22, padding: '22px 28px 26px' }}>   {/* the phone ends at x ~1110 */}
          <Sub t={t} at={s0} size={38} color="#fff">At du er gået i gang med at købe, er ikke nok.</Sub>
          <div style={{ position: 'relative', height: 300, marginTop: 14 }}>
            <div style={{ ...abs, left: 24, top: 30, bottom: 66, width: 10, borderRadius: 10, background: 'rgba(255,255,255,.2)' }} />
            <div style={{ ...abs, left: 24, top: 30, width: 10, borderRadius: 10, background: C.signal, height: `${seg(t, CUE.press5, CUE.land5) * 204}px` }} />
            <Pop t={t} at={CUE.press5} style={{ ...abs, left: 0, top: 0, display: 'flex', gap: 22 }}><div style={{ width: 58, height: 58, borderRadius: 58, flex: 'none', background: xk > 0.5 ? 'rgba(255,255,255,.3)' : '#fff', border: `8px solid ${xk > 0.5 ? C.lose : C.signal}`, boxSizing: 'border-box' }} /><div><div style={{ fontSize: 42, fontWeight: 800, color: xk > 0.5 ? C.muted : '#fff' }}>Du trykker “køb”</div><div style={{ fontSize: 34, fontWeight: 700, color: C.lose, opacity: xk }}>tæller ikke</div></div></Pop>
            <Pop t={t} at={CUE.land5} style={{ ...abs, left: 0, top: 206, display: 'flex', gap: 22 }}><div style={{ width: 58, height: 58, borderRadius: 58, flex: 'none', background: C.win, boxShadow: `0 0 40px ${C.win}`, scale: String(1 + 0.12 * Math.sin(seg(t, CUE.land5, CUE.land5 + 0.5) * Math.PI)) }} /><div><div style={{ fontSize: 42, fontWeight: 800 }}>Billetten lander</div><div style={{ fontSize: 34, fontWeight: 700, color: C.win, opacity: lk }}>det tidspunkt tæller</div></div></Pop>
          </div>
        </div>);
    }
    case 'field5': return <FieldHead t={t} lines={[{ at: CUE.f29, big: '33 af 253', text: 'mobilbilletten kom først efter påstigning' }, { at: CUE.f29red, big: 'Ingen', text: 'fik afgiften fjernet', color: C.lose, small: true }]} />;
    case 'dead6': return (   /* under her face and her phone: at 230 it lay across her face once the camera is in the bus (1 Jan 2027) */
      <div style={{ ...abs, left: 900, width: 956, top: 620, opacity: ap(t, s0, 0.2), background: 'rgba(8,12,16,.74)', borderRadius: 22, padding: '22px 30px 10px', boxSizing: 'border-box' }}>
        <Head t={t} at={s0} size={76}>Telefonen dør</Head><Row t={t} at={WT('c6_2', 'løbet') - 0.1} mark={false} grow size={44} color={C.muted}>Løbet tør for strøm eller gået i stykker</Row></div>);
    case 'after6': return <Right><Head t={t} at={s0} size={70}>Vise billetten bagefter?</Head><div style={{ height: 16 }} /><Row t={t} at={CUE.x6} size={58}>Hjælper ikke</Row></Right>;
    case 'fyn6': {
      const d = ap(t, CUE.drop6, 0.5);
      return (
        <div style={{ ...abs, left: 1100, right: 50, top: 176, background: 'rgba(8,12,16,.74)', borderRadius: 22, padding: '24px 30px 16px', opacity: ap(t, s0, 0.2) }}>   {/* a plate: the white slip falls past behind these words (3:45) */}
          <Sub t={t} at={s0} size={34} color={C.signal}><span style={{ letterSpacing: '.1em', fontWeight: 800 }}>EN ENKELT UNDTAGELSE</span></Sub>
          <Row t={t} at={CUE.fyn6} mark={false} grow size={46}>Telefonen døde midt på turen</Row>
          <Row t={t} at={LS('c6_8')} markAt={CUE.paid6} ok grow size={46}>Appen viste bagefter: rejsen var betalt</Row>
          <Grow t={t} at={LS('c6_9')}><Pop t={t} at={LS('c6_9')} keep style={{ display: 'flex', alignItems: 'center', gap: 24, paddingTop: 10, whiteSpace: 'nowrap' }}>
            <Tag amount="1.000 kr." struck={d} color="#d9dee6" size={52} />
            <span style={{ fontSize: 60, fontWeight: 900, color: C.signal, opacity: d }}>→</span>
            <div style={{ opacity: d, scale: String(lerp(1.5, 1, d)), transformOrigin: 'left center' }}><Tag amount="125 kr." size={70} /></div>
          </Pop></Grow>
          <Grow t={t} at={CUE.drop6 + 1.2}><div style={{ opacity: ap(t, CUE.drop6 + 1.2) }}><Sub t={1e6} at={0} size={36}>Nævnet: FynBus havde ikke mistet nogen indtægt.</Sub></div></Grow>
        </div>);
    }
    case 'field6': return <FieldHead t={t} lines={[{ at: start + 0.1, text: 'Men regn ikke med det', small: true }, { at: CUE.f15, big: '14 af 253', text: 'billetten kunne ikke vises' }, { at: CUE.f2, big: '2', text: 'sat ned af nævnet', color: '#ffab2e', small: true }, { at: CUE.f0, big: '0', text: 'annulleret', color: C.win, small: true }]} />;
    case 'zone7': { const sh = Math.min(LS('c7_2'), CUE.zones7 - 0.6);   // the picture steps back behind the map, as behind the agenda in tri1: half a face beside a map drew the eye (1 Jan 2027)
      return <><AbsoluteFill style={{ background: 'rgba(6,9,12,.6)', opacity: ap(t, sh, 0.4) }} /><Zones t={t} lit={CUE.zones7} far={CUE.far7} show={sh} /></>; }
    case 'add7': return <Zones t={t} lit={-9} far={-9} add={CUE.add7} compact />;   /* the phone is on the right (Blender POV_CX) */
    case 'field7': return <FieldHead t={t} lines={[{ at: CUE.f14, big: '19 af 253', text: 'handlede om zoner' }, { at: CUE.f14red, big: 'Alle 19', text: 'afgiften blev stående', color: C.lose, small: true }]} />;
    case 'pend8': return (
      <div style={{ ...abs, left: 110, top: 118, width: 1100 }}>   {/* clear of the chapter chip */}
        <Head t={t} at={s0} size={60}>Pendlerkortet har sin egen regel</Head>
        <Row t={t} at={CUE.card8} ok size={38}>Gyldigt, personligt pendlerkort, du ikke kunne vise</Row>
        <Pop t={t} at={CUE.tag8} style={{ display: 'flex', alignItems: 'center', gap: 24, marginTop: -6 }}><span style={{ fontSize: 38, fontWeight: 700, color: C.muted, textShadow: SHADOW }}>kan sættes ned til</span><Tag amount="125 kr." size={72} /></Pop>
      </div>);
    case 'cal8': return (
      <Mid top={116} w={1500}>
        <div style={{ minHeight: 79 }}><Head t={t} at={s0} size={58}>Hold øje med de 14 dage</Head></div>
        <div style={{ display: 'flex', gap: 12, marginTop: 4 }}>
          {Array.from({ length: 15 }, (_, i) => { const k = ap(t, CUE.cal8 + 0.3 + i * 0.16, 0.2); const first = i === 0, last = i === 14;
            return <div key={i} style={{ flex: 1, height: 116, borderRadius: 14, background: first ? C.signal : last && k > 0.5 ? C.lose : k > 0.5 ? 'rgba(255,255,255,.22)' : FACE, border: EDGE, color: first ? '#11161b' : '#fff', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', scale: String(1 + 0.12 * Math.sin(k * Math.PI)), opacity: 0.35 + 0.65 * (first ? 1 : k) }}><div style={{ fontSize: 19, fontWeight: 800, letterSpacing: '.08em' }}>DAG</div><div style={{ fontSize: 48, fontWeight: 900, lineHeight: 1 }}>{i}</div></div>; })}
        </div>
        <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: 10 }}>
          <Sub t={t} at={CUE.cal0} size={34} color={C.signal}>↑ Dagen, afgiften er udstedt</Sub>
          <Sub t={t} at={CUE.cal8 + 0.3 + 14 * 0.16} size={34} color={C.lose}>Fristen ↑</Sub>
        </div>
      </Mid>);
    case 'glemt8': return (
      <div style={{ ...abs, left: 1100, top: 180, width: 760 }}>   {/* one box (was a box in a box) */}
        <Pop t={t} at={CUE.glemt8}><Panel tone={C.signal}>
          <div style={{ fontSize: 28, fontWeight: 800, letterSpacing: '.14em', color: C.signal }}>KUN HOS DSB</div>
          <div style={{ fontSize: 62, fontWeight: 900, lineHeight: 1.05, whiteSpace: 'nowrap' }}>Glemt Kort-ordning</div>
          <div style={{ display: 'flex', gap: 14, margin: '22px 0 12px' }}>{Array.from({ length: 6 }, (_, i) => { const k = ap(t, CUE.six8 + i * 0.12, 0.2); return <div key={i} style={{ width: 86, height: 86, borderRadius: 86, border: `6px solid ${C.signal}`, background: k > 0.5 ? C.signal : 'transparent', color: '#11161b', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 46, fontWeight: 900, scale: String(1 + 0.2 * Math.sin(k * Math.PI)) }}>{k > 0.5 ? i + 1 : ''}</div>; })}</div>
          <div style={{ fontSize: 36, fontWeight: 700, color: C.muted, opacity: ap(t, CUE.six8) }}>Op til 6 gange uden kontrolafgift, hvis du er tilmeldt</div>
        </Panel></Pop>
      </div>);
    case 'exp8': return (
      <div style={{ ...abs, left: 110, top: 112 }}>   {/* a band at the top: the card lies at y 393-698 (the right column ran over it) */}
        <Row t={t} at={LS('c8_8')} markAt={CUE.valid8} ok size={44} gap={14}>Kortet skal have været gyldigt den dag</Row>
        <Row t={t} at={WT('c8_9', 'perioden') - 0.1} markAt={CUE.exp8} size={44} gap={14}>Perioden er udløbet</Row>
        <Row t={t} at={WT('c8_9', 'nye') - 0.1} markAt={CUE.act8} size={44} gap={14}>Ny periode ikke aktiveret endnu</Row>
        <Sub t={t} at={CUE.x8} size={40} color={C.lose}>Så hjælper 125 kr.-reglen dig ikke.</Sub>
      </div>);
    case 'field8': return <FieldHead t={t} lines={[{ at: CUE.f22, big: '22 af 253', text: 'udløbet eller ikke aktiveret kort' }, { at: CUE.f22red, big: 'Alle 22', text: 'afgiften blev stående', color: C.lose, small: true }]} />;
    case 'price9': {
      /* 2027 (Midttrafik 16 Nov 2026): 1.100 kr. at every company in Vestdanmark; Movia and BAT stay at 1.000, trains, metro
         and Hovedstadens Letbane at 750. The three slips lie in the upper middle of the desk (shots.py price9); each column
         sits UNDER its slip (never text over a slip). No child row: the 2027 child rate is not confirmed (22 Dec) */
      const col = (cx: number, at: number, amount: string, who: string[]) => (
        <Pop t={t} at={at} style={{ ...abs, left: cx - 220, width: 440, top: 545, display: 'flex', flexDirection: 'column', alignItems: 'center' }}>
          <Tag amount={amount} size={72} />
          <div style={{ fontSize: 24, fontWeight: 800, letterSpacing: '.14em', color: C.muted, margin: '18px 0 8px' }}>VOKSNE · HOS</div>
          <div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'center', gap: 8 }}>{who.map((w) => <span key={w} style={{ fontSize: 30, fontWeight: 800, background: FACE, border: EDGE, borderRadius: 12, padding: '7px 14px 5px' }}>{w}</span>)}</div>
        </Pop>);
      return (
        <>
          <div style={{ ...abs, left: 0, right: 0, top: 150, textAlign: 'center', opacity: ap(t, s0) }}><span style={{ background: C.signal, color: '#11161b', fontSize: 34, fontWeight: 900, letterSpacing: '.16em', borderRadius: 12, padding: '9px 26px 6px' }}>HER ER FORSKELLEN: PRISEN AFHÆNGER AF SELSKABET</span></div>
          {col(545, CUE.p1000, '1.000 kr.', ['Movia', 'BAT'])}
          {col(968, CUE.p1100, '1.100 kr.', ['Midttrafik', 'Sydtrafik', 'FynBus', 'NT'])}
          {col(1415, CUE.p750, '750 kr.', ['DSB', 'DSB Vores Tog', 'Metroen', 'Hovedstadens Letbane'])}
        </>);
    }
    case 'route10': return (   /* one line at the top: the slip lies in the middle of the desk (y 353-723) */
      <div style={{ ...abs, left: 0, right: 0, top: 128, display: 'flex', justifyContent: 'center', alignItems: 'baseline', gap: 40, fontWeight: 900, fontStretch: '108%', letterSpacing: '-.02em', lineHeight: 1.05, textShadow: SHADOW }}>
        <Pop t={t} at={LS('c10_1') - 0.05} style={{ fontSize: 110 }}>Kan du klage?</Pop>
        <Pop t={t} at={CUE.yes10} keep dy={0} style={{ fontSize: 150, color: C.signal, scale: String(lerp(1.08, 1, ap(t, CUE.yes10, 0.4))) }}>Ja.</Pop>
      </div>);
    case 'site10': return (
      <Mid top={300}><div style={{ textAlign: 'center' }}>
        <Sub t={t} at={s0} size={52} color="#fff">Læs mere om at klage på</Sub>
        <Pop t={t} at={WT('c10_3b', 'afgiftsklage.dk') - 0.12}><div style={{ fontSize: 170, fontWeight: 900, fontStretch: '110%', letterSpacing: '-.03em', lineHeight: 1.05, textShadow: SHADOW }}>afgiftsklage<span style={{ color: C.signal }}>.dk</span></div></Pop>
      </div></Mid>);
    case 'form10': case 'fee10': {
      const two = id === 'fee10';
      const step = (n: string, title: string, sub: string, on: boolean, at: number) => (
        <Pop t={t} at={at} style={{ flex: 1 }}><Panel tone={on ? C.signal : undefined} style={{ opacity: on ? 1 : 0.5, height: 230 }}><div style={{ display: 'flex', alignItems: 'center', gap: 20 }}><div style={{ fontSize: 60, fontWeight: 900, background: on ? C.signal : 'rgba(255,255,255,.2)', color: '#11161b', borderRadius: 14, width: 84, height: 84, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>{n}</div><div style={{ fontSize: 50, fontWeight: 900, lineHeight: 1.06 }}>{title}</div></div><div style={{ fontSize: 34, fontWeight: 650 as any, color: C.muted, marginTop: 16 }}>{sub}</div></Panel></Pop>);
      if (!two) return (   /* form10: the phone lies on the left of the desk, so the two steps stack in the right column */
        <div style={{ ...abs, left: 1000, right: 80, top: 150 }}>
          {step('1', 'Selskabet', 'Det selskab, der har udstedt afgiften', true, start)}
          <div style={{ fontSize: 64, fontWeight: 900, color: C.signal, textAlign: 'center', lineHeight: 1, margin: '6px 0' }}>↓</div>
          {step('2', 'Ankenævnet', 'for Bus, Tog og Metro · hvis selskabet siger nej', false, start)}
          <div style={{ height: 26 }} />
          <Row t={t} at={CUE.form10} ok size={48}>Brug selskabets klageformular</Row><Row t={t} at={CUE.fast10} ok size={48} color={C.signal}>Gør det hurtigt</Row>
        </div>);
      return (
        <Mid top={200} w={1560}>
          <div style={{ display: 'flex', gap: 26, alignItems: 'center' }}>
            {step('1', 'Selskabet', 'Det selskab, der har udstedt afgiften', !two, start)}
            <div style={{ fontSize: 80, fontWeight: 900, color: C.signal, opacity: ap(t, start) }}>→</div>{/* with its boxes: on the first picture it stood alone */}
            {step('2', 'Ankenævnet', 'for Bus, Tog og Metro · hvis selskabet siger nej', two, start)}
          </div>
          <div style={{ height: 34 }} />
          {!two ? (<><Row t={t} at={CUE.form10} ok size={52}>Brug selskabets klageformular</Row><Row t={t} at={CUE.fast10} ok size={52} color={C.signal}>Gør det hurtigt</Row></>) : (
            <div style={{ display: 'flex', alignItems: 'flex-start', gap: 34 }}>
              <Pop t={t} at={CUE.fee160} keep style={{ width: 870, flex: 'none' }}><div style={{ width: 230, height: 230, borderRadius: 230, background: `radial-gradient(circle at 35% 30%, #ffe58a, ${C.signal} 60%, #b98c08)`, border: '10px solid #b98c08', color: '#11161b', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', boxShadow: '0 20px 60px rgba(0,0,0,.5)', translate: `${Math.sin(ap(t, CUE.back160, 0.7) * Math.PI) * 120}px 0`, rotate: `${Math.sin(ap(t, CUE.back160, 0.7) * Math.PI) * 30}deg` }}><div style={{ fontSize: 92, fontWeight: 900, lineHeight: 0.95 }}>160</div><div style={{ fontSize: 40, fontWeight: 900 }}>kr.</div></div></Pop>
              <div style={{ width: 660, flex: 'none' }}><Sub t={t} at={LS('c10_17')} size={44} color="#fff">Det koster 160 kr. at klage til Ankenævnet</Sub><Row t={t} at={CUE.back160} ok size={42}>Du får dem tilbage, hvis du får medhold</Row><Sub t={t} at={CUE.back160 + 0.5} size={30}>Ankenævnet: næste skridt efter selskabet · medhold = du fik ret</Sub></div>
            </div>)}
        </Mid>);
    }
    case 'write10': return (   /* phone and slip lie on the left of the desk: the lists take the right column */
      <div style={{ ...abs, left: 1000, right: 70, top: 120 }}>
        <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
          <div style={{ flex: 1.1 }}><Head t={t} at={s0} size={62}>Skriv præcist</Head>{[['Dato', CUE.wr1], ['Klokkeslæt', CUE.wr2], ['Linje', CUE.wr3], ['Stoppested', CUE.wr4], ['Hvad der skete', CUE.wr5]].map(([x, at], i) => <Row key={i} t={t} at={at as number} ok size={44}>{x}</Row>)}</div>
          <div style={{ flex: 1 }}><Head t={t} at={LINES.find((l) => l.key === 'c10_8')!.start} size={62}>Vedlæg</Head>{[['Skærmbilleder', CUE.at1], ['Kvitteringer', CUE.at2], ['Rejsehistorikken fra appen', CUE.at3]].map(([x, at], i) => <Row key={i} t={t} at={at as number} ok size={44}>{x}</Row>)}</div>
        </div>
      </div>);
    case 'reason10': return <div style={{ ...abs, left: 1000, right: 70, top: 160 }}><Head t={t} at={s0} size={60}>Har du en god grund?</Head><Sub t={t} at={s0 + 1.0} size={38}>F.eks. at kortlæseren beviseligt var i stykker</Sub><div style={{ display: 'flex', flexDirection: 'column', gap: 6, marginTop: 4 }}><Row t={t} at={WT('c10_9', 'skriv') - 0.05} ok size={42}>Skriv det præcist</Row><Row t={t} at={CUE.proof10} ok size={42} color={C.signal}>Send dokumentation med</Row></div></div>;
    case 'movia10': case 'dsb10': {
      const mv = id === 'movia10'; const at = mv ? CUE.m39 : CUE.d64;
      return (
        <Mid top={190} w={1400}>
          {mv ? <Sub t={t} at={s0} size={44} color="#fff">Hos selskaberne ser tallene anderledes ud end i Ankenævnet</Sub> : null}
          <Pop t={t} at={mv ? LS('c10_11') : LS('c10_12')}><Panel style={{ padding: '30px 44px 34px' }}>   {/* the panel with its sentence (the head reads along), the number on its word: its
                 slot opens just before it (Grow), so no empty box waits 1-4 s for it */}
            <div style={{ fontSize: 30, fontWeight: 800, letterSpacing: '.14em', color: C.signal }}>{mv ? 'MOVIA · BESVAREDE KLAGER · 2025' : 'DSB · KLAGER OVER DSB’S EGNE KONTROLAFGIFTER · 2025'}</div>
            <Grow t={t} at={at}><div style={{ display: 'flex', alignItems: 'center', gap: 40, paddingTop: 6 }}>
              <div style={{ fontSize: 210, fontWeight: 900, fontStretch: '108%', letterSpacing: '-.04em', lineHeight: 1, whiteSpace: 'nowrap', flexShrink: 0 }}>
                <span style={{ display: 'inline-block', opacity: ap(t, at, 0.45), scale: String(lerp(1.06, 1, ap(t, at, 0.45))), transformOrigin: 'left bottom' }}>{mv ? '39' : '64'}</span>
                <span style={{ display: 'inline-block', fontSize: 110, opacity: ap(t, at + 4 / FPS, 0.4), translate: `${(1 - ap(t, at + 4 / FPS, 0.4)) * -14}px 0` }}>&nbsp;%</span></div>
              <div style={{ fontSize: 46, fontWeight: 750 as any, lineHeight: 1.16, opacity: ap(t, (mv ? CUE.m39b : at + 1.2) + 6 / FPS, 0.4) }}>{mv ? 'endte med, at afgiften blev annulleret eller sat ned' : 'endte med, at afgiften blev annulleret eller sat ned'}</div>
            </div>
            <div style={{ fontSize: 27, fontWeight: 650 as any, color: C.muted, marginTop: 10, opacity: ap(t, at + 0.5, 0.4) }}>Kilde: aktindsigt hos {mv ? 'Movia' : 'DSB'}, okt. 2026</div>
            <div style={{ fontSize: 36, fontWeight: 800, color: C.signal, marginTop: 14, opacity: ap(t, at + 0.5, 0.4) }}>Tal for dem, der klagede. Ikke din chance.</div></Grow>
            {/* inside the panel: below it, it was white on the lit figures (1 Jan 2027) */}
            {!mv ? <Grow t={t} at={CUE.d64b}><Pop t={t} at={CUE.d64b} keep style={{ fontSize: 42, fontWeight: 750 as any, paddingTop: 14 }}>Mange af dem handlede om glemt pendlerkort.</Pop></Grow> : null}
          </Panel></Pop>
        </Mid>);
    }
    case 'not10': return <Mid top={250} w={1760}><div style={{ textAlign: 'center', whiteSpace: 'nowrap', width: 'fit-content', margin: '0 auto', background: 'rgba(8,12,16,.74)', borderRadius: 26, padding: '26px 60px 10px', opacity: ap(t, s0, 0.2) }}><Head t={t} at={s0} size={84}>Det er tal for dem, der klagede.</Head><Grow t={t} at={CUE.not10}>{/* the plate grows calmly, it popped a line taller in one frame (2 Jan 2027) */}<Pop t={t} at={CUE.not10} keep style={{ fontSize: 120, fontWeight: 900, fontStretch: '108%', letterSpacing: '-.02em', lineHeight: 1.05, color: C.signal, textShadow: SHADOW, marginBottom: 18 }}>Det er ikke din chance.</Pop></Grow></div></Mid>;
    case 'field10': return <FieldHead t={t} lines={[{ at: start + 0.1, text: 'Vær ærlig over for dig selv', small: true }, { at: CUE.f5, big: '6 af 253', text: 'passageren fik medhold (fik ret) i Ankenævnet' }, { at: CUE.f5 + 0.8, text: '4 annulleret · 2 sat ned', small: true }, { at: CUE.f63b, big: '69 af 72', text: 'for sent check-in i appen: afgiften blev stående', color: C.lose, small: true }]} />;
    case 'gaeld10': return <div style={{ ...abs, right: 64, top: 92, width: 1100, textAlign: 'right' }}><Head t={t} at={s0} size={66}>Betaler du ikke?</Head><div style={{ display: 'flex', alignItems: 'center', justifyContent: 'flex-end', gap: 22, marginTop: 4 }}><Pop t={t} at={CUE.gaeld}><Panel tone={C.lose} style={{ fontSize: 56, fontWeight: 900 }}>Gældsstyrelsen</Panel></Pop><Pop t={t} at={CUE.gebyr} keep style={{ fontSize: 52, fontWeight: 900, color: '#ff6b5e', background: 'rgba(8,12,16,.74)', borderRadius: 18, padding: '14px 26px', whiteSpace: 'nowrap', textShadow: SHADOW }}>+ ekstra gebyr</Pop></div></div>;
    case 'tri5': case 'tri6': case 'tri7': case 'tri8': case 'tri10': case 'tri11': return <Tri t={t} id={id} start={start} />;
    case 'end': {
      const k = ap(t, CUE.endCard, 0.5); const pl = seg(t, CUE.plate, CUE.plate + 0.7);   // after the last word: a clean plate for YouTube's end screen
      return (
        <>
          <AbsoluteFill style={{ background: 'rgba(6,9,12,.62)', opacity: k * (1 - pl) }} />   {/* the bus wall behind the card is light grey: without this the sources can't be read (27 Dec) */}
          <AbsoluteFill style={{ alignItems: 'center', justifyContent: 'center', opacity: k * (1 - pl) }}>
            <div style={{ fontSize: 44, fontWeight: 800, letterSpacing: '.02em', color: C.muted, translate: `0 ${(1 - k) * 20}px` }}>Check ind i appen, <span style={{ color: C.signal }}>før</span> du stiger på</div>
            <div style={{ fontSize: 150, fontWeight: 900, fontStretch: '108%', letterSpacing: '-.03em', lineHeight: 1.1, margin: '6px 0 4px' }}>afgiftsklage<span style={{ color: C.signal }}>.dk</span></div>
            <div style={{ fontSize: 50, fontWeight: 800 }}>Læs mere på afgiftsklage.dk</div>
            <div style={{ ...abs, left: 200, right: 200, top: 735, textAlign: 'center', fontSize: 27, fontWeight: 600, lineHeight: 1.35, color: C.muted, opacity: ap(t, CUE.endCard + 0.8), textWrap: 'balance' } as React.CSSProperties}>   {/* under the card, up until the plate (it was low and gone after 3 s) */}Ikke juridisk rådgivning. Kilder: Fælles landsdækkende rejseregler, gældende fra 1. jan. 2027. Midttrafik om kontrolafgiften fra 1. jan. 2027. Ankenævnet for Bus, Tog og Metro, 253 afgørelser fra aug. 2025 til okt. 2026. Aktindsigt hos Movia og DSB, okt. 2026.</div>
          </AbsoluteFill>
          {/* on a dark plate: the yellow ".dk" fell on the yellow pole and a white window frame (1 Jan 2027) */}
          <div style={{ ...abs, left: 0, right: 0, top: 56, textAlign: 'center', opacity: pl }}><div style={{ display: 'inline-block', background: FACE, border: EDGE, borderRadius: 20, padding: '10px 34px 12px', fontSize: 64, fontWeight: 900, fontStretch: '108%', letterSpacing: '-.03em' }}>afgiftsklage<span style={{ color: C.signal }}>.dk</span></div></div>
          <div style={{ ...abs, left: 0, right: 0, bottom: 60, textAlign: 'center', fontSize: 24, fontWeight: 600, color: C.muted, opacity: pl }}>Ikke juridisk rådgivning. Afgiftsklage er uafhængig af trafikselskaberne.</div>
        </>);
    }
  }
  void end; void S;
  return null;
};

const Grade: React.FC<{ t: number; grain: string }> = ({ t, grain }) => {
  const f = Math.round(t * FPS);
  return (
    <>
      <div style={{ ...abs, inset: 0, background: 'linear-gradient(to top, rgba(5,10,16,.7) 0%, rgba(5,10,16,.35) 12%, rgba(5,10,16,0) 24%)' }} />
      {/* the lit figures run down behind the subtitles here: a darker foot under the words (1 Jan 2027) */}
      {/^(movia10|dsb10)$/.test(shotAt(t).id) ? <div style={{ ...abs, inset: 0, background: 'linear-gradient(to top, rgba(5,10,16,.8) 0%, rgba(5,10,16,.72) 18%, rgba(5,10,16,0) 30%)' }} /> : null}
      <div style={{ ...abs, inset: 0, background: 'linear-gradient(to bottom, rgba(6,14,26,.45) 0%, rgba(6,14,26,0) 12%)' }} />
      <div style={{ ...abs, inset: 0, background: 'radial-gradient(110% 110% at 50% 50%, rgba(0,0,0,0) 58%, rgba(0,0,0,.26) 100%)' }} />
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
  const sh = shotAt(t); const card = sh.id.startsWith('card');
  return (
    <AbsoluteFill style={{ fontFamily: 'Archivo', color: '#fff' }}>
      <Grade t={t} grain={grain} />
      {clean ? null : (
        <>
          {card ? <ChapterCard t={t} id={sh.id} start={sh.start} end={sh.end} /> : <Shot t={t} id={sh.id} start={sh.start} end={sh.end} />}
          {card || sh.id === 'end' ? null : <><ChapterChip t={t} id={sh.id} /><Strip t={t} id={sh.id} start={sh.start} /></>}
          <Captions t={t} />
        </>
      )}
    </AbsoluteFill>
  );
};
