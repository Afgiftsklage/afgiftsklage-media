import { interpolate } from 'remotion';
/* House mix for every Reel. Copy this file into the Reel's remotion/src/ (keep it identical).
   Feedback 29 Nov 2026 (Mads's friends on Reel 1 in 3D): the narrator was drowned out by the sound effects.
   So the voice is always in front: the voice plays at full level (end line too), and while it speaks,
   sound beds (street, engine, music) drop to 7 % (about -23 dB) and short hits to 15 % (about -16 dB), with 0.2 s ramps.
   Between lines the effects play at full level, so the Reel still sounds alive.
   pipeline3d/check-mix.py fails a mix where the voice is less than 10 dB above everything else in any spoken segment,
   or less than 14 dB in the median. Measured on Reel 1: the posted mix had a median of 1.9 dB (lowest -3.5 dB); this one 15.7 dB. */
export const MIX = { voice: 1.0, voiceEnd: 1.0, bedUnderVoice: 0.07, hitUnderVoice: 0.15, ramp: 0.2 };

/* gain for a sound effect at time sec: 1 outside the voice, ducked inside it. segs = [start, end] seconds of speech */
export const duck = (sec: number, bed: boolean, segs: [number, number][]) => {
  const low = bed ? MIX.bedUnderVoice : MIX.hitUnderVoice, r = MIX.ramp; let g = 1;
  for (const [a, b] of segs) g = Math.min(g, interpolate(sec, [a - r, a, b, b + r], [1, low, low, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }));
  return g;
};

/* stems for check-mix.py: 'all' = the Reel, 'voice' = voice only, 'bg' = everything except the voice (still ducked) */
export type Stem = 'all' | 'voice' | 'bg';
