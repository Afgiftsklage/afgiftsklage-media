import React from 'react';
import { Composition } from 'remotion';
import { Reel3 } from './Reel3';
import { DURATION, FPS } from './timeline';

const D = Math.round(DURATION * FPS);
export const RemotionRoot: React.FC = () => (
  <>
    <Composition id="Reel3" component={Reel3} durationInFrames={D} fps={FPS} width={1080} height={1920} defaultProps={{ voice: true }} />
    <Composition id="Reel3-uden-stemme" component={Reel3} durationInFrames={D} fps={FPS} width={1080} height={1920} defaultProps={{ voice: false }} />
    {/* stems for pipeline3d/check-mix.py */}
    <Composition id="Reel3-stem-voice" component={Reel3} durationInFrames={D} fps={FPS} width={1080} height={1920} defaultProps={{ voice: true, stem: 'voice' as const }} />
    <Composition id="Reel3-stem-bg" component={Reel3} durationInFrames={D} fps={FPS} width={1080} height={1920} defaultProps={{ voice: true, stem: 'bg' as const }} />
  </>
);
