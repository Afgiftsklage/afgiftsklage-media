import React from 'react';
import { Composition } from 'remotion';
import { Reel24 } from './Reel24';
import { Reel24Plate } from './Reel24Plate';
import { DURATION, FPS } from './lib';

const D = Math.round(DURATION * FPS);
export const RemotionRoot: React.FC = () => (
  <>
    <Composition id="Reel24" component={Reel24} durationInFrames={D} fps={FPS} width={1080} height={1920} defaultProps={{ clean: false }} />
    {/* the picture without text: for covers and for checking the 3D on its own */}
    <Composition id="Reel24-clean" component={Reel24} durationInFrames={D} fps={FPS} width={1080} height={1920} defaultProps={{ clean: true }} />
    {/* the pro look: the Blender plate (public/plate.mp4, from the PC) + the same overlay, pinned with blender/points.json */}
    <Composition id="Reel24Plate" component={Reel24Plate} durationInFrames={D} fps={FPS} width={1080} height={1920} defaultProps={{ clean: false }} />
  </>
);
