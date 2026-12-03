# Finding the real question

Most bad research answers a question nobody asked. Spend two minutes here before the first search.

## The four lines

Write these before searching. Keep them in the notes file so a resumed run can see them.

- **Asked:** the literal words.
- **Real question:** the decision or understanding behind the words.
- **Good answer looks like:** the form that would settle it.
- **Assumptions:** what you fill in when the user did not say.

Example:

- Asked: "What are the best skills to learn for the coming years with AI?"
- Real question: Where should this person put limited learning time over the next 2 to 5 years so their work stays valuable as AI tools spread?
- Good answer looks like: a short ranked list of skills, each with why (evidence of demand or durability), how to start, and who it suits; plus what to deprioritize.
- Assumptions: an adult who works or will work for income; no specific field given, so cover broadly useful skills and note how the ranking shifts by field.

## Signals that the real question differs from the asked one

- "Best" without a criterion. Best for whom, measured how, over what period?
- A tool or product named inside a goal ("Should I use X for Y?"). The real question is usually about Y.
- A time word ("coming years", "now", "still"). The answer must be dated and the horizon stated.
- A yes or no question about a complex choice. The useful answer is "yes if..., no if...".
- An emotional frame ("Is it too late to..."). Answer the fact and the decision, plainly.

## When to ask and when to assume

Ask one short question only when two reasonable assumptions would lead to opposite answers and the user is available. Otherwise state the assumption in the answer and offer the variant: "If you meant X instead, the ranking changes like this."
In unattended or background runs, never block on a question. Assume, record the assumption, and move on.

## Sub-question tree

Break the real question into 3 to 8 sub-questions that together are enough to answer it. Each one gets:

| Field | Meaning |
|---|---|
| id | SQ1, SQ2 ... stable for the whole run |
| question | one sentence |
| evidence that settles it | the kind of data or source that would answer it |
| primary source type | where that evidence lives (statistics office, job postings, docs, papers, the product itself) |
| status | open, answered, partial, unresolved |

Always include three kinds:

1. **Current state:** what is measurably true now. Data with dates.
2. **Mechanism:** why it is true or how it works. This is what makes an answer durable instead of a snapshot.
3. **Contrarian:** what would make the emerging answer wrong, and who argues that.

For forecasts add **base rate** (how often things like this happen) and **leading indicators** (what to watch).
For comparisons add **criteria** (the axes that matter to this user) before collecting facts per option.
For "how does it work" add **observable behavior** (what you can run, capture or read in code).

## Scope guardrails

- Write exclusions explicitly ("not covering hiring in a specific country") so the answer does not drift.
- If the question spans more than about 8 sub-questions, it is a durable run: split into tracks (see `durable-mode.md`).
- Revisit the four lines after the first round of gathering. If the evidence shows the question was framed wrong, reframe it and say so in the answer.
