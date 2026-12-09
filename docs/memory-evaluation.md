# Memory evaluation · four-arm study

[← Contents](README.md) · [Learning and verification](memory.md) · [Metrics](observability.md)

To test whether Memory Engine helps *actual task quality and resource usage*, compare four isolated arms on the **same** tasks, repository revision, model and settings:

| Arm | Graph | Memory |
|---|---|---|
| `baseline` | No | No |
| `graph` | Yes | No |
| `memory` | No | Yes |
| `combined` | Yes | Yes |

Freeze memory snapshots before evaluation, avoid learning from held-out tasks, randomize run order, and run each task in fresh worktrees with identical tests and limits. Repeat tasks and **retain failures**.

Store one JSON object per line with fields: `task`, `repeat`, `model`, `revision`, `arm`, `passed`, `input_tokens`, `output_tokens`, `latency_ms`, `cost_usd`.

Analyze externally collected records with:

~~~bash
python -m lyractx.memory_eval results.jsonl
~~~

This analyzer **does not execute agent runs** or fabricate results. The existing `lyractx ab` command compares only two arms for supported headless Claude Q&A; it is not a four-arm memory benchmark.

Report test pass rate and quality alongside input/output tokens, elapsed time and cost. Use independent tests rather than merely checking whether the expected code symbol was found.

[Demo →](DEMO.md) · [Glossary →](glossary.md)