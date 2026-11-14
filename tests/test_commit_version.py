"""Version contracts at real Git, build-artifact, and CLI boundaries."""

import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
import zipfile

from test_scaffold_contract import LANGUAGES, ROOT, run, scaffold


def git(root, *args):
    result = run([
        "git", "-c", "core.hooksPath=/dev/null", "-c", "commit.gpgsign=false",
        "-c", "tag.gpgsign=false", *args,
    ], root)
    if result.returncode:
        raise AssertionError(result.stdout + result.stderr)
    return result.stdout.strip()


def repository(root):
    git(root, "init", "-q")
    git(root, "config", "user.name", "Fixture")
    git(root, "config", "user.email", "fixture@example.invalid")
    git(root, "add", ".")
    git(root, "commit", "-qm", "initial")


def version_command(language, action="version"):
    return {
        "golang": ["bash", "scripts/release.sh", action],
        "rustlang": ["bash", "scripts/release.sh", action],
        "ziglang": ["scripts/release.sh", action],
        "python": ["python3", "scripts/release.py", action],
        "typescript": ["node", "scripts/release.mjs", action],
        "clojure": ["clojure", "-Srepro", "-T:build", action],
    }[language]


class CommitVersions(unittest.TestCase):
    def test_count_follows_head_and_includes_merged_history(self):
        for language in LANGUAGES:
            with self.subTest(language=language), scaffold(language) as root:
                repository(root)
                initial = git(root, "rev-parse", "HEAD")
                self.assertEqual(run(version_command(language), root).stdout, "0.1.1\n")
                branch = git(root, "branch", "--show-current")
                git(root, "checkout", "-qb", "side")
                git(root, "commit", "--allow-empty", "-qm", "side")
                git(root, "checkout", "-q", branch)
                git(root, "commit", "--allow-empty", "-qm", "main")
                git(root, "merge", "--no-ff", "-qm", "merge", "side")
                # Four reachable commits, but only three along the first parent.
                result = run(version_command(language), root)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, "0.1.4\n")
                (root / "README.md").write_text("dirty source is not another commit\n")
                self.assertEqual(run(version_command(language), root).stdout, "0.1.4\n")
                git(root, "checkout", "--detach", "-q", initial)
                self.assertEqual(run(version_command(language), root).stdout, "0.1.1\n")

    def test_missing_unborn_and_shallow_history_never_supply_a_patch(self):
        for language in LANGUAGES:
            with self.subTest(language=language), scaffold(language) as root:
                for state in ("no-repository", "unborn"):
                    if state == "unborn":
                        git(root, "init", "-q")
                    result = run(version_command(language), root)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stdout, "0.1.0-unknown\n")
                    self.assertIn("full Git history", result.stderr)
                    strict = run(version_command(language, "build-version"), root)
                    self.assertNotEqual(strict.returncode, 0)
                    self.assertIn("full Git history", strict.stderr)
                    build = run(["make", "-s", "-o", "check", "-o", "test", "build"], root)
                    self.assertNotEqual(build.returncode, 0, build.stdout + build.stderr)
                    self.assertIn("full Git history", build.stdout + build.stderr)
                repository(root)
                git(root, "commit", "--allow-empty", "-qm", "second")
                with tempfile.TemporaryDirectory() as directory:
                    shallow = Path(directory) / "clone"
                    git(root, "clone", "-q", "--depth=1", root.as_uri(), str(shallow))
                    result = run(version_command(language), shallow)
                    self.assertEqual(result.stdout, "0.1.0-unknown\n")
                    strict = run(version_command(language, "build-version"), shallow)
                    self.assertNotEqual(strict.returncode, 0)
                    self.assertIn("full Git history", strict.stderr)

    @unittest.skipUnless(shutil.which("zig"), "Zig required")
    def test_zig_binary_embeds_version_and_archive_build_is_explicitly_unknown(self):
        if "ziglang" not in LANGUAGES:
            self.skipTest("Zig lane only")
        with scaffold("ziglang") as root, tempfile.TemporaryDirectory() as outside:
            before = {name: (root / name).read_bytes() for name in ("VERSION", "build.zig.zon")}
            direct = run(["zig", "build"], root)
            self.assertEqual(direct.returncode, 0, direct.stdout + direct.stderr)
            result = run([str(root / "zig-out/bin/ziglang"), "--version"], outside)
            self.assertEqual((result.returncode, result.stdout, result.stderr), (0, "0.1.0-unknown\n", ""))
            repository(root)
            result = run(["make", "-s", "build"], root)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            git(root, "commit", "--allow-empty", "-qm", "after build")
            result = run([str(root / "bin/ziglang"), "--version"], outside)
            self.assertEqual((result.returncode, result.stdout, result.stderr), (0, "0.1.1\n", ""))
            for name, data in before.items():
                self.assertEqual((root / name).read_bytes(), data, name)

    @unittest.skipUnless(shutil.which("cargo"), "Cargo required")
    def test_rust_binary_embeds_version_without_changing_locked_metadata(self):
        if "rustlang" not in LANGUAGES:
            self.skipTest("Rust lane only")
        with scaffold("rustlang") as root, tempfile.TemporaryDirectory() as outside:
            repository(root)
            before = {name: (root / name).read_bytes() for name in ("VERSION", "Cargo.toml", "Cargo.lock")}
            result = run(["make", "-s", "-o", "check", "-o", "test", "build"], root)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            git(root, "commit", "--allow-empty", "-qm", "after build")
            result = run([str(root / "bin/rustlang"), "--version"], outside)
            self.assertEqual((result.returncode, result.stdout), (0, "0.1.1\n"))
            result = run(["cargo", "build", "--locked"], root)
            self.assertEqual(result.returncode, 0, result.stderr)
            result = run([str(root / "target/debug/rustlang"), "--version"], outside)
            self.assertEqual((result.returncode, result.stdout), (0, "0.1.0-unknown\n"))
            for name, data in before.items():
                self.assertEqual((root / name).read_bytes(), data, name)

    @unittest.skipUnless(shutil.which("go"), "Go required")
    def test_go_binary_embeds_version_and_direct_build_is_unknown(self):
        with scaffold("golang") as root, tempfile.TemporaryDirectory() as outside:
            repository(root)
            result = run(["make", "-s", "-o", "check", "-o", "test", "build"], root)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            git(root, "commit", "--allow-empty", "-qm", "after build")
            result = run([str(root / "bin/golang"), "--version"], outside)
            self.assertEqual(result.stdout, "0.1.1\n")
            result = run(["go", "build", "-o", "bin/direct", "./cmd/golang"], root)
            self.assertEqual(result.returncode, 0, result.stderr)
            result = run([str(root / "bin/direct"), "--version"], outside)
            self.assertEqual(result.stdout, "0.1.0-unknown\n")

    @unittest.skipUnless(shutil.which("uv"), "uv required")
    def test_python_wheel_embeds_version_without_changing_source_metadata(self):
        with scaffold("python") as root, tempfile.TemporaryDirectory() as outside:
            repository(root)
            source_env = dict(os.environ, PYTHONPATH=str(root / "src"))
            direct = run(["python3", "-m", "python_scaffold", "--version"], outside, env=source_env)
            self.assertEqual(direct.returncode, 0, direct.stderr)
            self.assertEqual(direct.stdout, "0.1.0-unknown\n")
            before = {name: (root / name).read_bytes() for name in ("VERSION", "pyproject.toml", "uv.lock", "python.org")}
            result = run(["make", "-s", "-o", "check", "-o", "test", "build"], root)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            wheel, = (root / "dist").glob("*.whl")
            self.assertEqual(wheel.name, "python_scaffold-0.1.1-py3-none-any.whl")
            with zipfile.ZipFile(wheel) as archive:
                metadata = archive.read("python_scaffold-0.1.1.dist-info/METADATA").decode()
                self.assertIn("Version: 0.1.1\n", metadata)
            git(root, "commit", "--allow-empty", "-qm", "after build")
            env = dict(os.environ, PYTHONPATH=str(wheel))
            result = run(["python3", "-m", "python_scaffold", "--version"], outside, env=env)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, "0.1.1\n")
            for name, data in before.items():
                self.assertEqual((root / name).read_bytes(), data, name)

    @unittest.skipUnless((ROOT / "typescript/node_modules/.bin/tsc").exists(), "TypeScript init required")
    def test_typescript_library_and_cli_keep_the_staged_version(self):
        with scaffold("typescript") as root, tempfile.TemporaryDirectory() as outside:
            (root / "node_modules").symlink_to(ROOT / "typescript/node_modules", target_is_directory=True)
            repository(root)
            result = run([str(ROOT / "typescript/node_modules/.bin/tsc"), "-p", "tsconfig.lib.json"], root)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            direct = run(["node", str(root / "dist/cli.js"), "--version"], outside)
            self.assertEqual(direct.returncode, 0, direct.stderr)
            self.assertEqual(direct.stdout, "0.1.0-unknown\n")
            result = run(["node", "scripts/stage-library.mjs"], root)
            self.assertEqual(result.returncode, 0, result.stderr)
            manifest = json.loads((root / "dist/package.json").read_text())
            self.assertEqual(manifest["version"], "0.1.1")
            git(root, "commit", "--allow-empty", "-qm", "after build")
            result = run(["node", str(root / "dist/cli.js"), "--version"], outside)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, "0.1.1\n")

    @unittest.skipUnless(shutil.which("clojure"), "Clojure required")
    def test_clojure_jar_embeds_version_for_use_outside_checkout(self):
        with scaffold("clojure") as root, tempfile.TemporaryDirectory() as outside:
            repository(root)
            result = run(["make", "-s", "-o", "check", "-o", "test", "build"], root)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            direct = run(["clojure", "-Srepro", "-M:run", "--version"], root)
            self.assertEqual(direct.returncode, 0, direct.stderr)
            self.assertEqual(direct.stdout, "0.1.0-unknown\n")
            jar = root / "target/clojure-scaffold-0.1.1.jar"
            with zipfile.ZipFile(jar) as archive:
                self.assertEqual(archive.read("metaprogramming/version.txt"), b"0.1.1\n")
                self.assertIn(b"<version>0.1.1</version>", archive.read("META-INF/maven/unravel.metaprogramming/clojure-scaffold/pom.xml"))
            git(root, "commit", "--allow-empty", "-qm", "after build")
            deps = '{:paths ["' + str(jar) + '"]}'
            result = run(["clojure", "-Srepro", "-Sdeps", deps, "-M", "-m", "metaprogramming.server", "--version"], outside)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, "0.1.1\n")


if __name__ == "__main__":
    unittest.main()
