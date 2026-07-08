"""Shared helpers for the five report-grade fixed scene renderers."""

from __future__ import annotations

from dataclasses import dataclass
from html import escape

from schemas import DiagramSpec
from utils.text_utils import render_text_block, wrap_text

from .components import svg_defs
from .layout_types import Box


@dataclass
class FixedScene:
    svg: str
    width: int = 1500
    height: int = 950
    scene_key: str = "general"
    composition_type: str = "multi_panel"


def scene_base(spec: DiagramSpec, *, width: int = 1500, height: int = 950) -> list[str]:
    return [
        svg_defs(spec.theme.primary_color, spec.theme.accent_color),
        f'<rect x="20" y="20" width="{width-40}" height="{height-40}" rx="18" fill="#EFEAE0"/>',
    ]


def scene_title(spec: DiagramSpec, eyebrow: str) -> str:
    title_lines = wrap_text(spec.title, 28, 1)
    subtitle_lines = wrap_text(spec.subtitle or spec.summary, 65, 1)
    overline = Box("scene_overline", "text", 60, 32, 520, 18, 0, "scene_title", "overline")
    title = Box("scene_main_title", "text", 60, 56, 760, 46, 0, "scene_title", "title")
    subtitle = Box("scene_subtitle", "text", 940, 67, 500, 20, 0, "scene_title", "subtitle")
    return f'''<g id="scene_title" data-component="highlight">
      {render_text_block(overline, eyebrow.upper(), 12, 15, 1, 'start', fill='#CD6F47', weight=800)}
      {render_text_block(title, title_lines[0], 38, 44, 1, 'start', fill='#1A1A1A', weight=800, css_class='editorial-title')}
      {render_text_block(subtitle, subtitle_lines[0], 12.5, 17, 1, 'end', fill='#5C5852', weight=600)}
      <path class="anim-line-grow" d="M60,108 H1440" stroke="#1A1A1A" stroke-width="1.5"/>
    </g>'''


def stage_class(effect: str = "fade-soft", delay: int = 0, hover: str = "hover-highlight") -> str:
    effect = {"fade-in-up": "fade-soft", "fade-in-scale": "fade-soft", "fade-in": "fade-soft", "pop": "fade-soft"}.get(effect, effect)
    delay_class = f" delay-{delay}" if delay else ""
    return f"anim-target visible-in-static play-on-demo anim-{effect} {hover} transition-smooth{delay_class}".strip()


def semantic_group(group_id: str, inner: str, tooltip: str = "", css_class: str = "", role: str = "", box: Box | None = None) -> str:
    attrs = f' data-tooltip="{escape(tooltip, quote=True)}"' if tooltip else ""
    klass = f' class="{escape(css_class, quote=True)}"' if css_class else ""
    role_attr = f' data-role="{escape(role, quote=True)}"' if role else ""
    box_attrs = (f' data-layout-box="true" data-box-type="{box.type}" data-bbox="{box.x:.1f},{box.y:.1f},{box.w:.1f},{box.h:.1f}" data-parent="{escape(box.parent_id, quote=True)}"' if box else "")
    return f'<g id="{escape(group_id)}"{klass}{attrs}{role_attr}{box_attrs}>{inner}</g>'
