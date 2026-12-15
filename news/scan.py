#!/usr/bin/env python3
"""Daily scan of Danish news about DSB, Movia, Metroselskabet (+ Rejsekort,
kontrolafgifter). Stdlib only, no AI, no keys.

  python3 news/scan.py --state DIR [--days 2] [--date YYYY-MM-DD]

Reads news/sources.json, fetches Bing News RSS (Danish market) and Danish
outlet RSS feeds, keeps items that name one of the companies, drops items
already seen, and writes into DIR:
  digest/YYYY-MM-DD.md   human-readable digest (Danish headlines)
  latest.json            today's new items in three buckets: rules, disruption, other
  seen.json              keys already reported (kept 45 days)

"rules" = tickets, prices, fines, check-in, apps, rules, compensation: the
video candidates a person or Claude looks at. "disruption" = cancellations,
replacement buses, timetable changes. "other" = anything else naming a company. Nothing here is
checked: every fact must be checked in the article before it is used.
"""
import argparse
import datetime as dt
import difflib
import email.utils
import hashlib
import html
import json
import os
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
UA = "Mozilla/5.0 (compatible; afgiftsklage-news-scan/1.0)"
CPH = dt.timezone(dt.timedelta(hours=1))  # CET; good enough for a date stamp

# Which company an item is about. Case-sensitive where the word is an acronym.
ENTITIES = [
    ("DSB", re.compile(r"\bDSB\b")),
    ("S-tog", re.compile(r"\bS-tog", re.I)),
    ("Movia", re.compile(r"\bMovia\b", re.I)),
    ("Metro", re.compile(r"\bMetroselskabet|\bMetro Service|\bmetro(en|ens|stationer?|stationen|linje\w*|tog\w*)?\b|\bCityring", re.I)),
    ("Letbane", re.compile(r"\bletbane", re.I)),
    ("Rejsekort", re.compile(r"\bRejsekort|\bBasiskort|\bRejseplanen\b")),
    ("Kontrolafgift", re.compile(r"\bkontrolafgift|\bbilletkontrol|\bkontrollør|\bstikprøvekontrol|\bplankeværk", re.I)),
    ("Ankenævnet", re.compile(r"Ankenævnet for Bus", re.I)),
]

# Rules, tickets, prices, fines, apps: the video candidates.
RULES = re.compile(
    r"kontrolafgift|billetkontrol|bøde|billet|takst|pris(?:stigning|er|en)?\b|dyrere|billigere|rabat|"
    r"rejsekort|basiskort|check(?:e)? ?ind|checke? ud|\bapp(?:en|s)?\b|pendlerkort|periodekort|"
    r"ungdomskort|pensionist|rejseregler|ankenævn|klage|erstatning|rejsetidsgaranti|refusion|"
    r"kompensation|nye regler|ny regel|regler|cykel|cykler|hund|barnevogn|kontrollør|stewards?|"
    r"pladsbillet|gratis", re.I)
# Service changes a passenger feels: second tier.
DISRUPTION = re.compile(
    r"aflys|lukke[rs]?\b|lukning|lukket|sporarbejde|togbus|køreplan|nedbrud|driftsforstyrr|"
    r"fejl|strejke|forsinke|forsinkelse|ny linje|buslinje|nyt stop|stoppested|nattog|"
    r"kører ikke|holder stille|signalfejl|rejsetid", re.I)

# Drop: Norwegian DSB (Direktoratet for samfunnssikkerhet) and other noise.
NOISE = re.compile(r"\bbrann|brannfare|samfunnssikkerhet|\bNorge\b|\bnorsk|\bikkje\b|\bdei\b|"
                   r"Paris|London|New York|Stockholm(s)? tunnelbana|sponseret", re.I)
# Parking fines also say "kontrolafgift": drop unless a transit company is named.
PARKING = re.compile(r"\bp-selskab|parkering|p-afgift|p-bøde|p-vagt", re.I)


def fetch(url, timeout=25):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def text(s):
    s = html.unescape(re.sub(r"<[^>]+>", " ", s or ""))
    return re.sub(r"\s+", " ", s).strip()


def unwrap_bing(link):
    q = urllib.parse.urlparse(link)
    if "bing.com" in q.netloc:
        u = urllib.parse.parse_qs(q.query).get("url")
        if u:
            return u[0]
    return link


def parse_date(s):
    if not s:
        return None
    try:
        d = email.utils.parsedate_to_datetime(s)
        return d if d.tzinfo else d.replace(tzinfo=dt.timezone.utc)
    except Exception:
        pass
    try:
        return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
    except Exception:
        return None


def items_from(xml_bytes, default_source):
    root = ET.fromstring(xml_bytes)
    out = []
    for it in root.iter("item"):
        src = it.findtext("source") or it.findtext("{http://www.bing.com/news/search}Source") or default_source
        out.append({
            "title": text(it.findtext("title")),
            "link": unwrap_bing((it.findtext("link") or "").strip()),
            "summary": text(it.findtext("description"))[:400],
            "published": parse_date(it.findtext("pubDate")),
            "source": text(src),
        })
    atom = "{http://www.w3.org/2005/Atom}"
    for it in root.iter(atom + "entry"):
        link = it.find(atom + "link")
        out.append({
            "title": text(it.findtext(atom + "title")),
            "link": (link.get("href") if link is not None else ""),
            "summary": text(it.findtext(atom + "summary"))[:400],
            "published": parse_date(it.findtext(atom + "updated") or it.findtext(atom + "published")),
            "source": default_source,
        })
    return out


def norm_url(u):
    p = urllib.parse.urlparse(u)
    return (p.netloc.lower().removeprefix("www.") + p.path.rstrip("/")).lower()


def norm_title(t):
    return re.sub(r"[^a-zæøå0-9 ]", "", t.lower()).strip()


def key(item):
    return hashlib.sha1(norm_url(item["link"]).encode()).hexdigest()[:16]


def classify(item):
    hay = item["title"] + " " + item["summary"]
    if NOISE.search(hay) or NOISE.search(item["link"]):
        return None
    ents = [name for name, rx in ENTITIES if rx.search(hay)]
    if not ents:
        return None
    if PARKING.search(hay) and not set(ents) - {"Kontrolafgift"}:
        return None
    rules = sorted({m.group(0).lower() for m in RULES.finditer(hay)})
    disr = sorted({m.group(0).lower() for m in DISRUPTION.finditer(hay)})
    if re.search(r"bagsiden|satire|/debat/|kronik", item["link"], re.I):
        item["title"] = "(SATIRE/DEBAT?) " + item["title"]
    item["about"] = ents
    item["why"] = (rules + disr)[:6]
    item["bucket"] = "rules" if rules else "disruption" if disr else "other"
    return item


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", required=True, help="folder for digest/, latest.json, seen.json")
    ap.add_argument("--days", type=float, default=2.0, help="only items published in the last N days")
    ap.add_argument("--date", help="digest date (default today, Danish time)")
    ap.add_argument("--no-seen", action="store_true", help="ignore and do not update seen.json")
    a = ap.parse_args()

    cfg = json.load(open(os.path.join(HERE, "sources.json"), encoding="utf-8"))
    now = dt.datetime.now(dt.timezone.utc)
    day = a.date or now.astimezone(CPH).date().isoformat()
    cutoff = now - dt.timedelta(days=a.days)
    os.makedirs(os.path.join(a.state, "digest"), exist_ok=True)
    seen_path = os.path.join(a.state, "seen.json")
    seen = {} if a.no_seen or not os.path.exists(seen_path) else json.load(open(seen_path))

    raw, errors = [], []
    for q in cfg["bing_queries"]:
        url = "https://www.bing.com/news/search?" + urllib.parse.urlencode(
            {"q": q, "format": "rss", "cc": "dk", "setlang": "da", "mkt": "da-DK", "qft": 'sortbydate="1"'})
        try:
            for it in items_from(fetch(url), "Bing"):
                # Bing: keep Danish sites only (drops Norwegian/Swedish hits)
                host = urllib.parse.urlparse(it["link"]).netloc.lower()
                if host.endswith(".dk"):
                    it["source"] = host.removeprefix("www.")
                    raw.append(it)
        except Exception as e:
            errors.append(f"bing '{q}': {e}")
    for name, url in cfg["feeds"].items():
        try:
            for it in items_from(fetch(url), name):
                it["source"] = name if it["source"] in ("", "Bing") else it["source"]
                raw.append(it)
        except Exception as e:
            errors.append(f"{name}: {e}")

    kept, titles = [], []
    for it in raw:
        if not it["title"] or not it["link"]:
            continue
        if it["published"] and it["published"] < cutoff:
            continue
        if it["published"] is None:
            continue  # undated items can't be placed in a daily scan
        k = key(it)
        if k in seen or any(x["key"] == k for x in kept):
            continue
        nt = norm_title(it["title"])
        if any(difflib.SequenceMatcher(None, nt, t).ratio() > 0.82 for t in titles):
            continue
        if not classify(it):
            continue
        it["key"] = k
        kept.append(it)
        titles.append(nt)

    kept.sort(key=lambda x: x["published"], reverse=True)
    groups = {b: [x for x in kept if x["bucket"] == b] for b in ("rules", "disruption", "other")}
    heads = {"rules": "Regler, billetter, priser, kontrolafgifter (videokandidater)",
             "disruption": "Drift: aflysninger, togbusser, køreplaner",
             "other": "Andet om selskaberne"}

    def row(x):
        when = x["published"].astimezone(CPH).strftime("%d %b %H:%M")
        why = f" _(nøgleord: {', '.join(x['why'])})_" if x["why"] else ""
        return f"- **{x['title']}** ({x['source']}, {when}; {'/'.join(x['about'])}){why}\n  {x['link']}"

    md = [f"# Transportnyheder {day}", "",
          f"Nye artikler de sidste {a.days:g} døgn om DSB, Movia, Metro, Rejsekort og kontrolafgifter. "
          "Intet her er tjekket: læs artiklen og find kilden før noget bruges i en video.", ""]
    for b, rows in groups.items():
        md += [f"## {heads[b]} ({len(rows)})", ""] + ([row(x) for x in rows] or ["- Ingen i dag."]) + [""]
    if errors:
        md += ["", "## Kilder der fejlede", ""] + [f"- {e}" for e in errors]
    md_path = os.path.join(a.state, "digest", f"{day}.md")
    open(md_path, "w", encoding="utf-8").write("\n".join(md) + "\n")

    def js(x):
        return {k: (v.isoformat() if isinstance(v, dt.datetime) else v) for k, v in x.items()}
    latest = {"date": day, "generated_utc": now.isoformat(timespec="seconds"),
              "counts": {**{b: len(r) for b, r in groups.items()}, "fetched": len(raw)},
              **{b: [js(x) for x in r] for b, r in groups.items()},
              "errors": errors}
    json.dump(latest, open(os.path.join(a.state, "latest.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    if not a.no_seen:
        for x in kept:
            seen[x["key"]] = day
        old = (now - dt.timedelta(days=45)).date().isoformat()
        seen = {k: v for k, v in seen.items() if v >= old}
        json.dump(seen, open(seen_path, "w"), indent=0, sort_keys=True)

    print(f"{day}: {len(groups['rules'])} rules, {len(groups['disruption'])} disruption, {len(groups['other'])} other, {len(raw)} fetched, {len(errors)} source errors -> {md_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
