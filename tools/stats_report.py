#!/usr/bin/env python3
"""Print the latest numbers per Reel and an age-matched comparison from stats/snapshots.csv.

Usage: python3 tools/stats_report.py [--source windsor]   (default: windsor,cadence)
Windsor rows run to 28 Dec 2026, Cadence rows follow: the same Instagram numbers, but without reach. Their sends per
1,000 reach stand in the note. YouTube engaged views exist only in Windsor rows.
Reels are compared at the same age (3, 6, 15, 28, 72 h) because a Reel's first day is not comparable with its fifth.

The last section scores every Reel as a multiple of OUR OWN median at the same age (Caleb Ralston's
multiplier sheet, Mads yes 18 Dec 2026): views at day 11 (264 h) divided by the median of all our Reels
posted in the 90 days before the newest pull that also reached day 11, per platform. IG uses views,
YouTube uses engaged views. Reels not yet 11 days old get an early read at 72 h. 2x or more = an outlier
worth remixing (carousel, new angle); 0.5x or less = find what went wrong. One Reel is still an anecdote.
"""
import csv, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = sys.argv[sys.argv.index("--source") + 1] if "--source" in sys.argv else "windsor,cadence"
rows = [r for r in csv.DictReader(open(os.path.join(ROOT, "stats", "snapshots.csv"), encoding="utf-8"))
        if r["kind"] == "reel" and r["platform"] == "ig" and r["source"] in src.split(",") and r["age_h"]]
f = lambda x: float(x) if x not in ("", None) else None
by = {}
for r in rows:
    by.setdefault(r["reel"], []).append(r)

def fmt(r):
    v, rc, sh, sv = f(r["views"]), f(r["reach"]), f(r["shares"]), f(r["saves"])
    sk, aw = f(r["skip_rate"]), f(r["avg_watch_s"])
    per = re.search(r"sends_per_1000 ([\d.]+)", r.get("note") or "")
    spr = f"{100*sh/rc:.2f}%" if sh is not None and rc else f"{float(per[1])/10:.2f}%" if per else "-"
    n = lambda x, how: "-" if x is None else format(x, how)
    return (f"views {v:.0f} | reach {n(rc, '.0f')} | avg watch {n(aw, '.1f') + 's' * (aw is not None)} | skip3s {n(sk, '.0%')} | "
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


# ---- Multiplier vs our own median (views at the same age) ----
def yt_engaged(r):
    if r["source"] == "cadence":
        return None  # all views, not engaged views: never mix the two
    m = re.search(r"engaged_views (\d+)", r.get("note") or "")
    return float(m.group(1)) if m else f(r["views"])

def at_age(rs, t, val):
    """Views at exactly t hours, interpolated between the two snapshots around t (gap at most 72 h)."""
    pts = sorted(((f(r["age_h"]), val(r)) for r in rs if r["age_h"] and val(r) is not None))
    lo = [p for p in pts if p[0] <= t]
    hi = [p for p in pts if p[0] >= t]
    if not lo or not hi:
        return None
    (a0, v0), (a1, v1) = lo[-1], hi[0]
    if a1 - a0 > 72:
        return None
    return v0 if a1 == a0 else v0 + (v1 - v0) * (t - a0) / (a1 - a0)

def median(xs):
    xs = sorted(xs); n = len(xs)
    return None if not n else (xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2)

all_rows = list(csv.DictReader(open(os.path.join(ROOT, "stats", "snapshots.csv"), encoding="utf-8")))
newest = max((r["captured_at_utc"] for r in all_rows), default="")
from datetime import datetime, timedelta
def ts(x):
    return datetime.strptime(x[:16].rstrip("Z"), "%Y-%m-%dT%H:%M")
cutoff = ts(newest) - timedelta(days=90) if newest else None
print("\n== Multiplier vs our own median (same age; >=2.0x outlier, <=0.5x flop) ==")
for plat, label, val in (("ig", "Instagram views", lambda r: f(r["views"])),
                         ("yt", "YouTube engaged views", yt_engaged)):
    per = {}
    for r in all_rows:
        if r["kind"] == "reel" and r["platform"] == plat and r["source"] in src.split(",") and r["reel"] and r["age_h"]:
            per.setdefault(r["reel"], []).append(r)
    recent = {k: rs for k, rs in per.items() if cutoff is None or ts(rs[0]["posted_at_utc"]) >= cutoff}
    for t, name in ((264, "day 11"), (72, "72 h, early read")):
        vals = {k: at_age(rs, t, val) for k, rs in recent.items()}
        vals = {k: v for k, v in vals.items() if v is not None}
        med = median(list(vals.values()))
        if not med:
            continue
        if t == 72:  # early read only for Reels that have not reached day 11 yet
            vals = {k: v for k, v in vals.items() if max(f(r["age_h"]) for r in recent[k]) < 264}
            if not vals:
                continue
        print(f"-- {label} at {name}: median {med:.0f} over {len([1 for k in recent if at_age(recent[k], t, val) is not None])} Reels --")
        for k, v in sorted(vals.items(), key=lambda kv: -kv[1]):
            x = v / med
            tag = "  OUTLIER" if x >= 2 else ("  flop" if x <= 0.5 else "")
            print(f"  {k:28s} {v:7.0f}  {x:4.1f}x{tag}")
