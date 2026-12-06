# Language scaffold differences

All six folders are standalone copies. They share `help`, `doctor`, `init`,
`check`, `format`, `test`, `build`, `ci`, cleaning, and release/version targets.
`init` is the sole normal setup target. `build` waits for `check` and default `test`.
The five service templates also supply coverage, infrastructure, migrations,
Fly deployment, and dependency audits. Zig starts with a dependency-free CLI.
This document records these differences rather than hiding them behind a root wrapper.
The repository has no root Makefile. Root verification uses the Python tests and
`scripts/check-org-tangle.sh`.

## Zig CLI: the first layer

Zig needs Zig 0.17.0, Git, Make, and Bash. `make init` compiles without installing
anything. `build.zig.zon` has no dependencies. ZLS is optional and never installed
by the scaffold. No environment file or configuration is needed.

`make check` uses `zig fmt --check` and `zig build check`. The compiler check builds
the CLI and unit tests without installing an artifact. Zig treats its static
diagnostics as errors, so these checks need no warnings-as-errors flag or extra linter.
`make test` runs `zig build test` through `test-unit`, including real CLI output
and exit-status checks. `test-all` runs the same complete suite. `ci` runs check
and test without a networked audit.

Zig omits targets for capabilities it does not yet have: `check-deps`, `audit-deps`,
`upgrade-deps`, `check-tagref`, property/integration/LLM suites, coverage,
infrastructure, migrations, deployment, and registry publication.
There are no placeholder targets that claim to perform these operations.
The remaining sections describe service templates unless they explicitly include Zig.

`make build` uses `ReleaseSafe` and writes `bin/ziglang` after check and test pass.
`install` and `uninstall` follow the Go/Rust `PREFIX` and `BINDIR` convention.
`VERSION` holds major.minor. Make embeds the full Git HEAD commit count with
`-Dversion`. Direct `zig build` uses major.minor.0-unknown unless the caller supplies
that option. Normal builds never change development metadata in `build.zig.zon`.
`release` creates only a local annotated tag from clean standalone source.
When forking, regenerate the package fingerprint as documented in the Zig README.

Make forces `ZIG_LOCAL_CACHE_DIR` to `.zig-cache/`. `clean-cache` removes only this
project cache, refuses symlinks, and preserves Zig's global cache.
`clean` removes `bin/` and `zig-out/` separately. The CLI ships no skill.
Its copied README contains the bundled-skill convention for future CLI projects.

## Setup and dependency consistency

| Language | Host prerequisites | `init` behavior | `check-deps` boundary |
|---|---|---|---|
| Python | Python 3.12+, uv, tagref | Copies missing `.env`; `uv sync --locked`. | `uv lock --check` validates `uv.lock`. |
| TypeScript | Node.js 22+, Corepack, tagref | Copies missing `.env`; `corepack pnpm install --frozen-lockfile`. | Frozen lockfile-only validation; neither installs nor changes lock. |
| Go | Go 1.26+, tagref | Copies missing `.env`; downloads/verifies modules and installs pinned tools into `.tools/bin`. | `go mod verify` plus `go mod tidy -diff`; reports drift without rewriting metadata. |
| Clojure | JDK 21+, Clojure CLI, tagref | Copies missing `.env`; prefetches pinned aliases. | `clojure -Srepro` resolves base plus `:test`, `:run`, and `:migratus` classpaths. No native Clojure lockfile means this is not an offline/frozen guarantee. |

Docker Compose is needed for local PostgreSQL. Fly CLI is required only for Fly
operations. Normal checks, tests, builds, development, and migrations do not
invoke `init` or explicit installers. Native resolvers may still fetch missing
cached dependencies; Clojure has no frozen/offline guarantee. `upgrade-deps` is
explicit maintenance and may change package metadata/locks.

Rust pins Rust 1.98.1 through rust-toolchain.toml, including rustfmt, Clippy, and LLVM tools.
Its `init` fetches locked crates and installs pinned cargo-llvm-cov, cargo-audit, and SQLx CLI into `.tools/bin`.
`cargo metadata --locked` rejects dependency changes without rewriting Cargo.lock.
If the pinned toolchain is absent, rustup downloads it.

## Checks, tests, and coverage

In the service templates, `test` runs unit plus property suites. Integration and LLM categories are
separate targets; `test-all` includes all categories. Empty optional selectors are
accepted only according to each runner's stated policy. No scaffold enforces an
arbitrary coverage percentage.

| Language | Default/property runner | `check` specifics | Coverage output and limitation |
|---|---|---|---|
| Python | pytest with Hypothesis | UV lock, Ruff format/lint, Ty, BasedPyright, Bandit, tagref. | Terminal missing-lines report, `coverage.xml`, and HTML. Measures `src`; integration/LLM paths remain uncovered. |
| TypeScript | Vitest with Hegel (pilot) | Frozen pnpm validation, Biome, TypeScript, Knip, jscpd, tagref. | V8 terminal, LCOV, HTML under `coverage/`; includes unimported library/route source. Node Vitest does not render async Next server components, so dedicated integration coverage is needed there. |
| Go | `go test` with Hegel (pilot) | Module check, non-mutating gofmt, `go vet`, pinned `golangci-lint`, tagref. | Atomic profile, function summary, and HTML in `coverage/`; includes all packages and excludes only integration/LLM test prefixes. Unexecuted packages can be zero. |
| Clojure | Cognitect runner with test.check | Base plus test/run/Migratus classpath resolution, pinned zprint, pinned clj-kondo, tagref. | Clofidence HTML in `coverage/` for unit/property tests; includes tested `app/` production source, skips test namespaces, and rethrows runner failures after reporting. External paths remain uncovered. |

Rust uses Cargo tests with proptest for generated cases and shrinking.
Its checks run rustfmt, Clippy on all targets with `-D warnings`, locked metadata resolution, and tagref.
Coverage uses cargo-llvm-cov for library and CLI source with terminal, HTML, and LCOV reports.
Optional external suites start empty and Cargo accepts zero tests without hiding runner failures.

Property-test failures shrink generated cases: Hypothesis, Hegel, test.check,
and proptest provide shrinking. The Hegel pilot pins TypeScript 0.4.7 and Go v0.9.9; both use
native engines and retain their existing test runners. TypeScript installs its
platform package and explicitly permits Koffi's install script. Go copies its
module-bundled engine to `.tools/libhegel` during `init`/`upgrade-deps`, bypassing
implicit home-cache extraction. Neither needs the obsolete Python Hegel server.
See each scaffold README for platforms, setup, and seeded replay. Python and
Clojure retain their existing libraries.

## Audit and dependency network policy

`check` is intended to run after setup without an advisory-service request.
`audit-deps` is deliberately separate and can need network/credentials; `ci`
combines check, default tests, and audit.

| Language | Audit target | Requirements |
|---|---|---|
| Python | `pip-audit` | Network access; advisories can fail target. |
| TypeScript | `pnpm audit --audit-level=low` | Network access; low-or-higher findings fail target. |
| Go | project-local `govulncheck` | `make init` and vulnerability database network access. |
| Clojure | `clj-watson` with CVSS threshold zero, scanning base plus `:migratus` | Network plus `CLJ_WATSON_NVD_API_KEY`; optional OSS Index is disabled unless project configures it. |

Rust uses the pinned project-local cargo-audit to scan Cargo.lock against RustSec advisories.
It requires network access and remains separate from `check`.

## Services, migrations, and local data

Each service template has PostgreSQL Compose configuration, named volume, `.env.example`,
`GET /health`, Dockerfile, and `fly.toml`. Containers bind `0.0.0.0:8080` for
Fly. `deploy` rejects placeholder Fly app identity before the remote operation
and requires a successful build; it is never part of normal verification or release.

| Language | Development command | Migration tool | Environment behavior |
|---|---|---|---|
| Python | FastAPI/Uvicorn reload on port 8000 | Alembic | Migration targets load `.env` through UV; exported `DATABASE_URL` wins, otherwise Alembic uses its local default. |
| TypeScript | Next development server on port 3000 | dbmate | `DATABASE_URL` uses `.env` defaults or exported override. |
| Go | project-local Air on port 8080; reload builds only `tmp/main` | Goose | Exported `DATABASE_URL` wins; otherwise target reads a simple value from `.env` without executing it. |
| Clojure | JVM HTTP server on port 8080 | Migratus | Exported `DATABASE_URL` wins; otherwise reads a plain unquoted value from `.env` as data, never shell code. |

Rust runs Axum with `cargo run --locked -- serve` on port 8080 without a file watcher.
SQLx CLI manages reversible SQL migration pairs.
An exported `DATABASE_URL` wins over a plain value read from `.env` as data, never as shell code.
The service itself reads exported `HOST` and `PORT`, not `.env`.

`migrate-create` creates migration files; Python's Alembic autogeneration also
inspects the configured database. `migrate` contacts that database.
`migrate-status` reports migration state; `migrate-rollback` reverses the latest
applied migration. All three operations use the same configured database. `infra-down-clean` prints data-loss warning and removes volumes only for
exact `yes`; EOF, refusal, or any other response keeps local data.

## Artifact and cache behavior

| Language | Build result | `clean-cache` behavior |
|---|---|---|
| Python | Wheel and source distribution. | Uses and removes project `.cache/uv` plus pytest/Ruff caches; preserves shared UV cache. |
| TypeScript | Next application plus staged `dist/` library JS/declarations, generated library-only manifest, and dedicated README; root app manifest stays private. | Uses local `.cache/pnpm/store`; removes that store, `.next/cache`, tool cache and coverage temporary files; leaves installed dependencies. |
| Go | Runnable `bin/golang` Fly binary. | Uses `GOCACHE=.cache/go-build`; clears only that project build/test cache, preserving shared and module caches. |
| Clojure | Library JAR in `target/`, never installed into local Maven. | Removes project CLI/linter cache and preserves global Maven cache. |

Rust builds `bin/rustlang` and a local release rlib.
Its `clean-cache` removes only the forced project `target/` compilation directory.
The shared Cargo registry, pinned helpers, and proptest replay cases remain untouched.

`clean` removes generated build and coverage artifacts separately from cache cleanup.
All `clean-cache` targets reject symlinked paths/ancestors before deleting caches.

## User CLI installation and agent skills

Go, Rust, and Zig supply `make install` and `make uninstall` for `bin/golang`, `bin/rustlang`, and `bin/ziglang`.
Installation depends on `build`, including its check and test gates.
It copies the executable to `~/.local/bin` without `sudo`.
`PREFIX` changes the prefix and `BINDIR` overrides the executable directory.
Uninstall removes only that executable and does not build.

Python has no `[project.scripts]` entry point. Its README documents optional targets
for CLI projects instead of adding unusable targets to the web template.
After adding an entry point, install the versioned wheel from `dist/`, not the source tree.
The [Python README](python/README.md) gives the `install: build` recipe using
`UV_TOOL_BIN_DIR="$(BINDIR)" uv tool install --force "dist/your_package_name-$$version-py3-none-any.whl"`.
Uninstall with `uv tool uninstall <package-name>` using the same environment.
TypeScript and Clojure retain their existing app/library workflows.

If a CLI ships an agent skill, it bundles the skill without requiring a checkout.
The convention is `<tool> skill setup [--project [DIR]] [--force]`,
`skill remove [--project [DIR]]`, and `skill show`.
User destinations are `~/.claude/skills/<tool>/` and `~/.pi/agent/skills/<tool>/`.
Project destinations are `DIR/.claude/skills/<tool>/` and `DIR/.pi/skills/<tool>/`.
The ownership marker is a separate `.<tool>-skill-setup` file, not a prefix in `SKILL.md`.
See `README.org` for root validation, overwrite rules, and temporary-directory tests.
These commands do not touch the store or network.

## Versions, release, and publication

Across languages, `version` appends `git rev-list --count HEAD` to the tracked
major.minor base. The count includes merged history. The build embeds the result.
`major` resets minor to zero, and `minor` increments minor. Neither changes Git
history. There is no patch bump. Build, install, release, and publication require
complete Git history. Direct builds without it report major.minor.0-unknown.
`release` validates and
builds clean, committed standalone Git root then creates local annotated `vVERSION`
tag. It does not commit, push, change branches, or release from nested scaffold
folder.

| Language | Metadata and special guard | Explicit publish target |
|---|---|---|
| Python | `VERSION` holds major.minor. The manifests keep a development placeholder. A temporary build tree receives the full version. | `deploy-pypi`: needs PEP 503-unique package name, `UV_PUBLISH_TOKEN`, and current exact-HEAD annotated tag; rebuilds current wheel/source distribution. |
| TypeScript | Private root `package.json` holds major.minor. Staging computes the full version in `dist/package.json` and `dist/version.js`. | `deploy-npm`: needs unique package name, `NPM_TOKEN`, and current exact-HEAD annotated tag; temporary restrictive npm config supplies registry credential and publishes staged `dist/` only. |
| Go | `VERSION`; v2+ version requires matching `/vN` module path. | `deploy-go`: needs non-placeholder public module, `origin`, credentials, and current tag; pushes tag for module discovery rather than uploading registry artifact. |
| Clojure | `resources/VERSION` holds major.minor. The JAR and POM embed the full version and library identity. | `deploy-clojars`: needs unique `build.clj` library, Clojars credentials, current tag, JAR, and POM. |

Rust stores major.minor in `VERSION` and embeds the commit-count version through its build script.
Direct Cargo builds report major.minor.0-unknown unless the caller supplies `BUILD_VERSION`.
Cargo.toml and Cargo.lock retain development metadata during normal builds.
`deploy-crates` requires a unique package name, `CARGO_REGISTRY_TOKEN`, and the exact current annotated release tag.
It stages the release manifest, lock, and embedded version under `dist/release/` before `cargo publish --locked`.

Publication targets independently repeat standalone, clean-state, identity,
credential, and exact-release-tag guards. `release`, `ci`, checks, and tests never
publish.

## Clojure-only workflow additions

Clojure keeps two optional workflow helpers because they express JVM/REPL needs:

- `repl-enrich` uses pinned classpath enrichment, validates generated Clojure
  command, then launches enriched REPL.
- `poly` is available for teams adopting Polylith, but guard rejects base scaffold
  until `workspace.edn` and components exist.

`clojure.org` is source for generated Clojure workflow/config/source blocks.
`upgrade-deps` synchronizes its updated `deps.edn` into that source before tangling,
which must remain byte-for-byte parity. Python has same literate parity requirement
for `python.org`; version metadata intentionally remains outside generated blocks
where needed so version bumps survive tangling.
