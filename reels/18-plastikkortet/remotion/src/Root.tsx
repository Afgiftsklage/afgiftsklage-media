import React from 'react';
import { Composition } from 'remotion';
import { Reel18 } from './Reel18';
import { DURATION, FPS } from './lib';
import { LookTest, LT } from './LookTest';

const D = Math.round(DURATION * FPS);
export const RemotionRoot: React.FC = () => (
  <>
    <Composition id="Reel18" component={Reel18} durationInFrames={D} fps={FPS} width={1080} height={1920} defaultProps={{ clean: false }} />
    {/* the picture without text: for covers and for checking the 3D on its own */}
    <Composition id="Reel18-clean" component={Reel18} durationInFrames={D} fps={FPS} width={1080} height={1920} defaultProps={{ clean: true }} />
    <Composition id="LookTest" component={LookTest} durationInFrames={Math.round(LT.dur * LT.fps)} fps={LT.fps} width={1080} height={1920} defaultProps={{ post: true }} />
    <Composition id="LookTest-raw" component={LookTest} durationInFrames={Math.round(LT.dur * LT.fps)} fps={LT.fps} width={1080} height={1920} defaultProps={{ post: false }} />
  </>
);
