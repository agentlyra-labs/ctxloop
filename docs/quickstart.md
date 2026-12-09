# Chapter 1 · Quickstart

[← Contents](README.md) · [Next: First workflow →](workflow.md)

## Before you begin

- Python **3.10 or later**, plus a way to install Python command-line applications such as `pipx`.
- A repository to analyze.
- For **Memory Engine**, Node.js **22.13+** and npm. The initializer can install a local runtime if none is available.
- Optional: Claude Code, Codex, or GitHub Copilot with MCP support. CLI retrieval works without any IDE integration.

![LyraCtx initialization journey illustration, no invented metrics](img/init-terminal.svg)

*The stages shown are an illustrative map of the current initializer, not captured console output.*

## Step 1 · Install

~~~bash
pipx install lyractx
lyractx --version
~~~

Alternatively install from PyPI in an isolated Python environment. The npm package is a thin launcher for a matching Python version; it requires a working `uvx`, `pipx`, or Python installation.

## Step 2 · Initialize your repository

~~~bash
cd path/to/repo
lyractx init
~~~

The initializer:

1. Builds a Graphify code graph locally.
2. Writes supported MCP registrations and LyraCtx guidance without replacing unrelated user content.
3. Tries to initialize local Memory Engine (which may require a dependency download).
4. Runs an **offline retrieval benchmark** unless skipped.
5. Writes `.lyractx/dashboard.html`.

It also discovers project documentation, existing agent definitions, rules, and skills **by filename and location**, stores `.lyractx/project-intelligence.json`, and generates repository-aware implementer and retriever instructions.

For a leaner setup:

~~~bash
lyractx init --no-bench --no-memory
~~~

For a preview without making most installation changes:

~~~bash
lyractx init --dry-run
~~~

`--no-memory` skips initialization; it does not uninstall an existing Memory Engine. `--dry-run` is not a benchmark.

## Step 3 · Check the environment

~~~bash
lyractx doctor
lyractx status
~~~

`doctor` inspects dependencies and registered MCP clients and, by default, probes configured MCP servers. If tools do not appear in your IDE, restart it and approve or trust the workspace/MCP integration as required.

## Step 4 · Ask a real code question

~~~bash
lyractx find "where is request validation implemented"
lyractx pack "explain request validation and its callers" --budget 1600
~~~

Replace the example with something relevant to your repository. LyraCtx cannot guarantee every pack will be cheaper or more useful than opening a file.

## Step 5 · See **your** report

~~~bash
lyractx report --open
~~~

For an interactive local report with a live activity area and Memory Engine console:

~~~bash
lyractx report --live --open
~~~

Use `Ctrl+C` to stop the local live server. Its activity stream contains instrumented actions, not every step your coding agent takes.

## Step 6 · Try an agent

Restart Claude Code, Codex, or Copilot. Check that the `lyractx` MCP server appears in the client's tool list. You can ask, for example:

> Find the component that renders the settings page. Explain which file you would change and why. Do not modify anything yet.

If your agent did not call a LyraCtx MCP tool, don't count it as a LyraCtx retrieval run.

## Next steps

[First workflow →](workflow.md) · [Understand the report →](observability.md) · [Troubleshoot →](troubleshooting.md)