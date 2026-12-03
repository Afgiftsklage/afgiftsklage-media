/* The story: 13 shots on five sets (the dark desk, the street with the bus stop, the driver's cab, inside the second
   bus, the board's table). Dark and daylight take turns: the stake, the 25 days and the vote are told in the dark with
   glow; the trip is daylight (the case is 30 June 2025, 14:13 to 14:42).
   Each shot is a camera (camAt) and what the actors do at time t.
   Times come from timeline.json (tools/timeline.py); nothing here has a number of seconds that the voice decides. */
import React from 'react';
import * as THREE from 'three';
import { useThree } from '@react-three/fiber';
import { useCurrentFrame } from 'remotion';
import { C, CUE, E, FPS, S, clamp, drift, hop, lerp, lerp3, pulse, ring, seg, shotAt } from './lib';
import { BUS, Bus, Card, Coin, Decal, Desk, Glow, MACHINE, PANEL_X, Panel, Pawn, SLOT, Street, TRAY, TicketMachine, WALK_Y } from './parts';
import { Person } from './kit';
import type { Tex } from './tex';

type V3 = [number, number, number];
export type CamState = { p: V3; l: V3; fov: number; roll: number };
const mix = (a: CamState, b: CamState, k: number): CamState => ({ p: lerp3(a.p, b.p, k), l: lerp3(a.l, b.l, k), fov: lerp(a.fov, b.fov, k), roll: lerp(a.roll, b.roll, k) });
const cs = (p: V3, l: V3, fov = 30, roll = 0): CamState => ({ p, l, fov, roll });

/* sizes of the paper things (metres) */
export const SLIP = { w: 0.18, h: 0.252 };
export const TICKET = { w: 0.07, h: 0.1267 };
/* the desk: slip on the left, the ticket on the right, both readable from above on frame 0 */
export const DESK_SLIP: V3 = [-0.075, 0.004, 0.035], DESK_TICKET: V3 = [0.105, 0.006, 0.05];

/* straight at the bus stop: the front door in the middle, the figure on the pavement below it.
   Used for boarding, the change, the empty stop and the last shot: same place, other moments. */
const STOP_A = cs([2.6, 1.62, 14.8], [0.3, 3.62, 0], 34), STOP_B = cs([2.1, 1.6, 13.9], [0.3, 3.55, 0], 34);
const HOOK = [cs([0.0, 1.62, 0.36], [0.01, 0, -0.06], 30, 0.01), cs([0.01, 1.52, 0.33], [0.015, 0, -0.055], 30, 0)];
/* the cab: from the aisle just behind the door, looking forward and left at the machine, the tray and the driver */
const CAB_A = cs([0.3, 1.92, 0.95], [0.2, 1.1, -1.5], 38), CAB_B = cs([0.28, 1.88, 0.78], [0.2, 1.1, -1.5], 38);
/* the ticket coming out of the slot, close */
const MACH_A = cs([SLOT.x - 0.05, SLOT.y + 0.42, SLOT.z + 0.36], [SLOT.x, SLOT.y - 0.03, SLOT.z + 0.07], 30), MACH_B = cs([SLOT.x - 0.04, SLOT.y + 0.37, SLOT.z + 0.31], [SLOT.x, SLOT.y - 0.03, SLOT.z + 0.07], 30);
/* inside the second bus: down the aisle towards the front door (world coords with the bus at x = 0) */
const AISLE_A = cs([-6.6, 1.78, -1.55], [0.2, 1.0, -1.15], 36), AISLE_B = cs([-6.2, 1.76, -1.55], [0.2, 1.0, -1.15], 36);
const YOU2: V3 = [-3.9, BUS.floor, -0.5];                  // where you stand in the second bus
/* the ticket held up to the inspector */
const HOLD: V3 = [YOU2[0] + 0.45, 1.45, YOU2[2] - 0.32];
const SHOW_A = cs([-4.35, 1.72, -0.2], [-2.15, 1.3, -1.4], 34), SHOW_B = cs([-4.22, 1.71, -0.27], [-2.15, 1.3, -1.4], 34);
const PANEL_A = cs([4.9, 2.1, 3.0], [0.0, 0.9, -0.3], 32), PANEL_B = cs([4.65, 2.05, 2.85], [0.0, 0.9, -0.3], 32);

/* ---------------------------------------------------------------- camera per shot */
export const camAt = (t: number): CamState => {
  const sh = shotAt(t); const k = seg(t, sh.start, sh.end); let c: CamState;
  switch (sh.id) {
    case 'hook': {
      /* the stake, in the dark: slip and ticket on the desk. On "billet" the camera leans in over the ticket. */
      const lean = E.inOut(seg(t, CUE.ticketUp - 0.1, CUE.ticketUp + 0.7));
      c = mix(HOOK[0], HOOK[1], E.out(seg(t, 0, CUE.ticketUp)));
      c = mix(c, cs([DESK_TICKET[0] + 0.0, 0.62, DESK_TICKET[2] + 0.16], [DESK_TICKET[0], 0.0, DESK_TICKET[2] - 0.02], 30, 0.02), lean * 0.9);
      const sk = ring(t, CUE.hit, 0.01, 11, 10); c.p[1] += sk; c.roll += sk * 1.2;
      const w = E.in(seg(t, CUE.rewind, sh.end));               // the rewind: the camera is pulled up and away, into daylight
      c.p[1] += w * 1.2; c.p[2] += w * 0.35; c.roll -= w * 0.5; break;
    }
    case 'board': {
      c = mix(STOP_A, STOP_B, E.out(k));
      const w = 1 - E.out5(seg(t, sh.start, sh.start + 0.4));   // ...and lands here
      c.p[0] += w * 2.2; c.p[2] += w * 4; c.roll += w * 0.25; break;
    }
    case 'driver': c = mix(CAB_A, CAB_B, E.out(k)); c.p[1] += ring(t, CUE.coins + 0.18, 0.004, 10, 12); break;
    case 'ticket': c = mix(MACH_A, MACH_B, E.out(k)); break;
    case 'change': c = mix(cs([3.4, 1.7, 15.2], [1.2, 3.4, 0], 34), cs([3.0, 1.66, 14.4], [1.8, 3.4, 0], 34), E.inOut(k)); break;
    case 'check': c = mix(AISLE_A, AISLE_B, E.out(k)); break;
    case 'adult': {
      c = mix(SHOW_A, SHOW_B, E.out(k));
      const sk = ring(t, CUE.red, 0.006, 10, 10) + ring(t, CUE.slip + 0.25, 0.008, 11, 11); c.p[1] += sk; c.roll += sk; break;
    }
    case 'late': c = mix(cs([0.0, 1.5, 0.9], [0.02, 0, -0.32], 30, -0.01), cs([0.0, 1.42, 0.86], [0.02, 0, -0.3], 30, 0.0), E.out(k)); break;
    case 'gone': c = mix(cs([-1.4, 1.62, 14.4], [-0.8, 3.4, 0], 34), cs([-0.6, 1.6, 13.8], [1.6, 3.4, 0], 34), E.inOut(k)); break;
    case 'naevn': c = mix(PANEL_A, PANEL_B, E.out(k)); break;
    case 'vote': {
      c = mix(PANEL_B, cs([4.4, 2.0, 2.65], [0.05, 0.9, -0.3], 32), E.out(k));
      const sk = ring(t, CUE.stamp, 0.03, 10, 9); c.p[1] += sk; c.roll += sk * 0.6; break;
    }
    case 'tip': c = mix(CAB_B, cs([-0.9, 1.7, -0.12], [0.28, 1.05, -1.15], 34), E.out(k)); break;
    default: c = mix(STOP_B, cs([3.2, 1.6, 13.6], [2.4, 3.55, 0], 34), E.inOut(k));   // 'send'
  }
  const small = sh.id === 'hook' || sh.id === 'late' || sh.id === 'ticket';
  const a = small ? 0.0018 : sh.id === 'driver' || sh.id === 'tip' || sh.id === 'adult' ? 0.004 : 0.012;   // hand-held life, scaled to the size of the set
  c.p = [c.p[0] + drift(t, 1, a), c.p[1] + drift(t, 2, a * 0.7), c.p[2] + drift(t, 3, a)];
  c.roll += drift(t, 4, 0.003);
  return c;
};
const applyCam = (cam: THREE.PerspectiveCamera, c: CamState) => {
  cam.position.set(...c.p); cam.up.set(0, 1, 0); cam.lookAt(...c.l); cam.rotateZ(c.roll);
  cam.fov = c.fov; cam.near = 0.02; cam.far = 160; cam.updateProjectionMatrix(); cam.updateMatrixWorld();
};
/* where a point in the scene lands on the 1080 x 1920 frame: lets the text sit on 3D things with no tracking step */
const pc = new THREE.PerspectiveCamera(30, 1080 / 1920, 0.02, 160);
export const project = (w: V3, t: number): [number, number] => {
  applyCam(pc, camAt(t));
  const v = new THREE.Vector3(...w).project(pc);
  return [(v.x * 0.5 + 0.5) * 1080, (1 - (v.y * 0.5 + 0.5)) * 1920];
};
const Cam: React.FC<{ t: number }> = ({ t }) => {
  const camera = useThree((s) => s.camera) as THREE.PerspectiveCamera;
  React.useLayoutEffect(() => { applyCam(camera, camAt(t)); });
  return null;
};

/* ---------------------------------------------------------------- stepping onto / off the bus
   from the pavement to the kerb, up into the doorway, then inside. go = when the first hop starts. */
const stepOn = (t: number, go: number, from: [number, number], dur = 0.75) => {
  const k = seg(t, go, go + dur); const e = E.inOut(k);
  const pts: [number, number, number][] = [[from[0], WALK_Y, from[1]], [0.05, WALK_Y, 0.85], [0, BUS.floor, -0.5], [-0.3, BUS.floor, -1.2]];
  const cut = [0, 0.45, 0.8, 1]; let n = 0; while (n < 2 && e > cut[n + 1]) n++;
  const f = (e - cut[n]) / (cut[n + 1] - cut[n]);
  const h = k > 0 && k < 1 ? hop(t, go, go + dur, 3) : 0;
  return { x: lerp(pts[n][0], pts[n + 1][0], f), y: lerp(pts[n][1], pts[n + 1][1], f) + h * 0.2, z: lerp(pts[n][2], pts[n + 1][2], f), squash: k > 0 && k < 1 ? (1 - h) * 0.07 : 0, leanX: k > 0 && k < 1 ? -0.14 : 0, k };
};
const busX = (t: number, go: number) => { const dt = Math.max(0, t - go); return 1.7 * dt * dt + 0.3 * dt; };

/* ---------------------------------------------------------------- the street shots */
const StreetShots: React.FC<{ tex: Tex; t: number; id: string }> = ({ tex, t, id }) => {
  if (id === 'board') {
    const m = stepOn(t, CUE.hopOn - 0.3, [0.4, 1.45]);
    const wait = Math.sin(t * 2.2) * 0.008;
    return (
      <Street tex={tex} stopX={0}>
        <Bus tex={tex} x={0} sign={tex.sign} open={1} inside={m.k >= 0.8 ? <Pawn x={m.x} z={m.z} y={m.y} color={C.you} leanX={m.leanX} squash={m.squash} /> : null} />
        {m.k < 0.8 ? <Pawn x={m.x} z={m.z} y={m.y + (m.k <= 0 ? wait : 0)} color={C.you} leanX={m.leanX} squash={m.squash} /> : null}
      </Street>
    );
  }
  if (id === 'change') {
    /* you hop off the first bus; it shuts its doors and leaves. The second bus is told by the caption, not shown */
    const k = seg(t, CUE.off1, CUE.off1 + 0.45); const e = E.inOut(k); const h = k > 0 && k < 1 ? hop(t, CUE.off1, CUE.off1 + 0.45, 2) : 0;
    const you = { x: lerp(0.0, 0.7, e), z: lerp(0.2, 1.9, e), y: lerp(BUS.floor, WALK_Y, Math.min(1, e * 1.6)) + h * 0.18 };
    const open = 1 - E.inOut(seg(t, CUE.go1 - 0.3, CUE.go1 - 0.05));
    const x = busX(t, CUE.go1);
    return (
      <Street tex={tex} stopX={0}>
        <Bus tex={tex} x={x} sign={tex.sign} open={open} roll={x / 0.5} lean={-ring(t, CUE.go1, 0.006, 1.6, 3)} />
        <Pawn x={you.x} z={you.z} y={you.y} color={C.you} squash={k > 0 && k < 1 ? (1 - h) * 0.06 : 0} turn={0} />
      </Street>
    );
  }
  if (id === 'gone') {
    /* the same stop, nobody waiting: the bus (and its driver) drives off. Nobody can ask him now. */
    const x = busX(t, CUE.drive);
    return (
      <Street tex={tex} stopX={0}>
        <Bus tex={tex} x={x} sign={tex.sign} open={1 - E.inOut(seg(t, S.gone.start, S.gone.start + 0.2))} roll={x / 0.5} lean={-ring(t, CUE.drive, 0.006, 1.6, 3)} />
      </Street>
    );
  }
  /* 'send': the bookend. The same stop; you are on board with the right ticket; the bus leaves. */
  const x = busX(t, CUE.go2);
  return (
    <Street tex={tex} stopX={0}>
      <Bus tex={tex} x={x} sign={tex.sign} open={1 - E.inOut(seg(t, S.send.start + 0.02, S.send.start + 0.26))} roll={x / 0.5} lean={-ring(t, CUE.go2, 0.006, 1.6, 3)}
        inside={<Pawn x={-0.3} z={-1.2} y={BUS.floor} color={C.you} />} />
    </Street>
  );
};

/* ---------------------------------------------------------------- the cab: coins, the machine, the ticket */
const CabShots: React.FC<{ tex: Tex; t: number; id: string }> = ({ tex, t, id }) => {
  const tip = id === 'tip';
  /* the ticket: comes out of the slot towards the passenger (+Z), flat, face up; then it is taken without a look */
  const out = tip ? 1 : E.out(seg(t, CUE.print, CUE.print + 0.75));
  const taken = tip ? 0 : E.in(seg(t, CUE.pocket, CUE.pocket + 0.28));
  const L = TICKET.h;
  const tz = SLOT.z - L / 2 + out * L * 0.92 + taken * 0.5;
  const ty = SLOT.y + 0.004 + taken * 0.25;
  /* in 'tip' you hold the ticket up to read it: it rises in front of the camera, then turns from BARN to VOKSEN */
  const read = tip ? E.out(seg(t, CUE.read - 0.1, CUE.read + 0.45)) : 0;
  const swapped = tip && t >= CUE.swap;
  const flip = tip ? Math.sin(Math.PI * seg(t, CUE.swap - 0.12, CUE.swap + 0.12)) : 0;
  const camNow = camAt(t);
  const eye = new THREE.Vector3(...camNow.p); const look = new THREE.Vector3(...camNow.l).sub(eye).normalize();
  const hold = eye.clone().add(look.clone().multiplyScalar(0.34)).add(new THREE.Vector3(0, -0.03, 0));
  const tp: V3 = tip ? [lerp(SLOT.x, hold.x, read), lerp(SLOT.y + 0.02, hold.y, read), lerp(SLOT.z + 0.05, hold.z, read)] : [SLOT.x, ty, tz];
  const yaw = Math.atan2(-look.x, -look.z);
  const tr: V3 = tip ? [lerp(-Math.PI / 2, -0.12, read), lerp(0, yaw, read) + flip * 0.9, 0] : [-Math.PI / 2, 0, taken * 0.6];
  const coins = [0, 1, 2].map((i) => {
    const at = CUE.coins + i * 0.12; const k = seg(t, at - 0.22, at); if (k <= 0) return null;
    const y = TRAY.y + 0.008 + (1 - E.in(k)) * 0.35 + Math.abs(ring(t, at, 0.008, 6, 14));
    return <Coin key={i} p={[TRAY.x - 0.06 + i * 0.05, y, TRAY.z + (i - 1) * 0.03]} r={[ring(t, at, 0.3, 5, 9), i, 0]} />;
  });
  const you = tip ? { turn: 0 } : { turn: -0.2 * E.inOut(seg(t, CUE.pocket, CUE.pocket + 0.4)) };
  return (
    <Street tex={tex} stopX={0}>
      <Bus tex={tex} x={0} sign={tex.sign} open={1} inside={
        <>
          <pointLight position={[0.5, 2.25, -0.6]} color="#fff1d6" intensity={3.2} distance={3.5} decay={1.4} />
          <TicketMachine tex={tex} screen={tip && swapped ? tex.tillAdult : tex.tillChild} lit={tip || t >= CUE.print - 0.1 ? 1 : 0.35} />
          {id === 'driver' || (id === 'tip' && t < CUE.read) ? coins : null}
          {id !== 'driver' || t >= CUE.print ? <Card map={swapped ? tex.ticketAdult : tex.ticket} w={TICKET.w} h={TICKET.h} thick={0.0015} p={tp} r={tr} emissive={0.12} /> : null}
          {id === 'driver' ? <Pawn x={-0.12} z={-0.3} y={BUS.floor} color={C.you} turn={you.turn} /> : null}
          {swapped ? <pointLight position={[hold.x, hold.y + 0.1, hold.z + 0.1]} color={C.win} intensity={pulse(t, CUE.swap, 0.6) * 2} distance={1.2} decay={1.5} /> : null}
        </>
      } />
    </Street>
  );
};

/* ---------------------------------------------------------------- inside the second bus: 27 minutes later, the check */
const RideShots: React.FC<{ tex: Tex; t: number; id: string }> = ({ tex, t, id }) => {
  const speed = id === 'check' ? lerp(8, 0, E.inOut(seg(t, CUE.insp - 0.9, CUE.insp - 0.1))) : 0;   // the bus slows to the stop where the inspector gets on
  const ox = 30 + (id === 'check' ? Math.min(t, CUE.insp - 0.1) * 8 * 0.55 : CUE.insp * 4.4);
  /* the inspector: steps in at the front door, walks down the aisle to you */
  const ik = seg(t, CUE.insp, CUE.insp + 1.1); const ie = E.inOut(ik);
  const ih = ik > 0 && ik < 1 ? hop(t, CUE.insp, CUE.insp + 1.1, 4) : 0;
  const ins: V3 = id === 'check' ? [lerp(-0.1, -3.05, ie), BUS.floor + ih * 0.06, lerp(-0.6, -1.3, ie)] : [-2.15, BUS.floor, -1.4];
  void speed;
  const red = id === 'adult' && t >= CUE.red;
  const slipK = id === 'adult' ? E.out(seg(t, CUE.slip - 0.05, CUE.slip + 0.35)) : 0;
  const shock = id === 'adult' ? ring(t, CUE.red, 0.05, 7, 8) : 0;
  return (
    <Street tex={tex} ox={ox} stopX={null}>
      <Bus tex={tex} x={0} sign={tex.sign} open={id === 'check' ? E.inOut(seg(t, CUE.insp - 0.5, CUE.insp - 0.2)) : 0} inside={
        <>
          {id === 'check' ? <Pawn x={YOU2[0]} z={YOU2[2]} y={YOU2[1]} color={C.you} turn={0.9} lean={shock} /> : null}
          {ik > 0 || id === 'adult' ? <Person x={ins[0]} z={ins[2]} y={ins[1]} inspector wear={['scanner']} turn={-Math.PI / 2} /> : null}
          {id === 'adult' ? (() => {
            const cn = camAt(t); const eye = new THREE.Vector3(...cn.p); const fw = new THREE.Vector3(...cn.l).sub(eye).normalize();
            const right = new THREE.Vector3().crossVectors(fw, new THREE.Vector3(0, 1, 0)).normalize();
            const at = (d: number, dx: number, dy: number) => eye.clone().add(fw.clone().multiplyScalar(d)).add(right.clone().multiplyScalar(dx)).add(new THREE.Vector3(0, dy, 0));
            const yaw = Math.atan2(-fw.x, -fw.z);
            const up = E.out(seg(t, CUE.show - 0.1, CUE.show + 0.35));
            const tk = at(0.42, -0.03, lerp(-0.25, -0.025, up) + Math.abs(ring(t, CUE.red, 0.006, 8, 10)));
            const sl = at(0.46, lerp(0.35, 0.085, slipK), lerp(0.1, -0.09, slipK));
            return (
              <>
                <Card map={red ? tex.ticketRed : tex.ticket} w={TICKET.w} h={TICKET.h} thick={0.0015} p={[tk.x, tk.y, tk.z]} r={[0.08, yaw, 0.05]} emissive={0} />
                {red ? <Glow tex={tex} p={[tk.x + fw.x * 0.04, tk.y + 0.02, tk.z + fw.z * 0.04]} size={0.24} color={C.lose} o={0.55 * (0.75 + 0.25 * Math.sin(t * 9))} /> : null}
                {red ? <pointLight position={[tk.x + fw.x * 0.08, tk.y + 0.05, tk.z + fw.z * 0.08]} color={C.lose} intensity={0.2 + pulse(t, CUE.red, 0.5) * 0.8} distance={0.6} decay={1.5} /> : null}
                {slipK > 0 ? <Card map={tex.slip} w={SLIP.w * 0.55} h={SLIP.h * 0.55} thick={0.002} p={[sl.x, sl.y, sl.z]} r={[0.05, yaw, lerp(0.7, -0.08, slipK)]} emissive={0.1} /> : null}
                <pointLight position={[eye.x, eye.y + 0.3, eye.z]} color="#fff1d6" intensity={0.5} distance={1.5} decay={1.5} />
              </>
            );
          })() : null}
        </>
      } />
    </Street>
  );
};

/* ---------------------------------------------------------------- the dark desk */
const HookShots: React.FC<{ tex: Tex; t: number; id: string }> = ({ tex, t, id }) => {
  const hit = pulse(t, CUE.hit, 0.6);
  const breathe = 0.86 + 0.14 * Math.sin(t * 2.4);
  const warm = id === 'hook' ? seg(t, CUE.ticketUp - 0.1, CUE.ticketUp + 0.4) : 1;
  return (
    <Desk tex={tex} red={hit * 1.4 + (id === 'late' ? 0.4 : 0)} lamp={12}>
      <Card map={tex.slip} w={SLIP.w * 1.15} h={SLIP.h * 1.15} thick={0.003} p={DESK_SLIP} r={[-Math.PI / 2, 0, -0.06]} emissive={0.07} />
      <Card map={tex.ticket} w={TICKET.w * 1.25} h={TICKET.h * 1.25} thick={0.0015} p={DESK_TICKET} r={[-Math.PI / 2, 0, 0.09]} emissive={0.1 + warm * 0.08} />
      <Glow tex={tex} p={[DESK_TICKET[0], 0.03, DESK_TICKET[2]]} size={0.42} color={C.signal} o={(0.1 + 0.18 * warm) * breathe} />
      <pointLight position={[DESK_TICKET[0], 0.25, DESK_TICKET[2] + 0.05]} color={C.amber} intensity={0.25 + warm * 0.5} distance={1.0} decay={1.6} />
      <pointLight position={[DESK_SLIP[0], 0.4, -0.25]} color="#ff5a48" intensity={0.3 + hit * 2.0} distance={1.6} decay={1.5} />
    </Desk>
  );
};

/* ---------------------------------------------------------------- the board: five seats, a 3-2 vote */
const PanelShots: React.FC<{ tex: Tex; t: number; id: string }> = ({ tex, t, id }) => {
  const soft = id === 'naevn' ? E.out(seg(t, CUE.panel, CUE.panel + 0.5)) : 1;
  const look = (i: number) => {
    const minority = i <= 1;                                       // the two consumer members (left), the three (right)
    const at = minority ? CUE.two + i * 0.12 : CUE.three + (i - 2) * 0.12;
    const on = id === 'vote' ? seg(t, at, at + 0.15) : 0;
    const color = on > 0.5 ? (minority ? C.cool : C.lose) : '#7a8792';
    return { color, glow: 0.25 * soft + on * 0.9, y: id === 'vote' ? hop(t, at, at + 0.3, 1) * 0.12 : 0, squash: 0 };
  };
  const st = id === 'vote' ? seg(t, CUE.stamp - 0.1, CUE.stamp) : 0;
  return (
    <Panel tex={tex} look={look} red={id === 'vote' ? seg(t, CUE.three, CUE.three + 0.3) * 0.6 + pulse(t, CUE.stamp, 0.6) : 0}>
      <Card map={tex.ticket} w={TICKET.w * 1.6} h={TICKET.h * 1.6} thick={0.0015} p={[-0.2, 0.775, 0.3]} r={[-Math.PI / 2, 0, 0.25]} emissive={0.15} />
      {st > 0 ? <Decal map={tex.staar} w={1.2} h={0.333} p={[0.75, 0.78 + (1 - E.in(st)) * 0.5, 0.3]} r={[-Math.PI / 2, 0, 0.05]} sx={lerp(2.2, 1, E.in(st))} sy={lerp(2.2, 1, E.in(st))} o={clamp(st * 2)} /> : null}
      {PANEL_X.length ? null : null}
    </Panel>
  );
};

const SET: Record<string, 'desk' | 'street' | 'cab' | 'ride' | 'panel'> = {
  hook: 'desk', late: 'desk', board: 'street', change: 'street', gone: 'street', send: 'street',
  driver: 'cab', ticket: 'cab', tip: 'cab', check: 'ride', adult: 'ride', naevn: 'panel', vote: 'panel',
};
export const Story: React.FC<{ tex: Tex }> = ({ tex }) => {
  const t = useCurrentFrame() / FPS;
  const id = shotAt(t).id; const set = SET[id] ?? 'street';
  return (
    <>
      <Cam t={t} />
      {set === 'desk' ? <HookShots tex={tex} t={t} id={id} /> : set === 'cab' ? <CabShots tex={tex} t={t} id={id} /> : set === 'ride' ? <RideShots tex={tex} t={t} id={id} /> : set === 'panel' ? <PanelShots tex={tex} t={t} id={id} /> : <StreetShots tex={tex} t={t} id={id} />}
    </>
  );
};
export { MACHINE };
