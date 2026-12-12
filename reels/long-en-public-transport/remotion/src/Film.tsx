/* The long-form film (16:9): 3D (three.js via @remotion/three) underneath, flat text on top. */
import React from 'react';
import { AbsoluteFill, OffthreadVideo, continueRender, delayRender, staticFile } from 'remotion';
import { loadFont } from '@remotion/fonts';
import { ThreeCanvas } from '@remotion/three';
import * as THREE from 'three';
import { Story } from './story';
import { Overlay, makeGrain } from './overlay';

export const W = 1920, H = 1080;
// cut 4: the 3D picture comes from Blender (blender/out/*.mp4 joined into public/plates/plates.mp4 by tools/join_plates.sh)
export { PLATES } from './lib';
import { PLATES } from './lib';
export const Film: React.FC<{ clean?: boolean }> = ({ clean }) => {
  const [ok, setOk] = React.useState(false);
  const [grain, setGrain] = React.useState('');
  const [handle] = React.useState(() => delayRender('font'));
  React.useEffect(() => {
    loadFont({ family: 'Archivo', url: staticFile('fonts/archivo.woff2'), weight: '100 900', stretch: '62% 125%' })
      .then(() => Promise.all([600, 700, 800, 900].map((w) => document.fonts.load(`${w} 40px Archivo`, 'Fine 750 kr. 1,000 ✓ −'))))
      .then(() => { setGrain(makeGrain()); setOk(true); continueRender(handle); });
  }, [handle]);
  if (!ok) return <AbsoluteFill style={{ background: '#06090c' }} />;
  return (
    <AbsoluteFill style={{ background: '#06090c' }}>
      {PLATES ? <OffthreadVideo src={staticFile('plates/plates.mp4')} muted style={{ width: W, height: H }} /> : <ThreeCanvas width={W} height={H} shadows={{ type: THREE.PCFShadowMap }} camera={{ fov: 30, position: [0, 2, 6] }} gl={{ antialias: true }}
        onCreated={({ gl }) => { gl.toneMapping = THREE.ACESFilmicToneMapping; gl.toneMappingExposure = 1.0; }}>
        <Story />
      </ThreeCanvas>}
      <Overlay grain={grain} clean={clean} />
    </AbsoluteFill>
  );
};
