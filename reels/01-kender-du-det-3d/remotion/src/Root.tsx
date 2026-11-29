import React from 'react';
import { Composition } from 'remotion';
import { Reel8 } from './Reel8';
import { DURATION, FPS } from './timeline';

export const RemotionRoot: React.FC = () => (
  <>
    <Composition id="Reel8" component={Reel8} durationInFrames={Math.round(DURATION * FPS)} fps={FPS} width={1080} height={1920} defaultProps={{ voice: true }} />
    <Composition id="Reel8-uden-stemme" component={Reel8} durationInFrames={Math.round(DURATION * FPS)} fps={FPS} width={1080} height={1920} defaultProps={{ voice: false }} />
    {/* stems for pipeline3d/check-mix.py */}
    <Composition id="Reel8-stem-voice" component={Reel8} durationInFrames={Math.round(DURATION * FPS)} fps={FPS} width={1080} height={1920} defaultProps={{ voice: true, stem: 'voice' as const }} />
    <Composition id="Reel8-stem-bg" component={Reel8} durationInFrames={Math.round(DURATION * FPS)} fps={FPS} width={1080} height={1920} defaultProps={{ voice: true, stem: 'bg' as const }} />
  </>
);
