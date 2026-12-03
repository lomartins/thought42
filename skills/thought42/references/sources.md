# Sources: the ladder, the routes, the traps

## Grades

| Grade | What counts | Use it for |
|---|---|---|
| **A, primary** | Official statistics and datasets, regulators and filings, official docs, specs and changelogs, peer-reviewed papers and preprints with data, source code, job postings and usage data read at the source, product pages read in full, your own run or measurement | Key claims, numbers, mechanisms |
| **B, reputable secondary** | Journalism with named sources, analyst or industry reports that state their method, expert write-ups with their own data, recorded talks by practitioners | Context, synthesis, leads to primaries |
| **C, opinion or aggregate** | Blogs without data, forums, social posts, listicles, SEO pages, AI-generated summaries, marketing pages | Sentiment, leads, "what people say" |

Rules:
- A key claim needs at least one A source, or an explicit "single-source" or "no primary found" flag.
- Grade C is evidence that people say something, not that it is true. Write "users report..." and pair it with data when possible.
- A page can contain several grades: a news article quoting a government dataset is B; the dataset itself is A. Follow the link and cite the dataset.

## Triage order

Start where the truth lives, then widen:

1. Official data, docs, code and filings.
2. Issues, changelogs, release notes, terms and pricing pages (things change here first).
3. Papers and preprints. Prefer the paper to the blog post about it.
4. Practitioner material: talks, engineering blogs, recorded demos.
5. Press and analysts.
6. Community: forums, Q&A sites, social. Useful for pain points and contrarian leads.
7. Aggregators last.

Stop deepening a branch when two independent primary sources agree, or when the sub-question is already answered to the confidence the answer needs.

## Routes by source type

| Need | Route |
|---|---|
| Labor demand, skills, wages | Job posting datasets and boards, national statistics offices, employer surveys with method, platform research reports that publish their sample |
| Technology usage and adoption | Developer surveys with stated sample, package download stats, platform usage reports, public dashboards |
| Product facts | The product's own docs, pricing, changelog and terms; then a hands-on run or teardown |
| How something works | Source code, specs, docs; then observation (network, DOM, logs); then reverse engineering of artifacts |
| Research consensus | Papers, surveys and meta-analyses; check citations and replication; note preprint vs reviewed |
| Market and competitors | Company pages, filings, changelogs, app store listings, review sites for complaints, job postings as a weak signal of plans |
| Sentiment and pain | Forums, issue trackers, app reviews, social search; dedupe by event; count independent voices |
| Video | Transcripts are the citation source; frames or screenshots for what is shown; never cite a timestamp you did not extract |

Fan out across types. "What are people saying about X" is never one web search.

## Contrarian search

For every emerging conclusion, run at least one search designed to break it:

- "<claim> overrated", "<claim> wrong", "<claim> criticism", "<thing> failed", "against <position>"
- Search for data that would contradict it, not only opinions.
- Look for people who would lose if the claim were true, and people who would gain. Weigh both.

## Freshness

- Write the date of the data, not only the date you accessed it. A 2026 article citing 2022 data is 2022 data.
- For fast-moving topics (AI tools, prices, model versions, regulations), prefer sources from the last 12 months and say when you could not find recent data.
- Pages change. When a claim matters, re-check the live page and record the access date.
- Country-specific pages can contradict global FAQs. When geography matters, read the local terms.
- Compare old and new versions of a page (archive snapshots) when a change itself is the finding.

## Blocked, paywalled or JS-heavy pages

Try in this order and keep the provenance:

1. A browser tool or a reader that renders JavaScript.
2. The same content from an API, JSON endpoint, RSS feed or sitemap of the same site.
3. An archived snapshot (web archives). Cite as "archived on <date>"; never present a snapshot as the live page.
4. Another primary source for the same fact.

Watch for fake successes: interstitial pages ("Just a moment", "Redirecting", consent walls), tiny redirect stubs and rate-limit pages served with a success status. Check that the body contains the content you expected before using it.
If nothing works, report the gap. Do not cite the search snippet as if you read the page; label it `[snippet]`.

## Numbers

- Keep unit, date, geography, population and denominator with every number.
- Check each important number against a second independent source. If they differ, report both and why.
- Trace a viral statistic to its origin. Drop numbers whose origin says "modelled", "estimated" or has no method, or label them as estimates.
- Do arithmetic with a tool when possible and show the inputs.
- Convert currencies with a dated rate and state the date.

## Counting sources honestly

- Ten articles quoting one report count as one source.
- Two pages from the same organization are not independent.
- Count distinct sites (registered domains) as a quick independence check; `scripts/ledger.py stats` does this.
