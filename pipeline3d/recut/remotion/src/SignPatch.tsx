import React from 'react';
import { AbsoluteFill, cancelRender, continueRender, delayRender, Easing, interpolate, staticFile, useCurrentFrame } from 'remotion';
import { loadFont } from '@remotion/fonts';

// A patch for a FINISHED Reel where a caption line runs across a light sign and can't be read (Reel 13, "din partner." over the
// white "SELVBETJENING" sign). The source project is not needed: the old sign is covered, frame by frame, by a dark one of the same
// size (rects come from track_sign.py), and the part of the caption that the new sign hides is drawn again inside it,
// with the same type, timing and motion as the original caption, so the two meet without a seam.
export type SignPatchProps = {
  f0: number;                                   // source frame of the first patch frame
  rects: [number, number, number, number][];    // per frame: left, right, top, bottom of the old sign (its light area)
  label: string;
  lines: string[];
  caption: { words: [string, number][]; hi: number[]; top: number; to: number };   // times in seconds of the source
  pad?: number;
  born?: number;                                // second the old sign pops in (scale .4 to 1 over .34 s, from its bottom centre); leave out if it is simply there
};

const SIGNAL = '#f6c419';
const SHADOW = '0 2px 0 rgba(4,9,18,.6), 0 6px 26px rgba(4,9,18,.9), 0 0 60px rgba(4,9,18,.6)';
const OUT = Easing.bezier(0.23, 1, 0.32, 1);
const SPRING = Easing.bezier(0.3, 1.5, 0.5, 1);
const ip = (t: number, i: number[], o: number[], easing: (n: number) => number = OUT) =>
  interpolate(t, i, o, { extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing });

export const SignPatch: React.FC<SignPatchProps> = ({ f0, rects, label, lines, caption, pad = 5, born }) => {
  const i = useCurrentFrame();
  const t = (f0 + i) / 30;
  const [h] = React.useState(() => delayRender('font'));
  React.useEffect(() => {
    loadFont({ family: 'Archivo', url: staticFile('fonts/archivo.woff2'), weight: '100 900', stretch: '62% 125%' })
      .then(() => Promise.all([700, 800, 900].map((w) => document.fonts.load(`${w} 40px Archivo`, 'Køb æøå %'))))
      .then(() => continueRender(h))
      .catch((e) => cancelRender(e));
  }, [h]);
  const r = rects[Math.min(i, rects.length - 1)];
  const [l, rt, tp, bt] = [r[0] - pad, r[1] + pad, r[2] - pad, r[3] + pad];
  const w = rt - l, hgt = bt - tp;
  return (
    <AbsoluteFill style={{ fontFamily: 'Archivo', color: '#fff' }}>
      <div style={{ position: 'absolute', left: l, top: tp, width: w, height: hgt, borderRadius: 16, background: '#17263c', scale: String(born === undefined ? 1 : ip(t, [born, born + 0.34], [0.4, 1], SPRING)), transformOrigin: '50% 100%', boxShadow: 'inset 0 0 0 3px rgba(243,241,236,.2), 0 12px 34px rgba(2,6,14,.55)', overflow: 'hidden' }}>
        {/* the sign's own words, kept clear of the corner the caption crosses */}
        {label ? <div style={{ position: 'absolute', right: 26, top: 22, fontSize: 23, fontWeight: 800, letterSpacing: '.14em', color: SIGNAL, whiteSpace: 'nowrap' }}>{label}</div> : (
          /* no label: a small ticket in the free corner, so the top of the sign is not empty before the caption arrives */
          <svg width={50} height={32} viewBox="0 0 50 32" style={{ position: 'absolute', right: 24, top: 20 }}>
            <path d="M5 0h40a5 5 0 0 1 5 5v5a6 6 0 0 0 0 12v5a5 5 0 0 1-5 5H5a5 5 0 0 1-5-5v-5a6 6 0 0 0 0-12V5a5 5 0 0 1 5-5z" fill={SIGNAL} />
            <path d="M33 5v22" stroke="#17263c" strokeWidth={2.5} strokeDasharray="3.5 3.5" />
          </svg>
        )}
        <div style={{ position: 'absolute', left: 0, right: 0, bottom: 8, textAlign: 'center', fontSize: 42, fontWeight: 850 as any, fontStretch: '106%', lineHeight: 1.1, whiteSpace: 'nowrap' }}>
          {lines.map((s, k) => <div key={k}>{s}</div>)}
        </div>
        {/* the caption again, in frame coordinates, cut off at the sign's edge */}
        <div style={{ position: 'absolute', left: 76 - l, top: caption.top - tp, width: 900, fontSize: 74, fontWeight: 800, fontStretch: '108%', lineHeight: 1.08, letterSpacing: '-.018em', textShadow: SHADOW, opacity: ip(t, [caption.to - 0.12, caption.to], [1, 0], Easing.linear) }}>
          {caption.words.map(([word, at], k) => (
            <span key={k} style={{ display: 'inline-block', marginRight: '.25em', opacity: ip(t, [at, at + 0.12], [0, 1], Easing.linear), translate: `0px ${ip(t, [at, at + 0.3], [20, 0])}px`, color: caption.hi.includes(k) ? SIGNAL : '#fff' }}>{word}</span>
          ))}
        </div>
      </div>
    </AbsoluteFill>
  );
};
