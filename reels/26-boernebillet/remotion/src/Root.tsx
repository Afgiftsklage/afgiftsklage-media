import React from 'react';
import { Composition } from 'remotion';
import { Reel26 } from './Reel26';
import { Reel26Plate } from './Reel26Plate';
import { DURATION, FPS } from './lib';

const D = Math.round(DURATION * FPS);
export const RemotionRoot: React.FC = () => (
  <>
    <Composition id="Reel26" component={Reel26} durationInFrames={D} fps={FPS} width={1080} height={1920} defaultProps={{ clean: false }} />
    {/* the picture without text: for covers and for checking the 3D on its own */}
    <Composition id="Reel26-clean" component={Reel26} durationInFrames={D} fps={FPS} width={1080} height={1920} defaultProps={{ clean: true }} />
    {/* pro look: Blender plate from the PC (public/plate.mp4) + the same overlay */}
    <Composition id="Reel26Plate" component={Reel26Plate} durationInFrames={D} fps={FPS} width={1080} height={1920} defaultProps={{ clean: false, plate: 'plate.mp4' }} />
    {/* TikTok: the same picture, but the text layer names neither the site nor the account */}
    <Composition id="Reel26Story" component={Reel26Plate} durationInFrames={D} fps={FPS} width={1080} height={1920} defaultProps={{ clean: false, plate: 'plate.mp4', story: true }} />
    {/* cloud check only: the test-still slideshow (public/testplate.mp4) under the overlay */}
    <Composition id="Reel26Test" component={Reel26Plate} durationInFrames={D} fps={FPS} width={1080} height={1920} defaultProps={{ clean: false, plate: 'testplate.mp4' }} />
  </>
);
