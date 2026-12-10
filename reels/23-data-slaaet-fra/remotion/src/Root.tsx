import React from 'react';
import { Composition } from 'remotion';
import { Reel23 } from './Reel23';
import { Reel23Plate } from './Reel23Plate';
import { DURATION, FPS } from './lib';

const D = Math.round(DURATION * FPS);
export const RemotionRoot: React.FC = () => (
  <>
    <Composition id="Reel23" component={Reel23} durationInFrames={D} fps={FPS} width={1080} height={1920} defaultProps={{ clean: false }} />
    {/* the picture without text: for covers and for checking the 3D on its own */}
    <Composition id="Reel23-clean" component={Reel23} durationInFrames={D} fps={FPS} width={1080} height={1920} defaultProps={{ clean: true }} />
    {/* pro look: Blender plate from the PC + the same overlay */}
    <Composition id="Reel23Plate" component={Reel23Plate} durationInFrames={D} fps={FPS} width={1080} height={1920} defaultProps={{ clean: false, plate: 'plate.mp4' }} />
  </>
);
