#!/usr/bin/env python3
"""citecheck: fail a research answer that has uncited claims or broken source ids.

Usage:
  citecheck.py ANSWER.md [--min-sources N] [--min-domains N] [--min-words N]
                         [--max-marker-share F] [--paragraph] [--strict] [--json]

Rules
  * A claim is a prose sentence (or table row, or list item sentence) with at
    least --min-words words, or any sentence with a digit and 3+ words.
  * A claim is covered by a citation like [3] or [3][5] or [3, 5], or by an
    explicit marker: [inference] or [unverified].
  * Sentences ending with ":" (lead-ins), headings, code, block quotes that
    start with "Note:" and the Sources section itself are not claims.
  * Every cited id must be defined in the Sources section; every source should
    be cited (an error with --strict, otherwise a warning).
  * Lines with <!-- nocite --> are skipped (use sparingly, e.g. for a quote of
    the question).

Exit codes: 0 ok, 1 check failed, 2 usage or file error.
Standard library only.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from urllib.parse import urlparse

SOURCES_HEADING = re.compile(
    r"^\s*(?:#{1,6}\s*|\*\*|__)?\s*(sources|references|bibliography|fontes|refer[eê]ncias|fuentes|quellen)"
    r"\s*(?:\*\*|__)?\s*:?\s*(?:\*\*|__)?\s*$",
    re.IGNORECASE,
)
SOURCE_DEF = re.compile(r"^\s*(?:[-*+]\s+)?\[(\d+)\]\s*[:.)-]?\s*(.+)$")
CITE = re.compile(r"\[(\d+(?:\s*[,;]\s*\d+)*)\]")
MARKER = re.compile(r"\[(inference|unverified)\]", re.IGNORECASE)
URL = re.compile(r"https?://[^\s)>\]]+")
DATE = re.compile(r"\b\d{4}-\d{2}(?:-\d{2})?\b")
SPLIT = re.compile(r"([.!?\u2026](?:\s*\[[^\]]+\])*)(?:\s+|$)")
ABBREV = re.compile(r"(?:\b(?:e\.g|i\.e|vs|etc|approx|cf|Dr|Mr|Ms|Mrs|St|No|Fig|U\.S|U\.K|p|pp|ca)\.)$", re.IGNORECASE)
MD_NOISE = re.compile(r"(\*\*|__|`|~~|<[^>]+>)")
LINK = re.compile(r"\[([^\]]+)\]\((?:[^)]+)\)")
# Method / research-log paragraphs and sections describe the process, not the world: not claims.
EXEMPT = re.compile(
    r"^(?:\*\*|__)?\s*(how (this|i|we) (was )?research(ed)?|method(ology)?|research log|search log|"
    r"como (isto|isso|esta resposta) foi pesquisad|como foi pesquisad|metodologia|"
    r"c[oó]mo se investig|metodolog[ií]a)",
    re.IGNORECASE,
)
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


def cited_ids(text: str) -> list[int]:
    ids: list[int] = []
    for m in CITE.finditer(text):
        ids.extend(int(x) for x in re.split(r"\s*[,;]\s*", m.group(1)))
    return ids


def plain(text: str) -> str:
    text = LINK.sub(r"\1", text)
    text = MD_NOISE.sub("", text)
    return text


def word_count(text: str) -> int:
    cleaned = CITE.sub(" ", MARKER.sub(" ", plain(text)))
    return len(re.findall(r"[^\W_]+(?:[-'][^\W_]+)*", cleaned))


def split_sentences(text: str) -> list[str]:
    pieces = SPLIT.split(text)
    sentences: list[str] = []
    buf = ""
    i = 0
    while i < len(pieces):
        chunk = pieces[i]
        tail = pieces[i + 1] if i + 1 < len(pieces) else ""
        buf += chunk + tail
        if tail == "." and ABBREV.search(chunk + tail):
            buf += " "
        else:
            if buf.strip():
                sentences.append(buf.strip())
            buf = ""
        i += 2
    if buf.strip():
        sentences.append(buf.strip())
    return sentences


def is_claim(sentence: str, min_words: int) -> bool:
    s = plain(sentence).strip()
    if not s or s.endswith(":"):
        return False
    words = word_count(s)
    if words >= min_words:
        return True
    return words >= 3 and bool(re.search(r"\d", CITE.sub("", s)))


def parse(text: str):
    lines = text.splitlines()
    body: list[tuple[int, str]] = []
    sources: dict[int, str] = {}
    duplicates: list[int] = []
    in_code = False
    in_sources = False
    for n, raw in enumerate(lines, 1):
        line = raw.rstrip()
        if line.lstrip().startswith("```") or line.lstrip().startswith("~~~"):
            in_code = not in_code
            continue
        if in_code:
            continue
        if SOURCES_HEADING.match(line):
            in_sources = True
            continue
        if in_sources:
            if re.match(r"^\s*#{1,6}\s", line):
                in_sources = False  # a later section after Sources is body again
            else:
                m = SOURCE_DEF.match(line)
                if m:
                    sid = int(m.group(1))
                    if sid in sources:
                        duplicates.append(sid)
                    sources[sid] = m.group(2).strip()
                continue
        body.append((n, line))
    return body, sources, duplicates


def claims_from_body(body, min_words: int, paragraph: bool):
    """Yield (line_no, sentence, covered_by) for each claim."""
    claims = []
    para: list[tuple[int, str]] = []
    in_exempt = False

    def flush():
        if not para:
            return
        units: list[tuple[int, str]] = []
        for ln, s in para:
            for sent in split_sentences(s):
                units.append((ln, sent))
        para_cited = any(CITE.search(s) or MARKER.search(s) for _, s in units)
        for ln, sent in units:
            if not is_claim(sent, min_words):
                continue
            if CITE.search(sent):
                claims.append((ln, sent, "cite"))
            elif MARKER.search(sent):
                claims.append((ln, sent, "marker"))
            elif paragraph and para_cited:
                claims.append((ln, sent, "paragraph"))
            else:
                claims.append((ln, sent, None))
        para.clear()

    for ln, line in body:
        stripped = line.strip()
        if re.match(r"^#{1,6}\s", stripped):
            flush()
            in_exempt = bool(EXEMPT.match(re.sub(r"^#{1,6}\s*", "", stripped)))
            continue
        if in_exempt or EXEMPT.match(stripped):
            flush()
            continue
        if "<!-- nocite -->" in stripped:
            flush()
            continue
        if not stripped or re.match(r"^([-*_]\s*){3,}$", stripped):
            flush()
            continue
        if stripped.startswith("<!--"):
            continue
        if stripped.startswith("|"):
            flush()
            cells = [c.strip() for c in stripped.strip("|").split("|")]
            if all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
                continue
            row = " ".join(cells)
            if CITE.search(row):
                claims.append((ln, row, "cite"))
            elif MARKER.search(row):
                claims.append((ln, row, "marker"))
            elif is_claim(row, min_words) and not _is_table_header(body, ln):
                claims.append((ln, row, None))
            continue
        item = re.match(r"^(?:[-*+]|\d+[.)])\s+(.*)$", stripped)
        if item:
            flush()
            para.append((ln, item.group(1)))
            flush()
            continue
        if stripped.startswith(">"):
            stripped = stripped.lstrip("> ").strip()
            if not stripped:
                flush()
                continue
        para.append((ln, stripped))
    flush()
    return claims


def _is_table_header(body, ln: int) -> bool:
    """True when the next body line is a table separator row."""
    for i, (n, _line) in enumerate(body):
        if n == ln and i + 1 < len(body):
            nxt = body[i + 1][1].strip()
            return bool(re.match(r"^\|?\s*:?-{2,}", nxt))
    return False


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Fail a research answer with uncited claims or broken source ids.")
    ap.add_argument("file")
    ap.add_argument("--min-sources", type=int, default=0, help="minimum number of cited sources")
    ap.add_argument("--min-domains", type=int, default=0, help="minimum number of distinct cited sites")
    ap.add_argument("--min-words", type=int, default=6, help="words that make a sentence a claim (default 6)")
    ap.add_argument(
        "--max-marker-share",
        type=float,
        default=0.3,
        help="max share of claims covered only by [inference]/[unverified] (default 0.3)",
    )
    ap.add_argument("--paragraph", action="store_true", help="a citation anywhere in a paragraph covers its sentences")
    ap.add_argument("--strict", action="store_true", help="unused sources and sources without URL or date are errors")
    ap.add_argument("--json", action="store_true", help="print a JSON report")
    args = ap.parse_args(argv)

    try:
        with open(args.file, encoding="utf-8") as fh:
            text = fh.read()
    except OSError as exc:
        print(f"citecheck: cannot read {args.file}: {exc}", file=sys.stderr)
        return 2

    body, sources, duplicates = parse(text)
    claims = claims_from_body(body, args.min_words, args.paragraph)
    errors: list[str] = []
    warnings: list[str] = []

    uncited = [(ln, s) for ln, s, how in claims if how is None]
    for ln, s in uncited:
        errors.append(f"line {ln}: uncited claim: {plain(s)[:140]}")

    used: set[int] = set()
    for ln, line in body:
        for sid in cited_ids(line):
            used.add(sid)
            if sid not in sources:
                errors.append(f"line {ln}: citation [{sid}] has no entry in the Sources section")
    for sid in sorted(set(duplicates)):
        errors.append(f"source [{sid}] is defined more than once")
    if not sources and claims:
        errors.append("no Sources section found (expected a 'Sources' heading followed by [n] entries)")

    for sid in sorted(sources):
        entry = sources[sid]
        if sid not in used:
            (errors if args.strict else warnings).append(f"source [{sid}] is listed but never cited")
        if not URL.search(entry):
            (errors if args.strict else warnings).append(f"source [{sid}] has no URL")
        if not DATE.search(entry):
            (errors if args.strict else warnings).append(f"source [{sid}] has no access date (YYYY-MM-DD)")

    cited_sources = sorted(sid for sid in used if sid in sources)
    urls = [m.group(0) for m in (URL.search(sources[s]) for s in cited_sources) if m]
    domains = sorted({domain_of(u) for u in urls})
    if args.min_sources and len(cited_sources) < args.min_sources:
        errors.append(f"only {len(cited_sources)} cited sources; need at least {args.min_sources}")
    if args.min_domains and len(domains) < args.min_domains:
        errors.append(f"only {len(domains)} distinct cited sites; need at least {args.min_domains}")

    n_claims = len(claims)
    n_marker = sum(1 for _, _, how in claims if how == "marker")
    if n_claims and n_marker / n_claims > args.max_marker_share:
        errors.append(
            f"{n_marker} of {n_claims} claims rest only on [inference]/[unverified]; "
            f"max share is {args.max_marker_share:.0%}"
        )

    report = {
        "file": args.file,
        "claims": n_claims,
        "cited": sum(1 for _, _, how in claims if how == "cite"),
        "paragraph_covered": sum(1 for _, _, how in claims if how == "paragraph"),
        "marker_only": n_marker,
        "uncited": len(uncited),
        "sources_listed": len(sources),
        "sources_cited": len(cited_sources),
        "domains_cited": len(domains),
        "errors": errors,
        "warnings": warnings,
        "ok": not errors,
    }
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        for w in warnings:
            print(f"warning: {w}")
        for e in errors:
            print(f"error: {e}")
        print(
            "citecheck: {status} claims={claims} cited={cited} marker_only={marker_only} uncited={uncited} "
            "sources_cited={sources_cited}/{sources_listed} domains={domains_cited}".format(
                status="OK" if not errors else "FAIL", **report
            )
        )
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
