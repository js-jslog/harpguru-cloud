#!/usr/bin/env python3
"""Counts harpguru.com's page views from CloudFront's request logs in S3.

A stopgap until Phase D's Athena table: it downloads the log files and counts
them in Python, which is fine at this site's traffic but won't scale. It only
reads: the bucket name comes from HarpguruSite's outputs, and the files go to
a cache under ~/.cache, never into the repo. Signed in to the workload account:

  AWS_PROFILE=harpguru scripts/traffic.py              # a row per day, 14 days
  AWS_PROFILE=harpguru scripts/traffic.py --days 30
  AWS_PROFILE=harpguru scripts/traffic.py --hours 48   # a row per hour
  AWS_PROFILE=harpguru scripts/traffic.py --referrers  # where views came from

What it counts, and what it can't:

- A page view is a GET answered 200 or 304 with HTML. The widget's scripts,
  fonts and images under /w/, and the .well-known files, aren't pages.
- "People" drops two kinds of robot. One kind names itself in its user agent.
  The other claims to be a browser but fetches five or more pages within five
  seconds from one user agent and country. What is left is still an estimate:
  some monitors use a browser's user agent and call slowly, and stay in.
- The logs hold no IP addresses (since 2026-11-27, see site/privacy.html), so
  this counts views, not visitors.
- Moving between tunings in the library's drawer happens inside the page, so
  it isn't a new request and isn't counted. A /t/ view is someone arriving.
- A /s/ link opened by the app on a phone that has it never reaches
  CloudFront, so /s/ counts only the links opened in a browser.
- "Library clicks" are /t/ views whose referrer is the landing page: clicks
  on its tuning library card, live since 2026-12-26 21:55 UTC.
"""

import argparse
import gzip
import json
import os
import re
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import unquote

STACK = "HarpguruSite"
OUTPUT = "RequestLogsBucketName"
PREFIX = "cloudfront"  # REQUEST_LOG_PREFIX in lib/request-logs-stack.ts
CACHE = Path.home() / ".cache" / "harpguru-request-logs"

DECLARED_BOT = re.compile(
    r"bot|crawl|spider|slurp|scan|censys|expanse|zgrab|curl|wget|python|"
    r"go-http|okhttp|java/|libwww|axios|node-fetch|httpx|headless|"
    r"facebookexternalhit|preview|monitor|semrush|ahrefs|bytespider|petal|"
    r"gptbot|claude|perplexity|scouter|rescue|palo alto",
    re.I,
)
BURST_PAGES, BURST_SECONDS = 5, 5
PAGE_TYPES = ["/", "/t/", "/s/", "/e/", "/privacy"]


def aws(*args):
    result = subprocess.run(["aws", *args], capture_output=True, text=True)
    if result.returncode != 0:
        sys.exit(f"aws {' '.join(args[:2])} failed:\n{result.stderr.strip()}")
    return result.stdout.strip()


def sync(days):
    bucket = aws(
        "cloudformation", "describe-stacks", "--stack-name", STACK,
        "--query", f"Stacks[0].Outputs[?OutputKey=='{OUTPUT}'].OutputValue",
        "--output", "text",
    )
    today = datetime.now(timezone.utc).date()
    # Folders are year=YYYY/month=MM/day=DD (REQUEST_LOG_SUFFIX). A day's
    # folder only gains files, so the earlier ones are skipped once cached.
    for n in range(days, -1, -1):
        d = today - timedelta(days=n)
        part = f"year={d:%Y}/month={d:%m}/day={d:%d}"
        local = CACHE / part
        if local.exists() and n > 1:
            continue
        aws("s3", "sync", f"s3://{bucket}/{PREFIX}/{part}/", str(local), "--only-show-errors")


def records(since):
    for f in CACHE.glob("year=*/month=*/day=*/*.gz"):
        with gzip.open(f, "rt") as lines:
            for line in lines:
                r = json.loads(line)
                ts = datetime.fromisoformat(f"{r['date']}T{r['time']}")
                if ts >= since:
                    r["ts"] = ts
                    yield r


def is_page(r):
    return (
        r["cs-method"] == "GET"
        and r["sc-status"] in ("200", "304")
        and r["sc-content-type"].startswith("text/html")
    )


def page_type(path):
    for t in ("/t/", "/s/", "/e/"):
        if path.startswith(t):
            return t
    return path if path in PAGE_TYPES else "other"


def referrer(r):
    ref = unquote(r["cs(Referer)"])
    if ref == "-":
        return "none"
    if "reddit" in ref:
        return "reddit"
    if re.match(r"^(http://|https://www\.)(www\.)?harpguru\.com", ref):
        return "redirect from http:// or www."
    if "harpguru.com" in ref:
        return "harpguru.com"
    host = re.sub(r"^[a-z-]+://(www\.)?", "", ref).split("/")[0]
    return host or ref


def mark_people(pages):
    """Sets r['person'] on each page view, by the rules in the docstring."""
    by_agent = defaultdict(list)
    for r in pages:
        agent = unquote(r["cs(User-Agent)"])
        r["person"] = agent != "-" and not DECLARED_BOT.search(agent)
        by_agent[(agent, r["c-country"])].append(r)
    for views in by_agent.values():
        views.sort(key=lambda r: r["ts"])
        start = 0
        for end in range(len(views)):
            while (views[end]["ts"] - views[start]["ts"]).total_seconds() > BURST_SECONDS:
                start += 1
            if end - start + 1 >= BURST_PAGES:
                for r in views[start : end + 1]:
                    r["person"] = False


def is_library_click(r):
    return r["path"].startswith("/t/") and unquote(r["cs(Referer)"]).rstrip("/") in (
        "https://harpguru.com",
        "http://harpguru.com",
    )


def table(rows, bucket_of, label):
    head = f"{label:<16}{'requests':>9}{'pages':>7}{'people':>8}  " + "".join(
        f"{t:>9}" for t in PAGE_TYPES
    ) + f"{'reddit':>8}{'library':>9}"
    print(head)
    print(" " * 40 + "people, by page".center(9 * len(PAGE_TYPES)) + f"{'people':>8}{'clicks':>9}")
    buckets = defaultdict(list)
    for r in rows:
        buckets[bucket_of(r["ts"])].append(r)
    for key in sorted(buckets):
        rs = buckets[key]
        people = [r for r in rs if r.get("person")]
        types = Counter(page_type(r["path"]) for r in people)
        print(
            f"{key:<16}{len(rs):>9}{sum(is_page(r) for r in rs):>7}{len(people):>8}  "
            + "".join(f"{types[t]:>9}" for t in PAGE_TYPES)
            + f"{sum(referrer(r) == 'reddit' for r in people):>8}"
            + f"{sum(is_library_click(r) for r in people):>9}"
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--days", type=int, default=14, help="days to show, by UTC date")
    parser.add_argument("--hours", type=int, help="show a row per hour for this many hours instead")
    parser.add_argument("--referrers", action="store_true", help="also list where people's views came from")
    args = parser.parse_args()

    days = args.days if args.hours is None else args.hours // 24 + 1
    sync(days)
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    since = (
        now - timedelta(hours=args.hours)
        if args.hours
        else datetime.combine(now.date() - timedelta(days=days - 1), datetime.min.time())
    )
    rows = list(records(since))
    if not rows:
        sys.exit("No log records in that range.")
    for r in rows:
        r["path"] = r["cs-uri-stem"]
    mark_people([r for r in rows if is_page(r)])

    if args.hours:
        table(rows, lambda ts: f"{ts:%m-%d %H}:00", "hour (UTC)")
    else:
        table(rows, lambda ts: f"{ts:%Y-%m-%d %a}", "day (UTC)")
    print(f"\nNewest record: {max(r['ts'] for r in rows):%Y-%m-%d %H:%M:%S} UTC. Logs arrive within minutes.")

    if args.referrers:
        refs = Counter(referrer(r) for r in rows if r.get("person"))
        print("\nWhere people's views came from:")
        for ref, n in refs.most_common(15):
            print(f"  {n:>5}  {ref}")


if __name__ == "__main__":
    main()
