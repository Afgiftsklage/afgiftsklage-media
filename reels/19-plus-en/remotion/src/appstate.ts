/* The phone screen's state at time t, per shot: one function shared by the three.js scene (story.tsx) and the
   texture baker for the Blender build (bake.ts), so both show exactly the same screens. */
import { CUE, E, pulse, seg } from './lib';
import { APP, type AppState } from './app';

/* ---------------------------------------------------------------- the phone's state at time t, per shot */
export const swipe = (t: number, t0: number, d = 0.42) => E.inOut(seg(t, t0, t0 + d));
export const tapK = (t: number, t0: number) => seg(t, t0, t0 + 0.35);
export const appAt = (t: number, id: string): AppState => {
  switch (id) {
    case 'hook': case 'board': return { mode: 'home', clock: '10.25', extra: 0, ghost: id === 'board' ? 1 : 0 };
    case 'missing': {
      const g = Math.max(pulse(t, CUE.ghost - 0.05, 0.5), pulse(t, CUE.ghost2 - 0.05, 0.5), seg(t, CUE.ghost2 + 0.2, CUE.ghost2 + 0.4));
      return { mode: 'home', clock: '10.25', extra: 0, ghost: g };
    }
    case 'yesterday': {
      const sheet = E.out(seg(t, CUE.sheetUp, CUE.sheetUp + 0.3)) * (1 - E.in(seg(t, CUE.sheetDown, CUE.sheetDown + 0.25)));
      const count = t >= CUE.tapPlus + 0.05 ? 1 : 0;
      const badge = t < CUE.badgeOn ? 0 : E.back(seg(t, CUE.badgeOn, CUE.badgeOn + 0.3));
      const kn = swipe(t, CUE.swipeY, 0.26);
      if (t > CUE.swipeY + 0.3) return { mode: 'in', clock: '', extra: 1 };
      const tap = t < CUE.tapPlus ? { x: APP.icon.x, y: APP.icon.y, k: tapK(t, CUE.tapIcon) } : t < CUE.swipeY ? { x: 414, y: 1000 - 560 + 180, k: tapK(t, CUE.tapPlus) } : null;
      return { mode: 'home', clock: '', extra: count && t >= CUE.badgeOn ? 1 : 0, badge, sheet, sheetCount: count, knob: kn, tap };
    }
    case 'today': {
      const kn = swipe(t, CUE.swipeT);
      if (t > CUE.swipeT + 0.5) return { mode: 'in', clock: '', extra: 0 };
      return { mode: 'home', clock: '', extra: 0, knob: kn };
    }
    case 'reset': {
      /* yesterday evening: checked in as two -> swipe out -> the front page; the badge leaves the screen as a 3D piece */
      if (t < CUE.outSwipe) return { mode: 'in', clock: '', extra: 1 };
      return { mode: 'out', clock: '', extra: 0, badge: 0, ghost: seg(t, CUE.badgeOff + 0.7, CUE.badgeOff + 1.0) * 0.85 };
    }
    case 'scan': return { mode: 'in', clock: '10.25', extra: 0 };
    case 'tip': {
      const badge = t < CUE.badgeTip ? 0 : E.back(seg(t, CUE.badgeTip, CUE.badgeTip + 0.3));
      if (t > CUE.swipeTip + 0.36) return { mode: 'in', clock: '', extra: 1 };
      return { mode: 'home', clock: '', extra: t >= CUE.badgeTip ? 1 : 0, badge, knob: swipe(t, CUE.swipeTip, 0.32), tap: t < CUE.badgeTip + 0.4 ? { x: APP.icon.x, y: APP.icon.y, k: tapK(t, CUE.tapTip) } : null };
    }
    default: return { mode: 'home', clock: '', extra: 1 };
  }
};

