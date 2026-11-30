import React from 'react';
import { MIX, duck, type Stem } from './mix';
import { AbsoluteFill, cancelRender, continueRender, delayRender, Easing, interpolate, Sequence, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import { Audio } from '@remotion/media';
import { loadFont } from '@remotion/fonts';
import { CLOCK_CHECK, CLOCK_INSP, COUNT_WORDS, DURATION, FPS, hhmmss, LINES, shotAt, T, VOICE } from './timeline';
import { pt, quad, quadTransform } from './track';

loadFont({ family: 'Archivo', url: staticFile('fonts/archivo.woff2'), weight: '100 900', stretch: '62% 125%' });

export type Reel6Props = { voice: boolean; stem?: Stem };

/* ------------------------------------------------------------------ helpers */
const C = { night: '#0e1a28', deep: '#081120', signal: '#f6c419', win: '#2fae6e', lose: '#e0493d', ink: '#142030', paper: '#f3f1ec', muted: '#c3ccd8' };
const OUT = Easing.bezier(0.23, 1, 0.32, 1);
const SPRING = Easing.bezier(0.3, 1.5, 0.5, 1);
const LIN = Easing.linear;
const ip = (t: number, i: number[], o: number[], easing: (n: number) => number = OUT) =>
  interpolate(t, i, o, { extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing });
const popIn = (t: number, a: number, from = 0.4) => ({ opacity: ip(t, [a, a + 0.12], [0, 1], LIN), scale: ip(t, [a, a + 0.34], [from, 1], SPRING) });
const abs: React.CSSProperties = { position: 'absolute' };
const SHADOW = '0 2px 0 rgba(4,9,18,.6), 0 6px 26px rgba(4,9,18,.9), 0 0 60px rgba(4,9,18,.6)';
const pad = (n: number) => String(n).padStart(4, '0');

/* ------------------------------------------------------------------ the 3D plate */
const Plate: React.FC<{ frame: number }> = ({ frame }) => {
  const ref = React.useRef<HTMLCanvasElement>(null);
  const src = staticFile(`plates/f${pad(frame)}.jpg`);
  React.useLayoutEffect(() => {
    const h = delayRender('plate ' + src, { timeoutInMilliseconds: 60000 });
    let live = true;
    fetch(src).then((r) => r.blob()).then((bl) => createImageBitmap(bl)).then((bmp) => {
      if (live && ref.current) ref.current.getContext('2d', { willReadFrequently: true })!.drawImage(bmp, 0, 0, 1080, 1920);
      bmp.close(); continueRender(h);
    }).catch((e) => cancelRender(e));
    return () => { live = false; continueRender(h); };
  }, [src]);
  return <canvas ref={ref} width={1080} height={1920} style={{ ...abs, left: 0, top: 0, width: 1080, height: 1920 }} />;
};
/* daylight plates are brighter: a deeper top band keeps the captions readable */
const Grade: React.FC = () => (
  <>
    <div style={{ ...abs, inset: 0, background: 'linear-gradient(to bottom, rgba(8,14,26,.78) 0%, rgba(8,14,26,.5) 22%, rgba(8,14,26,0) 38%)' }} />
    <div style={{ ...abs, inset: 0, background: 'linear-gradient(to top, rgba(8,14,26,.4) 0%, rgba(8,14,26,0) 20%)' }} />
  </>
);

/* ------------------------------------------------------------------ tag and captions */
const Tag: React.FC<{ t: number }> = ({ t }) => {
  if (t >= 2.6) return null;
  return (
    <div style={{ ...abs, left: 76, top: 250, opacity: ip(t, [2.35, 2.55], [1, 0], LIN) }}>
      <div style={{ display: 'inline-block', fontSize: 30, fontWeight: 700, letterSpacing: '.14em', textTransform: 'uppercase', color: C.night, background: C.signal, padding: '8px 16px 7px', borderRadius: 6, fontStretch: '100%' }}>Ægte sag fra Ankenævnet</div>
    </div>
  );
};
const Captions: React.FC<{ t: number }> = ({ t }) => {
  const line = LINES.find((l) => t >= l.from && t < l.to);
  if (!line) return null;
  const top = t < 2.6 ? 330 : 290;
  return (
    <div style={{ ...abs, left: 76, top, width: 900, fontSize: 74, fontWeight: 800, fontStretch: '108%', lineHeight: 1.08, letterSpacing: '-.018em', textShadow: SHADOW, opacity: ip(t, [line.to - 0.12, line.to], [1, 0], LIN) }}>
      {line.words.map(([w, at], i) => (
        <span key={i} style={{ display: 'inline-block', marginRight: '.25em', opacity: ip(t, [at, at + 0.12], [0, 1], LIN), translate: `0px ${ip(t, [at, at + 0.3], [20, 0])}px`, color: line.hi.includes(i) ? C.signal : '#fff' }}>{w}</span>
      ))}
    </div>
  );
};

/* ------------------------------------------------------------------ small parts */
const Check: React.FC<{ size: number; w: number; draw: number; color?: string }> = ({ size, w, draw, color = '#fff' }) => (
  <svg width={size} height={size} viewBox="0 0 100 100" style={{ display: 'block' }}>
    <path d="M22 53 L42 72 L79 30" fill="none" stroke={color} strokeWidth={w} strokeLinecap="round" strokeLinejoin="round" strokeDasharray={90} strokeDashoffset={90 * (1 - draw)} />
  </svg>
);
const Bubble: React.FC<{ at: [number, number]; t: number; born: number; until?: number; bg: string; fg?: string; size?: number; children: React.ReactNode; lift?: number; minX?: number; maxX?: number }> = ({ at, t, born, until = 999, bg, fg = '#fff', size = 40, children, lift = 30, minX = 240, maxX = 840 }) => {
  if (t < born || t >= until) return null;
  const p = popIn(t, born);
  return (
    <div style={{ ...abs, left: Math.max(minX, Math.min(maxX, at[0])), top: at[1] - lift, translate: '-50% -100%', opacity: p.opacity * ip(t, [until - 0.15, until], [1, 0], LIN), scale: String(p.scale), transformOrigin: '50% 100%' }}>
      <div style={{ background: bg, color: fg, fontSize: size, fontWeight: 850 as any, fontStretch: '106%', padding: '8px 22px', borderRadius: 12, whiteSpace: 'nowrap', boxShadow: '0 12px 34px rgba(2,6,14,.6)', lineHeight: 1.15, textAlign: 'center' }}>{children}</div>
      <div style={{ width: 0, height: 0, margin: '0 auto', borderLeft: '13px solid transparent', borderRight: '13px solid transparent', borderTop: `17px solid ${bg}` }} />
    </div>
  );
};

/* ------------------------------------------------------------------ the two readers' screens, pinned to the 3D screens */
const RW = 380, RH = 280;
const Screen: React.FC<{ t: number; frame: number; k: 'A' | 'B'; okAt: number }> = ({ t, frame, k, okAt }) => {
  const q = quad([`r${k}0`, `r${k}1`, `r${k}2`, `r${k}3`], frame);
  const ok = t >= okAt;
  return (
    <div style={{ ...abs, left: 0, top: 0, width: RW, height: RH, transformOrigin: '0 0', transform: quadTransform(RW, RH, q), overflow: 'hidden', borderRadius: 10, background: ok ? 'linear-gradient(180deg,#1f9a5c,#14693f)' : 'linear-gradient(180deg,#1d3a66,#0f2140)', color: '#fff', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 10 }}>
      {ok ? <><Check size={130} w={14} draw={ip(t, [okAt, okAt + 0.3], [0, 1])} /><div style={{ fontSize: 46, fontWeight: 850 as any }}>Checket ind</div></> : <><div style={{ width: 120, height: 78, borderRadius: 12, border: '7px solid #fff', boxSizing: 'border-box' }} /><div style={{ fontSize: 44, fontWeight: 750 as any }}>Hold kortet her</div></>}
    </div>
  );
};
const Readers: React.FC<{ t: number; frame: number }> = ({ t, frame }) => {
  const [sid] = shotAt(frame);
  return (
    <>
      {['s04', 's08', 's10'].includes(sid) ? <Screen t={t} frame={frame} k="A" okAt={sid === 's10' ? T.ok2 : 999} /> : null}
      {sid === 's06' ? <Screen t={t} frame={frame} k="B" okAt={T.check} /> : null}
    </>
  );
};

/* ------------------------------------------------------------------ labels in the 3D */
const Labels: React.FC<{ t: number; frame: number }> = ({ t, frame }) => {
  const [sid] = shotAt(frame);
  if (sid === 's04') return (
    <>
      <Bubble at={pt('crowd', frame)} t={t} born={T.crowd} bg="rgba(10,20,34,.94)" size={36} lift={60}>Ifølge passageren:<br />folk ved kortlæseren</Bubble>
      <Bubble at={pt('rB', frame)} t={t} born={T.walk + 0.1} bg={C.signal} fg={C.ink} size={36} lift={50}>Den næste</Bubble>
    </>
  );
  if (sid === 's05') return <Bubble at={pt('insp_out', frame)} t={t} born={T.insp} bg={C.lose} size={40} lift={70}>Kontrolløren stiger på {hhmmss(CLOCK_INSP)}</Bubble>;
  if (sid === 's10') return <Bubble at={pt('rA', frame)} t={t} born={T.a2 + 0.3} bg={C.signal} fg={C.ink} size={36} lift={60}>Den første kortlæser</Bubble>;
  return null;
};

/* ------------------------------------------------------------------ the 22 seconds */
const Clock: React.FC<{ t: number; frame: number }> = ({ t, frame }) => {
  const [sid] = shotAt(frame);
  if (sid !== 's06') return null;
  const v = Math.round(ip(t, [T.c0, T.check], [0, 22], LIN));
  const done = t >= T.check;
  const k = done ? ip(t, [T.check, T.check + 0.1, T.check + 0.4], [1, 1.16, 1]) : 1;
  return (
    <div style={{ ...abs, left: 76, top: 1200, width: 930, opacity: ip(t, [13.0, 13.2], [0, 1], LIN) }}>
      <div style={{ display: 'flex', gap: 18, alignItems: 'baseline', fontSize: 36, fontWeight: 700, color: C.muted, textShadow: SHADOW }}>
        <span style={{ letterSpacing: '.1em', textTransform: 'uppercase' }}>Kontrolløren steg på</span>
        <span style={{ color: '#fff', fontWeight: 850 as any, fontVariantNumeric: 'tabular-nums' }}>{hhmmss(CLOCK_INSP)}</span>
      </div>
      <div style={{ display: 'flex', alignItems: 'baseline', gap: 18, marginTop: 4, color: done ? '#ff8a7c' : '#fff', textShadow: SHADOW, scale: String(k), transformOrigin: '0% 70%' }}>
        <span style={{ fontSize: 160, fontWeight: 900, fontStretch: '110%', lineHeight: 1, letterSpacing: '-.03em', fontVariantNumeric: 'tabular-nums' }}>+{v}</span>
        <span style={{ fontSize: 70, fontWeight: 800 }}>sek.</span>
      </div>
      {done ? (
        <div style={{ marginTop: 18, display: 'inline-flex', alignItems: 'center', gap: 14, padding: '12px 26px 12px 18px', borderRadius: 999, background: 'rgba(10,20,34,.94)', border: `3px solid ${C.lose}`, fontSize: 40, fontWeight: 750 as any, color: '#fff', scale: String(ip(t, [T.check, T.check + 0.34], [0.5, 1], SPRING)), transformOrigin: '0% 50%' }}>
          Kortet checket ind {hhmmss(CLOCK_CHECK)}
        </div>
      ) : null}
    </div>
  );
};

/* ------------------------------------------------------------------ the slip and the rule */
const SW = 500, SH = 710;
const SlipText: React.FC<{ t: number; frame: number }> = ({ t, frame }) => {
  const [sid] = shotAt(frame);
  const first = sid === 's02';
  if (!first && sid !== 's07') return null;
  const t0 = first ? T.slip0 : T.slip1, tl = first ? T.slipL0 : T.slipL1;
  if (t < t0 - 0.2) return null;
  const q = quad(['slip0', 'slip1', 'slip2', 'slip3'], frame);
  const stamp = tl + 0.15;
  const s = interpolate(t, [stamp, stamp + 0.26, stamp + 0.38], [2.4, 0.94, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.bezier(0.6, 0, 0.9, 0.6) });
  return (
    <div style={{ ...abs, left: 0, top: 0, width: SW, height: SH, transformOrigin: '0 0', transform: quadTransform(SW, SH, q), color: C.ink, opacity: ip(t, [t0, t0 + 0.2], [0, 1], LIN) }}>
      <div style={{ ...abs, left: 40, right: 40, top: 46, fontSize: 43, fontWeight: 900, letterSpacing: '.045em', whiteSpace: 'nowrap' }}>KONTROLAFGIFT</div>
      <div style={{ ...abs, left: 40, right: 40, top: 112, height: 5, background: C.ink }} />
      <div style={{ ...abs, left: 40, right: 40, top: 142, fontSize: 28, fontWeight: 600, lineHeight: 1.25, color: '#3d4856' }}>
        <div>Årsag</div>
        <div style={{ fontWeight: 800, color: C.lose, fontSize: 30, lineHeight: 1.15, marginTop: 4 }}>Ikke checket ind straks efter påstigning</div>
      </div>
      <div style={{ ...abs, left: 40, right: 40, top: 272, borderTop: '3px dashed #9aa3ad' }} />
      <div style={{ ...abs, left: 40, right: 40, top: 296, fontSize: 30, fontWeight: 700, letterSpacing: '.1em', color: '#3d4856' }}>BELØB</div>
      <div style={{ ...abs, left: 40, right: 30, top: 334, fontSize: 100, fontWeight: 900, letterSpacing: '-.04em', lineHeight: 1, whiteSpace: 'nowrap' }}>1.000 kr.</div>
      <div style={{ ...abs, left: 40, right: 40, top: 482, borderTop: '3px dashed #9aa3ad' }} />
      <div style={{ ...abs, left: 40, top: 520, display: 'flex', gap: 5, height: 92, alignItems: 'stretch' }}>
        {[5, 2, 7, 3, 3, 8, 2, 5, 4, 9, 2, 6, 3, 7].map((w, i) => <i key={i} style={{ display: 'block', width: w * 1.6, background: C.ink, opacity: 0.85 }} />)}
      </div>
      {!first && t >= stamp ? (
        <div style={{ ...abs, left: 250, top: 566, opacity: ip(t, [stamp, stamp + 0.16], [0, 1], LIN), transform: `translate(-50%,-50%) rotate(${ip(t, [stamp, stamp + 0.26], [-20, -11])}deg) scale(${s})` }}>
          <div style={{ border: `8px solid ${C.lose}`, color: C.lose, fontSize: 44, fontWeight: 900, letterSpacing: '.06em', padding: '6px 20px 4px', borderRadius: 12, whiteSpace: 'nowrap' }}>FASTHOLDT</div>
        </div>
      ) : null}
    </div>
  );
};
const Rule: React.FC<{ t: number; frame: number }> = ({ t, frame }) => {
  const [sid] = shotAt(frame);
  if (sid !== 's08' || t < T.rule) return null;
  return (
    <div style={{ ...abs, left: 70, top: 1300, width: 940, opacity: ip(t, [T.rule, T.rule + 0.25], [0, 1], LIN), translate: `0px ${ip(t, [T.rule, T.rule + 0.5], [24, 0])}px` }}>
      <div style={{ background: 'rgba(10,20,34,.94)', borderLeft: `8px solid ${C.signal}`, borderRadius: 12, padding: '20px 28px', color: '#fff', boxShadow: '0 14px 40px rgba(2,6,14,.6)' }}>
        <div style={{ fontSize: 40, fontWeight: 750 as any, lineHeight: 1.18 }}>»… kunden uden unødigt ophold skal checke ind straks efter påstigning, og inden kunden finder sin plads.«</div>
        <div style={{ marginTop: 10, fontSize: 28, fontWeight: 600, color: C.muted }}>Rejsereglerne pkt. 2.4.3</div>
      </div>
    </div>
  );
};

/* ------------------------------------------------------------------ 9 cases, none won */
const NoneOf9: React.FC<{ t: number; frame: number }> = ({ t, frame }) => {
  const [sid] = shotAt(frame);
  if (sid !== 's09') return null;
  return (
    <>
      <div style={{ ...abs, left: 76, top: 250, display: 'flex', alignItems: 'baseline', gap: 24, textShadow: SHADOW }}>
        <span style={{ fontSize: 120, fontWeight: 850 as any, fontStretch: '108%', color: '#fff', opacity: ip(t, [21.8, 21.95], [0, 1], LIN) }}>Ingen af</span>
        <span style={{ fontSize: 240, fontWeight: 900, fontStretch: '112%', lineHeight: 0.9, letterSpacing: '-.04em', color: t >= T.lose ? '#ff8a7c' : C.signal, opacity: ip(t, [T.n9, T.n9 + 0.1], [0, 1], LIN), scale: String(ip(t, [T.n9, T.n9 + 0.1, T.n9 + 0.4], [0.6, 1.12, 1])), transformOrigin: '0% 80%', display: 'inline-block' }}>9</span>
      </div>
      <div style={{ ...abs, left: 80, top: 520, width: 900, fontSize: 56, fontWeight: 750 as any, fontStretch: '106%', lineHeight: 1.12, textShadow: SHADOW, color: '#fff' }}>
        {COUNT_WORDS.map(([w, at], i) => <span key={i} style={{ display: 'inline-block', marginRight: '.25em', opacity: ip(t, [at, at + 0.12], [0, 1], LIN), translate: `0px ${ip(t, [at, at + 0.3], [18, 0])}px`, color: /^vundet/.test(w) ? '#ff8a7c' : '#fff' }}>{w}</span>)}
      </div>
      <div style={{ ...abs, left: 80, top: 1500, width: 860, fontSize: 30, fontWeight: 600, color: 'rgba(255,255,255,.78)', textShadow: SHADOW, opacity: ip(t, [23.0, 23.4], [0, 1], LIN) }}>Ankenævnet for Bus, Tog og Metro, aug. 2025 til sep. 2026</div>
    </>
  );
};

/* ------------------------------------------------------------------ back to the start, and the end card */
const Rewind: React.FC<{ t: number; at: number }> = ({ t, at }) => {
  const a = at - 0.18, b = at + 0.55;
  if (t < a || t > b) return null;
  const k = ip(t, [a, at, b], [0, 1, 0], LIN);
  return (
    <>
      <div style={{ ...abs, inset: 0, background: 'repeating-linear-gradient(0deg, rgba(255,255,255,.07) 0 2px, rgba(0,0,0,0) 2px 7px)', opacity: k }} />
      <div style={{ ...abs, inset: 0, background: '#cfe0ff', opacity: 0.5 * ip(t, [a, at, at + 0.12], [0, 1, 0], LIN), mixBlendMode: 'screen' }} />
      <div style={{ ...abs, right: 70, top: 700, opacity: k }}>
        <svg width={70} height={44} viewBox="0 0 70 44"><path d="M34 2 L4 22 L34 42 Z M68 2 L38 22 L68 42 Z" fill="#fff" /></svg>
      </div>
    </>
  );
};
const EndCard: React.FC<{ t: number }> = ({ t }) => {
  if (t < T.endCard) return null;
  const a = T.endCard;
  const row = (d: number) => ({ opacity: ip(t, [a + d, a + d + 0.3], [0, 1], LIN), translate: `0px ${ip(t, [a + d, a + d + 0.5], [34, 0])}px` });
  return (
    <>
      <div style={{ ...abs, inset: 0, background: 'linear-gradient(to bottom, rgba(8,14,26,.92) 0%, rgba(8,14,26,.84) 40%, rgba(8,14,26,.3) 64%, rgba(8,14,26,0) 80%)', opacity: ip(t, [a, a + 0.5], [0, 1], LIN) }} />
      <div style={{ ...abs, left: 76, top: 300, width: 900, color: '#fff' }}>
        <div style={{ ...row(0), fontSize: 46, fontWeight: 700, color: C.muted }}>Læs mere på</div>
        <div style={{ ...row(0.12), marginTop: 6, fontSize: 112, fontWeight: 900, fontStretch: '108%', letterSpacing: '-.035em', lineHeight: 1 }}>afgiftsklage.dk</div>
        <div style={{ ...row(0.2), fontSize: 68, fontWeight: 800, fontStretch: '106%', color: C.signal, letterSpacing: '-.02em', marginTop: 4 }}>/movia</div>
        <div style={{ ...row(0.2), width: ip(t, [a + 0.3, a + 0.9], [0, 560]), height: 8, background: C.signal, marginTop: 22, borderRadius: 4 }} />
        <div style={{ ...row(0.5), marginTop: 44, fontSize: 31, fontWeight: 600, lineHeight: 1.4, color: 'rgba(255,255,255,.85)' }}>
          Kilde: Ankenævnet for Bus, Tog og Metro, afgørelse 26-0059.<br />Rejsereglerne pkt. 2.4.3.
        </div>
      </div>
    </>
  );
};

/* ------------------------------------------------------------------ sound (licences: ../CREDITS.txt) */
const s = (sec: number) => Math.round(sec * FPS);
type Cue = { src: string; at: number; trim?: number; len?: number; vol?: number; fin?: number; fout?: number; bed?: boolean };
const CUES: Cue[] = [
  // hook: the bus standing at the stop, then the slip
  { src: 'sfx/bus_idle.mp3', at: 0, trim: 4, len: 2.7, vol: 0.6, fin: 0.2, fout: 0.3, bed: true },
  { src: 'sfx/interior_bus.mp3', at: 2.6, trim: 2, len: 3.3, vol: 0.5, fin: 0.1, fout: 0.3, bed: true },
  { src: 'sfx/whoosh-fast.mp3', at: T.slip0 - 0.05, vol: 0.4 },
  { src: 'sfx/paper-slide.mp3', at: T.slip0 + 0.25, vol: 0.55 },
  // back to the start: the middle door
  { src: 'sfx/sweep-fast-small.mp3', at: T.rewind - 0.2, vol: 0.45 },
  { src: 'sfx/bus_idle.mp3', at: T.rewind, trim: 7, len: 1.9, vol: 0.6, fin: 0.1, fout: 0.3, bed: true },
  { src: 'sfx/thump.mp3', at: T.board + 0.02, vol: 0.34 }, { src: 'sfx/thump.mp3', at: T.board + 0.4, vol: 0.3 },
  // inside: the crowd, the walk
  { src: 'sfx/interior_bus.mp3', at: 7.8, trim: 5, len: 3.2, vol: 0.55, fin: 0.15, fout: 0.3, bed: true },
  { src: 'sfx/ui-popup-dry.mp3', at: T.crowd, vol: 0.4 },
  // outside: the inspector boards
  { src: 'sfx/bus_idle.mp3', at: 11.0, trim: 12, len: 2.0, vol: 0.6, fin: 0.1, fout: 0.3, bed: true },
  { src: 'sfx/thump.mp3', at: T.insp + 0.02, vol: 0.34 }, { src: 'sfx/thump.mp3', at: T.insp + 0.4, vol: 0.3 },
  { src: 'sfx/ui-popup-dry.mp3', at: T.insp, vol: 0.5 },
  // the 22 seconds
  { src: 'sfx/interior_bus.mp3', at: 13.0, trim: 9, len: 2.6, vol: 0.55, fin: 0.1, fout: 0.3, bed: true },
  { src: 'sfx/stopwatch.mp3', at: T.c0, trim: 2, len: T.check - T.c0, vol: 0.85, fin: 0.05, fout: 0.05 },
  { src: 'sfx/switch-click-quick.mp3', at: T.check - 0.05, vol: 0.7 },
  { src: 'sfx/negative.mp3', at: T.check + 0.05, vol: 0.35 },
  // the slip
  { src: 'sfx/whoosh-fast.mp3', at: T.slip1 - 0.05, vol: 0.4 },
  { src: 'sfx/paper-slide.mp3', at: T.slip1 + 0.25, vol: 0.6 },
  { src: 'sfx/stamp.mp3', at: T.slipL1 + 0.15 + 0.02, trim: 0.95, len: 0.4, vol: 0.9 },
  { src: 'sfx/thump.mp3', at: T.slipL1 + 0.15 + 0.24, vol: 0.5 },
  // the rule
  { src: 'sfx/interior_bus.mp3', at: 17.0, trim: 13, len: 4.7, vol: 0.5, fin: 0.15, fout: 0.4, bed: true },
  // 9
  { src: 'sfx/whoosh-fast.mp3', at: 21.55, vol: 0.32 },
  { src: 'sfx/wave_ticks.wav', at: T.tk0, len: 0.6, vol: 0.6, fout: 0.15 },
  { src: 'sfx/negative.mp3', at: T.lose, vol: 0.35 },
  // doing it right
  { src: 'sfx/interior_bus.mp3', at: T.a2, trim: 18, len: 3.2, vol: 0.5, fin: 0.15, fout: 0.4, bed: true },
  { src: 'sfx/switch-click-quick.mp3', at: T.tap2 - 0.02, vol: 0.75 },
  { src: 'sfx/success.mp3', at: T.ok2, len: 1.6, vol: 0.5, fout: 0.4 },
  // end: the bus leaves
  { src: 'sfx/ui-popup-dry.mp3', at: T.endCard, vol: 0.4 },
  { src: 'sfx/sfx_doors.mp3', at: T.go - 0.9, trim: 3.5, len: 1.2, vol: 0.4, fout: 0.4 },
  { src: 'sfx/sfx_pullaway.mp3', at: T.go - 0.25, trim: 2.6, len: 2.8, vol: 0.42, fin: 0.25, fout: 1.4, bed: true },
];
const Sound: React.FC<{ voice: boolean; stem: Stem }> = ({ voice, stem }) => (
  <>
    {stem === 'voice' ? null : CUES.map((c, i) => {
      const len = Math.min(c.len ?? 3, DURATION - c.at);
      return (
        <Sequence key={i} from={s(c.at)} durationInFrames={Math.max(1, s(len))} layout="none" name={c.src}>
          <Audio src={staticFile(c.src)} trimBefore={c.trim ? s(c.trim) : undefined}
            volume={(f) => (voice ? duck(c.at + f / FPS, !!c.bed, VOICE) : 1) * (c.vol ?? 1) * Math.min(c.fin ? interpolate(f, [0, s(c.fin)], [0, 1], { extrapolateRight: 'clamp' }) : 1, c.fout ? interpolate(f, [s(len - c.fout), s(len)], [1, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }) : 1)} />
        </Sequence>
      );
    })}
    {voice && stem !== 'bg' ? (
      <>
        <Sequence from={0} layout="none" name="VO"><Audio src={staticFile('vo/vo_b.mp3')} volume={MIX.voice} /></Sequence>
        <Sequence from={s(T.endVo)} layout="none" name="VO end"><Audio src={staticFile('vo/end_a.mp3')} volume={MIX.voiceEnd} /></Sequence>
      </>
    ) : null}
  </>
);

/* ------------------------------------------------------------------ the composition */
export const Reel6: React.FC<Reel6Props> = ({ voice, stem = 'all' }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  return (
    <AbsoluteFill style={{ background: C.deep, fontFamily: 'Archivo', color: '#fff', overflow: 'hidden' }}>
      <Plate frame={frame} />
      <Readers t={t} frame={frame} />
      <Grade />
      <SlipText t={t} frame={frame} />
      <Labels t={t} frame={frame} />
      <Clock t={t} frame={frame} />
      <Rule t={t} frame={frame} />
      <NoneOf9 t={t} frame={frame} />
      <Rewind t={t} at={T.rewind} />
      <Tag t={t} />
      <Captions t={t} />
      <EndCard t={t} />
      <Sound voice={voice} stem={stem} />
    </AbsoluteFill>
  );
};
