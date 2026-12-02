/* Long-form video 1, "Check ind i appen, før du stiger på": 1920 x 1080, the same pipeline as the Reels
   (three.js inside Remotion, text as canvas textures, flat text on top). See ../README.md. */
import React from 'react';
import { AbsoluteFill, continueRender, delayRender, staticFile } from 'remotion';
import { loadFont } from '@remotion/fonts';
import { ThreeCanvas } from '@remotion/three';
import * as THREE from 'three';
import { makeTextures, type Tex } from './tex';
import { Story } from './story';
import { Overlay, makeGrain } from './overlay';

export const W = 1920, H = 1080;
export const Long01: React.FC<{ clean?: boolean }> = ({ clean }) => {
  const [tex, setTex] = React.useState<Tex | null>(null);
  const [grain, setGrain] = React.useState('');
  const [handle] = React.useState(() => delayRender('font and textures'));
  React.useEffect(() => {
    loadFont({ family: 'Archivo', url: staticFile('fonts/archivo.woff2'), weight: '100 900', stretch: '62% 125%' })
      .then(() => Promise.all([600, 700, 800, 900].map((w) => document.fonts.load(`${w} 40px Archivo`, 'KONTROLAFGIFT 1.000 kr. æøå ✓ ?'))))
      .then(() => { setTex(makeTextures()); setGrain(makeGrain()); continueRender(handle); });
  }, [handle]);
  if (!tex) return <AbsoluteFill style={{ background: '#06090c' }} />;
  return (
    <AbsoluteFill style={{ background: '#06090c' }}>
      <ThreeCanvas width={W} height={H} shadows={{ type: THREE.PCFShadowMap }} camera={{ fov: 30, position: [0, 2, 6] }} gl={{ antialias: true }}
        onCreated={({ gl }) => { gl.toneMapping = THREE.ACESFilmicToneMapping; gl.toneMappingExposure = 1.18; }}>
        <Story tex={tex} />
      </ThreeCanvas>
      <Overlay grain={grain} clean={clean} />
    </AbsoluteFill>
  );
};
