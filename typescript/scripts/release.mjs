import { readFileSync, writeFileSync } from "node:fs";
import { baseVersion, buildVersion } from "./version.mjs";

const command = process.argv[2];
if (process.argv.length !== 3) {
  throw new Error("Usage: release.mjs version|build-version|major|minor");
}
if (command === "version" || command === "build-version") {
  console.log(buildVersion(command === "build-version"));
} else if (command === "major" || command === "minor") {
  const [major, minor] = baseVersion().split(".").map(Number);
  const packagePath = new URL("../package.json", import.meta.url);
  const packageJson = JSON.parse(readFileSync(packagePath, "utf8"));
  packageJson.version =
    command === "major" ? `${major + 1}.0` : `${major}.${minor + 1}`;
  writeFileSync(packagePath, `${JSON.stringify(packageJson, null, 2)}\n`);
  console.log(packageJson.version);
} else {
  throw new Error("Usage: release.mjs version|build-version|major|minor");
}
