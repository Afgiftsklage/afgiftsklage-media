/* Reel 20 pro look: the Blender Cycles plate (public/plate.mp4, rendered on the PC) with the flat overlay on top:
   captions, chips, rewind, tag, "historie 20", end card, grade. The clock is IN the plate now (the 3D dial that rises
   off the card's small print), so the overlay draws no clock and no stop strip (overlay `plate` mode).
   Sound is added afterwards (tools/finish.sh). */
import React from 'react';
import { AbsoluteFill, OffthreadVideo, continueRender, delayRender, staticFile } from 'remotion';
import { loadFont } from '@remotion/fonts';
import { Overlay, makeGrain } from './overlay';

export const Reel20Plate: React.FC<{ clean?: boolean; plate?: string }> = ({ clean, plate = 'plate.mp4' }) => {
  const [grain, setGrain] = React.useState('');
  const [handle] = React.useState(() => delayRender('font'));
  React.useEffect(() => {
    loadFont({ family: 'Archivo', url: staticFile('fonts/archivo.woff2'), weight: '100 900', stretch: '62% 125%' })
      .then(() => Promise.all([600, 700, 800, 900].map((w) => document.fonts.load(`${w} 40px Archivo`, 'KONTROLAFGIFT 1.000 kr. æøå ✓ ?'))))
      .then(() => { setGrain(makeGrain()); continueRender(handle); });
  }, [handle]);
  return (
    <AbsoluteFill style={{ background: '#06090c' }}>
      <OffthreadVideo src={staticFile(plate)} muted />
      {grain ? <Overlay grain={grain} clean={clean} plate /> : null}
    </AbsoluteFill>
  );
};
