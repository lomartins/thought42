# Answer format

The reader should get the answer in the first two sentences and be able to check every claim after that.

## Template

```
**Answer:** two or three plain sentences that answer the real question, with the main recommendation.

**Why**
1. First point, specific, with the evidence behind it.[1][3] (confidence: high)
2. Second point.[2] (confidence: medium)
3. ...

**Caveats and what would change this**
- The single biggest uncertainty, and what result would flip the answer.
- Assumptions you made about the user, and how the answer changes if they are wrong.

**How this was researched:** N sub-questions, N sources read (A: n, B: n, C: n), contrarian pass done, searched on YYYY-MM-DD.

**Sources**
[1] Title, publisher, URL (accessed YYYY-MM-DD)
[2] ...
```

Adapt the headings to the user's language. For a short Quick answer the "Why" list can be three points. For decisions, put a comparison table after the answer.

## Confidence scale

| Level | Means |
|---|---|
| **high** | Two or more independent sources including grade A agree, recent data, no credible dissent |
| **medium** | Good sources but one of: single primary source, older data, credible dissent, extrapolation into the future |
| **low** | Thin or conflicting evidence, mostly grade B or C, or a forecast without track record |

Give confidence per point, not only overall. Forecasts about "the coming years" rarely deserve high; say what they rest on.

## Citations

- Cite right after the sentence the source supports: `...in 2026.[4]` Several sources: `[4][7]`.
- At most three ids per sentence. Pick the strongest.
- Only cite sources you opened. Search snippets you could not open are labeled `[snippet]` or left out.
- Reasoning of your own: `[inference]`. Claims you could not check but still want to mention: `[unverified]`. Use them sparingly; a page full of markers means more research is needed.
- Sources block at the end, one per line: `[n] Title, publisher, URL (accessed YYYY-MM-DD)`. Generate it with `scripts/ledger.py render` when you used the ledger.
- Every id cited in the text must appear in the Sources block, and every source listed should be cited.

## Style

- Answer first. No preamble, no restating the question at length.
- Specific beats general: name the skill, the tool, the dataset, the number and its date.
- One recommendation, with conditions, beats a menu of options without guidance.
- Plain words. Short sentences. No filler adjectives.
- Write in the user's language, including the headings. Keep source titles in their original language.
- Say "I don't know" or "the evidence is split" when that is the truth, and say what would settle it.

## Checklist before sending

- [ ] The first sentences answer the real question.
- [ ] Every factual sentence has a citation or an explicit marker.
- [ ] Every key claim has two independent sources, or is flagged.
- [ ] Numbers carry unit, date and place.
- [ ] Caveats name what would change the answer.
- [ ] The research counts are filled in.
- [ ] `scripts/citecheck.py` passes, when scripts can run.
