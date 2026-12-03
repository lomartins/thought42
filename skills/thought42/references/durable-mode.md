# Durable mode: research that runs for hours

Use durable mode when the work will not fit in one session: many products or domains, code reading across repositories, a report someone will act on, or a run that must survive crashes, rate limits and reboots. The same contract applies; it is spread across stages that each leave files behind.

## Shape of a run

```
research/<slug>/
  BRIEF.md            the framing, sub-questions, exclusions, done criteria
  STATUS.md           human-readable progress, updated after each stage
  pipeline.t42        stage list for scripts/t42-run.sh
  prompts/            one prompt per stage
  tracks/<track>/     REPORT.md, sources.jsonl, findings.jsonl, progress.md
  shared/             blackboard: from-<track>.md, one file per track
  synth/              merged report, decisions, conflict register
  review/             VERDICT (PASS or CHANGES on line 1), REVIEW.md
  logs/  .t42/        runner logs and state
```

## Stages

1. **Frame.** Write BRIEF.md: the four framing lines, the sub-question tree, exclusions, depth per track, and what "done" means. Split sub-questions into 2 to 7 **tracks** with little overlap (by domain, by product, by method).
2. **Tracks, in parallel.** Each track owns its folder and writes three things: `REPORT.md` (answer-first, cited), `sources.jsonl` (via `ledger.py`), `findings.jsonl` (one claim per line with source ids, grade, confidence, tags). Independent tracks share a wave; tracks that need another's output go in a later wave.
3. **Synthesis.** Starts only when every track's report exists. Merges, ranks and answers the real question. Resolves conflicts by primary evidence in a conflict register. Runs a **consistency pass**: any number or name that appears in two places must match, or the difference must be explained.
4. **Review.** An independent reviewer (a fresh session, ideally a different model) re-runs the checks itself instead of trusting the author's notes: citecheck, a sample of sources reopened, the sufficiency rule, the depth scorecard per sub-question. Writes `review/VERDICT` with `PASS` or `CHANGES` on line 1 and the list of required changes.
5. **Fix loop.** On CHANGES, a fix stage addresses each item, then review runs again. Cap the rounds (3 is plenty); if it still fails, stop and ask a human.
6. **Gates.** Mechanical checks as stages: citation check, privacy scan, link check. A gate that fails stops the run.
7. **Deliver.** Answer-first summary for the human, in their language, with what was verified and what is left.

## The blackboard

Each track appends to its own `shared/from-<track>.md` and never edits another track's file:

```
## Key findings (one line each, with source ids)
## Decisions taken and why
## Terms defined (so other tracks use the same words)
## Questions for other tracks
## Contradictions spotted
```

Every track reads all blackboard files when it starts and again before writing its final report. Synthesis reads them all.

## Stage prompt template

```
You are stage <name> of a durable research run. Today is <date>. Answer in <language>.
Durable protocol: this may be a retry. Read your folder first and continue from what is there.
Save progress after every step to tracks/<track>/progress.md.

Question: <real question>
Your sub-questions: <list with ids>
Out of scope: <exclusions>
Depth: <Quick | Standard | deep>, at least <N> sources from <M> sites, grade A first.
Read first: BRIEF.md, shared/*.md, <prior feedback files>
Method: follow the thought42 skill (frame, gather wide then deep, notes as you go, contrarian pass, sufficiency rule).
Deliverables: REPORT.md (answer first, cited per sentence), sources.jsonl via ledger.py, findings.jsonl, shared/from-<track>.md
Done when: every sub-question has a status with evidence, citecheck passes with --min-sources <N>, the blackboard file is updated.
Your final chat reply: at most 10 lines; the files are the deliverable.
```

Before launching, scan every prompt for leftover placeholders (`grep -n '<' prompts/*.md`).

For technical tracks (code, apps, protocols) add: cite `path:line` with the literal value; include an architecture map (pruned tree, entry points, build path, top imports counted by search); give the stage a large turn budget, since code reading takes hundreds of tool calls.

## Running it

`scripts/t42-run.sh` runs a pipeline file:

```
agent = claude -p --model {model} --effort {effort} --permission-mode acceptEdits < {prompt}

stage track-a  prompts/track-a.md  wave=1 model=sonnet effort=medium out=tracks/a/REPORT.md
stage track-b  prompts/track-b.md  wave=1 model=sonnet effort=medium out=tracks/b/REPORT.md
stage synth    prompts/synth.md    wave=2 model=opus   effort=high   out=synth/REPORT.md checkpoint
stage review   prompts/review.md   wave=3 model=opus   effort=high   verdict=review/VERDICT fix=fix rounds=3
stage fix      prompts/fix.md      wave=0 model=opus   effort=high
check cites    wave=4 :: python3 <skill>/scripts/citecheck.py synth/REPORT.md --min-sources 40
check privacy  wave=4 :: ! grep -rnE '/(home|Users)/[a-z]|@[a-z0-9-]+\.(com|org|net)\b' synth/
```

```bash
t42-run.sh init   research/<slug>      # scaffold
t42-run.sh check  research/<slug>      # validate and print the plan
t42-run.sh start  research/<slug>      # background; safe to run again to resume
t42-run.sh status research/<slug>      # live state per stage
t42-run.sh approve research/<slug> synth
t42-run.sh stop   research/<slug>
t42-run.sh reset  research/<slug> track-b   # re-run one stage next start
```

What it guarantees:

| Concern | How |
|---|---|
| One runner per run | pidfile lock checked against the live process command line; stale pidfiles from a crash or reboot are ignored |
| Live status | from the stage PID (alive or not) and the log file's age, never from "the report file exists" |
| Resume | each stage writes a done marker; `start` skips done stages and retries interrupted ones with a recovery note prepended to the prompt |
| Rate limits | the stage log tail is parsed for structured errors only (JSON error objects, HTTP status lines); 429 waits and retries, using retry-after when given; 5xx and overloaded back off; auth and bad-request errors stop; prose that merely mentions rate limits is ignored |
| Silent failures | `out=` files must exist and be non-empty after exit 0, or the stage counts as failed |
| Model and effort routing | per-stage `model=` and `effort=` substituted into the agent template; several agents via `agent.NAME = ...` and `agent=NAME` |
| Human checkpoints | `checkpoint` stops the run after that stage until `approve`; notification sent |
| Review loops | `verdict=` + `fix=` + `rounds=` |
| Stop | by PID and process group, never by pattern matching |
| Notify | on finish, failure and checkpoint: `$T42_NOTIFY` (gets `$T42_TITLE` and `$T42_MSG`), else `notify-send` or macOS notifications |

To survive reboots, run the runner under your service manager (a systemd user unit, launchd agent, or a cron `@reboot` line that calls `start`, which is idempotent). Check the model pin right after launch: read the live command line of the stage process (`ps -o args= -p <pid>`) and confirm the model and effort flags.

### Agent templates (check against your CLI version)

| Agent | Template |
|---|---|
| Claude Code | `claude -p --model {model} --effort {effort} --permission-mode acceptEdits < {prompt}` |
| Codex CLI | `codex exec -m {model} -c model_reasoning_effort={effort} --sandbox workspace-write - < {prompt}` |
| Gemini CLI | `gemini -m {model} --yolo -p "$(cat {prompt})"` |
| OpenCode | `opencode run -m {model} "$(cat {prompt})"` (model as `provider/model`) |
| Hermes | `hermes chat --query-file {prompt} -m {model} --reasoning {effort} --yolo --max-turns 300` |

Permission flags decide what the agent may do unattended. Give research stages the least that works (read, web, write inside the run folder), and keep publishing or sending actions out of unattended stages.

## Routing models and effort

- Breadth tracks (collecting and summarizing many sources): a fast, cheaper model, medium effort.
- Code reading, teardowns, synthesis and review: the strongest model, high effort.
- The reviewer should not be the same session as the author; a different model catches different errors.
- Pin models per run in the pipeline, never by changing global agent settings that other sessions share.

## Re-verification and reruns

- Before a rerun, read the previous review and any human feedback first; list what changed.
- Remove the done marker of every stage that must run again (`reset`), and move partial outputs of abandoned attempts to `stale/` instead of mixing them with new work.
- For a refinement of a finished report, a second pass that live-checks the claims the answer depends on (CONFIRMED / CHANGED / UNVERIFIABLE) is often worth more than new tracks.

## Privacy gate

Before anything leaves the machine (a published report, a shared doc, a repository): scan for local paths, user names, host names, email addresses, tokens and key patterns, plus anything the human marked private. Run a secret scanner when one is available. Any hit blocks the release until it is removed or explicitly allowed. Owner decisions recorded after the research override the research.

## Human checkpoints

Put one after framing (is this the right question?) and one after synthesis (is this the answer you can use?). In unattended runs the runner stops and notifies; nothing is published or sent without an explicit yes from the human.
