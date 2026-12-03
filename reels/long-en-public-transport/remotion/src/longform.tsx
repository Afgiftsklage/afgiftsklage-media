/* Shared parts for the long-form videos (English + Danish), built to the Reel 16/17 standard.
   Copy of this file: pipeline3d/longform/longform.tsx. It needs the kit (kit.tsx: Person, Phone) and lib helpers.

   walk()        figures follow waypoints (to the door, step in, turn), heading follows the path, hop + squash + lean.
   PhoneClose    the Reel 17 phone shot: the camera sits just behind her head, the phone is in her hand and faces HER
                 eyes, a thumb at its edge. Replaces the floating phone.
   TicketMachine a detailed machine: screen, keypad, card reader, coin slot, printer slot; a ticket prints out of the
                 slot (print 0..1) and can be taken (take 0..1). */
import React from 'react';
import * as THREE from 'three';
import { useThree } from '@react-three/fiber';
import { C, E, clamp, hop, lerp, seg } from './lib';

/* ------------------------------------------------------------------ walking
   pts: [x, z] or [x, z, groundY]. speed in m/s (a calm walk is about 1.3 for these figures). One hop per ~0.42 m.
   Returns what Person/Tourist need. Before t0 the figure stands at pts[0] facing `face0` (or the first direction);
   after the walk it turns to `face1` (or keeps the last direction) over 0.45 s. */
export type WP = [number, number] | [number, number, number];
const angLerp = (a: number, b: number, k: number) => { let d = ((b - a + Math.PI) % (2 * Math.PI) + 2 * Math.PI) % (2 * Math.PI) - Math.PI; return a + d * k; };
export const walk = (t: number, t0: number, pts: WP[], o: { speed?: number; face0?: number; face1?: number; hopH?: number } = {}) => {
  const speed = o.speed ?? 1.3; const segs: number[] = [];
  for (let i = 1; i < pts.length; i++) segs.push(Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
  const total = segs.reduce((a, b) => a + b, 0) || 1e-6; const dur = total / speed + 0.25; const t1 = t0 + dur;
  const k = seg(t, t0, t1); const e = E.inOut(k);
  const at = (d: number) => {
    d = clamp(d, 0, total); let i = 0; while (i < segs.length - 1 && d > segs[i]) { d -= segs[i]; i++; }
    const f = segs[i] ? d / segs[i] : 0; const a = pts[i], b = pts[i + 1];
    return { x: lerp(a[0], b[0], f), z: lerp(a[1], b[1], f), g: lerp(a[2] ?? 0, b[2] ?? 0, f) };
  };
  const d = e * total; const p = at(d);
  const head = (d0: number) => { const a = at(d0 - 0.18), b = at(d0 + 0.18); return Math.atan2(b.x - a.x, b.z - a.z); };
  const first = Math.atan2(pts[1][0] - pts[0][0], pts[1][1] - pts[0][1]);
  const last = Math.atan2(pts[pts.length - 1][0] - pts[pts.length - 2][0], pts[pts.length - 1][1] - pts[pts.length - 2][1]);
  let turn: number;
  if (k <= 0) turn = angLerp(o.face0 ?? first, first, E.inOut(seg(t, t0 - 0.35, t0)));
  else if (k >= 1) turn = angLerp(last, o.face1 ?? last, E.inOut(seg(t, t1, t1 + 0.45)));
  else turn = head(d);
  const n = Math.max(2, Math.round(total / 0.42)); const moving = k > 0 && k < 1;
  const h = moving ? hop(t, t0, t1, n) : 0;
  return { x: p.x, z: p.z, ground: p.g, y: p.g + h * (o.hopH ?? 0.16), hopY: h * (o.hopH ?? 0.16), squash: moving ? (1 - h) * 0.07 : 0, leanX: moving ? -0.12 : 0, turn, k, t1, moving };
};
/* the usual door paths. Metro/train: doors at x = doorX, platform edge at z = 0, car floor 6 cm up.
   Bus (front door): from the pavement onto the step and in. */
export const metroIn = (from: [number, number], doorX: number, inside: [number, number] = [doorX + 0.5, -1.35]): WP[] =>
  [[from[0], from[1], 0], [doorX + (from[0] - doorX) * 0.15, 0.95, 0], [doorX, 0.25, 0], [doorX, -0.45, 0.06], [inside[0], inside[1], 0.06]];
export const metroOut = (doorX: number, to: [number, number], inside: [number, number] = [doorX + 0.5, -1.35]): WP[] =>
  [[inside[0], inside[1], 0.06], [doorX, -0.45, 0.06], [doorX, 0.25, 0], [doorX + (to[0] - doorX) * 0.15, 0.95, 0], [to[0], to[1], 0]];
export const busIn = (from: [number, number], doorX = 4.15): WP[] =>
  [[from[0], from[1], 0.14], [doorX + 0.05, 1.75, 0.14], [doorX, 1.2, 0.4], [doorX - 0.6, 0.45, 0.4]];

/* ------------------------------------------------------------------ the phone close-up (Reel 17 style)
   who = where the traveller stands and faces ({x, z, turn, ground}). up 0..1 raises the phone into view; the camera
   CUTS to the close-up while up > 0 (no swoop through the set). The phone faces her eyes, so it reads as hers. */
export const PHONE_SCALE = 2.1;
type Who = { x: number; z: number; turn: number; ground?: number };
export const closeCam = (w: Who, side = 1) => {
  const fw = new THREE.Vector3(Math.sin(w.turn), 0, Math.cos(w.turn)); const rt = new THREE.Vector3(-fw.z, 0, fw.x).multiplyScalar(side);
  const head = new THREE.Vector3(w.x, (w.ground ?? 0) + 1.3, w.z);
  const eye = head.clone().addScaledVector(rt, 0.4).addScaledVector(fw, -0.12).add(new THREE.Vector3(0, 0.2, 0));
  const phone = head.clone().addScaledVector(fw, 0.55).addScaledVector(rt, 0.16).add(new THREE.Vector3(0, -0.22, 0));
  const aim = phone.clone().addScaledVector(fw, 0.12).addScaledVector(rt, -0.06).add(new THREE.Vector3(0, -0.07, 0));
  return { fw, rt, head, eye, phone, aim };
};
export const PhoneClose: React.FC<{ who: Who; up: number; t: number; children: React.ReactNode; side?: number; color?: string; tap?: number }> = ({ who, up, t, children, side = 1, color = C.you, tap = 0 }) => {
  const camera = useThree((s) => s.camera) as THREE.PerspectiveCamera;
  const on = up > 0.001; const g = closeCam(who, side);
  const raise = (1 - E.out(clamp(up))) * 0.22;                       // the phone comes up into view after the cut
  const sway = new THREE.Vector3(Math.sin(t * 1.3) * 0.004, Math.sin(t * 1.7 + 1) * 0.004 - raise + tap * -0.006, 0);
  const pos = g.phone.clone().add(sway);
  React.useLayoutEffect(() => {
    if (!on) return;
    camera.position.copy(g.eye); camera.up.set(0, 1, 0); camera.lookAt(g.aim);
    camera.rotateZ(Math.sin(t * 0.7) * 0.004);
    camera.fov = 34; camera.updateProjectionMatrix(); camera.updateMatrixWorld();
  });
  if (!on) return null;
  /* the phone faces her eyes: look from the phone towards the head, then turn it a touch towards the lens so the
     screen stays readable. */
  const target = g.head.clone().lerp(g.eye, 0.35);
  const m = new THREE.Matrix4().lookAt(target, pos, new THREE.Vector3(0, 1, 0)); const q = new THREE.Quaternion().setFromRotationMatrix(m);
  const skin = <meshStandardMaterial color={color} roughness={0.55} />;
  const s = PHONE_SCALE; const down = new THREE.Vector3(0, -1, 0).applyQuaternion(q); const right = new THREE.Vector3(1, 0, 0).applyQuaternion(q); const back = new THREE.Vector3(0, 0, -1).applyQuaternion(q);
  const fist = pos.clone().addScaledVector(down, 0.06 * s).addScaledVector(back, 0.035).addScaledVector(right, 0.01);
  const thumb = pos.clone().addScaledVector(down, 0.052 * s).addScaledVector(right, -0.032 * s).addScaledVector(back, -0.012);
  const shoulder = new THREE.Vector3(who.x, (who.ground ?? 0) + 0.92, who.z).addScaledVector(g.rt, 0.22).addScaledVector(g.fw, 0.1);
  const mid = shoulder.clone().add(fist).multiplyScalar(0.5); const len = shoulder.distanceTo(fist);
  const aq = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), fist.clone().sub(shoulder).normalize());
  return (
    <>
      <mesh position={mid} quaternion={aq}><capsuleGeometry args={[0.055, len, 6, 14]} />{skin}</mesh>
      <mesh position={fist} scale={[1.1, 0.8, 0.9]} quaternion={q}><sphereGeometry args={[0.07, 18, 14]} />{skin}</mesh>
      <mesh position={thumb} quaternion={q} rotation-z={0.9}><capsuleGeometry args={[0.019, 0.035, 4, 10]} />{skin}</mesh>
      <group position={pos} quaternion={q}><group scale={s}>{children}</group></group>
      <pointLight position={pos.clone().addScaledVector(back, -0.25)} intensity={0.35} distance={1.2} color="#e8f4ff" />
    </>
  );
};

/* ------------------------------------------------------------------ the ticket machine
   Front = +Z, stands on y = 0. print 0..1: the ticket slides out of the slot; take 0..1: it leaves the slot upwards
   (hand it to a figure by drawing your own ticket after take = 1). active: the screen brightens, a key blinks. */
const canvasTex = (w: number, h: number, draw: (g: CanvasRenderingContext2D) => void) => {
  const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d')!);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
};
let TEX: Record<string, THREE.Texture> | null = null;
const machineTex = () => TEX ??= {
  screen: canvasTex(480, 360, (g) => {
    g.fillStyle = '#0d2a33'; g.fillRect(0, 0, 480, 360);
    g.fillStyle = '#1fb5a4'; g.fillRect(0, 0, 480, 56); g.fillStyle = '#04161b'; g.font = '800 30px Archivo, sans-serif'; g.fillText('TICKETS', 22, 39);
    const rows = [['Single ticket', '1 adult'], ['Day pass', '24 hours'], ['City Pass', 'zones 1-4']];
    rows.forEach(([a, b], i) => { const y = 78 + i * 88; g.fillStyle = i === 0 ? '#f6c419' : '#173f4a'; g.beginPath(); g.roundRect(20, y, 440, 72, 12); g.fill();
      g.fillStyle = i === 0 ? '#11161b' : '#e8f4f6'; g.font = '800 30px Archivo, sans-serif'; g.fillText(a, 40, y + 34); g.font = '600 22px Archivo, sans-serif'; g.fillText(b, 40, y + 60); });
  }),
  ticket: canvasTex(512, 280, (g) => {
    g.fillStyle = '#fbf8f0'; g.fillRect(0, 0, 512, 280); g.fillStyle = '#1fb5a4'; g.fillRect(0, 0, 512, 44);
    g.fillStyle = '#04161b'; g.font = '800 26px Archivo, sans-serif'; g.fillText('TICKET  ·  1 ADULT', 18, 31);
    g.fillStyle = '#11161b'; g.font = '900 54px Archivo, sans-serif'; g.fillText('2 zones', 18, 112);
    g.font = '600 24px Archivo, sans-serif'; g.fillStyle = '#4b5560'; g.fillText('Valid 75 min from print', 18, 152); g.fillText('Valid for one person', 18, 184);
    for (let i = 0; i < 9; i++) for (let j = 0; j < 9; j++) if ((i * 7 + j * 13 + i * j) % 3) { g.fillStyle = '#11161b'; g.fillRect(380 + i * 12, 70 + j * 12, 11, 11); }
    g.strokeStyle = '#c9c2b2'; g.setLineDash([6, 6]); g.lineWidth = 2; g.strokeRect(6, 6, 500, 268);
  }),
  logo: canvasTex(256, 64, (g) => { g.fillStyle = '#f6c419'; g.fillRect(0, 0, 256, 64); g.fillStyle = '#11161b'; g.font = '900 40px Archivo, sans-serif'; g.fillText('TICKETS', 34, 46); }),
};
export const TicketMachine: React.FC<{ p: [number, number, number]; turn?: number; print?: number; take?: number; active?: number; t?: number }> = ({ p, turn = 0, print = 0, take = 0, active = 0, t = 0 }) => {
  const X = machineTex(); const body = '#20606c', dark = '#0c1e23', steel = '#9aa7ad';
  const blink = active > 0 ? 0.5 + 0.5 * Math.sin(t * 12) : 0;
  const out = E.out(clamp(print)) * 0.17; const lift = E.inOut(clamp(take));
  return (
    <group position={p} rotation={[0, turn, 0]}>
      {/* plinth, body with bevelled front, roof with sign light */}
      <mesh position={[0, 0.06, 0]} castShadow receiveShadow><boxGeometry args={[1.0, 0.12, 0.62]} /><meshStandardMaterial color="#2b3236" roughness={0.7} metalness={0.3} /></mesh>
      <mesh position={[0, 1.02, -0.02]} castShadow receiveShadow><boxGeometry args={[0.92, 1.8, 0.5]} /><meshStandardMaterial color={body} roughness={0.42} metalness={0.25} /></mesh>
      <mesh position={[0, 1.02, 0.235]} castShadow><boxGeometry args={[0.82, 1.7, 0.03]} /><meshStandardMaterial color="#26717f" roughness={0.38} metalness={0.25} /></mesh>
      <mesh position={[0.47, 1.02, 0]} castShadow><boxGeometry args={[0.04, 1.84, 0.56]} /><meshStandardMaterial color={steel} roughness={0.3} metalness={0.8} /></mesh>
      <mesh position={[-0.47, 1.02, 0]} castShadow><boxGeometry args={[0.04, 1.84, 0.56]} /><meshStandardMaterial color={steel} roughness={0.3} metalness={0.8} /></mesh>
      <mesh position={[0, 2.0, 0.02]} castShadow><boxGeometry args={[1.02, 0.2, 0.62]} /><meshStandardMaterial color="#163f48" roughness={0.5} /></mesh>
      <mesh position={[0, 2.0, 0.335]}><planeGeometry args={[0.7, 0.15]} /><meshBasicMaterial map={X.logo} toneMapped={false} /></mesh>
      {/* the screen in a hood */}
      <mesh position={[0, 1.42, 0.27]}><boxGeometry args={[0.66, 0.52, 0.05]} /><meshStandardMaterial color={dark} roughness={0.4} /></mesh>
      <mesh position={[0, 1.42, 0.297]}><planeGeometry args={[0.58, 0.435]} /><meshBasicMaterial map={X.screen} toneMapped={false} color={new THREE.Color().setScalar(0.85 + 0.15 * active)} /></mesh>
      <mesh position={[0, 1.71, 0.3]} rotation={[0.5, 0, 0]}><boxGeometry args={[0.72, 0.04, 0.14]} /><meshStandardMaterial color={dark} roughness={0.5} /></mesh>
      {/* keypad, card reader with green ring, coin slot */}
      <group position={[-0.17, 1.05, 0.255]} rotation={[-0.35, 0, 0]}>
        <mesh><boxGeometry args={[0.3, 0.24, 0.03]} /><meshStandardMaterial color={dark} roughness={0.5} /></mesh>
        {Array.from({ length: 12 }, (_, i) => (
          <mesh key={i} position={[-0.09 + (i % 3) * 0.09, 0.08 - Math.floor(i / 3) * 0.055, 0.018]}><boxGeometry args={[0.07, 0.04, 0.012]} />
            <meshStandardMaterial color={i === 11 ? C.win : steel} roughness={0.35} metalness={0.6} emissive={i === 11 ? C.win : '#000'} emissiveIntensity={i === 11 ? 0.3 + blink * 0.9 : 0} /></mesh>))}
      </group>
      <group position={[0.2, 1.06, 0.26]}>
        <mesh><boxGeometry args={[0.22, 0.24, 0.05]} /><meshStandardMaterial color="#0f2328" roughness={0.4} /></mesh>
        <mesh position={[0, 0.02, 0.027]}><circleGeometry args={[0.065, 32]} /><meshStandardMaterial color="#123" emissive="#35c27a" emissiveIntensity={0.25 + active * 0.8} /></mesh>
        <mesh position={[0, 0.02, 0.028]}><ringGeometry args={[0.055, 0.066, 32]} /><meshBasicMaterial color="#5ff0a6" toneMapped={false} /></mesh>
        <mesh position={[0, -0.09, 0.027]}><boxGeometry args={[0.1, 0.012, 0.004]} /><meshBasicMaterial color="#000" /></mesh>
      </group>
      {/* the printer slot with a warm light, and the ticket coming out of it */}
      <group position={[0, 0.74, 0.262]}>
        <mesh><boxGeometry args={[0.5, 0.16, 0.06]} /><meshStandardMaterial color="#081215" roughness={0.6} /></mesh>
        <mesh position={[0, 0, 0.031]}><planeGeometry args={[0.36, 0.035]} /><meshBasicMaterial color={C.amber} toneMapped={false} transparent opacity={0.35 + 0.65 * Math.max(clamp(print * 3), blink * 0.6)} /></mesh>
        {print > 0 ? (
          <group position={[0, lerp(0, 0.5, lift), lerp(0.02, 0.25, lift)]} rotation={[lerp(-Math.PI / 2 + 0.25, -0.35, lift), 0, lerp(0, 0.12, lift)]}>
            <mesh position={[0, out / 2 + (1 - clamp(print * 4)) * 0.0, 0]} rotation={[0, 0, 0]}>
              <planeGeometry args={[0.3, Math.max(0.001, out)]} />
              <meshStandardMaterial map={X.ticket} side={THREE.DoubleSide} roughness={0.7} toneMapped={false}
                onUpdate={(m: THREE.MeshStandardMaterial) => { if (m.map) { m.map.repeat.set(1, Math.max(0.01, out / 0.17)); m.map.offset.set(0, 1 - Math.max(0.01, out / 0.17)); } }} />
            </mesh>
          </group>
        ) : null}
      </group>
      <pointLight position={[0, 0.8, 0.55]} intensity={clamp(print * 3) * 1.2 + blink * 0.4} distance={1.6} color={C.amber} />
    </group>
  );
};
