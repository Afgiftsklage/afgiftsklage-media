import React from 'react';
import { Composition } from 'remotion';
import { Reel21 } from './Reel21';
import { Reel21Plate } from './Reel21Plate';
import { DURATION, FPS } from './lib';

const D = Math.round(DURATION * FPS);
export const RemotionRoot: React.FC = () => (
  <>
    <Composition id="Reel21" component={Reel21} durationInFrames={D} fps={FPS} width={1080} height={1920} defaultProps={{ clean: false }} />
    {/* the picture without text: for covers and for checking the 3D on its own */}
    <Composition id="Reel21-clean" component={Reel21} durationInFrames={D} fps={FPS} width={1080} height={1920} defaultProps={{ clean: true }} />
    {/* the pro-look version: the Blender plate (public/plate.mp4) under the same overlay */}
    <Composition id="Reel21Plate" component={Reel21Plate} durationInFrames={D} fps={FPS} width={1080} height={1920} defaultProps={{ clean: false }} />
  </>
);
