/* Reel 19 pro look: the Blender Cycles plate (public/plate.mp4, rendered on the PC) with the same flat overlay on top:
   captions, chips, rewind, tag, "historie 19", end card, grade. Sound is added afterwards (tools/finish.sh). */
import React from 'react';
import { AbsoluteFill, OffthreadVideo, continueRender, delayRender, staticFile, useCurrentFrame } from 'remotion';
import { S, FPS } from './lib';
import { loadFont } from '@remotion/fonts';
import { Overlay, makeGrain } from './overlay';

export const Reel19Plate: React.FC<{ clean?: boolean; plate?: string }> = ({ clean, plate = 'plate.mp4' }) => {
  const [grain, setGrain] = React.useState('');
  const [handle] = React.useState(() => delayRender('font'));
  React.useEffect(() => {
    loadFont({ family: 'Archivo', url: staticFile('fonts/archivo.woff2'), weight: '100 900', stretch: '62% 125%' })
      .then(() => Promise.all([600, 700, 800, 900].map((w) => document.fonts.load(`${w} 40px Archivo`, 'KONTROLAFGIFT 750 kr. æøå +1'))))
      .then(() => { setGrain(makeGrain()); continueRender(handle); });
  }, [handle]);
  // v6 (Mads 10 Dec: yesterday vs today was hard to tell): the two "yesterday" shots get a faded, warm memory look
  const t = useCurrentFrame() / FPS;
  const w = (a: number, b: number) => Math.min(1, Math.max(0, (t - a) / 0.12), Math.max(0, (b - t) / 0.12));
  const m = Math.max(w(S.yesterday.start, S.yesterday.end), w(S.reset.start, S.reset.end));
  const filter = m > 0 ? `sepia(${0.35 * m}) saturate(${1 - 0.3 * m}) contrast(${1 - 0.06 * m})` : undefined;
  return (
    <AbsoluteFill style={{ background: '#06090c' }}>
      <OffthreadVideo src={staticFile(plate)} muted style={{ filter }} />
      {grain ? <Overlay grain={grain} clean={clean} /> : null}
    </AbsoluteFill>
  );
};
