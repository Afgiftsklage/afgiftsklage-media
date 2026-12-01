import React from 'react';
import { AbsoluteFill, cancelRender, continueRender, delayRender, Easing, interpolate, staticFile, useCurrentFrame } from 'remotion';
import { loadFont } from '@remotion/fonts';

export type SendCapProps = {
  words: [string, number][];   // word and the second it is spoken, counted from the start of the line
  hi: number[];                // words in yellow
  dur: number;                 // seconds to render
  top?: number;                // y of the caption block (the end card's own text sits above 700)
  size?: number;
  shade?: boolean;             // darken behind the caption (for bright end cards)
};

const SIGNAL = '#f6c419';
const SHADOW = '0 2px 0 rgba(4,9,18,.55), 0 6px 26px rgba(4,9,18,.9), 0 0 60px rgba(4,9,18,.55)';
const OUT = Easing.bezier(0.23, 1, 0.32, 1);
const ip = (t: number, i: number[], o: number[], easing: (n: number) => number = OUT) =>
  interpolate(t, i, o, { extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing });

export const SendCap: React.FC<SendCapProps> = ({ words, hi, top = 900, size = 74, shade = true }) => {
  const t = useCurrentFrame() / 30;
  const [h] = React.useState(() => delayRender('font'));
  React.useEffect(() => {
    loadFont({ family: 'Archivo', url: staticFile('fonts/archivo.woff2'), weight: '100 900', stretch: '62% 125%' })
      .then(() => Promise.all([700, 800, 900].map((w) => document.fonts.load(`${w} 40px Archivo`, 'Send den til æøå %'))))
      .then(() => continueRender(h))
      .catch((e) => cancelRender(e));
  }, [h]);
  const first = words[0][1];
  return (
    <AbsoluteFill style={{ fontFamily: 'Archivo', color: '#fff' }}>
      {shade ? (
        <div style={{ position: 'absolute', left: 0, right: 0, top: top - 260, height: 860, opacity: ip(t, [first - 0.1, first + 0.3], [0, 1], Easing.linear),
          background: 'linear-gradient(to bottom, rgba(6,12,24,0) 0%, rgba(6,12,24,.62) 30%, rgba(6,12,24,.62) 62%, rgba(6,12,24,0) 100%)' }} />
      ) : null}
      {/* a short yellow rule that draws in first: the same accent as under afgiftsklage.dk, so the block reads as one design */}
      <div style={{ position: 'absolute', left: 76, top: top - 34, height: 8, borderRadius: 4, background: SIGNAL, width: ip(t, [first - 0.05, first + 0.45], [0, 120]) }} />
      <div style={{ position: 'absolute', left: 76, top, width: 900, fontSize: size, fontWeight: 800, fontStretch: '108%', lineHeight: 1.08, letterSpacing: '-.018em', textShadow: SHADOW }}>
        {words.map(([w, at], i) => (
          <span key={i} style={{ display: 'inline-block', marginRight: '.25em', opacity: ip(t, [at, at + 0.12], [0, 1], Easing.linear), translate: `0px ${ip(t, [at, at + 0.3], [20, 0])}px`, color: hi.includes(i) ? SIGNAL : '#fff' }}>{w}</span>
        ))}
      </div>
    </AbsoluteFill>
  );
};
