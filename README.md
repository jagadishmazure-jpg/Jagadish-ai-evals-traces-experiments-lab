# AI Evals Traces and Experiments Lab

By Aventure Cloud

An offline, simulated hands-on lab: a trace recorder (spans with cost and latency, trace list, summary, trace graph), a deterministic completeness judge implementing a binary rubric, a failure-only dataset builder, and an experiment runner that proves improvement by scoring agent v1 and v2 with the same judge.

## Architecture

```mermaid
flowchart LR
    Q[12 fictional queries] --> C[Researcher + writer crew, simulated]
    C --> T[Trace recorder: spans, cost, latency]
    T --> J[Completeness judge: 1.0 / 0.0 + annotation]
    J --> F[Failure-only dataset: 6 cases]
    F --> V2[Improved instructions v2]
    V2 --> J
    J --> I[Improvement: 0.5 on failures]
```

## How it works

- `traces.py` simulates a trace observability platform: register a project name, auto-instrument, and record traces whose spans follow crew → agent → task → prompt → tool → data → final report. Summaries report trace count, total cost and latency; every trace lists input, output and status.
- `judge.py` is a deterministic rubric implementation standing in for a judge prompt: entity coverage, focus addressed, financial data (more than one ratio, current price, recent news window), depth, and an explicit comparison statement when several entities are asked about. Missing or failed items make the verdict incomplete (0.0); otherwise complete (1.0), always with an explanation.
- `experiments.py` runs twelve fictional financial-report queries (varied companies and focus areas, including multi-entity comparisons) through a weak-instruction v1 and an improved v2, builds a dataset from the six failures only, and reruns v2 on that dataset with the same judge.

## Real run output

From `python3 demo.py` (abridged):

```text
Project: financial-report-crew (auto-instrumented, simulated)
Traces: 12, total cost $0.4560, total latency 36000 ms, success rate 100%
Trace graph: crew -> researcher -> research-task -> research-prompt -> web-search-tool -> financial-data -> writer -> final-report
Experiment v1 completeness: 0.50 (6/12 complete) - room to grow
Failure-only dataset: 6 cases
Experiment v2 on failures (same judge): 0.50 (3/6 of the previous failures now pass)
Experiment v2 on the full set: 0.75 (9/12)
```

The gate (`python3 eval_gate.py`) verifies trace recording, the 0.50 v1 score, the six-case failure dataset, the 0.50 v2-on-failures improvement, binary judging with explanations, and rejection of malformed inputs, ending in `GATE PASS`.

## How to run

```bash
python3 demo.py
python3 eval_gate.py
~/.local/bin/uv run --with pytest python -m pytest -q
```

Standard library only. No network, no live model, no API keys.

## Honest limits

- Everything is simulated and labelled as such: the crew, the web search tool, prices and reports are fictional, and the judge is a deterministic rubric, not a live model judge.
- Cost and latency figures are illustrative constants per span.
- The lab teaches the workflow — traces, judging, failure-driven experiments — not any specific vendor platform.

Knowledge notes live in [knowledge/](knowledge/README.md).
