#!/usr/bin/env python3
"""Enforce Hamza's URL rule: never-pinned URLs first; repeats only once they run out, max once a week.

Rule (since 2026-12-17):
  1. Pin every never-pinned URL in queue.txt (queue order) before any repeat.
  2. Only when queue.txt has no never-pinned URL left may an already-pinned URL be pinned again,
     and only if its most recent pin is at least 7 days before the pin date (once a week at most).
  3. URLs in state/skip.txt are never pinned. A URL never appears twice in one day's set.

Usage:
  check_urls.py --pick N [--date YYYY-MM-DD]  # print the next N URLs to pin (unique first, then repeats)
  check_urls.py [--date YYYY-MM-DD] URL ...   # before making pins: are these URLs allowed?
  check_urls.py --csv csv/DATE.csv            # before pushing a CSV: are its links allowed on DATE?

"Already pinned" = every url in state/log.json, every <item> link in feeds/*.xml, every Link in
csv/*.csv and every url in state/replacements.json (re-made pins), each with its pin date (rows of the date being checked are ignored). URLs are compared
lowercased, without trailing slash and ignoring the /fantasy-character-names/ prefix.
Exits 1 and lists the offenders if any URL breaks the rule.
"""
import csv, datetime, glob, json, os, re, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
REPEAT_DAYS = 7


def norm(u):
    return u.strip().lower().rstrip("/").replace("/fantasy-character-names/", "/")


def skipped():
    return {norm(l) for l in open(os.path.join(HERE, "state", "skip.txt"))
            if l.strip() and not l.startswith("#")}


def last_pins(exclude_date=None):
    """norm(url) -> most recent pin date (YYYY-MM-DD) before/other than exclude_date."""
    seen = {}

    def add(u, d):
        if d == exclude_date:
            return
        k = norm(u)
        if d and (k not in seen or d > seen[k]):
            seen[k] = d

    for e in json.load(open(os.path.join(HERE, "state", "log.json"))):
        add(e["url"], e.get("date"))
    for f in glob.glob(os.path.join(HERE, "feeds", "*.xml")):
        for item in re.findall(r"<item>.*?</item>", open(f, encoding="utf-8").read(), re.S):
            m = re.search(r"/pins/(\d{4}-\d{2}-\d{2})/", item)
            for link in re.findall(r"<link>(.*?)</link>", item):
                add(link, m.group(1) if m else "0000-00-00")
    for f in glob.glob(os.path.join(HERE, "csv", "*.csv")):
        d = os.path.splitext(os.path.basename(f))[0]
        for r in csv.DictReader(open(f, encoding="utf-8")):
            add(r["Link"], d)
    rp = os.path.join(HERE, "state", "replacements.json")  # re-made pins (csv/replacements/) count on their date
    if os.path.exists(rp):
        for e in json.load(open(rp)):
            add(e["url"], e.get("date"))
    return seen


def pinned(exclude_date=None, exclude_csv=None):
    """Back-compat: norm(url) -> where it was pinned (log date / skip.txt)."""
    seen = {k: f"pinned {d}" for k, d in last_pins(exclude_date).items()}
    for k in skipped():
        seen[k] = "skip.txt"
    return seen


def queue():
    out, keys = [], set()
    for l in open(os.path.join(HERE, "queue.txt")):
        l = l.strip()
        if l.startswith("http") and norm(l) not in keys:
            out.append(l)
            keys.add(norm(l))
    return out


def days_between(a, b):
    return (datetime.date.fromisoformat(b) - datetime.date.fromisoformat(a)).days


def unique_left(seen, skip, exclude=()):
    ex = {norm(u) for u in exclude}
    return [u for u in queue() if norm(u) not in seen and norm(u) not in skip and norm(u) not in ex]


def check(urls, date):
    seen, skip = last_pins(exclude_date=date), skipped()
    left = unique_left(seen, skip, exclude=urls)
    bad, repeats = [], []
    for u in urls:
        k = norm(u)
        if k in skip:
            bad.append(f"{u}  (in skip.txt - never pin)")
        elif k in seen:
            gap = days_between(seen[k], date) if seen[k] != "0000-00-00" else 999
            if left:
                bad.append(f"{u}  (already pinned {seen[k]}; {len(left)} never-pinned URLs still left, "
                           f"first: {left[0]})")
            elif gap < REPEAT_DAYS:
                bad.append(f"{u}  (last pinned {seen[k]}, only {gap} days ago; repeats need {REPEAT_DAYS}+)")
            else:
                repeats.append(f"{u}  (repeat, last pinned {seen[k]})")
    bad += [f"{u}  (twice in this set)" for u, n in Counter(norm(x) for x in urls).items() if n > 1]
    return bad, repeats


def pick(n, date):
    seen, skip = last_pins(exclude_date=date), skipped()
    picks = unique_left(seen, skip)[:n]
    if len(picks) < n:  # never-pinned URLs exhausted: weekly repeats in queue (demand) order
        for u in queue():
            k = norm(u)
            if len(picks) >= n:
                break
            if k in seen and k not in skip and seen[k] != date and \
                    (seen[k] == "0000-00-00" or days_between(seen[k], date) >= REPEAT_DAYS):
                picks.append(u)
    return picks, seen


def main():
    args = sys.argv[1:]
    date = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    if "--date" in args:
        i = args.index("--date")
        date = args[i + 1]
        del args[i:i + 2]
    if args[:1] == ["--pick"]:
        picks, seen = pick(int(args[1]), date)
        for u in picks:
            print(u + (f"   # REPEAT (last pinned {seen[norm(u)]})" if norm(u) in seen else ""))
        if len(picks) < int(args[1]):
            print(f"# only {len(picks)} URLs allowed on {date}", file=sys.stderr)
        return
    if args[:1] == ["--csv"]:
        path = args[1]
        date = os.path.splitext(os.path.basename(path))[0]
        urls = [r["Link"] for r in csv.DictReader(open(path, encoding="utf-8"))]
    else:
        urls = args
    bad, repeats = check(urls, date)
    if bad:
        print("URL RULE BROKEN - do not pin:\n  " + "\n  ".join(bad))
        sys.exit(1)
    if repeats:
        print(f"OK: {len(urls)} URLs allowed ({len(repeats)} weekly repeats):\n  " + "\n  ".join(repeats))
    else:
        print(f"OK: {len(urls)} URLs never pinned before")


if __name__ == "__main__":
    main()
