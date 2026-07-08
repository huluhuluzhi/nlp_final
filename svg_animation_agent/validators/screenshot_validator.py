"""Validate screenshot existence, size and basic image readability."""

from __future__ import annotations

from pathlib import Path


class ScreenshotValidator:
    def validate(self, path: Path, attempted: bool = True, warning: str = "") -> dict:
        errors: list[str] = []
        warnings: list[str] = [warning] if warning else []
        if not attempted:
            warnings.append("screenshot was disabled")
            return {"success": False, "errors": errors, "warnings": warnings, "size_bytes": 0}
        if not path.exists():
            errors.append("screenshot file does not exist")
            return {"success": False, "errors": errors, "warnings": warnings, "size_bytes": 0}
        size = path.stat().st_size
        if size < 1500:
            errors.append(f"screenshot file is unexpectedly small: {size} bytes")
        try:
            from PIL import Image

            with Image.open(path) as image:
                image.verify()
        except Exception as exc:
            errors.append(f"screenshot image verification failed: {exc}")
        return {"success": not errors, "errors": errors, "warnings": warnings, "size_bytes": size}
