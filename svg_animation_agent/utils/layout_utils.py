"""Deterministic layout selection, canvas sizing and bbox collision checks."""

from __future__ import annotations

from dataclasses import dataclass
from math import ceil

from schemas import DiagramSpec


@dataclass(frozen=True)
class BBox:
    item_id: str
    x: float
    y: float
    width: float
    height: float

    @property
    def right(self) -> float:
        return self.x + self.width

    @property
    def bottom(self) -> float:
        return self.y + self.height


def boxes_overlap(a: BBox, b: BBox, padding: float = 8) -> bool:
    return not (
        a.right + padding <= b.x or b.right + padding <= a.x
        or a.bottom + padding <= b.y or b.bottom + padding <= a.y
    )


def collision_pairs(boxes: list[BBox], padding: float = 8) -> list[tuple[str, str]]:
    return [
        (first.item_id, second.item_id)
        for index, first in enumerate(boxes)
        for second in boxes[index + 1 :]
        if boxes_overlap(first, second, padding)
    ]


def out_of_bounds(boxes: list[BBox], width: float, height: float, margin: float = 12) -> list[str]:
    return [
        box.item_id for box in boxes
        if box.x < margin or box.y < margin or box.right > width - margin or box.bottom > height - margin
    ]


class LayoutEngine:
    """Resolve `auto` into content-aware layouts and provide expandable canvases."""

    DENSITY_GAP = {"compact": 28, "normal": 46, "spacious": 68}

    def resolve_strategy(self, spec: DiagramSpec) -> str:
        if spec.layout.strategy != "auto":
            return spec.layout.strategy
        if spec.diagram_type == "timeline":
            return "timeline_alternating"
        if spec.diagram_type == "ratio_chart":
            return "ratio_bars"
        if spec.diagram_type == "concept":
            if "词向量" in spec.title or any(block.id == "semantic_distance" for block in spec.concept_blocks):
                return "semantic_space"
            if len(spec.concept_blocks) <= 6 and any("transformer" in block.id for block in spec.concept_blocks):
                return "pipeline_concept"
            return "radial" if len(spec.concept_blocks) <= 6 else "grid"
        if len(spec.nodes) > 7:
            return "swimlane"
        if any(len(node.description) > 38 for node in spec.nodes):
            return "vertical_flow"
        return "curved_flow"

    def canvas_for(self, spec: DiagramSpec, strategy: str, count: int) -> tuple[int, int]:
        width, height = spec.layout.canvas_width, spec.layout.canvas_height
        gap = self.DENSITY_GAP[spec.layout.density]
        if strategy in {"horizontal_flow", "curved_flow", "pipeline_concept", "timeline_alternating"}:
            width = max(width, 160 + count * (205 + gap))
        elif strategy == "vertical_flow":
            height = max(height, 180 + count * (150 + gap))
        elif strategy in {"grid", "swimlane"}:
            columns = min(4, max(2, ceil(count / 2)))
            rows = ceil(count / columns)
            width = max(width, 160 + columns * (230 + gap))
            height = max(height, 190 + rows * (165 + gap))
        return int(width), int(height)
