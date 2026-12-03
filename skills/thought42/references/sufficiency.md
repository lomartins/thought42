# The sufficiency rule

Research ends by rule. Feeling done is not evidence of being done, and the first page of search results agreeing with you is not saturation.

## The five conditions

Stop gathering only when all five hold.

### 1. Coverage
Every sub-question has a status (answered, partial, unresolved) and the evidence behind it. "Unresolved" is allowed when you searched with a stated boundary and say so in the answer.

### 2. Independence
Every key claim has two or more independent sources, and at least one is grade A. A key claim is one that, if false, would change the answer.
If a key claim has only one source, either find another or flag it in the answer as single-source with lower confidence.

### 3. Saturation
New sources stopped changing the answer. Track it: after each batch of new sources, ask "did the ranking, the recommendation or the confidence change?". Stop when the last 3 (Quick) or 5 (Standard) new sources changed nothing.
In durable runs, saturation is per track and again at synthesis.

### 4. Dissent
You searched for the strongest opposing view and either changed the answer or can say in one sentence why it does not apply.

### 5. Freshness
Time-sensitive facts carry the date of their data and fit the horizon of the question. For "the coming years" questions, current data (last 12 months) plus forecasts with stated methods.

## Floors by depth

| Mode | Sources (minimum) | Distinct sites (minimum) | Grade A share |
|---|---|---|---|
| Quick | 8 | 5 | at least 2 A sources |
| Standard | 20 | 10 | at least a third A |
| Durable | per track: 20; total: as the brief requires | per track: 10 | at least a third A |

Floors stop lazy answers. They are not targets: if saturation has not happened, keep going past the floor. `scripts/citecheck.py --min-sources N --min-domains M` enforces the floor on the final answer.

## Depth scorecard

Use this to judge a section of your own work or a track in a review. Score each sub-question:

| Score | Meaning |
|---|---|
| 0 | not covered |
| 1 | mentioned without sources |
| 2 | sourced description |
| 3 | sourced and checked: cross-referenced, measured, run or traced to origin |

A Standard answer needs every key sub-question at 2 or more, and the ones the recommendation rests on at 3.

## When the budget runs out

Time, tokens or tool calls can run out before the rule holds. Then:

1. Stop gathering and write the answer from what you have.
2. Mark each failing condition in the answer ("only one primary source found for the wage data").
3. Lower the confidence of the affected points.
4. Say what the next pass would check first.

An honest partial answer beats a confident one built on gaps.

## Anti-patterns

- Stopping because three listicles agree. They often copy one another; check their origin.
- Stopping at the floor count when the last sources were still changing the answer.
- Continuing forever. Once saturation holds, more sources add cost, not truth.
- Counting the same organization twice as independent.
