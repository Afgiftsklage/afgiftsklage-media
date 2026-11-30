/* Screen positions exported from Blender for every frame (blender/reel.py track): the overlays are pinned to 3D objects with these. */
import TR from './track.json';

const P = (TR as any).pts as Record<string, number[][]>;
export const N = (TR as any).frames as number;
export const LIT: number[] = (TR as any).lit_t;   // the times the 63 figures light up

/** pixel position of a tracked point at a frame */
export const pt = (name: string, frame: number): [number, number] => {
  const p = P[name][Math.max(0, Math.min(N - 1, Math.round(frame)))];
  return [p[0] * 1080, p[1] * 1920];
};
export const quad = (names: string[], frame: number) => names.map((n) => pt(n, frame));

function solve(A: number[][], b: number[]): number[] {
  const n = b.length; const M = A.map((r, i) => [...r, b[i]]);
  for (let c = 0; c < n; c++) {
    let p = c; for (let r = c + 1; r < n; r++) if (Math.abs(M[r][c]) > Math.abs(M[p][c])) p = r;
    [M[c], M[p]] = [M[p], M[c]];
    const d = M[c][c] || 1e-12;
    for (let k = c; k <= n; k++) M[c][k] /= d;
    for (let r = 0; r < n; r++) if (r !== c) { const f = M[r][c]; if (f) for (let k = c; k <= n; k++) M[r][k] -= f * M[c][k]; }
  }
  return M.map((r) => r[n]);
}
/** CSS matrix3d that maps a w x h box (origin top left) onto four screen points: top-left, top-right, bottom-right, bottom-left */
export function quadTransform(w: number, h: number, dst: number[][]): string {
  const src = [[0, 0], [w, 0], [w, h], [0, h]];
  const A: number[][] = [], b: number[] = [];
  for (let i = 0; i < 4; i++) {
    const [x, y] = src[i], [u, v] = dst[i];
    A.push([x, y, 1, 0, 0, 0, -u * x, -u * y]); b.push(u);
    A.push([0, 0, 0, x, y, 1, -v * x, -v * y]); b.push(v);
  }
  const h8 = solve(A, b);
  const [a, bb, c, d, e, f, g, hh] = h8;
  return `matrix3d(${a},${d},0,${g},${bb},${e},0,${hh},0,0,1,0,${c},${f},0,1)`;
}
