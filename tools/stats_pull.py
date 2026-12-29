#!/usr/bin/env python3
"""Job PULL as a plain script (no Claude): Windsor Instagram + YouTube -> stats/snapshots.csv.

Usage:  WINDSOR_API_KEY=... python3 tools/stats_pull.py [--morning] [--dry-run] [--fixtures DIR]

--morning   also pulls the Instagram account day totals (the playbook's morning-only step)
--dry-run   print the rows, write nothing
--fixtures  read <DIR>/instagram.json, youtube.json, account.json instead of calling Windsor (tests)

Same rules as stats/PLAYBOOK.md Job PULL: Windsor IG account 17841418825142546, YouTube account 135112
only (never 131536, lifetime totals since 29 Nov), only Reels in reels.csv plus the 4 newest non-Reel IG posts. A new Reel
(permalink contains /reel/) gets a placeholder row in reels.csv (key NN-auto-<shortcode>) that a person
or the weekly run renames. Buffer is not pulled: since 12 Dec 2026 posts go out through Cadence.
Writes stats/LAST_PULL.txt (one line per finding) so a later step can read the outcome cheaply.
Exit code 0 = ok, 2 = Windsor error or paused reads (nothing written). Since 28 Dec 2026 Windsor pauses our reads, and the
morning numbers come from Cadence instead (source "cadence" in snapshots.csv, see stats/PLAYBOOK.md on branch `stats`).
"""
import csv, json, os, re, subprocess, sys, urllib.parse, urllib.request, datetime as dt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATS = os.path.join(ROOT, "stats")
REELS = os.path.join(STATS, "reels.csv")
SNAP = os.path.join(STATS, "snapshots.csv")
IG_ACCOUNT, YT_ACCOUNT = "17841418825142546", "135112"
IG_FIELDS = ["media_id", "timestamp", "media_views", "media_reach", "media_reel_avg_watch_time",
             "media_reel_skip_rate", "media_shares", "media_saved", "media_permalink", "media_product_type"]
YT_FIELDS = ["video", "video_title", "published_at", "views", "engaged_views", "average_view_duration",
             "average_view_percentage", "likes", "shares", "comments"]
ACC_FIELDS = ["date", "views", "views_followers", "views_non_followers", "reach", "reach_followers",
              "reach_non_followers", "followers_count"]


class PullError(Exception):
    pass


IG_START = "2026-11-20"  # before the first Reel: media rows are filtered by post date, so keep every Reel
YT_START = "2026-11-29"  # channel's first Short: YouTube rows are sums over the range, so pull from the start


def windsor(connector, account, fields, days, fixtures=None, date_from=None):
    if fixtures:
        name = {"instagram": "instagram", "youtube": "youtube"}[connector]
        if fields is ACC_FIELDS:
            name = "account"
        return json.load(open(os.path.join(fixtures, name + ".json"), encoding="utf-8"))["data"]
    key = os.environ.get("WINDSOR_API_KEY")
    if not key:
        raise PullError("WINDSOR_API_KEY is not set")
    today = dt.date.today()
    q = urllib.parse.urlencode({"api_key": key, "fields": ",".join(fields), "select_accounts": account,
                                "date_from": date_from or (today - dt.timedelta(days=days)).isoformat(),
                                "date_to": today.isoformat()})
    req = urllib.request.Request(f"https://connectors.windsor.ai/{connector}?{q}")
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            body = json.load(r)
    except Exception as e:  # never print the URL: it holds the key
        raise PullError(f"Windsor {connector}: {type(e).__name__} {getattr(e, 'code', '')}".strip())
    if "error" in body:
        raise PullError(f"Windsor {connector}: {body.get('code', '')} {str(body['error'])[:120]}")
    return body.get("data", [])


def is_placeholder(rows, id_field):
    """Windsor answers a query it pauses (plan limit) with 200 and one row of plan text and zero metrics."""
    return len(rows) == 1 and not re.fullmatch(r"[\w-]+", str(rows[0].get(id_field, "")))


def num(x, scale=1.0, nd=None):
    if x in (None, ""):
        return ""
    v = float(x) * scale
    return round(v, nd) if nd is not None else (int(v) if v == int(v) else v)


def load_reels():
    with open(REELS, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    return rows


def add_reel(reels, media):
    """Placeholder registry row for a Reel the pull has never seen. Keeps CRLF like the rest of the file."""
    nums = [int(m.group(1)) for r in reels if (m := re.match(r"(\d+)-", r["reel_key"]))]
    code = re.search(r"/reel/([^/]+)", media["media_permalink"]).group(1)
    row = {k: "" for k in reels[0].keys()}
    row.update(reel_key=f"{max(nums, default=0) + 1:02d}-auto-{code}", title="(added by stats_pull.py, rename)",
               posted_at_utc=str(media["timestamp"]).replace("+0000", "Z"), ig_media_id=str(media["media_id"]),
               notes=f"permalink /reel/{code}/; added automatically by tools/stats_pull.py; fill key, title, length, vehicle, company, hook")
    with open(REELS, "a", encoding="utf-8", newline="") as f:
        csv.DictWriter(f, list(row.keys()), lineterminator="\r\n").writerow(row)
    reels.append(row)
    return row["reel_key"]


def last_views():
    """Latest windsor views per item id, to flag a Reel whose views at least doubled."""
    out = {}
    if os.path.exists(SNAP):
        for r in csv.DictReader(open(SNAP, encoding="utf-8")):
            if r["source"] == "windsor" and r["views"]:
                out[r["item_id"]] = float(r["views"])
    return out


def main():
    a = sys.argv[1:]
    morning, dry = "--morning" in a, "--dry-run" in a
    fx = a[a.index("--fixtures") + 1] if "--fixtures" in a else None
    findings, rows = [], []
    try:
        ig = windsor("instagram", IG_ACCOUNT, IG_FIELDS, 14, fx, date_from=IG_START)
        if is_placeholder(ig, "media_id"):
            raise PullError("Windsor paused our reads: it sent its plan text instead of numbers "
                            "(since 28 Dec 2026: 6 accounts connected, the free plan allows 1)")
        try:
            yt = windsor("youtube", YT_ACCOUNT, YT_FIELDS, 7, fx, date_from=YT_START)
            yt = [] if is_placeholder(yt, "video") else yt
        except PullError as e:  # YouTube often times out or runs out of quota: not fatal
            yt = []
            findings.append(f"YouTube skipped: {e}")
        acc = windsor("instagram", IG_ACCOUNT, ACC_FIELDS, 3, fx) if morning else []
    except PullError as e:
        msg = f"ERROR {e}"
        print(msg)
        if not dry:
            open(os.path.join(STATS, "LAST_PULL.txt"), "w").write(msg + "\n")
        return 2

    reels = load_reels()
    known = {r["ig_media_id"]: r["reel_key"] for r in reels if r["ig_media_id"]}
    yt_known = {r["yt_video_id"]: r["reel_key"] for r in reels if r["yt_video_id"]}
    prev = last_views()

    posts = []
    for m in sorted(ig, key=lambda m: str(m.get("timestamp", "")), reverse=True):
        mid = str(m["media_id"])
        is_reel = "/reel/" in str(m.get("media_permalink", "")) or m.get("media_product_type") == "REELS"
        if mid not in known and is_reel:
            if dry:
                known[mid] = "(new)"
            else:
                known[mid] = add_reel(reels, m)
            findings.append(f"new Reel added to reels.csv: {known[mid]}")
        if mid not in known:
            if len(posts) >= 4:
                continue
            posts.append(mid)
        row = dict(platform="ig", item_id=mid, source="windsor", views=num(m.get("media_views")),
                   reach=num(m.get("media_reach")), avg_watch_s=num(m.get("media_reel_avg_watch_time"), 0.001, 2),
                   skip_rate=num(m.get("media_reel_skip_rate")), shares=num(m.get("media_shares")),
                   saves=num(m.get("media_saved")), note="" if mid in known else f"IG post {m.get('media_permalink', '')}")
        if mid not in known:
            row.update(kind="post", posted_at_utc=str(m.get("timestamp", "")).replace("+0000", "Z"))
        rows.append(row)
        if mid in known and prev.get(mid) and row["views"] != "" and row["views"] >= 2 * prev[mid]:
            findings.append(f"{known[mid]} views doubled: {prev[mid]:.0f} -> {row['views']}")

    for v in yt:
        vid = str(v.get("video", ""))
        if not vid:
            continue
        row = dict(platform="yt", item_id=vid, source="windsor", views=num(v.get("views")),
                   avg_watch_s=num(v.get("average_view_duration"), 1, 2), likes=num(v.get("likes")),
                   shares=num(v.get("shares")), comments=num(v.get("comments")),
                   note=f"engaged_views {num(v.get('engaged_views'))}, avg view {num(v.get('average_view_percentage'), 1, 1)}%")
        if vid not in yt_known:
            row.update(kind="post", posted_at_utc=str(v.get("published_at", "")))
        rows.append(row)

    for d in acc:
        if not d.get("date"):
            continue
        vw, vn = num(d.get("views")), num(d.get("views_non_followers"))
        share = f" ({100 * vn / vw:.1f}%)" if vw and vn != "" else ""
        rows.append(dict(platform="ig", item_id=f"account-{d['date']}", kind="account", source="windsor",
                         views=vw, reach=num(d.get("reach")),
                         note=f"IG account day total {d['date']} (UTC day, may still fill in; followers_count "
                              f"{num(d.get('followers_count'))}): views from non-followers {vn}{share}, "
                              f"reach non-followers {num(d.get('reach_non_followers'))}"))

    cmd = [sys.executable, os.path.join(ROOT, "tools", "stats_append.py")] + (["--dry-run"] if dry else [])
    out = subprocess.run(cmd, input=json.dumps(rows), text=True, capture_output=True)
    if out.returncode:
        print(out.stderr.strip())
        return 1
    summary = [out.stdout.strip()] + findings
    print("\n".join(summary))
    if not dry:
        open(os.path.join(STATS, "LAST_PULL.txt"), "w").write(
            dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ ") + "; ".join(summary) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
