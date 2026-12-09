# Migrating from Ctxloop or GraphSnip to LyraCtx

LyraCtx is the new name of Ctxloop (previously GraphSnip). Behaviour is unchanged; names are.

| Before | After |
|---|---|
| `ctxloop` CLI, package and npm name | `lyractx` |
| `.ctxloop/` or `.graphsnip/` project state | `.lyractx/` |
| `CTXLOOP_MODE`, `CTXLOOP_PRICE_PER_MTOK`, `CTXLOOP_SEMANTIC`, `CTXLOOP_EMBEDDER` | `LYRACTX_*` |
| MCP server `ctxloop`, tools `ctxloop_*` | server `lyractx`, tools `lyractx_*` |
| Slash commands `/ctxloop`, `/ctxloop-deep`; agents `ctxloop-*` | `/lyractx`, `/lyractx-deep`; `lyractx-*` |
| Python `import ctxloop` | `import lyractx` |

## What happens automatically

- The first time LyraCtx opens a project that has `.ctxloop/` or `.graphsnip/` and no `.lyractx/`, the directory is **renamed**, preserving ledger, config, memory runtime and reports. If `.lyractx/` already exists nothing is moved and the old directory is left untouched.
- `lyractx install` removes only integrations that the old tools generated (MCP entry, marked guidance blocks, hook, tool permissions, generated commands and agents) and writes the new ones. Files you wrote are kept.

## What you must do

1. `pip uninstall ctxloop` and install LyraCtx.
2. Rename any `CTXLOOP_*` environment variables.
3. Re-run `lyractx install` in each repository, then restart your agent or IDE.
4. Update `.gitignore` if you listed `.ctxloop/` (`lyractx install` adds `.lyractx/`).

No `ctxloop` command alias is shipped.
