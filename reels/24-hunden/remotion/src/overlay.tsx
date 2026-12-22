/* Everything flat on top of the 3D picture: captions (word by word, timed to the voice), chips with the facts that are
   not spoken (line, stop, time, source), the photo frame with its two circles, the route bar, the end card, the grade.
   Instagram safe zone: text stays between y 250 and 1520, and left of x 960 between y 1100 and 1700. */
import React from 'react';
import { AbsoluteFill, useCurrentFrame } from 'remotion';
import { C, CUE, E, FPS, LINES, S, WORDS, clamp, lerp, rnd, seg, shotAt } from './lib';
import { BAG_SEAT, DOG_LAP, project } from './story';
import { pin } from './pins';

const abs: React.CSSProperties = { position: 'absolute' };
const SHADOW = '0 2px 0 rgba(3,7,12,.7), 0 6px 26px rgba(3,7,12,.95), 0 0 70px rgba(3,7,12,.7)';
const pop = (t: number, a: number, d = 0.3) => (t < a ? 0 : E.back(seg(t, a, a + d)));

/* ---------------------------------------------------------------- captions */
const hue = (key: string, w: string) => {
  const bare = w.replace(/[.,?:"]/g, '').toLowerCase();
  if (key === 'free' && bare === 'gratis') return '#5fe39a';
  if (key === 'notbag' && bare === 'ikke') return '#ff7a6b';
  if (key === 'lost' && bare === 'tabte') return '#ff7a6b';
  if (key === 'rule' && (bare === 'hele' || bare === 'turen')) return C.signal;
  if (key === 'also' && bare === 'også') return C.signal;
  if (/\d/.test(w) || w === 'kr.') return C.signal;
  return '#fff';
};
const Word: React.FC<{ t: number; w: { key: string; w: string; s: number } }> = ({ t, w }) => {
  const k = w.key === 'hook2' ? 1 : seg(t, w.s - 0.04, w.s + 0.05);   // the hook card "Du tager hunden op af tasken." is up on frame 0: the cover frame, and most people start muted (22 Dec, new opening)
  return <span style={{ display: 'inline-block', opacity: k, translate: `0 ${(1 - E.out(k)) * 14}px`, color: hue(w.key, w.w), marginRight: '0.24em', whiteSpace: 'nowrap' }}>{w.w}</span>;
};
/* lines shown together: a short line stays up under the next one when they belong together */
const GROUP: Record<string, string> = { up: 'uneasy', notbag: 'sits', amount: 'child', claim: 'complain', also: 'rule' };
const Captions: React.FC<{ t: number }> = ({ t }) => {
  const i = LINES.findIndex((l, n) => t >= l.start - 0.05 && t < (LINES[n + 1]?.start ?? 999) - 0.05);
  if (i < 0 && t >= LINES[0].start) return null;
  /* the new opening: while "Kontrollen kommer." is spoken the card already shows the next line (cover frame, muted autoplay) */
  const line = i < 1 ? LINES[1] : LINES[i]; const next = i < 1 ? LINES[2] : LINES[i + 1];
  const head = GROUP[line.key] ? LINES.find((l) => l.key === GROUP[line.key])! : line;
  const keys = head === line ? [line.key] : [head.key, line.key];
  const nextJoins = next && GROUP[next.key] === line.key;
  const to = nextJoins ? 999 : Math.min((next?.start ?? 999) - 0.05, line.end + 0.95);
  const o = clamp((to - t) / 0.1) * (shotAt(t).id === 'photo' ? 1 - seg(t, CUE.flash - 0.04, CUE.flash + 0.04) : 1);
  const words = WORDS.filter((w) => keys.includes(w.key));
  const big = head.key === 'hook2' || head.key === 'hook3';
  const id = shotAt(t).id;
  /* his face sits under the usual caption block in these shots (faces check, blender/shots.py -- faces): the block goes lower */
  const top = CAP_TOP[id] ?? 322;
  return (
    <div style={{ ...abs, left: 76, top, width: 930, fontWeight: 800, fontStretch: '106%', lineHeight: 1.1, letterSpacing: '-.018em', textShadow: SHADOW, opacity: o, fontSize: big ? 88 : line.key === 'send' ? 66 : line.key === 'board2' ? 66 : head.key === 'rule' ? 64 : 74 }}>
      {words.map((w, n) => <Word key={n} t={t} w={w} />)}
    </div>
  );
};

/* caption block lower where a face would be under it (filled in from the faces check) */
const CAP_TOP: Record<string, number> = {
  hook: 1280,    // the bus hook: his face and the dog's head fill the top half; the card sits over his knees
  uneasy: 1000,  // close on his lap: his face is at y 300-610, the dog's head 545-880; the caption goes under the dog
  photo: 1040,   // over the inspector's shoulder: his face reaches y 500; gone with the flash (the print takes the frame)
};   // free, lap, check: a 2-line caption touches the top of his hair (face y 455-617): left as is. freeze/slip: clear.
/* ---------------------------------------------------------------- small pieces */
const Tag: React.FC<{ t: number }> = ({ t }) => (
  <div style={{ ...abs, left: 76, top: 252, opacity: 1 - seg(t, S.tip.start - 0.1, S.tip.start + 0.1) }}>
    <div style={{ display: 'inline-block', fontSize: 29, fontWeight: 750 as any, letterSpacing: '.14em', textTransform: 'uppercase', color: '#11161b', background: C.signal, padding: '8px 16px 7px', borderRadius: 6 }}>Ægte sag fra Ankenævnet</div>
  </div>
);
/* our own running number (Mads 7 Dec 2026, Reels 18-27): small, low contrast, from 3.0 s, never "Sag"/"nr." */
const StoryTag: React.FC<{ t: number }> = ({ t }) => (
  <div style={{ ...abs, right: 76, top: 262, opacity: 0.62 * seg(t, 3.0, 3.4) * (1 - seg(t, CUE.endCard - 0.1, CUE.endCard + 0.2)), fontSize: 26, fontWeight: 650 as any, letterSpacing: '.04em', color: 'rgba(255,255,255,.9)', textShadow: SHADOW, whiteSpace: 'nowrap' }}>Afgiftsklage · historie 24</div>
);
const Chip: React.FC<{ x: number; y: number; o?: number; s?: number; children: React.ReactNode; border?: string; size?: number; origin?: string }> = ({ x, y, o = 1, s = 1, children, border = 'rgba(255,255,255,.22)', size = 38, origin = '0% 50%' }) => (
  <div style={{ ...abs, left: x, top: y, opacity: o, scale: String(s), transformOrigin: origin, display: 'inline-flex', alignItems: 'center', gap: 14, padding: '11px 22px', borderRadius: 14, background: 'rgba(8,14,19,.88)', border: `2px solid ${border}`, fontSize: size, fontWeight: 700, color: '#fff', whiteSpace: 'nowrap', boxShadow: '0 12px 34px rgba(2,6,10,.6)', fontVariantNumeric: 'tabular-nums' }}>{children}</div>
);
const Dot: React.FC<{ c: string }> = ({ c }) => <span style={{ width: 16, height: 16, borderRadius: 99, background: c, display: 'inline-block', boxShadow: `0 0 18px ${c}` }} />;
const Tick: React.FC<{ c?: string; size?: number }> = ({ c = C.win, size = 40 }) => (
  <span style={{ width: size, height: size, borderRadius: 99, background: c, display: 'inline-flex', alignItems: 'center', justifyContent: 'center', boxShadow: `0 0 22px ${c}` }}>
    <svg width={size * 0.6} height={size * 0.6} viewBox="0 0 24 24"><path d="M4 12.5l5 5L20 6.5" fill="none" stroke="#fff" strokeWidth={3.6} strokeLinecap="round" strokeLinejoin="round" /></svg>
  </span>
);
/* a shot-local chip: pops in at a, leaves with the shot */
const ShotChip: React.FC<{ t: number; id: string; at: number; y?: number; children: React.ReactNode; border?: string; size?: number }> = ({ t, id, at, y = 1452, children, border, size = 31 }) => {
  if (shotAt(t).id !== id) return null;
  const a = pop(t, at, 0.28); const out = 1 - seg(t, S[id].end - 0.1, S[id].end);
  return <Chip x={76} y={y} s={a} o={clamp(a * 2) * out} size={size} border={border}>{children}</Chip>;
};

/* the bus story is what he told the board (decision 26-0186: "Klageren har oplyst"); Movia's side is the photo.
   A small label from the boarding shot to the flash says so (Mads 22 Dec 2026, review A2) */
const HisAccount: React.FC<{ t: number }> = ({ t }) => {
  const a = S.board.start + 0.6, b = CUE.flash;
  if (t < a || t >= b) return null;
  const o = seg(t, a, a + 0.3) * (1 - seg(t, b - 0.25, b));
  return <div style={{ ...abs, left: 76, top: 1376, opacity: o, display: 'inline-flex', alignItems: 'center', gap: 10, padding: '7px 16px', borderRadius: 10, background: 'rgba(8,14,19,.72)', border: '2px solid rgba(255,255,255,.18)', fontSize: 27, fontWeight: 700, color: 'rgba(255,255,255,.92)', whiteSpace: 'nowrap' }}>Hans forklaring</div>;
};

/* ---------------------------------------------------------------- the photo: the frozen frame gets a white border,
   tilts a little and becomes a print. Then a circle round the dog, and one round the empty bag. Our drawing, not the real photo. */
const PhotoFrame: React.FC<{ t: number; plate?: boolean }> = ({ t, plate }) => {
  const id = shotAt(t).id;
  if (id !== 'photo' && id !== 'freeze') return null;
  if (t < CUE.flash) return null;
  const flash = Math.exp(-(t - CUE.flash) * 7);
  const k = E.out(seg(t, CUE.flash + 0.08, CUE.flash + 0.5));
  const box = { x: lerp(0, 92, k), y: lerp(0, 560, k), w: lerp(1080, 896, k), h: lerp(1920, 830, k) };
  const rot = lerp(0, -2.2, k);
  const r1 = pop(t, CUE.ring1, 0.35), r2 = pop(t, CUE.ring2, 0.35);
  /* the plate: the dog and the empty bag where Blender drew them (points.json); cut 1: projected from the three.js scene */
  const f = Math.round(t * FPS);
  const [dx, dy] = plate ? (pin('dog', f) ?? [765, 902]) : project([DOG_LAP[0] + 0.02, DOG_LAP[1] + 0.22, DOG_LAP[2]], t);
  const [bx, by] = plate ? (pin('bag', f) ?? [371, 878]) : project([BAG_SEAT[0], BAG_SEAT[1] + 0.16, BAG_SEAT[2]], t);
  const ring = (x: number, y: number, R: number, s: number, col: string) => s > 0 ? (
    <div style={{ ...abs, left: x - R, top: y - R, width: R * 2, height: R * 2, borderRadius: '50%', border: `9px solid ${col}`, scale: String(lerp(1.5, 1, clamp(s))), opacity: clamp(s * 2), boxShadow: `0 0 30px ${col}aa, inset 0 0 20px ${col}55` }} />
  ) : null;
  return (
    <>
      {/* outside the print goes dark */}
      <div style={{ ...abs, inset: 0, background: `rgba(4,7,10,${0.78 * k})`, clipPath: k > 0.01 ? `polygon(0 0, 100% 0, 100% 100%, 0 100%, 0 0, ${box.x}px ${box.y}px, ${box.x}px ${box.y + box.h}px, ${box.x + box.w}px ${box.y + box.h}px, ${box.x + box.w}px ${box.y}px, ${box.x}px ${box.y}px)` : undefined }} />
      {/* the white border of the print */}
      <div style={{ ...abs, left: box.x, top: box.y, width: box.w, height: box.h, rotate: `${rot}deg`, border: `${lerp(0, 22, k)}px solid #f4f1ea`, borderBottomWidth: lerp(0, 92, k), boxShadow: `0 30px 80px rgba(0,0,0,${0.6 * k})`, boxSizing: 'border-box' }}>
        <div style={{ ...abs, left: 0, right: 0, bottom: -76, textAlign: 'center', fontSize: 34, fontWeight: 800, color: '#2a3138', opacity: k }}>Foto fra kontrollen <span style={{ fontWeight: 600, color: '#6b737b' }}>(tegnet af os)</span></div>
      </div>
      {ring(dx, dy, 150, r1, C.signal)}
      {r1 > 0 ? <Chip x={clamp(dx - 120, 76, 760)} y={dy - 232} s={r1} o={clamp(r1 * 2)} size={34} border="rgba(246,196,25,.8)"><Dot c={C.signal} /><span>Hunden: på skødet</span></Chip> : null}
      {ring(bx, by, 125, r2, '#ff5a48')}
      {r2 > 0 ? <Chip x={clamp(bx - 110, 76, 760)} y={by + 140} s={r2} o={clamp(r2 * 2)} size={34} border="rgba(255,90,72,.8)"><Dot c="#ff5a48" /><span>Ikke i tasken</span></Chip> : null}
      {/* the flash itself */}
      {flash > 0.01 ? <div style={{ ...abs, inset: 0, background: '#fff', opacity: flash * 0.95 }} /> : null}
    </>
  );
};

/* ---------------------------------------------------------------- the slip on the lap: why, and how much */
const SlipFacts: React.FC<{ t: number; plate?: boolean }> = ({ t, plate }) => {
  if (shotAt(t).id !== 'slip') return null;
  const a = pop(t, CUE.slipLand + 0.05, 0.3), b = t >= CUE.amount ? E.in(seg(t, CUE.amount - 0.1, CUE.amount)) : 0;
  /* the plate: the slip lies on the bag mid-frame, so the badge sits under it, never on the slip's own text */
  const sp = plate ? pin('slip', Math.round(t * FPS)) : null;
  const by = plate ? clamp((sp ? sp[1] : 946) + 330, 1180, 1300) : 1040;
  const cy = plate ? by + 125 : 1372;
  return (
    <>
      {a > 0 ? <Chip x={76} y={cy} s={a} o={clamp(a * 2)} size={33}><span>Hund uden taske</span><span style={{ color: C.signal }}>= børnebillet</span></Chip> : null}
      {b > 0 ? (
        <div style={{ ...abs, left: 540, top: by, translate: '-50% -50%', rotate: '-6deg', scale: String(lerp(2.3, 1, b)), opacity: clamp(b * 2.5) }}>
          <div style={{ display: 'inline-flex', alignItems: 'baseline', gap: 16, padding: '10px 34px 14px', borderRadius: 22, border: '8px solid #ff5a48', background: 'rgba(40,6,4,.9)', color: '#ff6f5e', whiteSpace: 'nowrap', boxShadow: '0 10px 30px rgba(2,6,10,.6)' }}>
            <span style={{ fontSize: 40, fontWeight: 800, letterSpacing: '.12em' }}>MOVIA</span>
            <span style={{ fontSize: 120, fontWeight: 900, fontStretch: '108%', letterSpacing: '-.01em' }}>500 kr.</span>
          </div>
        </div>
      ) : null}
    </>
  );
};

/* ---------------------------------------------------------------- the rule as a picture: the trip from stop to stop.
   The bag has to cover ALL of it; the check is a point on the way, and that point counts too. */
const Route: React.FC<{ t: number }> = ({ t }) => {
  if (shotAt(t).id !== 'route') return null;
  const st = S.route.start;
  const show = E.out(seg(t, st, st + 0.3));
  const fill = E.inOut(seg(t, CUE.route, CUE.route + 0.9));
  const chk = pop(t, CUE.checkpt, 0.35);
  const X0 = 150, X1 = 930, Y = 1080, CX = lerp(X0, X1, 0.58);
  const fx = lerp(X0, X1, fill);
  const stop = (x: number, label: string) => (
    <>
      <div style={{ ...abs, left: x - 22, top: Y - 22, width: 44, height: 44, borderRadius: 99, background: '#0b1217', border: '7px solid #fff' }} />
      <div style={{ ...abs, left: x, top: Y + 44, translate: '-50% 0', fontSize: 32, fontWeight: 750 as any, color: 'rgba(255,255,255,.85)', whiteSpace: 'nowrap' }}>{label}</div>
    </>
  );
  return (
    <div style={{ ...abs, inset: 0, opacity: show }}>
      <div style={{ ...abs, left: 60, top: 860, width: 960, height: 420, borderRadius: 30, background: 'rgba(7,12,18,.9)', border: '2px solid rgba(255,255,255,.14)', boxShadow: '0 18px 50px rgba(2,6,10,.5)' }} />
      <div style={{ ...abs, left: 110, top: 900, fontSize: 36, fontWeight: 800, color: C.signal }}>Gratis kun i tasken hele turen</div>
      <div style={{ ...abs, left: X0, top: Y - 7, width: X1 - X0, height: 14, borderRadius: 7, background: 'rgba(255,255,255,.18)' }} />
      <div style={{ ...abs, left: X0, top: Y - 9, width: fx - X0, height: 18, borderRadius: 9, background: C.signal, boxShadow: `0 0 26px ${C.signal}` }} />
      {stop(X0, 'Påstigning')}{stop(X1, 'Afstigning')}
      {/* the bag riding along the line */}
      <div style={{ ...abs, left: fx - 40, top: Y - 104, width: 80, height: 62, borderRadius: 16, background: '#4f7486', border: '4px solid #24303a', boxShadow: '0 6px 16px rgba(0,0,0,.5)' }}>
        <div style={{ ...abs, left: 24, top: -22, width: 32, height: 30, borderRadius: '50% 50% 40% 40%', background: '#c98a4b' }} />
      </div>
      {/* the check on the way */}
      <div style={{ ...abs, left: CX - 30, top: Y - 30, width: 60, height: 60, borderRadius: 99, background: chk > 0 ? '#ff5a48' : '#3a444c', border: '6px solid #fff', scale: String(1 + (chk > 0 ? Math.max(0, 1.2 - chk) * 0.4 : 0)), boxShadow: chk > 0 ? '0 0 40px #ff5a48' : 'none' }} />
      <div style={{ ...abs, left: CX, top: Y + 44, translate: '-50% 0', fontSize: 34, fontWeight: 850 as any, color: chk > 0 ? '#ff8a7c' : 'rgba(255,255,255,.6)', whiteSpace: 'nowrap' }}>Kontrol</div>
      {chk > 0 ? <div style={{ ...abs, left: CX, top: Y + 98, translate: '-50% 0', scale: String(chk), opacity: clamp(chk * 2), fontSize: 30, fontWeight: 700, color: 'rgba(255,255,255,.85)', whiteSpace: 'nowrap' }}>gælder også her</div> : null}
    </div>
  );
};

/* the plate: the route is drawn in Blender on the desk (a line from the slip up the desk, three stops, the middle
   one red); here only its labels, pinned to the stops, and the rule as a chip */
const Route3D: React.FC<{ t: number }> = ({ t }) => {
  if (shotAt(t).id !== 'route') return null;
  const f = Math.round(t * FPS);
  const a = pin('rstart', f), c = pin('rcheck', f), b = pin('rend', f);
  const show = E.out(seg(t, CUE.route - 0.1, CUE.route + 0.3)), out = 1 - seg(t, S.route.end - 0.1, S.route.end);
  const grow = seg(t, CUE.route, CUE.route + 0.9);
  const chk = pop(t, CUE.checkpt, 0.35);
  const label = (p: [number, number] | null, text: string, o: number, col = 'rgba(255,255,255,.92)', size = 34) => p && o > 0 ? (
    <div style={{ ...abs, left: p[0] + 58, top: p[1], translate: '0 -50%', opacity: o * out, fontSize: size, fontWeight: 800, color: col, textShadow: SHADOW, whiteSpace: 'nowrap' }}>{text}</div>
  ) : null;
  return (
    <>
      {label(a, 'Påstigning', show)}
      {label(b, 'Afstigning', show * clamp(grow * 3 - 2))}
      {c && chk > 0 ? (
        <div style={{ ...abs, left: c[0] + 58, top: c[1], translate: '0 -50%', opacity: clamp(chk * 2) * out, scale: String(lerp(0.85, 1, clamp(chk))), transformOrigin: '0% 50%', textShadow: SHADOW, whiteSpace: 'nowrap' }}>
          <div style={{ fontSize: 36, fontWeight: 850 as any, color: '#ff8a7c' }}>Kontrol</div>
          <div style={{ fontSize: 30, fontWeight: 700, color: 'rgba(255,255,255,.9)' }}>gælder også her</div>
        </div>
      ) : null}
      {/* no rule chip here: it sat on the slip, and the caption already says it */}
    </>
  );
};

const EndCard: React.FC<{ t: number }> = ({ t }) => {
  if (shotAt(t).id !== 'send') return null;
  const k = E.out(seg(t, CUE.endCard, CUE.endCard + 0.4));
  return (
    <div style={{ ...abs, left: 60, top: 560, width: 880, opacity: k, translate: `0 ${(1 - k) * 24}px`, background: 'rgba(7,12,18,.9)', border: '2px solid rgba(255,255,255,.16)', borderRadius: 28, padding: '30px 36px 32px', boxShadow: '0 18px 50px rgba(2,6,10,.5)' }}>
      <div style={{ fontSize: 42, fontWeight: 750 as any, color: C.signal, lineHeight: 1.2, marginBottom: 6 }}>Læs mere på</div>
      <div style={{ fontSize: 98, fontWeight: 900, fontStretch: '108%', letterSpacing: '-.035em', lineHeight: 1 }}>afgiftsklage.dk</div>
      <div style={{ marginTop: 12, fontSize: 32, fontWeight: 650 as any, color: 'rgba(255,255,255,.9)', lineHeight: 1.25 }}>Flere rigtige sager om kontrolafgifter · @afgiftsklage</div>
      <div style={{ marginTop: 14, fontSize: 28, fontWeight: 600, color: 'rgba(255,255,255,.8)', lineHeight: 1.32 }}>Kilde: Ankenævnet for Bus, Tog og Metro,<br />afgørelse 26-0186 (2. september 2026).<br />Rejsereglerne om små hunde i taske.</div>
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

const DARK = new Set(['complain', 'rule', 'route', 'lost']);
const Grade: React.FC<{ t: number; grain: string }> = ({ t, grain }) => {
  const f = Math.round(t * FPS);
  const id = shotAt(t).id; const dark = DARK.has(id);
  return (
    <>
      {/* the caption scrim: the top goes deep behind the text. Lighter on the dark sets. */}
      <div style={{ ...abs, inset: 0, background: dark ? 'linear-gradient(to bottom, rgba(5,9,13,.86) 0%, rgba(5,9,13,.62) 20%, rgba(5,9,13,0) 36%)' : 'linear-gradient(to bottom, rgba(10,30,60,.74) 0%, rgba(10,30,60,.58) 20%, rgba(10,30,60,.2) 34%, rgba(10,30,60,0) 46%)' }} />
      <div style={{ ...abs, inset: 0, background: dark ? 'linear-gradient(to top, rgba(5,9,13,.62) 0%, rgba(5,9,13,0) 24%)' : 'linear-gradient(to top, rgba(5,9,13,.4) 0%, rgba(5,9,13,0) 20%)' }} />
      <div style={{ ...abs, inset: 0, background: `radial-gradient(120% 80% at 50% 52%, rgba(0,0,0,0) 55%, rgba(0,0,0,${dark ? 0.4 : 0.2}) 100%)` }} />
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

export const Overlay: React.FC<{ grain: string; clean?: boolean; plate?: boolean }> = ({ grain, clean, plate }) => {
  const t = useCurrentFrame() / FPS;
  return (
    <AbsoluteFill style={{ fontFamily: 'Archivo', color: '#fff' }}>
      <Grade t={t} grain={grain} />
      {clean ? null : (
        <>
          <PhotoFrame t={t} plate={plate} />
          <Rewind t={t} /><Tag t={t} /><StoryTag t={t} /><Captions t={t} />
          <HisAccount t={t} />
          <ShotChip t={t} id="board" at={S.board.start + 0.35}><span>Movia</span><span style={{ color: C.signal }}>· linje 400S</span></ShotChip>
          <ShotChip t={t} id="free" at={CUE.ruleChip} border="rgba(53,194,122,.8)" size={34}><Tick size={38} /><span>Lille hund i taske</span><span style={{ color: '#5fe39a' }}>= gratis</span></ShotChip>
          <ShotChip t={t} id="check" at={S.check.start + 0.3}><span>Kontrollen stiger på</span><span style={{ color: C.signal }}>· Ishøj St. kl. 09.36</span></ShotChip>
          <SlipFacts t={t} plate={plate} />
          <ShotChip t={t} id="complain" at={CUE.claim}><span style={{ color: C.signal, fontWeight: 800 }}>Klagerens forklaring</span><span style={{ color: C.muted }}>· sag 26-0186</span></ShotChip>
          <ShotChip t={t} id="rule" at={CUE.boardChip} y={1372} size={30}><span>Ankenævnet for Bus, Tog og Metro</span></ShotChip>
          <ShotChip t={t} id="rule" at={CUE.boardChip + 0.25} size={28}><span style={{ color: C.muted }}>afgør klager, når selskabet har sagt nej</span></ShotChip>
          {plate ? <Route3D t={t} /> : <Route t={t} />}
          <ShotChip t={t} id="lost" at={CUE.stand + 0.1} size={28} y={plate ? 472 : 1660}><Dot c={C.lose} /><span>Afgørelse 26-0186</span><span style={{ color: C.muted }}>· 2. september 2026</span></ShotChip>
          <ShotChip t={t} id="tip" at={CUE.hopOff + 0.1} border="rgba(53,194,122,.8)" size={34}><Tick size={38} /><span>I tasken, til I står af</span></ShotChip>
          <EndCard t={t} />
        </>
      )}
    </AbsoluteFill>
  );
};
