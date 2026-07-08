"""Fixed alternating timeline for the SYSU history example."""

from __future__ import annotations

from schemas import DiagramSpec
from .components import (
    draw_annotation_band,
    draw_campus_icon,
    draw_micro_callout,
    draw_panel_box,
    draw_timeline_event_card,
)
from .layout_types import Box
from .layout_engine import InfographicLayoutEngine
from .scene_common import FixedScene, scene_base, scene_title, semantic_group, stage_class
from utils.text_utils import render_text_block


class SYSUHistoryRenderer:
    def compose(self, spec: DiagramSpec) -> FixedScene:
        parts = scene_base(spec)
        parts.append(scene_title(spec, "SYSU HISTORY / DEVELOPMENT TIMELINE"))

        layout = InfographicLayoutEngine().fixed_boxes("sysu_history")
        timeline, keywords, campus = layout["timeline"], layout["keywords"], layout["campus"]

        ORANGE = "#CD6F47"
        DARK = "#1A1A1A"
        MUTED = "#5C5852"
        CREAM = "#EFEAE0"
        SOFT_ORANGE = "#F7E2D5"

        parts += [
            draw_panel_box(timeline, "中山大学发展历程", "orange").svg,
            draw_panel_box(campus, "校园精神与教育传统", "gray").svg,
            draw_panel_box(keywords, "发展关键词", "orange").svg,
        ]

        line_y = 430

        parts.append(
            f'<path id="timeline_path" class="edge-line anim-path-draw" '
            f'pathLength="1" data-component="connector" data-curved="true" '
            f'd="M110,{line_y} C430,{line_y - 8} 1070,{line_y + 8} 1390,{line_y}" '
            f'stroke="{DARK}" stroke-width="2" stroke-linecap="round" fill="none"/>'
        )

        events = spec.timeline_events[:5]
        count = max(1, len(events))
        centers = [205 + index * (1090 / max(1, count - 1)) for index in range(count)]

        fallback_labels = [
            "创办起点",
            "办学发展",
            "院系调整",
            "综合建设",
            "面向未来",
        ]

        fallback_descriptions = [
            "以现代大学理念开启办学历程，为后续学科发展奠定基础。",
            "人才培养、学科建设与科研体系逐步完善，学校影响力持续扩大。",
            "院系与办学资源不断整合，综合性大学格局进一步形成。",
            "多学科协同发展，教学科研平台与社会服务能力持续提升。",
            "面向高水平研究型大学建设，推动多校区协同与开放创新。",
        ]

        for index, (event, cx) in enumerate(zip(events, centers)):
            top = index % 2 == 0
            y = 190 if top else 500

            box = Box(event.id, "card", cx - 125, y, 250, 140, 16, timeline.id, "event")

            event_label = event.label.strip() if event.label else fallback_labels[index]
            event_desc = event.description.strip() if event.description else fallback_descriptions[index]

            if len(event_label) <= 3:
                event_label = fallback_labels[index]

            if len(event_desc) <= 12:
                event_desc = fallback_descriptions[index]

            parts.append(
                draw_timeline_event_card(
                    box,
                    event.year,
                    event_label,
                    event_desc,
                    badge=f"{index + 1:02d}",
                    tooltip=event_desc,
                    css_class=stage_class("fade-in-up", min(700, (index + 1) * 100)),
                ).svg
            )

            card_anchor_y = box.bottom if top else box.y

            parts.append(
                f'<path class="anim-line-grow" data-grow-axis="y" '
                f'd="M{cx:.1f},{card_anchor_y:.1f} V{line_y}" '
                f'stroke="{MUTED}" stroke-width="1.6" stroke-dasharray="5 5"/>'
            )

            parts.append(
                f'<g class="anim-fade-soft delay-{min(700, (index + 1) * 100)}">'
                f'<circle cx="{cx:.1f}" cy="{line_y}" r="10" fill="{ORANGE}" '
                f'stroke="{ORANGE}" stroke-width="3"/>'
                f'<circle cx="{cx:.1f}" cy="{line_y}" r="4.2" fill="{CREAM}"/>'
                f'</g>'
            )

        # =========================
        # 校园精神与教育传统
        # =========================
        # 关键修改 1：左侧房子图标整体下移
        campus_box = Box(
            "campus_icon_box",
            "illustration",
            98,
            748,
            150,
            110,
            0,
            campus.id,
            "campus-icon",
        )

        # 关键修改 2：右侧文字整体上移
        campus_title = Box(
            "campus_note_title",
            "text",
            300,
            724,
            520,
            22,
            0,
            campus.id,
            "campus-note",
        )

        campus_note = Box(
            "campus_note_body",
            "text",
            300,
            756,
            560,
            48,
            0,
            campus.id,
            "campus-note",
        )

        parts.append(
            semantic_group(
                "campus_illustration",
                draw_campus_icon(105, 790, 0.72),
                css_class="anim-fade-soft",
                box=campus_box,
            ).replace(
                '<g id="campus_illustration"',
                '<g opacity=".52" id="campus_illustration"',
            )
        )

        parts.append(
            render_text_block(
                campus_title,
                "校训精神延续于人才培养之中",
                18,
                19,
                1,
                "start",
                fill=DARK,
                weight=750,
            )
        )

        parts.append(
            render_text_block(
                campus_note,
                "以“博学、审问、慎思、明辨、笃行”为精神底色，强调扎实治学、独立思考、服务社会与面向未来的大学责任。",
                14,
                16,
                3,
                "start",
                fill=MUTED,
            )
        )

        # =========================
        # 发展关键词
        # =========================
        def draw_keyword_badge(x: float, y: float, text: str) -> str:
            badge_w = 150
            badge_h = 30
            rx = 15
            text_x = x + badge_w / 2
            text_y = y + 20

            return (
                f'<g class="hover-highlight" data-component="keyword-badge">'
                f'<rect x="{x}" y="{y}" width="{badge_w}" height="{badge_h}" rx="{rx}" '
                f'fill="{SOFT_ORANGE}" stroke="{ORANGE}" stroke-width="1.6"/>'
                f'<text x="{text_x}" y="{text_y}" text-anchor="middle" '
                f'font-size="13" font-weight="750" fill="{ORANGE}" '
                f'font-family="Inter, Noto Sans SC, Microsoft YaHei, sans-serif">{text}</text>'
                f'</g>'
            )

        keyword_items = [
            "历史传承",
            "学科建设",
            "开放办学",
            "湾区发展",
        ]

        keyword_positions = [
            (975, 758),
            (1160, 758),
            (975, 802),
            (1160, 802),
        ]

        for index, (word, (x, y)) in enumerate(zip(keyword_items, keyword_positions)):
            parts.append(
                semantic_group(
                    f"keyword_{index + 1}",
                    draw_keyword_badge(x, y, word),
                    css_class="hover-highlight",
                )
            )

        parts.append(
            f'<path class="anim-line-grow" d="M975,845 H1310" '
            f'stroke="{ORANGE}" stroke-width="1.8"/>'
        )

        parts.append(
            draw_annotation_band(
                180,
                874,
                1140,
                "本图以代表性阶段概括中山大学的发展过程，重点呈现创办传统、学科建设、资源整合与面向未来发展的关系。",
                keyword="发展脉络",
            )
        )

        return FixedScene(
            "".join(parts),
            scene_key="sysu_history",
            composition_type="campus_timeline",
        )