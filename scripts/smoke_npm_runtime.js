// Run from a disposable project with both npm tarballs installed.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { spawnSync } = require("node:child_process");

const manifest = require.resolve("ctxloop/package.json", { paths: [process.cwd()] });
const { version } = require(manifest);
const cli = path.join(path.dirname(manifest), "bin", "ctxloop.js");
const env = Object.fromEntries(
  Object.entries(process.env).filter(([key]) => key.toUpperCase() !== "PATH")
);
env.PATH = path.dirname(process.execPath);
env.PYTHONPATH = path.resolve("does-not-exist");
env.PYTHONHOME = path.resolve("does-not-exist");
env.PYTHONUTF8 = "1";

function run(executable, args, options = {}) {
  const result = spawnSync(executable, args, { env, encoding: "utf8", ...options });
  if (result.error) throw result.error;
  assert.equal(result.status, 0, result.stderr);
  return result.stdout;
}

assert.equal(run(process.execPath, [cli, "--version"]).trim(), "ctxloop " + version);
fs.writeFileSync("sample.py", "def add_two(value):\n    return value + 2\n");
run(process.execPath, [cli, "init", "--clients", "claude", "--no-bench"]);
assert(fs.existsSync(".claude/commands/ctxloop.md"));
assert(fs.existsSync("graphify-out/graph.json"));

const { command, args } = JSON.parse(fs.readFileSync(".mcp.json", "utf8")).mcpServers.ctxloop;
assert(command.includes("ctxloop-runtime-"), "MCP should use the bundled runtime directly");
delete env.PYTHONPATH;
delete env.PYTHONHOME;
const request = JSON.stringify({ jsonrpc: "2.0", id: 1, method: "tools/list" });
const response = run(command, args, { input: request + "\n" });
assert(JSON.parse(response.trim()).result.tools.some((tool) => tool.name === "ctxloop_pack"));
