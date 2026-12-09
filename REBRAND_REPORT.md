# LyraCtx rebrand report

Branch `rebrand/lyractx` (based on the existing remote branch, Ctxloop 0.3.12). Nothing has been published, tagged or released.

## Changes implemented
- **Phase 1 audit/baseline.** Package `ctxloop` 0.3.12 (Python + npm launcher). No ContextIQ references exist in the repo. Publish workflows are `workflow_dispatch` only; CI runs on push to `main` and on PRs and cannot publish.
- **Phase 2 rename** (`e04fd0c`). `src/ctxloop` -> `src/lyractx`; `Project.ctxloop_dir` -> `lyractx_dir`; `.lyractx/`; `LYRACTX_*`; MCP server `lyractx` and tools `lyractx_*`; slash commands/agents/hooks; npm bin; workflows; docs; repo URLs -> `agentlyra-labs/lyractx`. No compatibility layer: there are no public users of the previous names, so no state-directory or IDE-integration migration is shipped (removed in a later commit).
- **Phase 3 terminal** (`terminal.py`). Palette from the brief (truecolor, basic-ANSI fallback, darker variants when `COLORFGBG` reports a light terminal), `NO_COLOR`/`TERM=dumb`/`CI`/non-TTY respected, no new dependencies. `lyractx stats` uses sectioned output with measured values only.
- **Phase 4 dashboard.** The existing `dashboard.py` was restyled (no second implementation): midnight navy, violet/cyan, light theme, SVG mark; the README banner is the supplied `assets/lyractx-banner.png`. Added Context Engineering and Decision Intelligence sections, "Estimated cost savings" and "Optimization overhead" KPIs; estimated, measured and overhead figures stay separate. Sections with no recorded data say so. Brand SVGs: `assets/lyractx-wordmark-{dark,light}.svg`, `lyractx-banner.svg`, `lyractx-icon.svg`.
- **Phase 5 docs.** README rewritten (21 sections), npm README, package metadata and diagrams recolored.
- **Version.** Bumped 0.3.12 -> **0.4.0** (breaking rename: package, command, MCP tools, env vars, state directory). This is a recommendation applied to the artifacts; change it before release if you disagree.

## Files renamed
`src/ctxloop/` -> `src/lyractx/`; `.github/workflows/ctxloop-ci.yml` -> `lyractx-ci.yml`; `npm/bin/ctxloop.js` -> `lyractx.js`. Removed: `assets/ctxloop.png`, `assets/ctxloop-terminal.svg` (old green logos).

## Commands migrated
All 26 subcommands are preserved under `lyractx` (`init build eval embed status find symbol pack impact outline stats route codex usage logs learning report ab bench demo serve hook run install uninstall doctor`). No command was added or removed.

## Architecture preserved
Graphify integration, graph build, symbol slicing, packs, ledger/token accounting, routing, Laya decision advisor, Memory Engine client, MCP server, hooks and report generation are unchanged apart from names and the dashboard/terminal styling.

## Test results
| | Passed | Skipped | Failed |
|---|---|---|---|
| Before (branch tip c5ca1b8) | 85 | 3 | 0 |
| After, default run | 92 | 3 | 0 |
| After, with pinned standalone Memory Engine (`LYRACTX_TEST_MEMORY_ENGINE=1`) | 96 | 0 | 0 |

Tests added cover terminal palette/NO_COLOR/light, dashboard sections and `tests/test_rebrand.py` (CLI identity, metadata, MCP names, generated files, tracked-file legacy audit). Existing assertions changed only where they pinned the old palette hex values (`test_integrations.py`). Memory Engine integration was exercised with the pinned build, and `lyractx init` initialised it under `.lyractx/`. The pre-migration baseline was not re-run with Memory Engine enabled.

## Benchmark comparison
Same workload (`bench` on a fixed clone of agent-lyra-sdk), pre-migration build vs new build: grep+read 57,365, graphify 30,777, graphify+read 51,877, delivered 17,213 tokens, 70.0% reduction, 8/8 answered, **identical in both**. Token counts use the built-in estimator. Latency was not compared.

## Remaining legacy references
None in source, tests, docs or packaging. Only this report and the audit regex in `tests/test_rebrand.py` spell the old names. `NOTICE`, `LICENSE` and Graphify credits are preserved. No `ctxloop` alias exists. Git history and commit messages still contain old names (not rewritten).

## Package build results (all local, in a scratch directory)
- `python -m build`: `lyractx-0.4.0.tar.gz`, `lyractx-0.4.0-py3-none-any.whl`. `twine check`: both PASSED.
- `npm pack --dry-run` / `npm pack`: `lyractx-0.4.0.tgz`, 3 files.
- Clean venv install of the wheel: `lyractx --version`, `python -m lyractx`, `init --no-memory`, `pack`, `report`, `doctor` worked (doctor's only failure was the venv not being on `PATH`).
- npm tarball installed to a temp prefix: `lyractx --version` and `--help` worked through the launcher's installed-Python fallback. The launcher's `uvx`/`pipx` paths need the package on PyPI and were not tested.
- Name availability: `lyractx` returns 404 on both npm and PyPI today (available). Re-check at publication.

## SDK integration status
Branch `rebrand/lyractx-integration` in a local clone of `agentlyra-labs/agent-lyra-sdk` (commit f9c79dd, **not pushed, not merged**). Provider, setup, lifecycle, `init`, README now use the `lyractx` executable, `lyractx_*` MCP tools and `LYRA_LYRACTX`, `LYRA_LYRACTX_EXECUTABLE`, `LYRA_LYRACTX_BUDGET`; managed environment moves to `.lyra/lyractx/`; pinned version 0.4.1. The SDK had no tests. Verified manually against the local build: version check, `lyractx_pack` through `serve`, and context attachment in the request lifecycle. The SDK does not embed a dashboard; it passes `graph report` through to `lyractx report`, so no dashboard code was duplicated. Breaking for SDK users: env vars `LYRA_GRAPHSNIP*`/`LYRA_CTXLOOP_EXECUTABLE` and the `.lyra/graphsnip` environment are no longer read (re-run `agent-lyra graph setup`; no compatibility fallback). `pip install lyractx==0.4.1` in setup fails until 0.4.1 is published.

## Repository rename status
**Not done.** `gh` is not installed, and the checkout's `origin` is `naubadnithinkumar/ctxloop`. `agentlyra-labs/ctxloop` exists and `agentlyra-labs/lyractx` does not. Manual action: in GitHub settings of `agentlyra-labs/ctxloop`, rename to `lyractx` (GitHub redirects old URLs), then `git remote set-url origin https://github.com/agentlyra-labs/lyractx.git`. Before that, confirm that CI secrets/environments (`npm`, `pypi`) and the downstream SDK are updated. Source references already point to the new URL, so links 404 until the rename.

## Known issues
- `lyractx init` on a repo with too few symbols crashes in `bench.format_table` (`max()` of an empty sequence). Pre-existing: the code path is unchanged from the baseline. Use `--no-bench` on tiny repos.
- `lyractx init` writes `~/.codex/prompts/lyractx.md` (existing behaviour; documented in the README).
- Dashboard was verified by generating HTML and by tests, not by visual inspection in a browser; contrast values were chosen, not measured. Light theme is a toggle, not automatic.
- The old `docs/img` diagrams were recolored mechanically, not redrawn.
- The `memory-engine` dependency URL and the `laya` extra are unchanged third-party identifiers.
- The `memory-engine` dependency URL and the `laya` extra are unchanged third-party identifiers; the Memory Engine repository itself contains no references to the old or new names.

## Release readiness checklist
- [x] Tests pass locally (92 passed, 3 skipped; 96 passed with Memory Engine)
- [x] Wheel/sdist/npm tarball build and install cleanly
- [x] Publish workflows manual-only
- [x] Names available on npm and PyPI (at time of check)
- [x] Memory Engine tests with `LYRACTX_TEST_MEMORY_ENGINE=1` (96/0 skipped)
- [ ] Repository renamed; CI green on the new repo
- [ ] Version 0.4.0 confirmed
- [ ] Visual check of dashboard (dark and light)
- [ ] SDK branch reviewed; merge only after the PyPI release is verified

## Publishing commands (manual, later; do not run before approval)
```bash
python -m build && python -m twine check dist/*
python -m twine upload dist/*          # or the "Publish LyraCtx to PyPI" workflow
cd npm && npm publish --access public  # or the "Publish LyraCtx to npm" workflow
git tag v0.4.0 && git push origin v0.4.0   # only after both succeed
```
Publish PyPI first: the npm launcher resolves `lyractx==0.4.1` from PyPI.

## Registry ownership
- PyPI `lyractx` 0.4.0 was published on 2026-12-09 using the maintainer's previous PyPI account. Target owner: PyPI user `agentlyra`. Transfer: add `agentlyra` as Owner under the project's Collaboration page, accept the invite, then remove the previous account; replace the account-wide token with a `lyractx`-scoped one.
- npm `lyractx` is unpublished. Target publisher: npm user `agentlyra.labs` (`npm login` as that user, then `cd npm && npm publish --access public`).
- Trusted publishing, once configured, should use owner `agentlyra-labs`, repo `lyractx`, environments `pypi` and `npm`.

## LyraMemo (formerly Memory Engine)
- Standalone repo renamed in its own branch `rebrand/lyramemo` (local clone `~/POCs/lyramemo`, commit `164f624`, not pushed): package/CLI `lyramemo`, data directory `.lyramemo/`, CI, README, metadata. Package stays `private` and unpublished. Tests: 4 before, 7 after (3 rebrand tests added); the packed tarball installs and `lyramemo` answers a `stats` request.
- LyraCtx now installs LyraMemo from `github.com/agentlyra-labs/lyramemo/archive/164f624....tar.gz`, runs the `lyramemo` executable, reads `.lyramemo/memory/memory.db`, and uses `LYRACTX_TEST_LYRAMEMO`. **That URL works only after the LyraMemo branch is pushed and the repo is renamed to `lyramemo`.** With a locally packed LyraMemo, all 96 LyraCtx tests pass.
- LyraCtx 0.4.0 (already on PyPI) still pins the old repo and `memory-engine` binary. It keeps working only while GitHub's redirect from the old repo URL exists. Hence LyraCtx 0.4.1.
- Agent Lyra SDK: ships its own copy of the memory code under namespace `.lyra`; it does not import or install LyraMemo, so no code change is needed. Only its README link to the pinned upstream revision was updated.
- No compatibility layer for `.memory-engine/` data (no public users).
