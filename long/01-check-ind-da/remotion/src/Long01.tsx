/* Long-form video 1, "Check ind i appen, før du stiger på": 1920 x 1080, the same pipeline as the Reels.
   The picture is the Blender plate (../blender/shots.py -> make_plate.py -> public/plate.mp4), Reel quality;
   the flat text, numbers, dial and stamps are drawn on top here. `three` keeps the old three.js picture for comparison.
   Layouts: one picture, three panels (bus | tog | metro: "the same rule everywhere") or two columns ("here is the difference"). */
import React from 'react';
import { AbsoluteFill, OffthreadVideo, continueRender, delayRender, staticFile, useCurrentFrame } from 'remotion';
import { loadFont } from '@remotion/fonts';
import { ThreeCanvas } from '@remotion/three';
import * as THREE from 'three';
import { makeTextures, type Tex } from './tex';
import { Story, type View } from './story';
import { Overlay, makeGrain } from './overlay';
import { FPS, shotAt } from './lib';

export const W = 1920, H = 1080;
const GAP = 6;
const Pane: React.FC<{ tex: Tex; view: View; x: number; w: number }> = ({ tex, view, x, w }) => (
  <div style={{ position: 'absolute', left: x, top: 0, width: w, height: H, overflow: 'hidden' }}>
    <ThreeCanvas width={w} height={H} shadows={{ type: THREE.PCFShadowMap }} camera={{ fov: 30, position: [0, 2, 6] }} gl={{ antialias: true }}
      onCreated={({ gl }) => { gl.toneMapping = THREE.ACESFilmicToneMapping; gl.toneMappingExposure = 1.18; }}>
      <Story tex={tex} view={view} />
    </ThreeCanvas>
  </div>
);
export const Long01: React.FC<{ clean?: boolean; three?: boolean; alpha?: boolean }> = ({ clean, three, alpha }) => {   // alpha: overlays only, on a transparent background (for checking them on Blender stills)
  const [tex, setTex] = React.useState<Tex | null>(null);
  const [grain, setGrain] = React.useState('');
  const [handle] = React.useState(() => delayRender('font and textures'));
  const t = useCurrentFrame() / FPS;
  React.useEffect(() => {
    loadFont({ family: 'Archivo', url: staticFile('fonts/archivo.woff2'), weight: '100 900', stretch: '62% 125%' })
      .then(() => Promise.all([600, 700, 800, 900].map((w) => document.fonts.load(`${w} 40px Archivo`, 'KONTROLAFGIFT 1.000 kr. æøå ✓ ?'))))
      .then(() => { setTex(makeTextures()); setGrain(makeGrain()); continueRender(handle); });
  }, [handle]);
  if (!tex) return <AbsoluteFill style={{ background: '#06090c' }} />;
  const layout = (shotAt(t) as any).layout as string;
  const w3 = (W - 2 * GAP) / 3, w2 = (W - GAP) / 2;
  return (
    <AbsoluteFill style={{ background: alpha ? 'transparent' : '#06090c' }}>
      {alpha ? null : !three ? <OffthreadVideo src={staticFile('plate.mp4')} muted style={{ position: 'absolute', left: 0, top: 0, width: W, height: H }} />
        : layout === 'tri' ? (['bus', 'train', 'metro'] as View[]).map((v, i) => <Pane key={v} tex={tex} view={v} x={i * (w3 + GAP)} w={w3} />)
        : layout === 'cmp' ? (['L', 'R'] as View[]).map((v, i) => <Pane key={v} tex={tex} view={v} x={i * (w2 + GAP)} w={w2} />)
          : <Pane key="main" tex={tex} view="main" x={0} w={W} />}
      <Overlay grain={grain} clean={clean} />
    </AbsoluteFill>
  );
};
