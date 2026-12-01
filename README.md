# afgiftsklage-media

Video production for Afgiftsklage's Reels and YouTube Shorts.

- [PIPELINE-3D.md](PIPELINE-3D.md): how a 3D Reel is made (Blender kit + Remotion), where to render, the rules and the pitfalls.
- [PUBLISHING.md](PUBLISHING.md): titles, descriptions and tags, with the niche research behind them and our own results.
- [REEL-CRAFT.md](REEL-CRAFT.md): how a Reel is written, directed and judged (script, hooks, direction brief, cuts, Trial Reels, stats), plus verdicts on tools from Reels.
- [reels/REMAKE-PLAN.md](reels/REMAKE-PLAN.md): the drawn Reels 2-6 again in 3D and the metro and train Reels 7-10: checked case facts, voice scripts and voice files, captions, posting order.
- [reels/16-fem-billetter/METHOD.md](reels/16-fem-billetter/METHOD.md): the benchmark Reel (1 Dec 2026): how a Reel is thought through from concept to final file, with the reasons and the mistakes, and a second pipeline that renders real 3D in the cloud without Blender. Read it before making a new Reel.
- `pipeline3d/`: the shared Blender kit and helper scripts. `reels/`: one folder per Reel (`_template` to start a new one).
- [research/DISTRIBUTION.md](research/DISTRIBUTION.md): how Instagram, Facebook and YouTube decide who sees a Reel/Short (official sources), and what we change because of it.
- `research/` + `tools/research-titles.py`: the YouTube title research data.

Branches:
- `main`: the pipeline and the Reels' source.
- `uploads`: the finished video files for the current batch. Windsor.ai uploads them to YouTube from their raw GitHub URL. This branch is replaced every batch, so it never grows.

## Reels index (1 Dec 2026)

| Folder / file | Status |
|---|---|
| `reels/01-kender-du-det-3d` | posted 29-30 Nov |
| `reels/02`-`09` | rendered; 3 posted 30 Nov, 5/7/2/9/8 scheduled 1-5 Dec, 6 queued for 4 Jan 2027 |
| `reels/04-mobilbilletten-3d` | shelved (same scenario as Reel 1); script and voice kept |
| `reels/10-checkede-ud-3d` | dropped for now (one train Reel only); script and voice kept |
| `reels/11`, `reels/12` (branch `claude/project-thread-s7ba27`) | explainers in Mads's voice, rendered (v2, no AI label), not scheduled |
| `reels/13`-`15` (branch `claude/project-thread-a4jbdc`) | case Reels, rendered 30 Nov night, not scheduled |
| [LOOP.md](LOOP.md) + `pipeline3d/verify.py` | the verification loop: check a render, fix, render again (max 3 rounds) |
| [TIDY.md](TIDY.md) | which branches and PRs to merge or close |

