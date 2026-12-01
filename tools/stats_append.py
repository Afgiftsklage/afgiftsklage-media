#!/usr/bin/env python3
"""Append Reel/post stat snapshots to stats/snapshots.csv.

Usage:  python3 tools/stats_append.py < rows.json      (rows.json = JSON list of objects)
        python3 tools/stats_append.py --dry-run < rows.json

Each object needs: platform (ig|fb|yt), item_id (the platform's own id), source (windsor|buffer|pc).
Optional: reel (key in stats/reels.csv), kind (reel|post), posted_at_utc (ISO, needed for age_h unless the
reel is in stats/reels.csv), views, reach, avg_watch_s, skip_rate (0-1), likes, comments, shares, saves, note.
captured_at_utc is stamped now. age_h is computed from posted_at_utc. Rows whose metrics are all empty are skipped.
"""
import csv, json, sys, os, datetime as dt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SNAP = os.path.join(ROOT, "stats", "snapshots.csv")
REELS = os.path.join(ROOT, "stats", "reels.csv")
COLS = ["captured_at_utc", "platform", "item_id", "reel", "kind", "posted_at_utc", "age_h", "views", "reach",
        "avg_watch_s", "skip_rate", "likes", "comments", "shares", "saves", "source", "note"]
METRICS = ["views", "reach", "avg_watch_s", "skip_rate", "likes", "comments", "shares", "saves"]


def parse(ts):
    ts = ts.replace("Z", "+00:00")
    if len(ts) > 5 and ts[-5] in "+-" and ts[-3] != ":":  # +0000 -> +00:00
        ts = ts[:-2] + ":" + ts[-2:]
    d = dt.datetime.fromisoformat(ts)
    return d if d.tzinfo else d.replace(tzinfo=dt.timezone.utc)


def registry():
    out = {}
    if os.path.exists(REELS):
        for r in csv.DictReader(open(REELS, encoding="utf-8")):
            for k in ("ig_media_id", "buffer_ig_id", "buffer_fb_id", "buffer_yt_id", "yt_video_id"):
                if r.get(k):
                    out[r[k]] = r
    return out


def main():
    dry = "--dry-run" in sys.argv
    rows = json.load(sys.stdin)
    reg = registry()
    now = dt.datetime.now(dt.timezone.utc)
    new = []
    for r in rows:
        if not all(r.get(k) for k in ("platform", "item_id", "source")):
            sys.exit(f"missing platform/item_id/source in {r}")
        if all(r.get(m) in (None, "") for m in METRICS):
            continue
        meta = reg.get(str(r["item_id"]), {})
        r.setdefault("reel", meta.get("reel_key", ""))
        r.setdefault("kind", "reel" if meta else "post")
        r.setdefault("posted_at_utc", meta.get("posted_at_utc", ""))
        age = ""
        if r.get("posted_at_utc"):
            age = round((now - parse(r["posted_at_utc"])).total_seconds() / 3600, 1)
        out = {c: r.get(c, "") for c in COLS}
        out["captured_at_utc"] = now.strftime("%Y-%m-%dT%H:%MZ")
        out["age_h"] = age
        new.append(out)
    if dry:
        for o in new:
            print(o)
        return
    exists = os.path.exists(SNAP) and os.path.getsize(SNAP) > 0
    with open(SNAP, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, COLS)
        if not exists:
            w.writeheader()
        w.writerows(new)
    print(f"appended {len(new)} rows to {os.path.relpath(SNAP, ROOT)}")


if __name__ == "__main__":
    main()
