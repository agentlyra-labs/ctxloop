#!/usr/bin/env node
const { spawnSync } = require("child_process");
const version = require("../package.json").version;
const spec = "ctxloop==" + version;
const args = process.argv.slice(2);
for (const [cmd, a] of [
  ["uvx", ["--from", spec, "ctxloop", ...args]],
  ["pipx", ["run", "--spec", spec, "ctxloop", ...args]],
]) {
  const r = spawnSync(cmd, a, {stdio:"inherit"});
  if (r.error && r.error.code === "ENOENT") continue;
  process.exit(r.status === null ? 1 : r.status);
}
for (const cmd of ["python3", "python"]) {
  const check = spawnSync(cmd, ["-c", "import importlib.metadata as m; print(m.version('ctxloop'))"], {encoding:"utf8"});
  if (check.status !== 0 || check.stdout.trim() !== version) continue;
  const r = spawnSync(cmd, ["-m", "ctxloop", ...args], {stdio:"inherit"});
  process.exit(r.status === null ? 1 : r.status);
}
console.error("CtxLoop requires uv, pipx, or Python 3.10+ with " + spec + " installed.");
process.exit(127);
