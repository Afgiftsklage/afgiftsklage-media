/* Small maths helpers. Everything in this Reel is a pure function of time t (seconds): no state, no physics,
   so any frame can be rendered on its own, in any order, on any machine. */
import T from './timeline.json';
export const FPS = T.fps;
export const DURATION = T.duration;
export const CUE = T.cues as Record<string, number>;
export const SHOTS = T.shots as { id: string; start: number; end: number }[];
export const LINES = T.lines as { n: number; key: string; start: number; end: number; shown: string; spoken: string }[];
export const WORDS = T.words as { line: number; key: string; w: string; s: number; e: number }[];
export const L = Object.fromEntries(LINES.map((l) => [l.key, l])) as Record<string, { n: number; key: string; start: number; end: number; shown: string }>;
export const shotAt = (t: number) => SHOTS.find((s) => t >= s.start && t < s.end) ?? SHOTS[SHOTS.length - 1];
export const S = Object.fromEntries(SHOTS.map((s) => [s.id, s])) as Record<string, { id: string; start: number; end: number }>;

export const clamp = (x: number, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const lerp = (a: number, b: number, k: number) => a + (b - a) * k;
export const lerp3 = (a: number[], b: number[], k: number) => [lerp(a[0], b[0], k), lerp(a[1], b[1], k), lerp(a[2], b[2], k)] as [number, number, number];
/* progress 0..1 between two times */
export const seg = (t: number, a: number, b: number) => clamp((t - a) / (b - a));
export const E = {
  lin: (k: number) => k,
  out: (k: number) => 1 - Math.pow(1 - k, 3),              // fast start, soft landing
  out5: (k: number) => 1 - Math.pow(1 - k, 5),
  in: (k: number) => k * k * k,                             // slow start: anticipation
  inOut: (k: number) => (k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2),
  back: (k: number) => { const c = 1.9; return 1 + (c + 1) * Math.pow(k - 1, 3) + c * Math.pow(k - 1, 2); },   // overshoot, then settle
  bounce: (k: number) => { const n = 7.5625, d = 2.75; if (k < 1 / d) return n * k * k; if (k < 2 / d) return n * (k -= 1.5 / d) * k + 0.75; if (k < 2.5 / d) return n * (k -= 2.25 / d) * k + 0.9375; return n * (k -= 2.625 / d) * k + 0.984375; },
};
/* animate from a to b between t0 and t1 with easing */
export const tw = (t: number, t0: number, t1: number, a: number, b: number, ease: (k: number) => number = E.out) => lerp(a, b, ease(seg(t, t0, t1)));
/* a damped wobble that starts at t0: used for impacts (camera shake, squash) */
export const ring = (t: number, t0: number, amp = 1, freq = 9, decay = 9) => (t < t0 ? 0 : amp * Math.exp(-decay * (t - t0)) * Math.sin((t - t0) * freq * Math.PI * 2));
export const pulse = (t: number, t0: number, len = 0.25) => (t < t0 || t > t0 + len ? 0 : Math.sin(((t - t0) / len) * Math.PI));
/* deterministic pseudo-random 0..1 */
export const rnd = (n: number) => { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
/* smooth hand-held drift: sums of slow sines, different per axis */
export const drift = (t: number, seed: number, amp = 1) => amp * (Math.sin(t * 1.3 + seed * 5.1) * 0.5 + Math.sin(t * 2.9 + seed * 1.7) * 0.3 + Math.sin(t * 0.7 + seed * 9.3) * 0.2);
/* a hop: n hops between t0 and t1, returns height 0..1 (parabola arcs) */
export const hop = (t: number, t0: number, t1: number, n: number) => { const k = seg(t, t0, t1); if (k <= 0 || k >= 1) return 0; const ph = (k * n) % 1; return 4 * ph * (1 - ph); };
export const C = {
  night: '#0b1217', deep: '#070c10', signal: '#f6c419', amber: '#ffab2e', cool: '#a8e4ee',
  win: '#35c27a', lose: '#ea4b3c', ink: '#142030', paper: '#f4f0e6', muted: '#c3ccd8', navy: '#1b2946',
  you: '#b07cc6',            /* her figure: plum, so she is not the coral "you" of Reels 16 and 17 */
  bag: '#6b4a34',
  /* morning street */
  road: '#3b4249', walk: '#b9b3a6', curb: '#8d887d', bus: '#f4bf12',
};
/* the case. Everything here is from the decision 25-0449 (see README). */
export const CASE = {
  sag: '25-0449', company: 'Movia', line: '4A', day: 'torsdag', date: '11. sep. 2025', time: '08:25', fine: '1.000 kr.',
  period: ['25.06.2025', '24.09.2025'], rule: 'Ikke gyldig hverdage kl. 7-9', decided: '17. dec. 2025',
};
