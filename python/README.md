# Python Scaffold

Copied standalone Python library and FastAPI service scaffold.

## Setup

Install Python 3.12+, [UV](https://docs.astral.sh/uv/), and `tagref`. Docker
Compose supports local PostgreSQL; Fly CLI is needed only for Fly deployment.

  ```sh
  make init
  make check test
  make dev
  ```

`make init` copies `.env.example` when `.env` is absent and installs dependencies
locked in `uv.lock`. Normal workflow commands use `uv run --no-sync`: run
`make init` first rather than allowing checks/tests to change dependency state.
Migration targets also load `.env` through UV, with exported `DATABASE_URL`
taking precedence. `make doctor` reports host commands and every project tool.
`make upgrade-deps` is intentional maintenance work; review changed metadata and
lockfile together.

## Test workflow

- `make test`: unit and Hypothesis property suites only.
- `make test-unit` / `make test-property`: category-specific local tests.
- `make test-integration` / `make test-llm`: invoke respective pytest selectors.
  Empty optional selections report skipped policy; runner failures do not hide.
- `make test-all`: complete suite, including external tests.
- `make test-coverage`: unit/property coverage in terminal, `coverage.xml`, and
  `coverage/index.html`. It measures `src`; unrun integration/LLM paths remain
  uncovered. No arbitrary percentage threshold exists.

`make check` is offline after `make init`: lock consistency, Ruff format/lint,
Ty, BasedPyright, Bandit, and tag references. `make audit-deps` queries PyPI
advisories through `pip-audit`, requires network, and may fail on findings.
`make ci` declares check, default tests, and audit prerequisites; Make may schedule
them in parallel. Run `make init` first and provide network access for audit.

## Service, migrations, and local infrastructure

`make dev` serves `python_scaffold.api:app`; `GET /health` returns
`{"status":"ok"}` [ref:health-route]. `make infra-up` starts PostgreSQL with
named `postgres_data` volume. After `make init`, all Alembic migration targets
load `DATABASE_URL` from `.env`; an exported value takes precedence, otherwise
Alembic uses its local default. Create revisions with:

  ```sh
  make migrate-create MESSAGE='add widgets'
  ```

`make infra-down-clean` always prints data-loss warning and reads confirmation;
only exact `yes` removes volumes. No bypass variable exists.

## Optional CLI installation

This template has a module version command but no installed console entry point.
Its Makefile has no install or uninstall targets.
If your project ships a CLI, declare it under `[project.scripts]` and add these targets.
Replace `your-package-name` with the package name from `pyproject.toml`, not the command name.
For the wheel filename, replace `your_package_name` with that normalized name, using underscores.
The `##` comments expose both targets in `make help`.

  ```makefile
  PREFIX ?= $(HOME)/.local
  BINDIR ?= $(PREFIX)/bin

  .PHONY: install
  install: build ## Build with gates, then install the versioned wheel without sudo
  	@version=$$(python3 scripts/release.py build-version) || exit 2; \
  	UV_TOOL_BIN_DIR="$(BINDIR)" uv tool install --force "dist/your_package_name-$$version-py3-none-any.whl"

  .PHONY: uninstall
  uninstall: ; @UV_TOOL_BIN_DIR="$(BINDIR)" uv tool uninstall your-package-name ## Remove the CLI package; no sudo
  ```

`install: build` runs checks and default tests before it builds the wheel and source distribution.
UV then installs the versioned wheel in an isolated tool environment.
Do not install from `.` because that uses the development placeholder.
The default executable directory is `~/.local/bin`. Add it to your shell's `PATH`.
Use `PREFIX="$HOME/tools"` or `BINDIR="$HOME/tools/bin"` to override it.
`BINDIR` takes precedence. Use the same override for uninstall. Never use `sudo`.
Normal checks, tests, builds, releases, and deployment must not install the CLI.

If your CLI ships an agent skill, include its files as package data.
Expose `<tool> skill setup [--project [DIR]] [--force]`, `skill remove [--project [DIR]]`, and `skill show` in `--help`.
The commands must work without a checkout and must not access the store or network.
User setup writes real files to `~/.claude/skills/<tool>/` and `~/.pi/agent/skills/<tool>/`.
Project setup writes to `DIR/.claude/skills/<tool>/` and `DIR/.pi/skills/<tool>/`.
The installed Pi loader confirms `.pi/skills` as its project skill path.
`DIR` defaults to the current directory and must itself contain `.git`, `.jj`, or a project manifest.
Do not silently select an ancestor.

Keep a `.<tool>-skill-setup` marker inside each installed folder.
Its first line is `Installed by <tool> skill setup <version>`, with the tool name and version substituted.
Keep `SKILL.md` frontmatter unchanged.
Repeated setup updates managed copies. Refuse symlinks and handmade folders unless `--force`, and report exactly what exists.
Remove only managed copies. `skill show` prints the bundled `SKILL.md`.
Test both scopes, updates, refusal, force, removal, and show with temporary home and project directories.
These skill commands are optional and are not part of this web template.

## Build, release, and deploy safety

`make build` waits for check and default test gates, then writes package
artifacts. Customize `project.name`, package description, and `fly.toml` app
name before distribution. `make deploy` rejects placeholder Fly app identity;
container binds `0.0.0.0:8080` and Fly checks `/health`.

`VERSION` stores only major.minor. `make version` appends the number of commits
reachable from Git HEAD, including merged history. `make major` and `make minor`
change only `VERSION`. There is no patch bump.
The `0.1.0` in `pyproject.toml` and `uv.lock` is a development placeholder.
`make build` stages a temporary source tree, injects the full package and runtime
version, and builds the wheel and source distribution there. The tracked
manifests, lock, and Org source do not change.
`python -m python_scaffold --version` prints the embedded version without starting
the HTTP service. Direct source or raw UV builds print major.minor.0-unknown.
Build requires complete Git history, not a shallow clone or archive.
Version helpers never create commits, tags, or branches. `make release`
requires this copied scaffold to be clean standalone Git root before and after
validation/build, then creates local annotated `vVERSION` tag. It never commits,
pushes, or changes branches. `make deploy-pypi` requires unique package name,
`UV_PUBLISH_TOKEN`, and annotated `vVERSION` tag pointing exactly at clean `HEAD`;
it uses PEP 503 canonical identity for unique-name and artifact checks, removes
stale `dist`, builds, and publishes only current-version wheel and source
distribution. No publish/deploy command runs automatically.
