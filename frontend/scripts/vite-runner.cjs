// AI Generated Start
const path = require("path");
const childProcess = require("child_process");
const { findModernNode } = require("./check-node.cjs");

const root = path.resolve(__dirname, "..");
const node = findModernNode();
const vite = path.join(root, "node_modules/vite/bin/vite.js");

childProcess.execFileSync(node, [vite].concat(process.argv.slice(2)), {
  cwd: root,
  stdio: "inherit",
  env: process.env,
});
// AI Generated End
