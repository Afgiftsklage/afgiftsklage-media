import React from 'react';
import { Composition } from 'remotion';
import { Film } from './Film';
import { DURATION, FPS } from './lib';

const D = Math.round(DURATION * FPS);
export const RemotionRoot: React.FC = () => (
  <>
    <Composition id="Film" component={Film} durationInFrames={D} fps={FPS} width={1920} height={1080} defaultProps={{ clean: false }} />
    <Composition id="Film-clean" component={Film} durationInFrames={D} fps={FPS} width={1920} height={1080} defaultProps={{ clean: true }} />
  </>
);
