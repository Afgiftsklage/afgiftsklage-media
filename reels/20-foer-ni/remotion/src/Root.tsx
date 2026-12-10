import React from 'react';
import { Composition } from 'remotion';
import { Reel20 } from './Reel20';
import { Reel20Plate } from './Reel20Plate';
import { DURATION, FPS } from './lib';

const D = Math.round(DURATION * FPS);
export const RemotionRoot: React.FC = () => (
  <>
    <Composition id="Reel20" component={Reel20} durationInFrames={D} fps={FPS} width={1080} height={1920} defaultProps={{ clean: false }} />
    {/* the picture without text: for covers and for checking the 3D on its own */}
    <Composition id="Reel20-clean" component={Reel20} durationInFrames={D} fps={FPS} width={1080} height={1920} defaultProps={{ clean: true }} />
    {/* pro look: the Blender plate from the PC + the overlay (no clock: the dial is in the plate) */}
    <Composition id="Reel20Plate" component={Reel20Plate} durationInFrames={D} fps={FPS} width={1080} height={1920} defaultProps={{ clean: false, plate: 'plate.mp4' }} />
  </>
);
