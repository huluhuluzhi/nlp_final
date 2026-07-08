"""Fixed 1500×950 report layout for the LLM principle example."""

from __future__ import annotations

from schemas import DiagramSpec
from utils.geometry import place_cards_in_panel
from .components import (
    draw_annotation_band, draw_arrow_between, draw_badge, draw_card_box, draw_micro_callout, draw_panel_box,
    draw_probability_bars, draw_token_blocks, draw_transformer_stack,
)
from .layout_types import Box
from .layout_engine import InfographicLayoutEngine
from .scene_common import FixedScene, scene_base, scene_title, semantic_group, stage_class


class LLMPrincipleRenderer:
    def compose(self, spec: DiagramSpec) -> FixedScene:
        blocks = {item.id: item for item in spec.concept_blocks}
        parts = scene_base(spec)
        parts.append(scene_title(spec, "LANGUAGE MODEL / NEXT TOKEN"))
        layout = InfographicLayoutEngine().fixed_boxes("llm_principle")
        panels = [layout["input"], layout["model"], layout["probability"], layout["feedback"]]
        for box, title, theme in zip(
            panels,
            ["输入与 Tokenization", "Embedding 与 Transformer", "Next-token Probability", "自回归生成循环"],
            ["blue", "purple", "orange", "pink"],
        ):
            parts.append(draw_panel_box(box, title, theme).svg)

        # Strictly aligned peer cards inside the three top panels.
        a_cards = place_cards_in_panel(panels[0], 2, "horizontal", 16, 52)
        b_cards = place_cards_in_panel(panels[1], 2, "horizontal", 16, 52)
        c_cards = place_cards_in_panel(panels[2], 2, "vertical", 12, 52)
        a_cards = [Box("text_input", "card", b.x, b.y, b.w, b.h, 14, panels[0].id) if i == 0
                   else Box("tokenization", "card", b.x, b.y, b.w, b.h, 14, panels[0].id)
                   for i, b in enumerate(a_cards)]
        b_cards = [Box("embedding", "card", b.x, b.y, b.w, b.h, 14, panels[1].id) if i == 0
                   else Box("transformer_layers", "card", b.x, b.y, b.w, b.h, 14, panels[1].id)
                   for i, b in enumerate(b_cards)]
        c_cards = [Box("next_token", "card", b.x, b.y, b.w, b.h, 14, panels[2].id) if i == 0
                   else Box("generated_output", "card", b.x, b.y, b.w, b.h, 14, panels[2].id)
                   for i, b in enumerate(c_cards)]
        c_cards = [
            Box("next_token", "card", 1060, 200, 360, 150, 14, panels[2].id),
            Box("generated_output", "card", 1060, 365, 360, 45, 12, panels[2].id),
        ]

        cards = [
            (a_cards[0], "用户输入", "自然语言上下文", "input", "blue", "text_input"),
            (a_cards[1], "Tokenization", "切分为离散 token", "token", "blue", "tokenization"),
            (b_cards[0], "Embedding", "映射为连续向量", "embedding", "purple", "embedding"),
            (b_cards[1], "Transformer", "注意力融合上下文", None, "purple", "transformer_layers"),
            (c_cards[0], "候选词分布", "", None, "orange", "next_token"),
            (c_cards[1], "生成输出：追加到上下文", "", None, "green", "generated_output"),
        ]
        for index, (box, label, body, icon, style, item_id) in enumerate(cards):
            box = Box(box.id, box.type, box.x, box.y, box.w, box.h, box.padding, box.parent_id, "concept")
            tooltip = blocks.get(item_id).description if blocks.get(item_id) else body
            card = draw_card_box(box, label, body, style, icon_kind=icon, tooltip=tooltip,
                                 css_class=stage_class("fade-in-up", min(700, (index+1)*100)))
            parts.append(card.svg)
        # Extra explanatory illustrations stay inside their cards.
        parts.append(semantic_group("token_blocks_art", draw_token_blocks(275, 345, ["春天", "校园"]), css_class="anim-fade-soft delay-300"))
        parts.append(semantic_group("transformer_stack_art", draw_transformer_stack(766, 334, 4), css_class="anim-fade-soft"))
        parts.append(semantic_group("probability_bars_art", draw_probability_bars(1090, 250, [("校园", .66), ("花园", .21), ("天空", .09)], 260), css_class="anim-fade-soft"))

        parts.append(draw_arrow_between(panels[0], panels[1], "right", "left", "straight", arrow_id="flow_input_model").svg)
        parts.append(draw_arrow_between(panels[1], panels[2], "right", "left", "straight", arrow_id="flow_model_probability").svg)

        feedback_cards = place_cards_in_panel(panels[3], 4, "horizontal", 18, 52)
        labels = [("已有上下文", "读取序列"), ("预测 token", "得到概率"), ("追加文本", "扩展上下文"), ("继续生成", "直到完成")]
        fixed_feedback: list[Box] = []
        for index, (raw, (label, body)) in enumerate(zip(feedback_cards, labels)):
            box = Box(f"feedback_step_{index+1}", "card", raw.x, raw.y, raw.w, raw.h-28, 14, panels[3].id)
            fixed_feedback.append(box)
            parts.append(draw_card_box(box, label, body, "pink", badge=str(index+1),
                                       css_class=stage_class("fade-in", (index+1)*100, "hover-highlight")).svg)
            if index:
                parts.append(draw_arrow_between(fixed_feedback[index-1], box, "right", "left", "straight",
                                                arrow_id=f"feedback_forward_{index}").svg)
        parts.append(draw_arrow_between(fixed_feedback[-1], fixed_feedback[0], "bottom", "bottom",
                                        "dashed_feedback", arrow_id="autoregressive_loop").svg)
        parts.append(draw_badge(1080, 728, "预测下一个 token", "#CD6F47"))
        parts.append(draw_micro_callout(250, 782, "输出会重新进入上下文", width=210))

        summary = layout["summary"]
        parts.append(draw_annotation_band(
            summary.x, summary.y+7, summary.w,
            "大语言模型并不是一次写完整答案，而是基于上下文逐步预测下一个 token。",
            keyword="NEXT TOKEN",
        ))
        return FixedScene("".join(parts), scene_key="llm_principle", composition_type="multi_panel")
