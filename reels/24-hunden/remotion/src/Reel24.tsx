/* Reel 24 "Hunden på skødet": the whole picture in one Remotion composition.
   3D (three.js via @remotion/three) underneath, flat text on top. No Blender plates, no tracking file, no GPU:
   it renders in the cloud container at about 2 s per frame. Sound is built separately (tools/make_sound.py). */
import React from 'react';
import { AbsoluteFill, continueRender, delayRender, staticFile } from 'remotion';
import { loadFont } from '@remotion/fonts';
import { ThreeCanvas } from '@remotion/three';
import * as THREE from 'three';
import { makeTextures, type Tex } from './tex';
import { Story, debugCam } from './story';
import { Overlay, makeGrain } from './overlay';

export const Reel24: React.FC<{ clean?: boolean; cam?: number[] }> = ({ clean, cam }) => {
  debugCam.c = cam && cam.length >= 7 ? { p: [cam[0], cam[1], cam[2]], l: [cam[3], cam[4], cam[5]], fov: cam[6], roll: 0 } : null;
  const [tex, setTex] = React.useState<Tex | null>(null);
  const [grain, setGrain] = React.useState('');
  const [handle] = React.useState(() => delayRender('font and textures'));
  React.useEffect(() => {
    /* the canvas textures need the font, so wait for every weight we draw with */
    loadFont({ family: 'Archivo', url: staticFile('fonts/archivo.woff2'), weight: '100 900', stretch: '62% 125%' })
      .then(() => Promise.all([600, 700, 800, 900].map((w) => document.fonts.load(`${w} 40px Archivo`, 'KONTROLAFGIFT 1.000 kr. æøå ✓ ?'))))
      .then(() => { setTex(makeTextures()); setGrain(makeGrain()); continueRender(handle); });
  }, [handle]);
  if (!tex) return <AbsoluteFill style={{ background: '#06090c' }} />;
  return (
    <AbsoluteFill style={{ background: '#06090c' }}>
      <ThreeCanvas width={1080} height={1920} shadows={{ type: THREE.PCFShadowMap }} camera={{ fov: 30, position: [0, 2, 6] }} gl={{ antialias: true }}
        onCreated={({ gl }) => { gl.toneMapping = THREE.ACESFilmicToneMapping; gl.toneMappingExposure = 1.18; }}>
        <Story tex={tex} />
      </ThreeCanvas>
      <Overlay grain={grain} clean={clean} />
    </AbsoluteFill>
  );
};
