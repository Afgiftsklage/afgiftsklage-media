/* bake.ts: draws the textures the Blender build needs (../blender/tex/*.png) from the same code as cut 1 (tex.ts),
   so the slip, letter, photo drawing, stamp, scanner screen and line sign in Blender match cut 1 exactly.
   Run with: node bake.mjs */
import { makeTextures } from './tex';
(window as any).bake = async () => {
  await (document as any).fonts.load('800 40px Archivo'); await (document as any).fonts.load('900 40px Archivo'); await (document as any).fonts.load('600 40px Archivo');
  const T = makeTextures() as any;
  const files: Record<string, string> = {};
  for (const [k, f] of [['slip', 'slip'], ['letter', 'letter'], ['photo', 'photo'], ['staar', 'stamp'], ['scanner', 'scanner'], ['sign', 'sign400s']] as const)
    files[f] = (T[k].image as HTMLCanvasElement).toDataURL('image/png');
  return files;
};
