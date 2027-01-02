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
/* The shot on screen in the frame at t. The cuts sit on whole frames, rounded exactly as Blender's plate does it (Python's round:
   a half goes to the even number, make_plate.py). Comparing t with the unrounded start kept the old shot's text on the first
   picture of the new one wherever the start rounds down (35 of 69 cuts, 2 Jan 2027). */
const pyRound = (x: number) => { const f = Math.floor(x), d = x - f; return d > 0.5 || (d === 0.5 && f % 2 === 1) ? f + 1 : f; };
const FIRST = SHOTS.map((s) => pyRound(s.start * FPS));
export const shotAt = (t: number) => { const f = Math.round(t * FPS); let i = SHOTS.length - 1; while (i > 0 && f < FIRST[i]) i--; return SHOTS[i]; };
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
  night: '#0b1217', deep: '#070c10', concrete: '#27333a', wall: '#1b252b', signal: '#f6c419', amber: '#ffab2e', cool: '#a8e4ee',
  win: '#35c27a', lose: '#ea4b3c', ink: '#142030', paper: '#f4f0e6', muted: '#c3ccd8', navy: '#1b2946',
  you: '#ef6a4e', p2: '#5fb0c4', p3: '#e2b04a', p4: '#a595de', p5: '#e8dfcb',
  /* daylight street */
  skyTop: '#1f4f8f', skyLow: '#bfd9ea', road: '#3b4249', walk: '#b9b3a6', curb: '#8d887d', bus: '#1e7b87', busDark: '#125660', busRoof: '#f1ebdc', glass: '#2a4b5d',
};
/* the five cases, in ladder order. Everything here is from the decisions (see README): seconds, line, case number, the clock times. */
export const RUNGS_UNUSED = [
  { key: 'r41', n: 41, line: '7A', sag: '25-0294', why: 'talte i telefon', left: '09:06:15', inn: '09:06:56' },
  { key: 'r13', n: 13, line: '202A', sag: '25-0331', why: 'havde checket ind i tide', left: '12:45:00', inn: '12:45:13' },
  { key: 'r8', n: 8, line: '600S', sag: '25-0352', why: '16-årig, vant til det fysiske kort', left: '13:38:23', inn: '13:38:31' },
  { key: 'r6', n: 6, line: '350S', sag: '26-0119', why: 'forsinkelse i appen', left: '11:28:39', inn: '11:28:45' },
  { key: 'r4', n: 4, line: '2A', sag: '25-0411', why: 'løb for at nå bussen', left: '13:38:25', inn: '13:38:29' },
];
