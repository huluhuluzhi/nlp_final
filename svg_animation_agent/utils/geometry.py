"""Deterministic grid, alignment, overlap and arrow-routing helpers."""

from __future__ import annotations

from dataclasses import replace
from math import ceil
from typing import Iterable

from renderers.layout_types import Box, GridCell, LayoutGrid, Point


def make_grid(canvas_width: float, canvas_height: float, rows: int, cols: int,
              margin: float = 48, gap: float = 32) -> LayoutGrid:
    if rows < 1 or cols < 1:
        raise ValueError("rows and cols must be positive")
    cell_w = (canvas_width - 2 * margin - (cols - 1) * gap) / cols
    cell_h = (canvas_height - 2 * margin - (rows - 1) * gap) / rows
    cells = [
        GridCell(
            f"cell_{row}_{col}", "panel", margin + col * (cell_w + gap),
            margin + row * (cell_h + gap), cell_w, cell_h, 0, "", "grid-cell", row, col,
        )
        for row in range(rows) for col in range(cols)
    ]
    return LayoutGrid(canvas_width, canvas_height, margin, gap, rows, cols, cells)


def place_panel(cell: Box, panel_id: str, padding: float = 20) -> Box:
    return Box(panel_id, "panel", cell.x, cell.y, cell.w, cell.h, padding, "", "panel")


def panel_content_box(panel: Box, title_height: float = 52) -> Box:
    x = panel.x + panel.padding
    y = panel.y + title_height + panel.padding
    return Box(
        f"{panel.id}_content", "illustration", x, y,
        panel.w - 2 * panel.padding, panel.h - title_height - 2 * panel.padding,
        0, panel.id, "content-area",
    )


def place_cards_in_panel(panel: Box, n: int, direction: str = "horizontal",
                         gap: float = 16, title_height: float = 52) -> list[Box]:
    if n <= 0:
        return []
    content = panel_content_box(panel, title_height)
    if direction == "vertical":
        rows, cols = n, 1
    elif direction == "grid":
        cols = min(3, max(1, ceil(n ** 0.5)))
        rows = ceil(n / cols)
    else:
        rows, cols = 1, n
    w = (content.w - (cols - 1) * gap) / cols
    h = (content.h - (rows - 1) * gap) / rows
    return [
        Box(
            f"{panel.id}_card_{index+1}", "card",
            content.x + (index % cols) * (w + gap),
            content.y + (index // cols) * (h + gap), w, h, 16, panel.id, "card",
        )
        for index in range(n)
    ]


def place_icon_and_text(card: Box, icon_size: float = 42, gap: float = 10) -> dict[str, Box]:
    """Create fixed icon/label/description zones with safe vertical gaps."""
    usable_x = card.x + card.padding
    usable_w = card.w - 2 * card.padding
    icon_size = min(42, max(36, icon_size), max(1, card.h - 88))
    icon = Box(f"{card.id}_icon", "icon", card.x + (card.w-icon_size)/2,
               card.y + 14, icon_size, icon_size, 0, card.id, "icon")
    label_y = icon.bottom + gap
    label = Box(f"{card.id}_label", "text", usable_x, label_y, usable_w, 38,
                0, card.id, "label")
    body_y = label.bottom + 8
    body = Box(f"{card.id}_description", "text", usable_x, body_y, usable_w,
               max(0, card.bottom - 14 - body_y), 0, card.id, "description")
    return {"icon": icon, "label": label, "description": body}


def get_anchor(box: Box, side: str, gap: float = 6) -> Point:
    return box.anchor(side, gap)


def _automatic_sides(source: Box, target: Box) -> tuple[str, str]:
    dx = target.center.x - source.center.x
    dy = target.center.y - source.center.y
    if abs(dx) >= abs(dy):
        return ("right", "left") if dx >= 0 else ("left", "right")
    return ("bottom", "top") if dy >= 0 else ("top", "bottom")


def route_arrow(source: Box, target: Box, mode: str = "straight",
                side_from: str = "auto", side_to: str = "auto", gap: float = 6) -> str:
    auto_from, auto_to = _automatic_sides(source, target)
    side_from = auto_from if side_from == "auto" else side_from
    side_to = auto_to if side_to == "auto" else side_to
    start, end = get_anchor(source, side_from, gap), get_anchor(target, side_to, gap)
    if mode in {"elbow", "dashed_feedback"}:
        if side_from in {"left", "right"}:
            mid = (start.x + end.x) / 2
            return f"M{start.x:.1f},{start.y:.1f} H{mid:.1f} V{end.y:.1f} H{end.x:.1f}"
        mid = (start.y + end.y) / 2
        return f"M{start.x:.1f},{start.y:.1f} V{mid:.1f} H{end.x:.1f} V{end.y:.1f}"
    if mode == "curved":
        if side_from in {"left", "right"}:
            dx = max(42, abs(end.x - start.x) * .45)
            sign = 1 if side_from == "right" else -1
            return f"M{start.x:.1f},{start.y:.1f} C{start.x+sign*dx:.1f},{start.y:.1f} {end.x-sign*dx:.1f},{end.y:.1f} {end.x:.1f},{end.y:.1f}"
        dy = max(42, abs(end.y - start.y) * .45)
        sign = 1 if side_from == "bottom" else -1
        return f"M{start.x:.1f},{start.y:.1f} C{start.x:.1f},{start.y+sign*dy:.1f} {end.x:.1f},{end.y-sign*dy:.1f} {end.x:.1f},{end.y:.1f}"
    return f"M{start.x:.1f},{start.y:.1f} L{end.x:.1f},{end.y:.1f}"


def boxes_overlap(a: Box, b: Box, padding: float = 0) -> bool:
    return not (a.right + padding <= b.x or b.right + padding <= a.x or
                a.bottom + padding <= b.y or b.bottom + padding <= a.y)


def detect_overlap(boxes: Iterable[Box], padding: float = 0) -> list[tuple[str, str]]:
    items = list(boxes)
    return [(a.id, b.id) for index, a in enumerate(items) for b in items[index+1:]
            if boxes_overlap(a, b, padding)]


def align_boxes(boxes: Iterable[Box], axis: str = "y") -> list[Box]:
    items = list(boxes)
    if not items:
        return []
    if axis == "y":
        y, h = min(box.y for box in items), max(box.h for box in items)
        return [replace(box, y=y, h=h) for box in items]
    x, w = min(box.x for box in items), max(box.w for box in items)
    return [replace(box, x=x, w=w) for box in items]


def resolve_overlap(boxes: Iterable[Box], gap: float = 16, axis: str = "y") -> list[Box]:
    """Resolve peer collisions by stable ordering; never hides an element."""
    items = sorted(boxes, key=lambda box: (box.y, box.x) if axis == "y" else (box.x, box.y))
    resolved: list[Box] = []
    for box in items:
        candidate = box
        while any(boxes_overlap(candidate, previous, gap) for previous in resolved):
            if axis == "y":
                candidate = replace(candidate, y=max(p.bottom + gap for p in resolved if boxes_overlap(candidate, p, gap)))
            else:
                candidate = replace(candidate, x=max(p.right + gap for p in resolved if boxes_overlap(candidate, p, gap)))
        resolved.append(candidate)
    return resolved


def fit_canvas(boxes: Iterable[Box], width: float, height: float, margin: float = 48) -> tuple[int, int]:
    items = list(boxes)
    if not items:
        return int(width), int(height)
    return int(max(width, max(box.right for box in items) + margin)), int(max(height, max(box.bottom for box in items) + margin))
