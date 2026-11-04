import { version } from "./version.js";

if (process.argv.length === 3 && process.argv[2] === "--version") {
  console.log(version);
} else {
  console.log("Usage: node dist/cli.js --version");
  if (process.argv.length > 2 && process.argv[2] !== "--help")
    process.exitCode = 2;
}
