"""Fixed semantic-space report layout for the word embedding example."""

from __future__ import annotations

from schemas import DiagramSpec
from utils.geometry import place_cards_in_panel
from .components import (
    draw_annotation_band,
    draw_card_box,
    draw_curved_arrow,
    draw_embedding_space,
    draw_micro_callout,
    draw_panel_box,
)
from .layout_types import Box
from .layout_engine import InfographicLayoutEngine
from .scene_common import FixedScene, scene_base, scene_title, semantic_group, stage_class
from utils.text_utils import render_text_block


class WordEmbeddingRenderer:
    def compose(self, spec: DiagramSpec) -> FixedScene:
        blocks = {item.id: item for item in spec.concept_blocks}

        parts = scene_base(spec)
        parts.append(scene_title(spec, "WORD EMBEDDING / SEMANTIC SPACE"))

        layout = InfographicLayoutEngine().fixed_boxes("word_embedding")
        left, right, bottom = layout["concept"], layout["space"], layout["apps"]

        # 面板标题
        # 关键修改：左侧“从词语到向量表示”改为 orange
        for box, title, theme in [
            (left, "从词语到向量表示", "purple"),
            (right, "二维语义空间示意", "blue"),
            (bottom, "应用场景", "green"),
        ]:
            parts.append(draw_panel_box(box, title, theme).svg)

        # =========================
        # 左侧概念说明：文案更完整，卡片统一橙色
        # =========================
        raw_cards = place_cards_in_panel(left, 3, "vertical", 14, 52)

        concepts = [
            (
                "word_to_vector",
                "词语映射为向量",
                "每个词都可以表示为一组连续数值，从而进入可计算的向量空间。",
                "embedding",
            ),
            (
                "semantic_distance",
                "距离刻画相似性",
                "语义越接近的词，在向量空间中的距离通常越小，因此更容易聚集在一起。",
                "vector",
            ),
            (
                "vector_relation",
                "方向反映语义关系",
                "向量差异不仅表示相似程度，还可以编码性别、类别与主题之间的关系。",
                "layers",
            ),
        ]

        for index, (raw, (item_id, label, body, icon)) in enumerate(zip(raw_cards, concepts)):
            box = Box(item_id, "card", raw.x, raw.y, raw.w, raw.h, 14, left.id, "concept")
            tooltip = blocks.get(item_id).description if blocks.get(item_id) else body

            # 关键修改：左侧三个卡片全部统一为橙色
            parts.append(
                draw_card_box(
                    box,
                    label,
                    body,
                    "orange",
                    badge=str(index + 1),
                    icon_kind=icon,
                    tooltip=tooltip,
                    css_class=stage_class("fade-in-up", (index + 1) * 100),
                ).svg
            )

        # =========================
        # 右侧二维语义空间：重新调整坐标与标签方向，减少重合
        # =========================
        points = [
            # royal / gender analogy cluster
            ("king", 0.17, 0.20, "royal", "top-right"),
            ("queen", 0.34, 0.17, "royal", "top-right"),
            ("man", 0.18, 0.47, "royal", "bottom-right"),
            ("woman", 0.36, 0.43, "royal", "bottom-right"),

            # animal cluster
            ("cat", 0.66, 0.22, "animal", "top-right"),
            ("dog", 0.82, 0.34, "animal", "top-right"),

            # drink cluster
            ("coffee", 0.61, 0.68, "drink", "top-right"),
            ("tea", 0.82, 0.76, "drink", "bottom-right"),
        ]

        space_svg = draw_embedding_space(575, 190, 830, 385, points)

        parts.append(
            semantic_group(
                "semantic_points",
                space_svg,
                "相近语义在空间中形成局部簇，关系类比可以通过向量方向刻画",
                stage_class("fade-in-scale", 200, ""),
            )
        )

        # 关系箭头，避开点位和文字
        parts.append(
            draw_curved_arrow(
                "M705,410 C760,330 790,285 860,255",
                "",
                "relation",
                connector_id="semantic_relation",
            )
        )

        parts.append(
            draw_curved_arrow(
                "M1110,305 C1175,250 1275,262 1325,345",
                "",
                "dashed",
                connector_id="cluster_relation",
            )
        )

        # 说明标签
        relation_label = Box(
            "relation_cluster_label",
            "text",
            635,
            220,
            250,
            20,
            0,
            right.id,
            "cluster-label",
        )

        topic_label = Box(
            "topic_cluster_label",
            "text",
            1015,
            510,
            250,
            20,
            0,
            right.id,
            "cluster-label",
        )

        formula_box = Box(
            "vector_formula",
            "text",
            750,
            596,
            540,
            28,
            0,
            right.id,
            "formula-callout",
        )

        parts.append(
            render_text_block(
                relation_label,
                "关系类比簇：性别 / 身份关系",
                12,
                15,
                1,
                "start",
                fill="#5C5852",
                weight=800,
            )
        )

        parts.append(
            render_text_block(
                topic_label,
                "主题簇：动物与饮品",
                12,
                15,
                1,
                "start",
                fill="#5C5852",
                weight=800,
            )
        )

        parts.append(
            f'<g data-component="callout" class="anim-fade-soft">'
            f'<rect x="730" y="588" width="570" height="50" rx="9" '
            f'fill="#E5DFD2" stroke="#1A1A1A" stroke-width="1.1"/>'
            f'{render_text_block(formula_box, "king − man + woman ≈ queen（关系类比示例）", 15, 19, 1, "middle", fill="#CD6F47", weight=800)}'
            f'</g>'
        )

        parts.append(
            draw_micro_callout(
                600,
                650,
                "空间距离越近，通常表示词语在含义或使用场景上越相似。",
                width=290,
            )
        )

        # =========================
        # 下方应用场景：文案更具体，四个小类顶部横线统一橙色
        # =========================
        app_raw = place_cards_in_panel(bottom, 4, "horizontal", 18, 52)

        apps = [
            ("文本分类", "用于情感分析、主题识别等分类任务"),
            ("语义检索", "用于查找语义相近的文档或句子"),
            ("智能问答", "用于匹配问题与候选答案之间的语义相关性"),
            ("内容推荐", "用于发现兴趣相近的内容与用户偏好"),
        ]

        app_parts = []

        for index, (raw, (label, body)) in enumerate(zip(app_raw, apps)):
            box = Box(
                f"app_{index + 1}",
                "card",
                raw.x,
                766,
                raw.w,
                84,
                12,
                bottom.id,
            )

            # 关键修改：应用场景四个卡片全部统一为橙色
            app_parts.append(
                draw_card_box(
                    box,
                    label,
                    body,
                    "orange",
                    css_class="anim-fade-soft hover-highlight transition-smooth",
                ).svg
            )

        downstream = blocks.get("downstream_tasks")

        parts.append(
            semantic_group(
                "downstream_tasks",
                "".join(app_parts),
                downstream.description if downstream else "词向量可作为多类自然语言处理任务的基础表示",
                stage_class("fade-in-up", 500),
                "concept",
            )
        )

        parts.append(
            draw_annotation_band(
                160,
                874,
                1180,
                "词向量把原本离散的词语映射到连续空间，使相似含义拥有相近位置，也使语义关系可以通过向量运算加以表达。",
                keyword="语义距离",
            )
        )

        return FixedScene(
            "".join(parts),
            scene_key="word_embedding",
            composition_type="semantic_space",
        )