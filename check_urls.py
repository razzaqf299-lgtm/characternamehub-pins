#!/usr/bin/env python3
"""Refuse any pin URL that was already pinned before.

Usage:
  check_urls.py URL [URL ...]      # before making pins: are these URLs still unused?
  check_urls.py --csv csv/DATE.csv # before pushing a CSV: none of its links pinned on an earlier day

"Already pinned" = every url in state/log.json (except rows of the CSV's own date), every URL in
state/skip.txt, every <item> link in feeds/*.xml (except
items whose image is from the CSV's own date), and every Link in the other csv/*.csv files.
URLs are compared lowercased, without trailing slash and ignoring the /fantasy-character-names/ prefix.
Exits 1 and lists the offenders if any URL repeats (also within the given set).
"""
import csv, glob, json, os, re, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))


def norm(u):
    return u.strip().lower().rstrip("/").replace("/fantasy-character-names/", "/")


def pinned(exclude_date=None, exclude_csv=None):
    seen = {}
    for e in json.load(open(os.path.join(HERE, "state", "log.json"))):
        if e.get("date") != exclude_date:
            seen[norm(e["url"])] = f"log {e.get('date')}"
    for l in open(os.path.join(HERE, "state", "skip.txt")):
        if l.strip() and not l.startswith("#"):
            seen[norm(l)] = "skip.txt"
    for f in glob.glob(os.path.join(HERE, "feeds", "*.xml")):
        for item in re.findall(r"<item>.*?</item>", open(f, encoding="utf-8").read(), re.S):
            if exclude_date and f"/pins/{exclude_date}/" in item:
                continue  # the CSV day's own feed record
            for link in re.findall(r"<link>(.*?)</link>", item):
                seen.setdefault(norm(link), "feed " + os.path.basename(f))
    for f in glob.glob(os.path.join(HERE, "csv", "*.csv")):
        if exclude_csv and os.path.abspath(f) == os.path.abspath(exclude_csv):
            continue
        for r in csv.DictReader(open(f, encoding="utf-8")):
            seen.setdefault(norm(r["Link"]), "csv " + os.path.basename(f))
    return seen


def main():
    args = sys.argv[1:]
    if args[:1] == ["--csv"]:
        path = args[1]
        date = os.path.splitext(os.path.basename(path))[0]
        urls = [r["Link"] for r in csv.DictReader(open(path, encoding="utf-8"))]
        seen = pinned(exclude_date=date, exclude_csv=path)
    else:
        urls, seen = args, pinned()
    bad = [f"{u}  (already pinned: {seen[norm(u)]})" for u in urls if norm(u) in seen]
    bad += [f"{u}  (twice in this set)" for u, n in Counter(norm(x) for x in urls).items() if n > 1]
    if bad:
        print("REPEATED URL - do not pin:\n  " + "\n  ".join(bad))
        sys.exit(1)
    print(f"OK: {len(urls)} URLs never pinned before")


if __name__ == "__main__":
    main()
