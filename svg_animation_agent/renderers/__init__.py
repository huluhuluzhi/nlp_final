"""Deterministic SVG/HTML renderers."""

from .concept_renderer import ConceptRenderer
from .flowchart_renderer import FlowchartRenderer
from .ratio_chart_renderer import RatioChartRenderer
from .timeline_renderer import TimelineRenderer
from .infographic_composer import InfographicComposer

RENDERERS = {
    "flowchart": InfographicComposer,
    "timeline": InfographicComposer,
    "concept": InfographicComposer,
    "ratio_chart": InfographicComposer,
}

__all__ = ["RENDERERS", "InfographicComposer", "FlowchartRenderer", "TimelineRenderer", "ConceptRenderer", "RatioChartRenderer"]
