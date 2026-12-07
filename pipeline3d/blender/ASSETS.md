# Assets used by the pro look (look.py) and the look test, with licences (6-7 Dec 2026)

Rule: only assets whose licence allows commercial use. No real company logos, liveries or uniforms.

## Ready-made (downloaded)
All from Poly Haven (polyhaven.com). Licence: **CC0 1.0** (public domain dedication): commercial use allowed, no credit
required, no account needed. Credit is optional; the authors are listed so we can credit them anyway if we want.

| Asset | Type | Used for | Authors |
|---|---|---|---|
| Hansaplatz (`hansaplatz`, 4k HDR) | Night HDRI | Background city and the ambient light | Greg Zaal |
| Buikslotermeerplein (`buikslotermeerplein`, 4k HDR) | Day HDRI (Amsterdam, partly cloudy) | Day city and daylight in look.py | Greg Zaal |
| Asphalt 04 (`asphalt_04`, 2k) | Scanned PBR texture | Road (with puddles added in the shader) | Jenelle van Heerden, Sergej Majboroda |
| Granite Tile (`granite_tile`, 2k) | Scanned PBR texture | Pavement slabs | Charlotte Baglioni |
| Concrete Pavement (`concrete_pavement`, 2k) | Scanned PBR texture | Kerb stones | Charlotte Baglioni |
| Knitted Fleece (`knitted_fleece`, 2k) | Scanned PBR texture | The yellow scarf and the beanie (texture only, colour is ours) | colormass, Rico Cilliers |
| Modular Street Seating (`modular_street_seating`, 2k glTF) | Model | Imported as a test, out of frame in both shots | Stuart Attenborrow |

The HDRI is a real square in Hannover: generic apartment fronts and trees, no shop signs readable at our blur. If a
Reel ever shows it sharply, check the frame for legible signage first.

Day HDRI checked 7 Dec 2026: generic housing blocks, park and trees, no readable brand signs above the horizon; the
ground half has graffiti, which look.py replaces with a plain colour below the horizon. Potsdamer Platz was rejected
(Apple billboard, DB logo).

For look.py: `pipeline3d/blender/fetch_assets.py <folder>` fetches everything above except the bench. Look test only: `python3 -I fetch_assets.py hdri hansaplatz && python3 -I fetch_assets.py tex asphalt_04 granite_tile concrete_pavement knitted_fleece`
(run from an empty download folder, pass that folder to after.py). The files are not in git (about 90 MB).

## Our own (unchanged geometry)
bus, stop, person, phone from `pipeline3d/assets/public/kit/*.glb` (our kit, built by script). Only their materials are
replaced in after.py. Sign, timetable and phone-screen images are drawn by the script (Archivo font, OFL).

## Looked at, not used yet
- Sketchfab (CC-BY 4.0, commercial use allowed with credit; downloads need a free account): "Generic Town Bus"
  (own.guest, low-poly), "City Bus - rigged | RoAZ-5236" (Yo.Ri, low-poly with interior), "MAN Lion's City 12G"
  (karpworkz, MAN badge must go), "2025 Solaris Urbino 10.5" and "2014 Volvo 7900A" (tonielpro520, marked REUPLOAD:
  unclear if the uploader made them, so licence risk; avoid), "A long City Bus (FULL INTERIOR)" (mixmamo.studio,
  Volvo-based). Every real bus model carries a maker's shape and usually a badge or operator livery that we'd have to
  repaint plain yellow and strip.
- BlenderKit: free assets also need an account (API key) to download.
- AI text-to-3D (Meshy, Tripo, Rodin): accounts + credits; only for static props, not tested.
