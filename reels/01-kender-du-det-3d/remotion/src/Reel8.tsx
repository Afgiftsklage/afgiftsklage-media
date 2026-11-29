import React from 'react';
import { AbsoluteFill, cancelRender, continueRender, delayRender, Easing, interpolate, Sequence, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import { Audio } from '@remotion/media';
import { loadFont } from '@remotion/fonts';
import { CROWD_WORDS, FPS, LINES, shotAt, T, VOICE } from './timeline';
import { LIT, pt, quad, quadTransform } from './track';

loadFont({ family: 'Archivo', url: staticFile('fonts/archivo.woff2'), weight: '100 900', stretch: '62% 125%' });

export type Reel8Props = { voice: boolean };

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
const mix = (p: number[], q: number[], u: number): [number, number] => [p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u];
const pad = (n: number) => String(n).padStart(4, '0');

/* ------------------------------------------------------------------ the 3D plate (one JPEG per frame, rendered in Blender) */
/* The plate is drawn on a canvas and the render waits for it: an <img> was sometimes captured before it was painted. */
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
    <div style={{ ...abs, inset: 0, background: 'linear-gradient(to bottom, rgba(6,12,24,.78) 0%, rgba(6,12,24,.5) 22%, rgba(6,12,24,0) 40%)' }} />
    <div style={{ ...abs, inset: 0, background: 'linear-gradient(to top, rgba(6,12,24,.6) 0%, rgba(6,12,24,0) 22%)' }} />
    <div style={{ ...abs, inset: 0, background: 'radial-gradient(ellipse 75% 60% at 50% 48%, rgba(4,8,16,0) 60%, rgba(4,8,16,.42) 100%)' }} />
  </>
);

/* ------------------------------------------------------------------ title and captions */
const Title: React.FC<{ t: number }> = ({ t }) => {
  if (t >= 1.46) return null;
  const word = (w: string, at: number, color: string) => (
    <span style={{ display: 'inline-block', marginRight: '.2em', color, opacity: at <= 0 ? 1 : ip(t, [at, at + 0.08], [0, 1], LIN), scale: String(ip(t, [at, at + 0.3], [1.35, 1], SPRING)), transformOrigin: '0% 80%' }}>{w}</span>
  );
  return (
    <div style={{ ...abs, left: 76, top: 286, width: 940 }}>
      <div style={{ display: 'inline-block', fontSize: 30, fontWeight: 700, letterSpacing: '.14em', textTransform: 'uppercase', color: C.night, background: C.signal, padding: '8px 16px 7px', borderRadius: 6, fontStretch: '100%' }}>Ægte sag fra Ankenævnet</div>
      <div style={{ marginTop: 22, fontSize: 150, fontWeight: 900, fontStretch: '112%', lineHeight: 0.94, letterSpacing: '-.03em', color: '#fff', textShadow: SHADOW }}>
        {word('Kender', 0, '#fff')}{word('du', 0.34, '#fff')}<br />{word('det?', 0.5, C.signal)}
      </div>
    </div>
  );
};

const Captions: React.FC<{ t: number }> = ({ t }) => {
  const line = LINES.find((l) => t >= l.from && t < l.to);
  if (!line) return null;
  const size = line.size ?? 72;
  return (
    <div style={{ ...abs, left: 76, top: line.top ?? 290, width: 900, fontSize: size, fontWeight: 800, fontStretch: '108%', lineHeight: 1.08, letterSpacing: '-.018em', textShadow: SHADOW, opacity: ip(t, [line.to - 0.12, line.to], [1, 0], LIN) }}>
      {line.words.map(([w, at], i) => (
        <span key={i} style={{ display: 'inline-block', marginRight: '.25em', opacity: ip(t, [at, at + 0.12], [0, 1], LIN), translate: `0px ${ip(t, [at, at + 0.3], [20, 0])}px`, color: line.hi?.includes(i) ? C.signal : '#fff' }}>{w}</span>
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

/* ------------------------------------------------------------------ the status pill that follows your phone in the wide shots */
const Pill: React.FC<{ t: number; frame: number }> = ({ t, frame }) => {
  const [sid] = shotAt(frame);
  let a: [number, number] | null = null; let state: 'btn' | 'wait' | 'ok' = 'wait'; let vis = 1; let born = -9; let lift = 175;
  if (sid === 's02' && t >= 2.6) { a = pt('phone', frame); state = t < T.tap1 + 0.1 ? 'btn' : 'wait'; born = 2.6; }
  else if (sid === 's03') { a = pt('phone', frame); }
  else if (sid === 's05') { a = mix(pt('phone', frame), pt('door', frame), ip(t, [7.75, 8.15], [0, 1], Easing.inOut(Easing.cubic))); lift = 150; }
  else if (sid === 's06') { a = pt('door', frame); state = t < T.ok1 ? 'wait' : 'ok'; lift = 250; }
  else if (sid === 's14') { a = pt('phone', frame); state = 'ok'; }
  else if (sid === 's15' && t < 34.8) { a = mix(pt('phone', frame), pt('door', frame), ip(t, [33.2, 33.6], [0, 1], Easing.inOut(Easing.cubic))); state = 'ok'; vis = ip(t, [33.4, 33.75], [1, 0], LIN); lift = 150; }
  if (!a) return null;
  const cx = Math.max(215, Math.min(760, a[0])), cy = Math.max(620, a[1] - lift);
  const changed = state === 'ok' ? (sid === 's06' ? T.ok1 : -9) : state === 'wait' && sid === 's02' ? T.tap1 + 0.1 : born;
  const sc = ip(t, [changed, changed + 0.1, changed + 0.36], [state === 'btn' ? 0.4 : 0.9, 1.14, 1], OUT) * (state === 'btn' ? ip(t, [T.tap1 - 0.06, T.tap1 + 0.02], [1, 0.9], LIN) : 1);
  const op = vis * (born > 0 ? ip(t, [born, born + 0.12], [0, 1], LIN) : 1);
  const st = {
    btn: { bg: C.signal, fg: C.ink, bd: 'transparent', label: 'Check ind' },
    wait: { bg: 'rgba(10,20,34,.9)', fg: '#fff', bd: 'rgba(255,255,255,.22)', label: 'Checker ind' },
    ok: { bg: C.win, fg: '#fff', bd: 'transparent', label: 'Checket ind' },
  }[state];
  const dots = '.'.repeat(1 + (Math.floor(t * 2.5) % 3));
  return (
    <div style={{ ...abs, inset: 0, opacity: op }}>
      <svg width={1080} height={1920} style={{ ...abs, left: 0, top: 0 }}>
        <line x1={cx} y1={cy} x2={a[0]} y2={a[1]} stroke="rgba(255,255,255,.55)" strokeWidth={3} strokeDasharray="2 9" strokeLinecap="round" />
        <circle cx={a[0]} cy={a[1]} r={7} fill="#fff" />
        {state === 'ok' && sid === 's06' ? <circle cx={cx} cy={cy - 38} r={ip(t, [T.ok1, T.ok1 + 0.5], [30, 190])} fill="none" stroke={C.win} strokeWidth={ip(t, [T.ok1, T.ok1 + 0.5], [10, 0])} /> : null}
      </svg>
      <div style={{ ...abs, left: cx, top: cy, translate: '-50% -100%', scale: String(sc), transformOrigin: '50% 100%' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 14, padding: '13px 28px 13px 18px', borderRadius: 999, background: st.bg, color: st.fg, border: `2px solid ${st.bd}`, fontSize: 40, fontWeight: 750 as any, fontStretch: '104%', whiteSpace: 'nowrap', boxShadow: '0 14px 40px rgba(2,6,14,.6)' }}>
          {state === 'wait' ? <Spinner t={t} size={48} w={7} /> : state === 'ok' ? <Check size={48} w={13} draw={sid === 's06' ? ip(t, [T.ok1 + 0.05, T.ok1 + 0.35], [0, 1]) : 1} /> : <div style={{ width: 46, height: 46, borderRadius: 99, border: `6px solid ${C.ink}`, boxSizing: 'border-box' }} />}
          <span>{st.label}{state === 'wait' ? <span style={{ display: 'inline-block', width: 38 }}>{dots}</span> : null}</span>
        </div>
      </div>
      {sid === 's02' ? <div style={{ ...abs, left: a[0], top: a[1], width: 0, height: 0 }}><div style={{ ...abs, left: -70, top: -70, width: 140, height: 140, borderRadius: 99, border: '5px solid #fff', boxSizing: 'border-box', opacity: ip(t, [T.tap1, T.tap1 + 0.45], [0.9, 0], LIN), scale: String(ip(t, [T.tap1, T.tap1 + 0.45], [0.15, 1.2])), visibility: t >= T.tap1 ? 'visible' : 'hidden' }} /></div> : null}
    </div>
  );
};

/* ------------------------------------------------------------------ the app on the 3D phone (close-ups), pinned with a homography */
const PW = 440, PH = 826;
const PhoneUI: React.FC<{ t: number; frame: number }> = ({ t, frame }) => {
  const [sid] = shotAt(frame);
  if (sid !== 's04' && sid !== 's13') return null;
  const q0 = quad(['ps0', 'ps1', 'ps2', 'ps3'], frame);
  const cxy = [(q0[0][0] + q0[1][0] + q0[2][0] + q0[3][0]) / 4, (q0[0][1] + q0[1][1] + q0[2][1] + q0[3][1]) / 4];
  const q = q0.map((p) => [cxy[0] + (p[0] - cxy[0]) * 1.025, cxy[1] + (p[1] - cxy[1]) * 1.02]);
  const state = sid === 's04' ? 'wait' : t < T.tap3 + 0.1 ? 'idle' : t < T.ok3 ? 'wait' : 'ok';
  const press = sid === 's13' ? ip(t, [T.tap3 - 0.07, T.tap3, T.tap3 + 0.16], [1, 0.9, 1], LIN) : 1;
  const okU = ip(t, [T.ok3, T.ok3 + 0.4], [0, 1]);
  const ring = 268;
  return (
    <div style={{ ...abs, left: 0, top: 0, width: PW, height: PH, transformOrigin: '0 0', transform: quadTransform(PW, PH, q), overflow: 'hidden', borderRadius: 16, color: '#fff',
      background: state === 'ok' ? `linear-gradient(180deg, #0f3a2b 0%, #0a2019 100%)` : 'linear-gradient(180deg, #13243c 0%, #0a1524 100%)', boxShadow: state === 'ok' ? '0 0 90px rgba(47,174,110,.75)' : '0 0 70px rgba(90,150,255,.55)' }}>
      <div style={{ ...abs, left: 34, right: 34, top: 40, display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: 38, fontWeight: 700, fontStretch: '104%' }}>
        <span>Din rejse</span><span style={{ display: 'flex', gap: 7 }}>{[0, 1, 2].map((i) => <i key={i} style={{ width: 9, height: 9, borderRadius: 9, background: 'rgba(255,255,255,.55)', display: 'block' }} />)}</span>
      </div>
      <div style={{ ...abs, left: 34, right: 34, top: 104, height: 3, background: 'rgba(255,255,255,.14)' }} />
      <div style={{ ...abs, left: (PW - ring) / 2, top: 196, width: ring, height: ring, scale: String(press) }}>
        {state === 'idle' ? (
          <div style={{ width: ring, height: ring, borderRadius: ring, background: C.signal, color: C.ink, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 50, fontWeight: 850 as any, fontStretch: '106%', lineHeight: 1, textAlign: 'center', boxShadow: `0 10px 0 #a87f00, 0 0 60px rgba(246,196,25,.5)` }}>Check<br />ind</div>
        ) : state === 'wait' ? (
          <div style={{ position: 'relative', width: ring, height: ring }}>
            <Spinner t={t} size={ring} w={22} color={C.signal} />
            <div style={{ ...abs, inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 46, fontWeight: 800, fontStretch: '104%' }}>Checker</div>
          </div>
        ) : (
          <div style={{ width: ring, height: ring, borderRadius: ring, background: C.win, display: 'flex', alignItems: 'center', justifyContent: 'center', scale: String(ip(t, [T.ok3, T.ok3 + 0.12, T.ok3 + 0.4], [0.7, 1.12, 1])), boxShadow: '0 0 80px rgba(47,174,110,.9)' }}>
            <Check size={190} w={13} draw={ip(t, [T.ok3 + 0.08, T.ok3 + 0.4], [0, 1])} />
          </div>
        )}
      </div>
      <div style={{ ...abs, left: 20, right: 20, top: 520, textAlign: 'center', fontSize: state === 'ok' ? 58 : 42, fontWeight: state === 'ok' ? 850 as any : 600, fontStretch: '104%', lineHeight: 1.1, color: state === 'ok' ? '#fff' : 'rgba(255,255,255,.82)' }}>
        {state === 'idle' ? 'Tryk for at checke ind' : state === 'wait' ? 'Vent et øjeblik' : 'Checket ind'}
      </div>
      <div style={{ ...abs, left: 34, right: 34, bottom: 46, height: 150, borderRadius: 22, background: 'rgba(255,255,255,.07)', border: '2px solid rgba(255,255,255,.1)', boxSizing: 'border-box', padding: '26px 28px' }}>
        <div style={{ height: 16, width: '62%', borderRadius: 9, background: 'rgba(255,255,255,.22)' }} />
        <div style={{ height: 16, width: '40%', borderRadius: 9, background: 'rgba(255,255,255,.12)', marginTop: 20 }} />
        <div style={{ height: 16, width: '52%', borderRadius: 9, background: 'rgba(255,255,255,.12)', marginTop: 20 }} />
      </div>
      {sid === 's13' && t >= T.tap3 && t < T.tap3 + 0.5 ? <div style={{ ...abs, left: PW / 2 - 150, top: 196 + ring / 2 - 150, width: 300, height: 300, borderRadius: 300, border: '8px solid #fff', boxSizing: 'border-box', opacity: ip(t, [T.tap3, T.tap3 + 0.5], [0.9, 0], LIN), scale: String(ip(t, [T.tap3, T.tap3 + 0.5], [0.3, 1.25])) }} /> : null}
      {state === 'ok' ? <div style={{ ...abs, inset: 0, background: '#bff5d6', opacity: 0.85 * (1 - okU) }} /> : null}
    </div>
  );
};

/* ------------------------------------------------------------------ the 3 seconds */
const Stopwatch: React.FC<{ t: number }> = ({ t }) => {
  if (t < T.go1 || t >= 12.35) return null;
  const late = t >= T.ok1;
  const v = Math.min(3, Math.max(0, t - T.go1));
  const txt = late ? '3' : v.toFixed(1).replace('.', ',');
  const k = late ? ip(t, [T.ok1, T.ok1 + 0.1, T.ok1 + 0.4], [1, 1.22, 1]) : 1;
  return (
    <div style={{ ...abs, left: 76, top: 1326, width: 860, opacity: ip(t, [T.go1, T.go1 + 0.18], [0, 1], LIN), translate: `0px ${ip(t, [T.go1, T.go1 + 0.35], [26, 0])}px` }}>
      <div style={{ fontSize: 34, fontWeight: 700, letterSpacing: '.12em', textTransform: 'uppercase', color: late ? '#ffb1a8' : C.muted, textShadow: SHADOW }}>{late ? 'Checket ind' : 'Siden bussen kørte'}</div>
      <div style={{ display: 'flex', alignItems: 'baseline', gap: 18, marginTop: 2, color: late ? '#ff7a6c' : '#fff', textShadow: SHADOW, scale: String(k), transformOrigin: '0% 70%' }}>
        <span style={{ fontSize: 150, fontWeight: 900, fontStretch: '110%', lineHeight: 1, letterSpacing: '-.03em', fontVariantNumeric: 'tabular-nums' }}>{txt}</span>
        <span style={{ fontSize: 68, fontWeight: 800, fontStretch: '106%' }}>{late ? 'sek. for sent' : 'sek.'}</span>
      </div>
    </div>
  );
};

/* ------------------------------------------------------------------ inside the bus: the inspector and the slip */
const KontrolTag: React.FC<{ t: number; frame: number }> = ({ t, frame }) => {
  const [sid] = shotAt(frame);
  if (sid !== 's07' || t < T.kontrol) return null;
  const a = pt('in_red', frame);
  const p = popIn(t, T.kontrol);
  return (
    <div style={{ ...abs, left: Math.max(250, a[0]), top: a[1] - 128, translate: '-50% -100%', opacity: p.opacity, scale: String(p.scale), transformOrigin: '50% 100%' }}>
      <div style={{ background: C.lose, color: '#fff', fontSize: 46, fontWeight: 850 as any, fontStretch: '106%', padding: '12px 26px', borderRadius: 14, whiteSpace: 'nowrap', boxShadow: '0 14px 40px rgba(2,6,14,.6)' }}>Billetkontrol!</div>
      <div style={{ width: 0, height: 0, margin: '0 auto', borderLeft: '16px solid transparent', borderRight: '16px solid transparent', borderTop: `20px solid ${C.lose}` }} />
    </div>
  );
};
const SW = 500, SH = 710;
const SlipText: React.FC<{ t: number; frame: number }> = ({ t, frame }) => {
  const [sid] = shotAt(frame);
  if (sid !== 's08' || t < 13.8) return null;
  const q = quad(['slip0', 'slip1', 'slip2', 'slip3'], frame);
  const stamp = T.slipLand + 0.45;
  const s = interpolate(t, [stamp, stamp + 0.26, stamp + 0.38], [2.4, 0.94, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.bezier(0.6, 0, 0.9, 0.6) });
  return (
    <div style={{ ...abs, left: 0, top: 0, width: SW, height: SH, transformOrigin: '0 0', transform: quadTransform(SW, SH, q), color: C.ink, opacity: ip(t, [13.8, 14.0], [0, 1], LIN) }}>
      <div style={{ ...abs, left: 40, right: 40, top: 46, fontSize: 43, fontWeight: 900, fontStretch: '100%', letterSpacing: '.045em', whiteSpace: 'nowrap' }}>KONTROLAFGIFT</div>
      <div style={{ ...abs, left: 40, right: 40, top: 112, height: 5, background: C.ink }} />
      <div style={{ ...abs, left: 40, right: 40, top: 142, fontSize: 28, fontWeight: 600, lineHeight: 1.5, color: '#3d4856' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between' }}><span>Årsag</span><span style={{ fontWeight: 800, color: C.ink }}>Check-in efter afgang</span></div>
        <div style={{ display: 'flex', justifyContent: 'space-between' }}><span>Check-in</span><span style={{ fontWeight: 800, color: C.lose }}>3 sek. for sent</span></div>
      </div>
      <div style={{ ...abs, left: 40, right: 40, top: 250, borderTop: '3px dashed #9aa3ad' }} />
      <div style={{ ...abs, left: 40, right: 40, top: 286, fontSize: 30, fontWeight: 700, letterSpacing: '.1em', color: '#3d4856' }}>BELØB</div>
      <div style={{ ...abs, left: 36, right: 20, top: 324, fontSize: 112, fontWeight: 900, fontStretch: '100%', letterSpacing: '-.04em', lineHeight: 1, whiteSpace: 'nowrap' }}>1.000 kr.</div>
      <div style={{ ...abs, left: 40, right: 40, top: 482, borderTop: '3px dashed #9aa3ad' }} />
      <div style={{ ...abs, left: 40, top: 520, display: 'flex', gap: 5, height: 92, alignItems: 'stretch' }}>
        {[5, 2, 7, 3, 3, 8, 2, 5, 4, 9, 2, 6, 3, 7].map((w, i) => <i key={i} style={{ display: 'block', width: w * 1.6, background: C.ink, opacity: 0.85 }} />)}
      </div>
      {t >= stamp ? (
        <div style={{ ...abs, left: 330, top: 572, opacity: ip(t, [stamp, stamp + 0.16], [0, 1], LIN), transform: `translate(-50%,-50%) rotate(${ip(t, [stamp, stamp + 0.26], [-20, -11])}deg) scale(${s})` }}>
          <div style={{ border: `8px solid ${C.lose}`, color: C.lose, fontSize: 50, fontWeight: 900, letterSpacing: '.06em', padding: '6px 22px 4px', borderRadius: 12, whiteSpace: 'nowrap' }}>FOR SENT</div>
        </div>
      ) : null}
    </div>
  );
};

/* ------------------------------------------------------------------ the crowd: 63 of 216, and the one */
const Crowd: React.FC<{ t: number; frame: number }> = ({ t, frame }) => {
  const [sid] = shotAt(frame);
  if (sid === 's09' && t >= 16.95) {
    const a = pt('cr_you', frame); const p = popIn(t, 16.95);
    return (
      <div style={{ ...abs, left: a[0], top: a[1] - 26, translate: '-50% -100%', opacity: p.opacity * ip(t, [18.3, 18.48], [1, 0], LIN), scale: String(p.scale), transformOrigin: '50% 100%' }}>
        <div style={{ background: C.signal, color: C.ink, fontSize: 40, fontWeight: 850 as any, padding: '8px 22px', borderRadius: 12 }}>Dig</div>
        <div style={{ width: 0, height: 0, margin: '0 auto', borderLeft: '13px solid transparent', borderRight: '13px solid transparent', borderTop: `17px solid ${C.signal}` }} />
      </div>
    );
  }
  if (sid === 's10') {
    const n = LIT.filter((x) => x <= t).length;
    const last = LIT.filter((x) => x <= t).pop() ?? -9;
    const bump = ip(t, [last, last + 0.05, last + 0.16], [1, 1.06, 1], LIN);
    const done = ip(t, [T.wave1, T.wave1 + 0.12, T.wave1 + 0.45], [1, 1.2, 1]);
    return (
      <>
        <div style={{ ...abs, left: 76, top: 244, display: 'flex', alignItems: 'baseline', gap: 22, textShadow: SHADOW, opacity: ip(t, [18.5, 18.62], [0, 1], LIN) }}>
          <span style={{ fontSize: 250, fontWeight: 900, fontStretch: '112%', lineHeight: 0.9, letterSpacing: '-.04em', color: C.signal, fontVariantNumeric: 'tabular-nums', scale: String(bump * done), transformOrigin: '0% 80%', display: 'inline-block', minWidth: 300 }}>{n}</span>
          <span style={{ fontSize: 92, fontWeight: 850 as any, fontStretch: '108%', color: '#fff', opacity: ip(t, [19.14, 19.3], [0, 1], LIN), translate: `0px ${ip(t, [19.14, 19.44], [20, 0])}px` }}>af 216</span>
        </div>
        <div style={{ ...abs, left: 80, top: 490, width: 900, fontSize: 54, fontWeight: 750 as any, fontStretch: '106%', lineHeight: 1.12, letterSpacing: '-.012em', textShadow: SHADOW, color: '#fff' }}>
          {CROWD_WORDS.map(([w, at], i) => <span key={i} style={{ display: 'inline-block', marginRight: '.25em', opacity: ip(t, [at, at + 0.12], [0, 1], LIN), translate: `0px ${ip(t, [at, at + 0.3], [18, 0])}px`, color: i >= 5 ? C.signal : '#fff' }}>{w}</span>)}
        </div>
        <div style={{ ...abs, left: 80, top: 1440, width: 860, fontSize: 30, fontWeight: 600, color: 'rgba(255,255,255,.78)', textShadow: SHADOW, opacity: ip(t, [21.0, 21.4], [0, 1], LIN) }}>Ankenævnet for Bus, Tog og Metro, aug. 2025 til sep. 2026</div>
      </>
    );
  }
  if (sid === 's11' && t >= 24.45) {
    const a = pt('green', frame); const p = popIn(t, 24.45);
    return (
      <>
        <svg width={1080} height={1920} style={{ ...abs, left: 0, top: 0 }}>
          <circle cx={a[0]} cy={a[1] + 70} r={ip(t, [24.3, 24.9], [40, 210])} fill="none" stroke={C.win} strokeWidth={ip(t, [24.3, 24.9], [12, 0])} />
        </svg>
        <div style={{ ...abs, left: Math.min(760, a[0]), top: a[1] - 40, translate: '-50% -100%', opacity: p.opacity, scale: String(p.scale), transformOrigin: '50% 100%' }}>
          <div style={{ background: C.win, color: '#fff', fontSize: 44, fontWeight: 850 as any, padding: '10px 24px', borderRadius: 14, whiteSpace: 'nowrap', boxShadow: '0 14px 40px rgba(2,6,14,.6)' }}>Annulleret</div>
          <div style={{ width: 0, height: 0, margin: '0 auto', borderLeft: '15px solid transparent', borderRight: '15px solid transparent', borderTop: `19px solid ${C.win}` }} />
        </div>
      </>
    );
  }
  return null;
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
        <div style={{ ...row(0.2), fontSize: 68, fontWeight: 800, fontStretch: '106%', color: C.signal, letterSpacing: '-.02em', marginTop: 4 }}>/rejsekort-app</div>
        <div style={{ ...row(0.2), width: ip(t, [a + 0.3, a + 0.9], [0, 560]), height: 8, background: C.signal, marginTop: 22, borderRadius: 4 }} />
        <div style={{ ...row(0.5), marginTop: 44, fontSize: 31, fontWeight: 600, lineHeight: 1.4, color: 'rgba(255,255,255,.8)' }}>
          Kilde: Ankenævnet for Bus, Tog og Metro, afgørelse 26-0169.<br />Rejsereglerne pkt. 2.4.3.
        </div>
      </div>
    </>
  );
};

/* ------------------------------------------------------------------ sound */
const s = (sec: number) => Math.round(sec * FPS);
type Cue = { src: string; at: number; trim?: number; len?: number; vol?: number; fin?: number; fout?: number; bed?: boolean };
/* under the voice, beds drop to 40 % and short hits to 70 % (0.15 s ramps) */
const duck = (sec: number, bed: boolean) => {
  const low = bed ? 0.4 : 0.7, r = 0.15; let g = 1;
  for (const [a, b] of VOICE) g = Math.min(g, interpolate(sec, [a - r, a, b, b + r], [1, low, low, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }));
  return g;
};
const CUES: Cue[] = [
  // act 1: the street, the bus arrives
  { src: 'sfx/night_street.mp3', at: 0, trim: 20, len: 12.4, vol: 0.8, fin: 0.3, fout: 0.3, bed: true },
  { src: 'sfx/bass_drop.mp3', at: 0.0, len: 1.6, vol: 0.16, fout: 1.0 },
  { src: 'sfx/bus_arrive.mp3', at: 1.5, len: 4.2, vol: 0.9, fin: 0.5, fout: 1.2, bed: true },
  { src: 'sfx/ui-popup-dry.mp3', at: 2.6, vol: 0.5 },
  { src: 'sfx/switch-click-quick.mp3', at: T.tap1 - 0.02, vol: 0.75 },
  { src: 'sfx/air_brake.mp3', at: T.stop1 - 0.25, trim: 0.95, len: 1.3, vol: 0.5, fout: 0.3 },
  { src: 'sfx/sfx_doors.mp3', at: T.doors1, len: 1.2, vol: 0.6, fout: 0.5 },
  { src: 'sfx/bus_idle.mp3', at: 4.2, trim: 4, len: 4.7, vol: 0.7, fin: 0.4, fout: 0.5, bed: true },
  { src: 'sfx/thump.mp3', at: 5.77, vol: 0.28 }, { src: 'sfx/thump.mp3', at: 6.19, vol: 0.24 },
  { src: 'sfx/thump.mp3', at: T.board1 + 0.02, vol: 0.34 }, { src: 'sfx/thump.mp3', at: T.board1 + 0.4, vol: 0.3 },
  { src: 'sfx/sfx_doors.mp3', at: T.close1 - 0.1, trim: 3.5, len: 1.4, vol: 0.5, fout: 0.4 },
  { src: 'sfx/sfx_pullaway.mp3', at: T.go1 - 0.25, trim: 2.6, len: 3.9, vol: 0.5, fin: 0.25, fout: 1.0, bed: true },
  { src: 'sfx/stopwatch.mp3', at: T.go1, trim: 2, len: 3.0, vol: 0.9, fin: 0.05, fout: 0.05 },
  { src: 'sfx/approval.mp3', at: T.ok1, vol: 0.5 },
  { src: 'sfx/thump.mp3', at: T.ok1 + 0.1, vol: 0.5 },
  // inside the bus
  { src: 'sfx/interior_bus.mp3', at: 12.3, trim: 2, len: 4.5, vol: 0.7, fin: 0.15, fout: 0.5, bed: true },
  { src: 'sfx/ui-popup-dry.mp3', at: T.kontrol, vol: 0.55 },
  { src: 'sfx/whoosh-fast.mp3', at: T.slip - 0.05, vol: 0.4 },
  { src: 'sfx/paper-slide.mp3', at: T.slip + 0.25, vol: 0.6 },
  { src: 'sfx/stamp.mp3', at: T.slipLand + 0.45 + 0.02, trim: 0.95, len: 0.4, vol: 0.9 },
  { src: 'sfx/thump.mp3', at: T.slipLand + 0.45 + 0.24, vol: 0.5 },
  // the crowd
  { src: 'sfx/sweep-fast-small.mp3', at: 16.62, vol: 0.4 },
  { src: 'sfx/riser.mp3', at: 16.75, len: 2.0, vol: 0.28, fout: 0.1 },
  { src: 'sfx/wave_ticks.wav', at: 18.5, len: 3.8, vol: 0.75 },
  { src: 'sfx/bass-hit-short.mp3', at: T.wave1, vol: 0.28 },
  { src: 'sfx/negative.mp3', at: T.held, vol: 0.4 },
  { src: 'sfx/approval.mp3', at: T.held + 0.2, vol: 0.5 },
  // act 3: do it right
  { src: 'sfx/whoosh-fast.mp3', at: T.act3 - 0.08, vol: 0.32 },
  { src: 'sfx/night_street.mp3', at: T.act3, trim: 40, len: 11.5, vol: 0.8, fin: 0.3, fout: 1.2, bed: true },
  { src: 'sfx/switch-click-quick.mp3', at: T.tap3 - 0.02, vol: 0.8 },
  { src: 'sfx/bus_arrive.mp3', at: 29.7, len: 4.2, vol: 0.8, fin: 0.6, fout: 1.2, bed: true },
  { src: 'sfx/success.mp3', at: T.ok3, len: 1.9, vol: 0.6, fout: 0.4 },
  { src: 'sfx/air_brake.mp3', at: T.stop3 - 0.25, trim: 0.95, len: 1.3, vol: 0.45, fout: 0.3 },
  { src: 'sfx/sfx_doors.mp3', at: T.doors3, len: 1.2, vol: 0.55, fout: 0.5 },
  { src: 'sfx/thump.mp3', at: T.board3 + 0.02, vol: 0.34 }, { src: 'sfx/thump.mp3', at: T.board3 + 0.4, vol: 0.3 },
  { src: 'sfx/ui-popup-dry.mp3', at: T.endCard, vol: 0.4 },
  { src: 'sfx/sfx_doors.mp3', at: T.close3 - 0.1, trim: 3.5, len: 1.4, vol: 0.4, fout: 0.4 },
  { src: 'sfx/sfx_pullaway.mp3', at: T.go3 - 0.25, trim: 2.6, len: 3.1, vol: 0.42, fin: 0.25, fout: 1.6, bed: true },
];
const Sound: React.FC<{ voice: boolean }> = ({ voice }) => (
  <>
    {CUES.map((c, i) => {
      const len = Math.min(c.len ?? 3, 37.2 - c.at);
      return (
        <Sequence key={i} from={s(c.at)} durationInFrames={Math.max(1, s(len))} layout="none" name={c.src}>
          <Audio src={staticFile(c.src)} trimBefore={c.trim ? s(c.trim) : undefined}
            volume={(f) => (voice ? duck(c.at + f / FPS, !!c.bed) : 1) * (c.vol ?? 1) * Math.min(c.fin ? interpolate(f, [0, s(c.fin)], [0, 1], { extrapolateRight: 'clamp' }) : 1, c.fout ? interpolate(f, [s(len - c.fout), s(len)], [1, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }) : 1)} />
        </Sequence>
      );
    })}
    {voice ? (
      <>
        <Sequence from={0} layout="none" name="VO"><Audio src={staticFile('vo/vo_a.mp3')} volume={1} /></Sequence>
        <Sequence from={s(T.endVo)} layout="none" name="VO end"><Audio src={staticFile('vo/end_a.mp3')} volume={0.8} /></Sequence>
      </>
    ) : null}
  </>
);

/* ------------------------------------------------------------------ the composition */
export const Reel8: React.FC<Reel8Props> = ({ voice }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const sid = shotAt(frame)[0]; const pov = sid === 's04' || sid === 's13';
  return (
    <AbsoluteFill style={{ background: C.deep, fontFamily: 'Archivo', color: '#fff', overflow: 'hidden' }}>
      <div style={{ position: 'absolute', inset: 0, transformOrigin: '540px 1500px', scale: String(pov ? 1.18 : 1) }}>
        <Plate frame={frame} />
        <PhoneUI t={t} frame={frame} />
      </div>
      <Grade />
      <SlipText t={t} frame={frame} />
      <Pill t={t} frame={frame} />
      <KontrolTag t={t} frame={frame} />
      <Crowd t={t} frame={frame} />
      <Stopwatch t={t} />
      <Title t={t} />
      <Captions t={t} />
      <EndCard t={t} />
      <Sound voice={voice} />
    </AbsoluteFill>
  );
};
