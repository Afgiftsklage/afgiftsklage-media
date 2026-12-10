import React from 'react';
import { Composition } from 'remotion';
import { Reel24 } from './Reel24';
import { DURATION, FPS } from './lib';

const D = Math.round(DURATION * FPS);
export const RemotionRoot: React.FC = () => (
  <>
    <Composition id="Reel24" component={Reel24} durationInFrames={D} fps={FPS} width={1080} height={1920} defaultProps={{ clean: false }} />
    {/* the picture without text: for covers and for checking the 3D on its own */}
    <Composition id="Reel24-clean" component={Reel24} durationInFrames={D} fps={FPS} width={1080} height={1920} defaultProps={{ clean: true }} />
  </>
);
