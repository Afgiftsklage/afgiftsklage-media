# Long-form video 1 (Danish): "Check ind i appen, før du stiger på"

Horizontal YouTube video, 1920 x 1080, 30 fps, about 5:30. Mads's voice (ElevenLabs clone), burned-in Danish subtitles.
Same pipeline as the Reels: real 3D (three.js) inside Remotion, models from the asset kit (`pipeline3d/assets`),
rendered in the cloud. Read [../../reels/16-fem-billetter/METHOD.md](../../reels/16-fem-billetter/METHOD.md) first.

**Status (2 Dec 2026):** script v2 is with Mads for approval; no voice yet for v2. The project skeleton, the 16:9
layout (subtitles at the bottom, chapter label top left, rule reference top right) and the opening shot exist.
Nothing is uploaded or embedded before Mads has seen the full cut.

- Script and sources: project files, `youtube-long/script-da-v2.md` (every number and rule point has its source in the table at the end).
- `vo/vo_raw.mp3` is the take of the SHORT v1 script (2:45). It will be replaced by one take of v2.
- Sound effect files (`sfx/`) and the kit copies (`remotion/public/kit`, `remotion/src/kit.tsx`) are not in the repo:
  run `../../pipeline3d/assets/install.sh remotion` after `npm ci`.

```bash
cd remotion && npm ci && ../../../pipeline3d/assets/install.sh .
./sheet.sh Long01 out/test.jpg 0.5 1.3        # test frames side by side
node render.mjs Long01 out/Long01.mp4         # the whole picture, no sound
```
