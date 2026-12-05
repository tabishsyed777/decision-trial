# Decision Trial

An evidence-cited decision workflow: an AI researcher proposes ratings, a challenger reviews them, and a deterministic judge computes a weighted ranking or abstains. Includes a reproducible no-key demo and optional live OpenAI mode.

## What happens to a decision case?

| Stage | Input | Output |
| --- | --- | --- |
| Researcher | Options, weighted criteria and source texts | A rating for each option and criterion, with a source ID and supporting quote |
| Challenger | Case and proposed ratings | Warnings for review or blocking issues |
| Judge | Validated ratings, weights and review | Weighted ranking, explicit tie or abstention |
| Sensitivity check | Complete, unblocked rating matrix | Rankings under individual weight changes |

![Weighted scores from the fictional hosting case](reports/chart.svg)

Birch leads on speed and support. Atlas leads on cost. The values above come from the bundled scripted case. Inspect the quoted evidence and each changed-weight result in the [demo report](reports/demo/report.md), [machine-readable verdict](reports/demo/report.json), or [provider trace](reports/demo/trace.json).

## Quick start

Requires Python 3.10+. No third-party packages are required.

```bash
python -m unittest discover -s tests -v
python decision.py --out work/demo
```

Read `work/demo/report.md`. The same directory contains a structured `report.json` and a two-stage `trace.json`.

**Default mode uses scripted responses for the bundled fictional hosting example. It does not call an AI model.**

## Live AI mode

Set `OPENAI_API_KEY` in your environment and optionally `OPENAI_MODEL` (default `gpt-4.1-mini`):

```bash
python decision.py --live --case examples/case.json --out work/live
```

This sends the supplied case and evidence to OpenAI and incurs API usage. The provider makes at most two requests per run, with timeouts and bounded response sizes. API failures stop execution; they never silently turn into demo responses. Never commit keys. Sources and provider outputs appear in local reports/traces, so treat those files according to the data they contain.

## Case format

Use the structure in `examples/case.json`:

- `question`: decision question.
- `options`: unique string IDs and readable names; at least two options.
- `criteria`: unique IDs, names, and positive finite weights. Weights are normalized locally.
- `sources`: unique IDs, titles, and nonempty evidence text.

Custom cases require live mode. The scripted provider supports only the bundled example.

The researcher supplies subjective scores from 0 to 5, source IDs, exact supporting quotes, and reasons. Unknown citations, fabricated quotes, duplicate score cells, and invalid numeric scores are rejected. The challenger identifies warnings or blocking issues. The judge abstains if any option/criterion evidence is missing or a blocking issue remains. Ties are explicit; lexical sort order does not become a winner.

For complete, unblocked matrices, the judge recalculates winners after individually scaling each criterion weight by 0.5 and 1.5. This is a limited sensitivity exercise, not exhaustive robustness analysis. There is no unbounded agent loop or hidden retry.

## Evidence limits

Exact-quote validation proves a quote occurs in a supplied source. It does not prove the quote supports a rating or that the source is true. Ratings and challenger reviews may be wrong and need human review. Source text is treated as untrusted data in the model instruction, but this instruction is not a proof of prompt-injection resistance. No browsing, source fact-checking, or real-world decision outcome evaluation is performed.

## Tests

The suite covers the demo workflow, schema and numerical validation, unknown citations, fabricated quotes, duplicate/missing cells, blocking reviews, ties, weight sensitivity, missing credentials, API failures, and the live HTTP transport contract using a controlled local server. No paid live model call was made because no API key was available. See `VALIDATION.md`.

GitHub Actions runs tests and the demo. Example report and test evidence are included in `examples/`.

[Raw output from the publication test run](reports/tests.txt)
