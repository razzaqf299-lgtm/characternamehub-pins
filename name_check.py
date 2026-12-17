#!/usr/bin/env python3
"""Catch robotic-looking names on list pins (Hamza's rule since 2026-12-17).

The site's generators glue word parts together, so a random sample often shows the same part again and
again (Vajros / Vajren / Vajrah, Dice Venom / Jazz Venom), the same surname twice (Asher Digby, Greta
Digby), rhyming full names (Tiller Miller) or stutters (Ankhankh, Rigri). Pins must not show those.

Usage:
  name_check.py state/data/SLUG.json            # check the 12 male + 12 female names in a prep file
  name_check.py --spec work/SLUG.spec.json      # check a compose spec before composing
  name_check.py --pick POOL.json [--out FILE]   # pick 12 + 12 clean names from an extract.js pool
                                                # (POOL = output of `node extract.js page.html 250`)
A spec may carry "name_check": {"cross": false, "titles": ["exarch", ...]} when --pick reported that the
pool is too small (each word part then only has to be unique within its own column) or the tool uses
rank titles. Use it only for those cases.
Exits 1 and lists the problems if any are found.

Checks (case-insensitive, across BOTH columns of a pin):
  - the same name, first name or surname appears twice (particles like "D." / "of" / "the" ignored)
  - two names share their first 4+ letters (Kalle / Kalleus, Jishinma / Jishinki), or their first 3
    letters when one has 6 letters or less (Onnyn / Onnog, Ratwyn / Ratette), or their first 2 when
    one has 4 letters or less (Iwok / Iwar, Iwka / Iweth); the 3- and 2-letter rules apply to the
    first word of each name (given names), the 4-letter rule to every word
  - 3+ surnames or epithets in a pin start with the same 3 letters (Ashroot / Ashveil / Ashbane)
  - a word part is reused: one name contains another name's 5+ letter part (Wilheart in Thornheart
    is fine as an ending, but Hawthorn / Thornton or Tsukiyama / Fuyutsuki is not)
  - 3+ names in a column end with the same 4 letters, 4+ with the same 3, or 5+ with the same 2
    (checked on the last word; for two-word names the first word gets the 4- and 3-letter rules too)
    (-ethil, -orin, -gos, -ag)
  - a multi-word name whose words rhyme (last 3 letters equal: Tiller Miller)
  - a stutter: a 3+ letter chunk repeated back to back (Ankhankh) or a short name that starts and
    ends with the same 2 letters (Rigri)
  When picking, words used by 20%+ of the pool (ranks like "Captain", clan names like "Urdnot") are
  treated as titles and may repeat.
These are structural checks only. Still look at every list and swap out anything that reads like a
random English word glued on (Voltwire, Sanction) or doesn't fit the tool's world.
"""
import json
import os
import random
import re
import sys
from collections import Counter

PARTICLES = {"d", "d.", "of", "the", "von", "van", "de", "la", "le", "da", "al", "el", "mc"}


def words(name):
    return [w for w in re.findall(r"[a-z']+\.?", name.lower()) if w.strip(".") not in PARTICLES and len(w) > 1]


def letters(w):
    return re.sub(r"[^a-z]", "", w.lower())


def self_problems(name):
    out = []
    ws = [letters(w) for w in words(name)]
    if len(ws) >= 2 and len({w[-3:] for w in ws if len(w) >= 4}) == 1 and all(len(w) >= 4 for w in ws):
        out.append(f"{name}: words rhyme")
    for w in ws:
        m = re.search(r"([a-z]{3,})\1", w)
        if m:
            out.append(f"{name}: stutter '{m.group(0)}'")
        if 4 <= len(w) <= 6 and w[:2] == w[-2:]:
            out.append(f"{name}: starts and ends with '{w[:2]}'")
    return out


def pair_problem(a, b, common=frozenset()):
    if a.lower() == b.lower():
        return f"{a} appears twice"
    wa, wb = [letters(w) for w in words(a)], [letters(w) for w in words(b)]
    for i, x in enumerate(wa):
        for j, y in enumerate(wb):
            single = i == 0 and j == 0  # first words (given names / one-word names) get the stricter rules
            if x in common or y in common:
                continue
            if len(x) >= 3 and x == y:
                return f"{a} / {b}: same word '{x}'"
            lcp = len(os.path.commonprefix([x, y]))
            short = min(len(x), len(y))
            if lcp >= 4 and short >= 5 or (single and ((lcp >= 3 and short <= 6) or (lcp >= 2 and short <= 4))):
                return f"{a} / {b}: same start '{x[:lcp]}'"
            short_w, long_w = sorted((x, y), key=len)
            for i in range(len(short_w) - 4):
                part = short_w[i:i + 5]
                if part in long_w and not (short_w.endswith(part) and long_w.endswith(part)):
                    return f"{a} / {b}: shared part '{part}'"  # same ending is left to column_problems
    return None


def pin_problems(names):
    """3+ surnames or epithets in one pin that start the same way (Ashroot / Ashveil / Ashbane)."""
    lasts = [letters(words(n)[-1]) for n in names if len(words(n)) >= 2]
    c = Counter(w[:3] for w in lasts if len(w) >= 4)
    return [f"{k} surnames/epithets start with '{st}'" for st, k in c.items() if k >= 3]


def column_problems(col):
    out = []
    firsts = [letters(words(n)[0]) if words(n) else "" for n in col]
    lasts = [letters(words(n)[-1]) if words(n) else "" for n in col]
    for which, ws in (("", lasts), ("first ", firsts)):
        if which and ws == lasts:
            continue
        for k, need in ((4, 3), (3, 4)) if which else ((4, 3), (3, 4), (2, 5)):
            c = Counter(w[-k:] for w in ws if len(w) > k + 1)
            for end, n in c.items():
                if n >= need:
                    out.append(f"{n} {which}names end in '-{end}': " +
                               ", ".join(x for x, w in zip(col, ws) if w.endswith(end)))
    return out


def check(male, female, common=frozenset(), cross=True):
    probs = []
    allnames = list(male) + list(female)
    for n in allnames:
        probs += self_problems(n)
    groups = [allnames] if cross else [list(male), list(female)]
    for g in groups:
        for i, a in enumerate(g):
            for b in g[i + 1:]:
                p = pair_problem(a, b, common)
                if p:
                    probs.append(p)
    for col in (male, female):
        probs += column_problems(col)
    probs += pin_problems(allnames)
    return probs


def pick(pool_m, pool_f, k=12, tries=400, maxlen=16, cross=True):
    pool = list(pool_m) + list(pool_f)
    freq = Counter(w for n in set(pool) for w in {letters(x) for x in words(n)})
    common = frozenset(w for w, c in freq.items() if len(set(pool)) and c / len(set(pool)) >= 0.2)
    best = None
    for t in range(tries):
        rnd = random.Random(t)
        m, f = list(pool_m), list(pool_f)
        rnd.shuffle(m)
        rnd.shuffle(f)
        chosen = {"male": [], "female": []}
        for side, pool in (("male", m), ("female", f)):
            for n in pool:
                if len(chosen[side]) >= k:
                    break
                if not (3 <= len(n) <= maxlen) or self_problems(n):
                    continue
                others = chosen["male"] + chosen["female"] if cross else chosen[side]
                if any(pair_problem(n, x, common) for x in others):
                    continue
                if column_problems(chosen[side] + [n]):
                    continue
                chosen[side].append(n)
        if len(chosen["male"]) == k and len(chosen["female"]) == k and \
                not check(chosen["male"], chosen["female"], common, cross):
            return chosen
        score = len(chosen["male"]) + len(chosen["female"])
        if not best or score > best[0]:
            best = (score, chosen)
    if cross:  # pool too small for 24 names with all-different parts: allow one stem per column
        alt = pick(pool_m, pool_f, k, tries, maxlen, cross=False)
        alt["note"] = "pool too small: a word part may appear once in each column"
        return alt
    return best[1]


def main():
    a = sys.argv[1:]
    if a[:1] == ["--pick"]:
        d = json.load(open(a[1]))
        res = pick(d.get("male", []), d.get("female", []))
        s = json.dumps(res, indent=1, ensure_ascii=False)
        if "--out" in a:
            open(a[a.index("--out") + 1], "w").write(s)
        print(s)
        probs = []  # pick() only returns names that pass
    else:
        path = a[1] if a[:1] == ["--spec"] else a[0]
        d = json.load(open(path))
        opt = d.get("name_check", {})  # e.g. {"cross": false, "titles": ["exarch"]} - only when --pick said
        probs = check(d.get("male", []), d.get("female", []),  # the pool is too small
                      frozenset(t.lower() for t in opt.get("titles", [])), opt.get("cross", True))
    if probs:
        print("ROBOTIC NAMES - swap these out:\n  " + "\n  ".join(probs))
        sys.exit(1)
    print("OK: names look natural (structural check) - still read them once yourself")


if __name__ == "__main__":
    main()
