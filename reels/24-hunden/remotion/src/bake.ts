/* bake.ts: draws the textures the Blender build needs (../blender/tex/*.png) from the same code as cut 1 (tex.ts),
   so the slip, letter, photo drawing, stamp, scanner screen and line sign in Blender match cut 1 exactly.
   Run with: node bake.mjs */
import { makeTextures, photoLabel } from './tex';
(window as any).bake = async () => {
  await (document as any).fonts.load('800 40px Archivo'); await (document as any).fonts.load('900 40px Archivo'); await (document as any).fonts.load('600 40px Archivo');
  const T = makeTextures() as any;
  /* the desk photo (22 Dec review): not the old pawn drawing but the Reel's own frozen frame (camera "4 the photo"),
     cropped to 700x560 by ../blender/photo_frame.py, with the same "Tegnet af os" label: it is our animation */
  const src = (window as any).PHOTO_SRC;
  if (src) {
    const im = new Image(); im.src = src; await im.decode();
    const cv = T.photo.image as HTMLCanvasElement, c = cv.getContext('2d')!;
    c.drawImage(im, 0, 0, cv.width, cv.height); photoLabel(c);
  }
  const files: Record<string, string> = {};
  for (const [k, f] of [['slip', 'slip'], ['letter', 'letter'], ['photo', 'photo'], ['staar', 'stamp'], ['scanner', 'scanner'], ['sign', 'sign400s']] as const)
    files[f] = (T[k].image as HTMLCanvasElement).toDataURL('image/png');
  return files;
};
