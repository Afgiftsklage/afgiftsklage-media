# Look test: ready-made assets vs our own kit (6 Dec 2026)

Question from Mads: would high-quality ready-made 3D assets plus Cycles lighting lift our Reel look?
One shot, three versions, two camera angles:

| Version | Script | What it is |
|---|---|---|
| before | `before.py` | Our Blender kit exactly as the 3D Reels use it (`pipeline3d/blender/kit.py`, EEVEE, emissive "glow" materials) |
| control | `after.py ... noassets=1` | Our GLB kit models with real materials and real lights in Cycles, but no downloaded assets (plain surfaces, plain sky) |
| after | `after.py` | The control plus Poly Haven CC0 assets: night city HDRI, scanned wet asphalt, granite paving, concrete kerb, knitted scarf |

Cameras are in `shots_common.py` (A = Reel 1's shot s03, B = a low hero angle). Licences: `ASSETS.md`.

```bash
bash pipeline3d/setup-cloud.sh                       # once: Blender 5.3 as a Python module
mkdir -p /tmp/ph/dl && cd /tmp/ph/dl && python3 -I <repo>/pipeline3d/looktest/fetch_assets.py hdri hansaplatz \
  && python3 -I <repo>/pipeline3d/looktest/fetch_assets.py tex asphalt_04 granite_tile concrete_pavement knitted_fleece
~/bpyenv/bin/python pipeline3d/looktest/before.py -- A 100 64 /tmp/before_A.jpg
~/bpyenv/bin/python pipeline3d/looktest/after.py  -- A 100 128 /tmp/after_A.jpg /tmp/ph/dl /mnt/project-files/reel-kit
~/bpyenv/bin/python pipeline3d/looktest/after.py  -- A 100 128 /tmp/control_A.jpg /tmp/ph/dl /mnt/project-files/reel-kit noassets=1
```
Cloud CPU (4 cores): about 3-4 min per 1080x1920 still at 128 samples. The PC's RTX 3060 Ti would be far faster.

Text panels (bus signs, BUS plate, timetable, phone) are oriented from each panel's UVs (`uv_flips`), so a new panel
reads correctly without guessing mirror flags.
