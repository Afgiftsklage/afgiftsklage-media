/* Showcase "Sådan virker det" v2: the Blender plate from the PC (public/plate.mp4) + captions, the end card and a light
   grade. No sound here: Cutroom adds voice, music and effects (pipeline3d/cutroom/jobs/launch-01-saadan.json).
   Text lives in the top band (y 270-430), above the phone, and above the laptop screen in the laptop beat; never on
   the phone, the laptop screen or the slip. Instagram safe zone: y 250-1520, clear of x > 960 between y 1100 and 1700. */
import React from 'react';
import { AbsoluteFill, Composition, OffthreadVideo, continueRender, delayRender, staticFile, useCurrentFrame } from 'remotion';
import { loadFont } from '@remotion/fonts';
import VO from './vo.json';

const OPEN = 1.7;                                    // v3: the longer opening (Blender shots.py OPEN)
const FPS = 30, DUR = 40.2 + OPEN;
const Y = '#f6c419';                                   // the site's yellow (the button)
const SHADOW = '0 2px 0 rgba(3,7,12,.7), 0 6px 26px rgba(3,7,12,.95), 0 0 70px rgba(3,7,12,.7)';
const clamp = (x: number, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const seg = (t: number, a: number, b: number) => clamp((t - a) / (b - a));
const out = (k: number) => 1 - (1 - k) ** 3;
const rnd = (i: number) => { const x = Math.sin(i * 12.9898 + 78.233) * 43758.5453; return x - Math.floor(x); };
const abs: React.CSSProperties = { position: 'absolute' };

type Line = { n: number; text: string; start: number; end: number };
type Wd = { w: string; s: number; line: number };
const LINES = VO.lines as Line[];
const RAW = VO.words as { w: string; start: number }[];
// the words on screen are the SCRIPT's words (vo.json lines), timed by the aligned word list (same count per line);
// amounts as figures: "750 kroner." -> "750 kr."
const WORDS: Wd[] = LINES.flatMap((l) => {
  const ts = RAW.filter((w) => w.start >= l.start - 1e-3 && w.start < l.end + 0.2);
  const tok = l.text.split(/\s+/);
  if (ts.length !== tok.length) throw new Error(`line ${l.n}: ${tok.length} words, ${ts.length} times`);
  return tok.map((w, i) => ({ w: w.replace(/^kroner\.?/, 'kr.').replace(/^Afgiftsklage\.dk/, 'afgiftsklage.dk'), s: ts[i].start, line: l.n }));
});
const HOOK_WORDS = 4;                                // "750 kr. i kontrolafgift."
const LAST_CAPTION = 7;                                // lines 8-9 are the end card

const hue = (w: string) => (/\d/.test(w) || w === 'kr.' ? Y : /^gratis/.test(w) ? Y : '#fff');
const Word: React.FC<{ t: number; w: Wd; whole?: boolean }> = ({ t, w, whole }) => {
  const k = whole ? 1 : seg(t, w.s - 0.04, w.s + 0.06);
  return <span style={{ display: 'inline-block', opacity: k, translate: `0 ${(1 - out(k)) * 14}px`, color: hue(w.w), marginRight: '0.24em', whiteSpace: 'nowrap' }}>{w.w}</span>;
};
const len = (ws: Wd[]) => ws.reduce((a, w) => a + w.w.length + 1, -1);
const paginate = (words: Wd[], maxc: number): Wd[][] => {       // at most 2 lines on screen; break after punctuation
  if (len(words) <= maxc) return [words];
  let best = 1, score = 1e9;
  for (let i = 1; i < words.length; i++) {
    const a = len(words.slice(0, i)), b = len(words.slice(i));
    const punct = /[.:;?]$/.test(words[i - 1].w) ? 0 : /,$/.test(words[i - 1].w) ? 4 : 12;
    const sc = (Math.max(0, a - maxc) + Math.max(0, b - maxc)) * 10 + punct + Math.abs(a - b) * 0.1;
    if (sc < score) { score = sc; best = i; }
  }
  return [...paginate(words.slice(0, best), maxc), ...paginate(words.slice(best), maxc)];
};
const Captions: React.FC<{ t: number; last?: number; gone?: number }> = ({ t, last = LAST_CAPTION, gone = 99 }) => {
  const i = LINES.findIndex((l, n) => l.n <= last && t >= l.start - 0.05 && t < (LINES[n + 1]?.start ?? 99) - 0.05);
  if (i < 0) return null;
  const line = LINES[i]; const next = LINES[i + 1];
  const o = clamp(((next?.start ?? 99) - 0.05 - t) / 0.1) * clamp((Math.min(next?.start ?? 99, line.end + 1.2, gone) - t) / 0.15);
  const pages = paginate(WORDS.filter((w) => w.line === line.n), 50);
  let pi = 0; pages.forEach((pg, k) => { if (t >= pg[0].s - 0.05) pi = k; });
  const whole = line.n === 1;                          // line 1 is on screen as one page; its first sentence (the hook card) is there whole from frame 1
  return (
    <div style={{ ...abs, left: 76, top: 278, width: 930, fontSize: 64, fontWeight: 800, fontStretch: '106%', lineHeight: 1.1, letterSpacing: '-.018em', textShadow: SHADOW, opacity: o }}>
      {(whole ? [pages.flat()] : [pages[pi]])[0].map((w, n) => <Word key={pi + '-' + n} t={t} w={w} whole={whole && n < HOOK_WORDS} />)}
    </div>
  );
};

/* the end card (lines 8-9), in the top band over the night window, clear of her head in the wide shot (y >= 620) */
const EndCard: React.FC<{ t: number }> = ({ t }) => {
  const a = 32.75 + OPEN; const k = out(seg(t, a, a + 0.4)); const k2 = out(seg(t, 34.15 + OPEN, 34.5 + OPEN)); const k3 = out(seg(t, 36.4 + OPEN, 36.75 + OPEN));
  if (k <= 0) return null;
  const send = WORDS.filter((w) => w.line === 9);
  return (
    <div style={{ ...abs, left: 76, top: 276, width: 930, textShadow: SHADOW }}>
      <div style={{ opacity: k, translate: `0 ${(1 - k) * 20}px`, fontSize: 100, fontWeight: 900, fontStretch: '108%', letterSpacing: '-.04em', lineHeight: 1 }}>afgiftsklage.dk</div>
      <div style={{ opacity: k, marginTop: 14, fontSize: 40, fontWeight: 750 as any, letterSpacing: '-.01em' }}>
        <span style={{ color: Y }}>Gratis vurdering</span>
        <span style={{ opacity: k2, color: '#fff' }}> · Klagebrev <span style={{ color: Y }}>49 kr.</span></span>
        <div style={{ opacity: k2, marginTop: 6, color: 'rgba(255,255,255,.9)' }}>Du sender selv</div>
      </div>
      <div style={{ opacity: k3, translate: `0 ${(1 - k3) * 12}px`, marginTop: 18, fontSize: 46, fontWeight: 750 as any, lineHeight: 1.12, color: 'rgba(255,255,255,.95)' }}>
        {send.map((w, n) => <Word key={n} t={t} w={w} />)}
      </div>
    </div>
  );
};


/* the announcement cut (Wed 16 Dec): lines 1-4, then this card in the same top band while the picture runs on under a
   soft dark scrim; no new voice (one take). The waitlist 39 kr. line is left out until Mads confirms the launch email. */
const ANN = 18.5, ANN_DUR = 21.6;
const AnnounceCard: React.FC<{ t: number }> = ({ t }) => {
  const k = out(seg(t, ANN, ANN + 0.4)); const k2 = out(seg(t, ANN + 0.5, ANN + 0.9)); const k3 = out(seg(t, ANN + 1.0, ANN + 1.4));
  if (k <= 0) return null;
  return (
    <>
      <div style={{ ...abs, inset: 0, background: '#05090d', opacity: 0.42 * out(seg(t, ANN - 0.2, ANN + 0.8)) }} />
      <div style={{ ...abs, left: 76, top: 276, width: 930, textShadow: SHADOW }}>
        <div style={{ opacity: k, translate: `0 ${(1 - k) * 20}px`, fontSize: 100, fontWeight: 900, fontStretch: '108%', letterSpacing: '-.04em', lineHeight: 1 }}>afgiftsklage.dk</div>
        <div style={{ opacity: k2, translate: `0 ${(1 - k2) * 14}px`, marginTop: 18, fontSize: 60, fontWeight: 800, letterSpacing: '-.018em', lineHeight: 1.08 }}>
          Åbner søndag <span style={{ color: Y }}>20. december</span>
        </div>
        <div style={{ opacity: k3, marginTop: 16, fontSize: 40, fontWeight: 750 as any, letterSpacing: '-.01em', color: 'rgba(255,255,255,.92)' }}>
          <span style={{ color: Y }}>Gratis vurdering</span> · Klagebrev <span style={{ color: Y }}>49 kr.</span>
        </div>
      </div>
    </>
  );
};

const makeGrain = () => {
  const cv = document.createElement('canvas'); cv.width = cv.height = 256; const c = cv.getContext('2d')!;
  const im = c.createImageData(256, 256);
  for (let i = 0; i < 256 * 256; i++) { const v = Math.floor(rnd(i * 1.37 + 5) * 255); im.data[i * 4] = im.data[i * 4 + 1] = im.data[i * 4 + 2] = v; im.data[i * 4 + 3] = 255; }
  c.putImageData(im, 0, 0); return cv.toDataURL('image/png');
};
const Grade: React.FC<{ t: number; grain: string }> = ({ t, grain }) => {
  const f = Math.round(t * FPS);
  return (
    <>
      <div style={{ ...abs, inset: 0, background: 'linear-gradient(to bottom, rgba(5,9,13,.8) 0%, rgba(5,9,13,.58) 15%, rgba(5,9,13,.22) 24%, rgba(5,9,13,0) 31%)' }} />
      <div style={{ ...abs, inset: 0, background: 'radial-gradient(120% 80% at 50% 55%, rgba(0,0,0,0) 58%, rgba(0,0,0,.33) 100%)' }} />
      <div style={{ ...abs, inset: -64, backgroundImage: `url(${grain})`, backgroundSize: '256px 256px', backgroundPosition: `${Math.floor(rnd(f) * 256)}px ${Math.floor(rnd(f + 99) * 256)}px`, opacity: 0.045, mixBlendMode: 'overlay' }} />
    </>
  );
};

const Saadan: React.FC<{ clean?: boolean; plate?: string; announce?: boolean }> = ({ clean, plate = 'plate.mp4', announce }) => {
  const t = useCurrentFrame() / FPS;
  const [grain, setGrain] = React.useState('');
  const [handle] = React.useState(() => delayRender('font'));
  React.useEffect(() => {
    loadFont({ family: 'Archivo', url: staticFile('fonts/archivo.woff2'), weight: '100 900', stretch: '62% 125%' })
      .then(() => Promise.all([700, 750, 800, 900].map((w) => document.fonts.load(`${w} 40px Archivo`, 'afgiftsklage.dk 750 kr. æøå Ét'))))
      .then(() => { setGrain(makeGrain()); continueRender(handle); });
  }, [handle]);
  return (
    <AbsoluteFill style={{ background: '#06090c', fontFamily: 'Archivo', color: '#fff' }}>
      <OffthreadVideo src={staticFile(plate)} muted />
      {grain ? <Grade t={t} grain={grain} /> : null}
      {grain && !clean && !announce ? <><Captions t={t} /><EndCard t={t} /></> : null}
      {grain && !clean && announce ? <><Captions t={t} last={4} gone={ANN - 0.05} /><AnnounceCard t={t} /></> : null}
    </AbsoluteFill>
  );
};

export const RemotionRoot: React.FC = () => (
  <>
    <Composition id="Saadan" component={Saadan} durationInFrames={Math.round(DUR * FPS)} fps={FPS} width={1080} height={1920} defaultProps={{ clean: false, plate: 'plate.mp4' }} />
    <Composition id="Announce" component={Saadan} durationInFrames={Math.round(ANN_DUR * FPS)} fps={FPS} width={1080} height={1920} defaultProps={{ clean: false, plate: 'plate.mp4', announce: true }} />
    <Composition id="Saadan-clean" component={Saadan} durationInFrames={Math.round(DUR * FPS)} fps={FPS} width={1080} height={1920} defaultProps={{ clean: true, plate: 'plate.mp4' }} />
  </>
);
