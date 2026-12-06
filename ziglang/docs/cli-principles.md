# Zig CLI principles

Use this guide to build a command-line tool (CLI) from this scaffold. In the examples, `tool` stands for your command name.

These rules describe the target behavior for a finished tool. If your project needs distribution, storage, or agent skills, add them as separate steps.

## Language and build

Start with the Zig standard library. Read the official Zig documentation before you write a replacement for existing code. If you need a C library such as SQLite, libpq, or OpenSSL, keep its source in the repository. Record the exact version and add a step that checks the source against that record. Builds must not download files or install host tools.

Keep the common Make targets. Use `init`, `doctor`, `build`, `install`, `uninstall`, `dev`, `clean`, and `clean-cache` for local work. Use `format`, `check`, `test`, and `test-all` for quality checks. Use `version`, `major`, and `minor` for versions. Use `release` and `release-notes` to prepare a release. Do not add placeholder targets that report success without doing the work.

Run `make format`, `make check`, and `make test` in that order. Keep installation explicit. Do not install the tool as part of a check, test, build, or release.

Do not call a language model from the tool. Give agents the commands and output that they need to do the work.

## Versions and platforms

Store only `major.minor` in `VERSION`. Use the full Git commit count for the patch number. Print the same version from `tool --version` and `tool version`. Both forms work without configuration, a store, or a network. Bump the minor version for a release milestone. Do not set a release date. Release only after the behavior reaches the main branch.

If you distribute binaries, build for macOS arm64 and amd64, and Linux arm64 and amd64. Build Linux binaries with musl and link all libraries into the binary. Give all four builds the same features. If you use PostgreSQL, include libpq and OpenSSL in each build. On Linux, look for trusted certificates in the usual system CA bundle locations.

## Release archives and publishing

Run the gates from `make release`. Then produce `tool_VERSION_OS_ARCH.tar.gz` for each supported target. Include the binary, `LICENSE`, and `LICENSES/` in each archive. Write SHA-256 checksums for the archives to `SHA256SUMS`. `make release` must not tag, push, or publish.

Generate release notes with `make release-notes` and git-cliff. Store the rules in `cliff.toml`. If the first release follows a port or move, start the notes after that commit instead of including the old history.

Keep publishing in a separate step that only the release owner runs. Require a clean working copy based on the main branch. Fetch before publishing. Accept an already pushed main branch, but refuse a rewritten remote history. Run `make release` and make sure that the checksums match. Refuse an existing tag or release. Show the commits and release notes, then ask the owner to type the exact tag. Only after approval, push the main branch and tag, then publish the archives and checksums. Print `tool update` as the next step.

## Install and update

If you publish releases, provide a root `install.sh` that installs the latest release or a release that the user names. Use `gh api` to fetch it from a private GitHub repository. Allow direct downloads for public repositories. Make sure that the checksum matches before you install. Install into a user-local binary directory without `sudo`. Do not edit shell configuration. If the tool includes an agent skill, print `tool skill setup` as the next step.

Provide `tool update [--check | vMAJOR.MINOR.PATCH]` for published releases. Make sure that the release checksum matches before you replace the installed binary. Refuse a downgrade unless the user gives the exact tag.

If you show update notices, look up releases at most once every 24 hours. Cache the result in the user cache directory. Do not make a command wait for a release lookup. Run the lookup in a separate process. Print notices only to stderr, never in `--json` output. Let `<TOOL>_NO_UPDATE_CHECK=1` turn off the lookup.

## Commands and output

List every command in the top-level help. Give each command `--help`. Keep help, version, and skill commands available without configuration, a store, or a network.

If a command offers `--json`, print one JSON object with a status field and a fixed field order. Send errors to stderr. Use `std.Io.File.Writer.initStreaming` for stdout and stderr so redirected output respects the caller’s file position. Use stable exit codes so scripts can tell types of failure apart.

Start with defaults that work for a new user. Detect what you can from the environment. Add configuration only for a real need. Use environment variables named `<TOOL>_*`. Never print a connection value, password file, or key.

## Stores

If the tool needs a store, use SQLite for local data. Use PostgreSQL for shared data and offer the same features on both stores. Use an environment variable to select the shared store. The shared PostgreSQL server must be reached over a private network such as a tailnet, never an SSH tunnel. Leave role, database, credential, and network changes to the store owner.

Upgrade the store on first use after a schema change. The schema describes how the store organizes data. Use one shared upgrade routine with one step for each schema version. If an upgrade replaces a store, delete the old store only after the upgraded store opens. If another command uses the store, wait up to a deadline before reporting a failure.

## Agent skills

An agent skill is a guide that teaches an agent how to use the tool. Embed the full guide and its files in the binary. Make `tool skill show` print the bundled guide. List `setup`, `status`, `remove`, and `show` in help.

Install a small loader with `tool skill setup`. The loader tells the agent to run `tool skill show`. For project setup, place it in `.agents/skills/<tool>` and link to it from `.claude/skills/<tool>` with a relative link. Mark the files that the tool owns. Print each path that setup changes. Make `tool skill status` report the installed loader. Never change or remove files that the tool does not own.

Choose the default scope based on how people use the tool. For a tool that serves one repository, default to project setup. In that case, plain `tool skill setup` warns the user and asks for a yes or no answer. For a tool that serves many repositories, default to user setup.

## Documentation, licenses, and tests

Write the README for users. Explain what the tool does, how to install it, and how to try it. If the tool supports agent setup, team use, or updates, show those steps too. For longer build, release, and layout details, use `docs/install.md`, `docs/release.md`, and `docs/layout.md`. Use plain English.

Keep the project’s [MIT license](../LICENSE) with its copyright notice. Include the license texts for bundled code. Read the diff before you commit. Never commit client names or client paths.

Write `feat` and `fix` subjects as release notes for users. Use `fix` for a bug in a published release. If you correct unreleased work, fold the correction into the original change or use a type such as `refactor` or `test`.

Test what users can observe, such as stdout, stderr, and exit status. If you add release archives, test their checksums against known files. Test installation and updates offline with a local release fixture. If you add PostgreSQL, test with a disposable cluster. Never run tests against a live store, a real release server, or the user's installed binary.

## Scaffold status

The scaffold still creates a local Git tag with `make release`. It does not produce release archives. The scaffold ships no skill commands. Its [README](../README.md#agent-skills-for-copied-cli-projects) describes real files in two agent directories, not the loader and link above.
