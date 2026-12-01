# TIDY.md: repo tidy proposal (1 Dec 2026, 04:05)

Nothing below has been done yet except this file and the README index. Merging PRs and deleting branches wait for Mads's yes.

## 1. Open PRs: merge all four
All add new files only (docs and small tools) and none touch the same files, except two README lines.

| PR | What | State | Proposal |
|---|---|---|---|
| #3 | research/DISTRIBUTION.md (how Reels get shown) | clean | merge first |
| #1 | REEL-CRAFT.md (script, hook, direction, stats rules) | 1 README line next to #3's | merge second; Claude fixes the one-line README clash if GitHub asks |
| #2 | stats tools + docs (data keeps landing on the `stats` branch) | clean | merge |
| #4 | verification loop (verify.py, LOOP.md, tonight's notes) | clean | merge |

## 2. Branches with no PR yet: open one and merge
- `claude/project-thread-a4jbdc`: Reels 13-15 scripts, captions and voice takes (approved by Mads 30 Nov). Open a PR and merge.
- `claude/project-thread-s7ba27`: Explainers 11 + 12 brief and voice takes. **Fix first:** reels/EXPLAINERS.md still says
  the caption needs "Stemme: AI-version af Mads" (lines 16, 82, 97). Mads decided on 30 Nov: no AI label. Then PR and merge.

## 3. Keep as they are
- `main`, `stats` (scheduled runs push here), `uploads` (video files for Buffer/Windsor; replaced each batch).
- `pc/reels-3d`: the PC's Blender/Remotion source. Kept off main on purpose (see PIPELINE-3D.md).

## 4. Delete after merging (Mads's yes)
The six `claude/project-thread-*` branches above, once their PRs are merged. GitHub keeps a restore button on each merged PR.

## 5. Gaps worth closing
- **Source for Reels 7-15 is only on the PC.** `pc/reels-3d` stops at Reel 6, and Reels 11-15 were built tonight. If the PC
  breaks, the source is gone (the mp4s are safe in the project files). Proposal: the PC exports a new git bundle to the
  project files and a cloud thread pushes it to `pc/reels-3d`, replaying the commits as Claude (as on 30 Nov).
- Reel 4 (shelved) and Reel 10 (dropped) keep their folders: their scripts and voice can be reused. Marked in the README.

## 6. Project files (not the repo): proposed clean-up, once Mads has picked the versions
- Superseded: `reel-11.mp4`, `reel-12.mp4` (label burned in; the v2 files replace them), `reel-11-post.txt` / `reel-12-post.txt`
  vs the PC's `reel-1N-post-20261130T220353-*.txt` (pick one each), `reel-02-20261130T111022-3197.mp4` (same as reel-02).
- Loop versions: `reel-13-v1`, `reel-14-v1`, `reel-14-v2`, `reel-15-v1` (kept by the loop rule until Mads chooses).
- Proposal: move these into `/mnt/project-files/archive/reels-2026-11/` rather than deleting them.
