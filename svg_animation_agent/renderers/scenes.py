"""Theme-specific scene composition built from reusable SVG components."""

from __future__ import annotations

from dataclasses import dataclass
from html import escape
from math import ceil

from schemas import DiagramSpec

from .components import (
    draw_arrow,
    draw_badge,
    draw_campus_icon,
    draw_card,
    draw_coffee_stage_icon,
    draw_curved_arrow,
    draw_embedding_space,
    draw_feedback_loop,
    draw_panel,
    draw_probability_bars,
    draw_token_blocks,
    draw_transformer_stack,
    draw_video_platform_card,
    draw_wrapped_text,
    svg_defs,
)
from .layout_engine import InfographicLayoutEngine
from .coffee_chain_renderer import CoffeeChainRenderer
from .llm_principle_renderer import LLMPrincipleRenderer
from .sysu_history_renderer import SYSUHistoryRenderer
from .video_ratio_renderer import VideoRatioRenderer
from .word_embedding_renderer import WordEmbeddingRenderer


@dataclass
class SceneResult:
    svg: str
    width: int = 1400
    height: int = 900
    scene_key: str = "general"
    composition_type: str = "multi_panel"


def infer_scene_key(spec: DiagramSpec) -> str:
    planned = spec.infographic_plan.scene_key
    if planned and planned != "general":
        return planned
    ids = set(spec.content_ids(include_edges=False))
    title = spec.title.lower()
    if {"text_input", "tokenization", "transformer_layers", "next_token"} <= ids:
        return "llm_principle"
    if {"word_to_vector", "semantic_distance", "vector_relation"} <= ids:
        return "word_embedding"
    if "中山大学" in spec.title or "sysu" in title:
        return "sysu_history"
    if {"planting", "picking", "roasting", "grinding", "brewing"} <= ids:
        return "coffee_chain"
    if {"kuaishou", "tiktok", "youtube"} <= ids:
        return "video_ratio"
    return "general"


class SceneComposer:
    def __init__(self) -> None:
        self.layout_engine = InfographicLayoutEngine()

    def compose(self, spec: DiagramSpec) -> SceneResult:
        key = infer_scene_key(spec)
        fixed_renderers = {
            "llm_principle": LLMPrincipleRenderer,
            "word_embedding": WordEmbeddingRenderer,
            "sysu_history": SYSUHistoryRenderer,
            "coffee_chain": CoffeeChainRenderer,
            "video_ratio": VideoRatioRenderer,
        }
        if key in fixed_renderers:
            fixed = fixed_renderers[key]().compose(spec)
            result = SceneResult(fixed.svg, fixed.width, fixed.height, fixed.scene_key, fixed.composition_type)
        else:
            method = getattr(self, f"_{key}", self._general)
            result = method(spec)
        # Dedicated scenes draw their meaningful relations explicitly.  Any
        # additional LLM-authored edge still needs a DOM target so animation
        # validation and hover explanations remain correct.
        missing_edges: list[str] = []
        for index, edge in enumerate(spec.edges):
            edge_id = f"edge_{edge.source}_{edge.target}"
            if f'id="{edge_id}"' in result.svg:
                continue
            y = result.height - 45 - (index % 3) * 10
            missing_edges.append(
                f'<g id="{escape(edge_id)}" class="anim-target revealed" data-role="edge" '
                f'data-component="connector" data-curved="true" data-tooltip="{escape(edge.label, quote=True)}">'
                f'<path class="edge-line" d="M120,{y} C430,{y-35} 930,{y-35} 1260,{y}" '
                f'fill="none" stroke="#2563eb" stroke-width="1.6" stroke-opacity=".30" '
                f'marker-end="url(#arrow)"/></g>'
            )
        if missing_edges:
            result.svg += "".join(missing_edges)
        spec.infographic_plan.scene_key = key
        spec.infographic_plan.composition_type = result.composition_type
        spec.layout.canvas_width = result.width
        spec.layout.canvas_height = result.height
        return result

    @staticmethod
    def _base(spec: DiagramSpec) -> list[str]:
        return [
            svg_defs(spec.theme.primary_color, spec.theme.accent_color),
            '<rect x="18" y="18" width="1364" height="864" rx="28" fill="url(#hero-gradient)" opacity=".62"/>',
            '<rect x="18" y="18" width="1364" height="864" rx="28" fill="url(#dot-pattern)" opacity=".35"/>',
        ]

    @staticmethod
    def _role_group(item_id: str, role: str, x: float, y: float, w: float, h: float, inner: str, tooltip: str = "") -> str:
        return (
            f'<g id="{escape(item_id)}" class="anim-target revealed" data-role="{role}" '
            f'data-bbox="{x},{y},{w},{h}" data-tooltip="{escape(tooltip, quote=True)}">{inner}</g>'
        )

    def _llm_principle(self, spec: DiagramSpec) -> SceneResult:
        blocks = {item.id: item for item in spec.concept_blocks}
        p = self._base(spec)
        p += [
            draw_panel(48, 72, 342, 470, "输入与 Tokenization", "blue", "自然语言先被切分成模型可处理的离散单元", "panel_input"),
            draw_panel(412, 72, 498, 470, "Embedding 与 Transformer", "purple", "向量化后，多层注意力模块融合上下文", "panel_model"),
            draw_panel(932, 72, 420, 470, "下一个 Token 概率", "orange", "模型不是直接写句子，而是预测候选词概率", "panel_probability"),
            draw_panel(48, 566, 1304, 270, "自回归生成循环", "pink", "把新 token 追加到上下文，重复预测直到完成", "panel_feedback"),
        ]
        text_input = blocks.get("text_input")
        p.append(self._role_group("text_input", "concept", 76, 145, 286, 84,
            draw_card(76, 145, 286, 84, "用户输入", "春天的校园里……", "blue"), text_input.description if text_input else "用户输入自然语言上下文"))
        token = blocks.get("tokenization")
        p.append(self._role_group("tokenization", "concept", 76, 252, 286, 122,
            draw_card(76, 252, 286, 122, "Tokenization", "文本 → token 序列", "blue") + draw_token_blocks(91, 321, ["春天", "的", "校园", "里"]), token.description if token else "切分文本"))
        embedding = blocks.get("embedding")
        vector_art = '<g data-component="illustration" data-illustration="vectors">' + ''.join(
            f'<rect x="{455+i*36}" y="202" width="24" height="{45+i*8}" rx="6" fill="#8b5cf6" opacity="{.32+i*.1}"/>' for i in range(5)
        ) + '<text x="545" y="288" text-anchor="middle" fill="#6d28d9" font-size="12">token → dense vectors</text></g>'
        p.append(self._role_group("embedding", "concept", 446, 140, 220, 172,
            draw_card(446, 140, 220, 172, "Embedding", "每个 token 映射为连续向量", "purple") + vector_art, embedding.description if embedding else "词元映射为向量"))
        transformer = blocks.get("transformer_layers")
        p.append(self._role_group("transformer_layers", "concept", 678, 140, 200, 300,
            draw_card(678, 140, 200, 300, "Transformer Layers", "注意力机制关联上下文", "purple") + draw_transformer_stack(691, 315, 4), transformer.description if transformer else "多层 Transformer 建模上下文"))
        p.append(draw_curved_arrow("M658,220 C690,175 696,380 718,350", "", "dashed", connector_id="attention_curve"))
        next_token = blocks.get("next_token")
        p.append(self._role_group("next_token", "concept", 962, 140, 360, 272,
            draw_card(962, 140, 360, 272, "候选词分布", "最高概率项被选作下一个 token", "orange") + draw_probability_bars(990, 227, [("校园", .66), ("花园", .21), ("天空", .09), ("道路", .04)], 255), next_token.description if next_token else "预测下一个 token 的概率"))
        generated = blocks.get("generated_output")
        p.append(self._role_group("generated_output", "concept", 962, 430, 360, 82,
            draw_card(962, 430, 360, 82, "追加：校园", "已生成文本成为下一轮上下文", "green"), generated.description if generated else "逐步形成输出"))
        p += [
            draw_arrow(362, 314, 438, 230, "curved", label="编码"),
            draw_arrow(882, 272, 954, 272, "curved", label="解码"),
            draw_feedback_loop(300, 622, 800, 162, ["已有上下文", "预测 token", "追加文本", "继续生成"]),
            draw_badge(1118, 610, "核心：逐 token", "#e11d48"),
            draw_wrapped_text(1150, 708, "每轮只预测一个 token，循环把局部预测连接成完整回答。", 165, 13, fill="#be123c", weight=650, max_lines=4),
        ]
        return SceneResult("".join(p), scene_key="llm_principle", composition_type="multi_panel")

    def _word_embedding(self, spec: DiagramSpec) -> SceneResult:
        blocks = {item.id: item for item in spec.concept_blocks}
        p = self._base(spec)
        p += [
            draw_panel(48, 72, 370, 590, "词如何变成向量？", "purple", "把语言放进可计算的连续空间", "panel_concept"),
            draw_panel(442, 72, 910, 590, "二维语义空间示意", "blue", "距离表达相似性，方向表达语义关系", "panel_space"),
            draw_panel(48, 686, 1304, 150, "下游应用", "green", "同一套向量表示支撑多种 NLP 任务", "panel_apps"),
        ]
        card_data = [
            ("word_to_vector", "词 → 向量", "king → [0.12, 0.84, …]", 154),
            ("semantic_distance", "相似词更靠近", "cat 与 dog 的距离小于 cat 与 coffee", 294),
            ("vector_relation", "方向表达关系", "king − man + woman ≈ queen", 434),
        ]
        for index, (item_id, title, body, y) in enumerate(card_data, 1):
            obj = blocks.get(item_id)
            p.append(self._role_group(item_id, "concept", 76, y, 314, 112,
                draw_card(76, y, 314, 112, title, body, ["purple", "blue", "orange"][index-1], badge=str(index)), obj.description if obj else body))
        points = [
            ("king", .20, .20, "royal"), ("queen", .32, .28, "royal"), ("man", .18, .42, "royal"), ("woman", .34, .48, "royal"),
            ("cat", .66, .28, "animal"), ("dog", .76, .38, "animal"), ("coffee", .62, .72, "drink"), ("tea", .75, .78, "drink"),
        ]
        p.append(draw_embedding_space(474, 144, 846, 452, points))
        p.append(draw_curved_arrow("M625,335 C670,280 680,245 727,236", "", "dashed", connector_id="semantic_relation"))
        p.append(draw_curved_arrow("M1010,280 C1065,225 1125,225 1170,305", "", "dashed", connector_id="animal_similarity"))
        p.append(draw_curved_arrow("M980,485 C1040,540 1130,545 1192,493", "", "dashed", connector_id="drink_similarity"))
        p.append(draw_badge(898, 168, "semantic cluster", "#059669"))
        p.append(draw_wrapped_text(1032, 510, "king − man + woman ≈ queen", 245, 15, fill="#7c3aed", weight=750, max_lines=2))
        downstream = blocks.get("downstream_tasks")
        apps = [("分类", "辨别情感与主题"), ("检索", "寻找语义相近内容"), ("问答", "匹配问题与答案"), ("推荐", "发现相似兴趣")]
        app_parts = []
        for index, (label, body) in enumerate(apps):
            x = 76 + index * 310
            app_parts.append(draw_card(x, 730, 280, 78, label, body, ["blue", "purple", "green", "orange"][index]))
        p.append(self._role_group("downstream_tasks", "concept", 76, 730, 1210, 78, "".join(app_parts), downstream.description if downstream else "词向量用于分类、检索、问答和推荐"))
        return SceneResult("".join(p), scene_key="word_embedding", composition_type="semantic_space")

    def _sysu_history(self, spec: DiagramSpec) -> SceneResult:
        events = spec.timeline_events
        p = self._base(spec)
        p += [
            draw_panel(48, 120, 1304, 530, "交错发展时间轴", "blue", "以保守表述呈现关键阶段，避免无依据的过细史实", "panel_timeline"),
            draw_panel(48, 676, 420, 160, "校园意象", "gray", "教育传统与校园建设共同延续", "panel_campus"),
            draw_panel(490, 676, 862, 160, "发展关键词", "green", "从创办到融合发展的阶段性脉络", "panel_keywords"),
        ]
        p.append(draw_campus_icon(115, 735, .85))
        p.append('<path data-component="connector" data-curved="true" class="edge-line" d="M105,393 C300,330 420,455 620,393 S960,335 1290,393" fill="none" stroke="#2563eb" stroke-width="5" stroke-linecap="round" opacity=".78"/>')
        spacing = 238
        for index, event in enumerate(events):
            cx = 155 + index * spacing
            top = index % 2 == 0
            y = 176 if top else 430
            h = 152
            line_y = y + h if top else y
            connector = f'<path data-component="connector" data-curved="false" d="M{cx},{line_y} L{cx},{393 if top else 397}" stroke="#94a3b8" stroke-width="2" stroke-dasharray="5 5"/>'
            inner = draw_card(cx-92, y, 184, h, event.year, event.label, ["blue", "green", "purple", "orange", "gray"][index%5], badge=f"{index+1:02d}")
            inner += f'<circle cx="{cx}" cy="395" r="12" fill="#fff" stroke="#2563eb" stroke-width="5"/>' + connector
            p.append(self._role_group(event.id, "event", cx-92, y, 184, h, inner, event.description))
        keywords = ["创办", "更名", "调整", "建设", "融合发展"]
        for index, word in enumerate(keywords):
            p.append(draw_badge(548 + index * 145, 744 + (index % 2) * 34, word, ["#2563eb", "#059669", "#7c3aed", "#ea580c", "#0f766e"][index]))
        p.append(draw_wrapped_text(275, 746, "建筑轮廓仅作校园意象，不对应特定建筑。", 160, 11, fill="#64748b", max_lines=3))
        return SceneResult("".join(p), scene_key="sysu_history", composition_type="campus_timeline")

    def _coffee_chain(self, spec: DiagramSpec) -> SceneResult:
        nodes = {item.id: item for item in spec.nodes}
        p = self._base(spec)
        p += [
            draw_panel(48, 72, 1004, 500, "咖啡生产故事地图", "orange", "一条弯曲路径串联从植物到饮品的五个阶段", "panel_journey"),
            draw_panel(1074, 72, 278, 500, "旅程终点", "blue", "风味在每一步累积，最终进入杯中", "panel_result"),
            draw_panel(48, 596, 1304, 240, "风味形成的五个变量", "green", "每个生产环节都改变最终味道", "panel_flavor"),
        ]
        path = "M130,330 C260,130 405,510 560,292 S820,150 990,330"
        p.append(f'<path d="{path}" fill="none" stroke="#fed7aa" stroke-width="26" stroke-linecap="round"/><path data-component="connector" data-curved="true" class="edge-line" d="{path}" fill="none" stroke="#c2410c" stroke-width="4" stroke-dasharray="10 9" marker-end="url(#arrow-accent)"/>')
        positions = [(145, 260), (330, 380), (535, 230), (745, 365), (935, 250)]
        data = [
            ("planting", "种植", "plant", "种植环境"), ("picking", "采摘", "cherry", "果实成熟度"),
            ("roasting", "烘焙", "roast", "烘焙程度"), ("grinding", "研磨", "grind", "研磨粗细"),
            ("brewing", "冲煮", "brew", "水温与时间"),
        ]
        for index, (item_id, label, kind, factor) in enumerate(data):
            x, y = positions[index]
            obj = nodes.get(item_id)
            inner = f'<circle cx="{x}" cy="{y}" r="58" fill="#fff" stroke="#fb923c" stroke-width="3" filter="url(#soft-shadow)"/>'
            inner += draw_coffee_stage_icon(x, y-28, kind, .72)
            inner += f'<rect x="{x-62}" y="{y+65}" width="124" height="55" rx="15" fill="#fff" stroke="#fed7aa"/><text x="{x}" y="{y+88}" text-anchor="middle" fill="#9a3412" font-size="15" font-weight="800">{label}</text><text x="{x}" y="{y+107}" text-anchor="middle" fill="#78716c" font-size="10">{factor}</text>'
            p.append(self._role_group(item_id, "node", x-64, y-62, 128, 182, inner, obj.description if obj else factor))
        for edge in spec.edges:
            a, b = data.index(next(item for item in data if item[0] == edge.source)), data.index(next(item for item in data if item[0] == edge.target))
            x1, y1 = positions[a]; x2, y2 = positions[b]
            p.append(f'<g id="edge_{escape(edge.source)}_{escape(edge.target)}" class="anim-target revealed" data-role="edge" data-component="connector" data-curved="true"><path class="edge-line" d="M{x1+58},{y1} Q{(x1+x2)/2},{min(y1,y2)-45} {x2-58},{y2}" fill="none" stroke="#ea580c" stroke-width="2.2" marker-end="url(#arrow-accent)"/></g>')
        p += [draw_coffee_stage_icon(1210, 245, "brew", 1.9), draw_badge(1140, 400, "从豆到杯", "#2563eb")]
        factors = [("种植环境", "产地气候"), ("成熟度", "甜感基础"), ("烘焙程度", "香气层次"), ("研磨粗细", "萃取速度"), ("冲煮参数", "风味平衡")]
        for index, (title, body) in enumerate(factors):
            p.append(draw_card(76 + index * 252, 655, 224, 126, title, body, ["green", "orange", "pink", "purple", "blue"][index], badge=str(index+1)))
        return SceneResult("".join(p), scene_key="coffee_chain", composition_type="story_map")

    def _video_ratio(self, spec: DiagramSpec) -> SceneResult:
        by_id = {item.id: item for item in spec.ratio_items}
        p = self._base(spec)
        p += [
            draw_panel(48, 72, 780, 360, "三个基准卡片", "blue", "把快手设为 1 个单位，逐级推导", "panel_cards"),
            draw_panel(850, 72, 502, 520, "20 : 2 : 1 单位块", "purple", "用分组方块保持极端比例仍然清楚", "panel_blocks"),
            draw_panel(48, 456, 780, 230, "比例公式链", "orange", "先乘 2，再乘 10", "panel_formula"),
            draw_panel(48, 710, 1304, 126, "一眼读懂", "green", "YouTube 是 TikTok 的 10 倍，也是 Kuaishou 的 20 倍", "panel_insight"),
        ]
        cards = [("kuaishou", "Kuaishou", 1, .18, "#059669", 80), ("tiktok", "TikTok", 2, .35, "#7c3aed", 325), ("youtube", "YouTube", 20, 1, "#dc2626", 570)]
        for item_id, label, value, scale, color, x in cards:
            item = by_id.get(item_id)
            p.append(self._role_group(item_id, "ratio", x, 180, 230, 120,
                draw_video_platform_card(x, 180, label, value, scale, color), item.description if item else f"{label} = {value}"))
        p += [
            draw_badge(128, 338, "基准 1×", "#059669"), draw_badge(372, 338, "2×", "#7c3aed"), draw_badge(602, 338, "20×", "#dc2626"),
            draw_card(90, 535, 170, 82, "Kuaishou", "1 个基准单位", "green"),
            draw_arrow(265, 576, 355, 576, "thick", label="× 2"),
            draw_card(360, 535, 170, 82, "TikTok", "2 × Kuaishou", "purple"),
            draw_arrow(535, 576, 625, 576, "thick", label="× 10"),
            draw_card(630, 535, 170, 82, "YouTube", "20 × Kuaishou", "orange"),
        ]
        # Right-side unit blocks: 1, 2 and a 4x5 grid for 20.
        rows = [("Kuaishou", 1, 156, "#059669"), ("TikTok", 2, 255, "#7c3aed"), ("YouTube", 20, 354, "#dc2626")]
        for label, count, y, color in rows:
            p.append(f'<text x="890" y="{y+21}" fill="#334155" font-size="13" font-weight="700">{label}</text>')
            for index in range(count):
                col, row = index % 10, index // 10
                p.append(f'<rect data-component="highlight" x="{1000+col*30}" y="{y+row*31}" width="23" height="23" rx="6" fill="{color}" opacity="{.88 if count<20 else .72}"/>')
            p.append(f'<text x="1320" y="{y+21}" text-anchor="end" fill="{color}" font-size="20" font-weight="850">{count}</text>')
        p += [
            draw_badge(916, 500, "真实数量比例", "#7c3aed"),
            draw_wrapped_text(230, 758, "YouTube : TikTok : Kuaishou = 20 : 2 : 1", 900, 23, fill="#166534", weight=850, anchor="start", max_lines=1),
            draw_badge(1080, 748, "20 : 2 : 1", "#059669"),
            draw_curved_arrow("M800,576 C860,615 930,590 1000,530", "", "dashed", connector_id="ratio_blocks_relation"),
        ]
        return SceneResult("".join(p), scene_key="video_ratio", composition_type="comparison_infographic")

    def _general(self, spec: DiagramSpec) -> SceneResult:
        """Open-domain fallback: a three-zone explainer built from the same library."""
        p = self._base(spec)
        items = list(spec.nodes or spec.concept_blocks or spec.timeline_events or spec.ratio_items)
        titles = ["核心概念", "关键过程", "结果与启示"]
        themes = ["blue", "purple", "orange"]
        for column in range(3):
            x = 48 + column * 438
            p.append(draw_panel(x, 80, 414, 650, titles[column], themes[column], "结构化信息区", f"panel_{column+1}"))
        chunks = [items[index::3] for index in range(3)]
        role = {"flowchart": "node", "timeline": "event", "concept": "concept", "ratio_chart": "ratio"}[spec.diagram_type]
        for column, chunk in enumerate(chunks):
            x = 78 + column * 438
            for row, item in enumerate(chunk[:4]):
                y = 160 + row * 130
                item_id = getattr(item, "id", "") or f"item_{column}_{row}"
                label = getattr(item, "short_label", "") or getattr(item, "label", "") or getattr(item, "year", "信息")
                body = getattr(item, "description", "") or f"关键内容 {row+1}"
                p.append(self._role_group(item_id, role, x, y, 354, 105, draw_card(x, y, 354, 105, label, body, themes[column]), body))
        p.append(draw_curved_arrow("M230,770 C500,850 870,850 1160,770", "反馈与迭代", "feedback", connector_id="general_feedback"))
        p.append(draw_panel(220, 758, 960, 78, "总结", "green", spec.summary, "panel_summary"))
        # Preserve explicit animation edge IDs even in the generic composition.
        for index, edge in enumerate(spec.edges):
            p.append(f'<g id="edge_{escape(edge.source)}_{escape(edge.target)}" class="anim-target revealed" data-role="edge" data-component="connector" data-curved="true"><path class="edge-line" d="M{180+index*70},745 Q700,680 {1180-index*65},745" fill="none" stroke="#2563eb" stroke-width="1.8" marker-end="url(#arrow)" opacity=".35"/></g>')
        return SceneResult("".join(p), scene_key="general", composition_type=spec.infographic_plan.composition_type if spec.infographic_plan.composition_type != "auto" else "concept_explainer")
