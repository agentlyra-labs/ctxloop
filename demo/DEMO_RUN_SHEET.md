# Live operator run sheet — 3 Nov 2026

Run from a pinned sample repo with Graphsnip installed; replace `<...>` placeholders with verified names. These are **instructions**, not recorded results.

```bash
ctxloop doctor
ctxloop init
ctxloop embed
ctxloop embed --status
ctxloop find "<exact symbol name>"
ctxloop symbol "<exact symbol name>"
ctxloop find "<plain English behavior question>"
ctxloop pack "<same question phrased as task>"
ctxloop impact "<exact symbol name>"
ctxloop outline "<relative/path/to/file>"
ctxloop route "find where authentication is checked"
ctxloop route "refactor authentication across modules"
ctxloop usage
ctxloop eval --tasks docs/semantic-tasks.example.json
ctxloop bench
ctxloop ab --dry-run
ctxloop stats
ctxloop report --open
```

The example evaluation file may need task-specific expected symbols before it is meaningful. For actual measurements, prepare a validated evaluation dataset and check paid A/B budget before `ctxloop ab --yes --repeats 3`.

### MCP call order for a multi-module question
`ctxloop_route` → `ctxloop_find` → `ctxloop_pack` → `ctxloop_impact` → `ctxloop_symbol` (only if necessary) → `ctxloop_savings`. `ctxloop_outline` is optional for large files. Tool selection is a suggested flow, **not** a claim that all clients invoke it automatically.

### Metrics slide template (fill from actual runs)
| Metric | Claude alone | Graphify alone | Graphsnip | Evidence |
|---|---|---|---|---|
| Retrieval context tokens (estimate) | TBD | TBD | TBD | bench |
| Total agent input tokens (measured) | TBD | TBD | TBD | CLI usage |
| Cache input/output tokens (measured) | TBD | TBD | TBD | CLI usage |
| Total USD (measured) | TBD | TBD | TBD | CLI usage |
| Wall time | TBD | TBD | TBD | stopwatch/logs |
| Expected symbol recall | TBD | TBD | TBD | eval |
| Tests passing on actual code change | TBD | TBD | TBD | test suite |

Note: current `ctxloop ab` supports a with/without Graphsnip comparison for read-only Claude runs; a full three-way task-complete comparison and code-change test outcome must be orchestrated separately.
