"""Filesystem exporter for self-contained SVG documents."""

from __future__ import annotations

from pathlib import Path

from renderers.svg_document import SVGDocument


def export_standalone_svg(html: str, output_path: Path, title: str, description: str = "") -> str:
    """Build, save and return a UTF-8 standalone SVG document."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    document = SVGDocument().build(html, title, description)
    output_path.write_text(document, encoding="utf-8")
    return document
