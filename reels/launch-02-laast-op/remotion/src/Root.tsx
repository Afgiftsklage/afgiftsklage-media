/* Launch Reel "Låst op": the Blender plate from the PC (public/plate.mp4) + captions, the waitlist chip, the end card
   and a light grade. No sound here: Cutroom adds voice, music and effects (pipeline3d/cutroom/jobs/launch-02-laast-op.json). */
import React from 'react';
import { AbsoluteFill, Composition, OffthreadVideo, continueRender, delayRender, staticFile, useCurrentFrame } from 'remotion';
import { loadFont } from '@remotion/fonts';
import VO from './vo.json';

const FPS = 30, DUR = 14.0;
const Y = '#f6c419';                                   // the site's yellow (the button)
const SHADOW = '0 2px 0 rgba(3,7,12,.7), 0 6px 26px rgba(3,7,12,.95), 0 0 70px rgba(3,7,12,.7)';
const clamp = (x: number, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const seg = (t: number, a: number, b: number) => clamp((t - a) / (b - a));
const out = (k: number) => 1 - (1 - k) ** 3;
const rnd = (i: number) => { const x = Math.sin(i * 12.9898 + 78.233) * 43758.5453; return x - Math.floor(x); };
const abs: React.CSSProperties = { position: 'absolute' };

type Wd = { w: string; start: number; line: number };
const LINES = VO.lines as { n: number; text: string; start: number; end: number }[];
const WORDS: Wd[] = (VO.words as { w: string; start: number }[]).map((w) => ({ ...w, line: LINES.filter((l) => l.start <= w.start + 1e-3).slice(-1)[0].n }));
// "afgiftsklage" + ".dk" are two timed words: show them as one
const merged = (ws: Wd[]) => ws.reduce<Wd[]>((a, w) => { if (w.w.startsWith('.') && a.length) a[a.length - 1] = { ...a[a.length - 1], w: a[a.length - 1].w + w.w }; else a.push(w); return a; }, []);

/* captions: the top band (y 300-470), above the phone; each word fades up as it is spoken. Line 1 is the hook: whole
   from frame 1. Line 5 is the end card itself, so it has no caption. */
const Word: React.FC<{ t: number; w: Wd; c?: string; whole?: boolean }> = ({ t, w, c = '#fff', whole }) => {
  const k = whole ? 1 : seg(t, w.start - 0.04, w.start + 0.06);
  return <span style={{ display: 'inline-block', opacity: k, translate: `0 ${(1 - out(k)) * 14}px`, color: c, marginRight: '0.24em', whiteSpace: 'nowrap' }}>{w.w}</span>;
};
const Captions: React.FC<{ t: number }> = ({ t }) => {
  const i = LINES.findIndex((l, n) => l.n < 5 && t >= l.start - 0.05 && t < (LINES[n + 1]?.start ?? 99) - 0.05);
  if (i < 0) return null;
  const line = LINES[i]; const next = LINES[i + 1];
  const o = clamp(((next?.start ?? 99) - 0.05 - t) / 0.1) * clamp((Math.min(next?.start ?? 99, line.end + 1.1) - t) / 0.15);
  const ws = merged(WORDS.filter((w) => w.line === line.n));
  const big = line.n === 2;
  const color = (w: Wd) => (line.n === 2 && /dag/.test(w.w)) || (line.n === 2 && w.w === 'i') ? Y : (line.n === 3 && /gratis/.test(w.w)) ? Y : '#fff';
  return (
    <div style={{ ...abs, left: 76, top: big ? 300 : 316, width: 930, fontSize: big ? 118 : line.n === 4 ? 66 : 74, fontWeight: big ? 900 : 800, fontStretch: '106%', lineHeight: 1.1, letterSpacing: big ? '-.035em' : '-.018em', textShadow: SHADOW, opacity: o }}>
      {ws.map((w, n) => <Word key={n} t={t} w={w} c={color(w)} whole={line.n === 1} />)}
    </div>
  );
};

/* under line 4, the fact that isn't spoken: what the code gives (site 48: 39 kr. for waitlist sign-ups, to 19 Jan 2027) */
const CodeChip: React.FC<{ t: number }> = ({ t }) => {
  const a = 7.62, b = 9.6; const k = out(seg(t, a, a + 0.35)) * (1 - seg(t, b - 0.2, b));
  if (k <= 0) return null;
  return (
    <div style={{ ...abs, left: 76, top: 560, opacity: k, translate: `0 ${(1 - k) * 16}px`, display: 'inline-flex', alignItems: 'center', gap: 14, padding: '11px 22px', borderRadius: 14, background: 'rgba(8,14,19,.86)', border: `2px solid ${Y}`, fontSize: 38, fontWeight: 700, whiteSpace: 'nowrap', boxShadow: '0 12px 34px rgba(2,6,10,.6)' }}>
      <span>Klagebrev</span><span style={{ color: Y, fontVariantNumeric: 'tabular-nums' }}>39 kr.</span><span style={{ color: 'rgba(255,255,255,.72)' }}>med din kode</span>
    </div>
  );
};

/* the end card, from "afgiftsklage.dk" to the last frame, in the top band above the phone */
const EndCard: React.FC<{ t: number }> = ({ t }) => {
  const a = 9.8; const k = out(seg(t, a, a + 0.4)); const k2 = out(seg(t, 11.15, 11.5)); const k3 = out(seg(t, 12.2, 12.6));
  if (k <= 0) return null;
  return (
    <div style={{ ...abs, left: 76, top: 300, width: 930, textShadow: SHADOW }}>
      <div style={{ opacity: k, translate: `0 ${(1 - k) * 20}px`, fontSize: 112, fontWeight: 900, fontStretch: '108%', letterSpacing: '-.04em', lineHeight: 1 }}>afgiftsklage.dk</div>
      <div style={{ opacity: k2, translate: `0 ${(1 - k2) * 14}px`, marginTop: 14, fontSize: 64, fontWeight: 850 as any, color: Y, letterSpacing: '-.02em' }}>er åben</div>
      <div style={{ opacity: k3, translate: `0 ${(1 - k3) * 12}px`, marginTop: 16, fontSize: 36, fontWeight: 650 as any, color: 'rgba(255,255,255,.9)' }}>Gratis vurdering · Klagebrev 49 kr. · Du sender selv</div>
    </div>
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
      {/* the caption scrim: the top band only, so the phone stays as rendered */}
      <div style={{ ...abs, inset: 0, background: 'linear-gradient(to bottom, rgba(5,9,13,.82) 0%, rgba(5,9,13,.6) 17%, rgba(5,9,13,.25) 28%, rgba(5,9,13,0) 36%)' }} />
      <div style={{ ...abs, inset: 0, background: 'radial-gradient(120% 80% at 50% 55%, rgba(0,0,0,0) 58%, rgba(0,0,0,.35) 100%)' }} />
      <div style={{ ...abs, inset: -64, backgroundImage: `url(${grain})`, backgroundSize: '256px 256px', backgroundPosition: `${Math.floor(rnd(f) * 256)}px ${Math.floor(rnd(f + 99) * 256)}px`, opacity: 0.045, mixBlendMode: 'overlay' }} />
    </>
  );
};

const LaastOp: React.FC<{ clean?: boolean; plate?: string }> = ({ clean, plate = 'plate.mp4' }) => {
  const t = useCurrentFrame() / FPS;
  const [grain, setGrain] = React.useState('');
  const [handle] = React.useState(() => delayRender('font'));
  React.useEffect(() => {
    loadFont({ family: 'Archivo', url: staticFile('fonts/archivo.woff2'), weight: '100 900', stretch: '62% 125%' })
      .then(() => Promise.all([650, 700, 800, 850, 900].map((w) => document.fonts.load(`${w} 40px Archivo`, 'afgiftsklage.dk 39 kr. æøå Åben'))))
      .then(() => { setGrain(makeGrain()); continueRender(handle); });
  }, [handle]);
  return (
    <AbsoluteFill style={{ background: '#06090c', fontFamily: 'Archivo', color: '#fff' }}>
      <OffthreadVideo src={staticFile(plate)} muted />
      {grain ? <Grade t={t} grain={grain} /> : null}
      {grain && !clean ? <><Captions t={t} /><CodeChip t={t} /><EndCard t={t} /></> : null}
    </AbsoluteFill>
  );
};

export const RemotionRoot: React.FC = () => (
  <>
    <Composition id="LaastOp" component={LaastOp} durationInFrames={Math.round(DUR * FPS)} fps={FPS} width={1080} height={1920} defaultProps={{ clean: false, plate: 'plate.mp4' }} />
    <Composition id="LaastOp-clean" component={LaastOp} durationInFrames={Math.round(DUR * FPS)} fps={FPS} width={1080} height={1920} defaultProps={{ clean: true, plate: 'plate.mp4' }} />
  </>
);
