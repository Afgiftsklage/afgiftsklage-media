/* Screen positions of things in the Blender plate, per frame, so the flat overlay sits on the 3D picture.
   Written by `shots.py -- points` (blender/points.json): {frames: {"<frame>": {name: [x, y, depth]}}} in 1080x1920 pixels.
   Only the shots that carry pinned overlay (photo, freeze, slip, rule, route, lost) are in it. */
import P from '../../blender/points.json';
const F = (P as unknown as { frames: Record<string, Record<string, number[]>> }).frames;
/* [x, y] of a named point at frame f, or null when it isn't in this frame or is behind the camera */
export const pin = (name: string, f: number): [number, number] | null => {
  const r = F[String(f)]?.[name];
  if (!r || r[2] <= 0) return null;
  return [r[0], r[1]];
};
