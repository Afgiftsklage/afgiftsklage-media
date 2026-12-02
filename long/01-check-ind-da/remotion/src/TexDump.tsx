/* One texture from tex.ts as a still, at its own size: the Blender build uses these PNGs for screens, slips, signs and cards. */
import React from 'react';
import { AbsoluteFill, continueRender, delayRender, staticFile } from 'remotion';
import { loadFont } from '@remotion/fonts';
import { makeTextures } from './tex';

let cache: ReturnType<typeof makeTextures> | null = null;
export const loadTex = async () => {
  if (cache) return cache;
  await loadFont({ family: 'Archivo', url: staticFile('fonts/archivo.woff2'), weight: '100 900', stretch: '62% 125%' });
  await Promise.all([600, 700, 800, 900].map((w) => document.fonts.load(`${w} 40px Archivo`, 'KONTROLAFGIFT 1.000 kr. æøå ✓ ?')));
  cache = makeTextures(); return cache;
};
export const texAt = (tx: any, key: string) => key.split('.').reduce((o, k) => (o == null ? o : Array.isArray(o) ? o[Number(k)] : o[k]), tx) as any;
/* all texture keys (for the export script) */
export const allKeys = (tx: any, pre = ''): string[] => Object.entries(tx).flatMap(([k, v]: any) => (v && v.isTexture ? [pre + k] : v && typeof v === 'object' ? allKeys(v, pre + k + '.') : []));
export const TexDump: React.FC<{ k: string }> = ({ k }) => {
  const ref = React.useRef<HTMLCanvasElement>(null);
  const [h] = React.useState(() => delayRender('tex'));
  React.useEffect(() => { loadTex().then((tx) => { const img = texAt(tx, k).image as HTMLCanvasElement; const c = ref.current!; c.width = img.width; c.height = img.height; c.getContext('2d')!.drawImage(img, 0, 0); continueRender(h); }); }, [k, h]);
  return <AbsoluteFill><canvas ref={ref} style={{ width: '100%', height: '100%' }} /></AbsoluteFill>;
};
