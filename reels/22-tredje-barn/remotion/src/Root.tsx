import React from 'react';
import { Composition } from 'remotion';
import { Reel22 } from './Reel22';
import { Reel22Plate } from './Reel22Plate';
import { DURATION, FPS } from './lib';

const D = Math.round(DURATION * FPS);
export const RemotionRoot: React.FC = () => (
  <>
    <Composition id="Reel22" component={Reel22} durationInFrames={D} fps={FPS} width={1080} height={1920} defaultProps={{ clean: false }} />
    {/* the picture without text: for covers and for checking the 3D on its own */}
    <Composition id="Reel22-clean" component={Reel22} durationInFrames={D} fps={FPS} width={1080} height={1920} defaultProps={{ clean: true }} />
    {/* pro look: the Blender plate from the PC + the same overlay (tags are 3D in the plate) */}
    <Composition id="Reel22Plate" component={Reel22Plate} durationInFrames={D} fps={FPS} width={1080} height={1920} defaultProps={{ clean: false, plate: 'plate.mp4' }} />
    <Composition id="Reel22Plate-clean" component={Reel22Plate} durationInFrames={D} fps={FPS} width={1080} height={1920} defaultProps={{ clean: true, plate: 'plate.mp4' }} />
  </>
);
