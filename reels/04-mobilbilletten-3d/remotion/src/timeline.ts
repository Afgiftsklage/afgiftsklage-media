/* Reel 4 in 3D, "Mobilbilletten kom for sent". Times in seconds; the same times are in ../shots.py, change both together.
   Story = Ankenævnet for Bus, Tog og Metro, decision 25-0444 (Movia, decided 22 Apr 2026, checked against the full decision):
   mobile ticket bought as the bus arrived, boarded while paying, the bus left 17:23:28, the ticket arrived 17:23:38,
   10 seconds after the bus left. The inspector was already on board. Kontrolafgift 1.000 kr., upheld. Rule pkt. 2.4.2.
   Count: 29 decisions (Aug 2025 to Sep 2026) about mobile tickets not received before boarding; none won.
   Voice: ElevenLabs Isabella, take a (vo_a.mp3 at 0 s, 29.8 s) + the shared end line (end_a.mp3 at T.endVo). */
import VO from './vo.json';

export const FPS = 30;
export const DURATION = 33.7;

export const SHOTS: [string, number, number][] = [
  ['s01', 0.0, 3.2], ['s02', 3.2, 5.3], ['s03', 5.3, 8.0], ['s04', 8.0, 10.4], ['s05', 10.4, 13.9], ['s06', 13.9, 16.0],
  ['s07', 16.0, 19.3], ['s08', 19.3, 22.4], ['s09', 22.4, 25.56], ['s10', 25.56, 30.3], ['s11', 30.3, DURATION],
];
const fr = (s: number) => Math.round(s * FPS);
export const shotAt = (frame: number) => SHOTS.find(([, a, b]) => frame >= fr(a) && frame <= fr(b) - 1) ?? SHOTS[SHOTS.length - 1];

export const T = {
  hgo: 0.3, hc0: 0.5, hc1: 2.2, hland: 2.3, slip0: 3.25, slipL0: 4.1,
  buy: 6.4, stop: 8.3, doors: 8.45, board: 9.45, close: 10.25, go: 10.56, land: 12.76,
  kontrol: 14.05, nohelp: 18.02, slip1: 19.45, slipL1: 20.45, rule: 21.0, tk0: 22.6, lose: 24.46,
  a2: 25.56, tap2: 25.96, ok2: 26.66, stop2: 28.5, doors2: 28.65, board2: 29.25, go2: 30.8,
  endVo: 30.2, endCard: 30.6,
};
/* the two clock times from the decision (the only ones shown) */
export const CLOCK_GO = 17 * 3600 + 23 * 60 + 28;    // 17:23:28 the bus leaves
export const CLOCK_LAND = CLOCK_GO + 10;             // 17:23:38 the ticket arrives
export const hhmmss = (s: number) => [Math.floor(s / 3600), Math.floor((s % 3600) / 60), s % 60].map((n) => String(n).padStart(2, '0')).join(':');

type W = { line: number; w: string; t: number };
const WORDS = (VO as any).words as W[];
const VLINES = (VO as any).lines as { n: number; start: number; end: number }[];
export type Line = { from: number; to: number; words: [string, number][]; hi: number[] };
const HI = /^(10|sekunder|1\.000|kr\.|kørte|stadig|stiger|lander|allerede|gyldig|ikke|modtaget|før|først|viser)/;
const SKIP = new Set([10]);          // line 10 ("Ingen af 29 ...") has its own layout with the 29 figures
function buildLines(): Line[] {
  const out: Line[] = [];
  for (const l of VLINES) {
    if (SKIP.has(l.n)) continue;
    const ws = WORDS.filter((w) => w.line === l.n);
    let cut = ws.length;
    if (ws.length > 9) { const mid = ws.length / 2; let best = -1; ws.forEach((w, i) => { if (/,$/.test(w.w) && i < ws.length - 2 && (best < 0 || Math.abs(i + 1 - mid) <= Math.abs(best - mid))) best = i + 1; }); cut = best > 0 ? best : Math.ceil(mid); }
    const parts = cut < ws.length ? [ws.slice(0, cut), ws.slice(cut)] : [ws];
    parts.forEach((p, k) => {
      const next = k === 0 && parts.length > 1 ? parts[1][0].t : (VLINES.find((x) => x.n === l.n + 1)?.start ?? l.end + 0.4);
      out.push({ from: p[0].t, to: Math.min(next, (k === parts.length - 1 ? l.end + 0.5 : next)) - 0.02, words: p.map((w) => [w.w, w.t] as [string, number]), hi: p.map((w, i) => (HI.test(w.w) ? i : -1)).filter((i) => i >= 0) });
    });
  }
  return out;
}
export const LINES = buildLines();
export const COUNT_WORDS: [string, number][] = WORDS.filter((w) => w.line === 10 && w.t >= 23.5).map((w) => [w.w, w.t]);

/* voice segments for the house mix (written out so pipeline3d/check-mix.py can read it; = vo.json lines + the end line) */
export const VOICE: [number, number][] = [[0, 3.06], [3.32, 5.06], [5.32, 7.78], [8.04, 10.16], [10.56, 13.52], [13.96, 15.78], [16.08, 17.7],
  [18.02, 19.0], [19.36, 22.14], [22.54, 25.56], [25.56, 29.64], [30.2, 33.32]];
