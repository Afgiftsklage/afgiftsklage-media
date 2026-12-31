# Every frame of the film, measured once (cloud, no rendering)

    python3 fullcheck/mkjobs.py /tmp/full all            # or shot ids
    ls /tmp/full/todo | sed 's/_[0-9]*_[0-9]*$//' | sort -u | xargs -P 4 -I{} sh -c '/root/bpyenv/bin/python -u fullcheck/fullpass.py /tmp/full {} > /tmp/full/{}.log 2>&1'      # one shot per process, as the PC loads it: steady.json only fits that way
    python3 fullcheck/report.py /tmp/full                # any time, also while it runs

About 1.8 GB and 145 s per 60 frames for each worker; 4 workers do the whole film in about 2 h 15 min. A worker that dies
leaves its chunk in run/: move it back to todo/. After a fix, delete that shot's files in done/, run mkjobs again for it and
start one worker. Clean = err 0, jumps 0, no lines under the counter. Normal: bounce 3 to 6 cm, people 0.8 m or more apart
on a platform.

Arms that go through their owner (arms_en.py): `python -u fullcheck/armplan.py /tmp/plan <shots>` works out the turns (15 moments a
second, 1.5 to 10 min per shot with people), `armplan.py --merge /tmp/plan` puts them into arms_en.json. Do it again for a shot whose
movement or timing changes. fullpass.py prints THROUGH lines (exact, on the clothes, every 2nd frame, THRU=1 = every one) for what is still over 20 mm.
It also prints SWAP lines: a screen, card or sign that changes inside the shutter (two pictures in one frame).
Harmless SWAP lines: a slip or stamp that starts its fall at that moment (it is still far away), and a camera cut inside the shutter (lkit
renders that frame once: r1_buy 1612, wk_card 9786). All 12,090 frames with THRU=1 on 31 Dec 2026: err 0; jumps only quick steps in c_five and r1_open and
the small inspector landing on the desk (i_rules 29.37), the same as on 26 Dec; four THROUGH spots of
5 to 8 px (r1_open 39.47, r2_fwd 117.00, in_off 230.27 and 232.80-232.87), looked at and kept.

Bones that turn in one frame: `python -u fullcheck/turns.py /tmp/turns <shot>`, one shot per process (4 to 15 min per shot with people; any number of workers
may share the folder). It finds what the place checks miss: a head that flips, a sleeve that twists, a hand that snaps over. Usual
causes: a look that slides from point to point past the chin or behind the back (use shots.look_between), a gesture or a hold that
starts from a small k (use shots.clip_in or act.set_arm: solve it whole, mix arm to arm). Accepted: feet of quick steps, r2_fwd 119.97.
