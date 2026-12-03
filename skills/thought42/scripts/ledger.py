#!/usr/bin/env python3
"""ledger: a tiny source ledger for research runs (JSON Lines, stdlib only).

Register a source the moment you read it, cite its integer id, and render the
Sources block mechanically so URLs are never retyped from memory.

Usage:
  ledger.py add    LEDGER --url URL --title TITLE [--publisher P] [--grade A|B|C]
                          [--kind data|docs|paper|code|news|analysis|opinion|forum|video|product|other]
                          [--date YYYY[-MM[-DD]]] [--accessed YYYY-MM-DD] [--note TEXT] [--quote TEXT]
  ledger.py list   LEDGER
  ledger.py render LEDGER [--cited-in ANSWER.md]
  ledger.py stats  LEDGER [--json]

`add` prints the id. Adding a URL that is already in the ledger returns the
existing id instead of creating a duplicate.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import re
import sys
from collections import Counter
from urllib.parse import urlparse

GRADES = ("A", "B", "C")
KINDS = ("data", "docs", "paper", "code", "news", "analysis", "opinion", "forum", "video", "product", "other")
TWO_LEVEL_TLDS = {
    "co.uk",
    "ac.uk",
    "gov.uk",
    "org.uk",
    "com.br",
    "gov.br",
    "org.br",
    "com.au",
    "co.jp",
    "co.in",
    "com.mx",
    "co.nz",
    "co.za",
}


def domain_of(url: str) -> str:
    host = (urlparse(url).hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    parts = host.split(".")
    if len(parts) >= 3 and ".".join(parts[-2:]) in TWO_LEVEL_TLDS:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:]) if len(parts) >= 2 else host


def norm_url(url: str) -> str:
    u = url.strip()
    u = re.sub(r"#.*$", "", u)
    return u.rstrip("/")


def load(path: str) -> list[dict]:
    if not os.path.exists(path):
        return []
    rows = []
    with open(path, encoding="utf-8") as fh:
        for n, line in enumerate(fh, 1):
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise SystemExit(f"ledger: {path}:{n}: invalid JSON ({exc})") from None
    return rows


def cmd_add(args) -> int:
    rows = load(args.ledger)
    url = norm_url(args.url)
    if not re.match(r"^https?://", url):
        print("ledger: --url must start with http:// or https://", file=sys.stderr)
        return 2
    for r in rows:
        if norm_url(r["url"]) == url:
            print(r["id"])
            return 0
    new_id = max((r["id"] for r in rows), default=0) + 1
    row = {
        "id": new_id,
        "url": url,
        "title": args.title.strip(),
        "publisher": (args.publisher or "").strip(),
        "grade": args.grade,
        "kind": args.kind,
        "date": args.date or "",
        "accessed": args.accessed or _dt.date.today().isoformat(),
        "domain": domain_of(url),
    }
    if args.note:
        row["note"] = args.note
    if args.quote:
        row["quote"] = args.quote
    os.makedirs(os.path.dirname(os.path.abspath(args.ledger)), exist_ok=True)
    with open(args.ledger, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(new_id)
    return 0


def fmt(r: dict) -> str:
    bits = [r["title"]]
    if r.get("publisher"):
        bits.append(r["publisher"])
    if r.get("date"):
        bits.append(r["date"])
    return f"[{r['id']}] " + ", ".join(bits) + f", {r['url']} (accessed {r['accessed']})"


def cmd_list(args) -> int:
    for r in load(args.ledger):
        print(f"{r['id']:>3}  {r['grade']}  {r['kind']:<8} {r['domain']:<28} {r['title'][:70]}")
    return 0


def cmd_render(args) -> int:
    rows = load(args.ledger)
    if args.cited_in:
        with open(args.cited_in, encoding="utf-8") as fh:
            text = fh.read()
        used = set()
        for m in re.finditer(r"\[(\d+(?:\s*[,;]\s*\d+)*)\]", text):
            used.update(int(x) for x in re.split(r"\s*[,;]\s*", m.group(1)))
        rows = [r for r in rows if r["id"] in used]
    for r in rows:
        print(fmt(r))
    return 0


def stats(rows: list[dict]) -> dict:
    return {
        "sources": len(rows),
        "domains": len({r["domain"] for r in rows}),
        "by_grade": dict(sorted(Counter(r["grade"] for r in rows).items())),
        "by_kind": dict(sorted(Counter(r["kind"] for r in rows).items())),
        "top_domains": Counter(r["domain"] for r in rows).most_common(5),
    }


def cmd_stats(args) -> int:
    s = stats(load(args.ledger))
    if args.json:
        print(json.dumps(s, indent=2))
    else:
        print(f"sources={s['sources']} domains={s['domains']} grades={s['by_grade']} kinds={s['by_kind']}")
        print("top domains: " + ", ".join(f"{d} ({n})" for d, n in s["top_domains"]))
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Source ledger for research runs.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    a = sub.add_parser("add", help="register a source; prints its id")
    a.add_argument("ledger")
    a.add_argument("--url", required=True)
    a.add_argument("--title", required=True)
    a.add_argument("--publisher")
    a.add_argument("--grade", choices=GRADES, default="B")
    a.add_argument("--kind", choices=KINDS, default="other")
    a.add_argument("--date", help="date of the data or publication")
    a.add_argument("--accessed", help="access date, default today")
    a.add_argument("--note")
    a.add_argument("--quote", help="verbatim quote supporting a figure")
    a.set_defaults(fn=cmd_add)

    ls = sub.add_parser("list", help="list sources")
    ls.add_argument("ledger")
    ls.set_defaults(fn=cmd_list)

    r = sub.add_parser("render", help="print the Sources block")
    r.add_argument("ledger")
    r.add_argument("--cited-in", help="only sources cited in this file")
    r.set_defaults(fn=cmd_render)

    s = sub.add_parser("stats", help="counts by grade, kind and site")
    s.add_argument("ledger")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_stats)

    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
