# Reel 19 v6 sound (Cutroom)
`reel-19-v6.json` is the Cutroom edit file for the v6 mix (reel-19-v6-mix.mp4, 12 Dec 2026). It needs the Cutroom code from
branch claude/cutroom-calm-179689093719006 (e61b4bf) plus `cutroom-v6.patch`, which adds the mix option `dips` (beds and music
duck for a moment before the fine instead of a riser; video-craft rule "subtract for the hit"). Apply the patch there, then
`python3 pipeline3d/cutroom/cutroom.py pipeline3d/cutroom/jobs/reel-19-v6.json sound` and `... finish`.
