import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";

export function baseVersion() {
  const { version } = JSON.parse(
    readFileSync(new URL("../package.json", import.meta.url), "utf8"),
  );
  if (!/^(0|[1-9]\d*)\.(0|[1-9]\d*)$/.test(version)) {
    throw new Error("package.json version must contain major.minor only.");
  }
  return version;
}

export function buildVersion(required = false) {
  const base = baseVersion();
  try {
    const git = (...args) =>
      execFileSync("git", args, {
        cwd: new URL("..", import.meta.url),
        encoding: "utf8",
        stdio: ["ignore", "pipe", "ignore"],
      }).trim();
    if (git("rev-parse", "--is-shallow-repository") !== "false") {
      throw new Error("Incomplete Git history");
    }
    const count = git("rev-list", "--count", "HEAD");
    if (!/^[1-9]\d*$/.test(count)) throw new Error("No committed HEAD");
    return `${base}.${count}`;
  } catch {
    const message =
      "Version patch unknown: full Git history and a committed HEAD are required.";
    if (required) throw new Error(message);
    console.error(message);
    return `${base}.0-unknown`;
  }
}
