/* Reel 25 "Ord mod notat": the whole picture in one Remotion composition.
   3D (three.js via @remotion/three) underneath, flat text on top. No Blender plates, no tracking file, no GPU:
   it renders in the cloud container. Sound is built separately (tools/make_sound.py).
   One shot ('split') draws the scene twice, one above the other: her account on top, the conductor's note below. */
import React from 'react';
import { AbsoluteFill, continueRender, delayRender, staticFile, useCurrentFrame } from 'remotion';
import { loadFont } from '@remotion/fonts';
import { ThreeCanvas } from '@remotion/three';
import * as THREE from 'three';
import { makeTextures, type Tex } from './tex';
import { Story, type Variant } from './story';
import { Overlay, makeGrain } from './overlay';
import { FPS, shotAt } from './lib';

const View: React.FC<{ tex: Tex; h: number; variant: Variant }> = ({ tex, h, variant }) => (
  <ThreeCanvas width={1080} height={h} shadows={{ type: THREE.PCFShadowMap }} camera={{ fov: 30, position: [0, 2, 6] }} gl={{ antialias: true }}
    onCreated={({ gl }) => { gl.toneMapping = THREE.ACESFilmicToneMapping; gl.toneMappingExposure = 1.12; }}>
    <Story tex={tex} variant={variant} />
  </ThreeCanvas>
);

export const Reel25: React.FC<{ clean?: boolean }> = ({ clean }) => {
  const [tex, setTex] = React.useState<Tex | null>(null);
  const [grain, setGrain] = React.useState('');
  const [handle] = React.useState(() => delayRender('font and textures'));
  const t = useCurrentFrame() / FPS;
  React.useEffect(() => {
    /* the canvas textures need the font, so wait for every weight we draw with */
    loadFont({ family: 'Archivo', url: staticFile('fonts/archivo.woff2'), weight: '100 900', stretch: '62% 125%' })
      .then(() => Promise.all([600, 700, 800, 900].map((w) => document.fonts.load(`${w} 40px Archivo`, 'KONTROLAFGIFT 850 kr. æøå ✓ ØÅ'))))
      .then(() => { setTex(makeTextures()); setGrain(makeGrain()); continueRender(handle); });
  }, [handle]);
  if (!tex) return <AbsoluteFill style={{ background: '#06090c' }} />;
  const split = shotAt(t).id === 'split';
  return (
    <AbsoluteFill style={{ background: '#06090c' }}>
      {split ? (
        <>
          <div style={{ position: 'absolute', left: 0, top: 0, width: 1080, height: 958 }}><View tex={tex} h={958} variant="her" /></div>
          <div style={{ position: 'absolute', left: 0, top: 962, width: 1080, height: 958 }}><View tex={tex} h={958} variant="note" /></div>
        </>
      ) : <View tex={tex} h={1920} variant="main" />}
      <Overlay grain={grain} clean={clean} />
    </AbsoluteFill>
  );
};
