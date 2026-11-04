"""Direct builds retain an explicit fallback; make build injects a constant."""

from pathlib import Path

package_base = Path(__file__).with_name("VERSION")
source_base = Path(__file__).resolve().parents[2] / "VERSION"
version = (package_base if package_base.exists() else source_base).read_text().strip()
version += ".0-unknown"
