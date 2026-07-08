"""Fixed formula-and-unit-grid layout for the 20:2:1 example."""

from __future__ import annotations

from schemas import DiagramSpec
from utils.text_utils import render_text_block
from .components import (
    draw_annotation_band,
    draw_card_box,
    draw_curved_arrow,
    draw_formula_chain,
    draw_micro_callout,
    draw_panel_box,
)
from .layout_types import Box
from .layout_engine import InfographicLayoutEngine
from .scene_common import FixedScene, scene_base, scene_title, semantic_group, stage_class


class VideoRatioRenderer:
    def compose(self, spec: DiagramSpec) -> FixedScene:
        items = {item.id: item for item in spec.ratio_items}

        parts = scene_base(spec)
        parts.append(scene_title(spec, "RATIO EXPLAINER / PLATFORM SCALE"))

        layout = InfographicLayoutEngine().fixed_boxes("video_ratio")
        formula, ratio, summary = layout["formula"], layout["ratio"], layout["summary"]

        parts += [
            draw_panel_box(formula, "比例推导过程", "orange").svg,
            draw_panel_box(ratio, "20 : 2 : 1 单位块表示", "purple").svg,
            draw_panel_box(summary, "比例结论", "green").svg,
        ]

        # =========================
        # 左侧公式链：文字内容更完整
        # =========================
        f_boxes = [
            Box(f"formula_{index+1}", "card", 110, 228 + index * 122, 340, 94, 14, formula.id)
            for index in range(3)
        ]

        chain = draw_formula_chain(
            f_boxes,
            [
                ("Kuaishou", "设为 1 个基准单位，作为整体比较的起点"),
                ("TikTok", "TikTok = 2 × Kuaishou，因此对应 2 个单位"),
                ("YouTube", "YouTube = 10 × TikTok，所以进一步得到 20 个单位"),
            ],
            vertical=True,
        )
        parts.append(
            semantic_group(
                "formula_chain_target",
                chain.svg,
                "按乘法关系逐步推导三个平台的比例",
                stage_class("fade-in-up", 100),
            )
        )

        # =========================
        # 上方平台卡片：文字略丰富一点
        # =========================
        platform_data = [
            ("kuaishou", "Kuaishou", 1, "green"),
            ("tiktok", "TikTok", 2, "purple"),
            ("youtube", "YouTube", 20, "orange"),
        ]

        platform_boxes: list[Box] = []
        for index, (item_id, label, value, style) in enumerate(platform_data):
            box = Box(item_id, "card", 590 + index * 275, 215, 250, 125, 14, ratio.id, "ratio")
            platform_boxes.append(box)

            tooltip = (
                items.get(item_id).description
                if items.get(item_id)
                else f"{label} 对应的比例值为 {value}"
            )

            parts.append(
                draw_card_box(
                    box,
                    label,
                    f"对应基准值 = {value}",
                    style,
                    icon_kind="video",
                    badge=f"{value}×",
                    tooltip=tooltip,
                    css_class=stage_class("fade-in-up", (index + 1) * 100),
                ).svg
            )

        # =========================
        # 单位块网格：标签和数值说明更清楚
        # =========================
        rows = [
            ("Kuaishou（基准）", 1, 390, "#059669"),
            ("TikTok（2 倍）", 2, 460, "#7c3aed"),
            ("YouTube（20 倍）", 20, 530, "#dc2626"),
        ]

        for row_index, (label, count, y, color) in enumerate(rows):
            label_box = Box(
                f"unit_row_{row_index+1}_label",
                "text",
                600,
                y + 4,
                140,
                20,
                0,
                ratio.id,
                "unit-label",
            )
            value_box = Box(
                f"unit_row_{row_index+1}_value",
                "text",
                1210,
                y + 2,
                60,
                24,
                0,
                ratio.id,
                "unit-value",
            )

            parts.append(
                render_text_block(
                    label_box,
                    label,
                    13,
                    16,
                    1,
                    "start",
                    fill="#1A1A1A",
                    weight=750,
                )
            )

            for index in range(count):
                col, row = index % 10, index // 10
                parts.append(
                    f'<rect class="anim-bar-grow delay-{min(1000, (index+1)*100)}" '
                    f'data-component="highlight" '
                    f'x="{745 + col * 45}" y="{y + row * 29}" '
                    f'width="34" height="22" rx="3" fill="{color}" opacity=".82"/>'
                )

            parts.append(
                render_text_block(
                    value_box,
                    str(count),
                    18,
                    21,
                    1,
                    "middle",
                    fill=color,
                    weight=850,
                    css_class="editorial-title",
                )
            )

        # =========================
        # 图例文字：整体往右移，避免和箭头重合
        # =========================
        legend_box = Box(
            "ratio_grid_legend",
            "text",
            800,   # 原来 720，这里往右移
            608,
            420,
            34,
            0,
            ratio.id,
            "legend",
        )
        parts.append(
            render_text_block(
                legend_box,
                "每个方块代表 1 个 Kuaishou 基准单位；YouTube 采用 2×10 网格展示 20 个单位。",
                11,
                15,
                2,
                "start",
                fill="#5C5852",
            )
        )

        parts.append(draw_micro_callout(1080, 630, "□ = 1 个基准单位", width=190))
        parts.append(draw_curved_arrow("M440,560 C520,650 650,680 740,620", "", "dashed", connector_id="comparison_relation"))

        # =========================
        # 下方总结：整体往上调一点，避免碰到底框
        # =========================
        ratio_title = Box(
            "ratio_summary_title",
            "text",
            330,
            730,   # 继续上移
            840,
            40,
            0,
            summary.id,
            "summary-title",
        )

        ratio_note = Box(
            "ratio_summary_note",
            "text",
            335,
            776,   # 继续上移
            830,
            40,    # 高度加大，避免大字被挤
            0,
            summary.id,
            "summary-note",
        )

        parts.append(
            render_text_block(
                ratio_title,
                "YouTube : TikTok : Kuaishou = 20 : 2 : 1",
                30,   # 原来 28，稍微放大
                34,
                1,
                "middle",
                fill="#CD6F47",
                weight=850,
                css_class="editorial-title",
            )
        )

        parts.append(
            render_text_block(
                ratio_note,
                "TikTok 的数量是 Kuaishou 的 2 倍；YouTube 又是 TikTok 的 10 倍，因此最终可得到 YouTube = 20 × Kuaishou。",
                16,   # 原来 13，稍微放大
                19,
                2,
                "middle",
                fill="#5C5852",
            )
        )

        parts.append(
            draw_annotation_band(
                180,
                874,
                1140,
                "先设定 Kuaishou 为 1 个基准单位，再依次利用 TikTok 与 YouTube 的倍数关系，得到最终比例 20 : 2 : 1。",
                keyword="20 : 2 : 1",
            )
        )

        return FixedScene("".join(parts), scene_key="video_ratio", composition_type="comparison_infographic")