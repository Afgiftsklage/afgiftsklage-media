# The "Reel 2-4 look" in the cloud pipeline (look test, 4 Dec 2026)

Why: Mads found Reels 18-27 (cut 1) much weaker than Reels 2-4 (Blender on the PC). Review:
project files social/gap-reels-2026-12/quality-review/REVIEW.md. This is the cloud answer, tested in
`src/LookTest.tsx` (composition `LookTest`, 8 s, silent; `LookTest-raw` = the same without post-processing).

Recipe (all in LookTest.tsx, copy it into each rebuilt Reel):
- Post-processing (@react-three/postprocessing 3.2.2, postprocessing 6.39.6, n8ao 2.1.0): N8AO ambient occlusion
  (contact shadows), DepthOfField with a world-space focus target per shot (rack focus = move the target),
  Bloom (threshold 0.85, only screens and lamps glow), ACES tone mapping in the composer (gl.toneMapping off),
  Vignette. AgX looked washed out; don't use it.
- Light: warm practicals (#ffd7a1-#ffe2bd) against a cold blue fill (#4a6fb0-#5d7fb8), low hemisphere light.
  `TrainInside warm` gives the darker, warmer interior.
- Cameras: closer and lower than cut 1, something big in the foreground, a wider lens (fov 50) for the
  establishing shot, camera always moving, rack focus between the subject and the object of the moment.
- Paper: no self-light (emissive 0) and a soft warm light on it, or bloom burns the text out.

Measured: mean motion 4.5, 10 % near-still frames (Reels 2-4: 3.3-4.6 and 8-25 %; cut 1 of the gap Reels:
1.8-2.8 and 35-55 %). Render: about 4 s a frame at CONC=3 (8 s = 15 min), render.mjs needs
timeoutInMilliseconds 240000 or the kit models time out on the first frame.
