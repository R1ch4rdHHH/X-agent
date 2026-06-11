// AI Generated Start
const path = require("path");
const childProcess = require("child_process");
const { findModernNode } = require("./check-node.cjs");

const root = path.resolve(__dirname, "..");
const node = findModernNode();

function run(script, args) {
  const scriptPath = path.join(root, script);
  childProcess.execFileSync(node, [scriptPath].concat(args || []), {
    cwd: root,
    stdio: "inherit",
    env: process.env,
  });
}

run("node_modules/typescript/bin/tsc", ["-b"]);
run("node_modules/vite/bin/vite.js", ["build"]);
// AI Generated End
