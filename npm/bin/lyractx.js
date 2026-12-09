#!/usr/bin/env node
const { spawnSync } = require("child_process");
const version = require("../package.json").version;
const spec = "lyractx==" + version;
const args = process.argv.slice(2);
for (const [cmd, a] of [
  ["uvx", ["--from", spec, "lyractx", ...args]],
  ["pipx", ["run", "--spec", spec, "lyractx", ...args]],
]) {
  const r = spawnSync(cmd, a, {stdio:"inherit"});
  if (r.error && r.error.code === "ENOENT") continue;
  process.exit(r.status === null ? 1 : r.status);
}
for (const cmd of ["python3", "python"]) {
  const check = spawnSync(cmd, ["-c", "import importlib.metadata as m; print(m.version('lyractx'))"], {encoding:"utf8"});
  if (check.status !== 0 || check.stdout.trim() !== version) continue;
  const r = spawnSync(cmd, ["-m", "lyractx", ...args], {stdio:"inherit"});
  process.exit(r.status === null ? 1 : r.status);
}
console.error("LyraCtx requires uv, pipx, or Python 3.10+ with " + spec + " installed.");
process.exit(127);
