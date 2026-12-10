/* Reel 24 pro look: the Blender Cycles plate (public/plate.mp4, rendered on the PC by blender/shots.py and joined by
   blender/make_plate.py) with the flat overlay on top: captions, chips, the photo print with its two rings, the slip's
   500 kr. badge, the route labels pinned to the 3D route, the rewind, the tags, "Afgiftsklage · historie 24", the end
   card and the grade. Sound is added afterwards (tools/finish.sh with sound/mix.flac). */
import React from 'react';
import { AbsoluteFill, OffthreadVideo, continueRender, delayRender, staticFile } from 'remotion';
import { loadFont } from '@remotion/fonts';
import { Overlay, makeGrain } from './overlay';

/* bare: no plate and a see-through background, for checking the overlay over test stills */
export const Reel24Plate: React.FC<{ clean?: boolean; plate?: string; bare?: boolean }> = ({ clean, plate = 'plate.mp4', bare }) => {
  const [grain, setGrain] = React.useState('');
  const [handle] = React.useState(() => delayRender('font'));
  React.useEffect(() => {
    loadFont({ family: 'Archivo', url: staticFile('fonts/archivo.woff2'), weight: '100 900', stretch: '62% 125%' })
      .then(() => Promise.all([600, 700, 800, 900].map((w) => document.fonts.load(`${w} 40px Archivo`, 'KONTROLAFGIFT 500 kr. æøå ✓ ·'))))
      .then(() => { setGrain(makeGrain()); continueRender(handle); });
  }, [handle]);
  return (
    <AbsoluteFill style={{ background: bare ? 'transparent' : '#06090c' }}>
      {bare ? null : <OffthreadVideo src={staticFile(plate)} muted />}
      {grain ? <Overlay grain={grain} clean={clean} plate /> : null}
    </AbsoluteFill>
  );
};
