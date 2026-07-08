"""Concept layouts: semantic space, radial, grid and explanatory pipeline."""

from __future__ import annotations

import math
from math import ceil

from renderers.base_renderer import BaseRenderer
from schemas import DiagramSpec
from utils.text_utils import auto_node_size


class ConceptRenderer(BaseRenderer):
    template_name = "concept.html.j2"

    def prepare_context(self, spec: DiagramSpec) -> dict:
        strategy = self.layout_engine.resolve_strategy(spec)
        if strategy not in {
            "semantic_space", "radial", "grid", "pipeline_concept",
            "horizontal_flow", "swimlane", "vertical_flow",
        }:
            strategy = "grid"
        if strategy == "horizontal_flow":
            strategy = "pipeline_concept"
        spec.layout.strategy = strategy
        count = max(1, len(spec.concept_blocks))
        gap = self.layout_engine.DENSITY_GAP[spec.layout.density]

        if strategy == "semantic_space":
            width, height = max(1200, spec.layout.canvas_width), max(700, spec.layout.canvas_height)
            anchors = [(150, 170), (760, 145), (225, 445), (770, 430), (480, 125), (500, 475)]
            positions = []
            for index in range(count):
                x, y = anchors[index % len(anchors)]
                positions.append((x, y, 230, 118))
        elif strategy == "radial":
            width, height = max(1200, spec.layout.canvas_width), max(760, spec.layout.canvas_height)
            positions = []
            for index in range(count):
                angle = -math.pi / 2 + index * (2 * math.pi / count)
                card_w, card_h = 215, 126
                x = width / 2 + math.cos(angle) * (width * 0.34) - card_w / 2
                y = height / 2 + math.sin(angle) * (height * 0.30) - card_h / 2
                positions.append((x, y, card_w, card_h))
        elif strategy == "swimlane":
            columns = max(1, ceil(count / 2))
            card_w, card_h = 250, 138
            width = max(spec.layout.canvas_width, 190 + columns * card_w + max(0, columns - 1) * gap)
            height = max(720, spec.layout.canvas_height)
            row_width = columns * card_w + max(0, columns - 1) * gap
            start = (width - row_width) / 2
            positions = []
            for index in range(count):
                row, column = divmod(index, columns)
                positions.append((start + column * (card_w + gap), 145 + row * 285, card_w, card_h))
        elif strategy == "vertical_flow":
            card_w, card_h = 330, 132
            width = max(1000, spec.layout.canvas_width)
            height = max(spec.layout.canvas_height, 180 + count * card_h + max(0, count - 1) * gap)
            start_y = 125
            positions = [((width - card_w) / 2, start_y + index * (card_h + gap), card_w, card_h)
                         for index in range(count)]
        elif strategy == "pipeline_concept":
            card_w, card_h = 205, 142
            width = max(spec.layout.canvas_width, 140 + count * card_w + max(0, count - 1) * gap)
            height = max(650, spec.layout.canvas_height)
            start = (width - (count * card_w + max(0, count - 1) * gap)) / 2
            positions = [(start + index * (card_w + gap), 260, card_w, card_h) for index in range(count)]
        else:
            columns = min(3, max(2, ceil(math.sqrt(count))))
            rows = ceil(count / columns)
            card_w, card_h = 285, 145
            width = max(spec.layout.canvas_width, 150 + columns * card_w + (columns - 1) * gap)
            height = max(spec.layout.canvas_height, 180 + rows * card_h + (rows - 1) * gap)
            start = (width - (columns * card_w + (columns - 1) * gap)) / 2
            positions = [(start + (i % columns) * (card_w + gap), 155 + (i // columns) * (card_h + gap), card_w, card_h) for i in range(count)]

        blocks = []
        for index, (block, pos) in enumerate(zip(spec.concept_blocks, positions), 1):
            x, y, card_w, card_h = pos
            _, needed_h, label_lines, desc_lines = auto_node_size(block.short_label or block.label, block.description, card_w, card_w)
            card_h = max(card_h, needed_h)
            blocks.append({"obj": block, "x": x, "y": y, "w": card_w, "h": card_h,
                           "number": index, "label_lines": label_lines, "desc_lines": desc_lines})

        connectors = []
        block_by_id = {block["obj"].id: block for block in blocks}
        # Concept diagrams may still describe real directed relations. Render
        # those edges with the exact schema IDs so LLM-authored animation stages
        # remain DOM-safe instead of failing validation.
        for edge in spec.edges:
            first, second = block_by_id.get(edge.source), block_by_id.get(edge.target)
            if not first or not second:
                continue
            x1, y1, x2, y2 = self._edge_anchors(first, second)
            if spec.visual.connector_style in {"straight", "dashed"}:
                path = f"M {x1:.1f} {y1:.1f} L {x2:.1f} {y2:.1f}"
            elif spec.visual.connector_style == "elbow" or strategy == "swimlane":
                middle_y = (y1 + y2) / 2
                path = f"M {x1:.1f} {y1:.1f} C {x1:.1f} {middle_y:.1f}, {x2:.1f} {middle_y:.1f}, {x2:.1f} {y2:.1f}"
            else:
                middle_x = (x1 + x2) / 2
                path = f"M {x1:.1f} {y1:.1f} C {middle_x:.1f} {y1:.1f}, {middle_x:.1f} {y2:.1f}, {x2:.1f} {y2:.1f}"
            connectors.append({
                "id": f"edge_{edge.source}_{edge.target}", "path": path,
                "label": edge.label, "animated": True,
                "dashed": spec.visual.connector_style == "dashed",
            })

        # When no explicit edges exist, retain the explanatory visual guides.
        if not spec.edges and strategy in {"pipeline_concept", "vertical_flow"}:
            for index, (first, second) in enumerate(zip(blocks, blocks[1:]), 1):
                x1, y1, x2, y2 = self._edge_anchors(first, second)
                mid = (x1 + x2) / 2
                connectors.append({
                    "id": f"concept_connector_{index}",
                    "path": f"M {x1:.1f} {y1:.1f} C {mid:.1f} {y1:.1f}, {mid:.1f} {y2:.1f}, {x2:.1f} {y2:.1f}",
                    "label": "", "animated": False, "dashed": False,
                })
        elif not spec.edges and strategy == "radial":
            for block in blocks:
                connectors.append({
                    "id": "", "path": f"M {width/2:.1f} {height/2:.1f} L {block['x']+block['w']/2:.1f} {block['y']+block['h']/2:.1f}",
                    "label": "", "animated": False, "dashed": False,
                })
        return {"layout_blocks": blocks, "connectors": connectors, "strategy": strategy,
                "canvas_width": width, "canvas_height": height}

    @staticmethod
    def _edge_anchors(first: dict, second: dict) -> tuple[float, float, float, float]:
        """Choose card-boundary anchors instead of drawing through card text."""
        first_cx, first_cy = first["x"] + first["w"] / 2, first["y"] + first["h"] / 2
        second_cx, second_cy = second["x"] + second["w"] / 2, second["y"] + second["h"] / 2
        if abs(second_cx - first_cx) >= abs(second_cy - first_cy):
            if second_cx >= first_cx:
                return first["x"] + first["w"], first_cy, second["x"], second_cy
            return first["x"], first_cy, second["x"] + second["w"], second_cy
        if second_cy >= first_cy:
            return first_cx, first["y"] + first["h"], second_cx, second["y"]
        return first_cx, first["y"], second_cx, second["y"] + second["h"]
