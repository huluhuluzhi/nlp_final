"""Ratio bars/cards with log-scaled visual hints for extreme ranges."""

from __future__ import annotations

import math

from renderers.base_renderer import BaseRenderer
from schemas import DiagramSpec
from utils.text_utils import truncate_label, wrap_text


class RatioChartRenderer(BaseRenderer):
    template_name = "ratio_chart.html.j2"

    def prepare_context(self, spec: DiagramSpec) -> dict:
        strategy = self.layout_engine.resolve_strategy(spec)
        if strategy not in {"ratio_bars", "proportional_cards"}:
            strategy = "proportional_cards" if spec.visual.template_style in {"modern_card", "glassmorphism"} else "ratio_bars"
        spec.layout.strategy = strategy
        maximum = max((item.value for item in spec.ratio_items), default=1) or 1
        positive = [item.value for item in spec.ratio_items if item.value > 0]
        minimum = min(positive, default=1)
        use_log_hint = maximum / minimum >= 10
        width, height = max(1200, spec.layout.canvas_width), max(700, spec.layout.canvas_height)
        items = []
        if strategy == "proportional_cards":
            card_w = min(330, (width - 180) / max(1, len(spec.ratio_items)) - 26)
            start = (width - (len(spec.ratio_items) * card_w + max(0, len(spec.ratio_items)-1) * 26)) / 2
            for index, item in enumerate(spec.ratio_items):
                ratio = math.log1p(item.value) / math.log1p(maximum) if use_log_hint else item.value / maximum
                items.append({"obj": item, "x": start + index * (card_w + 26), "y": 225,
                              "w": card_w, "h": 255, "bar_width": max(12, (card_w - 48) * ratio),
                              "label_lines": wrap_text(truncate_label(item.short_label or item.label, 20), 15)[:2]})
        else:
            for index, item in enumerate(spec.ratio_items):
                ratio = math.log1p(item.value) / math.log1p(maximum) if use_log_hint else item.value / maximum
                items.append({"obj": item, "x": 285, "y": 190 + index * 130, "w": 790, "h": 92,
                              "bar_width": max(18, 720 * ratio),
                              "label_lines": wrap_text(truncate_label(item.short_label or item.label, 20), 15)[:2]})
        return {"layout_items": items, "max_value": maximum, "use_log_hint": use_log_hint,
                "strategy": strategy, "canvas_width": width, "canvas_height": height}
