# LyraCtx — npm launcher

**Less context. More intelligence.**

LyraCtx is an LLM optimization engine: knowledge graph repository intelligence, context and token optimization, model routing and decision intelligence for Claude Code, GitHub Copilot and Codex, with optional Memory Engine integration.

> The npm package is a **launcher** for a matching Python `lyractx` release—not a standalone JavaScript implementation. It tries `uvx`, then `pipx`, then an already-installed matching Python package.

## Install

> **Pending release.** LyraCtx is not published to npm or PyPI yet; the commands below work only after publication. For local installation see the [README](https://github.com/agentlyra-labs/lyractx#installation).

~~~bash
npm install -g lyractx
lyractx --version
cd path/to/your/repo
lyractx init
lyractx doctor
lyractx report --open
~~~

**Requires:** Python **3.10+** and `uvx` or `pipx` (or an installed matching Python `lyractx`); Node.js is needed to run the npm launcher. The optional Memory Engine initialization requires Node.js **22.13+** and npm and may download its local dependency.

If the npm wrapper cannot resolve the matching Python version, verify that both npm and PyPI have published that version. A successful npm installation alone does not prove the corresponding Python package is available.

## Learn more

- [Read-first README](https://github.com/agentlyra-labs/lyractx)
- [Documentation handbook and glossary](https://github.com/agentlyra-labs/lyractx/blob/main/docs/README.md)
- [10-minute quickstart](https://github.com/agentlyra-labs/lyractx/blob/main/docs/quickstart.md)
- [Commands and MCP tools](https://github.com/agentlyra-labs/lyractx/blob/main/docs/reference.md)
- [Why context savings are estimates](https://github.com/agentlyra-labs/lyractx/blob/main/docs/observability.md)
- [Troubleshooting](https://github.com/agentlyra-labs/lyractx/blob/main/docs/troubleshooting.md)

[Apache-2.0 license](https://github.com/agentlyra-labs/lyractx/blob/main/LICENSE). Built on Graphify.