"""Local commit-count versioning and isolated package builds."""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read_base() -> str:
    """Read the release authority, independent of development lock metadata."""
    value = (ROOT / "VERSION").read_text().strip()
    if not re.fullmatch(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)", value):
        raise ValueError("VERSION must contain major.minor only.")
    return value


def build_version(*, required: bool = False) -> str:
    """Count all commits reachable from HEAD, never a shallow-history estimate."""
    base = read_base()
    try:
        shallow = subprocess.check_output(
            ["git", "rev-parse", "--is-shallow-repository"],
            cwd=ROOT,
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
        if shallow != "false":
            raise ValueError("incomplete Git history")
        count = subprocess.check_output(
            ["git", "rev-list", "--count", "HEAD"],
            cwd=ROOT,
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
        if not re.fullmatch(r"[1-9][0-9]*", count):
            raise ValueError("no committed HEAD")
        return f"{base}.{count}"
    except (OSError, subprocess.CalledProcessError, ValueError) as error:
        message = (
            "Version patch unknown: full Git history and a committed HEAD are required."
        )
        if required:
            raise ValueError(message) from error
        print(message, file=sys.stderr)
        return f"{base}.0-unknown"


def bump(part: str) -> str:
    """Change only major/minor release metadata; patch belongs to Git."""
    major, minor = map(int, read_base().split("."))
    value = f"{major + 1}.0" if part == "major" else f"{major}.{minor + 1}"
    (ROOT / "VERSION").write_text(value + "\n")
    return value


def build() -> None:
    """Inject into a temporary tree so checks and locks stay commit-independent."""
    version = build_version(required=True)
    with tempfile.TemporaryDirectory(prefix="python-build-") as directory:
        stage = Path(directory) / "source"
        shutil.copytree(
            ROOT,
            stage,
            ignore=shutil.ignore_patterns(
                ".git",
                ".jj",
                ".venv",
                ".cache",
                "__pycache__",
                ".env",
                ".env.*",
                "dist",
                ".pytest_cache",
                ".ruff_cache",
            ),
        )
        project = stage / "pyproject.toml"
        source, count = re.subn(
            r'(?m)^version = "[^"]+"[^\n]*$',
            f'version = "{version}"',
            project.read_text(),
        )
        if count != 1:
            raise ValueError("Expected exactly one project version declaration.")
        project.write_text(source)
        (stage / "src/python_scaffold/_version.py").write_text(
            f'"""Build-time version; no checkout needed at runtime."""\n\nversion = "{version}"\n'
        )
        subprocess.run(
            ["uv", "build", str(stage), "--out-dir", str(ROOT / "dist")],
            check=True,
        )


def main(arguments: list[str]) -> int:
    """Run the requested action without commits, tags or publication."""
    if len(arguments) != 1 or arguments[0] not in {
        "version",
        "build-version",
        "major",
        "minor",
        "build",
    }:
        print(
            "usage: release.py {version|build-version|major|minor|build}",
            file=sys.stderr,
        )
        return 2
    try:
        command = arguments[0]
        if command == "build":
            build()
        elif command in {"version", "build-version"}:
            print(build_version(required=command == "build-version"))
        else:
            print(bump(command))
    except (ValueError, subprocess.CalledProcessError) as error:
        print(error, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
