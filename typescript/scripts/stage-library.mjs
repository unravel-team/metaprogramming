import { copyFileSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { buildVersion } from "./version.mjs";

const sourcePackage = JSON.parse(readFileSync(resolve("package.json"), "utf8"));
const distDirectory = resolve("dist");
const libraryPackage = {
  name: sourcePackage.name,
  version: buildVersion(),
  description: sourcePackage.description,
  license: sourcePackage.license,
  type: "module",
  main: "./index.js",
  types: "./index.d.ts",
  exports: {
    ".": {
      types: "./index.d.ts",
      default: "./index.js",
    },
  },
};

mkdirSync(distDirectory, { recursive: true });
writeFileSync(
  resolve(distDirectory, "version.js"),
  `export const version = ${JSON.stringify(libraryPackage.version)};\n`,
);
writeFileSync(
  resolve(distDirectory, "package.json"),
  `${JSON.stringify(libraryPackage, null, 2)}\n`,
);
copyFileSync(resolve("LICENSE"), resolve(distDirectory, "LICENSE"));
copyFileSync(resolve("README.library.md"), resolve(distDirectory, "README.md"));
