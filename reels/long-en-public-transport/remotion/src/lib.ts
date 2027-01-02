/* Small maths helpers. Everything in this Reel is a pure function of time t (seconds): no state, no physics,
   so any frame can be rendered on its own, in any order, on any machine. */
import T from './timeline.json';
export const FPS = T.fps;
export const DURATION = T.duration;
export type Word = { w: string; s: number; e: number };
export type Line = { n: number; section: string; start: number; end: number; shown: string; words: Word[] };
export type Shot = { id: string; section: string; start: number; end: number };
/* a cut sits on the same whole frame as in the Blender plates: lkit.py uses Python's int(round(start * FPS)), which rounds a half to the even
   number (r2_spin: 2866.5 -> 2866). With the exact times the old text stayed one frame on the new picture at 17 of 42 cuts. */
export const cutFrame = (t: number) => { const x = t * FPS, f = Math.floor(x); return x - f > 0.5 || (x - f === 0.5 && f % 2 === 1) ? f + 1 : f; };
const onGrid = (t: number) => cutFrame(t) / FPS;
export const SHOTS = (T.shots as Shot[]).map((s) => ({ ...s, start: onGrid(s.start), end: onGrid(s.end) }));
export const LINES = T.lines as Line[];
export const CHAPTERS = ((T as any).chapters as { title: string; start: number; first: number; end: number }[]).map((c) => ({ ...c, start: onGrid(c.start), end: onGrid(c.end) }));
export const shotAt = (t: number) => SHOTS.find((s) => t >= s.start && t < s.end) ?? SHOTS[SHOTS.length - 1];
export const S = Object.fromEntries(SHOTS.map((s) => [s.id, s])) as Record<string, Shot>;
/* line i of a section, and the moment a word in it is spoken: every cue in the film is one of these */
export const L = (sec: string, i: number): Line => LINES.filter((l) => l.section === sec)[i] ?? LINES[LINES.length - 1];
export const W = (sec: string, i: number, word: string, nth = 0): number => {
  const l = L(sec, i); const norm = (s: string) => s.toLowerCase().replace(/[.,:;?!"]/g, ''); const hits = l.words.filter((w) => norm(w.w).startsWith(norm(word)));
  return (hits[nth] ?? hits[0] ?? l.words[0]).s;
};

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
};

// cut 4: the 3D picture comes from Blender plates (public/plates/plates.mp4); flat drawings that the plates already show are left out
export const PLATES = true;
