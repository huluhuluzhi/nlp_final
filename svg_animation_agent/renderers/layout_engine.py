"""High-level region planner for rich teaching-infographic compositions."""

from __future__ import annotations

from dataclasses import dataclass, field

from schemas import DiagramSpec
from .layout_types import Box


@dataclass
class Region:
    id: str
    type: str
    x: float
    y: float
    w: float
    h: float
    title: str = ""


@dataclass
class RichLayoutSpec:
    canvas_width: int = 1400
    canvas_height: int = 900
    regions: list[Region] = field(default_factory=list)
    composition_type: str = "multi_panel"


class InfographicLayoutEngine:
    """Central source of geometry for both generic and fixed report scenes."""

    def fixed_boxes(self, scene_key: str) -> dict[str, Box | list[Box]]:
        """Return audited 1500×950 boxes for the five required examples."""
        layouts: dict[str, dict[str, Box | list[Box]]] = {
            "llm_principle": {
                "input": Box("panel_input", "panel", 60, 130, 400, 300, 20),
                "model": Box("panel_model", "panel", 550, 130, 400, 300, 20),
                "probability": Box("panel_probability", "panel", 1040, 130, 400, 300, 20),
                "feedback": Box("panel_feedback", "panel", 180, 500, 1140, 260, 20),
                "summary": Box("summary_card", "callout", 240, 800, 1020, 80, 18),
            },
            "word_embedding": {
                "concept": Box("panel_concept", "panel", 60, 130, 420, 520, 20),
                "space": Box("panel_space", "panel", 540, 120, 900, 560, 20),
                "apps": Box("panel_apps", "panel", 160, 700, 1180, 160, 16),
            },
            "sysu_history": {
                "timeline": Box("panel_timeline", "panel", 60, 140, 1380, 520, 20),
                "campus": Box("panel_campus", "panel", 60, 700, 840, 150, 18),
                "keywords": Box("panel_keywords", "panel", 960, 700, 480, 150, 18),
            },
            "coffee_chain": {
                "journey": Box("panel_journey", "panel", 60, 130, 1380, 480, 20),
                "flavor": Box("panel_flavor", "panel", 120, 650, 900, 160, 18),
                "result": Box("panel_result", "panel", 1080, 650, 320, 160, 18),
                "stages": [
                    Box("planting", "card", 80, 260, 210, 170, 14, "panel_journey", "node"),
                    Box("picking", "card", 360, 180, 210, 170, 14, "panel_journey", "node"),
                    Box("roasting", "card", 650, 300, 210, 170, 14, "panel_journey", "node"),
                    Box("grinding", "card", 930, 180, 210, 170, 14, "panel_journey", "node"),
                    Box("brewing", "card", 1210, 300, 210, 170, 14, "panel_journey", "node"),
                ],
            },
            "video_ratio": {
                "formula": Box("panel_formula", "panel", 60, 160, 430, 460, 20),
                "ratio": Box("panel_ratio", "panel", 540, 140, 900, 520, 20),
                "summary": Box("panel_summary", "panel", 180, 720, 1140, 130, 18),
            },
        }
        return layouts.get(scene_key, {})

    def plan(self, spec: DiagramSpec, scene_key: str = "general") -> RichLayoutSpec:
        composition = self._composition(spec, scene_key)
        if composition == "semantic_space":
            regions = [
                Region("concept_panel", "panel", 48, 70, 390, 590, "概念解释"),
                Region("space_panel", "panel", 462, 70, 890, 590, "二维语义空间"),
                Region("application_panel", "panel", 48, 682, 1304, 160, "应用场景"),
            ]
        elif composition == "story_map":
            regions = [
                Region("journey_panel", "panel", 48, 75, 1010, 485, "生产旅程"),
                Region("result_panel", "panel", 1080, 75, 272, 485, "一杯咖啡"),
                Region("detail_panel", "panel", 48, 585, 1304, 250, "风味形成"),
            ]
        elif composition == "comparison_infographic":
            regions = [
                Region("cards_panel", "panel", 48, 75, 780, 365, "平台基准"),
                Region("blocks_panel", "panel", 852, 75, 500, 520, "单位块比较"),
                Region("formula_panel", "panel", 48, 465, 780, 220, "公式链"),
                Region("insight_panel", "panel", 48, 710, 1304, 125, "结论"),
            ]
        elif composition == "campus_timeline":
            regions = [
                Region("timeline_panel", "panel", 48, 140, 1304, 520, "发展时间轴"),
                Region("campus_panel", "panel", 48, 680, 430, 160, "校园意象"),
                Region("keywords_panel", "panel", 500, 680, 852, 160, "发展关键词"),
            ]
        elif composition == "process_with_feedback":
            regions = [
                Region("input_panel", "panel", 48, 80, 360, 440, "输入阶段"),
                Region("process_panel", "panel", 430, 80, 520, 440, "核心处理"),
                Region("output_panel", "panel", 972, 80, 380, 440, "输出阶段"),
                Region("feedback_panel", "panel", 250, 550, 900, 270, "反馈循环"),
            ]
        else:
            regions = [
                Region("input_panel", "panel", 48, 80, 350, 470, "输入与编码"),
                Region("model_panel", "panel", 422, 80, 500, 470, "模型计算"),
                Region("output_panel", "panel", 946, 80, 406, 470, "概率与输出"),
                Region("feedback_panel", "panel", 48, 578, 1304, 255, "自回归生成循环"),
            ]
        return RichLayoutSpec(regions=regions, composition_type=composition)

    @staticmethod
    def _composition(spec: DiagramSpec, scene_key: str) -> str:
        if scene_key == "word_embedding":
            return "semantic_space"
        if scene_key == "coffee_chain":
            return "story_map"
        if scene_key == "video_ratio":
            return "comparison_infographic"
        if scene_key == "sysu_history":
            return "campus_timeline"
        if scene_key == "llm_principle":
            return "multi_panel"
        planned = spec.infographic_plan.composition_type
        if planned != "auto":
            return planned
        return {
            "flowchart": "story_map",
            "timeline": "campus_timeline",
            "ratio_chart": "comparison_infographic",
            "concept": "concept_explainer",
        }[spec.diagram_type]
