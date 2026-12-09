# Chapter 10 · Troubleshooting and FAQ

[← Contents](README.md) · [Next: Glossary →](glossary.md)

## Why isn't LyraCtx showing up inside Codex, Claude or Copilot?

Run:

~~~bash
lyractx --version
lyractx doctor
~~~

Verify the MCP entry exists in the client's settings, restart the IDE, then approve or trust the server/workspace. A successful `lyractx init` run proves local setup completed, **not** that the agent used MCP for its next prompt.

## Why are there no live activity logs in the terminal?

IDE-managed MCP subprocesses are separate from the shell in which you ran `lyractx init`. To inspect recorded events:

~~~bash
lyractx logs
lyractx logs --follow
lyractx report --live --open
~~~

The reports show instrumented LyraCtx actions. They cannot currently reconstruct all internal IDE actions or provider tokens.

## Why does the dashboard show a negative reduction?

A negative estimate means the context pack was larger than the simulated native baseline. Try a smaller budget, direct file reads, or a narrower query. This is **not** measured LLM overbilling. [Read the methodology](observability.md#why-negative-savings-are-possible).

## Why did a routine change not create a memory?

Qualification is intentionally selective. The implementer must indicate novelty, reuse and future benefit; the gate also checks evidence and duplicates. An ordinary button colour change may produce a rejected assessment. `lyractx learning` shows the reason.

## Why can't the retriever create a learning?

That is deliberate: the generated retriever is a **read-only** specialist. The implementer is responsible for changes, tests and qualification assessments. The restriction is presently instruction-based.

## Why isn't my docs/ folder being read fully?

Project Intelligence is presently **metadata discovery** (paths and categories), not full semantic document indexing. The agent should open relevant documents on demand. Adding documents may require rerunning `lyractx init --no-bench` to refresh the inventory and generated agent guidance.

## What if Memory Engine isn't available?

Check Node.js 22.13+, npm and whether `.lyractx/memory-runtime/` exists. Initialization can fail open so graph retrieval still works. A stored `memory.enabled: false` configuration is not overwritten by `init`. If you deliberately want code-only operation, use `lyractx init --no-memory`.

## What if npm says the Python version cannot be resolved?

npm's `lyractx` command is a thin wrapper that uses `uvx` or `pipx` to run the **same version** of the Python package. Both registries must contain that version. Check `lyractx --version`, your package registries and installer cache. Do not assume npm success means its pinned PyPI release exists.

## Why doesn't Laya route my prompt automatically?

The `lyractx_context_route` MCP tool is **experimental and advisory**. It requires an optional local model installation, and the default agent instructions still request graph-first retrieval. It does not replace `lyractx route`, which is model-tier advice.

## Why can the report still show old values?

`lyractx report --open` regenerates the static HTML. `lyractx bench` populates offline data separately from live usage. Browser cache and an older installed Python version can also explain differences.

## How do I update safely?

~~~bash
pipx upgrade lyractx
lyractx --version
lyractx init --no-bench
lyractx doctor
lyractx report --open
~~~

Re-initializing updates LyraCtx-owned instruction files. Review generated changes before committing them to a project. For sensitive environments, keep the Memory Engine database and local dashboard private.

[Reference →](reference.md) · [Glossary →](glossary.md)