import React from 'react';
import { Composition } from 'remotion';
import { SendCap, type SendCapProps } from './SendCap';
import { SignPatch, type SignPatchProps } from './SignPatch';

// One composition: the caption for the spoken "send den til ..." line, on a transparent background.
// frames.mjs renders it as PNG frames; recut.py lays them over the end card of the finished Reel.
export const Root: React.FC = () => (
  <>
  <Composition
    id="SendCap"
    component={SendCap}
    width={1080}
    height={1920}
    fps={30}
    durationInFrames={120}
    defaultProps={{ words: [['Send', 0], ['den', 0.3]], hi: [], dur: 3, top: 900 } as SendCapProps}
    calculateMetadata={({ props }) => ({ durationInFrames: Math.ceil(props.dur * 30) })}
  />
  <Composition
    id="SignPatch"
    component={SignPatch}
    width={1080}
    height={1920}
    fps={30}
    durationInFrames={60}
    defaultProps={{ f0: 0, rects: [[270, 801, 465, 623]], label: 'SELVBETJENING', lines: ['Køb billet før', 'påstigning'], caption: { words: [['din', 0]], hi: [], top: 290, to: 9 } } as SignPatchProps}
    calculateMetadata={({ props }) => ({ durationInFrames: props.rects.length })}
  />
  </>
);
