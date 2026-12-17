# Camera presets (cam.py)

Built 10 Dec 2026, after Mads chose "Yes, build camera presets". The idea is borrowed from Higgsfield (one-line named
moves) without its AI: every frame is still rendered in Blender. Mads asked for transitions like Reel 18's: the camera makes
them, not the edit. Works with `kit.py` (Reels) and `longform/lkit.py` (long videos), because a preset only returns
the five things `aim_camera` takes, plus a hand-held amount.

```python
import cam
A = cam.F(loc, target, lens=35, fstop=2.0, focus=point)          # a framing
CAMS = [cam.seg('desk', 0.0, 2.7, cam.push(A_far, A_near), exit=cam.through_in(phone_screen, normal)),
        cam.seg('platform', 2.7, 6.6, cam.handover(you, door), enter=cam.through_out(screen2, normal2)), ...]
loc, tgt, lens, fstop, focus, shake = cam.at(CAMS, t)            # in pose(): kit.aim_camera(cam_obj, loc, tgt, lens, fstop, focus, t, shake=shake)
print(cam.check(CAMS))                                            # before rendering
```

**The camera timeline is separate from the narration's shot list.** One camera segment can run across several
spoken lines. A new segment is a cut, and a cut needs a change of place or time.

## Presets (the body of a shot: one per segment, so one move per shot)
| Preset | What it does |
|---|---|
| `hold(A)` | locked off with a barely visible drift (never freezes) |
| `move(A, B)` / `push` / `pull` / `pan` / `truck` | the eased move from A to B; the name says which kind. `t0`/`t1` place it inside the shot (negative = from the end) |
| `handover(A, B)` | **same place, next subject**: hold A, one eased move, hold B (Mads 8 Dec 2026). By default the move runs from 35 % to 75 % of the shot; set `t0`/`t1` to the words |
| `rack(A, focus_to)` | the camera holds while the focus moves to the other subject |
| `orbit(centre, r, az0, az1, h)` | a slow arc; **refuses more than 25°** |
| `follow(subject_fn, offset)` | follows a moving figure on a damped spring (lags a little, never jerks, never hard-clamped) |
| `path(points, aim_fn)` | travels a smooth curve at even speed, e.g. in through the train door |
| `whip(A, B, at)` | a fast pan in 0.22 s; the motion blur makes the smear. **At most one per Reel** |
| `crash_zoom(A, lens_to, at)` | a lens punch on the stake, with a little overshoot |

## Transitions between places (`enter=` / `exit=` of a segment)
The cut sits where the two halves meet, on a frame that shows almost nothing of either place.
| Leave with (`exit=`) | Arrive with (`enter=`) | Looks like |
|---|---|---|
| `through_in(surface, normal)` | `through_out(surface2, normal2)` | into a phone screen or a sheet of paper until it fills the frame, then out of a matching one somewhere else (screen to screen, paper to paper) |
| `blur_in()` | `blur_out()` | the place melts out of focus, and the next one comes into focus |
| `into_light(lamp)` | `light_out(lamp2)` (or `through_out` on a bright surface) | into a light until it blooms white, then out of another light |
Leave a transition's framing out: it is taken from the body, so it starts exactly where the shot is.
`normal=None` on a light means it faces the camera. Point it at something that glows in the render (a lamp head or a
screen), not at a point light, because a point light is invisible.

## The checker: `cam.check(CAMS)`
Run it before any render (no Blender needed: plain python + numpy). These rules come from Mads (video-care-standard; Reel 18 brief sections 8 + 9):
- **FAIL** for more than one move in one shot (a transition doesn't count; a body move that runs into the exit transition is still one move)
- **FAIL** for more than one whip in the Reel (a whip preset, or any body turn faster than 150°/s)
- **FAIL** for a cut inside one place (hand over with a camera move instead)
- **FAIL** for a one-frame pop in position or aim, or for a gap or overlap between segments
- **WARN** for eye-trace: across a plain cut, the subject jumps more than 0.22 frame widths (give segments a `subject=`)
- **WARN** for a transition without its partner (a `through_in` should land on a `through_out` or a `light_out`)
- **note** for each plain cut between places: fine for a change of time, otherwise consider a camera transition
`camtest/rules_test.py` breaks every rule on purpose and checks that each one is caught. The screen-motion band from
Reel 3 (mean 3.3-4.6) is still measured on the render with `longform/framediff.py`, because the camera path alone
can't tell it.

## Test clip
`camtest/presets_demo.py` is 15 s on the kit's street and shows every preset and transition:
- hand-over, then blur
- rack focus, then through the phone screen
- out of a sheet of paper, then pull back
- follow the inspector, then into a lamp
- out of another lamp, then crash zoom

```
~/bpyenv/bin/python pipeline3d/blender/camtest/presets_demo.py -- check
~/bpyenv/bin/python pipeline3d/blender/camtest/presets_demo.py -- anim 25 8 all look=0     # low-res EEVEE, cloud
```
