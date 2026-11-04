import { readFileSync } from "node:fs";

// The staging step replaces this module with a constant in distributed builds.
const base = JSON.parse(
  readFileSync(new URL("../package.json", import.meta.url), "utf8"),
).version;
export const version: string = `${base}.0-unknown`;
