# Notes and verification

Notes are the research. The answer is a view of them. Write notes while reading so a crash, a context reset or a reviewer can pick up where you stopped.

## Layout

```
research/<slug>/
  question.md      the four framing lines and the sub-question table
  notes.md         findings, one line each, newest last
  sources.jsonl    the ledger (scripts/ledger.py)
  conflicts.md     disagreements and how they were resolved (only if any)
  answer.md        the draft answer
```

Inline Quick mode can keep all of this in one notes file or in the scratchpad. The structure matters more than the files.

## Finding lines

One finding per line, written right after reading the source:

```
- [SQ2] Postings that mention skill X grew between 2024 and 2026 in country Y. src:7 (A, data dated 2026-09) observed
- [SQ2] Analyst expects the trend to continue. src:12 (B) reported
- [SQ4] Contrarian: growth is concentrated in one sector. src:15 (A) observed
- [SQ4] So the headline growth overstates demand for most workers. [inference] from src:7 + src:15
```

Each line carries: the sub-question, the claim in your words, the source id, its grade, the date of the data, and one of `observed` (you saw it in the source or measured it), `reported` (the source says so), or `inference` (your reasoning from sources).

## Source ledger

Register each source when you read it, never later:

```bash
python3 scripts/ledger.py add research/<slug>/sources.jsonl \
  --url "https://example.org/report" --title "Report title" \
  --publisher "Example Org" --grade A --kind data --date 2026-09
```

It prints a stable integer id. Cite that id. The URL lives in the ledger, so you never retype it from memory.
`ledger.py render` prints the Sources block; `ledger.py stats` counts sources by grade, kind and site.

## Cross-checking

- **Numbers:** for every number the answer depends on, find a second independent source. Same number: confidence up. Different numbers: report both with their dates and methods.
- **Origins:** when several sources say the same thing, find out whether they all quote one origin. If so, cite the origin and count it once.
- **Dates:** prefer the most recent primary data; say how old it is.
- **Definitions:** two sources can disagree because they measure different things (postings vs hires, global vs one country, users vs active users). Check before calling it a conflict.

## Conflict register

When sources disagree on something that matters, add a row:

| id | topic | reading A (sources) | reading B (sources) | weight | why |
|---|---|---|---|---|---|
| C1 | size of trend | +X% (src 7, A, 2026) | +Y% (src 12, B, 2025) | A | newer, primary, stated method |

In the answer, present the winning reading and mention the other when it would change a decision. In durable runs, mark the losing claim `[SUPERSEDED]` in every track that used it.

## Live re-verification

Facts move. Before shipping an answer built on older notes (or a previous run), re-check the claims the answer depends on and tag each:

- `CONFIRMED`: the live source still says it.
- `CHANGED`: the live source now says something else. Update the answer; list these first.
- `UNVERIFIABLE`: the source is gone or blocked. Keep the claim only if another source supports it.

## Effort as a quality signal

Count what you did: searches run, pages opened, sources registered, sub-questions answered. A section built from very few reads is thin no matter how confident it sounds. In reviews, treat low-effort sections with extra suspicion and send them back for more evidence.

## Bounded negatives

"I found no evidence of X" is a finding only with its boundary: which sources, which queries, which date. Write it that way, and never turn it into "X does not exist".
