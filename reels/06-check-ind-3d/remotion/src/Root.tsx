import React from 'react';
import { Composition } from 'remotion';
import { Reel6 } from './Reel6';
import { DURATION, FPS } from './timeline';

const D = Math.round(DURATION * FPS);
export const RemotionRoot: React.FC = () => (
  <>
    <Composition id="Reel6" component={Reel6} durationInFrames={D} fps={FPS} width={1080} height={1920} defaultProps={{ voice: true }} />
    <Composition id="Reel6-uden-stemme" component={Reel6} durationInFrames={D} fps={FPS} width={1080} height={1920} defaultProps={{ voice: false }} />
    {/* stems for pipeline3d/check-mix.py */}
    <Composition id="Reel6-stem-voice" component={Reel6} durationInFrames={D} fps={FPS} width={1080} height={1920} defaultProps={{ voice: true, stem: 'voice' as const }} />
    <Composition id="Reel6-stem-bg" component={Reel6} durationInFrames={D} fps={FPS} width={1080} height={1920} defaultProps={{ voice: true, stem: 'bg' as const }} />
  </>
);
