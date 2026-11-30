/* Reel 6 in 3D, "Check ind med det samme". Times in seconds; the same times are in ../shots.py, change both together.
   Story = Ankenævnet for Bus, Tog og Metro, decision 26-0059 (Movia, line 4A, decided 2 Sep 2026, checked against the full decision):
   card, boarded by the middle door; by the passenger's own account people stood at the reader there, so the passenger walked on
   to the next reader. The inspector boarded 13:24:47; the card was checked in 13:25:09, 22 seconds later, the bus still at the stop
   (it left 13:25:23). Kontrolafgift 1.000 kr., upheld. Rule pkt. 2.4.3. Count: 9 decisions ("Manglende straks-check-ind"), all upheld.
   Voice: ElevenLabs Isabella, take b (vo_b.mp3 at 0 s, 27.6 s) + the shared end line (end_a.mp3 at T.endVo). */
import VO from './vo.json';

export const FPS = 30;
export const DURATION = 31.6;

export const SHOTS: [string, number, number][] = [
  ['s01', 0.0, 2.6], ['s02', 2.6, 5.9], ['s03', 5.9, 7.8], ['s04', 7.8, 11.0], ['s05', 11.0, 13.0], ['s06', 13.0, 15.6],
  ['s07', 15.6, 17.0], ['s08', 17.0, 21.7], ['s09', 21.7, 24.7], ['s10', 24.7, 27.9], ['s11', 27.9, DURATION],
];
const fr = (s: number) => Math.round(s * FPS);
export const shotAt = (frame: number) => SHOTS.find(([, a, b]) => frame >= fr(a) && frame <= fr(b) - 1) ?? SHOTS[SHOTS.length - 1];

export const T = {
  slip0: 2.75, slipL0: 3.75, rewind: 5.9, board: 6.2, crowd: 8.14, walk: 9.6, insp: 11.5, c0: 13.04, check: 14.96,
  slip1: 15.7, slipL1: 16.6, rule: 17.9, tk0: 21.85, n9: 22.28, lose: 23.36, a2: 24.7, board2: 25.0, tap2: 25.95, ok2: 26.2, go: 29.0,
  endVo: 27.9, endCard: 28.3,
};
/* the three clock times from the decision (the only ones shown) */
export const CLOCK_INSP = 13 * 3600 + 24 * 60 + 47;   // 13:24:47 the inspector boards
export const CLOCK_CHECK = CLOCK_INSP + 22;           // 13:25:09 the card is checked in
export const CLOCK_GO = 13 * 3600 + 25 * 60 + 23;     // 13:25:23 the bus leaves
export const hhmmss = (s: number) => [Math.floor(s / 3600), Math.floor((s % 3600) / 60), s % 60].map((n) => String(n).padStart(2, '0')).join(':');

type W = { line: number; w: string; t: number };
const WORDS = (VO as any).words as W[];
const VLINES = (VO as any).lines as { n: number; start: number; end: number }[];
export type Line = { from: number; to: number; words: [string, number][]; hi: number[] };
const HI = /^(stadig|1\.000|kr\.|midterdøren|kortlæseren|næste|kontrolløren|22|sekunder|ikke|straks|trængsel|første)/;
const SKIP = new Set([10]);          // line 10 ("Ingen af 9 ...") has its own layout with the 9 figures
function buildLines(): Line[] {
  const out: Line[] = [];
  VLINES.forEach((l, li) => {
    if (SKIP.has(l.n)) return;
    const ws = WORDS.filter((w) => w.line === l.n);
    let cut = ws.length;
    if (ws.length > 9) { const mid = ws.length / 2; let best = -1; ws.forEach((w, i) => { if (/[,:]$/.test(w.w) && i < ws.length - 2 && (best < 0 || Math.abs(i + 1 - mid) <= Math.abs(best - mid))) best = i + 1; }); cut = best > 0 ? best : Math.ceil(mid); }
    const parts = cut < ws.length ? [ws.slice(0, cut), ws.slice(cut)] : [ws];
    const nextStart = VLINES[li + 1]?.start ?? l.end + 0.4;
    parts.forEach((p, k) => {
      const next = k === 0 && parts.length > 1 ? parts[1][0].t : nextStart;
      out.push({ from: p[0].t, to: Math.min(next, (k === parts.length - 1 ? l.end + 0.5 : next)) - 0.02, words: p.map((w) => [w.w, w.t] as [string, number]), hi: p.map((w, i) => (HI.test(w.w) ? i : -1)).filter((i) => i >= 0) });
    });
  });
  return out;
}
export const LINES = buildLines();
export const COUNT_WORDS: [string, number][] = WORDS.filter((w) => w.line === 10 && w.t >= 22.5).map((w) => [w.w, w.t]);

/* voice segments for the house mix (written out so pipeline3d/check-mix.py can read it; = vo.json lines + the end line) */
export const VOICE: [number, number][] = [[0, 2.42], [2.64, 5.48], [6.0, 7.56], [7.86, 10.84], [11.14, 12.68], [13.04, 15.22], [15.66, 16.72],
  [16.98, 19.98], [20.24, 21.32], [21.8, 24.5], [24.8, 27.46], [27.9, 31.02]];
