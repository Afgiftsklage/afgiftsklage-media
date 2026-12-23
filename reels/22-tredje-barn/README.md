# Reel 22: Det tredje barn (bus, Movia, 500 kr.)

> **10 Dec 2026: pro-look rebuild in Blender.** Mads: every cut made before the method changes waits for its Blender
> pro-look rebuild; cut 1 (the three.js picture below) is never booked. Same approved script and voice take. The new
> picture is `blender/shots.py` (GLB bus + stop, Cycles pro look, Megascans pavement, Mads's hand, camera presets, the
> counter's tags as 3D objects), the overlay is composition `Reel22Plate`, the mix is `sound/mix.flac` (calm music bed
> added). The PC runs it from `PC-BRIEF-pro.md`. Cloud test: `~/bpyenv/bin/python blender/shots.py -- still 12 4
> bench1@0.4 noglare` (glare aborts headless bpy in the cloud; the PC renders with it).
> Cues `doors3` and `go` in `remotion/src/timeline.json` moved to 37.15 s and 37.4 s (from 36.458 / 36.708) so the three
> children can queue and board 0.7 s apart without walking into each other; `make_sound.py` follows them (no words move).

Work in progress (3 Dec 2026). The picture is built on ESTIMATED voice times (`tools/placeholder_vo.py`); the voice
is recorded only after Mads approves the script. Script, shot list and fact check:
`/mnt/project-files/social/gap-reels-2026-12/reel-22/script.md` (project files).

- Case: Ankenævnet 25-0152. Movia bus 14, 11 March 2025, 15:22. One adult with her daughter and two of the
  daughter's friends, all under 12; one adult checked in. 500 kr. at child rate, issued to the adult. Upheld
  29 Oct 2025.
- Slot: Tue 22 Dec 2026 19:00 (IG + FB + YouTube). Opening type 1 (everyday moment + amount in frame one).
- How the pipeline works: [../16-fem-billetter/METHOD.md](../16-fem-billetter/METHOD.md). The project started as a
  copy of Reel 17 (Sekundmåleren) and uses the asset kit (`pipeline3d/assets`): bus, people, card reader.

## New in this Reel

- **The back bench.** The four sit on the kit bus's rear bench. In the bench shots the seats, poles and rails in front
  of it are cut away with a clipping plane (`ClipInterior` in `parts.tsx`, only the bus's `interior` node), so all four
  can be seen whole in a tall frame; walls, windows and floor stay.
- **Children** are the kit figure at scale 0.5 with one accessory each; you are coral at 0.8.
- **Tags pinned to heads** (`HeadTags` in `overlay.tsx`): what you think ("gratis" x 3), then the count.

## Build it

```bash
cd reels/22-tredje-barn
pip install numpy scipy faster-whisper          # once
(cd remotion && npm ci)                          # once
../../pipeline3d/assets/install.sh remotion      # once: the kit
python3 tools/placeholder_vo.py                  # until the take exists; then tools/edit_vo.py
python3 tools/timeline.py
cd remotion && ./sheet.sh Reel22 out/sheet.jpg 0.3 6.9 9.7 12.8 19.9 23.4 30.6 36.3
```

Sound effects: the ElevenLabs files from Reel 17 (`social/case-meter/sfx/` in the project files) go in `sfx/`
(ignored by git).
