# act.py: people who move like people (opt-in, 22 Dec 2026)

`human.pose()` / `human.sit()` blend between posed states. `act.py` instead puts a whole action (start, walk, stop, turn,
sit, stand, wait) from real motion capture on our figure: weight shifts, trunk lean, steps and all. Nothing changes for a
video that doesn't call it.

```python
import human, act
P = human.build('her', 'pax_f')
L = act.Geom(P).leg                                      # Motion positions are in units of the figure's leg length
m = act.load('83_37').mirror().cut(0.55, 6.0)            # a take: seconds; mirror() swaps left and right
m = m.place((x0 / L, y0 / L), face, at=0.0)              # pelvis over x0, y0, heading face (rad), at that second
m = m.steer((x1 / L, y1 / L), face1, a=0.3, b=4.3)       # bend the travel so it ends there (a planted foot is not moved)
pf = act.Performance(P, m, ground=None)                  # feet locked to one print per step, legs kept in reach
gz = act.Gaze([(0.0, None), (2.3, point)])               # eyes jump, the head follows; None = where the body goes
def pose(t):
    pf.pose(P, t)                                        # every frame, any order (stateless)
    act.blend_to(P, 'r', lambda: human.hold_card(P, 1.0), act.bell((t - 3.0) / 0.8))   # an arm to any kit hold and back
    gz.pose(P, t)                                        # last
```

Pieces: `load / cut / mirror / resample / speed / place / steer / overlay / add_turn` (Motion methods), `join2 / join /
best_cut` (one take into the next at the best-matching moment, 0.3 s cross-fade), `seated / seat_fit` (a sit or stand take
onto our seat: `act.seat_fit(m, P, seat_point, face)`, marks 'sit' and 'up' = seconds), `lap(P, side, k)` (a hand resting
on the thigh), `blend_to`, `arm_state / set_arm` (blend any two arm poses), `arm_ik` (every `human.hold_*` uses it by
itself while a performance drives the figure: no wrist search, so no elbow that flips), `Gaze`, `bell` (a reach's timing).

Looking while building: `test/quick.py <shot> <variant> step=6 yaw=50` (sheet + only the failing scores, about 20 s).
Judging: `test/bench.py clip|measure|compare`. New takes: `python3 act.py convert clip.glb name [start end]`.

Data: CMU Graphics Lab Motion Capture Database, mocap.cs.cmu.edu (free to use, copy, modify and redistribute, also in
commercial products; the data itself may not be resold). Created with funding from NSF EIA-0196217. The skeleton clips
were taken from the Hugging Face mirror codepawl/cmu-mocap-glb (skeleton tier).
