// AI Generated Start
// AI Generated Start
const fs = require("fs");
const path = require("path");
const childProcess = require("child_process");

function parse(versionText) {
  return String(versionText || "").replace(/^v/, "").split(".").map(Number);
}

function isOk(versionText) {
  const version = parse(versionText);
  const major = version[0];
  const minor = version[1];
  return (major === 18 && minor >= 18) || major === 20 || major >= 22;
}

function bundledNodeCandidates() {
  const root = "/home/algo-gpu/.cursor-server/bin/linux-x64";
  try {
    return fs
      .readdirSync(root)
      .map((name) => path.join(root, name, "node"))
      .filter((candidate) => fs.existsSync(candidate));
  } catch (error) {
    return [];
  }
}

function findModernNode() {
  if (isOk(process.versions.node)) return process.execPath;
  for (const candidate of bundledNodeCandidates()) {
    try {
      const version = childProcess.execFileSync(candidate, ["--version"], { encoding: "utf8" }).trim();
      if (isOk(version)) return candidate;
    } catch (error) {
      // ignore broken candidates
    }
  }
  return "";
}

const modernNode = findModernNode();

if (!modernNode) {
  console.error(
    `X-Agent frontend requires Node >=18.18, 20.x, or >=22.12. Current Node is ${process.versions.node}.`,
  );
  console.error("Please run the build with a modern Node runtime, or install Node 20 with nvm.");
  process.exit(1);
}

if (modernNode !== process.execPath) {
  console.log(`Using bundled Node: ${modernNode}`);
}

module.exports = { findModernNode };
// AI Generated End
