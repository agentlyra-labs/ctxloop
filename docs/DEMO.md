# Eight-minute LyraCtx demonstration

[← Contents](README.md) · [Metrics first →](observability.md)

This is a **run sheet**, not a measured result. Use a clean repository, replace sample queries with questions for that codebase, and never quote unverified savings percentages.

## Prepare

~~~bash
lyractx --version
lyractx init --no-bench
lyractx doctor
lyractx bench
lyractx report --open
~~~

If you plan to show Memory Engine, confirm Node.js 22.13+ and that `lyractx learning` can query local assessments. Test MCP connectivity in your chosen client *before* presenting.

## The live flow

| Time | Show | What to say |
|---|---|---|
| 0–1 min | `lyractx doctor` | Graphify builds a code graph; LyraCtx enriches how code context is delivered |
| 1–2 min | `lyractx find "your real question"` | Locate relevant symbols without opening every file |
| 2–3 min | `lyractx pack "your real task" --budget 1500` | Return bounded, relevant code; inspect actual output |
| 3–4 min | `lyractx impact "RealSymbol"` | Explore dependents before changing code |
| 4–5 min | `lyractx report --open` | Explain simulated baseline versus returned context |
| 5–6 min | Project Intelligence panel | Show discovered document paths and project-aware agents |
| 6–7 min | Learning Qualification / Memory Explorer | Explain candidate, verified and approved states |
| 7–8 min | `lyractx logs` / live report | Show what was instrumented, and what remains invisible |

If the graph doesn't match the task, say so; native discovery may be preferable. Do **not** invent a successful example or hide a negative estimate.

## Optional extensions

**Experiment with Laya:** discuss `lyractx_context_route` as an opt-in advisor, not automatic agent routing.

**Measure actual LLM usage:** run `lyractx ab --dry-run` first. Real `lyractx ab --yes` sessions spend provider usage and should only be run with budget and permission.

**Memory evaluation:** [four-arm design](memory-evaluation.md).

## Presentation rules

- Name the repository, revision, task, model and trial count.
- Say **estimated retrieval context**, not **actual token savings**, for normal dashboard metrics.
- Show actual agent usage only when it comes from a supported recorded A/B run.
- Explain that test correctness is separate from finding the expected code symbol.
- If a client isn't using MCP, don't attribute its work to LyraCtx.

[Glossary →](glossary.md) · [Troubleshooting →](troubleshooting.md)