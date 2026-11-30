/* Reel 3 in 3D, "Kortlæseren virkede ikke". Times in seconds; the same times are in ../shots.py, change both together.
   Story = Ankenævnet for Bus, Tog og Metro, decision 26-0012 (Movia, decided 17 Jun 2026, checked against the full decision):
   the card reader on the bus showed an error, the passenger checked in with the app after boarding, kontrolafgift 1.000 kr.
   for late check-in in the app. Movia could not document that the reader worked, so the board cancelled the fine.
   Count: 6 decisions (Aug 2025 to Sep 2026) about a claimed card-reader fault, 1 won. Rule: rejseregler pkt. 2.4.3.
   Voice: ElevenLabs Isabella, take a (vo_a.mp3 at 0 s, 30.3 s) + the shared end line (end_a.mp3 at T.endVo). */
import VO from './vo.json';

export const FPS = 30;
export const DURATION = 34.2;

export const SHOTS: [string, number, number][] = [
  ['s01', 0.0, 2.6], ['s02', 2.6, 5.4], ['s03', 5.4, 6.75], ['s04', 6.75, 7.95], ['s05', 7.95, 10.2], ['s06', 10.2, 12.2],
  ['s07', 12.2, 13.95], ['s08', 13.95, 15.6], ['s09', 15.6, 17.0], ['s10', 17.0, 22.45], ['s11', 22.45, 27.35],
  ['s12', 27.35, 30.4], ['s13', 30.4, DURATION],
];
const fr = (s: number) => Math.round(s * FPS);
export const shotAt = (frame: number) => SHOTS.find(([, a, b]) => frame >= fr(a) && frame <= fr(b) - 1) ?? SHOTS[SHOTS.length - 1];

export const T = {
  tap1: 1.3, err1: 1.75, stop: 3.5, doors: 3.65, board: 4.35, tap2: 6.45, err2: 6.88, app: 8.55, ok: 9.75, close: 9.85, go: 10.35,
  kontrol: 12.55, slip: 14.0, slipLand: 15.0, klage: 15.64, question: 18.74, verdict: 20.9,
  tk0: 22.55, win: 24.0, lose: 24.68, flash: 28.1, endVo: 30.6, endCard: 31.0,
};

/* Captions come straight from the voice timings (vo.json: every word and when it is spoken). */
type W = { line: number; w: string; t: number };
const WORDS = (VO as any).words as W[];
const VLINES = (VO as any).lines as { n: number; start: number; end: number }[];
export type Line = { from: number; to: number; words: [string, number][]; hi: number[] };
const HI = /^(fejl|Samme|1\.000|kr\.|kontrolafgift|før|stiger|steget|klagede|annullerede|sjældent|billede|appen)/;
const SKIP = new Set([11]);          // line 11 ("Kun 1 af 6 ...") has its own layout in the six-figures shot
function buildLines(): Line[] {
  const out: Line[] = [];
  for (const l of VLINES) {
    if (SKIP.has(l.n)) continue;
    const ws = WORDS.filter((w) => w.line === l.n);
    // long lines are shown in two parts, split after a comma near the middle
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
export const COUNT_WORDS: [string, number][] = WORDS.filter((w) => w.line === 11 && w.t >= 25.0).map((w) => [w.w, w.t]);

/* voice segments, for ducking the sounds under the voice (house mix) */
/* (written out, so pipeline3d/check-mix.py can read it; = the line times in vo.json + the end line at T.endVo) */
export const VOICE: [number, number][] = [[0, 2.56], [2.68, 5.08], [5.5, 6.46], [6.88, 7.8], [7.98, 10.02], [10.24, 11.84], [12.24, 14.88], [15.64, 16.76],
  [17.04, 22.16], [22.48, 23.54], [23.76, 27.36], [27.36, 30.1], [30.6, 33.72]];
