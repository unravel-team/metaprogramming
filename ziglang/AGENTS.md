# Zig scaffold conventions

This folder is a standalone, dependency-free CLI starting point.
Read README.md before changing the workflow.
Read [Zig CLI principles](docs/cli-principles.md) for the target behavior of a finished tool.

- Use Zig 0.17.0 and its standard library. Do not install tools from normal targets.
- Keep setup in `init`. The dependency-free default needs no environment file or configuration.
- Run `make format`, `make check`, and `make test` after edits.
- Keep `build` dependent on both `check` and `test`. Artifact creation belongs in its recipe, after those gates.
- Keep each action target's `.PHONY` declaration directly above its rule.
- Store only major.minor in VERSION. The release patch is the full Git HEAD commit count.
- Keep unknown direct-build versions explicit. Never substitute a shallow or partial count.
- Preserve the dependency-free copy: do not refer to parent files or scripts.
- When the project needs domain code, add it with tests. Do not add unused sample libraries, servers, database tooling, or pretend-success targets.
- Keep argument parsing separate from process I/O. Test argument rules with Zig tests and output/exit behavior through the executable.
- If a CLI ships a skill, follow README.md's bundled-skill rules. Do not add skill commands without a bundled skill.
- Never publish, push, or deploy from checks, tests, builds, installation, or local release.
