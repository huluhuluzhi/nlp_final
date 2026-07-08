"""Unified intermediate representation for every supported infographic.

The schema is deliberately renderer-agnostic: an LLM only plans structured
content, while deterministic Python renderers remain responsible for SVG.
"""

from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


HEX_COLOR = re.compile(r"^#[0-9a-fA-F]{6}$")


class Theme(BaseModel):
    style: str = "editorial_warm_beige"
    primary_color: str = "#1A1A1A"
    accent_color: str = "#CD6F47"
    background: str = "#EFEAE0"

    @field_validator("primary_color", "accent_color", "background")
    @classmethod
    def valid_hex_color(cls, value: str) -> str:
        if not HEX_COLOR.match(value):
            raise ValueError("color must use #RRGGBB format")
        return value


class Node(BaseModel):
    id: str
    label: str
    short_label: str = ""
    description: str = ""
    icon_prompt: str = ""
    icon_path: str | None = None


class Edge(BaseModel):
    source: str
    target: str
    label: str = ""


class TimelineEvent(BaseModel):
    id: str = ""
    year: str
    label: str
    short_label: str = ""
    description: str = ""


class RatioItem(BaseModel):
    id: str = ""
    label: str
    short_label: str = ""
    value: float = Field(ge=0)
    description: str = ""


class ConceptBlock(BaseModel):
    id: str = ""
    label: str
    short_label: str = ""
    description: str = ""
    icon_prompt: str = ""
    icon_path: str | None = None


class AnimationStep(BaseModel):
    stage: int = Field(ge=1)
    target_id: str
    effect: Literal[
        "fade_in", "draw_line", "grow_bar", "pop_in", "slide_in",
        "path_draw", "focus_highlight", "ratio_grow",
    ] = "fade_in"
    duration: float = Field(default=0.6, gt=0, le=10)
    explanation: str = ""


class Interaction(BaseModel):
    mode: Literal["step_click", "autoplay"] = "step_click"
    enable_hover: bool = True
    enable_autoplay: bool = True


class LayoutSpec(BaseModel):
    strategy: Literal[
        "auto", "horizontal_flow", "vertical_flow", "curved_flow", "radial", "grid",
        "swimlane", "timeline_alternating", "ratio_bars", "semantic_space",
        "pipeline_concept", "proportional_cards",
    ] = "auto"
    density: Literal["compact", "normal", "spacious"] = "normal"
    avoid_overlap: bool = True
    canvas_width: int = Field(default=1200, ge=800, le=6000)
    canvas_height: int = Field(default=700, ge=500, le=6000)


class VisualSpec(BaseModel):
    template_style: Literal[
        "academic", "modern_card", "soft_gradient", "minimal_line",
        "glassmorphism", "blueprint", "editorial_warm_beige",
    ] = "editorial_warm_beige"
    shape_style: Literal["rounded_rect", "pill", "circle_card", "hex_card", "mixed"] = "rounded_rect"
    connector_style: Literal["straight", "curved", "elbow", "dashed", "animated_path"] = "curved"
    background_mode: Literal["none", "fallback", "diffusion"] = "none"
    decoration_level: Literal["none", "light", "medium"] = "light"


class InfographicItem(BaseModel):
    """Loose but validated item used by the high-level infographic planner."""

    model_config = ConfigDict(extra="allow")
    id: str = ""
    label: str = ""
    description: str = ""
    kind: str = "note"


class InfographicPanel(BaseModel):
    id: str
    title: str
    purpose: Literal[
        "explain_input", "explain_process", "explain_output",
        "detail", "feedback", "comparison",
    ] = "detail"
    items: list[InfographicItem] = Field(default_factory=list)


class KeyRelation(BaseModel):
    source: str
    target: str
    relation: str = ""


class InfographicPlan(BaseModel):
    composition_type: Literal[
        "auto", "multi_panel", "story_map", "process_with_feedback",
        "concept_explainer", "semantic_space", "comparison_infographic",
        "campus_timeline",
    ] = "auto"
    main_story: str = ""
    panels: list[InfographicPanel] = Field(default_factory=list)
    visual_metaphors: list[str] = Field(default_factory=list)
    key_relations: list[KeyRelation] = Field(default_factory=list)
    scene_key: str = "general"


class DiagramSpec(BaseModel):
    """Validated JSON contract shared by agents, renderers and validators."""

    model_config = ConfigDict(extra="ignore")

    diagram_type: Literal["flowchart", "timeline", "concept", "ratio_chart"]
    title: str
    subtitle: str = ""
    language: Literal["zh", "en"] = "zh"
    theme: Theme = Field(default_factory=Theme)
    nodes: list[Node] = Field(default_factory=list)
    edges: list[Edge] = Field(default_factory=list)
    timeline_events: list[TimelineEvent] = Field(default_factory=list)
    ratio_items: list[RatioItem] = Field(default_factory=list)
    concept_blocks: list[ConceptBlock] = Field(default_factory=list)
    animation_plan: list[AnimationStep] = Field(default_factory=list)
    interaction: Interaction = Field(default_factory=Interaction)
    layout: LayoutSpec = Field(default_factory=LayoutSpec)
    visual: VisualSpec = Field(default_factory=VisualSpec)
    infographic_plan: InfographicPlan = Field(default_factory=InfographicPlan)
    summary: str = ""

    @model_validator(mode="before")
    @classmethod
    def normalize_infographic_plan(cls, data):
        """Accept both a nested plan and the flat shape older prompts may return."""
        if not isinstance(data, dict):
            return data
        if not data.get("infographic_plan"):
            plan_keys = ("composition_type", "main_story", "panels", "visual_metaphors", "key_relations", "scene_key")
            if any(key in data for key in plan_keys):
                data = dict(data)
                data["infographic_plan"] = {key: data.get(key) for key in plan_keys if key in data}
        return data

    @field_validator("title")
    @classmethod
    def title_not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("title cannot be blank")
        return value.strip()

    def content_ids(self, include_edges: bool = True) -> list[str]:
        """Return every ID that may legally be targeted by animation."""
        ids = [node.id for node in self.nodes]
        ids.extend(event.id for event in self.timeline_events if event.id)
        ids.extend(item.id for item in self.ratio_items if item.id)
        ids.extend(block.id for block in self.concept_blocks if block.id)
        if include_edges:
            ids.extend(f"edge_{edge.source}_{edge.target}" for edge in self.edges)
        return ids

    def content_count(self) -> int:
        return {
            "flowchart": len(self.nodes),
            "timeline": len(self.timeline_events),
            "concept": len(self.concept_blocks) or len(self.nodes),
            "ratio_chart": len(self.ratio_items),
        }[self.diagram_type]
