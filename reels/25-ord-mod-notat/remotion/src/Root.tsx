import React from 'react';
import { Composition } from 'remotion';
import { Reel25Plate } from './Reel25Plate';
import { DURATION, FPS } from './lib';

const D = Math.round(DURATION * FPS);
export const RemotionRoot: React.FC = () => (
  <>
    <Composition id="Reel25Plate" component={Reel25Plate} durationInFrames={D} fps={FPS} width={1080} height={1920} defaultProps={{ clean: false }} />
    {/* the picture without text: for covers */}
    <Composition id="Reel25-clean" component={Reel25Plate} durationInFrames={D} fps={FPS} width={1080} height={1920} defaultProps={{ clean: true }} />
  </>
);
