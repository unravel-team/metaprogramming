# Zig scaffold

Copy this folder into its own Git repository for a command-line tool (CLI).
Install Zig 0.17.0, Git, Make, and Bash on the host.
There are no third-party dependencies, environment files, or setup downloads.
The scaffold uses Zig 0.17's `std.process.Init` and `std.Io` APIs.
Older Zig versions are not supported.
The scaffold uses the [MIT license](LICENSE). Keep the notice with copies of the tool.
See [Zig CLI principles](docs/cli-principles.md) for the target behavior of a finished tool.

```sh
make doctor
make init
make format
make check
make test
make build
bin/ziglang --help
bin/ziglang --version
```

`make init` compiles the project without installing anything.
Normal checks, tests, and builds never invoke setup or change package metadata.
ZLS is an optional editor tool, not a build prerequisite.
No target installs host tools.

## Checks and tests

`make check` runs `zig fmt --check` and `zig build check`.
The build check compiles both the CLI and its unit tests without installing an executable.
Zig reports unused locals, type errors, and similar static diagnostics as errors.
There is no separate warnings-as-errors flag for these diagnostics or third-party linter.
`make format` applies `zig fmt` to source, the build file, and package metadata.

`make test` runs `zig build test` through `test-unit`.
The suite covers argument selection and rejects unknown options or extra arguments.
It also runs the real executable to test stdout, stderr, help, version, and error exit status.
With no arguments, the CLI prints help.
Invalid arguments print usage to stderr and exit with status 2.
`make test-all` runs the same complete suite.
`make ci` runs checks and tests without network access.

This first layer has no server, database, deployment, registry publication, bundled skill, or external tests.
It omits the corresponding infrastructure, migration, dependency audit, and optional test targets.
It also omits property and coverage targets until the project needs them.
Do not add targets that report success without performing the named operation.

## Build, install, and caches

`make build` waits for check and test gates, even under parallel Make.
It uses `ReleaseSafe` optimization, which preserves runtime safety checks.
The outputs are `zig-out/bin/ziglang` and `bin/ziglang`.
`make dev` runs the CLI without a release build.
Use `make dev ARGS='--version'` to pass arguments.

`make install` builds with gates, then copies the executable to `~/.local/bin/ziglang` with mode 755.
It never uses sudo.
Add `~/.local/bin` to your shell PATH.
`make uninstall` removes only that executable without building.
Use the same destination override for both operations:

```sh
make install PREFIX="$HOME/tools"
make uninstall PREFIX="$HOME/tools"
make install BINDIR="$HOME/tools/bin"
make uninstall BINDIR="$HOME/tools/bin"
```

`BINDIR` takes precedence over `PREFIX`.
Installation is explicit and never runs from checks, tests, builds, or releases.
Make forces `ZIG_LOCAL_CACHE_DIR` to the project `.zig-cache/` directory.
`make clean-cache` removes only that directory and refuses a symlink at that path.
It preserves Zig's global cache.
`make clean` removes `bin/` and `zig-out/` without removing the compilation cache.

## Versions and local release

`VERSION` stores only major.minor.
`make version` appends exactly `git rev-list --count HEAD`, including merged history.
In a colocated jj repository, Git HEAD is the last committed change, not the working change.
Dirty source does not add a commit.
`make build` embeds the full version through Zig's `-Dversion` build option.
The installed binary needs no Git, checkout, store, or network to print `--version`.

Make builds and installs require complete Git history and a committed HEAD.
Archives, unborn repositories, and shallow clones cannot supply a release patch.
`make version` reports `major.minor.0-unknown` for these cases.
Direct `zig build` always uses that explicit unknown version unless the caller supplies `-Dversion`.
An archive can therefore run `zig build` and `zig-out/bin/ziglang --version` without Git.

`make major` increments major and resets minor.
`make minor` increments minor.
Both change only `VERSION` and never commit, tag, push, or change branches.
There is no patch bump.
`build.zig.zon` retains the development package version `0.1.0` during normal builds.

`make release` requires clean, committed source at a standalone Git root before and after its gated build.
It creates only a local annotated `vVERSION` tag.
It refuses this nested template folder and never pushes or publishes.

When you rename the command, update `src/main.zig`, `build.zig`, and the Make build/install/uninstall paths together.
Update the package name in `build.zig.zon` too.
When you fork the package, remove its fingerprint and use the replacement that `zig build` suggests.
The fingerprint identifies a package independently of its version.

## Agent skills for copied CLI projects

The scaffold ships no skill commands.
If your CLI ships an agent skill, embed its files in the binary so it works without a checkout.
Expose `<tool> skill setup [--project [DIR]] [--force]`, `skill remove [--project [DIR]]`, and `skill show` in help.
These commands must not access a store or network.

User setup writes real files to both `~/.claude/skills/<tool>/` and `~/.pi/agent/skills/<tool>/`.
Project setup writes to `DIR/.claude/skills/<tool>/` and `DIR/.pi/skills/<tool>/`.
`DIR` defaults to the current directory.
It must itself contain `.git`, `.jj`, or a project manifest such as `build.zig.zon`.
Do not silently select an ancestor.

Keep `SKILL.md` frontmatter unchanged.
Write a separate `.<tool>-skill-setup` marker inside each installed folder.
Its first line is `Installed by <tool> skill setup <version>`, with the actual name and version.
Repeated setup updates managed copies.
Refuse symlinks and handmade folders unless `--force`, and report what exists.
Removal deletes only managed copies.
`skill show` prints the bundled `SKILL.md`.
Test both scopes, updates, refusal, force, removal, and show with temporary home and project directories.
