"""Rust publication guards and staged crate behavior without registry writes."""

import os
from pathlib import Path
import shutil
import tempfile
import tomllib
import unittest

from test_commit_version import git, repository
from test_scaffold_contract import LANGUAGES, fake_tool, run, scaffold


@unittest.skipUnless("rustlang" in LANGUAGES, "Rust lane only")
class RustPublication(unittest.TestCase):
    def customize(self, root):
        for name in ("Cargo.toml", "Cargo.lock"):
            path = root / name
            path.write_text(path.read_text().replace('"rustlang-scaffold"', '"contract-fixture-only"'))

    def test_publication_rejects_invalid_release_state_before_build_or_network(self):
        for state in ("placeholder", "missing-token", "missing-tag", "lightweight", "stale", "untracked"):
            with self.subTest(state=state), scaffold("rustlang") as root, tempfile.TemporaryDirectory() as tools:
                if state != "placeholder":
                    self.customize(root)
                repository(root)
                if state == "lightweight":
                    git(root, "tag", "v0.1.1")
                elif state in ("stale", "untracked"):
                    git(root, "tag", "-a", "v0.1.1", "-m", "fixture")
                    if state == "stale":
                        git(root, "commit", "--allow-empty", "-qm", "after release")
                    else:
                        (root / "untracked.txt").write_text("not released")
                fake_tool(Path(tools), "cargo", 'echo called >> "$CALLS"')
                fake_tool(Path(tools), "make", 'echo called >> "$CALLS"')
                calls = Path(tools) / "calls"
                env = dict(os.environ, PATH=f"{tools}:{os.environ['PATH']}", CALLS=str(calls))
                env.pop("CARGO_REGISTRY_TOKEN", None)
                if state != "missing-token":
                    env["CARGO_REGISTRY_TOKEN"] = "fixture-not-a-real-token"
                result = run(["bash", "scripts/publish.sh", "publish"], root, env=env)
                self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
                expected = {
                    "placeholder": "unique package name",
                    "missing-token": "CARGO_REGISTRY_TOKEN is required",
                    "missing-tag": "Annotated",
                    "lightweight": "Annotated",
                    "stale": "Annotated",
                    "untracked": "clean committed",
                }[state]
                self.assertIn(expected, result.stderr)
                self.assertFalse(calls.exists(), "Rejected release reached build or publication")

    @unittest.skipUnless(shutil.which("cargo"), "Cargo required")
    def test_staged_release_is_a_locked_crate_without_rewriting_source(self):
        with scaffold("rustlang") as root, tempfile.TemporaryDirectory() as tools:
            self.customize(root)
            repository(root)
            git(root, "tag", "-a", "v0.1.1", "-m", "fixture")
            before = {name: (root / name).read_bytes() for name in ("Cargo.toml", "Cargo.lock", "VERSION", "build.rs")}
            # Intercept only external publication and the already-tested build gates.
            # Cargo itself still packages and compiles the generated source below.
            fake_tool(Path(tools), "make", "exit 0")
            fake_tool(Path(tools), "cargo", 'printf "%s\\n" "$@" > "$CALLS"')
            calls = Path(tools) / "calls"
            env = dict(os.environ, PATH=f"{tools}:{os.environ['PATH']}", CALLS=str(calls),
                       CARGO_REGISTRY_TOKEN="fixture-not-a-real-token")
            result = run(["bash", "scripts/publish.sh", "publish"], root, env=env)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual(calls.read_text().splitlines(),
                             ["publish", "--locked", "--manifest-path", "dist/release/Cargo.toml", "--allow-dirty"])
            stage = root / "dist/release"
            metadata = tomllib.loads((stage / "Cargo.toml").read_text())
            self.assertEqual(metadata["package"]["version"], "0.1.1")
            lock = tomllib.loads((stage / "Cargo.lock").read_text())
            own = next(p for p in lock["package"] if p["name"] == "contract-fixture-only")
            self.assertEqual(own["version"], "0.1.1")
            for name, data in before.items():
                self.assertEqual((root / name).read_bytes(), data, name)
            actual_env = dict(os.environ, CARGO_TARGET_DIR=str(root / "target"))
            actual_env.pop("BUILD_VERSION", None)
            result = run(["cargo", "package", "--locked", "--manifest-path",
                          str(stage / "Cargo.toml"), "--allow-dirty"], root, env=actual_env)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            packaged_manifest = root / "target/package/contract-fixture-only-0.1.1/Cargo.toml"
            self.assertEqual(packaged_manifest.with_name("LICENSE").read_bytes(), (root / "LICENSE").read_bytes())
            result = run(["cargo", "run", "--quiet", "--locked", "--manifest-path",
                          str(packaged_manifest), "--", "--version"], root, env=actual_env)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual(result.stdout, "0.1.1\n")


if __name__ == "__main__":
    unittest.main()
