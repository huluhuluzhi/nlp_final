"""Fixed curved story-path layout for the coffee production chain."""

from __future__ import annotations

from schemas import DiagramSpec
from .components import (
    draw_annotation_band,
    draw_arrow_between,
    draw_card_box,
    draw_coffee_stage_icon,
    draw_micro_callout,
    draw_panel_box,
)
from .layout_types import Box
from .layout_engine import InfographicLayoutEngine
from .scene_common import FixedScene, scene_base, scene_title, semantic_group, stage_class
from utils.text_utils import render_text_block


class CoffeeChainRenderer:
    def compose(self, spec: DiagramSpec) -> FixedScene:
        nodes = {item.id: item for item in spec.nodes}

        parts = scene_base(spec)
        parts.append(scene_title(spec, "COFFEE CHAIN / FROM ORIGIN TO CUP"))

        layout = InfographicLayoutEngine().fixed_boxes("coffee_chain")
        journey, flavor, result = layout["journey"], layout["flavor"], layout["result"]

        parts += [
            draw_panel_box(journey, "咖啡生产链路", "orange").svg,
            draw_panel_box(flavor, "风味形成机制", "green").svg,
            draw_panel_box(result, "杯中风味呈现", "blue").svg,
        ]

        # =========================
        # 可调参数区域
        # =========================
        STAGE_Y_OFFSET = 28          # 主流程卡片整体下移距离
        ICON_Y_IN_CARD = 40          # 图标相对卡片顶部的位置
        CALLOUT_Y = 430              # 两个注释气泡统一高度
        CUP_LABEL_DX = 13            # 杯子文字整体右移
        CUP_LABEL_DY = 14            # 杯子文字整体下移

        stage_boxes = layout["stages"]

        # 主流程文案：控制在 6~9 个字左右，避免卡片内部换行过乱
        data = [
            ("planting", "种植", "plant", "气候土壤奠基"),
            ("picking", "采摘", "cherry", "成熟度决定甜感"),
            ("roasting", "烘焙", "roast", "热反应释放香气"),
            ("grinding", "研磨", "grind", "颗粒度控制萃取"),
            ("brewing", "冲煮", "brew", "水温时间平衡风味"),
        ]

        boxes: list[Box] = []

        for index, (raw_box, (item_id, label, kind, body)) in enumerate(zip(stage_boxes, data)):
            # 关键修改：统一整体下移，但不要访问 raw_box.kind / raw_box.css_class
            box = Box(
                raw_box.id,
                "card",
                raw_box.x,
                raw_box.y + STAGE_Y_OFFSET,
                raw_box.w,
                raw_box.h,
                10,
                journey.id,
            )

            boxes.append(box)

            tooltip = nodes.get(item_id).description if nodes.get(item_id) else body

            card = draw_card_box(
                box,
                label,
                body,
                "orange",
                badge=str(index + 1),
                icon_kind=None,
                tooltip=tooltip,
                css_class=stage_class("fade-in-up", min(700, (index + 1) * 100)),
                reserve_icon_space=True,
            )
            parts.append(card.svg)

            icon_cx = box.x + box.w / 2
            icon_cy = box.y + ICON_Y_IN_CARD

            icon_box = Box(
                f"{item_id}_icon",
                "icon",
                icon_cx - 21,
                icon_cy - 21,
                42,
                42,
                0,
                item_id,
                "icon",
            )

            parts.append(
                semantic_group(
                    icon_box.id,
                    draw_coffee_stage_icon(icon_cx, icon_cy, kind, 0.45),
                    css_class="anim-fade-soft",
                    box=icon_box,
                )
            )

        for index in range(len(boxes) - 1):
            edge_id = f"edge_{data[index][0]}_{data[index + 1][0]}"
            animation = "anim-path-draw" if index in (0, 3) else "anim-dash-flow"

            parts.append(
                draw_arrow_between(
                    boxes[index],
                    boxes[index + 1],
                    "right",
                    "left",
                    "curved",
                    arrow_id=edge_id,
                    css_class=animation,
                ).svg
            )

        # 风味形成层文案：比原来更完整，但仍然保持卡片可读性
        factors = [
            ("产地环境", "影响酸质与风味底色"),
            ("果实成熟", "决定甜感与干净度"),
            ("烘焙程度", "塑造焦糖与坚果香"),
            ("研磨粒径", "控制萃取速度"),
            ("冲煮参数", "平衡浓度与余韵"),
        ]

        # 关键修改：这一排根据 flavor 面板宽度自动居中
        factor_w = 154
        factor_h = 82
        factor_y = flavor.y + 72
        factor_gap = (flavor.w - factor_w * len(factors)) / (len(factors) + 1)

        for index, (label, body) in enumerate(factors):
            factor_x = flavor.x + factor_gap + index * (factor_w + factor_gap)

            box = Box(
                f"flavor_{index + 1}",
                "card",
                factor_x,
                factor_y,
                factor_w,
                factor_h,
                10,
                flavor.id,
            )

            # 关键修改：统一绿色主题，避免“成熟 / 影响甜感”颜色不一致
            parts.append(
                draw_card_box(
                    box,
                    label,
                    body,
                    "green",
                    css_class="hover-highlight transition-smooth",
                ).svg
            )

        # 关键修改：两个 callout 统一到同一高度
        parts.append(draw_micro_callout(375, CALLOUT_Y, "成熟度提升甜感与圆润度", width=190))
        parts.append(draw_micro_callout(950, CALLOUT_Y, "烘焙反应发展香气层次", width=190))

        # 终点杯子区域
        cup_cx = 1230
        cup_cy = 720

        cup = semantic_group(
            "final_cup",
            draw_coffee_stage_icon(cup_cx, cup_cy, "brew", 0.85),
            "最终杯中风味由前序环节共同决定",
            "anim-stroke-focus",
        )
        parts.append(cup)

        parts.append(
            '<path class="anim-steam-rise" d="M1202,704 Q1192,688 1204,674" '
            'fill="none" stroke="#5C5852" stroke-width="1.6"/>'
            '<path class="anim-steam-rise delay-700" d="M1220,701 Q1210,685 1224,671" '
            'fill="none" stroke="#5C5852" stroke-width="1.6"/>'
        )

        # 关键修改：杯子文字往下、微微往右，并围绕杯子中心重新居中
        cup_label_w = 220
        cup_label = Box(
            "final_cup_label",
            "text",
            cup_cx - cup_label_w / 2 + CUP_LABEL_DX,
            772 + CUP_LABEL_DY,
            cup_label_w,
            24,
            0,
            result.id,
            "cup-label",
        )

        parts.append(
            render_text_block(
                cup_label,
                "最终风味呈现",
                15,
                19,
                1,
                "middle",
                fill="#CD6F47",
                weight=800,
            )
        )

        parts.append(
            draw_annotation_band(
                180,
                852,
                1140,
                "从产地环境、果实成熟度到烘焙、研磨与冲煮参数，咖啡风味在连续工艺中逐步形成。",
                keyword="FROM ORIGIN TO CUP",
            )
        )

        return FixedScene(
            "".join(parts),
            scene_key="coffee_chain",
            composition_type="story_map",
        )