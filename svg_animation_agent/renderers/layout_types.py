"""Geometry types shared by layout engines, SVG components and validators.

The renderer no longer treats coordinates as unrelated numbers.  Every visual
object owns a :class:`Box`; arrows are routed between its boundary anchors and
the same boxes are serialized into the HTML for deterministic validation.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal


BoxType = Literal["panel", "card", "icon", "text", "arrow", "illustration", "callout"]


@dataclass(frozen=True)
class Point:
    x: float
    y: float


@dataclass(frozen=True)
class Box:
    id: str
    type: BoxType
    x: float
    y: float
    w: float
    h: float
    padding: float = 0
    parent_id: str = ""
    role: str = ""

    @property
    def right(self) -> float:
        return self.x + self.w

    @property
    def bottom(self) -> float:
        return self.y + self.h

    @property
    def center(self) -> Point:
        return Point(self.x + self.w / 2, self.y + self.h / 2)

    def inset(self, dx: float, dy: float | None = None, *, box_id: str | None = None,
              box_type: BoxType | None = None, parent_id: str | None = None) -> "Box":
        dy = dx if dy is None else dy
        return Box(
            box_id or self.id, box_type or self.type, self.x + dx, self.y + dy,
            max(0, self.w - 2 * dx), max(0, self.h - 2 * dy), self.padding,
            self.parent_id if parent_id is None else parent_id, self.role,
        )

    def anchor(self, side: str, gap: float = 0) -> Point:
        if side == "top":
            return Point(self.x + self.w / 2, self.y - gap)
        if side == "bottom":
            return Point(self.x + self.w / 2, self.bottom + gap)
        if side == "left":
            return Point(self.x - gap, self.y + self.h / 2)
        if side == "right":
            return Point(self.right + gap, self.y + self.h / 2)
        return self.center

    def as_dict(self) -> dict:
        return {
            "id": self.id, "type": self.type, "x": round(self.x, 2),
            "y": round(self.y, 2), "w": round(self.w, 2), "h": round(self.h, 2),
            "padding": self.padding, "parent_id": self.parent_id, "role": self.role,
        }


@dataclass(frozen=True)
class GridCell(Box):
    row: int = 0
    col: int = 0


@dataclass
class LayoutGrid:
    canvas_width: float
    canvas_height: float
    margin: float
    gap: float
    rows: int
    cols: int
    cells: list[GridCell] = field(default_factory=list)

    def cell(self, row: int, col: int) -> GridCell:
        return self.cells[row * self.cols + col]


@dataclass
class ComponentResult:
    svg: str
    bbox: Box
    child_boxes: list[Box] = field(default_factory=list)

    @property
    def boxes(self) -> list[Box]:
        return [self.bbox, *self.child_boxes]

