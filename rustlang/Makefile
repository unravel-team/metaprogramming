SHELL := /bin/bash
.SHELLFLAGS := -Eeu -o pipefail -c
.DEFAULT_GOAL := help

TOOLS := $(CURDIR)/.tools
SQLX := $(TOOLS)/bin/sqlx
PREFIX ?= $(HOME)/.local
BINDIR ?= $(PREFIX)/bin
VERSION_SCRIPT := bash scripts/release.sh
# Keep generated compilation data local even when the caller exports another path.
export CARGO_TARGET_DIR
override CARGO_TARGET_DIR := $(CURDIR)/target

.PHONY: help
help: ## Show scaffold workflow targets
	@awk '/^[a-zA-Z0-9_-]+:.*##/ { printf "%-20s %s\n", substr($$1, 1, length($$1)-1), substr($$0, index($$0, "##") + 3) }' $(MAKEFILE_LIST)

.PHONY: doctor
doctor: ## Diagnose host prerequisites and project-local tools
	@for tool in rustup cargo rustc tagref docker fly; do command -v $$tool >/dev/null && echo "$$tool: found" || echo "$$tool: missing"; done
	@rustc --version
	@for tool in cargo-llvm-cov cargo-audit sqlx; do test ! -x "$(TOOLS)/bin/$$tool" && echo "$$tool: run make init" || echo "$$tool: installed"; done

.PHONY: init
init: ## Copy missing .env, fetch locked crates, and install pinned local helper tools
	@if [ ! -f .env ]; then cp .env.example .env; else echo ".env exists; not replacing it."; fi
	@cargo fetch --locked
	@cargo install --locked --root "$(TOOLS)" cargo-llvm-cov --version 0.9.1
	@cargo install --locked --root "$(TOOLS)" cargo-audit --version 0.22.2 --no-default-features
	@cargo install --locked --root "$(TOOLS)" sqlx-cli --version 0.9.0 --no-default-features --features postgres,rustls

.PHONY: check-deps
check-deps: ## Resolve all locked package metadata without changing the lockfile
	@cargo metadata --locked --format-version 1 > /dev/null

.PHONY: check-format
check-format: ## Require rustfmt-clean source without rewriting it
	@cargo fmt --all -- --check

.PHONY: check-lint
check-lint: ## Run Clippy on all targets and reject every warning
	@cargo clippy --locked --all-targets --all-features -- -D warnings

.PHONY: check-tagref
check-tagref: ## Validate documented source references
	@tagref

.PHONY: check
check: check-deps check-format check-lint check-tagref ## Run lock, formatting, static, and reference checks

.PHONY: format
format: ## Format all Rust source
	@cargo fmt --all

.PHONY: test-unit
test-unit: ## Run library, binary, unit, and documentation tests
	@cargo test --locked --lib --bins --test unit $(TEST_ARGS)
	@cargo test --locked --doc $(TEST_ARGS)

.PHONY: test-property
test-property: ## Run shrinking proptest properties
	@cargo test --locked --test property $(TEST_ARGS)

.PHONY: test-integration
test-integration: ## Run optional integration suite; Cargo permits zero tests
	@cargo test --locked --test integration $(TEST_ARGS)

.PHONY: test-llm
test-llm: ## Run optional LLM suite; Cargo permits zero tests
	@cargo test --locked --test llm $(TEST_ARGS)

.PHONY: test
test: test-unit test-property ## Run default unit and property tests

.PHONY: test-all
test-all: ## Run all Cargo suites including optional external tests
	@cargo test --locked $(TEST_ARGS)

.PHONY: test-coverage
test-coverage: ## Write default-suite HTML, LCOV, and terminal coverage with no percentage gate
	@"$(TOOLS)/bin/cargo-llvm-cov" llvm-cov --locked --lib --bins --test unit --test property --html --output-dir coverage
	@"$(TOOLS)/bin/cargo-llvm-cov" llvm-cov report --lcov --output-path coverage/lcov.info
	@"$(TOOLS)/bin/cargo-llvm-cov" llvm-cov report

.PHONY: build
build: check test ## Wait for gates, then build executable and Rust library in release mode
	@version=$$($(VERSION_SCRIPT) build-version) || exit 2; \
	BUILD_VERSION="$$version" cargo build --locked --release
	@mkdir -p bin
	@install -m 755 target/release/rustlang bin/rustlang

.PHONY: install
install: build ## Build with gates, then install rustlang to BINDIR without sudo
	@install -d "$(BINDIR)"
	@install -m 755 bin/rustlang "$(BINDIR)/rustlang"

.PHONY: uninstall
uninstall: ## Remove only the installed rustlang executable without building
	@rm -f -- "$(BINDIR)/rustlang"

.PHONY: audit-deps
audit-deps: ## Scan Cargo.lock with RustSec advisory data; network required
	@"$(TOOLS)/bin/cargo-audit" audit --file Cargo.lock

.PHONY: ci
ci: check test audit-deps ## Run checks, default tests, and networked dependency audit

.PHONY: dev
dev: ## Run development service on 127.0.0.1:8080; restart manually after edits
	@cargo run --locked -- serve

.PHONY: clean
clean: ## Remove generated build and coverage artifacts
	@rm -rf -- bin dist coverage target

.PHONY: clean-cache
clean-cache: ## Remove only local compilation cache; preserve shared registry and installed tools
	@for cache in target; do \
		path="$$cache"; while :; do \
			[ ! -L "$$path" ] || { echo "Refusing symlink cache path: $$path"; exit 2; }; \
			case "$$path" in */*) path="$${path%/*}" ;; *) break ;; esac; \
		done; \
	done; \
	rm -rf -- target

.PHONY: upgrade-deps
upgrade-deps: ## Deliberately refresh allowed transitive dependencies; edit exact direct pins explicitly
	@cargo update

.PHONY: infra-build
infra-build: ## Build Docker Compose services
	@docker compose build

.PHONY: infra-up
infra-up: ## Start local PostgreSQL with its named data volume
	@docker compose up -d

.PHONY: infra-down
infra-down: ## Stop local Docker Compose services
	@docker compose down

.PHONY: infra-logs
infra-logs: ## Follow local Docker Compose service logs
	@docker compose logs -f

.PHONY: infra-down-clean
infra-down-clean: ## Remove local services and volumes only after exact yes
	@echo "Warning: removing volumes permanently deletes local PostgreSQL data."
	@read -r -p "Type yes to remove volumes: " confirm || confirm=""; \
	if [ "$$confirm" = yes ]; then docker compose down --volumes; else echo "Aborted; volumes preserved."; fi

.PHONY: migrate
migrate: ## Apply SQLx migrations using DATABASE_URL or .env data
.PHONY: migrate-rollback
migrate-rollback: ## Revert the latest SQLx migration
.PHONY: migrate-status
migrate-status: ## Show applied and pending SQLx migrations

.PHONY: migrate migrate-rollback migrate-status
migrate migrate-rollback migrate-status:
	@database_url="$${DATABASE_URL:-}"; \
	if [ -z "$$database_url" ] && [ -f .env ]; then database_url=$$(awk -F= '$$1 == "DATABASE_URL" { sub(/^[^=]*=/, ""); print; exit }' .env); fi; \
	test -n "$$database_url" || { echo "DATABASE_URL is required; export it or set it in .env."; exit 2; }; \
	case "$@" in migrate) action=run ;; migrate-rollback) action=revert ;; migrate-status) action=info ;; esac; \
	"$(SQLX)" migrate "$$action" --source migrations --database-url "$$database_url"

.PHONY: migrate-create
migrate-create: ## Create reversible SQL migration files; pass NAME='add widgets'
	@test -n "$(NAME)" || { echo "NAME is required."; exit 2; }
	@"$(SQLX)" migrate add -r --source migrations "$(NAME)"

.PHONY: deploy
deploy: ## Reject placeholder Fly identity, build, then deploy with embedded version
	@app=$$(awk -F '"' '/^app = / { print $$2; exit }' fly.toml); \
	test -n "$$app" && test "$$app" != replace-with-your-fly-app-name || { echo "Set a unique app name in fly.toml before deploy."; exit 2; }
	@$(MAKE) --no-print-directory build
	@version=$$($(VERSION_SCRIPT) build-version) || exit 2; \
	fly deploy --config fly.toml --build-arg "BUILD_VERSION=$$version"

.PHONY: version
version: ## Print commit-count version or explicit unknown fallback
	@$(VERSION_SCRIPT) version

.PHONY: major
major: ## Bump major in VERSION and reset minor without committing
	@$(VERSION_SCRIPT) major

.PHONY: minor
minor: ## Bump minor in VERSION without committing
	@$(VERSION_SCRIPT) minor

.PHONY: release
release: ## Build clean standalone repository, then create a local annotated release tag
	@bash scripts/publish.sh release

.PHONY: deploy-crates
deploy-crates: ## Publish staged current release to crates.io with explicit credentials
	@bash scripts/publish.sh publish
