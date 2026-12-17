# Site front-page scroll frames, 253 figures: PC brief (17 Dec 2026)

This brief re-runs the site 43 job (`PC-BRIEF` = `/mnt/project-files/pc-queue/JOB-site43-seq.md`, 7 Dec) with one change.
Mads chose this on 17 Dec 2026: the front page now shows **253 figures** for the decisions from Aug 2025 to Oct 2026,
6 of them lit (WINS 17, 58, 107, 151, 195, 236), in a 23 x 11 grid (11 x 23 on phones). Everything else is as on 7 Dec.

What changed in the repo (branch `claude/project-thread-e5zwdr`, commit named in the hand-over):
- `site-renders/seq43/data/`: states-desk.json, states-phone.json, static.json and the slip PNGs are re-recorded with
  `record.js` from the launch site build (front3d.js with NFIG 253). The cloud recorded 180 + 180 frames, 253 figures,
  6 wins, all 6 lit at the end.
- `render_seq.py`: takes the figure count from the recording (`NFIG`) instead of a fixed 216. Nothing else changed.

## Steps (PowerShell); weekday job, ~1-1.5 h with the 7 Dec timing (12.5 s per desk frame on OptiX)
1. Use the existing website worktree. Don't make a new one, and don't switch the main checkout's branch:
   ```powershell
   cd C:\Users\madso\afgiftsklage-media-site41
   git status --short          # must be empty; if not, stop and report
   git fetch origin claude/project-thread-e5zwdr
   git checkout --detach FETCH_HEAD
   git log --oneline -1        # must show the commit from the hand-over
   ```
2. Same paths as the 7 Dec brief step 3.2, but **new output folder** (never overwrite the 216 frames in `site43\seq\`):
   `$out = "C:\Users\madso\OneDrive\Afgiftsklage\Video\site-renders\site43\seq253"`. W1_DIR and RENDER_STATUS_FILE as before.
3. Smoke test, as in step 4 of the 7 Dec brief (`only=0,90,170`, 256 samples, gpu). In `desk-170.jpg` the grid must show
   more figures than before, 6 of them yellow and glowing. Device OPTIX/CUDA, no pink, no black, no blow-out.
4. Full run: desk, then phone, 256 samples, as in step 5 of the 7 Dec brief, into `$out\desk` and `$out\phone`.
5. Checks, previews and zips as in step 6 of the 7 Dec brief. Name the zips `seq253-desk.zip` and `seq253-phone.zip`.
6. Report: commit, device, s/frame, total time, zip + preview paths, anything off. Put the worktree back on its branch
   afterwards: `git checkout pc/site41-renders`.

Rules: one PC job at a time; no weekend jobs; never import PIL; never delete (rename); stop and report on anything unclear.
