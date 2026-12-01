#!/usr/bin/env python3
"""Print the latest numbers per Reel and an age-matched comparison from stats/snapshots.csv.

Usage: python3 tools/stats_report.py [--source windsor]   (default source: windsor, the most complete IG feed)
Reels are compared at the same age (3, 6, 15, 28, 72 h) because a Reel's first day is not comparable with its fifth.
"""
import csv, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = sys.argv[sys.argv.index("--source") + 1] if "--source" in sys.argv else "windsor"
rows = [r for r in csv.DictReader(open(os.path.join(ROOT, "stats", "snapshots.csv"), encoding="utf-8"))
        if r["kind"] == "reel" and r["platform"] == "ig" and r["source"] == src and r["age_h"]]
f = lambda x: float(x) if x not in ("", None) else None
by = {}
for r in rows:
    by.setdefault(r["reel"], []).append(r)

def fmt(r):
    v, rc, sh, sv = f(r["views"]), f(r["reach"]), f(r["shares"]), f(r["saves"])
    sk, aw = f(r["skip_rate"]), f(r["avg_watch_s"])
    spr = f"{100*sh/rc:.2f}%" if sh is not None and rc else "-"
    return (f"views {v:.0f} | reach {rc or 0:.0f} | avg watch {aw or 0:.1f}s | skip3s {100*(sk or 0):.0f}% | "
            f"shares {sh or 0:.0f} ({spr} of reach) | saves {sv or 0:.0f}")

print(f"== Latest per Reel (IG via {src}) ==")
for k, rs in sorted(by.items()):
    last = max(rs, key=lambda r: r["captured_at_utc"])
    print(f"{k:28s} age {f(last['age_h']):6.1f}h  {fmt(last)}")
print("\n== Same-age comparison (nearest snapshot within +-25 % of target age) ==")
for tgt in (3, 6, 15, 28, 72):
    line = []
    for k, rs in sorted(by.items()):
        best = min(rs, key=lambda r: abs(f(r["age_h"]) - tgt))
        if abs(f(best["age_h"]) - tgt) <= 0.25 * tgt:
            line.append(f"  {k:28s} @{f(best['age_h']):5.1f}h  {fmt(best)}")
    if len(line) > 1:
        print(f"-- ~{tgt} h --"); print("\n".join(line))
