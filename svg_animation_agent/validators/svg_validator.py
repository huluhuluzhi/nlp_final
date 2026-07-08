"""Validate the inline SVG independently from the surrounding HTML."""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from collections import Counter

from schemas import DiagramSpec


class SVGValidator:
    SVG_PATTERN = re.compile(r"<svg\b[^>]*>.*?</svg>", re.IGNORECASE | re.DOTALL)

    def validate(self, html: str, spec: DiagramSpec) -> dict:
        errors: list[str] = []
        warnings: list[str] = []
        match = self.SVG_PATTERN.search(html)
        if not match:
            return {"valid": False, "errors": ["HTML does not contain an inline <svg>"], "warnings": []}

        try:
            root = ET.fromstring(match.group(0))
        except ET.ParseError as exc:
            return {"valid": False, "errors": [f"SVG XML parse failed: {exc}"], "warnings": []}

        viewbox = root.attrib.get("viewBox", "").split()
        if len(viewbox) != 4:
            errors.append("SVG is missing a valid four-value viewBox")

        ids = [element.attrib["id"] for element in root.iter() if "id" in element.attrib]
        duplicates = [item_id for item_id, count in Counter(ids).items() if count > 1]
        if duplicates:
            errors.append(f"duplicate SVG ids: {', '.join(duplicates)}")

        titles = [element for element in root.iter() if element.tag.rsplit("}", 1)[-1] == "title"]
        if not titles or not any("".join(title.itertext()).strip() for title in titles):
            errors.append("SVG is missing a non-empty <title>")

        role_by_type = {"flowchart": "node", "timeline": "event", "concept": "concept", "ratio_chart": "ratio"}
        expected = spec.content_count()
        role = role_by_type[spec.diagram_type]
        actual = sum(1 for element in root.iter() if element.attrib.get("data-role") == role)
        if actual != expected:
            errors.append(f"rendered {role} count {actual} does not match spec count {expected}")
        if expected == 0:
            warnings.append("diagram contains no primary content items")

        background = next((element for element in root.iter() if element.attrib.get("id") == "diagram-background"), None)
        if background is None:
            warnings.append("SVG has no diagram-background layer")

        return {"valid": not errors, "errors": errors, "warnings": warnings,
                "svg_ids": ids, "rendered_item_count": actual,
                "background_present": background is not None, "viewbox": viewbox}
