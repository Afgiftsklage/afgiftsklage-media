/* The flat layer's building blocks (16:9). Captions, chapter badge and rule references are driven by the voice
   file alone: a wording change in vo/lines.txt changes them with no code. */
import React from 'react';
import { C, CHAPTERS, E, LINES, PLATES, SHOTS, clamp, lerp, seg, shotAt, type Line } from './lib';

export const abs: React.CSSProperties = { position: 'absolute' };
export const SHADOW = '0 2px 0 rgba(3,7,12,.6), 0 6px 22px rgba(3,7,12,.85), 0 0 60px rgba(3,7,12,.5)';
export const pop = (t: number, a: number, d = 0.32) => (t < a ? 0 : E.back(seg(t, a, a + d)));
export const fade = (t: number, a: number, b: number, d = 0.18) => clamp(Math.min((t - a) / d, (b - t) / d));
const PANEL = 'rgba(8,14,19,.84)';

/* ---------------------------------------------------------------- captions: one page at a time, karaoke style */
type Page = { words: Line['words']; start: number; end: number };
const pagesOf = (l: Line, next?: Line): Page[] => {
  const pages: Line['words'][] = []; let cur: Line['words'] = []; let len = 0;
  for (const w of l.words) {
    const add = w.w.length + 1;
    if (cur.length && len + add > 46) { pages.push(cur); cur = []; len = 0; }
    cur.push(w); len += add;
    if (/[,:;]$/.test(w.w) && len >= 26) { pages.push(cur); cur = []; len = 0; }
  }
  if (cur.length) {   // never leave one short word alone on a page
    if (pages.length && cur.length === 1 && cur[0].w.length < 9) pages[pages.length - 1] = [...pages[pages.length - 1], ...cur]; else pages.push(cur);
  }
  const lineEnd = Math.min((next?.start ?? 1e9) - 0.06, l.end + 0.7);
  return pages.map((p, i) => ({ words: p, start: p[0].s - 0.06, end: i + 1 < pages.length ? pages[i + 1][0].s - 0.06 : lineEnd }));
};
const SPOKEN = LINES.filter((l) => l.words.length);   // "Section x" lines are silent: a chip, no caption
const PAGES: Page[] = SPOKEN.flatMap((l, i) => pagesOf(l, SPOKEN[i + 1]));
const hue = (w: string) => (/\d/.test(w) || w === 'kroner' || w === '%' ? C.signal : '#fff');
export const Captions: React.FC<{ t: number }> = ({ t }) => {
  const p = PAGES.find((x) => t >= x.start && t < x.end);
  if (!p) return null;
  const o = clamp((t - p.start) / 0.08) * clamp((p.end - t) / 0.08);
  return (
    <div style={{ ...abs, left: 0, right: 0, bottom: 64, display: 'flex', justifyContent: 'center', opacity: o }}>
      <div style={{ maxWidth: 1420, padding: '16px 34px 18px', borderRadius: 18, background: PANEL, fontSize: 52, fontWeight: 750 as any, fontStretch: '104%', letterSpacing: '-.012em', lineHeight: 1.16, textAlign: 'center', boxShadow: '0 10px 34px rgba(2,6,10,.45)' }}>
        {p.words.map((w, i) => {
          const k = seg(t, w.s - 0.05, w.s + 0.07);
          return <span key={i} style={{ color: hue(w.w), opacity: lerp(0.34, 1, k), marginRight: i + 1 < p.words.length ? '0.26em' : 0, whiteSpace: 'nowrap', display: 'inline-block' }}>{w.w}</span>;
        })}
      </div>
    </div>
  );
};

/* ---------------------------------------------------------------- chapter badge (top left) and the chapter card */
const split = (title: string) => { const i = title.indexOf(':'); return i < 0 ? { tag: '', name: title } : { tag: title.slice(0, i), name: title.slice(i + 1).trim() }; };
export const Chapter: React.FC<{ t: number }> = ({ t }) => {
  const i = CHAPTERS.findIndex((c) => t >= c.start && t < c.end);
  if (i <= 0 || shotAt(t).id === 'su_end') return null;
  const c = CHAPTERS[i]; const { tag, name } = split(c.title);
  /* the last chapter ("Before you board") is its own checklist card in su_plat: no second title on top of it, only the sweep */
  const own = shotAt(t).id === 'su_plat';
  const cardEnd = c.first + 1.5;                        // the card holds through the pause and the first words (~2.5 s: read 3 times)
  const k = E.inOut(seg(t, cardEnd - 0.1, cardEnd + 0.45));   // 0 = big card, 1 = small badge
  const inn = E.out5(seg(t, c.start + 0.05, c.start + 0.5));
  const out = clamp((c.end - t) / 0.2);
  const big = 1 - k;
  // a quick signal-yellow sweep across the cut into every chapter (Mads 6 Dec: rule 4 came in with no transition)
  const w = seg(t, c.start, c.start + 0.45); const wx = lerp(-60, 160, E.inOut(w));
  const sweep = w > 0 && w < 1 ? <div style={{ ...abs, inset: 0, pointerEvents: 'none', background: `linear-gradient(105deg, rgba(246,196,25,0) ${wx - 22}%, rgba(246,196,25,.55) ${wx - 6}%, rgba(255,240,200,.85) ${wx}%, rgba(246,196,25,.55) ${wx + 6}%, rgba(246,196,25,0) ${wx + 22}%)`, mixBlendMode: 'screen' as any }} /> : null;
  if (own) return sweep;
  return (
    <>
      {sweep}
      <div style={{ ...abs, inset: 0, background: `linear-gradient(to right, rgba(5,9,13,${0.82 * big * inn}) 0%, rgba(5,9,13,${0.5 * big * inn}) 45%, rgba(5,9,13,0) 80%)` }} />
      <div style={{ ...abs, left: lerp(110, 56, k), top: lerp(380, 46, k), opacity: inn * out, translate: `${(1 - inn) * -40}px 0`, textShadow: SHADOW }}>
        {tag ? <div style={{ display: 'inline-block', fontSize: lerp(54, 27, k), fontWeight: 850 as any, letterSpacing: '.12em', textTransform: 'uppercase', color: '#11161b', background: C.signal, padding: `${lerp(10, 6, k)}px ${lerp(26, 14, k)}px`, borderRadius: lerp(12, 7, k), textShadow: 'none' }}>{tag}</div> : null}
        {/* the title breaks into lines on the card and stands on one line in the badge: the two cross-fade on the way, so the
            text never jumps up a line in one frame (2 Jan 2027) */}
        <div style={{ position: 'relative', marginTop: lerp(18, 8, k), fontSize: lerp(104, 38, k), fontWeight: 880 as any, fontStretch: '106%', letterSpacing: '-.03em', lineHeight: 1.02 }}>
          {k < 0.54 ? <div style={{ ...abs, left: 0, top: 0, width: 'max-content', maxWidth: `${(PLATES ? 760 : 1100) / 104}em`, opacity: 1 - seg(k, 0.4, 0.54) }}>{name}</div> : null}
          {k > 0.4 ? <div style={{ ...abs, left: 0, top: 0, whiteSpace: 'nowrap', opacity: seg(k, 0.4, 0.52) }}>{name}</div> : null}
        </div>
      </div>
    </>
  );
};

/* ---------------------------------------------------------------- rule references: every "Section x" line in the script becomes a chip (top right) */
const REFS = LINES.filter((l) => l.shown.startsWith('Section')).map((l) => {
  const sh = SHOTS.find((s) => l.start >= s.start - 0.2 && l.start < s.end) ?? SHOTS[0];
  return { at: l.start - 0.1, to: Math.min(sh.end, l.start + 6), no: l.shown.replace('Section ', '').replace(/\.$/, '') };
});
export const Refs: React.FC<{ t: number }> = ({ t }) => {
  const r = REFS.find((x) => t >= x.at && t < x.to);
  if (!r) return null;
  const s = pop(t, r.at, 0.3); const o = clamp(s * 2) * clamp((r.to - t) / 0.15);
  return (
    <div style={{ ...abs, right: 56, top: 46, opacity: o, scale: String(s), transformOrigin: '100% 50%', display: 'flex', alignItems: 'center', gap: 14, padding: '10px 20px 10px 14px', borderRadius: 14, background: PANEL, border: '2px solid rgba(246,196,25,.6)', fontSize: 32, fontWeight: 700, whiteSpace: 'nowrap' }}>
      <span style={{ fontSize: 30, fontWeight: 900, color: '#11161b', background: C.signal, borderRadius: 8, padding: '2px 10px' }}>§</span>
      <span style={{ color: C.muted }}>Danish travel rules</span><span>section {r.no}</span>
    </div>
  );
};

/* ---------------------------------------------------------------- small pieces for the shots */
export const Chip: React.FC<{ x?: number; y: number; right?: number; o?: number; s?: number; children: React.ReactNode; border?: string; size?: number; origin?: string }> = ({ x, y, right, o = 1, s = 1, children, border = 'rgba(255,255,255,.22)', size = 36, origin }) => (
  <div style={{ ...abs, left: x, right, top: y, opacity: o, scale: String(s), transformOrigin: origin ?? (right !== undefined ? '100% 50%' : '0% 50%'), display: 'inline-flex', alignItems: 'center', gap: 14, padding: '11px 22px', borderRadius: 14, background: PANEL, border: `2px solid ${border}`, fontSize: size, fontWeight: 700, color: '#fff', whiteSpace: 'nowrap', boxShadow: '0 12px 34px rgba(2,6,10,.5)', fontVariantNumeric: 'tabular-nums' }}>{children}</div>
);
/* House rule: chips top right, big numbers left. Row 1 (y 46) holds the reference/source chips (section, case, source);
   every content chip sits in one slot under it (NOTE_Y), so the eye always finds the note in the same place. */
export const NOTE_Y = 122, NOTE_Y2 = 202;   // NOTE_Y2: a second note stacked under the first
/* a chip that pops in at time a and leaves at b */
export const PopChip: React.FC<{ t: number; a: number; b?: number; x?: number; y: number; right?: number; border?: string; size?: number; children: React.ReactNode }> = ({ t, a, b = 1e9, children, ...rest }) => {
  const s = pop(t, a, 0.3); if (s <= 0 || t > b) return null;
  return <Chip {...rest} s={s} o={clamp(s * 2) * clamp((b - t) / 0.15)}>{children}</Chip>;
};
/* the content chip in its fixed slot (top right, under the reference row); keep it to about 3 words */
export const Note: React.FC<{ t: number; a: number; b?: number; c?: string; y?: number; size?: number; icon?: React.ReactNode; children: React.ReactNode }> = ({ t, a, b, c, y = NOTE_Y, size = 38, icon, children }) => (
  <PopChip t={t} a={a} b={b} right={56} y={y} size={size} border={c ? c : undefined}>{icon ?? <Dot c={c ?? C.signal} />}{children}</PopChip>
);
export const Dot: React.FC<{ c: string }> = ({ c }) => <span style={{ width: 16, height: 16, borderRadius: 99, background: c, display: 'inline-block', boxShadow: `0 0 18px ${c}` }} />;
export const Case: React.FC<{ t: number; a: number; b?: number; no: string; who?: string }> = ({ t, a, b, no, who }) => (
  <PopChip t={t} a={a} b={b} right={56} y={46} size={30}><span style={{ color: C.muted }}>Complaints board (Ankenævnet)</span><span>case {no}</span>{who ? <span style={{ color: C.muted }}>· {who}</span> : null}</PopChip>
);
/* a big number or word with a small label under it */
export const Big: React.FC<{ t: number; a: number; b?: number; x: number; y: number; color?: string; size?: number; label?: React.ReactNode; children: React.ReactNode; align?: 'left' | 'center' }> = ({ t, a, b = 1e9, x, y, color = C.signal, size = 150, label, children, align = 'left' }) => {
  const k = E.out5(seg(t, a, a + 0.3)); if (t < a || t > b) return null;
  return (
    <div style={{ ...abs, left: x, top: y, opacity: clamp(k * 3) * clamp((b - t) / 0.15), textShadow: SHADOW, translate: align === 'center' ? '-50% 0' : undefined, textAlign: align }}>
      <div style={{ fontSize: size, fontWeight: 900, fontStretch: '110%', letterSpacing: '-.045em', lineHeight: 0.95, color, scale: String(lerp(1.18, 1, k)), transformOrigin: align === 'center' ? '50% 60%' : '0% 60%', whiteSpace: 'nowrap', fontVariantNumeric: 'tabular-nums' }}>{children}</div>
      {label ? <div style={{ marginTop: 10, fontSize: Math.max(30, size * 0.26), fontWeight: 700, color: '#fff', lineHeight: 1.15 }}>{label}</div> : null}
    </div>
  );
};
/* a ring meter that fills to pct (0..100) */
export const Meter: React.FC<{ t: number; a: number; x: number; y: number; pct: number; color: string; title: string; sub: string; r?: number }> = ({ t, a, x, y, pct, color, title, sub, r = 150 }) => {
  if (t < a) return null;
  const k = E.out(seg(t, a + 0.1, a + 1.3)); const inn = pop(t, a, 0.35); const cir = 2 * Math.PI * r;
  return (
    <div style={{ ...abs, left: x, top: y, width: r * 2 + 60, translate: '-50% 0', textAlign: 'center', opacity: clamp(inn * 2), scale: String(inn), textShadow: SHADOW, background: 'rgba(8,14,19,.72)', borderRadius: 28, padding: '18px 26px 24px', boxSizing: 'content-box' }}>
      <svg width={r * 2 + 60} height={r * 2 + 60} style={{ display: 'block' }}>
        <circle cx={r + 30} cy={r + 30} r={r} fill="rgba(8,14,19,.78)" stroke="rgba(255,255,255,.16)" strokeWidth={26} />
        <circle cx={r + 30} cy={r + 30} r={r} fill="none" stroke={color} strokeWidth={26} strokeLinecap="round" strokeDasharray={`${cir * (pct / 100) * k} ${cir}`} transform={`rotate(-90 ${r + 30} ${r + 30})`} />
        <text x={r + 30} y={r + 58} textAnchor="middle" fontFamily="Archivo" fontWeight={900} fontSize={104} fill="#fff" style={{ fontVariantNumeric: 'tabular-nums' }}>{Math.round(pct * k)} %</text>
      </svg>
      <div style={{ marginTop: 6, fontSize: 44, fontWeight: 850 as any }}>{title}</div>
      <div style={{ marginTop: 4, fontSize: 28, fontWeight: 650 as any, color: C.muted, lineHeight: 1.2 }}>{sub}</div>
    </div>
  );
};
/* a list that builds up row by row: [time, text, mark] */
export const List: React.FC<{ t: number; x: number; y: number; rows: { at: number; text: React.ReactNode; mark?: string; color?: string }[]; size?: number; width?: number }> = ({ t, x, y, rows, size = 44, width = 760 }) => (
  <div style={{ ...abs, left: x, top: y, width }}>
    {rows.map((r, i) => {
      const s = pop(t, r.at, 0.3); if (s <= 0) return <div key={i} style={{ height: size * 1.9 }} />;
      return (
        <div key={i} style={{ display: 'flex', alignItems: 'center', gap: 20, height: size * 1.6, marginBottom: size * 0.3, padding: '0 22px', borderRadius: 14, background: PANEL, border: `2px solid ${r.color ?? 'rgba(255,255,255,.2)'}`, fontSize: size, fontWeight: 720 as any, opacity: clamp(s * 2), scale: String(lerp(0.9, 1, clamp(s))), transformOrigin: '0% 50%', whiteSpace: 'nowrap' }}>
          <span style={{ fontWeight: 900, color: r.color ?? C.signal, minWidth: size * 0.9, textAlign: 'center' }}>{r.mark ?? i + 1}</span><span>{r.text}</span>
        </div>
      );
    })}
  </div>
);
