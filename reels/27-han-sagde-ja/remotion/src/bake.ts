/* bake.ts: draws the textures the Blender build needs (../blender/tex/*.png) from the same code as the cloud cut
   (tex.ts), so the slip, ticket screen, departures board, letter, stamp and scanner match. Run: node bake.mjs */
import { makeTextures } from './tex';
(window as any).bake = async () => {
  for (const w of ['600', '700', '800', '900']) await (document as any).fonts.load(`${w} 40px Archivo`);
  const T: any = makeTextures();
  const files: Record<string, string> = {};
  const map: [string, string][] = [['slip', 'slip'], ['ticket', 'phone.000'], ['ticketHot', 'phone.001'], ['boardA', 'board.A'], ['boardB', 'board.B'],
    ['letter', 'letter'], ['staar', 'stamp'], ['scanIdle', 'scan.idle'], ['scanBad', 'scan.bad']];
  for (const [k, f] of map) files[f] = (T[k].image as HTMLCanvasElement).toDataURL('image/png');
  return { files };
};
