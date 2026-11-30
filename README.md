# afgiftsklage-media

Video production for Afgiftsklage's Reels and YouTube Shorts.

- [PIPELINE-3D.md](PIPELINE-3D.md): how a 3D Reel is made (Blender kit + Remotion), where to render, the rules and the pitfalls.
- [PUBLISHING.md](PUBLISHING.md): titles, descriptions and tags, with the niche research behind them and our own results.
- [REEL-CRAFT.md](REEL-CRAFT.md): how a Reel is written, directed and judged (script, hooks, direction brief, cuts, Trial Reels, stats), plus verdicts on tools from Reels.
- `pipeline3d/`: the shared Blender kit and helper scripts. `reels/`: one folder per Reel (`_template` to start a new one).
- `research/` + `tools/research-titles.py`: the YouTube title research data.

Branches:
- `main`: the pipeline and the Reels' source.
- `uploads`: the finished video files for the current batch. Windsor.ai uploads them to YouTube from their raw GitHub URL. This branch is replaced every batch, so it never grows.
