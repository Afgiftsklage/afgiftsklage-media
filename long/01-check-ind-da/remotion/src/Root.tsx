import React from 'react';
import { Composition } from 'remotion';
import { Long01 } from './Long01';
import { DURATION, FPS } from './lib';

const D = Math.round(DURATION * FPS);
export const RemotionRoot: React.FC = () => (
  <>
    <Composition id="Long01" component={Long01} durationInFrames={D} fps={FPS} width={1920} height={1080} defaultProps={{ clean: false }} />
    {/* the picture without text: for thumbnails and for checking the 3D on its own */}
    <Composition id="Long01-clean" component={Long01} durationInFrames={D} fps={FPS} width={1920} height={1080} defaultProps={{ clean: true }} />
  </>
);
