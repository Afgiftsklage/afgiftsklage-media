import React from 'react';
import { MIX, duck, type Stem } from './mix';
import { AbsoluteFill, cancelRender, continueRender, delayRender, Easing, interpolate, Sequence, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import { Audio } from '@remotion/media';
import { loadFont } from '@remotion/fonts';
import { BOARD_AT, COUNT_WORDS, D, DURATION, FPS, LINES, shotAt, T, VOICE, VO_CUT, VO_REST_AT } from './timeline';
import { pt, quad, quadTransform } from './track';

loadFont({ family: 'Archivo', url: staticFile('fonts/archivo.woff2'), weight: '100 900', stretch: '62% 125%' });

export type Reel3Props = { voice: boolean; stem?: Stem };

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

/* ------------------------------------------------------------------ the stake, on screen from the first frame (Reel 1 stats, 30 Nov: 34 % skipped in the first 3 s) */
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
const Cross: React.FC<{ size: number; w: number; draw: number; color?: string }> = ({ size, w, draw, color = '#fff' }) => (
  <svg width={size} height={size} viewBox="0 0 100 100" style={{ display: 'block' }}>
    <path d="M26 26 L74 74" fill="none" stroke={color} strokeWidth={w} strokeLinecap="round" strokeDasharray={70} strokeDashoffset={70 * (1 - Math.min(1, draw * 2))} />
    <path d="M74 26 L26 74" fill="none" stroke={color} strokeWidth={w} strokeLinecap="round" strokeDasharray={70} strokeDashoffset={70 * (1 - Math.max(0, draw * 2 - 1))} />
  </svg>
);

/* ------------------------------------------------------------------ the card reader's screen, pinned to the 3D screen */
const RW = 380, RH = 280;
const ReaderUI: React.FC<{ t: number; frame: number }> = ({ t, frame }) => {
  const [sid] = shotAt(frame);
  if (!['s01', 's04', 's05', 's10', 's11', 's13'].includes(sid)) return null;
  const q = quad(['rs0', 'rs1', 'rs2', 'rs3'], frame);
  const errAt = sid === 's01' ? T.err1 : sid === 's04' ? T.errA : sid === 's05' ? T.err2 : sid === 's13' ? 30.81 : 99;
  const err = sid === 's04' ? (t >= T.errA && t < T.errA + 0.9) : t >= errAt;
  const off = sid === 's10' || sid === 's11';
  const k = ip(t, [errAt, errAt + 0.1, errAt + 0.35], [0.7, 1.08, 1]);
  return (
    <div style={{ ...abs, left: 0, top: 0, width: RW, height: RH, transformOrigin: '0 0', transform: quadTransform(RW, RH, q), overflow: 'hidden', borderRadius: 10,
      background: off ? '#0d1626' : err ? 'linear-gradient(180deg,#c8231b,#8e130e)' : 'linear-gradient(180deg,#1d3a66,#0f2140)', color: '#fff', fontFamily: 'Archivo',
      boxShadow: err && !off ? '0 0 60px rgba(255,40,30,.8)' : 'none' }}>
      {off ? (
        <div style={{ ...abs, inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 150, fontWeight: 900, color: 'rgba(255,255,255,.18)' }}>?</div>
      ) : err ? (
        <div style={{ ...abs, inset: 0, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 6, scale: String(k) }}>
          <Cross size={150} w={15} draw={ip(t, [errAt, errAt + 0.22], [0, 1], LIN)} />
          <div style={{ fontSize: 48, fontWeight: 850 as any, fontStretch: '104%', lineHeight: 1 }}>Fejl. Prøv igen</div>
        </div>
      ) : (
        <div style={{ ...abs, inset: 0, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 16 }}>
          <div style={{ width: 120, height: 78, borderRadius: 12, border: '7px solid #fff', boxSizing: 'border-box', opacity: 0.6 + 0.4 * Math.sin(t * 6) ** 2 }} />
          <div style={{ fontSize: 44, fontWeight: 750 as any, fontStretch: '104%' }}>Hold kortet her</div>
        </div>
      )}
    </div>
  );
};
/* red flood on the second error: the one moment */
const RedFlood: React.FC<{ t: number; frame: number }> = ({ t, frame }) => {
  const [sid] = shotAt(frame);
  if (sid !== 's05' || t < T.err2) return null;
  const o = ip(t, [T.err2, T.err2 + 0.06, T.err2 + 0.9], [0, 0.85, 0.35]);
  return <div style={{ ...abs, inset: 0, background: 'radial-gradient(ellipse 70% 55% at 50% 45%, rgba(224,40,30,0) 45%, rgba(200,20,15,.9) 100%)', opacity: o, mixBlendMode: 'screen' }} />;
};

/* ------------------------------------------------------------------ the phone: app check-in (POV) and the photo of the error */
const PW = 440, PH = 826;
const PhoneUI: React.FC<{ t: number; frame: number }> = ({ t, frame }) => {
  const [sid] = shotAt(frame);
  if (sid !== 's06' && sid !== 's13') return null;
  const q0 = quad(['ps0', 'ps1', 'ps2', 'ps3'], frame);
  const cxy = [(q0[0][0] + q0[1][0] + q0[2][0] + q0[3][0]) / 4, (q0[0][1] + q0[1][1] + q0[2][1] + q0[3][1]) / 4];
  const q = q0.map((p) => [cxy[0] + (p[0] - cxy[0]) * 1.025, cxy[1] + (p[1] - cxy[1]) * 1.02]);
  const box: React.CSSProperties = { ...abs, left: 0, top: 0, width: PW, height: PH, transformOrigin: '0 0', transform: quadTransform(PW, PH, q), overflow: 'hidden', borderRadius: 16, color: '#fff' };
  if (sid === 's13') {
    const fl = t >= T.flash ? Math.exp(-(t - T.flash) * 7) : 0;
    const shot = t >= T.flash;
    return (
      <div style={{ ...box, background: '#05080d' }}>
        <div style={{ ...abs, left: 70, right: 70, top: 250, height: 250, borderRadius: 14, background: 'linear-gradient(180deg,#c8231b,#8e130e)', display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: '0 0 50px rgba(255,40,30,.6)' }}>
          <Cross size={150} w={15} draw={1} />
        </div>
        {[[40, 200, 1, 1], [PW - 40, 200, -1, 1], [40, 550, 1, -1], [PW - 40, 550, -1, -1]].map(([x, y, sx, sy], i) => (
          <div key={i} style={{ ...abs, left: x - (sx < 0 ? 60 : 0), top: y - (sy < 0 ? 60 : 0), width: 60, height: 60, borderLeft: sx > 0 ? '7px solid #fff' : undefined, borderRight: sx < 0 ? '7px solid #fff' : undefined, borderTop: sy > 0 ? '7px solid #fff' : undefined, borderBottom: sy < 0 ? '7px solid #fff' : undefined }} />
        ))}
        <div style={{ ...abs, left: PW / 2 - 56, bottom: 60, width: 112, height: 112, borderRadius: 112, border: '8px solid #fff', boxSizing: 'border-box', padding: 8 }}>
          <div style={{ width: '100%', height: '100%', borderRadius: 99, background: '#fff', scale: String(ip(t, [T.flash - 0.08, T.flash, T.flash + 0.15], [1, 0.8, 1], LIN)) }} />
        </div>
        {shot ? <div style={{ ...abs, left: 60, bottom: 76, width: 76, height: 76, borderRadius: 12, background: '#c8231b', border: '4px solid #fff', scale: String(ip(t, [T.flash + 0.1, T.flash + 0.4], [0.2, 1], SPRING)) }} /> : null}
        <div style={{ ...abs, inset: 0, background: '#fff', opacity: fl }} />
      </div>
    );
  }
  const state = t < T.app + 0.1 ? 'idle' : t < T.ok ? 'wait' : 'ok';
  const press = ip(t, [T.app - 0.07, T.app, T.app + 0.16], [1, 0.9, 1], LIN);
  const okU = ip(t, [T.ok, T.ok + 0.4], [0, 1]);
  const ring = 268;
  return (
    <div style={{ ...box, background: state === 'ok' ? 'linear-gradient(180deg, #0f3a2b 0%, #0a2019 100%)' : 'linear-gradient(180deg, #13243c 0%, #0a1524 100%)', boxShadow: state === 'ok' ? '0 0 90px rgba(47,174,110,.75)' : '0 0 70px rgba(90,150,255,.55)' }}>
      <div style={{ ...abs, left: 34, right: 34, top: 40, display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: 38, fontWeight: 700, fontStretch: '104%' }}>
        <span>Din rejse</span><span style={{ display: 'flex', gap: 7 }}>{[0, 1, 2].map((i) => <i key={i} style={{ width: 9, height: 9, borderRadius: 9, background: 'rgba(255,255,255,.55)', display: 'block' }} />)}</span>
      </div>
      <div style={{ ...abs, left: 34, right: 34, top: 104, height: 3, background: 'rgba(255,255,255,.14)' }} />
      <div style={{ ...abs, left: (PW - ring) / 2, top: 196, width: ring, height: ring, scale: String(press) }}>
        {state === 'idle' ? (
          <div style={{ width: ring, height: ring, borderRadius: ring, background: C.signal, color: C.ink, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 50, fontWeight: 850 as any, fontStretch: '106%', lineHeight: 1, textAlign: 'center', boxShadow: '0 10px 0 #a87f00, 0 0 60px rgba(246,196,25,.5)' }}>Check<br />ind</div>
        ) : state === 'wait' ? (
          <div style={{ position: 'relative', width: ring, height: ring }}>
            <Spinner t={t} size={ring} w={22} color={C.signal} />
            <div style={{ ...abs, inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 46, fontWeight: 800, fontStretch: '104%' }}>Checker</div>
          </div>
        ) : (
          <div style={{ width: ring, height: ring, borderRadius: ring, background: C.win, display: 'flex', alignItems: 'center', justifyContent: 'center', scale: String(ip(t, [T.ok, T.ok + 0.12, T.ok + 0.4], [0.7, 1.12, 1])), boxShadow: '0 0 80px rgba(47,174,110,.9)' }}>
            <Check size={190} w={13} draw={ip(t, [T.ok + 0.08, T.ok + 0.4], [0, 1])} />
          </div>
        )}
      </div>
      <div style={{ ...abs, left: 20, right: 20, top: 520, textAlign: 'center', fontSize: state === 'ok' ? 58 : 42, fontWeight: state === 'ok' ? 850 as any : 600, fontStretch: '104%', lineHeight: 1.1, color: state === 'ok' ? '#fff' : 'rgba(255,255,255,.82)' }}>
        {state === 'idle' ? 'Tryk for at checke ind' : state === 'wait' ? 'Vent et øjeblik' : 'Checket ind'}
      </div>
      {t >= T.app && t < T.app + 0.5 ? <div style={{ ...abs, left: PW / 2 - 150, top: 196 + ring / 2 - 150, width: 300, height: 300, borderRadius: 300, border: '8px solid #fff', boxSizing: 'border-box', opacity: ip(t, [T.app, T.app + 0.5], [0.9, 0], LIN), scale: String(ip(t, [T.app, T.app + 0.5], [0.3, 1.25])) }} /> : null}
      {state === 'ok' ? <div style={{ ...abs, inset: 0, background: '#bff5d6', opacity: 0.85 * (1 - okU) }} /> : null}
    </div>
  );
};

/* ------------------------------------------------------------------ "already on board" pill on the bus as it leaves */
const Aboard: React.FC<{ t: number; frame: number }> = ({ t, frame }) => {
  const [sid] = shotAt(frame);
  if (sid !== 's07' || t < 10.8 + D) return null;
  const a = pt('door', frame); const p = popIn(t, 10.8 + D);
  const cx = Math.max(330, Math.min(750, a[0])), cy = Math.max(760, a[1] - 230);
  return (
    <div style={{ ...abs, left: cx, top: cy, translate: '-50% -100%', opacity: p.opacity, scale: String(p.scale), transformOrigin: '50% 100%' }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 14, padding: '13px 28px 13px 20px', borderRadius: 999, background: 'rgba(10,20,34,.92)', border: '2px solid rgba(255,255,255,.22)', fontSize: 40, fontWeight: 750 as any, fontStretch: '104%', whiteSpace: 'nowrap', boxShadow: '0 14px 40px rgba(2,6,14,.6)' }}>
        <div style={{ width: 22, height: 22, borderRadius: 22, background: C.lose }} />Checket ind efter påstigning
      </div>
    </div>
  );
};

/* ------------------------------------------------------------------ inside: the inspector and the slip */
const KontrolTag: React.FC<{ t: number; frame: number }> = ({ t, frame }) => {
  const [sid] = shotAt(frame);
  if (sid !== 's08' || t < T.kontrol) return null;
  const a = pt('in_red', frame); const p = popIn(t, T.kontrol);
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
  const hook = sid === 's02';
  const t0 = hook ? T.slip0 : T.slip;
  if ((!hook && sid !== 's09') || t < t0 - 0.2) return null;
  const q = quad(['slip0', 'slip1', 'slip2', 'slip3'], frame);
  const stamp = hook ? 99 : T.slipLand + 0.3;
  const s = interpolate(t, [stamp, stamp + 0.26, stamp + 0.38], [2.4, 0.94, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.bezier(0.6, 0, 0.9, 0.6) });
  return (
    <div style={{ ...abs, left: 0, top: 0, width: SW, height: SH, transformOrigin: '0 0', transform: quadTransform(SW, SH, q), color: C.ink, opacity: ip(t, [t0, t0 + 0.2], [0, 1], LIN) }}>
      <div style={{ ...abs, left: 40, right: 40, top: 46, fontSize: 43, fontWeight: 900, fontStretch: '100%', letterSpacing: '.045em', whiteSpace: 'nowrap' }}>KONTROLAFGIFT</div>
      <div style={{ ...abs, left: 40, right: 40, top: 112, height: 5, background: C.ink }} />
      <div style={{ ...abs, left: 40, right: 40, top: 142, fontSize: 28, fontWeight: 600, lineHeight: 1.25, color: '#3d4856' }}>
        <div>Årsag</div>
        <div style={{ fontWeight: 800, color: C.lose, fontSize: 30, lineHeight: 1.15, marginTop: 4 }}>Check-in efter påstigning</div>
      </div>
      <div style={{ ...abs, left: 40, right: 40, top: 272, borderTop: '3px dashed #9aa3ad' }} />
      <div style={{ ...abs, left: 40, right: 40, top: 296, fontSize: 30, fontWeight: 700, letterSpacing: '.1em', color: '#3d4856' }}>BELØB</div>
      <div style={{ ...abs, left: 40, right: 30, top: 334, fontSize: 100, fontWeight: 900, fontStretch: '100%', letterSpacing: '-.04em', lineHeight: 1, whiteSpace: 'nowrap' }}>1.000 kr.</div>
      <div style={{ ...abs, left: 40, right: 40, top: 482, borderTop: '3px dashed #9aa3ad' }} />
      <div style={{ ...abs, left: 40, top: 520, display: 'flex', gap: 5, height: 92, alignItems: 'stretch' }}>
        {[5, 2, 7, 3, 3, 8, 2, 5, 4, 9, 2, 6, 3, 7].map((w, i) => <i key={i} style={{ display: 'block', width: w * 1.6, background: C.ink, opacity: 0.85 }} />)}
      </div>
      {t >= stamp ? (
        <div style={{ ...abs, left: 250, top: 572, opacity: ip(t, [stamp, stamp + 0.16], [0, 1], LIN), transform: `translate(-50%,-50%) rotate(${ip(t, [stamp, stamp + 0.26], [-20, -11])}deg) scale(${s})` }}>
          <div style={{ border: `8px solid ${C.lose}`, color: C.lose, fontSize: 44, fontWeight: 900, letterSpacing: '.06em', padding: '6px 20px 4px', borderRadius: 12, whiteSpace: 'nowrap' }}>FOR SENT</div>
        </div>
      ) : null}
    </div>
  );
};

/* ------------------------------------------------------------------ the complaint and the decision */
const Complaint: React.FC<{ t: number; frame: number }> = ({ t, frame }) => {
  const [sid] = shotAt(frame);
  if (sid !== 's10') return null;
  const a = T.klage;
  return (
    <div style={{ ...abs, left: 90, top: 1180, width: 900, opacity: ip(t, [a, a + 0.18], [0, 1], LIN) * ip(t, [16.8 + D, 17.0 + D], [1, 0], LIN), translate: `0px ${ip(t, [a, a + 0.5], [60, 0])}px`, rotate: `${ip(t, [a, a + 0.5], [-4, -1.5])}deg` }}>
      <div style={{ background: C.paper, color: C.ink, borderRadius: 18, padding: '30px 38px 34px', boxShadow: '0 24px 60px rgba(2,6,14,.7)' }}>
        <div style={{ fontSize: 30, fontWeight: 800, letterSpacing: '.14em', color: '#5a6676' }}>KLAGE</div>
        <div style={{ height: 4, background: C.ink, margin: '12px 0 18px' }} />
        <div style={{ fontSize: 54, fontWeight: 850 as any, fontStretch: '104%', lineHeight: 1.1, letterSpacing: '-.01em' }}>»Kortlæseren i bussen virkede ikke.«</div>
      </div>
    </div>
  );
};
const Verdict: React.FC<{ t: number; frame: number }> = ({ t, frame }) => {
  const [sid] = shotAt(frame);
  if (sid !== 's11') return null;
  const a = pt('reader', frame); const q = popIn(t, T.question);
  const v = T.verdict;
  const strike = ip(t, [v, v + 0.35], [0, 1]);
  return (
    <>
      {t >= T.question ? (
        <div style={{ ...abs, left: Math.max(300, Math.min(780, a[0])), top: Math.max(820, a[1] - 190), translate: '-50% -100%', opacity: q.opacity * ip(t, [v - 0.2, v], [1, 0], LIN), scale: String(q.scale), transformOrigin: '50% 100%' }}>
          <div style={{ background: 'rgba(10,20,34,.94)', border: '2px solid rgba(255,255,255,.25)', color: '#fff', fontSize: 50, fontWeight: 850 as any, fontStretch: '106%', padding: '14px 30px', borderRadius: 16, whiteSpace: 'nowrap', boxShadow: '0 14px 40px rgba(2,6,14,.6)' }}>Virkede kortlæseren<span style={{ color: C.signal }}>?</span></div>
          <div style={{ width: 0, height: 0, margin: '0 auto', borderLeft: '16px solid transparent', borderRight: '16px solid transparent', borderTop: '20px solid rgba(10,20,34,.94)' }} />
        </div>
      ) : null}
      {t >= v - 0.3 ? (
        <div style={{ ...abs, left: 80, top: 1240, width: 920, opacity: ip(t, [v - 0.3, v - 0.1], [0, 1], LIN) }}>
          <div style={{ display: 'flex', alignItems: 'baseline', gap: 30, textShadow: SHADOW }}>
            <div style={{ position: 'relative', fontSize: 120, fontWeight: 900, fontStretch: '108%', letterSpacing: '-.04em', color: strike > 0.5 ? 'rgba(255,255,255,.55)' : '#fff' }}>
              1.000 kr.
              <div style={{ ...abs, left: -8, top: '52%', height: 12, width: `${strike * 104}%`, background: C.lose, borderRadius: 6, rotate: '-6deg' }} />
            </div>
            <div style={{ fontSize: 130, fontWeight: 900, fontStretch: '110%', letterSpacing: '-.04em', color: '#fff', opacity: ip(t, [v + 0.35, v + 0.5], [0, 1], LIN), scale: String(ip(t, [v + 0.35, v + 0.7], [1.5, 1], SPRING)), transformOrigin: '0% 70%' }}>0 kr.</div>
          </div>
          <div style={{ display: 'inline-block', marginTop: 20, background: C.win, color: '#fff', fontSize: 56, fontWeight: 850 as any, padding: '12px 30px', borderRadius: 16, opacity: ip(t, [v + 0.55, v + 0.7], [0, 1], LIN), scale: String(ip(t, [v + 0.55, v + 0.9], [0.5, 1], SPRING)), transformOrigin: '0% 50%', boxShadow: '0 0 60px rgba(47,174,110,.6)' }}>Annulleret</div>
        </div>
      ) : null}
    </>
  );
};

/* ------------------------------------------------------------------ 1 of 6 */
const OneOfSix: React.FC<{ t: number; frame: number }> = ({ t, frame }) => {
  const [sid] = shotAt(frame);
  if (sid !== 's12') return null;
  const w = pt('tk1', frame); const p = popIn(t, T.win + 0.05);
  const bump = ip(t, [T.win, T.win + 0.1, T.win + 0.4], [1, 1.2, 1]);
  return (
    <>
      <div style={{ ...abs, left: 76, top: 250, display: 'flex', alignItems: 'baseline', gap: 26, textShadow: SHADOW }}>
        <span style={{ fontSize: 120, fontWeight: 850 as any, fontStretch: '108%', color: '#fff', opacity: ip(t, [23.76 + D, 23.9 + D], [0, 1], LIN) }}>Kun</span>
        <span style={{ fontSize: 250, fontWeight: 900, fontStretch: '112%', lineHeight: 0.9, letterSpacing: '-.04em', color: C.win, opacity: ip(t, [T.win, T.win + 0.1], [0, 1], LIN), scale: String(bump), transformOrigin: '50% 80%', display: 'inline-block' }}>1</span>
        <span style={{ fontSize: 120, fontWeight: 850 as any, fontStretch: '108%', color: '#fff', opacity: ip(t, [24.4 + D, 24.55 + D], [0, 1], LIN), translate: `0px ${ip(t, [24.4 + D, 24.7 + D], [20, 0])}px` }}>af 6</span>
      </div>
      <div style={{ ...abs, left: 80, top: 520, width: 900, fontSize: 56, fontWeight: 750 as any, fontStretch: '106%', lineHeight: 1.12, letterSpacing: '-.012em', textShadow: SHADOW, color: '#fff' }}>
        {COUNT_WORDS.map(([wd, at], i) => <span key={i} style={{ display: 'inline-block', marginRight: '.25em', opacity: ip(t, [at, at + 0.12], [0, 1], LIN), translate: `0px ${ip(t, [at, at + 0.3], [18, 0])}px`, color: /^vundet/.test(wd) ? C.win : '#fff' }}>{wd}</span>)}
      </div>
      {t >= T.win ? (
        <div style={{ ...abs, left: w[0], top: w[1] - 20, translate: '-50% -100%', opacity: p.opacity, scale: String(p.scale), transformOrigin: '50% 100%' }}>
          <div style={{ background: C.win, color: '#fff', fontSize: 40, fontWeight: 850 as any, padding: '8px 22px', borderRadius: 12, whiteSpace: 'nowrap' }}>Vundet</div>
          <div style={{ width: 0, height: 0, margin: '0 auto', borderLeft: '13px solid transparent', borderRight: '13px solid transparent', borderTop: `17px solid ${C.win}` }} />
        </div>
      ) : null}
      <div style={{ ...abs, left: 80, top: 1500, width: 860, fontSize: 30, fontWeight: 600, color: 'rgba(255,255,255,.78)', textShadow: SHADOW, opacity: ip(t, [25.2 + D, 25.6 + D], [0, 1], LIN) }}>Ankenævnet for Bus, Tog og Metro, aug. 2025 til sep. 2026</div>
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
          Kilde: Ankenævnet for Bus, Tog og Metro, afgørelse 26-0012.<br />Rejsereglerne pkt. 2.4.3.
        </div>
      </div>
    </>
  );
};

/* ------------------------------------------------------------------ sound (licences: ../CREDITS.txt) */
const s = (sec: number) => Math.round(sec * FPS);
type Cue = { src: string; at: number; trim?: number; len?: number; vol?: number; fin?: number; fout?: number; bed?: boolean };
const CUES: Cue[] = [
  // hook: the reader, then the slip (inside, bus standing)
  { src: 'sfx/interior_bus.mp3', at: 0, trim: 2, len: 5.5, vol: 0.5, fin: 0.2, fout: 0.3, bed: true },
  { src: 'sfx/switch-click-quick.mp3', at: T.tap1 - 0.02, vol: 0.7 },
  { src: 'sfx/negative.mp3', at: T.err1, vol: 0.55 },
  { src: 'sfx/whoosh-fast.mp3', at: T.slip0 - 0.05, vol: 0.4 },
  { src: 'sfx/paper-slide.mp3', at: T.slip0 + 0.25, vol: 0.55 },
  // back to the start: the bus is at the stop, you get on
  { src: 'sfx/sweep-fast-small.mp3', at: BOARD_AT - 0.2, vol: 0.45 },
  { src: 'sfx/night_street.mp3', at: BOARD_AT, trim: 20, len: 1.5, vol: 0.8, fin: 0.1, fout: 0.3, bed: true },
  { src: 'sfx/bus_idle.mp3', at: BOARD_AT, trim: 4, len: 1.5, vol: 0.6, fin: 0.1, fout: 0.3, bed: true },
  { src: 'sfx/thump.mp3', at: T.board + 0.02, vol: 0.34 }, { src: 'sfx/thump.mp3', at: T.board + 0.4, vol: 0.3 },
  // the first try, the second try
  { src: 'sfx/interior_bus.mp3', at: 6.9, trim: 5, len: 6.8, vol: 0.5, fin: 0.15, fout: 0.3, bed: true },
  { src: 'sfx/switch-click-quick.mp3', at: T.tapA - 0.02, vol: 0.7 },
  { src: 'sfx/negative.mp3', at: T.errA, vol: 0.3 },
  { src: 'sfx/switch-click-quick.mp3', at: T.tap2 - 0.02, vol: 0.75 },
  { src: 'sfx/negative.mp3', at: T.err2 - 0.06, vol: 0.25 },
  { src: 'sfx/bass-hit-short.mp3', at: T.err2 - 0.06, vol: 0.12 },
  // the app
  { src: 'sfx/ui-popup-dry.mp3', at: T.app - 0.02, vol: 0.5 },
  { src: 'sfx/approval.mp3', at: T.ok, vol: 0.5 },
  // the bus leaves
  { src: 'sfx/night_street.mp3', at: 13.66, trim: 30, len: 2.0, vol: 0.7, fin: 0.2, fout: 0.3, bed: true },
  { src: 'sfx/sfx_doors.mp3', at: T.close - 0.1, trim: 3.5, len: 1.0, vol: 0.4, fout: 0.3 },
  { src: 'sfx/sfx_pullaway.mp3', at: T.go - 0.25, trim: 2.6, len: 2.1, vol: 0.5, fin: 0.25, fout: 0.5, bed: true },
  { src: 'sfx/ui-popup-dry.mp3', at: 10.8 + D, vol: 0.4 },
  // inspection and slip
  { src: 'sfx/interior_bus.mp3', at: 15.66, trim: 9, len: 5.0, vol: 0.6, fin: 0.15, fout: 0.5, bed: true },
  { src: 'sfx/ui-popup-dry.mp3', at: T.kontrol, vol: 0.55 },
  { src: 'sfx/whoosh-fast.mp3', at: T.slip - 0.05, vol: 0.4 },
  { src: 'sfx/paper-slide.mp3', at: T.slip + 0.25, vol: 0.6 },
  { src: 'sfx/stamp.mp3', at: T.slipLand + 0.3 + 0.02, trim: 0.95, len: 0.4, vol: 0.9 },
  { src: 'sfx/thump.mp3', at: T.slipLand + 0.3 + 0.24, vol: 0.5 },
  // complaint and decision
  { src: 'sfx/paper-slide.mp3', at: T.klage, vol: 0.55 },
  { src: 'sfx/ui-popup-dry.mp3', at: T.question, vol: 0.45 },
  { src: 'sfx/riser.mp3', at: T.verdict - 1.4, len: 1.4, vol: 0.25, fout: 0.1 },
  { src: 'sfx/sweep-fast-small.mp3', at: T.verdict, vol: 0.4 },
  { src: 'sfx/success.mp3', at: T.verdict + 0.55, len: 1.9, vol: 0.55, fout: 0.4 },
  // 1 of 6
  { src: 'sfx/whoosh-fast.mp3', at: 25.86, vol: 0.32 },
  { src: 'sfx/wave_ticks.wav', at: T.tk0, len: 0.8, vol: 0.6, fout: 0.2 },
  { src: 'sfx/approval.mp3', at: T.win, vol: 0.5 },
  { src: 'sfx/negative.mp3', at: T.lose, vol: 0.35 },
  // the photo
  { src: 'sfx/interior_bus.mp3', at: 30.81, trim: 15, len: 3.1, vol: 0.5, fin: 0.15, fout: 0.4, bed: true },
  { src: 'sfx/switch-click-quick.mp3', at: T.flash - 0.02, vol: 0.9 },
  // end
  { src: 'sfx/night_street.mp3', at: 33.86, trim: 40, len: 3.8, vol: 0.7, fin: 0.3, fout: 1.0, bed: true },
  { src: 'sfx/ui-popup-dry.mp3', at: T.endCard, vol: 0.4 },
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
        <Sequence from={0} durationInFrames={s(VO_CUT)} layout="none" name="VO lines 1-2"><Audio src={staticFile('vo/vo_a.mp3')} volume={MIX.voice} /></Sequence>
        <Sequence from={s(BOARD_AT)} layout="none" name="VO boarding line"><Audio src={staticFile('vo/board_fejl_a.mp3')} volume={MIX.voice} /></Sequence>
        <Sequence from={s(VO_REST_AT)} layout="none" name="VO lines 3-12"><Audio src={staticFile('vo/vo_a.mp3')} trimBefore={s(VO_CUT)} volume={MIX.voice} /></Sequence>
        <Sequence from={s(T.endVo)} layout="none" name="VO end"><Audio src={staticFile('vo/end_a.mp3')} volume={MIX.voiceEnd} /></Sequence>
      </>
    ) : null}
  </>
);


/* ------------------------------------------------------------------ back to the start (after the hook): a short rewind */
const Rewind: React.FC<{ t: number }> = ({ t }) => {
  const a = BOARD_AT - 0.18, b = BOARD_AT + 0.55;
  if (t < a || t > b) return null;
  const k = ip(t, [a, BOARD_AT, b], [0, 1, 0], LIN);
  return (
    <>
      <div style={{ ...abs, inset: 0, background: 'repeating-linear-gradient(0deg, rgba(255,255,255,.07) 0 2px, rgba(0,0,0,0) 2px 7px)', opacity: k }} />
      <div style={{ ...abs, inset: 0, background: '#cfe0ff', opacity: 0.5 * ip(t, [a, BOARD_AT, BOARD_AT + 0.12], [0, 1, 0], LIN), mixBlendMode: 'screen' }} />
      <div style={{ ...abs, right: 70, top: 700, display: 'flex', alignItems: 'center', gap: 10, opacity: k, color: '#fff', fontSize: 40, fontWeight: 800, textShadow: SHADOW }}>
        <svg width={70} height={44} viewBox="0 0 70 44"><path d="M34 2 L4 22 L34 42 Z M68 2 L38 22 L68 42 Z" fill="#fff" /></svg>
      </div>
    </>
  );
};

/* ------------------------------------------------------------------ the composition */
export const Reel3: React.FC<Reel3Props> = ({ voice, stem = 'all' }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const sid = shotAt(frame)[0]; const pov = sid === 's06';
  return (
    <AbsoluteFill style={{ background: C.deep, fontFamily: 'Archivo', color: '#fff', overflow: 'hidden' }}>
      <div style={{ position: 'absolute', inset: 0, transformOrigin: '540px 1500px', scale: String(pov ? 1.18 : 1) }}>
        <Plate frame={frame} />
        <ReaderUI t={t} frame={frame} />
        <PhoneUI t={t} frame={frame} />
      </div>
      <RedFlood t={t} frame={frame} />
      <Grade />
      <SlipText t={t} frame={frame} />
      <Aboard t={t} frame={frame} />
      <KontrolTag t={t} frame={frame} />
      <Complaint t={t} frame={frame} />
      <Verdict t={t} frame={frame} />
      <OneOfSix t={t} frame={frame} />
      {/* no red stake badge: the slip shows the amount right after the hook (Mads, 30 Nov) */}
      <Rewind t={t} />
      <Tag t={t} />
      <Captions t={t} />
      <EndCard t={t} />
      <Sound voice={voice} stem={stem} />
    </AbsoluteFill>
  );
};
