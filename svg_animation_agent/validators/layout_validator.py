"""Validate the exact geometry metadata emitted by box-aware SVG components."""

from __future__ import annotations

import re
from collections import defaultdict

from schemas import DiagramSpec
from renderers.layout_types import Box
from utils.geometry import boxes_overlap


class LayoutValidator:
    GROUP_PATTERN = re.compile(r"<g\b([^>]*)>", re.IGNORECASE)
    ATTR_PATTERN = re.compile(r"([\w:-]+)=[\"']([^\"']*)[\"']")
    VIEWBOX_PATTERN = re.compile(
        r'<svg\b[^>]*\bviewBox=["\']\s*([\d.\-]+)\s+([\d.\-]+)\s+([\d.\-]+)\s+([\d.\-]+)["\']', re.I,
    )

    def _boxes(self, html: str) -> list[Box]:
        boxes: list[Box] = []
        for raw_attrs in self.GROUP_PATTERN.findall(html):
            attrs = dict(self.ATTR_PATTERN.findall(raw_attrs))
            raw_bbox = attrs.get("data-bbox")
            item_id = attrs.get("id")
            if not raw_bbox or not item_id:
                continue
            try:
                x, y, w, h = (float(value) for value in raw_bbox.split(","))
            except (TypeError, ValueError):
                continue
            box_type = attrs.get("data-box-type") or (
                "panel" if attrs.get("data-component") == "panel" else
                "card" if attrs.get("data-component") == "card" else "illustration"
            )
            boxes.append(Box(
                item_id, box_type, x, y, w, h, 0,
                attrs.get("data-parent", ""), attrs.get("data-role", ""),
            ))
        return boxes

    @staticmethod
    def _peer_overlaps(boxes: list[Box], box_type: str, padding: float = 0) -> list[tuple[str, str]]:
        peers = [box for box in boxes if box.type == box_type]
        collisions: list[tuple[str, str]] = []
        for index, first in enumerate(peers):
            for second in peers[index+1:]:
                # Cards only compete for space inside the same panel.  A panel
                # containing its cards is intentional nesting, not overlap.
                if box_type == "card" and first.parent_id != second.parent_id:
                    continue
                if boxes_overlap(first, second, padding):
                    collisions.append((first.id, second.id))
        return collisions

    @staticmethod
    def _text_icon_overlaps(boxes: list[Box]) -> list[tuple[str, str]]:
        by_parent: dict[str, list[Box]] = defaultdict(list)
        for box in boxes:
            if box.parent_id:
                by_parent[box.parent_id].append(box)
        collisions: list[tuple[str, str]] = []
        for children in by_parent.values():
            texts = [box for box in children if box.type == "text"]
            icons = [box for box in children if box.type == "icon"]
            collisions.extend((text.id, icon.id) for text in texts for icon in icons
                              if boxes_overlap(text, icon, 4))
        return collisions

    @staticmethod
    def _containment_overflows(boxes: list[Box], child_type: str,
                               parent_type: str, inset: float = 0) -> list[tuple[str, str]]:
        by_id = {box.id: box for box in boxes}
        failures: list[tuple[str, str]] = []
        for child in boxes:
            if child.type != child_type or not child.parent_id:
                continue
            parent = by_id.get(child.parent_id)
            if not parent or parent.type != parent_type:
                continue
            if (child.x < parent.x + inset or child.y < parent.y + inset or
                    child.right > parent.right - inset or child.bottom > parent.bottom - inset):
                failures.append((child.id, parent.id))
        return failures

    @staticmethod
    def _alignment_warnings(boxes: list[Box]) -> list[str]:
        panels = [box for box in boxes if box.type == "panel"]
        warnings: list[str] = []
        for index, first in enumerate(panels):
            for second in panels[index+1:]:
                if abs(first.y-second.y) <= 2 and abs(first.h-second.h) > 2:
                    warnings.append(f"same-row panels have inconsistent heights: {first.id}, {second.id}")
                width_ratio = max(first.w, second.w) / max(1, min(first.w, second.w))
                if abs(first.x-second.x) <= 2 and abs(first.w-second.w) > 2 and width_ratio < 1.25:
                    warnings.append(f"same-column panels have inconsistent widths: {first.id}, {second.id}")
        cards = [box for box in boxes if box.type == "card"]
        for index, first in enumerate(cards):
            for second in cards[index+1:]:
                if first.parent_id != second.parent_id:
                    continue
                if abs(first.y-second.y) <= 3 and abs(first.h-second.h) > 3:
                    warnings.append(f"same-row cards have inconsistent heights: {first.id}, {second.id}")
                if abs(first.x-second.x) <= 3 and abs(first.w-second.w) > 3:
                    warnings.append(f"same-column cards have inconsistent widths: {first.id}, {second.id}")
        return warnings

    def validate(self, html: str, spec: DiagramSpec) -> dict:
        boxes = self._boxes(html)
        viewbox = self.VIEWBOX_PATTERN.search(html)
        width = float(viewbox.group(3)) if viewbox else spec.layout.canvas_width
        height = float(viewbox.group(4)) if viewbox else spec.layout.canvas_height

        panel_overlaps = self._peer_overlaps(boxes, "panel", 2)
        card_overlaps = self._peer_overlaps(boxes, "card", 4)
        text_icon_overlaps = self._text_icon_overlaps(boxes)
        text_card_overflows = self._containment_overflows(boxes, "text", "card", 0)
        card_panel_overflows = self._containment_overflows(boxes, "card", "panel", 0)
        outside = [box.id for box in boxes if box.type != "arrow" and
                   (box.x < 0 or box.y < 0 or box.right > width or box.bottom > height)]
        overflow_ids: list[str] = []
        for raw_attrs in self.GROUP_PATTERN.findall(html):
            attrs = dict(self.ATTR_PATTERN.findall(raw_attrs))
            if attrs.get("data-text-overflow") == "true" and attrs.get("id"):
                overflow_ids.append(attrs["id"])
        alignment = self._alignment_warnings(boxes)
        too_long = re.findall(r'<text\b[^>]*>([^<]{45,})</text>', html, re.IGNORECASE)
        arrow_cross_text: list[str] = []
        # Anchor-routed arrows advertise their endpoints. Missing metadata on a
        # semantic connector is worth surfacing because it cannot be audited.
        for raw_attrs in self.GROUP_PATTERN.findall(html):
            attrs = dict(self.ATTR_PATTERN.findall(raw_attrs))
            if attrs.get("data-component") == "connector" and attrs.get("id", "").startswith("edge_"):
                if not (attrs.get("data-arrow-source") and attrs.get("data-arrow-target")):
                    # Legacy/invisible compatibility edges are low opacity and
                    # excluded; visible fixed-scene arrows should be anchored.
                    if "stroke-opacity" not in raw_attrs:
                        arrow_cross_text.append(attrs.get("id", "unnamed connector"))

        warnings: list[str] = []
        if panel_overlaps:
            warnings.append(f"panel overlaps: {panel_overlaps}")
        if card_overlaps:
            warnings.append(f"card overlaps: {card_overlaps}")
        if text_icon_overlaps:
            warnings.append(f"text/icon overlaps: {text_icon_overlaps}")
        if text_card_overflows:
            warnings.append(f"text outside card: {text_card_overflows}")
        if card_panel_overflows:
            warnings.append(f"card outside panel: {card_panel_overflows}")
        if outside:
            warnings.append(f"elements outside canvas: {', '.join(outside)}")
        if overflow_ids:
            warnings.append(f"possible text overflow: {', '.join(overflow_ids)}")
        if too_long:
            warnings.append(f"{len(too_long)} long SVG text node(s) should use tspans")
        if arrow_cross_text:
            warnings.append(f"connectors without auditable anchors: {', '.join(arrow_cross_text)}")
        warnings.extend(alignment)
        overlap_count = len(panel_overlaps) + len(card_overlaps) + len(text_icon_overlaps)
        layout_quality_pass = not any((overlap_count, outside, overflow_ids,
                                       text_card_overflows, card_panel_overflows))
        return {
            "valid": layout_quality_pass,
            "canvas": [int(width), int(height)],
            "boxes": [box.as_dict() for box in boxes],
            "layout_warnings": warnings,
            "warnings": warnings,
            "overlap_count": overlap_count,
            "panel_overlap_count": len(panel_overlaps),
            "card_overlap_count": len(card_overlaps),
            "text_icon_overlap_count": len(text_icon_overlaps),
            "text_card_overflow_count": len(text_card_overflows),
            "card_panel_overflow_count": len(card_panel_overflows),
            "text_card_overflow_pairs": text_card_overflows,
            "card_panel_overflow_pairs": card_panel_overflows,
            "overlap_pairs": [*panel_overlaps, *card_overlaps, *text_icon_overlaps],
            "out_of_bounds_count": len(outside),
            "out_of_bounds_ids": outside,
            "arrow_cross_text_warning": arrow_cross_text,
            "path_text_cross_warning": arrow_cross_text,
            "inconsistent_alignment_warning": alignment,
            "alignment_warning": alignment,
            "too_long_label_warning": len(too_long),
            "text_overflow_warning": overflow_ids,
            "text_overflow_count": len(overflow_ids),
            "bbox_count": len(boxes),
            "layout_quality_pass": layout_quality_pass,
        }
