/* Reel 25 pro look: the Blender Cycles plate (public/plate.mp4, rendered on the PC from ../blender/shots.py and joined
   by ../blender/make_plate.py, which also stacks the split screen) with the flat overlay on top: captions, bubbles,
   chips, rewind, "historie 25", end card, grade. Sound: tools/finish.sh. */
import React from 'react';
import { AbsoluteFill, OffthreadVideo, continueRender, delayRender, staticFile } from 'remotion';
import { loadFont } from '@remotion/fonts';
import { Overlay, makeGrain } from './overlay';

export const Reel25Plate: React.FC<{ clean?: boolean; plate?: string }> = ({ clean, plate = 'plate.mp4' }) => {
  const [grain, setGrain] = React.useState('');
  const [handle] = React.useState(() => delayRender('font'));
  React.useEffect(() => {
    loadFont({ family: 'Archivo', url: staticFile('fonts/archivo.woff2'), weight: '100 900', stretch: '62% 125%' })
      .then(() => Promise.all([600, 700, 800, 900].map((w) => document.fonts.load(`${w} 40px Archivo`, 'KONTROLAFGIFT 850 kr. æøå'))))
      .then(() => { setGrain(makeGrain()); continueRender(handle); });
  }, [handle]);
  return (
    <AbsoluteFill style={{ background: '#06090c' }}>
      <OffthreadVideo src={staticFile(plate)} muted />
      {grain ? <Overlay grain={grain} clean={clean} /> : null}
    </AbsoluteFill>
  );
};
