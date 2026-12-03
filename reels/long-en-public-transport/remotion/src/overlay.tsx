/* Everything flat on top of the 3D picture. 16:9: captions sit bottom-centre, chapter badge top-left. */
import React from 'react';
import { AbsoluteFill, useCurrentFrame } from 'remotion';
import { FPS, rnd, shotAt } from './lib';
import { defAt } from './story';
import { Captions, Chapter, Refs } from './ui';

const abs: React.CSSProperties = { position: 'absolute' };
const Grade: React.FC<{ t: number; grain: string }> = ({ t, grain }) => {
  const f = Math.round(t * FPS); const dark = defAt(t).look === 'dark';
  return (
    <>
      <div style={{ ...abs, inset: 0, background: 'linear-gradient(to top, rgba(5,9,13,.5) 0%, rgba(5,9,13,.2) 14%, rgba(5,9,13,0) 28%), linear-gradient(to bottom, rgba(5,9,13,.42) 0%, rgba(5,9,13,0) 20%)' }} />
      <div style={{ ...abs, inset: 0, background: `radial-gradient(110% 100% at 50% 50%, rgba(0,0,0,0) 58%, rgba(0,0,0,${dark ? 0.5 : 0.26}) 100%)` }} />
      <div style={{ ...abs, inset: -64, backgroundImage: `url(${grain})`, backgroundSize: '256px 256px', backgroundPosition: `${Math.floor(rnd(f) * 256)}px ${Math.floor(rnd(f + 99) * 256)}px`, opacity: 0.05, mixBlendMode: 'overlay' }} />
    </>
  );
};
export const makeGrain = () => {
  const cv = document.createElement('canvas'); cv.width = cv.height = 256; const c = cv.getContext('2d')!;
  const im = c.createImageData(256, 256);
  for (let i = 0; i < 256 * 256; i++) { const v = Math.floor(rnd(i * 1.37 + 5) * 255); im.data[i * 4] = im.data[i * 4 + 1] = im.data[i * 4 + 2] = v; im.data[i * 4 + 3] = 255; }
  c.putImageData(im, 0, 0); return cv.toDataURL('image/png');
};
export const Overlay: React.FC<{ grain: string; clean?: boolean }> = ({ grain, clean }) => {
  const t = useCurrentFrame() / FPS;
  return (() => { const Flat = defAt(t).flat; return <AbsoluteFill style={{ fontFamily: 'Archivo', color: '#fff' }}><Grade t={t} grain={grain} />{clean ? null : <>{Flat ? <Flat t={t} /> : null}<Chapter t={t} /><Refs t={t} /><Captions t={t} /></>}</AbsoluteFill>; })();
};
