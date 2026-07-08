"""DeepSeek-backed structured infographic planning with rule-safe normalization."""

from __future__ import annotations

import json
import re
from copy import deepcopy
from pathlib import Path
from typing import Any

from agents.llm_client import DeepSeekClient
from schemas import DiagramSpec
from utils.json_utils import extract_json_object, load_json
from utils.text_utils import detect_language, slugify, truncate_label


SYSTEM_PROMPT = """你是教学信息图系统中的结构化规划 Agent，不是 SVG 代码生成器。
你只输出符合 JSON Schema 的单个 JSON 对象，不输出 Markdown、SVG、HTML 或解释文字。

规划要求：
1. 保留 diagram_type、nodes、edges、timeline_events、ratio_items、concept_blocks、animation_plan、
   interaction、layout、visual、theme 和 summary，供旧 renderer 与校验器兼容。
2. 额外输出 infographic_plan，其中包含 composition_type、main_story、panels、visual_metaphors、
   key_relations。每个 panel 包含 id、title、purpose 和 items。
3. composition_type 从 multi_panel、story_map、process_with_feedback、concept_explainer、
   semantic_space、comparison_infographic、campus_timeline 中选择。不要把所有主题都规划成横向流程图。
4. 每张图规划至少 3 个视觉区域，至少 1 种纯 SVG 局部图解，并安排曲线、反馈或路径关系。
5. 可用视觉隐喻包括 token blocks、transformer stack、probability bars、semantic space、
   feedback loop、campus silhouette、coffee journey、unit blocks；只规划，不输出 SVG 代码。
6. label 要短：中文尽量不超过 8 个字符，英文尽量不超过 4 个单词；description 放 tooltip
   或注释框，不直接塞进节点。复杂解释拆成多个小模块。
7. 所有 ID 只用英文小写、数字和下划线。animation_plan.target_id 必须来自真实内容 ID；
   边使用 edge_source_target。
8. theme 必须是对象，颜色使用 #RRGGBB；未使用的兼容字段输出空数组。
9. 不规划外部图片或节点 icon；icon_prompt/icon_path 可以为空。静态信息完整性优先于动画。
10. ratio_chart 必须提供真实非负数值。YouTube/TikTok/Kuaishou 场景固定为 20:2:1。
11. theme.style 和 visual.template_style 使用 editorial_warm_beige：暖米背景、墨黑文字、
    单一陶土橙强调、衬线标题和细线框。不要规划蓝绿科技渐变、玻璃拟态或彩色 emoji。
12. 动画只规划 path_draw、draw_line、grow_bar、fade_in 或 focus_highlight；动画不得改变布局，
    不使用旋转、跳动、漂浮、弹跳或大幅缩放。
"""

USER_PROMPT_TEMPLATE = """用户输入：
{user_prompt}

规则分类器建议类型：{diagram_type}

请严格依据以下 JSON Schema：
{schema_json}

同类型合法示例（只参考字段，不照抄内容）：
{example_json}

请先规划完整教学信息图，再填充兼容字段。只输出 JSON 对象。"""


class ContentAgent:
    EXAMPLE_BY_TYPE = {
        "flowchart": "coffee_chain", "timeline": "sysu_history",
        "concept": "llm_principle", "ratio_chart": "video_ratio",
    }
    DIAGRAM_TYPES = set(EXAMPLE_BY_TYPE)
    DEFAULT_THEME = {
        "style": "editorial_warm_beige", "primary_color": "#1A1A1A",
        "accent_color": "#CD6F47", "background": "#EFEAE0",
    }
    DEFAULT_LAYOUT = {
        "strategy": "auto", "density": "normal", "avoid_overlap": True,
        "canvas_width": 1200, "canvas_height": 700,
    }
    DEFAULT_VISUAL = {
        "template_style": "editorial_warm_beige", "shape_style": "rounded_rect",
        "connector_style": "curved", "background_mode": "none",
        "decoration_level": "light",
    }

    def __init__(self, examples_dir: Path | None = None) -> None:
        self.examples_dir = examples_dir or Path(__file__).resolve().parents[1] / "examples"
        self.client = DeepSeekClient()
        self.last_mode = "fallback"
        self.last_error = ""
        self.last_normalizations: list[str] = []

    def from_example(self, name: str) -> DiagramSpec:
        data = load_json(self.examples_dir / f"{name}.json")
        actions: list[str] = []
        data["infographic_plan"] = self._normalize_infographic_plan(data, actions)
        self.last_mode, self.last_error, self.last_normalizations = "fallback", "", actions
        return DiagramSpec.model_validate(data)

    def generate(self, user_prompt: str, diagram_type: str) -> DiagramSpec:
        self.last_error, self.last_normalizations = "", []
        if self.client.available:
            try:
                raw = self.client.generate_json(SYSTEM_PROMPT, self._build_user_prompt(user_prompt, diagram_type))
                normalized, actions = self._normalize_llm_payload(extract_json_object(raw), user_prompt, diagram_type)
                spec = DiagramSpec.model_validate(normalized)
                self.last_normalizations, self.last_mode = actions, "api"
                return spec
            except Exception as exc:
                self.last_error = f"API generation failed, fallback used: {exc}"

        fallback_name = self._select_fallback(user_prompt, diagram_type)
        data = deepcopy(load_json(self.examples_dir / f"{fallback_name}.json"))
        actions: list[str] = []
        data["infographic_plan"] = self._normalize_infographic_plan(data, actions)
        self.last_mode, self.last_normalizations = "fallback", actions
        return DiagramSpec.model_validate(data)

    def _build_user_prompt(self, user_prompt: str, diagram_type: str) -> str:
        example = load_json(self.examples_dir / f"{self.EXAMPLE_BY_TYPE.get(diagram_type, 'llm_principle')}.json")
        return USER_PROMPT_TEMPLATE.format(
            user_prompt=user_prompt,
            diagram_type=diagram_type,
            schema_json=json.dumps(DiagramSpec.model_json_schema(), ensure_ascii=False),
            example_json=json.dumps(example, ensure_ascii=False),
        )

    def _normalize_llm_payload(self, payload: dict[str, Any], user_prompt: str, expected_type: str) -> tuple[dict[str, Any], list[str]]:
        data, actions = deepcopy(payload), []
        if data.get("diagram_type") not in self.DIAGRAM_TYPES:
            data["diagram_type"] = expected_type
            actions.append("normalized diagram_type")
        if not isinstance(data.get("title"), str) or not data["title"].strip():
            data["title"] = user_prompt.strip()[:60] or expected_type
            actions.append("filled title")
        data["subtitle"] = data.get("subtitle") if isinstance(data.get("subtitle"), str) else ""
        if data.get("language") not in {"zh", "en"}:
            data["language"] = detect_language(user_prompt)
            actions.append("normalized language")
        self._normalize_object(data, "theme", self.DEFAULT_THEME, actions)
        self._normalize_object(data, "layout", self.DEFAULT_LAYOUT, actions)
        self._normalize_object(data, "visual", self.DEFAULT_VISUAL, actions)

        for field in ("nodes", "edges", "timeline_events", "ratio_items", "concept_blocks"):
            if not isinstance(data.get(field), list):
                data[field] = []
                actions.append(f"normalized {field}")
        data["nodes"] = self._normalize_nodes(data["nodes"])
        data["edges"] = self._normalize_edges(data["edges"])
        data["timeline_events"] = self._normalize_named_items(data["timeline_events"], "event")
        data["concept_blocks"] = self._normalize_named_items(data["concept_blocks"], "concept")
        data["ratio_items"] = self._normalize_ratio_items(data["ratio_items"])

        # A model may put concept cards in `nodes` (or flow nodes in
        # `concept_blocks`). Both shapes pass Pydantic, but type-specific
        # renderers consume one canonical collection. Normalize that drift
        # before validating animation target IDs.
        if data["diagram_type"] == "concept" and not data["concept_blocks"] and data["nodes"]:
            data["concept_blocks"] = [
                {
                    "id": item["id"], "label": item["label"],
                    "short_label": item["short_label"], "description": item["description"],
                    "icon_prompt": "", "icon_path": None,
                }
                for item in data["nodes"]
            ]
            data["nodes"] = []
            actions.append("moved concept nodes to concept_blocks")
        elif data["diagram_type"] == "flowchart" and not data["nodes"] and data["concept_blocks"]:
            data["nodes"] = [
                {
                    "id": item["id"], "label": item["label"],
                    "short_label": item["short_label"], "description": item["description"],
                    "icon_prompt": "", "icon_path": None,
                }
                for item in data["concept_blocks"]
            ]
            data["concept_blocks"] = []
            actions.append("moved flowchart concept_blocks to nodes")

        valid_ids = {
            *[item["id"] for item in data["nodes"]], *[item["id"] for item in data["timeline_events"]],
            *[item["id"] for item in data["concept_blocks"]], *[item["id"] for item in data["ratio_items"]],
            *[f"edge_{edge['source']}_{edge['target']}" for edge in data["edges"]],
        }
        data["animation_plan"] = self._normalize_animation(data.get("animation_plan"), valid_ids, actions)
        data["interaction"] = {"mode": "step_click", "enable_hover": True, "enable_autoplay": True}
        data["summary"] = data.get("summary") if isinstance(data.get("summary"), str) else ""
        data["infographic_plan"] = self._normalize_infographic_plan(data, actions)
        return data, actions

    @staticmethod
    def _normalize_infographic_plan(data: dict[str, Any], actions: list[str]) -> dict[str, Any]:
        plan = data.get("infographic_plan")
        if not isinstance(plan, dict):
            plan = {}
            actions.append("constructed infographic_plan")
        valid_compositions = {
            "auto", "multi_panel", "story_map", "process_with_feedback",
            "concept_explainer", "semantic_space", "comparison_infographic", "campus_timeline",
        }
        composition = plan.get("composition_type") or data.get("composition_type")
        if composition not in valid_compositions:
            composition = {
                "flowchart": "story_map", "timeline": "campus_timeline",
                "ratio_chart": "comparison_infographic", "concept": "concept_explainer",
            }[data["diagram_type"]]

        content = data["nodes"] or data["concept_blocks"] or data["timeline_events"] or data["ratio_items"]
        panels = plan.get("panels")
        if not isinstance(panels, list) or len(panels) < 3:
            purposes = ("explain_input", "explain_process", "explain_output")
            titles = ("核心输入", "关键过程", "结果与启示")
            panels = []
            for index in range(3):
                items = [
                    {"id": item.get("id", ""), "label": item.get("label") or item.get("year", ""),
                     "description": item.get("description", ""), "kind": "content"}
                    for item in content[index::3]
                ]
                panels.append({"id": f"panel_{index+1}", "title": titles[index],
                               "purpose": purposes[index], "items": items})
            actions.append("filled three-panel infographic plan")
        return {
            "composition_type": composition,
            "main_story": str(plan.get("main_story") or data.get("summary") or data.get("title", "")),
            "panels": panels,
            "visual_metaphors": plan.get("visual_metaphors") if isinstance(plan.get("visual_metaphors"), list) else ["cards", "curved path", "annotation"],
            "key_relations": plan.get("key_relations") if isinstance(plan.get("key_relations"), list) else [
                {"source": edge["source"], "target": edge["target"], "relation": edge.get("label", "")}
                for edge in data["edges"]
            ],
            "scene_key": str(plan.get("scene_key") or "general"),
        }

    @staticmethod
    def _normalize_object(data: dict[str, Any], field: str, defaults: dict[str, Any], actions: list[str]) -> None:
        if not isinstance(data.get(field), dict):
            data[field] = deepcopy(defaults)
            actions.append(f"normalized {field}")
        else:
            for key, value in defaults.items():
                data[field].setdefault(key, value)

    @staticmethod
    def _normalize_nodes(items: list[Any]) -> list[dict[str, Any]]:
        normalized = []
        for index, raw in enumerate(items, 1):
            if not isinstance(raw, dict):
                continue
            label = str(raw.get("label") or f"步骤 {index}")
            normalized.append({
                "id": slugify(str(raw.get("id") or label), f"node_{index}"), "label": label,
                "short_label": str(raw.get("short_label") or truncate_label(label, 12)),
                "description": str(raw.get("description") or ""), "icon_prompt": "", "icon_path": None,
            })
        return normalized

    @staticmethod
    def _normalize_edges(items: list[Any]) -> list[dict[str, Any]]:
        return [
            {"source": slugify(str(item["source"]), "source"), "target": slugify(str(item["target"]), "target"), "label": str(item.get("label") or "")}
            for item in items if isinstance(item, dict) and item.get("source") and item.get("target")
        ]

    @staticmethod
    def _normalize_named_items(items: list[Any], prefix: str) -> list[dict[str, Any]]:
        normalized = []
        for index, raw in enumerate(items, 1):
            if not isinstance(raw, dict):
                continue
            label = str(raw.get("label") or f"项目 {index}")
            item = {
                "id": slugify(str(raw.get("id") or label), f"{prefix}_{index}"), "label": label,
                "short_label": str(raw.get("short_label") or truncate_label(label, 12)),
                "description": str(raw.get("description") or ""),
            }
            if prefix == "event":
                item["year"] = str(raw.get("year") or "")
            else:
                item.update({"icon_prompt": "", "icon_path": None})
            normalized.append(item)
        return normalized

    @staticmethod
    def _normalize_ratio_items(items: list[Any]) -> list[dict[str, Any]]:
        normalized = []
        for index, raw in enumerate(items, 1):
            if not isinstance(raw, dict):
                continue
            label = str(raw.get("label") or f"项目 {index}")
            value = raw.get("value", 0)
            if isinstance(value, str):
                match = re.search(r"-?\d+(?:\.\d+)?", value)
                value = float(match.group()) if match else 0
            normalized.append({
                "id": slugify(str(raw.get("id") or label), f"ratio_{index}"), "label": label,
                "short_label": str(raw.get("short_label") or truncate_label(label, 16)),
                "value": max(0, value) if isinstance(value, (int, float)) else 0,
                "description": str(raw.get("description") or ""),
            })
        return normalized

    @staticmethod
    def _normalize_animation(raw_steps: Any, valid_ids: set[str], actions: list[str]) -> list[dict[str, Any]]:
        if not isinstance(raw_steps, list):
            return []
        effect_aliases = {
            "fadeIn": "fade_in", "drawLine": "draw_line", "growBar": "grow_bar",
            "pathDraw": "path_draw", "ratioGrow": "ratio_grow", "focusHighlight": "focus_highlight",
        }
        normalized = []
        for index, raw in enumerate(raw_steps, 1):
            if not isinstance(raw, dict) or raw.get("target_id") not in valid_ids:
                continue
            effect = effect_aliases.get(raw.get("effect") or raw.get("action"), raw.get("effect") or "fade_in")
            if effect not in {"fade_in", "draw_line", "grow_bar", "pop_in", "slide_in", "path_draw", "focus_highlight", "ratio_grow"}:
                effect = "fade_in"
            normalized.append({
                "stage": int(raw.get("stage") or index), "target_id": raw["target_id"], "effect": effect,
                "duration": float(raw.get("duration") or 0.6),
                "explanation": str(raw.get("explanation") or f"展示阶段 {index}"),
            })
        if raw_steps and len(normalized) != len(raw_steps):
            actions.append("replaced incomplete animation_plan with StoryboardAgent plan")
            return []
        return normalized

    def _select_fallback(self, prompt: str, diagram_type: str) -> str:
        lowered = prompt.lower()
        if "词向量" in prompt or "embedding" in lowered:
            return "word_embedding"
        if "中山大学" in prompt or "sysu" in lowered:
            return "sysu_history"
        if "咖啡" in prompt or "coffee" in lowered:
            return "coffee_chain"
        if any(word in lowered for word in ("youtube", "tiktok", "kuaishou")):
            return "video_ratio"
        return self.EXAMPLE_BY_TYPE.get(diagram_type, "llm_principle")
