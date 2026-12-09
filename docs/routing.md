# Chapter 6 · Choosing discovery and choosing a model

[← Contents](README.md) · [Next: Observability →](observability.md)

LyraCtx has **two unrelated routing questions**. Don't confuse them.

| Question | Mechanism | Current reliability |
|---|---|---|
| **Which context should I retrieve?** Native search, hybrid or graph pack | Experimental Laya advisor; not the default |
| **Which LLM tier should handle the task?** Light, standard or heavy | Existing tier recommendation; actual switching depends on client |

## Context routing: native / hybrid / LyraCtx

~~~mermaid
flowchart TD
    T[User task] --> D{Optional local Laya advisor}
    D --> N[Native file search]
    D --> H[Hybrid: targeted pack + native tools]
    D --> G[LyraCtx graph pack + eligible memory]
    D --> F[Unavailable or low budget: native]
~~~

A straightforward change to one page may be fastest with native file discovery. A cross-module dependency refactor may benefit from a graph pack. The right answer depends on evidence, not the size of a flashy savings number.

The experimental MCP tool is:

`lyractx_context_route(task)`

It returns a proposed route, final advised route, estimated native retrieval cost, budget and reason. It **does not automatically execute** that route or intercept IDE tool calls. Agents still follow their installed instructions, which currently prefer graph-first discovery.

### Experimental local setup

The Python package defines an optional extra:

~~~bash
python -m pip install 'lyractx[decision]'
~~~

The adapter attempts to load a local Laya checkpoint. **Real inference compatibility, resource usage, model quality and comparative savings have not yet been validated in this repo.** No model download is required for the default `lyractx init`. Without Laya, advice fails back to native discovery.

For hybrid, the current advisor caps recommended context to **1,000 tokens**. For graph context, it proposes no more than **75% of estimated native retrieval**, capped at **4,000 tokens**. These are *advisory budget values*, not enforced execution-wide savings.

## Model-tier routing is different

~~~bash
lyractx route "find the login handler"
lyractx route "refactor authentication across five modules"
~~~

This recommends a model tier using task heuristics and graph sizing. It does not transparently switch the session model in Claude or Copilot. The `lyractx codex` launcher can select the model passed to `codex exec` when configured; that is separate from MCP recommendations.

`lyractx usage` reads supported Claude Code transcript data to report observed model mix; it is not a cross-provider billing record.

## What we have not claimed

- No validated production Laya classifier.
- No guaranteed optimal route for any prompt.
- No universal programmatic model switching across all IDEs.
- No independently measured token savings merely from a routing decision.

[How to validate decisions →](observability.md) · [Command reference →](reference.md)