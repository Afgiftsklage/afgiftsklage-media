import React from 'react';
import { Composition } from 'remotion';
import { BusDemo, BUS_VIEWS } from './Demo';

export const RemotionRoot: React.FC = () => (
  <>
    <Composition id="Bus" component={BusDemo} durationInFrames={BUS_VIEWS.length * 30} fps={30} width={1080} height={1920} />
    <Composition id="BusWide" component={BusDemo} durationInFrames={BUS_VIEWS.length * 30} fps={30} width={1600} height={1000} />
  </>
);
