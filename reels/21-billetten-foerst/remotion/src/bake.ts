/* bake.ts: draws every texture the Blender build needs (../blender/tex/*.png) from the same code as the cloud cut
   (tex.ts), so the cards, slip, app screens, letters, reminders and stamp in Blender match the approved cut word for
   word. Run with: node bake.mjs */
import { makeTextures } from './tex';

const toPng = (cv: HTMLCanvasElement) => cv.toDataURL('image/png');
const canvas = (w: number, h: number) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; };

(window as any).bake = async () => {
  for (const w of [600, 700, 800, 900]) await (document as any).fonts.load(`${w} 40px Archivo`);
  const T: any = makeTextures();
  const files: Record<string, string> = {};
  const map: [string, string][] = [['blueCard', 'card.blue'], ['youthCard', 'card.youth'], ['slip', 'slip'], ['appBuy', 'phone.buy'],
    ['appOk', 'phone.ok'], ['complaint', 'complaint'], ['reply1', 'reply1'], ['reply2', 'reply2'], ['rem1', 'rem1'], ['rem2', 'rem2'],
    ['fastholdt', 'stamp'], ['screenIdle', 'machine.idle'], ['screenBusy', 'machine.busy'], ['sign', 'machine.sign']];
  for (const [k, f] of map) files[f] = toPng(T[k].image);
  // the station name on the platform (plain text on a dark plate, no operator look)
  const s = canvas(1400, 220); const c = s.getContext('2d')!;
  c.fillStyle = '#1d2a31'; c.beginPath(); c.roundRect(0, 0, 1400, 220, 26); c.fill();
  c.font = '800 124px Archivo'; c.fillStyle = '#eef3f2'; c.textBaseline = 'middle'; c.fillText('Aalborg St.', 80, 116);
  files['sign.station'] = toPng(s);
  return { files };
};
