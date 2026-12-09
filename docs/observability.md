# Chapter 7 · Reports, traces and honest measurements

[← Contents](README.md) · [Next: Architecture →](architecture.md)

## Start with the actual report

~~~bash
lyractx report --open
lyractx report --live --open
~~~

The static report is generated as `.lyractx/dashboard.html`. The live command serves a local browser dashboard and Memory Engine console; stop it with `Ctrl+C`.

![Diagram identifying report sections; representative layout, not a screenshot or benchmark](img/report-map.svg)

The visual guide above depicts the **sections**, not actual results from a repository. Your generated report is the authoritative source for *your* run.

## Know what each number counts

| Metric | What it means | What it **does not** mean |
|---|---|---|
| **Estimated context tokens avoided** | Simulated baseline minus LyraCtx's returned retrieval context | Real LLM bill or saved inference tokens |
| **Estimated context reduction** | That difference divided by simulated baseline | Proven productivity or answer correctness |
| **Observed tool calls** | LyraCtx-recorded calls in selected sources | Every action the coding agent took |
| **Benchmark answered tasks** | Expected symbol and source code found by the offline retrieval check | Tested, correct code changes |
| **Measured A/B usage** | Provider-reported usage for supported headless Claude comparison runs | Generalize to every client or model |
| **Memory inclusions** | Verified memories / approved skills that fit the pack budget | Accuracy improvements attributable to memory |
| **Learning assessments** | Accepted/rejected proposals with reasons | Agent-independent semantic verification |
| **Context route decisions** | The optional advisor's recorded recommendation | Proof the agent followed that route |

### Why negative savings are possible

Suppose the simulated baseline is 1,424 tokens while LyraCtx returns 3,741 tokens:

~~~text
Estimated context difference: 1,424 - 3,741 = -2,317 tokens
Estimated reduction: -162.7%  (a 162.7% increase vs the reference)
~~~

This is a **bad result for the retrieval estimate**, not a negative real-world token charge. Do not hide or relabel it as savings. A simple page edit may be cheaper with a direct targeted read. If the dashboard colors this negatively signed metric like a positive result, treat that as a UI limitation, not evidence of improvement.

### Baseline methodology

For `find` / `pack`, LyraCtx estimates a natural alternative by searching the query's terms and reading the top matching files (up to eight). The implementation uses an approximate token counter, typically characters divided by four unless a supported accurate counter is installed.

The reference strategy is **simulated**. It does not execute a second native agent, measure caching, account for every repeat prompt, or guarantee equivalent quality. Reported estimates can be *larger* or *smaller* than what your agent would actually spend.

## Inspect the trace

~~~bash
lyractx stats --json
lyractx logs
lyractx logs --follow --learning
lyractx learning --json
~~~

Activity is stored locally at `.lyractx/activity.jsonl`. The retrieval ledger is at `.lyractx/ledger.jsonl`.

What is captured: timestamps, instrumented tool names/status, selected query metadata, source category, session ID and returned/estimated context counts where the relevant tool records them.

What is **not** guaranteed: every IDE-internal command, every token sent to the LLM, a perfect correlation between one user prompt and all subsequent calls, or semantic reasons for each graph symbol's rank.

The live dashboard's activity panel polls local events; it is **not** a tracing agent installed inside your IDE.

## Measure actual agent usage separately

~~~bash
lyractx ab --dry-run
# Spend real provider usage only after reviewing the run configuration:
lyractx ab --yes --repeats 2 --max-cost 5
~~~

The A/B command compares supported headless Claude read-only tasks with and without LyraCtx. It records model-reported tokens/cost when available. Same prompt, model, repository revision and independent quality checks matter. Do not confuse that with the offline `lyractx bench` calculation.

For memory-specific claims, use a four-arm evaluation and supply actual results to `python -m lyractx.memory_eval`.

## Dashboard navigation

**Overview:** summary and methodology. **Knowledge Graph:** Graphify map. **Token Analytics:** call-level retrieval estimates. **Model Routing:** tier decisions. **Project Intelligence:** document inventory. **Memory Explorer:** recorded knowledge. **Learning Qualification:** proposals and reasons. **Skills Library:** approved patterns. **Retrieval Trace:** memory inclusion metadata. **Benchmark:** offline retrieval tasks. **Evaluations:** analyses when data exists.

If the UI differs, check the installed `lyractx --version` and rerun `lyractx report` after upgrading.

[Demo with evidence →](DEMO.md) · [Glossary →](glossary.md)