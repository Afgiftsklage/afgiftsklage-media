/* Reel 5 in 3D, "For få zoner". Times in seconds; the same times are in ../shots.py, change both together.
   Story = Ankenævnet for Bus, Tog og Metro, decision 25-0063 (Movia, decided 20 Aug 2025, checked against the full decision):
   pendlerkort in the app valid in zones 1, 2, 32 and 42; boarded a bus at a stop in zone 33. Kontrolafgift 1.000 kr.
   In the complaint the passenger wrote that the zone had been overlooked. Upheld: a kontrolafgift does not require intent.
   Rule pkt. 2.4.1. Count: 14 decisions (Aug 2025 to Sep 2026) about too few zones; none won.
   Voice: ElevenLabs Isabella, take b (vo_b.mp3 at 0 s, 35.1 s) + the shared end line (end_a.mp3 at T.endVo). */
import VO from './vo.json';

export const FPS = 30;
export const DURATION = 39.0;

export const SHOTS: [string, number, number][] = [
  ['s01', 0.0, 2.5], ['s02', 2.5, 4.5], ['s03', 4.5, 9.1], ['s04', 9.1, 11.6], ['s05', 11.6, 16.5], ['s06', 16.5, 19.7],
  ['s07', 19.7, 21.8], ['s08', 21.8, 25.3], ['s09', 25.3, 29.04], ['s10', 29.04, 35.4], ['s11', 35.4, DURATION],
];
const fr = (s: number) => Math.round(s * FPS);
export const shotAt = (frame: number) => SHOTS.find(([, a, b]) => frame >= fr(a) && frame <= fr(b) - 1) ?? SHOTS[SHOTS.length - 1];

export const T = {
  miss0: 1.0, slip0: 2.55, slipL0: 3.5, card: 4.74, stop: 8.6, doors: 8.75, board: 9.6, zone33: 10.16,
  z1: 12.96, z2: 13.58, z32: 14.2, z42: 15.18, red33: 15.6, klage: 16.62, slip1: 19.85, slipL1: 20.75, rule: 22.1,
  tk0: 25.4, n14: 25.82, lose: 27.88,
  a2: 29.04, check: 29.7, btn: 32.6, tap: 33.54, ok: 34.2, stop2: 34.3, doors2: 34.45, board2: 35.0, go2: 36.6,
  endVo: 35.4, endCard: 35.8,
};
export const ZONE_ON: Record<string, number> = { '1': T.z1, '2': T.z2, '32': T.z32, '42': T.z42 };

type W = { line: number; w: string; t: number };
const WORDS = (VO as any).words as W[];
const VLINES = (VO as any).lines as { n: number; start: number; end: number }[];
export type Line = { from: number; to: number; words: [string, number][]; hi: number[] };
const HI = /^(Én|zone$|1\.000|kr\.|andet|33|fastholdt|ikke|vilje|tjek|zonerne|ekstra|først|overset)/;
const SKIP = new Set([9]);           // line 9 ("Ingen af 14 ...") has its own layout with the 14 figures
function buildLines(): Line[] {
  const out: Line[] = [];
  for (const l of VLINES) {
    if (SKIP.has(l.n)) continue;
    const ws = WORDS.filter((w) => w.line === l.n);
    let cut = ws.length;
    if (ws.length > 9) { const mid = ws.length / 2; let best = -1; ws.forEach((w, i) => { if (/[,:]$/.test(w.w) && i < ws.length - 2 && (best < 0 || Math.abs(i + 1 - mid) <= Math.abs(best - mid))) best = i + 1; }); cut = best > 0 ? best : Math.ceil(mid); }
    const parts = cut < ws.length ? [ws.slice(0, cut), ws.slice(cut)] : [ws];
    parts.forEach((p, k) => {
      const next = k === 0 && parts.length > 1 ? parts[1][0].t : (VLINES.find((x) => x.n === l.n + 1)?.start ?? l.end + 0.4);
      out.push({ from: p[0].t, to: Math.min(next, (k === parts.length - 1 ? l.end + 0.5 : next)) - 0.02, words: p.map((w) => [w.w, w.t] as [string, number]), hi: p.map((w, i) => (HI.test(w.w) ? i : -1)).filter((i) => i >= 0) });
    });
  }
  return out;
}
export const LINES = buildLines();
export const COUNT_WORDS: [string, number][] = WORDS.filter((w) => w.line === 9 && w.t >= 26.0).map((w) => [w.w, w.t]);

/* voice segments for the house mix (written out so pipeline3d/check-mix.py can read it; = vo.json lines + the end line) */
export const VOICE: [number, number][] = [[0, 2.36], [2.56, 4.32], [4.56, 8.82], [9.16, 11.16], [11.72, 15.86], [16.62, 19.48], [19.8, 21.72],
  [21.86, 25.08], [25.36, 29.04], [29.04, 32.3], [32.5, 35.0], [35.4, 38.52]];
