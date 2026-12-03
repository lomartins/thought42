# Product teardowns and reverse engineering

Use this when the question is "how good is X", "how does X work", "what does X actually do" or "X versus Y". Text about a product is not the product. Look at it, run it, measure it.

## Teardown checklist

For each product in scope:

1. **Identity.** Exact name, version or build, platform, date you looked. For code: repository, commit, date, license.
2. **Screens.** Capture screenshots of the flows that matter (onboarding, the core task, pricing, settings, errors, limits). Save them next to the notes with an index:

   | file | product | page or screen | source URL | accessed | what it shows |
   |---|---|---|---|---|---|

   Prefer your own captures. Official images are fine when labeled as marketing images.
3. **Look with vision.** Describe only what is visible in the pixels: layout, states, labels, numbers, friction. For each screen note one "strong" (worth copying) and one "weak" (a gap or pain) observation.
4. **Pricing and limits.** Read pricing and terms pages in full. Record units (per seat, per month, per call), what is included, overage, lock-ins, and the date.
5. **Changelog.** What shipped recently tells you direction. Recent removals and price changes are findings.
6. **Complaints.** Mine reviews, issue trackers, forums and app stores. Group by theme, dedupe by event, count independent voices, keep one link per theme.
7. **Run it** when you can: install, do the core task, time it, note errors. A measured number beats any reported one; label anything you did not measure.

Every teardown claim cites a screenshot file, a page, or a measurement. A product section without at least one image or one run is a description, not a teardown.

## Finding the gap

Cross the recurring complaints with what the offers leave out. A gap worth reporting appears in two or more independent sources and is something people pay to solve. State it with the evidence links, then the opportunity.

## Black-box reverse engineering

When docs are thin and the question is how something works, observe behavior. Stay inside these limits:

- Observe, do not break. Use what the software exposes to you as a user: the DOM and accessibility tree, network requests from your own session, logs, manifests, public packages, strings, public source.
- Never bypass encryption, DRM, authentication or paywalls. Never redistribute proprietary code or assets. Respect terms of service and local law.
- Verify artifacts before analysis (signatures, checksums from the vendor) and never run untrusted binaries outside a sandbox.

Techniques, cheapest first:

| Target | Technique |
|---|---|
| Open-source project | Clone at a pinned commit; map the tree (one line of purpose per folder), entry points, build path and main imports; cite `path:line` with the literal constant or config value |
| Web app | Browser devtools or a headless browser: DOM, network waterfall, loaded bundles, local storage keys; drive states through the UI and record what changes |
| Desktop app (Electron or similar) | Inspect the packaged resources and bundled JavaScript; read manifests and config defaults |
| Mobile app | Manifest (permissions, components), resources and layout ids, network behavior in an emulator you control |
| API or CLI | Help output, version flags, error envelopes, dry runs; record exact commands and outputs |

Rules for claims:

- Separate **observed** (you saw it run), **static** (you read it in code or config, not seen running) and **inferred** (your reading). Never imply static reading observed execution.
- Quote the literal value: the timeout, the limit, the flag name, with `file:line` or the request that showed it.
- Code comments can be stale; behavior wins over comments.
- A search that finds nothing in the code is bounded: "no match for pattern P in tree T at commit C".
- Measure geometry, timing and sizes with tools, not by eyeballing screenshots.

## Architecture map (for code questions)

Include verbatim, not as prose:

- pruned directory tree with one line of purpose per directory,
- entry points (CLI, app, server bootstrap),
- build and packaging path,
- top cross-module imports, counted with a search, not guessed.

## Keep it tidy

Raw captures, decoded trees and logs go in a scratch folder. The research folder keeps the distilled findings and the screenshot index. Close any browsers, emulators or sessions you started, by their process id.
