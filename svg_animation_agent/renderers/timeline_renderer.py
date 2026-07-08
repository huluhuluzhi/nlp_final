"""Responsive horizontal and alternating timeline renderer."""

from __future__ import annotations

from renderers.base_renderer import BaseRenderer
from schemas import DiagramSpec
from utils.text_utils import auto_node_size


class TimelineRenderer(BaseRenderer):
    template_name = "timeline.html.j2"

    def prepare_context(self, spec: DiagramSpec) -> dict:
        strategy = self.layout_engine.resolve_strategy(spec)
        if strategy not in {"timeline_alternating", "horizontal_flow"}:
            strategy = "timeline_alternating"
        spec.layout.strategy = strategy
        count = max(1, len(spec.timeline_events))
        gap = self.layout_engine.DENSITY_GAP[spec.layout.density]
        card_w = 205
        width = max(spec.layout.canvas_width, 130 + count * card_w + max(0, count - 1) * gap)
        height = max(spec.layout.canvas_height, 700)
        line_y = 365 if strategy == "timeline_alternating" else 485
        start = (width - (count * card_w + max(0, count - 1) * gap)) / 2
        events = []
        for index, event in enumerate(spec.timeline_events):
            _, card_h, label_lines, desc_lines = auto_node_size(event.short_label or event.label, event.description, card_w, card_w)
            card_h = max(142, card_h)
            x = start + index * (card_w + gap)
            top = strategy != "timeline_alternating" or index % 2 == 0
            card_y = line_y - card_h - 58 if top else line_y + 58
            events.append({"obj": event, "x": x, "center_x": x + card_w / 2, "line_y": line_y,
                           "card_y": card_y, "w": card_w, "h": card_h, "top": top,
                           "label_lines": label_lines, "desc_lines": desc_lines})
        return {"layout_events": events, "line_y": line_y, "strategy": strategy,
                "canvas_width": width, "canvas_height": height}
