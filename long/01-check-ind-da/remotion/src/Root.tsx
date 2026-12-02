import React from 'react';
import { Composition } from 'remotion';
import { Long01 } from './Long01';
import { DURATION, FPS } from './lib';
import { TexDump, loadTex, texAt, allKeys } from './TexDump';

const D = Math.round(DURATION * FPS);
export const RemotionRoot: React.FC = () => (
  <>
    <Composition id="Long01" component={Long01} durationInFrames={D} fps={FPS} width={1920} height={1080} defaultProps={{ clean: false }} />
    {/* the picture without text: for thumbnails and for checking the 3D on its own */}
    <Composition id="Long01-clean" component={Long01} durationInFrames={D} fps={FPS} width={1920} height={1080} defaultProps={{ clean: true }} />
    {/* one texture as a PNG at its own size (k = 'phone.idleBus'); k = '__list' gives a 1x1 still and logs every key */}
    <Composition id="TexDump" component={TexDump} durationInFrames={1} fps={FPS} width={64} height={64} defaultProps={{ k: 'slip' }}
      calculateMetadata={async ({ props }) => { const tx = await loadTex(); if (props.k === '__list') { console.log('KEYS ' + JSON.stringify(allKeys(tx).map((k) => [k, texAt(tx, k).image.width, texAt(tx, k).image.height]))); return { width: 2, height: 2 }; } const im = texAt(tx, props.k).image; return { width: im.width, height: im.height }; }} />
  </>
);
