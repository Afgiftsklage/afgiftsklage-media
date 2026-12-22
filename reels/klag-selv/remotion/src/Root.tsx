/* Reel "Klag selv": the Blender Cycles plate (public/plate.mp4, rendered on the PC from ../blender/shots.py and joined
   by ../blender/make_plate.py) with the flat overlay on top. Sound: pipeline3d/cutroom/jobs/klag-selv.json.
   KlagSelvTest runs the same overlay over public/plate-test.mp4 (the shot stills held), for layout checks only. */
import React from 'react';
import { AbsoluteFill, Composition, OffthreadVideo, continueRender, delayRender, staticFile } from 'remotion';
import { loadFont } from '@remotion/fonts';
import { Overlay, makeGrain } from './overlay';
import { DURATION, FPS } from './lib';

const Plate: React.FC<{ clean?: boolean; plate?: string }> = ({ clean, plate = 'plate.mp4' }) => {
  const [grain, setGrain] = React.useState('');
  const [handle] = React.useState(() => delayRender('font'));
  React.useEffect(() => {
    loadFont({ family: 'Archivo', url: staticFile('fonts/archivo.woff2'), weight: '100 900', stretch: '62% 125%' })
      .then(() => Promise.all([600, 700, 750, 800, 900].map((w) => document.fonts.load(`${w} 40px Archivo`, 'KONTROLAFGIFT 1.000 kr. æøå'))))
      .then(() => { setGrain(makeGrain()); continueRender(handle); });
  }, [handle]);
  return (
    <AbsoluteFill style={{ background: '#06090c' }}>
      <OffthreadVideo src={staticFile(plate)} muted />
      {grain ? <Overlay grain={grain} clean={clean} /> : null}
    </AbsoluteFill>
  );
};

const D = Math.round(DURATION * FPS);
export const RemotionRoot: React.FC = () => (
  <>
    <Composition id="KlagSelvPlate" component={Plate} durationInFrames={D} fps={FPS} width={1080} height={1920} defaultProps={{ clean: false, plate: 'plate.mp4' }} />
    <Composition id="KlagSelvPlate-clean" component={Plate} durationInFrames={D} fps={FPS} width={1080} height={1920} defaultProps={{ clean: true, plate: 'plate.mp4' }} />
    <Composition id="KlagSelvTest" component={Plate} durationInFrames={D} fps={FPS} width={1080} height={1920} defaultProps={{ clean: false, plate: 'plate-test.mp4' }} />
  </>
);
