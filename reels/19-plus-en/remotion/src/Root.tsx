import React from 'react';
import { Composition } from 'remotion';
import { Reel19 } from './Reel19';
import { AppTest } from './AppTest';
import { Reel19Plate } from './Reel19Plate';
import { DURATION, FPS } from './lib';

const D = Math.round(DURATION * FPS);
export const RemotionRoot: React.FC = () => (
  <>
    <Composition id="Reel19" component={Reel19} durationInFrames={D} fps={FPS} width={1080} height={1920} defaultProps={{ clean: false }} />
    {/* the picture without text: for covers and for checking the 3D on its own */}
    <Composition id="Reel19-clean" component={Reel19} durationInFrames={D} fps={FPS} width={1080} height={1920} defaultProps={{ clean: true }} />
    {/* pro look: Blender plate from the PC + the same overlay */}
    <Composition id="Reel19Plate" component={Reel19Plate} durationInFrames={D} fps={FPS} width={1080} height={1920} defaultProps={{ clean: false, plate: 'plate.mp4' }} />
    <Composition id="AppTest" component={AppTest} durationInFrames={1} fps={30} width={1080} height={1560} />
  </>
);
