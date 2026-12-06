# Rust scaffold

Copy this folder into its own Git repository for one Rust service and library.
Replace the package name, library name, command name, description, and Fly app identity before distribution.
Keep `Cargo.lock` under version control.

## Setup and tool choices

Install rustup, Git, Make, Bash, and tagref on the host.
Docker Compose supports local PostgreSQL.
Fly CLI is needed only for deployment.
The checked-in `rust-toolchain.toml` selects Rust 1.98.1 with rustfmt, Clippy, and LLVM tools.
If the pinned toolchain is absent, rustup downloads it.

Run these commands in the copied folder:

```sh
make doctor
make init
make check test
make build
bin/rustlang --version
make dev
```

If `.env` is absent, `make init` copies `.env.example`.
It fetches the locked dependencies and installs pinned helper tools into `.tools/bin`.
It does not install the application into your user directory.
Normal checks, tests, builds, development, and migrations never invoke installers or update manifests.
Cargo can fetch missing cached crates, but `--locked` rejects lockfile changes.
After setup, checks do not query an advisory service.

These choices keep setup explicit:

| Tool | Pin | Reason |
|---|---|---|
| Rust, rustfmt, Clippy, LLVM tools | 1.98.1 | One toolchain controls compilation, formatting, linting, and instrumentation. |
| Cargo | Toolchain version | Native package manager with a committed lockfile. Normal compilation uses `--locked`. |
| Axum | 0.8.9 | Small HTTP router with Tower support for tests without a listener. |
| Tokio | 1.54.1 | Async runtime, network listener, and graceful Ctrl-C shutdown. |
| Clap | 4.6.7 | Typed command parsing and generated help. The explicit version flag prints only the embedded version. |
| Serde | 1.0.229 | Typed JSON health responses. |
| proptest | 1.12.0 | Generated property cases with shrinking. It remains a development dependency. |
| Tower / http-body-util | 0.5.3 / 0.1.5 | Tests call the real router and read response bodies without a running server. |
| cargo-llvm-cov | 0.9.1 | Source coverage for the default suites with HTML, LCOV, and terminal reports. |
| cargo-audit | 0.22.2 | RustSec advisory scan of Cargo.lock. Binary scanning is disabled because this target audits dependencies only. |
| sqlx-cli | 0.9.0 | Native Rust migration CLI with reversible SQL files. Only Postgres and rustls features are installed. |
| PostgreSQL container | 17.6 | Pinned local database with a named volume. |

Helper installations use `cargo install --locked` to respect each helper's published lockfile.
The service does not depend on SQLx or open a database until you add database operations.
`make dev` uses `cargo run --locked -- serve`.
Restart it after source edits.
No additional file watcher is required.

## Checks, tests, and coverage

`make check` resolves locked metadata, checks rustfmt output, runs Clippy on all targets with `-D warnings`, and checks tag references.
`make format` applies rustfmt.
`make upgrade-deps` deliberately updates allowed transitive dependencies.
For direct upgrades, edit the exact pins in Cargo.toml before that command.
Review the manifest and lockfile together.

The test categories use Cargo integration-test executables, which are separate Rust test files:

| Target | Scope |
|---|---|
| `test` | Unit and property suites. |
| `test-unit` | Library, binary, tests/unit.rs, and documentation tests. |
| `test-property` | tests/property.rs with proptest. |
| `test-integration` | tests/integration.rs for external services. |
| `test-llm` | tests/llm.rs for real model calls. |
| `test-all` | All Cargo suites, including optional external tests. |
| `test-coverage` | Default suites with terminal summary, coverage/html/index.html, and coverage/lcov.info. |

The optional suites start empty.
Cargo accepts zero tests, but a test-runner failure still fails Make.
The sample property compares addition with wider integer arithmetic and checks overflow.
proptest shrinks failures and saves replay cases under `tests/proptest-regressions/`.
Keep a minimized failure as a named regression test.
For investigation, set `PROPTEST_RNG_SEED` to a reported seed and keep the tool version unchanged.
Normal runs do not force a fixed seed.
Clean targets preserve saved replay cases.
Decide whether to track those cases in the copied project.

Coverage includes the library and CLI source without an arbitrary percentage threshold.
It does not run the optional external suites or prove real database behavior.
`make audit-deps` fetches RustSec advisory data and can fail on security findings.
`make ci` combines check, default tests, and the networked audit.

## Service, migrations, and local data

`GET /health` returns `{"status":"ok"}` [ref:health-route].
The default listener is `127.0.0.1:8080`.
Export `HOST` or `PORT` to change it.
The server does not load `.env`.
The container and Fly configuration set `HOST=0.0.0.0` and `PORT=8080`.

`make infra-up` starts PostgreSQL.
Compose reads `POSTGRES_USER`, `POSTGRES_PASSWORD`, and `POSTGRES_DB` from `.env`.
The password in `.env.example` is for local development only.
The port binds to loopback and data lives in the named `postgres_data` volume.

`make migrate` applies reversible SQL migrations from `migrations/`.
`make migrate-status` lists applied and pending migrations.
`make migrate-rollback` reverses the latest migration.
An exported `DATABASE_URL` takes precedence.
Otherwise, these targets read a plain `DATABASE_URL=value` line from `.env` as data, never as shell code.
Do not use quotes or variable expansion in that line.
Create a new pair of migration files with:

```sh
make migrate-create NAME='add widgets'
```

The example migration creates a widgets table.
Its rollback drops that table.
If the data loss is intended, use rollback.
`make infra-down` preserves the named volume.
`make infra-down-clean` warns about permanent data loss and removes volumes only for exact `yes`.
EOF, refusal, and all other answers preserve data.

## Build, install, and caches

`make build` waits for checks and default tests.
It creates `bin/rustlang` and `target/release/librustlang_scaffold.rlib`.
The rlib is a local compiler artifact, not a portable library distribution.
A source package is the Rust distribution format.

`make install` depends on that build and copies the executable to `~/.local/bin/rustlang` with mode 755.
It never uses sudo.
Add the destination to your shell PATH.
`make uninstall` removes only that executable and never builds.
Use the same destination override for both operations:

```sh
make install PREFIX="$HOME/tools"
make uninstall PREFIX="$HOME/tools"
make install BINDIR="$HOME/tools/bin"
make uninstall BINDIR="$HOME/tools/bin"
```

`BINDIR` takes precedence over `PREFIX`.
When you rename the CLI, rename the build path and both targets together.
This scaffold ships no agent skill.
If you add one, embed its files in the binary so it works without a checkout.
List `skill setup`, `skill remove`, and `skill show` in `--help`.
Setup copies the files into the Claude and Pi skill directories. Remove deletes only managed copies. Show prints the bundled `SKILL.md`.

Make forces `CARGO_TARGET_DIR` to the project `target/` directory.
`make clean-cache` removes only that compilation cache and refuses a symlinked deletion path.
It preserves the shared Cargo registry, source files, `.env`, replay cases, and `.tools`.
`make clean` removes `target/`, `bin/`, `dist/`, and `coverage/`.

## Versions, release, publication, and Fly

`VERSION` contains only major.minor.
`make version` appends exactly `git rev-list --count HEAD`, including merged history.
`make major` increments major and resets minor.
`make minor` increments minor.
Neither command commits, tags, pushes, or changes branches.
There is no patch bump.

`make build` requires complete Git history and embeds the computed version through `BUILD_VERSION`.
`bin/rustlang --version` prints that value without opening a listener, starting Tokio, or contacting a database.
It works outside a checkout.
Direct Cargo builds use major.minor.0-unknown unless the caller supplies `BUILD_VERSION`.
An archive, unborn repository, or shallow clone cannot supply a release patch.
Fetch full history before a Make build.

Cargo.toml and Cargo.lock retain the development placeholder `0.1.0`.
Normal builds never rewrite them.
`make release` requires clean, committed source at a standalone Git root before and after the build.
It creates only a local annotated `vVERSION` tag.
It refuses this folder while it is nested in the scaffolds repository.

`make deploy-crates` is a separate, explicit crates.io publication command.
Set a unique package name and an exported `CARGO_REGISTRY_TOKEN` first.
It requires clean standalone source and the exact current annotated release tag.
After the gated build, it stages source under `dist/release/`.
Only the staged manifest, lockfile, and build script receive the release version.
Cargo publishes that staged tree with `--locked`.
The original manifest and lock remain unchanged.
Renaming the crate also requires updating the library name and Rust imports.

`make deploy` rejects the placeholder Fly app name before it builds.
After the build succeeds, it passes the embedded version to the Docker build.
The Docker image runs as an unprivileged user and exposes port 8080.
Checks, tests, ci, release, and installation never publish or deploy.
