/* Reel "Kender du det?" in 3D (remake of Reel 1), times in seconds. One source of truth for overlays, captions and sound.
   The 3D plates come from Blender (blender/reel.py) with the SAME times; change both together.
   Story = Ankenævnet for Bus, Tog og Metro, decision 26-0169 (checked against the full decision 21 Nov 2026):
   the bus left 14:15:12, the app check-in registered 14:15:15 (3 seconds later), kontrolafgift 1.000 kr., upheld.
   Count: 63 of 216 decisions (Aug 2025 - Sep 2026) were about late check-in in the app; 1 was cancelled.
   Rule: Fælles landsdækkende rejseregler pkt. 2.4.3 (version valid from 1 Sep 2026).
   The voiceover is the existing ElevenLabs take (vo_a.mp3 at 0 s, end_a.mp3 at 32.95 s). */

export const FPS = 30;
export const DURATION = 37.2;

export const SHOTS: [string, number, number][] = [
  ['s01', 0.0, 1.45], ['s02', 1.45, 4.0], ['s03', 4.0, 5.3], ['s04', 5.3, 7.4], ['s05', 7.4, 9.5], ['s06', 9.5, 12.35],
  ['s07', 12.35, 13.7], ['s08', 13.7, 16.7], ['s09', 16.7, 18.5], ['s10', 18.5, 24.1], ['s11', 24.1, 25.7],
  ['s12', 25.7, 27.4], ['s13', 27.4, 31.9], ['s14', 31.9, 32.9], ['s15', 32.9, DURATION],
];
const fr = (s: number) => Math.round(s * FPS);
export const shotAt = (frame: number) => SHOTS.find(([, a, b]) => frame >= fr(a) && frame <= fr(b) - 1) ?? SHOTS[SHOTS.length - 1];

export const T = {
  tap1: 2.9, stop1: 4.1, doors1: 4.25, board1: 7.55, close1: 8.35, go1: 8.85, ok1: 11.85,
  kontrol: 12.62, slip: 13.75, slipLand: 14.75,
  wave0: 18.62, wave1: 21.72, held: 24.12,
  act3: 25.7, tap3: 27.75, ok3: 31.0, stop3: 32.25, doors3: 32.4, board3: 33.0, close3: 33.85, go3: 34.3,
  endVo: 32.95, endCard: 33.55,
};

/* Captions follow the voice word by word. [word, time it is spoken]; hi = words shown in yellow. */
export type Line = { from: number; to: number; words: [string, number][]; hi?: number[]; top?: number; size?: number };
export const LINES: Line[] = [
  { from: 1.48, to: 3.98, words: [['Bussen', 1.48], ['er', 1.8], ['på', 1.92], ['vej,', 2.12], ['og', 2.56], ['du', 2.66], ['trykker', 2.78], ['“Check', 3.1], ['ind”.', 3.32]], hi: [7, 8] },
  { from: 4.08, to: 7.38, words: [['Dørene', 4.08], ['åbner,', 4.38], ['men', 5.34], ['appen', 5.82], ['tænker', 6.18], ['stadig.', 6.58]], hi: [4, 5] },
  { from: 7.5, to: 9.5, words: [['Du', 7.5], ['stiger', 7.7], ['på,', 7.92], ['og', 8.42], ['bussen', 8.52], ['kører.', 8.88]], hi: [5] },
  { from: 9.62, to: 12.33, words: [['3', 9.62], ['sekunder', 9.88], ['senere', 10.3], ['er', 10.76], ['du', 10.94], ['checket', 11.08], ['ind.', 11.4]], hi: [0, 1, 2] },
  { from: 12.37, to: 13.68, words: [['Så', 12.37], ['kommer', 12.38], ['billetkontrollen.', 12.54]], hi: [2] },
  { from: 13.72, to: 16.68, words: [['1.000', 13.72], ['kr.', 14.38], ['i', 14.84], ['kontrolafgift.', 14.96]], hi: [0, 1] },
  { from: 16.74, to: 18.48, words: [['Du', 16.74], ['er', 16.9], ['ikke', 17.12], ['den', 17.38], ['eneste.', 17.64]], hi: [2, 3, 4] },
  { from: 24.12, to: 25.68, words: [['Kun', 24.12], ['1', 24.38], ['blev', 24.76], ['annulleret.', 24.96]], hi: [1] },
  { from: 25.74, to: 27.38, words: [['Så', 25.74], ['næste', 26.36], ['gang:', 26.84]], hi: [1, 2], size: 96 },
  { from: 27.44, to: 30.2, words: [['Check', 27.44], ['ind', 27.64], ['på', 27.88], ['stoppestedet,', 28.14], ['før', 28.98], ['bussen', 29.14], ['kommer.', 29.54]], hi: [3] },
  { from: 30.32, to: 32.88, words: [['Og', 30.32], ['vent,', 30.46], ['til', 30.66], ['appen', 30.94], ['viser,', 31.3], ['at', 31.64], ['du', 31.78], ['er', 31.92], ['checket', 31.96], ['ind.', 32.3]], hi: [8, 9] },
];
/* the crowd shot carries its own layout: big counter + this sentence */
export const CROWD_WORDS: [string, number][] = [['sager', 20.58], ['hos', 20.84], ['Ankenævnet', 21.04], ['handlede', 21.68], ['om', 22.14], ['for', 22.36], ['sent', 22.58], ['check-in', 22.74], ['i', 23.24], ['appen.', 23.42]];

/* voice segments, for ducking the sounds under the voice */
export const VOICE: [number, number][] = [[0, 0.94], [1.48, 3.9], [4.08, 5.0], [5.34, 7.22], [7.5, 9.42], [9.62, 11.82], [12.06, 13.58], [13.72, 15.82],
  [16.74, 18.06], [18.54, 23.98], [24.12, 27.14], [27.44, 29.82], [30.32, 32.44], [32.95, 36.0]];
