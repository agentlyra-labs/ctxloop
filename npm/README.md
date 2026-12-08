# Ctxloop — npm launcher

**Context that builds. Knowledge that stays.**

Ctxloop gives Claude Code, GitHub Copilot and Codex access to graph-backed, targeted source context, project documentation references and optional evidence-backed learning.

> The npm package is a **launcher** for a matching Python `ctxloop` release—not a standalone JavaScript implementation. It tries `uvx`, then `pipx`, then an already-installed matching Python package.

## Install

~~~bash
npm install -g ctxloop
ctxloop --version
cd path/to/your/repo
ctxloop init
ctxloop doctor
ctxloop report --open
~~~

**Requires:** Python **3.10+** and `uvx` or `pipx` (or an installed matching Python `ctxloop`); Node.js is needed to run the npm launcher. The optional Memory Engine initialization requires Node.js **22.13+** and npm and may download its local dependency.

If the npm wrapper cannot resolve the matching Python version, verify that both npm and PyPI have published that version. A successful npm installation alone does not prove the corresponding Python package is available.

## Learn more

- [Read-first README](https://github.com/naubadnithinkumar/ctxloop)
- [Documentation handbook and glossary](https://github.com/naubadnithinkumar/ctxloop/blob/main/docs/README.md)
- [10-minute quickstart](https://github.com/naubadnithinkumar/ctxloop/blob/main/docs/quickstart.md)
- [Commands and MCP tools](https://github.com/naubadnithinkumar/ctxloop/blob/main/docs/reference.md)
- [Why context savings are estimates](https://github.com/naubadnithinkumar/ctxloop/blob/main/docs/observability.md)
- [Troubleshooting](https://github.com/naubadnithinkumar/ctxloop/blob/main/docs/troubleshooting.md)

[Apache-2.0 license](https://github.com/naubadnithinkumar/ctxloop/blob/main/LICENSE). Built on Graphify.