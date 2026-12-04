/* LookTest: 8 seconds of Reel 18's key stretch (board the dark morning train, the inspector comes, the card is
   expired, the slip lands), drawn with the "Reel 2-4 look" on top of the same cloud pipeline:
   - post-processing: ambient occlusion (contact shadows), depth of field (soft background), bloom (screens and
     lamps glow), AgX tone mapping, vignette
   - closer, lower cameras with something big in the foreground, and a rack focus instead of a static frame
   - warm practical lights against a cold blue night, as in Reels 2-4
   Silent. Captions are placeholders in the house style, not an approved script. */
import React from 'react';
import * as THREE from 'three';
import { useThree } from '@react-three/fiber';
import { AbsoluteFill, continueRender, delayRender, staticFile, useCurrentFrame } from 'remotion';
import { loadFont } from '@remotion/fonts';
import { ThreeCanvas } from '@remotion/three';
import { EffectComposer, Bloom, DepthOfField, N8AO, Vignette, ToneMapping } from '@react-three/postprocessing';
import { ToneMappingMode } from 'postprocessing';
import { makeTextures, type Tex } from './tex';
import { makeGrain } from './overlay';
import { C, E, clamp, drift, hop, lerp, lerp3, pulse, ring, seg } from './lib';
import { Card, DOOR_AT_ZERO, Glow, Phone, Station, TrainInside } from './parts';
import { Person, RailCar, Platform } from './kit';

type V3 = [number, number, number];
export const LT = { fps: 30, dur: 8.0 };
const SH = { board: [0, 2.7], control: [2.7, 5.2], scan: [5.2, 8.0] } as const;
const CU = { doors: 0.25, hop: 1.0, shut: 1.95, go: 2.25, inspIn: 2.85, inspStop: 4.6, raise: 5.25, noCard: 5.75, slip: 6.75, land: 7.05 };
const shot = (t: number) => (t < SH.board[1] ? 'board' : t < SH.control[1] ? 'control' : 'scan');
const YOU = { color: C.you, wear: ['beanie', 'scarf', 'backpack'] as ('beanie' | 'scarf' | 'backpack')[], colors: { beanie: '#2c3e5c', scarf: '#f6c419', backpack: '#2c3e5c' } };

type Cam = { p: V3; l: V3; fov: number; roll: number; focus: V3; bokeh: number };
const cam = (t: number): Cam => {
  const id = shot(t);
  let c: Cam;
  if (id === 'board') {
    /* low, beside the figure, a platform lamp behind: the train fills the frame, the figure hops in */
    const k = E.inOut(seg(t, 0, SH.board[1]));
    c = { p: lerp3([3.3, 0.85, 4.9], [2.7, 0.95, 4.1], k), l: lerp3([-0.7, 1.25, -0.9], [-0.5, 1.2, -0.9], k), fov: 50, roll: lerp(0.025, 0.0, k), focus: [0.2, 0.9, 0.6], bokeh: 5 };
    const m = stepOn(t);
    c.focus = [m.x, 0.9 + m.y, m.z];
  } else if (id === 'control') {
    /* over your shoulder: your phone glows in the foreground, the inspector comes down the aisle */
    const k = E.out(seg(t, SH.control[0], SH.control[1]));
    c = { p: lerp3([-1.55, 1.5, 0.22], [-1.3, 1.46, 0.24], k), l: lerp3([2.6, 1.15, 0.42], [2.2, 1.12, 0.45], k), fov: 34, roll: 0.015, focus: [inspX(t), 1.2, 0.12], bokeh: 6 };
    /* rack focus to the phone as he stops */
    const r = E.inOut(seg(t, CU.inspStop - 0.1, CU.inspStop + 0.35));
    c.focus = lerp3(c.focus, [0.36, 1.13, 0.6], r);
  } else {
    /* POV: you hold the phone up to him; the screen turns red; the slip comes at you */
    const k = E.out(seg(t, SH.scan[0], SH.scan[1]));
    c = { p: lerp3([0.0, 1.2, 0.6], [0.05, 1.195, 0.585], k), l: [1.2, 1.3, 0.47], fov: 36, roll: 0, focus: [0.36, 1.16, 0.55], bokeh: 6 };
    c.p[1] += ring(t, CU.noCard, 0.006, 10, 10) + ring(t, CU.land, 0.012, 11, 9);
    c.roll += ring(t, CU.land, 0.02, 11, 9);
    const r = E.inOut(seg(t, CU.slip, CU.land));
    c.focus = lerp3(c.focus, [0.44, 1.215, 0.545], r);
  }
  const a = id === 'scan' ? 0.0015 : 0.006;
  c.p = [c.p[0] + drift(t, 1, a), c.p[1] + drift(t, 2, a * 0.7), c.p[2] + drift(t, 3, a)];
  c.roll += drift(t, 4, 0.003);
  return c;
};
const inspX = (t: number) => lerp(4.6, 1.4, E.inOut(seg(t, CU.inspIn, CU.inspStop)));

/* platform to doorway to inside, three hops */
const stepOn = (t: number) => {
  const go = CU.hop, dur = 0.75; const k = seg(t, go, go + dur); const e = E.inOut(k);
  const pts: V3[] = [[0.35, 0, 1.2], [0, 0, 0.25], [0, 0.06, -0.55], [0.15, 0.06, -1.25]];
  const cut = [0, 0.45, 0.8, 1]; let n = 0; while (n < 2 && e > cut[n + 1]) n++;
  const f = (e - cut[n]) / (cut[n + 1] - cut[n]);
  const h = k > 0 && k < 1 ? hop(t, go, go + dur, 3) : 0;
  /* anticipation: a small crouch before the first hop */
  const crouch = pulse(t, go - 0.22, 0.22) * 0.09;
  return { x: lerp(pts[n][0], pts[n + 1][0], f), y: lerp(pts[n][1], pts[n + 1][1], f) + h * 0.22, z: lerp(pts[n][2], pts[n + 1][2], f), squash: k > 0 && k < 1 ? (1 - h) * 0.08 : crouch, leanX: k > 0 && k < 1 ? -0.16 : 0, k };
};

const CamRig: React.FC<{ t: number }> = ({ t }) => {
  const camera = useThree((s) => s.camera) as THREE.PerspectiveCamera;
  React.useLayoutEffect(() => {
    const c = cam(t);
    camera.position.set(...c.p); camera.up.set(0, 1, 0); camera.lookAt(...c.l); camera.rotateZ(c.roll);
    camera.fov = c.fov; camera.near = 0.03; camera.far = 200; camera.updateProjectionMatrix(); camera.updateMatrixWorld();
  });
  return null;
};

const Scene: React.FC<{ tex: Tex; t: number }> = ({ tex, t }) => {
  const id = shot(t);
  if (id === 'board') {
    const m = stepOn(t);
    const doors = E.inOut(seg(t, CU.doors, CU.doors + 0.45)) * (1 - E.inOut(seg(t, CU.shut, CU.shut + 0.35)));
    const dt = Math.max(0, t - CU.go); const x = 0.9 * dt * dt + 0.2 * dt;
    const inside = t > CU.shut + 0.3;
    const wait = Math.sin(t * 2.2) * 0.008;
    return (
      <Station tex={tex} night trainX={DOOR_AT_ZERO + x} doors={doors}>
        {!inside ? <Person {...YOU} x={m.x} z={m.z} y={m.y + (m.k <= 0 ? wait : 0)} leanX={m.leanX} squash={m.squash} turn={Math.PI} /> : null}
        {/* warm spill from the open door onto the figure's front, cold blue fill from the sky behind */}
        <pointLight position={[0.2, 1.3, -0.4]} color="#ffc98a" intensity={3.5 * doors + 0.6} distance={4} decay={1.4} />
        <pointLight position={[2.5, 2.2, 3.5]} color="#5d7fb8" intensity={2.2} distance={8} decay={1.4} />
        {/* a lamp glow close to the lens: big out-of-focus light in the foreground, as in Reel 3's street shots */}
        <Glow tex={tex} p={[2.2, 1.75, 2.6]} size={0.5} color="#ffd59a" o={0.65} />
      </Station>
    );
  }
  const scanning = id === 'scan';
  const ix = inspX(t);
  const k = seg(t, CU.inspIn, CU.inspStop);
  const ih = k > 0 && k < 1 ? hop(t, CU.inspIn, CU.inspStop, 6) : 0;
  const settle = ring(t, CU.inspStop, 0.05, 3, 6);
  const red = t >= CU.noCard;
  const up = scanning ? E.back(seg(t, CU.raise, CU.raise + 0.3)) * 0.035 : 0;
  const sl = seg(t, CU.slip, CU.land); const se = E.out(sl);
  return (
    <TrainInside tex={tex} t={t} speed={14} warm>
      {/* warm cabin light, as Reels 2-4 light the bus: ceiling strips warm, windows cold */}
      <pointLight position={[1.2, 2.25, 0.2]} color="#ffd7a1" intensity={3.2} distance={6} decay={1.5} castShadow shadow-mapSize={[1024, 1024]} shadow-radius={6} shadow-bias={-0.0006} />
      <pointLight position={[-1.6, 2.25, 0.2]} color="#ffd7a1" intensity={2.4} distance={6} decay={1.5} />
      <pointLight position={[0.6, 1.4, -1.2]} color="#4a6fb0" intensity={1.6} distance={4} decay={1.5} />
      {!scanning ? <Person {...YOU} x={0.04} z={0.66} y={0.5} scale={0.8} turn={Math.PI / 2} /> : null}
      <Person inspector wear={['scanner']} x={ix} z={scanning ? 0.42 : 0.12} y={ih * 0.16} squash={(1 - ih) * 0.05 * (k < 1 ? 1 : 0) + settle} turn={-Math.PI / 2 + (scanning ? 0.35 : 0)} lean={k < 1 ? 0.12 : 0} />
      <group position={[0.36, 1.13 + up + (scanning ? 0.025 : 0) - E.in(seg(t, CU.slip - 0.1, CU.land)) * 0.3, scanning ? 0.55 : 0.6]} rotation={[0, -Math.PI / 2 + 0.08, 0]}>
        <group rotation={[scanning ? 0.05 : -0.12, 0, drift(t, 9, 0.012)]}><Phone screen={red ? tex.noCard : tex.phone.card1} glow={1.35} /></group>
      </group>
      <Glow tex={tex} p={[0.33, 1.15, 0.6]} size={0.32} color={red ? '#ff4a3a' : '#9fd8ff'} o={red ? 0.12 + pulse(t, CU.noCard, 0.6) * 0.25 : 0.1} />
      {red ? <pointLight position={[0.2, 1.2, 0.6]} color={C.lose} intensity={(0.6 + pulse(t, CU.noCard, 0.6) * 2) * (1 - 0.85 * seg(t, CU.slip, CU.land))} distance={2.5} decay={1.5} /> : null}
      {scanning && t > CU.slip ? <pointLight position={[0.15, 1.5, 0.7]} color="#fff1dc" intensity={0.55 * seg(t, CU.slip, CU.land)} distance={1.5} decay={1.5} /> : null}
      {/* the slip: handed over from the inspector, flies at you and lands in front of the phone */}
      {scanning && sl > 0 ? (
        <Card map={tex.slip} w={0.12} h={0.168} thick={0.002} emissive={0.0}
          p={lerp3([1.25, 1.36, 0.42], [0.44, 1.215, 0.545], se)}
          r={[lerp(0.6, 0.06, se) + ring(t, CU.land, 0.05, 8, 9), -Math.PI / 2 + lerp(0.9, 0.05, se), lerp(-0.7, -0.05, se)]} />
      ) : null}
    </TrainInside>
  );
};

const Preload: React.FC = () => (
  <group position={[0, -500, 0]} visible={false}><Person /><Person inspector /><RailCar kind="train" /><RailCar kind="train" mid /><Platform /></group>
);

const Post: React.FC<{ t: number }> = ({ t }) => {
  const c = cam(t);
  const target = React.useMemo(() => new THREE.Vector3(), []);
  target.set(...c.focus);
  return (
    <EffectComposer multisampling={4} enableNormalPass={false}>
      <N8AO aoRadius={0.35} distanceFalloff={0.8} intensity={2.2} quality="medium" halfRes />
      <DepthOfField target={target} focalLength={0.045} bokehScale={c.bokeh} height={960} />
      <Bloom intensity={0.6} luminanceThreshold={0.85} luminanceSmoothing={0.25} mipmapBlur radius={0.7} />
      <ToneMapping mode={ToneMappingMode.ACES_FILMIC} />
      <Vignette offset={0.32} darkness={0.55} />
    </EffectComposer>
  );
};

/* ---------------------------------------------------------------- flat layer: captions (placeholders) and grade */
const SHADOW = '0 2px 0 rgba(3,7,12,.7), 0 6px 26px rgba(3,7,12,.95), 0 0 70px rgba(3,7,12,.7)';
const LINES: { s: number; e: number; words: [string, string?][] }[] = [
  { s: 0.0, e: 2.65, words: [['Du'], ['stiger'], ['på'], ['toget'], ['kl.'], ['7.40.', C.signal]] },
  { s: 2.75, e: 5.15, words: [['Så'], ['kommer'], ['kontrollen.']] },
  { s: 5.3, e: 6.65, words: [['Dit'], ['ungdomskort'], ['er'], ['udløbet.', '#ff7a6b']] },
  { s: 6.75, e: 8.0, words: [['1.000', C.signal], ['kr.', C.signal], ['i'], ['kontrolafgift.']] },
];
const Captions: React.FC<{ t: number }> = ({ t }) => {
  const line = LINES.find((l) => t >= l.s && t < l.e);
  if (!line) return null;
  const step = Math.min(0.22, (line.e - line.s - 0.4) / line.words.length);
  const o = clamp((line.e - t) / 0.1);
  return (
    <div style={{ position: 'absolute', left: 76, top: 322, width: 930, fontWeight: 800, fontStretch: '106%', lineHeight: 1.1, letterSpacing: '-.018em', textShadow: SHADOW, fontSize: 74, opacity: o }}>
      {line.words.map(([w, col], n) => {
        const k = line.s === 0 ? 1 : seg(t, line.s + n * step - 0.04, line.s + n * step + 0.05);
        return <span key={n} style={{ display: 'inline-block', opacity: k, translate: `0 ${(1 - E.out(k)) * 14}px`, color: col ?? '#fff', marginRight: '0.24em' }}>{w}</span>;
      })}
    </div>
  );
};
const Flat: React.FC<{ t: number; grain: string }> = ({ t, grain }) => {
  const f = Math.round(t * LT.fps);
  return (
    <AbsoluteFill style={{ fontFamily: 'Archivo', color: '#fff' }}>
      <div style={{ position: 'absolute', inset: 0, background: 'linear-gradient(to bottom, rgba(5,9,13,.8) 0%, rgba(5,9,13,.5) 20%, rgba(5,9,13,0) 34%)' }} />
      <div style={{ position: 'absolute', inset: -64, backgroundImage: `url(${grain})`, backgroundSize: '256px 256px', backgroundPosition: `${Math.floor((f * 37) % 256)}px ${Math.floor((f * 91) % 256)}px`, opacity: 0.05, mixBlendMode: 'overlay' }} />
      {t < 2.9 ? (
        <div style={{ position: 'absolute', left: 76, top: 252, opacity: 1 - seg(t, 2.6, 2.9) }}>
          <div style={{ display: 'inline-block', fontSize: 29, fontWeight: 750 as any, letterSpacing: '.14em', textTransform: 'uppercase', color: '#11161b', background: C.signal, padding: '8px 16px 7px', borderRadius: 6 }}>Ægte sag fra Ankenævnet</div>
        </div>
      ) : null}
      <Captions t={t} />
    </AbsoluteFill>
  );
};

export const LookTest: React.FC<{ post?: boolean }> = ({ post = true }) => {
  const [tex, setTex] = React.useState<Tex | null>(null);
  const [grain, setGrain] = React.useState('');
  const [handle] = React.useState(() => delayRender('font and textures'));
  React.useEffect(() => {
    loadFont({ family: 'Archivo', url: staticFile('fonts/archivo.woff2'), weight: '100 900', stretch: '62% 125%' })
      .then(() => Promise.all([600, 700, 800, 900].map((w) => document.fonts.load(`${w} 40px Archivo`, 'KONTROLAFGIFT 1.000 kr. æøå ✓ ØÅ'))))
      .then(() => { setTex(makeTextures()); setGrain(makeGrain()); continueRender(handle); });
  }, [handle]);
  const t = useCurrentFrame() / LT.fps;
  if (!tex) return <AbsoluteFill style={{ background: '#06090c' }} />;
  return (
    <AbsoluteFill style={{ background: '#06090c' }}>
      <ThreeCanvas width={1080} height={1920} shadows={{ type: THREE.PCFSoftShadowMap }} camera={{ fov: 30, position: [0, 2, 6] }} gl={{ antialias: !post }}
        onCreated={({ gl }) => { gl.toneMapping = post ? THREE.NoToneMapping : THREE.ACESFilmicToneMapping; gl.toneMappingExposure = 1.18; }}>
        <CamRig t={t} />
        <Preload />
        <Scene tex={tex} t={t} />
        {post ? <Post t={t} /> : null}
      </ThreeCanvas>
      <Flat t={t} grain={grain} />
    </AbsoluteFill>
  );
};
