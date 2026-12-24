/* Everything flat on top of the 3D picture: captions (word by word, timed to the voice), the tags over the four heads
   (what you think, then the count), chips with the facts that are not spoken, the end card, and the grade.
   Instagram safe zone: text stays between y 250 and 1520, and left of x 960 between y 1100 and 1700. */
import React from 'react';
import { AbsoluteFill, useCurrentFrame } from 'remotion';
import { C, CUE, E, FPS, LINES, S, WORDS, clamp, lerp, ring, rnd, seg, shotAt } from './lib';
import { DESK_SLIP, SLIP_LAP, project } from './story';
import { BENCH, FAMILY } from './parts';

const abs: React.CSSProperties = { position: 'absolute' };
const SHADOW = '0 2px 0 rgba(3,7,12,.7), 0 6px 26px rgba(3,7,12,.95), 0 0 70px rgba(3,7,12,.7)';
const pop = (t: number, a: number, d = 0.3) => (t < a ? 0 : E.back(seg(t, a, a + d)));

/* ---------------------------------------------------------------- captions */
const hue = (key: string, w: string) => {
  const bare = w.replace(/[.,?:]/g, '').toLowerCase();
  if (key === 'think' && bare === 'gratis') return '#fff';
  if (key === 'rule2' && bare === 'tre') return '#ff7a6b';
  if (key === 'rule1' && (bare === 'to' || bare === 'gratis')) return '#5fe3a0';
  if (key === 'lose1' && bare === 'taber') return '#ff7a6b';
  if (key === 'pay2') return '#ff7a6b';
  if (key === 'tip2' && bare === 'tredje') return C.signal;
  if (/\d/.test(w) || w === 'kr.' || bare === 'tre' || bare === 'én') return C.signal;
  return '#fff';
};
const Word: React.FC<{ t: number; w: { key: string; w: string; s: number } }> = ({ t, w }) => {
  const k = w.key === 'hook1' ? 1 : seg(t, w.s - 0.04, w.s + 0.05);   // the whole first line is up on frame 0: the cover frame, and most people start muted
  return <span style={{ display: 'inline-block', opacity: k, translate: `0 ${(1 - E.out(k)) * 14}px`, color: hue(w.key, w.w), marginRight: '0.24em', whiteSpace: 'nowrap' }}>{w.w}</span>;
};
/* a caption shows one sentence pair at a time: two chunks that belong together share the box */
const PAIRS: Record<string, string> = { hook2: 'hook1', set2: 'set1', tap2: 'tap1', rule2: 'rule1', slip2: 'slip1', pay2: 'pay1', lose2: 'lose1', tip2: 'tip1' };
const Captions: React.FC<{ t: number }> = ({ t }) => {
  const heads = LINES.filter((l) => !PAIRS[l.key]);
  const i = heads.findIndex((l, n) => t >= l.start - 0.05 && t < (heads[n + 1]?.start ?? 999) - 0.05);
  if (i < 0) return null;
  const head = heads[i]; const next = heads[i + 1];
  const keys = [head.key, ...Object.keys(PAIRS).filter((k) => PAIRS[k] === head.key)];
  const last = LINES.filter((l) => keys.includes(l.key)).slice(-1)[0];
  const to = Math.min((next?.start ?? 999) - 0.05, last.end + 0.95);
  const o = clamp((to - t) / 0.1);
  const words = WORDS.filter((w) => keys.includes(w.key));
  const big = head.key === 'hook1';
  // 22 Dec review: in the over-shoulder shot (slip, pay) the usual caption place covers her "✓ 1 voksen" tag, so those two captions sit low, over the seat backs and his jacket
  const low = head.key === 'slip1' || head.key === 'pay1';
  return <div style={{ ...abs, left: 76, top: low ? 1180 : 322, width: 930, fontWeight: 800, fontStretch: '106%', lineHeight: 1.1, letterSpacing: '-.018em', textShadow: SHADOW, opacity: o, fontSize: big ? 84 : head.key === 'send' ? 66 : 72 }}>{words.map((w, n) => <Word key={n} t={t} w={w} />)}</div>;
};

/* ---------------------------------------------------------------- small pieces */
const Tag: React.FC<{ t: number }> = ({ t }) => (
  <div style={{ ...abs, left: 76, top: 252, opacity: 1 - seg(t, S.fix.start - 0.1, S.fix.start + 0.1) }}>
    <div style={{ display: 'inline-block', fontSize: 29, fontWeight: 750 as any, letterSpacing: '.14em', textTransform: 'uppercase', color: '#11161b', background: C.signal, padding: '8px 16px 7px', borderRadius: 6 }}>Ægte sag fra Ankenævnet</div>
  </div>
);
/* corner tag (Reels 18-27, Mads 7 Dec 2026): from 3.0 s, gone before the end card's last seconds */
const StoryTag: React.FC<{ t: number }> = ({ t }) => (
  <div style={{ ...abs, right: 76, top: 262, opacity: 0.62 * seg(t, 3.0, 3.4) * (1 - seg(t, S.send.end - 2.2, S.send.end - 1.9)), fontSize: 26, fontWeight: 650 as any, letterSpacing: '.04em', color: 'rgba(255,255,255,.9)', textShadow: SHADOW, whiteSpace: 'nowrap' }}>Afgiftsklage · historie 22</div>
);
const Chip: React.FC<{ x: number; y: number; o?: number; s?: number; children: React.ReactNode; border?: string; size?: number; origin?: string }> = ({ x, y, o = 1, s = 1, children, border = 'rgba(255,255,255,.22)', size = 38, origin = '0% 50%' }) => (
  <div style={{ ...abs, left: x, top: y, opacity: o, scale: String(s), transformOrigin: origin, display: 'inline-flex', alignItems: 'center', gap: 14, padding: '11px 22px', borderRadius: 14, background: 'rgba(8,14,19,.88)', border: `2px solid ${border}`, fontSize: size, fontWeight: 700, color: '#fff', whiteSpace: 'nowrap', boxShadow: '0 12px 34px rgba(2,6,10,.6)', fontVariantNumeric: 'tabular-nums' }}>{children}</div>
);
const Dot: React.FC<{ c: string }> = ({ c }) => <span style={{ width: 16, height: 16, borderRadius: 99, background: c, display: 'inline-block', boxShadow: `0 0 18px ${c}` }} />;

/* ---------------------------------------------------------------- the tags over the four heads
   think: three white "gratis" tags (what you think). rule: the count: "1 voksen", then the first two children turn
   green, the third turns red. The tags are pinned to the heads with the same camera as the 3D. */
type TagLook = { text: string; col: string; bg: string; s: number; o: number; dy: number; mark?: string };
const headAt = (i: number): [number, number, number] => [BENCH.x, BENCH.y + FAMILY[i].scale * 1.62 + 0.1, BENCH.z[i]];
const tagLook = (t: number, id: string, i: number): TagLook | null => {
  const white = { col: '#0f1820', bg: 'rgba(255,255,255,.94)' };
  const green = { col: '#fff', bg: '#1f9a5c' }, red = { col: '#fff', bg: '#d8402f' }, yellow = { col: '#11161b', bg: C.signal };
  if (id === 'think') {
    if (i === 0) return null;
    const a = CUE.gratis1 + (i - 1) * 0.12; const s = pop(t, a, 0.3);
    return s > 0 ? { text: 'gratis', ...white, s, o: clamp(s * 2), dy: 0 } : null;
  }
  if (id === 'rule') {
    if (i === 0) { const s = pop(t, CUE.cAdult, 0.3); return s > 0 ? { text: '1 voksen', ...yellow, s, o: clamp(s * 2), dy: 0, mark: '✓' } : null; }
    const at = [0, CUE.cKid1, CUE.cKid2, CUE.cKid3][i];
    const on = t >= at; const k = pop(t, at, 0.3);
    if (i < 3) return on ? { text: 'gratis', ...green, s: 1 + (k - 1) * 0.3 + Math.max(0, 1 - (t - at) * 4) * 0.12, o: 1, dy: 0, mark: '✓' } : { text: 'gratis', ...white, s: 1, o: 1, dy: 0 };
    return on ? { text: 'ingen billet', ...red, s: 1 + Math.max(0, 1 - (t - at) * 3) * 0.18, o: 1, dy: ring(t, at, 10, 7, 6), mark: '✗' } : { text: 'gratis', ...white, s: 1, o: 1, dy: 0 };
  }
  if (id === 'slip' && i === 3) {
    const o = 1 - seg(t, CUE.slipToYou - 0.1, CUE.slipToYou + 0.2);
    return o > 0 ? { text: 'ingen billet', ...red, s: 1, o, dy: 0, mark: '✗' } : null;
  }
  return null;
};
const HeadTags: React.FC<{ t: number }> = ({ t }) => {
  const id = shotAt(t).id;
  if (id !== 'think' && id !== 'rule' && id !== 'slip') return null;
  return (
    <>
      {FAMILY.map((_, i) => {
        const l = tagLook(t, id, i); if (!l) return null;
        const [x, y] = project(headAt(i), t);
        return (
          <div key={i} style={{ ...abs, left: x, top: y - 8 + l.dy, translate: '-50% -100%', scale: String(l.s), transformOrigin: '50% 100%', opacity: l.o }}>
            <div style={{ display: 'inline-flex', alignItems: 'center', gap: 8, padding: '7px 16px 6px', borderRadius: 99, background: l.bg, color: l.col, fontSize: i === 0 ? 34 : 32, fontWeight: 850 as any, whiteSpace: 'nowrap', boxShadow: '0 8px 22px rgba(2,6,10,.45)' }}>
              {l.mark ? <span style={{ fontWeight: 900 }}>{l.mark}</span> : null}{l.text}
            </div>
            <div style={{ width: 0, height: 0, margin: '0 auto', borderLeft: '10px solid transparent', borderRight: '10px solid transparent', borderTop: `12px solid ${l.bg}` }} />
          </div>
        );
      })}
    </>
  );
};

/* ---------------------------------------------------------------- facts that are not spoken */
const Facts: React.FC<{ t: number; plate?: boolean }> = ({ t, plate }) => {
  const id = shotAt(t).id;
  if (id === 'hook') {
    const a = pop(t, 0.25, 0.3);
    return <Chip x={76} y={1452} s={a} o={clamp(a * 2) * (1 - seg(t, CUE.rewind - 0.1, CUE.rewind))} size={31}><span style={{ color: C.signal, fontWeight: 800 }}>Movia · bus 14</span><span style={{ color: C.muted }}>· 1 voksen og 3 børn</span></Chip>;
  }
  if (id === 'rule') {
    const a = pop(t, CUE.cKid3 + 0.35, 0.3);
    return <Chip x={76} y={1452} s={a} o={clamp(a * 2)} size={31}><span>1 betalende voksen</span><span style={{ color: '#5fe3a0', fontWeight: 800 }}>= højst 2 gratis børn under 12</span></Chip>;
  }
  if (id === 'slip') {
    const a = pop(t, CUE.slipToYou + 0.4, 0.3);
    // the low caption is three lines here and ends at y 1418: the chip sits under it, or it covers the last word ("du.")
    const [x, y] = plate ? [136, 0] : project(SLIP_LAP, t);
    return a > 0 ? <Chip x={clamp(x - 60, 76, 560)} y={clamp(y + 70, 1438, 1450)} s={a} o={clamp(a * 2)} size={32} border="rgba(234,75,60,.7)"><Dot c={C.lose} /><span style={{ fontWeight: 800 }}>500 kr.</span><span style={{ color: C.muted }}>børnetakst · til den voksne</span></Chip> : null;
  }
  if (id === 'klage') {
    const a = pop(t, CUE.letter + 0.5, 0.3);
    return <Chip x={76} y={1372} s={a} o={clamp(a * 2)} size={30}><span style={{ color: C.signal, fontWeight: 800 }}>Ankenævnet</span><span style={{ color: C.muted }}>for Bus, Tog og Metro</span></Chip>;
  }
  if (id === 'lose') {
    const a = pop(t, CUE.stamp + 0.35, 0.3);
    const [x, y] = plate ? [306, 1420] : project([DESK_SLIP[0], 0, DESK_SLIP[2] + 0.13], t);
    return a > 0 ? <Chip x={clamp(x - 230, 76, 560)} y={clamp(y + 20, 900, 1440)} s={a} o={clamp(a * 2)} size={30}><span>Afgørelse 25-0152</span><span style={{ color: C.muted }}>· 29. okt. 2025</span></Chip> : null;
  }
  if (id === 'fix') {
    const a = pop(t, CUE.okScreen, 0.3);
    const [x, y] = plate ? [326, 1360] : project([0.2, 2.6, 0.2], t);
    return a > 0 ? <Chip x={clamp(x - 250, 76, 560)} y={clamp(y - 60, 700, 1300)} s={a} o={clamp(a * 2) * (1 - seg(t, S.fix.end - 0.12, S.fix.end))} border="rgba(53,194,122,.8)"><Dot c={C.win} /><span>1 voksen</span><span style={{ color: C.signal }}>+ 1 barn</span></Chip> : null;
  }
  return null;
};

const EndCard: React.FC<{ t: number }> = ({ t }) => {
  if (shotAt(t).id !== 'send') return null;
  const k = E.out(seg(t, CUE.endCard, CUE.endCard + 0.4));
  return (
    <div style={{ ...abs, left: 60, top: 600, width: 880, opacity: k, translate: `0 ${(1 - k) * 24}px`, background: 'rgba(7,12,18,.9)', border: '2px solid rgba(255,255,255,.16)', borderRadius: 28, padding: '30px 36px 32px', boxShadow: '0 18px 50px rgba(2,6,10,.5)' }}>
      <div style={{ fontSize: 42, fontWeight: 750 as any, color: C.signal, lineHeight: 1.2, marginBottom: 6 }}>Læs mere på</div>
      <div style={{ fontSize: 98, fontWeight: 900, fontStretch: '108%', letterSpacing: '-.035em', lineHeight: 1 }}>afgiftsklage.dk</div>
      <div style={{ marginTop: 12, fontSize: 32, fontWeight: 650 as any, color: 'rgba(255,255,255,.9)', lineHeight: 1.25 }}>Flere rigtige sager om kontrolafgifter · @afgiftsklage</div>
      <div style={{ marginTop: 18, fontSize: 28, fontWeight: 600, color: 'rgba(255,255,255,.8)', lineHeight: 1.32 }}>Kilde: Ankenævnet for Bus, Tog og Metro,<br />afgørelse 25-0152 (29. okt. 2025).<br />Rejsereglerne pkt. 2.2 og 2.7.3.1.<br />Basiskort: rejsekort.dk.</div>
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
  const id = shotAt(t).id; const dark = id === 'klage' || id === 'lose';
  return (
    <>
      {/* the caption scrim: deep blue behind the text in daylight, near black on the dark desk */}
      <div style={{ ...abs, inset: 0, background: dark ? 'linear-gradient(to bottom, rgba(5,9,13,.86) 0%, rgba(5,9,13,.62) 20%, rgba(5,9,13,0) 36%)' : 'linear-gradient(to bottom, rgba(10,38,84,.74) 0%, rgba(10,38,84,.58) 20%, rgba(10,38,84,.2) 34%, rgba(10,38,84,0) 46%)' }} />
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

/* plate = the Blender pro-look plate: the counter's tags are 3D objects in the picture (no flat HeadTags), and the
   fact chips sit at fixed places instead of following cut 1's three.js camera */
export const Overlay: React.FC<{ grain: string; clean?: boolean; plate?: boolean }> = ({ grain, clean, plate }) => {
  const t = useCurrentFrame() / FPS;
  return (
    <AbsoluteFill style={{ fontFamily: 'Archivo', color: '#fff' }}>
      <Grade t={t} grain={grain} />
      {clean ? null : <><Rewind t={t} /><Tag t={t} /><StoryTag t={t} /><Captions t={t} />{plate ? null : <HeadTags t={t} />}<Facts t={t} plate={plate} /><EndCard t={t} /></>}
    </AbsoluteFill>
  );
};
void lerp;
