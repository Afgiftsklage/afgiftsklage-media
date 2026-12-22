#!/usr/bin/env python3
"""Daily AI + tools news collector for the weekly "can we improve our systems?" check.
Stdlib only, no AI, no keys. Runs in the same GitHub Action as scan.py.

  python3 news/ai_scan.py --state DIR [--days 2]

Idea (Mads 17 Dec 2026, from Aiden Johnston's Reel DhCZ3VSz37_): follow a few
good sources, let a bot read the firehose for you, and don't rewrite your
systems every week. This script is the bot's reading list; a weekly Claude task
judges it (max 3 proposals, default "change nothing").

Reads news/sources-ai.json:
  stack    changelogs of tools we use (Claude Code, ElevenLabs, Remotion,
           Blender, Netlify, Stripe, Scaleway/Gemma, Meta API, ...): all new items kept
  curated  a few people/newsletters (AINews, Simon Willison, Karpathy, ...):
           kept only when they name our stack or a big AI keyword
Writes into DIR/ai/:
  digest/YYYY-MM-DD.md   readable list
  latest.json            today's new items, buckets "stack" and "watch"
  week.json              rolling last 8 days (what the weekly check reads)
  seen.json              keys already reported (60 days) + known page links
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)  # scan.py sits next to this file (python -I drops the script dir)
from scan import CPH, fetch, items_from, key, norm_title, text  # noqa: E402

AIWORDS = re.compile(r"\bAI\b|\bLLMs?\b|\bGPT|gemini|claude|openai|anthropic|\bmodels?\b|agent", re.I)


def page_links(url, prefix):
    """Article links on a page with no feed (e.g. anthropic.com/news). Undated."""
    raw = fetch(url).decode("utf-8", "replace")
    base = "{0.scheme}://{0.netloc}".format(urllib.parse.urlparse(url))
    slugs = []
    for m in re.finditer(r'href="(%s[a-z0-9][a-z0-9-]+)"' % re.escape(prefix), raw):
        if m.group(1) not in slugs:
            slugs.append(m.group(1))
    return [{"title": s.rsplit("/", 1)[-1].replace("-", " ").capitalize(), "link": base + s,
             "summary": "", "published": None, "source": ""} for s in slugs]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", required=True)
    ap.add_argument("--days", type=float, default=2.0)
    ap.add_argument("--date")
    ap.add_argument("--no-seen", action="store_true")
    a = ap.parse_args()

    cfg = json.load(open(os.path.join(HERE, "sources-ai.json"), encoding="utf-8"))
    systems = {k: re.compile(v, re.I) for k, v in cfg["systems"].items()}
    big = re.compile(cfg["big_ai"], re.I)
    cskip = re.compile(cfg["curated_skip"], re.I)
    hype = re.compile(cfg["hype"], re.I)
    now = dt.datetime.now(dt.timezone.utc)
    day = a.date or now.astimezone(CPH).date().isoformat()
    cutoff = now - dt.timedelta(days=a.days)
    out = os.path.join(a.state, "ai")
    os.makedirs(os.path.join(out, "digest"), exist_ok=True)
    seen_path = os.path.join(out, "seen.json")
    seen = {"keys": {}, "pages": {}}
    if not a.no_seen and os.path.exists(seen_path):
        seen = json.load(open(seen_path))

    raw, errors = [], []
    for name, s in cfg["stack"].items():
        try:
            if s.get("page"):
                found = page_links(s["url"], s["page"])
                known = seen["pages"].get(name)
                if known is None:  # first run: remember what is there, report nothing
                    seen["pages"][name] = [x["link"] for x in found]
                    continue
                new = [x for x in found if x["link"] not in known]
                seen["pages"][name] = (known + [x["link"] for x in new])[-400:]
                for x in new:
                    x["published"] = now  # first seen today
                got = new
            else:
                got = items_from(fetch(s["url"]), name)
            only = re.compile(s["only"], re.I) if s.get("only") else None
            skip = re.compile(s["skip"], re.I) if s.get("skip") else None
            for it in got:
                if only and not only.search(it["title"] + " " + it["summary"]):
                    continue
                if skip and skip.search(it["title"]):
                    continue
                it.update(source=name, kind="stack", home=s["system"])
                raw.append(it)
        except Exception as e:
            errors.append(f"{name}: {e}")
    for name, url in cfg["curated"].items():
        try:
            for it in items_from(fetch(url), name):
                it.update(source=name, kind="curated", home=None)
                raw.append(it)
        except Exception as e:
            errors.append(f"{name}: {e}")

    kept, titles = [], set()
    for it in raw:
        if not it["title"] or not it["link"] or not it["published"] or it["published"] < cutoff:
            continue
        k = key(it)
        nt = norm_title(it["title"])
        if k in seen["keys"] or nt in titles:
            continue
        hay = it["title"] + " " + it["summary"]
        hits = [n for n, rx in systems.items() if rx.search(hay)]
        if it["home"] and it["home"] not in hits:
            hits.insert(0, it["home"])
        if it["kind"] == "curated":
            if cskip.search(it["title"]):
                continue  # bare version releases and side-project series
            if "Hacker News" in it["source"] and not AIWORDS.search(hay):
                continue
            if not hits and not big.search(hay):
                continue
        it["systems"] = hits
        it["bucket"] = "stack" if hits else "watch"
        it["hype"] = bool(hype.search(hay))
        it["key"] = k
        it["summary"] = text(it["summary"])[:300]
        kept.append(it)
        titles.add(nt)

    groups = {b: sorted([x for x in kept if x["bucket"] == b], key=lambda x: x["published"], reverse=True)
              for b in ("stack", "watch")}

    def js(x):
        return {k: (v.isoformat() if isinstance(v, dt.datetime) else v)
                for k, v in x.items() if k not in ("home",)}

    def row(x):
        when = x["published"].astimezone(CPH).strftime("%d %b")
        tag = f" [{', '.join(x['systems'])}]" if x["systems"] else ""
        flag = " (HYPE?)" if x["hype"] else ""
        return f"- **{x['title']}**{flag} ({x['source']}, {when}){tag}\n  {x['link']}"

    md = [f"# AI + tools news {day}", "",
          "New items from tool changelogs we use and a few curated AI sources. Nothing here is checked "
          "or approved; the weekly check decides what (if anything) is worth changing.", ""]
    heads = {"stack": "Touches our systems", "watch": "Big AI news (just watch)"}
    for b, rows in groups.items():
        md += [f"## {heads[b]} ({len(rows)})", ""] + ([row(x) for x in rows] or ["- None today."]) + [""]
    if errors:
        md += ["## Sources that failed", ""] + [f"- {e}" for e in errors]
    open(os.path.join(out, "digest", f"{day}.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")

    latest = {"date": day, "generated_utc": now.isoformat(timespec="seconds"),
              "counts": {**{b: len(r) for b, r in groups.items()}, "fetched": len(raw)},
              **{b: [js(x) for x in r] for b, r in groups.items()}, "errors": errors}
    json.dump(latest, open(os.path.join(out, "latest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    week_path = os.path.join(out, "week.json")
    week = [] if a.no_seen or not os.path.exists(week_path) else json.load(open(week_path))["items"]
    wk = now - dt.timedelta(days=8)
    week = [x for x in week if dt.datetime.fromisoformat(x["published"]) >= wk]
    have = {x["key"] for x in week}
    week += [js(x) for x in kept if x["key"] not in have]
    week.sort(key=lambda x: (x["bucket"] != "stack", dt.datetime.fromisoformat(x["published"])))
    json.dump({"updated": day, "days": 8, "items": week}, open(week_path, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    if not a.no_seen:
        for x in kept:
            seen["keys"][x["key"]] = day
        old = (now - dt.timedelta(days=60)).date().isoformat()
        seen["keys"] = {k: v for k, v in seen["keys"].items() if v >= old}
        json.dump(seen, open(seen_path, "w"), indent=0, sort_keys=True)

    print(f"{day} AI: {len(groups['stack'])} stack, {len(groups['watch'])} watch, {len(raw)} fetched, "
          f"{len(errors)} source errors")
    return 0


if __name__ == "__main__":
    sys.exit(main())
