<p align="center"><b>English</b> | <a href="README.pt-BR.md">Português (Brasil)</a></p>

<p align="center">
  <img src="assets/banner.svg" alt="thought42: Deep Thought, a golden computer with a tilted head held at its lower corners by two hooked struts, with a bent arm pressing up under it, shows 42 from a stepped dais to a waiting crowd. Find the real question. Then earn the answer." width="100%">
</p>

<p align="center">
  <b>Your agent answers too fast. thought42 makes it research first.</b><br>
  An Agent Skill for Claude Code, Codex, Cursor, OpenCode, Gemini CLI and Hermes.
</p>

<p align="center">
  <a href="https://github.com/lomartins/thought42/stargazers"><img src="https://img.shields.io/github/stars/lomartins/thought42?style=flat&logo=github&label=stars&color=E3AE3F" alt="GitHub stars"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/lomartins/thought42?color=173F78" alt="MIT license"></a>
  <a href="https://github.com/lomartins/thought42/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/lomartins/thought42/ci.yml?branch=main&label=CI" alt="CI status"></a>
  <img src="https://img.shields.io/badge/Agent%20Skills-SKILL.md-16132A" alt="Agent Skills format">
</p>

---

In *The Hitchhiker's Guide to the Galaxy*, a giant computer called Deep Thought works for 7.5 million years and answers "42". Nobody can use it, because nobody knew the question.

Coding agents have the opposite problem. They answer in seconds, from training data that is months old, with sources they never opened.

**thought42** fixes both halves: find the real question, then earn the answer and show where it came from. Before your agent answers anything worth researching, it:

1. works out the **real question** behind the one you typed,
2. splits it into **sub-questions** and goes looking for **primary sources** (data, docs, papers, code, products),
3. hunts for the **strongest case against** its own answer,
4. **stops on a written rule**, not on a feeling of "that's enough",
5. answers **first and plainly**, with confidence levels, caveats and a citation on every claim.

Then a script checks the citations before you see the answer.

## See it work

We asked a fresh agent session one plain question, with thought42 installed and nothing else changed:

> **What are the best skills to learn for the coming years with AI?**

Before answering, the agent rewrote the question as *"where should I put limited learning time so income and employability hold up through about 2030?"*, split it into 7 sub-questions, and went reading.

| What it did | Count |
|---|---|
| Sub-questions | 7 (4 answered, 2 partial, 1 flagged as unresolved) |
| Sources read and cited | 22, from 16 different sites |
| Primary sources (grade A) | 15 |
| Factual sentences without a citation | 0 (checked by `citecheck.py`) |
| Contrarian sources addressed | yes: studies arguing the job impact is small |

The answer it gave (translated from the user's language, Portuguese):

> **Bet on three things, in this order:** (1) practical AI fluency in your own craft: using it, delegating to agents, checking the result; (2) judgement: analytical and critical thinking, quality control of what the AI delivers; (3) human and leadership skills: communication, empathy, creativity. Almost nobody needs to know how to build models; the premium is in applying AI well in any field.

Each reason came with dated numbers, a confidence level and citations, and the caveats named the studies that disagree. One sub-question had no good data, and the answer said so instead of guessing.

**[Read the full run: question, notes, source ledger and answer →](examples/best-ai-skills/)**

## Install

Pick your agent. Every line below was checked against that agent's current docs or `--help` on 2026-12-03.

| Agent | One line |
|---|---|
| **Any agent** ([skills CLI](https://github.com/vercel-labs/skills)) | `npx skills add lomartins/thought42 -g` |
| **Claude Code** (plugin) | `/plugin marketplace add lomartins/thought42` then `/plugin install thought42@thought42` |
| **Codex** | `npx skills add lomartins/thought42 -g -a codex` |
| **Cursor** | `npx skills add lomartins/thought42 -g -a cursor` |
| **OpenCode** | `npx skills add lomartins/thought42 -g -a opencode` |
| **Gemini CLI** | `gemini skills install https://github.com/lomartins/thought42.git --path skills/thought42 --consent` |
| **Hermes** | `hermes skills install lomartins/thought42/skills/thought42 --category research --yes` |

<details>
<summary>Manual install (no package manager)</summary>

```bash
git clone --depth 1 https://github.com/lomartins/thought42
mkdir -p ~/.agents/skills && cp -r thought42/skills/thought42 ~/.agents/skills/
```

Codex, Cursor, OpenCode and Gemini CLI all read `~/.agents/skills`. For Claude Code, copy to `~/.claude/skills/` instead. For a single project, copy into the project's `.agents/skills/` or `.claude/skills/`.

</details>

The scripts need only Python 3.10+ and bash. No API keys, no server, no extra packages.

## Quick start

Ask your agent something that deserves a real answer:

```text
What are the best skills to learn for the coming years with AI?
Should we move our mobile app from React Native to Kotlin Multiplatform?
How does Cursor's tab completion decide what to suggest?
Which open-source vector database should a 5-person team pick today?
```

The skill triggers on its own for questions like these. To force it, name it: *"Use thought42: ..."*. To go deep, say *"deep research"* and it switches to the durable mode below.

## How it works

```mermaid
flowchart LR
    Q[Question] --> F[Frame the real question]
    F --> S[Sub-questions]
    S --> G[Gather wide, then deep<br/>primary sources first]
    G --> N[Notes + source ledger]
    N --> C[Contrarian pass]
    C --> R{Sufficiency rule}
    R -- not yet --> G
    R -- holds --> A[Answer first<br/>confidence + citations]
    A --> V[citecheck.py]
    V -- fails --> A
```

**The sufficiency rule** is the heart of it. The agent may stop only when all five hold:

| Rule | Meaning |
|---|---|
| Coverage | every sub-question is answered, partial or explicitly unresolved, with evidence |
| Independence | every claim the answer depends on has two independent sources, one of them primary, or is flagged as single-source |
| Saturation | the last few new sources did not change the answer |
| Dissent | the strongest opposing view was found and addressed |
| Freshness | anything time-sensitive is dated and recent enough |

**Depth scales with the question.**

| Mode | For | What happens |
|---|---|---|
| Quick | low-stakes facts and advice | one session, a minimum of 8 sources from 5 sites |
| Standard | decisions, comparisons, "the next few years" | notes file, contrarian pass, a minimum of 20 sources from 10 sites |
| Durable | multi-hour research, many products, reports people act on | parallel tracks, shared notes, synthesis, strict review with fix loops, human checkpoints, a resumable runner |

### What's inside

```text
skills/thought42/
  SKILL.md                        the contract, modes, workflow, hard rules
  references/
    question-framing.md           finding the question behind the question
    sources.md                    source grades, where primary evidence lives, blocked pages
    notes-and-verification.md     finding lines, number checks, conflict register
    sufficiency.md                the stopping rule and depth scorecard
    answer-format.md              answer-first template and confidence scale
    teardown-and-reverse-engineering.md   products, apps, APIs, binaries
    durable-mode.md               multi-hour runs: tracks, synthesis, review, gates
  scripts/
    ledger.py                     source ledger with stable ids (JSON Lines)
    citecheck.py                  fails a draft with uncited claims or broken ids
    t42-run.sh                    durable runner for staged, resumable pipelines
```

### The scripts

**`citecheck.py`** reads a finished answer and exits non-zero if a factual sentence has no citation, a citation points at a missing source, or the answer is under the source floor:

```console
$ python3 citecheck.py examples/best-ai-skills/answer.md --min-sources 20 --min-domains 10
citecheck: OK claims=37 cited=27 marker_only=10 uncited=0 sources_cited=22/22 domains=16
```

`marker_only` counts sentences the agent marked `[inference]` or `[unverified]` instead of citing: its own reasoning, labelled as such.

**`ledger.py`** keeps one JSON line per source, dedupes by URL, and renders the Sources block, so citations are written when a page is read, never reconstructed from memory.

**`t42-run.sh`** runs long research as a pipeline of stages for any CLI agent:

```text
agent = claude -p --model {model} --effort {effort} --permission-mode acceptEdits < {prompt}

stage track-a  prompts/track-a.md  wave=1 model=sonnet effort=medium out=tracks/a/REPORT.md
stage track-b  prompts/track-b.md  wave=1 model=sonnet effort=medium out=tracks/b/REPORT.md
stage synth    prompts/synth.md    wave=2 model=opus   effort=high   out=synth/REPORT.md checkpoint
stage review   prompts/review.md   wave=3 model=opus   effort=high   verdict=review/VERDICT fix=fix rounds=3
stage fix      prompts/fix.md      wave=0 model=opus   effort=high
check cites    wave=4 :: python3 citecheck.py synth/REPORT.md --min-sources 40
```

It holds a pidfile lock, reports live status from the process and log age, resumes after a crash or reboot, writes done markers, waits out rate limits it reads from structured errors (not from words in a log), routes model and effort per stage, pauses at human checkpoints, loops review and fix, and notifies you when it finishes or stops.

## Compared with one-shot deep-research tools

Projects like [gpt-researcher](https://github.com/assafelovic/gpt-researcher), [dzhng/deep-research](https://github.com/dzhng/deep-research) and [open_deep_research](https://github.com/langchain-ai/open_deep_research) work as standalone apps: you start a script, it runs a research loop, you get a report. thought42 lives inside the agent you already use.

| | One-shot research apps | thought42 |
|---|---|---|
| Where it runs | its own app or script, its own API keys | inside the agent you already use |
| When it runs | when you launch it | whenever a question deserves research, by trigger |
| What it changes | produces a report | changes how the agent answers everything |
| Stopping | depth or breadth settings, iteration count | a written sufficiency rule the agent must show it met |
| Citations | collected by the pipeline | per sentence, then checked by a script |
| Long runs | one process | resumable staged pipeline with review loops and checkpoints |
| Dependencies | Python or Node packages, search API keys | none beyond Python and bash |

Pick one of those for a research app with its own UI. Pick thought42 when you want your coding agent itself to stop guessing.

## FAQ

**Does it make every answer slow?**
No. Trivial questions and questions about your own code or conversation are answered directly. Research happens when the answer depends on facts outside the room. Ask for "a quick answer" and it does the Quick mode and tells you what a deeper pass would add.

**Which models work?**
Any model your agent runs that can search and read the web. The workflow is plain instructions plus stdlib scripts, nothing model-specific.

**My agent has no web access.**
It still frames the question, separates what it knows from what it would need to check, and marks unverified claims. The answer will say so up front.

**Does it support languages other than English?**
Yes. It answers in the language you asked in, and searches in other languages when geography matters.

**Can I use only the scripts?**
Yes. `citecheck.py`, `ledger.py` and `t42-run.sh` are standalone and have their own `--help`.

**Why "42"?**
Because a perfect answer to an unknown question is worthless. The logo is Deep Thought itself, hunched under its heavy tilted head, its screen still showing the famous answer, and the skill's whole job is the part the story skipped: the question.

**Is this official?**
No. thought42 is an unofficial homage to Douglas Adams' *The Hitchhiker's Guide to the Galaxy*, not affiliated with the Adams estate or any rights holder. The art is original.

## Contributing

Issues and pull requests are welcome, especially: install notes for more agents, better source routes for specific domains, and real runs for [`examples/`](examples/). Run the tests before sending a PR:

```bash
python3 -m unittest discover -s tests && bash tests/test_runner.sh
```

## Star history

<a href="https://star-history.com/#lomartins/thought42&Date">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=lomartins/thought42&type=Date&theme=dark">
    <img alt="Star history chart" src="https://api.star-history.com/svg?repos=lomartins/thought42&type=Date">
  </picture>
</a>

If thought42 saved you from one confident wrong answer, **[give it a star](https://github.com/lomartins/thought42/stargazers)**. It helps other people find it.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.svg">
    <img src="assets/logo-light.svg" height="40" alt="thought42">
  </picture><br>
  <sub>MIT licensed. Made by <a href="https://github.com/lomartins">Luisa Martins</a>. An unofficial homage to Douglas Adams, not affiliated with his estate or any rights holder.</sub>
</p>
