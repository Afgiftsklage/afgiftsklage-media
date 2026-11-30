import React from 'react';
import { MIX, duck, type Stem } from './mix';
import { AbsoluteFill, cancelRender, continueRender, delayRender, Easing, interpolate, Sequence, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import { Audio } from '@remotion/media';
import { loadFont } from '@remotion/fonts';
import { COUNT_WORDS, DURATION, FPS, LINES, shotAt, T, VOICE, ZONE_ON } from './timeline';
import { pt, quad, quadTransform } from './track';

loadFont({ family: 'Archivo', url: staticFile('fonts/archivo.woff2'), weight: '100 900', stretch: '62% 125%' });

export type Reel5Props = { voice: boolean; stem?: Stem };

/* ------------------------------------------------------------------ helpers */
const C = { night: '#0e1a28', deep: '#081120', signal: '#f6c419', win: '#2fae6e', lose: '#e0493d', ink: '#142030', paper: '#f3f1ec', muted: '#aab6c6' };
const OUT = Easing.bezier(0.23, 1, 0.32, 1);
const SPRING = Easing.bezier(0.3, 1.5, 0.5, 1);
const LIN = Easing.linear;
const ip = (t: number, i: number[], o: number[], easing: (n: number) => number = OUT) =>
  interpolate(t, i, o, { extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing });
const popIn = (t: number, a: number, from = 0.4) => ({ opacity: ip(t, [a, a + 0.12], [0, 1], LIN), scale: ip(t, [a, a + 0.34], [from, 1], SPRING) });
const abs: React.CSSProperties = { position: 'absolute' };
const SHADOW = '0 2px 0 rgba(4,9,18,.55), 0 6px 26px rgba(4,9,18,.9), 0 0 60px rgba(4,9,18,.55)';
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
const Grade: React.FC = () => (
  <>
    <div style={{ ...abs, inset: 0, background: 'linear-gradient(to bottom, rgba(6,12,24,.8) 0%, rgba(6,12,24,.52) 22%, rgba(6,12,24,0) 40%)' }} />
    <div style={{ ...abs, inset: 0, background: 'linear-gradient(to top, rgba(6,12,24,.6) 0%, rgba(6,12,24,0) 22%)' }} />
    <div style={{ ...abs, inset: 0, background: 'radial-gradient(ellipse 75% 60% at 50% 48%, rgba(4,8,16,0) 60%, rgba(4,8,16,.42) 100%)' }} />
  </>
);

/* ------------------------------------------------------------------ tag, stake and captions */
const Tag: React.FC<{ t: number }> = ({ t }) => {
  if (t >= 2.5) return null;
  return (
    <div style={{ ...abs, left: 76, top: 250, opacity: ip(t, [2.25, 2.45], [1, 0], LIN) }}>
      <div style={{ display: 'inline-block', fontSize: 30, fontWeight: 700, letterSpacing: '.14em', textTransform: 'uppercase', color: C.night, background: C.signal, padding: '8px 16px 7px', borderRadius: 6, fontStretch: '100%' }}>Ægte sag fra Ankenævnet</div>
    </div>
  );
};
/* the stake, on screen from the first frame (Reel 1 stats, 30 Nov: 34 % skipped in the first 3 s) */
/* amount = this case's own fine (it differs by company: check REMAKE-PLAN.md) */
export const Stake: React.FC<{ t: number; until: number; top: number; amount: string }> = ({ t, until, top, amount }) => {
  if (t >= until) return null;
  return (
    <div style={{ ...abs, left: 76, top, display: 'flex', alignItems: 'center', gap: 22, opacity: ip(t, [until - 0.25, until], [1, 0], LIN) }}>
      <div style={{ background: C.lose, color: '#fff', fontSize: 100, fontWeight: 900, fontStretch: '108%', letterSpacing: '-.03em', lineHeight: 1, padding: '10px 28px 14px', borderRadius: 18, boxShadow: '0 18px 50px rgba(2,6,14,.7)', scale: String(ip(t, [0, 0.12, 0.35], [1.12, 0.97, 1])), transformOrigin: '0% 50%' }}>{amount}</div>
      <div style={{ fontSize: 36, fontWeight: 800, lineHeight: 1.05, letterSpacing: '.06em', textTransform: 'uppercase', color: '#fff', textShadow: SHADOW }}>i kontrol-<br />afgift</div>
    </div>
  );
};
const Captions: React.FC<{ t: number }> = ({ t }) => {
  const line = LINES.find((l) => t >= l.from && t < l.to);
  if (!line) return null;
  const top = t < 2.5 ? 330 : 290;
  return (
    <div style={{ ...abs, left: 76, top, width: 900, fontSize: 74, fontWeight: 800, fontStretch: '108%', lineHeight: 1.08, letterSpacing: '-.018em', textShadow: SHADOW, opacity: ip(t, [line.to - 0.12, line.to], [1, 0], LIN) }}>
      {line.words.map(([w, at], i) => (
        <span key={i} style={{ display: 'inline-block', marginRight: '.25em', opacity: ip(t, [at, at + 0.12], [0, 1], LIN), translate: `0px ${ip(t, [at, at + 0.3], [20, 0])}px`, color: line.hi.includes(i) ? C.signal : '#fff' }}>{w}</span>
      ))}
    </div>
  );
};

/* ------------------------------------------------------------------ small parts */
const Spinner: React.FC<{ t: number; size: number; w: number; color?: string }> = ({ t, size, w, color = '#fff' }) => {
  const r = (size - w) / 2, c = 2 * Math.PI * r;
  return (
    <svg width={size} height={size} style={{ display: 'block', rotate: `${(t * 400) % 360}deg` }}>
      <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="rgba(255,255,255,.16)" strokeWidth={w} />
      <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke={color} strokeWidth={w} strokeLinecap="round" strokeDasharray={`${c * 0.28} ${c}`} />
    </svg>
  );
};
const Check: React.FC<{ size: number; w: number; draw: number; color?: string }> = ({ size, w, draw, color = '#fff' }) => (
  <svg width={size} height={size} viewBox="0 0 100 100" style={{ display: 'block' }}>
    <path d="M22 53 L42 72 L79 30" fill="none" stroke={color} strokeWidth={w} strokeLinecap="round" strokeLinejoin="round" strokeDasharray={90} strokeDashoffset={90 * (1 - draw)} />
  </svg>
);
const Bubble: React.FC<{ at: [number, number]; t: number; born: number; bg: string; fg?: string; size?: number; children: React.ReactNode; lift?: number }> = ({ at, t, born, bg, fg = '#fff', size = 42, children, lift = 30 }) => {
  if (t < born) return null;
  const p = popIn(t, born);
  return (
    <div style={{ ...abs, left: at[0], top: at[1] - lift, translate: '-50% -100%', opacity: p.opacity, scale: String(p.scale), transformOrigin: '50% 100%' }}>
      <div style={{ background: bg, color: fg, fontSize: size, fontWeight: 850 as any, fontStretch: '106%', padding: '8px 22px', borderRadius: 12, whiteSpace: 'nowrap', boxShadow: '0 12px 34px rgba(2,6,14,.6)' }}>{children}</div>
      <div style={{ width: 0, height: 0, margin: '0 auto', borderLeft: '13px solid transparent', borderRight: '13px solid transparent', borderTop: `17px solid ${bg}` }} />
    </div>
  );
};

/* ------------------------------------------------------------------ zone numbers on the 3D map */
const MapLabels: React.FC<{ t: number; frame: number }> = ({ t, frame }) => {
  const [sid] = shotAt(frame);
  if (sid !== 's01' && sid !== 's05' && sid !== 's08') return null;
  const hook = sid === 's01';
  const on = (k: string) => (hook ? 0.36 + 0.12 * ['1', '2', '32', '42'].indexOf(k) : sid === 's08' ? 0 : ZONE_ON[k]);
  const red = hook ? T.miss0 : sid === 's08' ? 0 : T.red33;
  const zs = ['1', '2', '32', '42'];
  const you = pt('map_you', frame);
  return (
    <>
      {zs.map((k) => {
        const a = pt('z' + k, frame); const u = ip(t, [on(k), on(k) + 0.25], [0, 1]);
        return (
          <div key={k} style={{ ...abs, left: a[0], top: a[1], translate: '-50% -50%', fontSize: sid === 's08' ? 64 : 72, fontWeight: 900, fontStretch: '110%', color: '#fff', opacity: 0.25 + 0.75 * u, scale: String(ip(t, [on(k), on(k) + 0.3], [0.6, 1], SPRING)), textShadow: '0 3px 0 rgba(90,50,0,.6), 0 0 30px rgba(255,170,40,.6)' }}>{k}</div>
        );
      })}
      {(() => { const a = pt('z33', frame); return <div style={{ ...abs, left: a[0] + 120, top: a[1] + 30, translate: '-50% -50%', fontSize: 64, fontWeight: 900, color: t >= red ? '#ffb1a8' : 'rgba(255,255,255,.5)', textShadow: SHADOW }}>33</div>; })()}
      <Bubble at={you} t={t} born={hook ? 0.2 : sid === 's05' ? 11.72 : 21.9} bg={C.signal} fg={C.ink} size={38} lift={40}>Du stiger på i zone 33</Bubble>
      {t >= red && (hook || sid === 's05') ? (
        <div style={{ ...abs, left: you[0], top: you[1] + 250, translate: '-50% 0', opacity: ip(t, [red, red + 0.12], [0, 1], LIN), scale: String(ip(t, [red, red + 0.34], [0.5, 1], SPRING)) }}>
          <div style={{ background: C.lose, color: '#fff', fontSize: 44, fontWeight: 850 as any, padding: '10px 24px', borderRadius: 14, whiteSpace: 'nowrap', boxShadow: '0 14px 40px rgba(2,6,14,.6)' }}>Zone 33 mangler på kortet</div>
        </div>
      ) : null}
    </>
  );
};
/* the pendlerkort, zone by zone */
const CardStrip: React.FC<{ t: number; frame: number }> = ({ t, frame }) => {
  const [sid] = shotAt(frame);
  if (sid !== 's05' && sid !== 's03') return null;
  const s03 = sid === 's03';
  const born = s03 ? T.card : 11.72;
  const zs = ['1', '2', '32', '42'];
  return (
    <div style={{ ...abs, left: 76, top: s03 ? 1260 : 1420, opacity: ip(t, [born, born + 0.2], [0, 1], LIN), translate: `0px ${ip(t, [born, born + 0.4], [24, 0])}px` }}>
      <div style={{ display: 'inline-flex', flexDirection: 'column', gap: 14, background: 'rgba(10,20,34,.94)', border: '2px solid rgba(255,255,255,.18)', borderRadius: 20, padding: '20px 26px', boxShadow: '0 14px 40px rgba(2,6,14,.6)' }}>
        <div style={{ fontSize: 32, fontWeight: 750 as any, letterSpacing: '.08em', textTransform: 'uppercase', color: C.muted }}>Dit pendlerkort</div>
        <div style={{ display: 'flex', gap: 12, alignItems: 'center' }}>
          <span style={{ fontSize: 40, fontWeight: 750 as any, marginRight: 4 }}>Zone</span>
          {zs.map((k) => {
            const lit = s03 ? 1 : ip(t, [ZONE_ON[k], ZONE_ON[k] + 0.2], [0, 1], LIN);
            return <span key={k} style={{ fontSize: 46, fontWeight: 900, padding: '4px 18px', borderRadius: 12, background: `rgba(246,196,25,${0.15 + 0.85 * lit})`, color: lit > 0.5 ? C.ink : '#fff', scale: String(s03 ? 1 : ip(t, [ZONE_ON[k], ZONE_ON[k] + 0.12, ZONE_ON[k] + 0.35], [1, 1.2, 1])) }}>{k}</span>;
          })}
        </div>
      </div>
    </div>
  );
};
const ZoneSign: React.FC<{ t: number; frame: number }> = ({ t, frame }) => {
  const [sid] = shotAt(frame);
  if (sid !== 's04') return null;
  const a = pt('stopsign', frame); const p = popIn(t, T.zone33 - 0.1);
  return (
    <div style={{ ...abs, left: Math.min(900, a[0]), top: a[1] - 60, translate: '-50% -100%', opacity: p.opacity, scale: String(p.scale), transformOrigin: '50% 100%' }}>
      <div style={{ background: '#fff', color: C.ink, fontSize: 64, fontWeight: 900, padding: '10px 30px', borderRadius: 16, whiteSpace: 'nowrap', boxShadow: '0 14px 40px rgba(2,6,14,.6)', border: `6px solid ${C.ink}` }}>Zone 33</div>
      <div style={{ width: 0, height: 0, margin: '0 auto', borderLeft: '16px solid transparent', borderRight: '16px solid transparent', borderTop: '20px solid #fff' }} />
    </div>
  );
};

/* ------------------------------------------------------------------ the phone pill on the street */
const PhonePill: React.FC<{ t: number; frame: number }> = ({ t, frame }) => {
  const [sid] = shotAt(frame);
  if (sid !== 's10') return null;
  if (t < T.check) return null;
  const a = pt('phone', frame);
  const cx = Math.max(300, Math.min(760, a[0])), cy = Math.max(640, a[1] - 120);
  const state = t < T.btn ? 'check' : t < T.tap + 0.1 ? 'btn' : t < T.ok ? 'pay' : 'ok';
  const st = {
    check: { bg: 'rgba(10,20,34,.94)', fg: '#fff', bd: C.lose, label: 'Zone 33 er ikke på kortet' },
    btn: { bg: C.signal, fg: C.ink, bd: 'transparent', label: 'Køb ekstra billet' },
    pay: { bg: 'rgba(10,20,34,.94)', fg: '#fff', bd: 'rgba(255,255,255,.22)', label: 'Køber' },
    ok: { bg: C.win, fg: '#fff', bd: 'transparent', label: 'Ekstra billet købt' },
  }[state];
  const changed = state === 'check' ? T.check : state === 'btn' ? T.btn : state === 'pay' ? T.tap + 0.1 : T.ok;
  const sc = ip(t, [changed, changed + 0.1, changed + 0.36], [0.85, 1.12, 1]) * (state === 'btn' ? ip(t, [T.tap - 0.06, T.tap + 0.02], [1, 0.9], LIN) : 1);
  const vis = ip(t, [T.board2 + 0.5, T.board2 + 0.75], [1, 0], LIN);
  return (
    <div style={{ ...abs, inset: 0, opacity: vis }}>
      <svg width={1080} height={1920} style={{ ...abs, left: 0, top: 0 }}>
        <line x1={cx} y1={cy} x2={a[0]} y2={a[1]} stroke="rgba(255,255,255,.55)" strokeWidth={3} strokeDasharray="2 9" strokeLinecap="round" />
        <circle cx={a[0]} cy={a[1]} r={7} fill="#fff" />
      </svg>
      <div style={{ ...abs, left: cx, top: cy, translate: '-50% -100%', scale: String(sc), transformOrigin: '50% 100%' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 14, padding: '13px 28px 13px 20px', borderRadius: 999, background: st.bg, color: st.fg, border: `3px solid ${st.bd}`, fontSize: 40, fontWeight: 750 as any, fontStretch: '104%', whiteSpace: 'nowrap', boxShadow: '0 14px 40px rgba(2,6,14,.6)' }}>
          {state === 'pay' ? <Spinner t={t} size={46} w={7} /> : state === 'ok' ? <Check size={46} w={13} draw={ip(t, [T.ok + 0.05, T.ok + 0.35], [0, 1])} /> : <div style={{ width: 22, height: 22, borderRadius: 22, background: state === 'check' ? C.lose : C.ink }} />}
          <span>{st.label}{state === 'pay' ? '…' : ''}</span>
        </div>
      </div>
    </div>
  );
};

/* ------------------------------------------------------------------ inside: complaint and slip */
const Complaint: React.FC<{ t: number; frame: number }> = ({ t, frame }) => {
  const [sid] = shotAt(frame);
  if (sid !== 's06') return null;
  const a = T.klage;
  return (
    <div style={{ ...abs, left: 90, top: 1180, width: 900, opacity: ip(t, [a, a + 0.18], [0, 1], LIN) * ip(t, [19.5, 19.7], [1, 0], LIN), translate: `0px ${ip(t, [a, a + 0.5], [60, 0])}px`, rotate: `${ip(t, [a, a + 0.5], [-4, -1.5])}deg` }}>
      <div style={{ background: C.paper, color: C.ink, borderRadius: 18, padding: '30px 38px 34px', boxShadow: '0 24px 60px rgba(2,6,14,.7)' }}>
        <div style={{ fontSize: 30, fontWeight: 800, letterSpacing: '.14em', color: '#5a6676' }}>KLAGEN</div>
        <div style={{ height: 4, background: C.ink, margin: '12px 0 18px' }} />
        <div style={{ fontSize: 56, fontWeight: 850 as any, fontStretch: '104%', lineHeight: 1.1 }}>Zonen var blevet overset.</div>
      </div>
    </div>
  );
};
const SW = 500, SH = 710;
const SlipText: React.FC<{ t: number; frame: number }> = ({ t, frame }) => {
  const [sid] = shotAt(frame);
  const first = sid === 's02';
  if (!first && sid !== 's07') return null;
  const t0 = first ? T.slip0 : T.slip1, tl = first ? T.slipL0 : T.slipL1;
  if (t < t0 - 0.2) return null;
  const q = quad(['slip0', 'slip1', 'slip2', 'slip3'], frame);
  const stamp = tl + 0.2;
  const s = interpolate(t, [stamp, stamp + 0.26, stamp + 0.38], [2.4, 0.94, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.bezier(0.6, 0, 0.9, 0.6) });
  return (
    <div style={{ ...abs, left: 0, top: 0, width: SW, height: SH, transformOrigin: '0 0', transform: quadTransform(SW, SH, q), color: C.ink, opacity: ip(t, [t0, t0 + 0.2], [0, 1], LIN) }}>
      <div style={{ ...abs, left: 40, right: 40, top: 46, fontSize: 43, fontWeight: 900, letterSpacing: '.045em', whiteSpace: 'nowrap' }}>KONTROLAFGIFT</div>
      <div style={{ ...abs, left: 40, right: 40, top: 112, height: 5, background: C.ink }} />
      <div style={{ ...abs, left: 40, right: 40, top: 142, fontSize: 28, fontWeight: 600, lineHeight: 1.25, color: '#3d4856' }}>
        <div>Årsag</div>
        <div style={{ fontWeight: 800, color: C.lose, fontSize: 30, lineHeight: 1.15, marginTop: 4 }}>Pendlerkort ikke gyldigt i zone 33</div>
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
    <div style={{ ...abs, left: 70, top: 1330, width: 940, opacity: ip(t, [T.rule, T.rule + 0.25], [0, 1], LIN), translate: `0px ${ip(t, [T.rule, T.rule + 0.5], [24, 0])}px` }}>
      <div style={{ background: 'rgba(10,20,34,.94)', borderLeft: `8px solid ${C.signal}`, borderRadius: 12, padding: '20px 28px', color: '#fff', boxShadow: '0 14px 40px rgba(2,6,14,.6)' }}>
        <div style={{ fontSize: 40, fontWeight: 750 as any, lineHeight: 1.18 }}>»Pendlerkort/periodekort skal være gyldigt til alle de zoner, som rejsen går igennem.«</div>
        <div style={{ marginTop: 10, fontSize: 28, fontWeight: 600, color: C.muted }}>Rejsereglerne pkt. 2.4.1</div>
      </div>
    </div>
  );
};

/* ------------------------------------------------------------------ 14 cases, none won */
const NoneOf14: React.FC<{ t: number; frame: number }> = ({ t, frame }) => {
  const [sid] = shotAt(frame);
  if (sid !== 's09') return null;
  return (
    <>
      <div style={{ ...abs, left: 76, top: 250, display: 'flex', alignItems: 'baseline', gap: 24, textShadow: SHADOW }}>
        <span style={{ fontSize: 120, fontWeight: 850 as any, fontStretch: '108%', color: '#fff', opacity: ip(t, [25.36, 25.5], [0, 1], LIN) }}>Ingen af</span>
        <span style={{ fontSize: 240, fontWeight: 900, fontStretch: '112%', lineHeight: 0.9, letterSpacing: '-.04em', color: t >= T.lose ? '#ff8a7c' : C.signal, opacity: ip(t, [T.n14, T.n14 + 0.1], [0, 1], LIN), scale: String(ip(t, [T.n14, T.n14 + 0.1, T.n14 + 0.4], [0.6, 1.12, 1])), transformOrigin: '0% 80%', display: 'inline-block' }}>14</span>
      </div>
      <div style={{ ...abs, left: 80, top: 520, width: 900, fontSize: 56, fontWeight: 750 as any, fontStretch: '106%', lineHeight: 1.12, letterSpacing: '-.012em', textShadow: SHADOW, color: '#fff' }}>
        {COUNT_WORDS.map(([w, at], i) => <span key={i} style={{ display: 'inline-block', marginRight: '.25em', opacity: ip(t, [at, at + 0.12], [0, 1], LIN), translate: `0px ${ip(t, [at, at + 0.3], [18, 0])}px`, color: /^vundet/.test(w) ? '#ff8a7c' : '#fff' }}>{w}</span>)}
      </div>
      <div style={{ ...abs, left: 80, top: 1500, width: 860, fontSize: 30, fontWeight: 600, color: 'rgba(255,255,255,.78)', textShadow: SHADOW, opacity: ip(t, [26.6, 27.0], [0, 1], LIN) }}>Ankenævnet for Bus, Tog og Metro, aug. 2025 til sep. 2026</div>
    </>
  );
};

/* ------------------------------------------------------------------ end card */
const EndCard: React.FC<{ t: number }> = ({ t }) => {
  if (t < T.endCard) return null;
  const a = T.endCard;
  const row = (d: number) => ({ opacity: ip(t, [a + d, a + d + 0.3], [0, 1], LIN), translate: `0px ${ip(t, [a + d, a + d + 0.5], [34, 0])}px` });
  return (
    <>
      <div style={{ ...abs, inset: 0, background: 'linear-gradient(to bottom, rgba(6,12,24,.9) 0%, rgba(6,12,24,.82) 38%, rgba(6,12,24,.25) 62%, rgba(6,12,24,0) 78%)', opacity: ip(t, [a, a + 0.5], [0, 1], LIN) }} />
      <div style={{ ...abs, left: 76, top: 300, width: 900, color: '#fff' }}>
        <div style={{ ...row(0), fontSize: 46, fontWeight: 700, color: C.muted }}>Læs mere på</div>
        <div style={{ ...row(0.12), marginTop: 6, fontSize: 112, fontWeight: 900, fontStretch: '108%', letterSpacing: '-.035em', lineHeight: 1 }}>afgiftsklage.dk</div>
        <div style={{ ...row(0.2), fontSize: 68, fontWeight: 800, fontStretch: '106%', color: C.signal, letterSpacing: '-.02em', marginTop: 4 }}>/movia</div>
        <div style={{ ...row(0.2), width: ip(t, [a + 0.3, a + 0.9], [0, 560]), height: 8, background: C.signal, marginTop: 22, borderRadius: 4 }} />
        <div style={{ ...row(0.5), marginTop: 44, fontSize: 31, fontWeight: 600, lineHeight: 1.4, color: 'rgba(255,255,255,.8)' }}>
          Kilde: Ankenævnet for Bus, Tog og Metro, afgørelse 25-0063.<br />Rejsereglerne pkt. 2.4.1.
        </div>
      </div>
    </>
  );
};

/* ------------------------------------------------------------------ sound (licences: ../CREDITS.txt) */
const s = (sec: number) => Math.round(sec * FPS);
type Cue = { src: string; at: number; trim?: number; len?: number; vol?: number; fin?: number; fout?: number; bed?: boolean };
const CUES: Cue[] = [
  // hook: the map
  { src: 'sfx/bass_drop.mp3', at: 0.0, len: 1.6, vol: 0.16, fout: 1.0 },
  { src: 'sfx/wave_ticks.wav', at: 0.36, len: 0.5, vol: 0.55, fout: 0.1 },
  { src: 'sfx/negative.mp3', at: T.miss0, vol: 0.3 },
  // the slip
  { src: 'sfx/interior_bus.mp3', at: 2.5, trim: 2, len: 2.0, vol: 0.5, fin: 0.1, fout: 0.3, bed: true },
  { src: 'sfx/whoosh-fast.mp3', at: T.slip0 - 0.05, vol: 0.4 },
  { src: 'sfx/paper-slide.mp3', at: T.slip0 + 0.25, vol: 0.55 },
  // a stop you don't usually use
  { src: 'sfx/night_street.mp3', at: 4.5, trim: 20, len: 7.1, vol: 0.8, fin: 0.3, fout: 0.3, bed: true },
  { src: 'sfx/ui-popup-dry.mp3', at: T.card, vol: 0.4 },
  { src: 'sfx/bus_arrive.mp3', at: 5.0, len: 4.2, vol: 0.85, fin: 0.5, fout: 1.0, bed: true },
  { src: 'sfx/air_brake.mp3', at: T.stop - 0.25, trim: 0.95, len: 1.3, vol: 0.5, fout: 0.3 },
  { src: 'sfx/sfx_doors.mp3', at: T.doors, len: 1.2, vol: 0.6, fout: 0.5 },
  { src: 'sfx/ui-popup-dry.mp3', at: T.zone33 - 0.1, vol: 0.5 },
  { src: 'sfx/thump.mp3', at: T.board + 0.02, vol: 0.34 }, { src: 'sfx/thump.mp3', at: T.board + 0.4, vol: 0.3 },
  // the map zone by zone
  { src: 'sfx/whoosh-fast.mp3', at: 11.55, vol: 0.32 },
  { src: 'sfx/switch-click-quick.mp3', at: T.z1, vol: 0.6 }, { src: 'sfx/switch-click-quick.mp3', at: T.z2, vol: 0.6 },
  { src: 'sfx/switch-click-quick.mp3', at: T.z32, vol: 0.6 }, { src: 'sfx/switch-click-quick.mp3', at: T.z42, vol: 0.6 },
  { src: 'sfx/negative.mp3', at: T.red33, vol: 0.4 },
  // inside
  { src: 'sfx/interior_bus.mp3', at: 16.5, trim: 5, len: 5.3, vol: 0.6, fin: 0.15, fout: 0.5, bed: true },
  { src: 'sfx/paper-slide.mp3', at: T.klage, vol: 0.55 },
  { src: 'sfx/whoosh-fast.mp3', at: T.slip1 - 0.05, vol: 0.4 },
  { src: 'sfx/paper-slide.mp3', at: T.slip1 + 0.25, vol: 0.6 },
  { src: 'sfx/stamp.mp3', at: T.slipL1 + 0.2 + 0.02, trim: 0.95, len: 0.4, vol: 0.9 },
  { src: 'sfx/thump.mp3', at: T.slipL1 + 0.2 + 0.24, vol: 0.5 },
  // the rule over the map
  { src: 'sfx/sweep-fast-small.mp3', at: 21.75, vol: 0.35 },
  // 14
  { src: 'sfx/whoosh-fast.mp3', at: 25.2, vol: 0.32 },
  { src: 'sfx/wave_ticks.wav', at: T.tk0, len: 0.6, vol: 0.65, fout: 0.15 },
  { src: 'sfx/negative.mp3', at: T.lose, vol: 0.35 },
  // doing it right
  { src: 'sfx/whoosh-fast.mp3', at: T.a2 - 0.08, vol: 0.32 },
  { src: 'sfx/night_street.mp3', at: T.a2, trim: 40, len: 9.9, vol: 0.8, fin: 0.3, fout: 1.2, bed: true },
  { src: 'sfx/ui-popup-dry.mp3', at: T.check, vol: 0.45 },
  { src: 'sfx/ui-popup-dry.mp3', at: T.btn, vol: 0.4 },
  { src: 'sfx/switch-click-quick.mp3', at: T.tap - 0.02, vol: 0.75 },
  { src: 'sfx/success.mp3', at: T.ok, len: 1.9, vol: 0.55, fout: 0.4 },
  { src: 'sfx/bus_arrive.mp3', at: 31.0, len: 3.6, vol: 0.8, fin: 0.6, fout: 1.0, bed: true },
  { src: 'sfx/air_brake.mp3', at: T.stop2 - 0.25, trim: 0.95, len: 1.3, vol: 0.45, fout: 0.3 },
  { src: 'sfx/sfx_doors.mp3', at: T.doors2, len: 1.2, vol: 0.55, fout: 0.5 },
  { src: 'sfx/thump.mp3', at: T.board2 + 0.02, vol: 0.34 }, { src: 'sfx/thump.mp3', at: T.board2 + 0.4, vol: 0.3 },
  { src: 'sfx/ui-popup-dry.mp3', at: T.endCard, vol: 0.4 },
  { src: 'sfx/sfx_pullaway.mp3', at: T.go2 - 0.25, trim: 2.6, len: 2.6, vol: 0.42, fin: 0.25, fout: 1.4, bed: true },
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

/* ------------------------------------------------------------------ back to the start (after the hook): a short rewind */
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
/* ------------------------------------------------------------------ the composition */
export const Reel5: React.FC<Reel5Props> = ({ voice, stem = 'all' }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  return (
    <AbsoluteFill style={{ background: C.deep, fontFamily: 'Archivo', color: '#fff', overflow: 'hidden' }}>
      <Plate frame={frame} />
      <Grade />
      <MapLabels t={t} frame={frame} />
      <SlipText t={t} frame={frame} />
      <ZoneSign t={t} frame={frame} />
      <CardStrip t={t} frame={frame} />
      <PhonePill t={t} frame={frame} />
      <Complaint t={t} frame={frame} />
      <Rule t={t} frame={frame} />
      <NoneOf14 t={t} frame={frame} />
      {/* no red stake badge: the slip shows the amount right after the hook (Mads, 30 Nov) */}
      <Rewind t={t} at={4.5} />
      <Tag t={t} />
      <Captions t={t} />
      <EndCard t={t} />
      <Sound voice={voice} stem={stem} />
    </AbsoluteFill>
  );
};
