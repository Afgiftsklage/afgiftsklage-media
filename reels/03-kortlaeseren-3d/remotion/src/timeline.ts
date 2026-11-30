/* Reel 3 in 3D, "Kortlæseren virkede ikke". Times in seconds; the same times are in ../shots.py, change both together.
   Story = Ankenævnet for Bus, Tog og Metro, decision 26-0012 (Movia, decided 17 Jun 2026, checked against the full decision):
   the card reader on the bus showed an error, the passenger checked in with the app after boarding, kontrolafgift 1.000 kr.
   for late check-in in the app. Movia could not document that the reader worked, so the board cancelled the fine.
   Count: 6 decisions (Aug 2025 to Sep 2026) about a claimed card-reader fault, 1 won. Rule: rejseregler pkt. 2.4.3.
   Structure (Mads, 30 Nov 2026): the hook with the stake, then back to the start ("Du stiger på bussen ..."), then the story.
   Voice: ElevenLabs Isabella. vo_a.mp3 lines 1-2 (0-5.29 s), then board_fejl_a.mp3 at 5.45, then vo_a from 5.29 s placed
   at 8.75 (everything after line 2 is D = 3.46 s later than in vo_a), then the shared end line at T.endVo. */
import VO from './vo.json';

export const FPS = 30;
export const DURATION = 37.7;
export const D = 3.46;
export const VO_CUT = 5.29, BOARD_AT = 5.45, VO_REST_AT = VO_CUT + D;

export const SHOTS: [string, number, number][] = [
  ['s01', 0.0, 2.6], ['s02', 2.6, 5.45], ['s03', 5.45, 6.9], ['s04', 6.9, 10.21], ['s05', 10.21, 11.41], ['s06', 11.41, 13.66],
  ['s07', 13.66, 15.66], ['s08', 15.66, 17.41], ['s09', 17.41, 19.06], ['s10', 19.06, 20.46], ['s11', 20.46, 25.91],
  ['s12', 25.91, 30.81], ['s13', 30.81, 33.86], ['s14', 33.86, DURATION],
];
const fr = (s: number) => Math.round(s * FPS);
export const shotAt = (frame: number) => SHOTS.find(([, a, b]) => frame >= fr(a) && frame <= fr(b) - 1) ?? SHOTS[SHOTS.length - 1];

export const T = {
  tap1: 1.3, err1: 1.75, slip0: 2.75, slipL0: 3.7,
  stop: 5.0, doors: 5.1, board: 5.85, tapA: 7.85, errA: 8.30,
  tap2: 6.45 + D, err2: 6.88 + D, app: 8.55 + D, ok: 9.75 + D, close: 9.85 + D, go: 10.35 + D,
  kontrol: 12.55 + D, slip: 14.0 + D, slipLand: 15.0 + D, klage: 15.64 + D, question: 18.74 + D, verdict: 20.9 + D,
  tk0: 22.55 + D, win: 24.0 + D, lose: 24.68 + D, flash: 28.1 + D, endVo: 34.06, endCard: 34.46,
};

/* Captions come straight from the voice timings: vo.json (words of the long take, shifted after line 2)
   plus the boarding line (word times measured in board_fejl_a.mp3, placed at BOARD_AT). */
type W = { line: number; w: string; t: number };
const RAW = (VO as any).words as W[];
const RAWLINES = (VO as any).lines as { n: number; start: number; end: number }[];
const sh = (line: number, t: number) => (line >= 3 ? t + D : t);
const BOARD: W[] = ([['Du', 0.08], ['stiger', 0.25], ['på', 0.53], ['bussen,', 0.67], ['og', 1.31], ['kortlæseren', 1.45], ['siger', 2.1], ['fejl.', 2.85]] as [string, number][])
  .map(([w, t]) => ({ line: 2.5, w, t: BOARD_AT + t }));
const WORDS: W[] = [...RAW.filter((w) => w.line <= 2), ...BOARD, ...RAW.filter((w) => w.line >= 3).map((w) => ({ ...w, t: w.t + D }))];
const VLINES = [...RAWLINES.filter((l) => l.n <= 2), { n: 2.5, start: BOARD_AT + 0.08, end: BOARD_AT + 3.16 },
  ...RAWLINES.filter((l) => l.n >= 3).map((l) => ({ ...l, start: sh(l.n, l.start), end: sh(l.n, l.end) }))];
export type Line = { from: number; to: number; words: [string, number][]; hi: number[] };
const HI = /^(fejl|Samme|1\.000|kr\.|kontrolafgift|før|stiger|steget|klagede|annullerede|sjældent|billede|appen)/;
const SKIP = new Set([11]);          // line 11 ("Kun 1 af 6 ...") has its own layout in the six-figures shot
function buildLines(): Line[] {
  const out: Line[] = [];
  VLINES.forEach((l, li) => {
    if (SKIP.has(l.n)) return;
    const ws = WORDS.filter((w) => w.line === l.n);
    let cut = ws.length;
    if (ws.length > 7) { const mid = ws.length / 2; let best = -1; ws.forEach((w, i) => { if (/,$/.test(w.w) && i < ws.length - 2 && (best < 0 || Math.abs(i + 1 - mid) <= Math.abs(best - mid))) best = i + 1; }); cut = best > 0 ? best : ws.length > 9 ? Math.ceil(mid) : ws.length; }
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
export const COUNT_WORDS: [string, number][] = WORDS.filter((w) => w.line === 11 && w.t >= 25.0 + D).map((w) => [w.w, w.t]);

/* voice segments for the house mix (written out so pipeline3d/check-mix.py can read it):
   vo_a lines 1-2, the boarding line, vo_a lines 3-12 shifted by D, the end line */
export const VOICE: [number, number][] = [[0, 2.56], [2.68, 5.08], [5.53, 8.61], [8.96, 9.92], [10.34, 11.26], [11.44, 13.48], [13.7, 15.3], [15.7, 18.34],
  [19.1, 20.22], [20.5, 25.62], [25.94, 27.0], [27.22, 30.82], [30.82, 33.56], [34.06, 37.18]];
