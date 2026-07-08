"""Cross-platform filesystem helpers."""

from __future__ import annotations

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def ensure_output_dirs(root: Path = PROJECT_ROOT) -> dict[str, Path]:
    names = ("svg", "html", "json", "icons", "backgrounds", "logs", "screenshots")
    paths = {name: root / "outputs" / name for name in names}
    for path in paths.values():
        path.mkdir(parents=True, exist_ok=True)
    return paths


def safe_name(value: str) -> str:
    """Create a conservative output filename without platform-specific chars."""
    import re

    name = re.sub(r"[^a-zA-Z0-9_-]+", "_", value.strip()).strip("_")
    return name[:80] or "diagram"
