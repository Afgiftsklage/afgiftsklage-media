import React from 'react';
import { Composition } from 'remotion';
import { Reel5 } from './Reel5';
import { DURATION, FPS } from './timeline';

const D = Math.round(DURATION * FPS);
export const RemotionRoot: React.FC = () => (
  <>
    <Composition id="Reel5" component={Reel5} durationInFrames={D} fps={FPS} width={1080} height={1920} defaultProps={{ voice: true }} />
    <Composition id="Reel5-uden-stemme" component={Reel5} durationInFrames={D} fps={FPS} width={1080} height={1920} defaultProps={{ voice: false }} />
    {/* stems for pipeline3d/check-mix.py */}
    <Composition id="Reel5-stem-voice" component={Reel5} durationInFrames={D} fps={FPS} width={1080} height={1920} defaultProps={{ voice: true, stem: 'voice' as const }} />
    <Composition id="Reel5-stem-bg" component={Reel5} durationInFrames={D} fps={FPS} width={1080} height={1920} defaultProps={{ voice: true, stem: 'bg' as const }} />
  </>
);
