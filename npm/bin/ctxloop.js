#!/usr/bin/env node
const { spawnSync } = require("child_process");
const path = require("path");
const { version, optionalDependencies } = require("../package.json");

const platform = process.platform + "-" + process.arch;
const packageName = "@nithin-naubad/ctxloop-runtime-" + platform;
if (!Object.prototype.hasOwnProperty.call(optionalDependencies, packageName)) {
  console.error("CtxLoop's npm runtime is unavailable for " + platform + ".");
  process.exit(1);
}

let manifest;
try {
  manifest = require.resolve(packageName + "/package.json");
} catch (error) {
  if (error.code !== "MODULE_NOT_FOUND") throw error;
  console.error("CtxLoop's " + platform + " runtime is missing. Reinstall ctxloop with optional dependencies enabled.");
  process.exit(1);
}
const runtime = require(manifest);
if (runtime.version !== version) {
  console.error("CtxLoop's runtime version differs from the CLI. Reinstall ctxloop@" + version + ".");
  process.exit(1);
}

const executable = path.join(path.dirname(manifest), runtime.ctxloopExecutable);
const env = { ...process.env, PYTHONNOUSERSITE: "1" };
delete env.PYTHONHOME;
delete env.PYTHONPATH;
const result = spawnSync(executable, ["-I", "-m", "ctxloop", ...process.argv.slice(2)], {
  env,
  stdio: "inherit",
});
if (result.error) console.error("Could not start the bundled CtxLoop runtime: " + result.error.message);
if (result.signal) process.kill(process.pid, result.signal);
process.exit(result.status === null ? 1 : result.status);
