# Every frame of the film, measured once (cloud, no rendering)

    python3 fullcheck/mkjobs.py /tmp/full all            # or shot ids
    for w in 1 2 3 4; do nohup /root/bpyenv/bin/python -u fullcheck/fullpass.py /tmp/full > /tmp/full/w$w.log 2>&1 & done
    python3 fullcheck/report.py /tmp/full                # any time, also while it runs

About 1.8 GB and 145 s per 60 frames for each worker; 4 workers do the whole film in about 2 h 15 min. A worker that dies
leaves its chunk in run/: move it back to todo/. After a fix, delete that shot's files in done/, run mkjobs again for it and
start one worker. Clean = err 0, jumps 0, no lines under the counter. Normal: bounce 3 to 6 cm, people 0.8 m or more apart
on a platform.

Arms that go through their owner (arms_en.py): `python -u fullcheck/armplan.py /tmp/plan <shots>` works out the turns (15 moments a
second, 1.5 to 10 min per shot with people), `armplan.py --merge /tmp/plan` puts them into arms_en.json. Do it again for a shot whose
movement or timing changes. fullpass.py prints THROUGH lines (exact, on the clothes, every 10th frame) for what is still over 20 mm.
