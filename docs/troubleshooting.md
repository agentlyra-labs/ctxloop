# Chapter 10 · Troubleshooting and FAQ

[← Contents](README.md) · [Next: Glossary →](glossary.md)

## Why isn't Ctxloop showing up inside Codex, Claude or Copilot?

Run:

~~~bash
ctxloop --version
ctxloop doctor
~~~

Verify the MCP entry exists in the client's settings, restart the IDE, then approve or trust the server/workspace. A successful `ctxloop init` run proves local setup completed, **not** that the agent used MCP for its next prompt.

## Why are there no live activity logs in the terminal?

IDE-managed MCP subprocesses are separate from the shell in which you ran `ctxloop init`. To inspect recorded events:

~~~bash
ctxloop logs
ctxloop logs --follow
ctxloop report --live --open
~~~

The reports show instrumented Ctxloop actions. They cannot currently reconstruct all internal IDE actions or provider tokens.

## Why does the dashboard show a negative reduction?

A negative estimate means the context pack was larger than the simulated native baseline. Try a smaller budget, direct file reads, or a narrower query. This is **not** measured LLM overbilling. [Read the methodology](observability.md#why-negative-savings-are-possible).

## Why did a routine change not create a memory?

Qualification is intentionally selective. The implementer must indicate novelty, reuse and future benefit; the gate also checks evidence and duplicates. An ordinary button colour change may produce a rejected assessment. `ctxloop learning` shows the reason.

## Why can't the retriever create a learning?

That is deliberate: the generated retriever is a **read-only** specialist. The implementer is responsible for changes, tests and qualification assessments. The restriction is presently instruction-based.

## Why isn't my docs/ folder being read fully?

Project Intelligence is presently **metadata discovery** (paths and categories), not full semantic document indexing. The agent should open relevant documents on demand. Adding documents may require rerunning `ctxloop init --no-bench` to refresh the inventory and generated agent guidance.

## What if Memory Engine isn't available?

Check Node.js 22.13+, npm and whether `.ctxloop/memory-runtime/` exists. Initialization can fail open so graph retrieval still works. A stored `memory.enabled: false` configuration is not overwritten by `init`. If you deliberately want code-only operation, use `ctxloop init --no-memory`.

## What if npm says the Python version cannot be resolved?

npm's `ctxloop` command is a thin wrapper that uses `uvx` or `pipx` to run the **same version** of the Python package. Both registries must contain that version. Check `ctxloop --version`, your package registries and installer cache. Do not assume npm success means its pinned PyPI release exists.

## Why doesn't Laya route my prompt automatically?

The `ctxloop_context_route` MCP tool is **experimental and advisory**. It requires an optional local model installation, and the default agent instructions still request graph-first retrieval. It does not replace `ctxloop route`, which is model-tier advice.

## Why can the report still show old values?

`ctxloop report --open` regenerates the static HTML. `ctxloop bench` populates offline data separately from live usage. Browser cache and an older installed Python version can also explain differences.

## How do I update safely?

~~~bash
pipx upgrade ctxloop
ctxloop --version
ctxloop init --no-bench
ctxloop doctor
ctxloop report --open
~~~

Re-initializing updates Ctxloop-owned instruction files. Review generated changes before committing them to a project. For sensitive environments, keep the Memory Engine database and local dashboard private.

[Reference →](reference.md) · [Glossary →](glossary.md)