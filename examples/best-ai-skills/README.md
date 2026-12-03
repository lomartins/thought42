<p align="center"><b>English</b> | <a href="README.pt-BR.md">Português (Brasil)</a></p>

# Example: "What are the best skills to learn for the coming years with AI?"

A real, unedited run of thought42. Nothing here was written or tidied by hand except this README.

| | |
|---|---|
| Question | `What are the best skills to learn for the coming years with AI?` (sent in English) |
| Agent | Hermes, one-shot session, skill installed as a normal user skill |
| Model | `claude-sonnet-5-5` |
| Date | 2026-12-03 |
| Wall time | about 4.5 minutes |
| Mode picked by the agent | Standard |
| Sub-questions | 7 (4 answered, 2 partial, 1 unresolved: Brazil-specific data) |
| Sources read and cited | 22 (grade A: 15, B: 6, C: 1) from 16 sites |
| `citecheck.py` | `OK claims=37 cited=27 marker_only=10 uncited=0 sources_cited=22/22 domains=16` |

**Why the answer is in Portuguese.** The agent that ran it belongs to a Brazilian user, and its profile says to reply in Brazilian Portuguese. The skill answers in the user's language, so it did. The framing and notes are in English because the agent wrote them for itself. An English translation of the core answer is below.

## Files

| File | What it is |
|---|---|
| [`question.md`](question.md) | The framing: asked vs real question, what a good answer looks like, assumptions, mode, sub-questions with status |
| [`notes.md`](notes.md) | One finding per line with source id, grade and type |
| [`sources.jsonl`](sources.jsonl) | The source ledger written by `ledger.py`: URL, title, grade, kind, short quote, note |
| [`answer.md`](answer.md) | The answer the user received, with per-sentence citations and the Sources block |
| [`citecheck.txt`](citecheck.txt) | Output of `citecheck.py answer.md --min-sources 20 --min-domains 10` |

## The answer, translated

Translation by the maintainer. Citation numbers point at the Sources block in `answer.md`.

> **Answer:** Bet on three things, in this order: (1) practical AI fluency in your own craft (using it, delegating to agents, checking the result); (2) judgement: analytical and critical thinking, quality control of what the AI delivers; (3) human and leadership skills (communication, empathy, creativity). Almost nobody needs to know how to build models; the premium is in applying AI well in any field. [17][7][9]
>
> **Why**
> 1. People with AI skills earn more, and the signal shows up in two independent datasets. [2][7] (confidence: medium)
> 2. The value is outside IT: about half of postings asking for AI skills were outside IT and computer science. [7][17] (confidence: medium)
> 3. Judgement and human skills rise as AI absorbs routine tasks. [1][9][20] (confidence: high)
> 4. Verifying beats trusting: in a controlled trial, experienced developers were slower with AI while believing they were faster. [10][11][12][19] (confidence: medium)
> 5. Early career is the most pressured band in exposed occupations. [5][16][21] (confidence: medium)
> 6. Skill rankings mix technical and human skills. [1][18] (confidence: medium)
>
> **Caveats:** strong dissent on the job impact (Yale Budget Lab, Indeed Hiring Lab, Acemoglu), which lowers the urgency but not the list; forecasts for "the coming years" carry low to medium confidence; no Brazil-specific skills data was found, so local conclusions are extrapolation.

The full answer has the numbers, dates and caveats for each point.

## What to look at

- **The framing** turned "best skills" into "where to put limited learning time so income and employability hold up through about 2030", and said so before searching.
- **The contrarian pass** pulled in sources that argue the labor impact is small, and the answer explains why the list survives that view.
- **The honest gap:** one sub-question stayed unresolved, and the answer says so instead of filling it.
