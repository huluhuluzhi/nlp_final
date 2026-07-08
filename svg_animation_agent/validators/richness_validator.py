"""Rule-based visual richness metrics for static SVG teaching infographics."""

from __future__ import annotations

import re


class VisualRichnessValidator:
    def validate(self, html: str, layout_result: dict) -> dict:
        count = lambda name: len(re.findall(fr'data-component=["\']{name}["\']', html))
        panels = count("panel")
        illustrations = count("illustration")
        connectors = count("connector")
        highlights = count("highlight")
        cards = count("card")
        annotations = count("annotation")
        callouts = count("callout")
        has_curved = bool(re.search(r'data-curved=["\']true["\']', html))
        has_feedback = bool(re.search(r'data-feedback=["\']true["\']', html))
        has_annotations = bool(re.search(r'data-tooltip=', html))
        layout_warnings = layout_result.get("layout_warnings", [])

        score = 0.0
        score += 0.18 * min(1.0, panels / 3)
        score += 0.14 * min(1.0, illustrations)
        score += 0.12 * min(1.0, connectors)
        score += 0.10 if has_curved else 0.0
        score += 0.05 if has_feedback else 0.0
        score += 0.08 if highlights else 0.0
        score += 0.08 if has_annotations else 0.0
        score += 0.12 * min(1.0, cards / 4)
        score += 0.08 if annotations else 0.0
        score += 0.05 if callouts else 0.0
        score -= min(0.25, 0.04 * len(layout_warnings))
        score = round(max(0.0, min(1.0, score)), 4)

        warnings: list[str] = []
        if panels < 3:
            warnings.append(f"visual richness: only {panels} panels (expected at least 3)")
        if illustrations < 1:
            warnings.append("visual richness: no local SVG illustration found")
        if not has_curved:
            warnings.append("visual richness: no curved connector found")
        return {
            "num_panels": panels,
            "num_illustrations": illustrations,
            "num_connectors": connectors,
            "num_cards": cards,
            "num_annotations": annotations,
            "num_callouts": callouts,
            "has_curved_path": has_curved,
            "has_feedback_loop": has_feedback,
            "has_highlight": highlights > 0,
            "has_semantic_annotations": has_annotations,
            "text_overlap_warnings": [item for item in layout_warnings if "overlap" in item or "text" in item],
            "visual_richness_score": score,
            "warnings": warnings,
        }
