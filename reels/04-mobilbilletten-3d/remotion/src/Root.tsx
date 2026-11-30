import React from 'react';
import { Composition } from 'remotion';
import { Reel4 } from './Reel4';
import { DURATION, FPS } from './timeline';

const D = Math.round(DURATION * FPS);
export const RemotionRoot: React.FC = () => (
  <>
    <Composition id="Reel4" component={Reel4} durationInFrames={D} fps={FPS} width={1080} height={1920} defaultProps={{ voice: true }} />
    <Composition id="Reel4-uden-stemme" component={Reel4} durationInFrames={D} fps={FPS} width={1080} height={1920} defaultProps={{ voice: false }} />
    {/* stems for pipeline3d/check-mix.py */}
    <Composition id="Reel4-stem-voice" component={Reel4} durationInFrames={D} fps={FPS} width={1080} height={1920} defaultProps={{ voice: true, stem: 'voice' as const }} />
    <Composition id="Reel4-stem-bg" component={Reel4} durationInFrames={D} fps={FPS} width={1080} height={1920} defaultProps={{ voice: true, stem: 'bg' as const }} />
  </>
);
