"""Adaptive flow renderer: curved horizontal, vertical, grid and swimlane."""

from __future__ import annotations

from math import ceil

from renderers.base_renderer import BaseRenderer
from schemas import DiagramSpec
from utils.text_utils import auto_node_size


class FlowchartRenderer(BaseRenderer):
    template_name = "flowchart.html.j2"

    def prepare_context(self, spec: DiagramSpec) -> dict:
        strategy = self.layout_engine.resolve_strategy(spec)
        if strategy not in {"horizontal_flow", "vertical_flow", "curved_flow", "swimlane", "grid"}:
            strategy = "curved_flow"
        spec.layout.strategy = strategy
        count = max(1, len(spec.nodes))
        gap = self.layout_engine.DENSITY_GAP[spec.layout.density]
        sizes = [auto_node_size(node.short_label or node.label, node.description) for node in spec.nodes]

        if strategy == "vertical_flow":
            width = max(900, spec.layout.canvas_width)
            max_w = max((size[0] for size in sizes), default=220)
            heights = [size[1] for size in sizes]
            height = max(spec.layout.canvas_height, 170 + sum(heights) + gap * max(0, count - 1) + 100)
            positions, y = [], 135
            for size in sizes:
                positions.append(((width - max_w) / 2, y, max_w, size[1]))
                y += size[1] + gap
        elif strategy in {"swimlane", "grid"}:
            columns = min(4, max(2, ceil(count / 2)))
            rows = ceil(count / columns)
            card_w = max(210, max((size[0] for size in sizes), default=210))
            card_h = max(145, max((size[1] for size in sizes), default=145))
            width = max(spec.layout.canvas_width, 140 + columns * card_w + (columns - 1) * gap)
            height = max(spec.layout.canvas_height, 190 + rows * card_h + (rows - 1) * (gap + 28))
            start_x = (width - (columns * card_w + (columns - 1) * gap)) / 2
            positions = []
            for index in range(count):
                if strategy == "swimlane":
                    col, row = divmod(index, 2)
                else:
                    row, col = divmod(index, columns)
                positions.append((start_x + col * (card_w + gap), 155 + row * (card_h + gap + 28), card_w, card_h))
        else:
            card_w = max(190, max((size[0] for size in sizes), default=190))
            card_h = max(145, max((size[1] for size in sizes), default=145))
            width = max(spec.layout.canvas_width, 150 + count * card_w + max(0, count - 1) * gap)
            height = max(650, spec.layout.canvas_height)
            start_x = (width - (count * card_w + max(0, count - 1) * gap)) / 2
            positions = [(start_x + i * (card_w + gap), 260, card_w, card_h) for i in range(count)]

        nodes, by_id = [], {}
        for index, (node, size, pos) in enumerate(zip(spec.nodes, sizes, positions), 1):
            x, y, card_w, card_h = pos
            entry = {
                "obj": node, "x": x, "y": y, "w": card_w, "h": card_h, "number": index,
                "label_lines": size[2], "desc_lines": size[3],
            }
            nodes.append(entry)
            by_id[node.id] = entry

        edges = []
        for edge in spec.edges:
            source, target = by_id.get(edge.source), by_id.get(edge.target)
            if not source or not target:
                continue
            if strategy == "vertical_flow":
                x1, y1 = source["x"] + source["w"] / 2, source["y"] + source["h"]
                x2, y2 = target["x"] + target["w"] / 2, target["y"]
                path = f"M {x1:.1f} {y1:.1f} C {x1:.1f} {y1 + gap/2:.1f}, {x2:.1f} {y2-gap/2:.1f}, {x2:.1f} {y2:.1f}"
            else:
                x1, y1 = source["x"] + source["w"], source["y"] + source["h"] / 2
                x2, y2 = target["x"], target["y"] + target["h"] / 2
                mid = (x1 + x2) / 2
                if strategy == "grid" and target["y"] != source["y"]:
                    path = f"M {x1:.1f} {y1:.1f} L {mid:.1f} {y1:.1f} L {mid:.1f} {y2:.1f} L {x2:.1f} {y2:.1f}"
                else:
                    path = f"M {x1:.1f} {y1:.1f} C {mid:.1f} {y1:.1f}, {mid:.1f} {y2:.1f}, {x2:.1f} {y2:.1f}"
            edges.append({"obj": edge, "id": f"edge_{edge.source}_{edge.target}", "path": path,
                          "label_x": (x1 + x2) / 2, "label_y": min(y1, y2) - 12})
        return {"layout_nodes": nodes, "layout_edges": edges, "strategy": strategy,
                "canvas_width": width, "canvas_height": height}
