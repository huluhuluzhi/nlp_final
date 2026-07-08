"""Reusable pure-SVG components for report-ready teaching infographics.

The functions intentionally return small SVG fragments.  High-level scenes can
compose them without growing a single giant Jinja template, while validators can
count panels, illustrations and connectors through ``data-component`` markers.
"""

from __future__ import annotations

from html import escape
from math import cos, pi, sin
from typing import Iterable, Sequence

from utils.text_utils import (
    render_multiline_text, render_text_block, safe_label, slugify, truncate, wrap_text,
)
from utils.geometry import boxes_overlap, place_icon_and_text, route_arrow
from .layout_types import Box, ComponentResult


PALETTES = {
    "blue": ("#EFEAE0", "#1A1A1A", "#1A1A1A"),
    "green": ("#EFEAE0", "#1A1A1A", "#1A1A1A"),
    "pink": ("#EFEAE0", "#1A1A1A", "#1A1A1A"),
    "orange": ("#E5DFD2", "#CD6F47", "#1A1A1A"),
    "gray": ("#E5DFD2", "#5C5852", "#1A1A1A"),
    "purple": ("#EFEAE0", "#1A1A1A", "#1A1A1A"),
}


def svg_defs(primary: str = "#2563eb", accent: str = "#f97316") -> str:
    return f"""
    <defs>
      <marker id="arrow" markerWidth="11" markerHeight="9" refX="9.5" refY="4.5" orient="auto"><path d="M0,0 L10,4.5 L0,9 Z" fill="{primary}"/></marker>
      <marker id="arrow-accent" markerWidth="11" markerHeight="9" refX="9.5" refY="4.5" orient="auto"><path d="M0,0 L10,4.5 L0,9 Z" fill="{accent}"/></marker>
      <marker id="arrow-feedback" markerWidth="11" markerHeight="9" refX="9.5" refY="4.5" orient="auto"><path d="M0,0 L10,4.5 L0,9 Z" fill="#CD6F47"/></marker>
      <filter id="soft-shadow" x="-10%" y="-10%" width="120%" height="125%"><feDropShadow dx="0" dy="2" stdDeviation="2" flood-color="#1A1A1A" flood-opacity=".04"/></filter>
      <filter id="soft-glow" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="1" result="blur"/><feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
      <pattern id="grid-pattern" width="32" height="32" patternUnits="userSpaceOnUse"><path d="M32 0H0V32" fill="none" stroke="#5C5852" stroke-opacity=".045" stroke-width="1"/></pattern>
      <pattern id="dot-pattern" width="28" height="28" patternUnits="userSpaceOnUse"><circle cx="3" cy="3" r="1" fill="#5C5852" opacity=".08"/></pattern>
      <clipPath id="rounded-canvas"><rect x="18" y="18" width="1364" height="864" rx="28"/></clipPath>
    </defs>"""


def draw_wrapped_text(
    x: float, y: float, text: str, max_width: float, font_size: int = 14,
    line_height: int | None = None, *, fill: str = "#475569", weight: int = 400,
    anchor: str = "start", max_lines: int = 3, css_class: str = "",
) -> str:
    line_height = line_height or int(font_size * 1.45)
    # Chinese glyphs are roughly square; Latin glyphs average about 0.58 em.
    chars = max(4, int(max_width / (font_size * (0.96 if any("\u4e00" <= c <= "\u9fff" for c in text) else 0.58))))
    lines = wrap_text(truncate(text, max(18, chars * max_lines)), chars)[:max_lines]
    tspans = "".join(
        f'<tspan x="{x:.1f}" dy="{0 if index == 0 else line_height}">{escape(line)}</tspan>'
        for index, line in enumerate(lines)
    )
    klass = f' class="{escape(css_class)}"' if css_class else ""
    return f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" fill="{fill}" font-size="{font_size}" font-weight="{weight}"{klass}>{tspans}</text>'


def draw_badge(x: float, y: float, text: str, color: str = "#2563eb") -> str:
    width = max(30, 16 + len(str(text)) * 8)
    text_box = Box(f"badge_text_{int(x)}_{int(y)}", "text", x+5, y+6, width-10, 14, 0, "", "badge-text")
    return f'<g data-component="highlight"><rect x="{x}" y="{y}" width="{width}" height="26" rx="13" fill="{color}"/>{render_text_block(text_box, str(text), 11, 14, 1, "middle", fill="#EFEAE0", weight=750)}</g>'


def draw_panel(x: float, y: float, w: float, h: float, title: str, theme: str = "blue", subtitle: str = "", panel_id: str = "") -> str:
    bg, color, border = PALETTES.get(theme, PALETTES["blue"])
    panel_id = escape(panel_id or f"panel_{int(x)}_{int(y)}")
    subtitle_svg = draw_wrapped_text(x + 24, y + 55, subtitle, w - 48, 12, fill="#64748b", max_lines=1) if subtitle else ""
    return f'''<g id="{panel_id}" data-component="panel">
      <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="24" fill="{bg}" stroke="{border}" stroke-width="1.4" filter="url(#soft-shadow)"/>
      <rect x="{x}" y="{y}" width="8" height="{h}" rx="4" fill="{color}" opacity=".82"/>
      <circle cx="{x+27}" cy="{y+28}" r="7" fill="{color}" opacity=".18"/><circle cx="{x+27}" cy="{y+28}" r="3" fill="{color}"/>
      <text x="{x+43}" y="{y+34}" fill="{color}" font-size="16" font-weight="800">{escape(title)}</text>{subtitle_svg}
    </g>'''


def draw_card(
    x: float, y: float, w: float, h: float, title: str, body: str = "", style: str = "blue",
    *, badge: str = "", card_id: str = "", role: str = "", tooltip: str = "",
    animated: bool = False, bbox: bool = False,
) -> str:
    bg, color, border = PALETTES.get(style, PALETTES["blue"])
    attrs = []
    if card_id:
        attrs.append(f'id="{escape(card_id)}"')
    attrs.append('data-component="card"')
    if role:
        attrs.append(f'data-role="{escape(role)}"')
    if tooltip:
        attrs.append(f'data-tooltip="{escape(tooltip, quote=True)}"')
    if bbox:
        attrs.append(f'data-bbox="{x},{y},{w},{h}"')
    if animated:
        attrs.append('class="anim-target revealed"')
    badge_svg = draw_badge(x + w - 48, y + 14, badge, color) if badge else ""
    body_svg = draw_wrapped_text(x + 20, y + 68, body, w - 40, 12, 18, fill="#64748b", max_lines=max(1, int((h - 82) / 18))) if body else ""
    return f'''<g {' '.join(attrs)}>
      <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="18" fill="#fff" stroke="{border}" stroke-width="1.3" filter="url(#soft-shadow)"/>
      <rect x="{x}" y="{y}" width="{w}" height="7" rx="3.5" fill="{color}" opacity=".82"/>
      <text x="{x+20}" y="{y+40}" fill="#172033" font-size="15" font-weight="780">{escape(title)}</text>
      {body_svg}{badge_svg}
    </g>'''


def draw_arrow(x1: float, y1: float, x2: float, y2: float, style: str = "straight", *, label: str = "", connector_id: str = "") -> str:
    marker = "arrow-accent" if style == "thick" else "arrow"
    width = 4 if style == "thick" else 2.2
    dash = ' stroke-dasharray="8 7"' if style == "dashed" else ""
    if style == "curved":
        mid = (x1 + x2) / 2
        d = f"M{x1},{y1} C{mid},{y1-45} {mid},{y2+45} {x2},{y2}"
        curved = "true"
    else:
        d = f"M{x1},{y1} L{x2},{y2}"
        curved = "false"
    label_svg = f'<text x="{(x1+x2)/2}" y="{(y1+y2)/2-10}" text-anchor="middle" fill="#64748b" font-size="11">{escape(label)}</text>' if label else ""
    id_attr = f' id="{escape(connector_id)}"' if connector_id else ""
    return f'<g{id_attr} data-component="connector" data-curved="{curved}"><path class="edge-line anim-stroke-draw" pathLength="1" d="{d}" fill="none" stroke="#1A1A1A" stroke-width="{min(width,2.2)}" stroke-linecap="round" marker-end="url(#{marker})"{dash}/>{label_svg}</g>'


def draw_curved_arrow(path_d: str, label: str = "", style: str = "feedback", *, connector_id: str = "") -> str:
    feedback = style == "feedback"
    color, marker = ("#CD6F47", "arrow-feedback") if feedback else ("#1A1A1A", "arrow")
    dash = ' stroke-dasharray="9 7"' if feedback or style == "dashed" else ""
    id_attr = f' id="{escape(connector_id)}"' if connector_id else ""
    label_svg = f'<text x="50%" y="50%" fill="{color}" font-size="11">{escape(label)}</text>' if label else ""
    anim = "anim-dash-flow" if feedback or style == "dashed" else "anim-path-draw"
    return f'<g{id_attr} data-component="connector" data-curved="true" data-feedback="{str(feedback).lower()}"><path class="edge-line {anim}" pathLength="1" d="{escape(path_d)}" fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round" marker-end="url(#{marker})"{dash}/>{label_svg}</g>'


def draw_token_blocks(x: float, y: float, tokens: Sequence[str]) -> str:
    parts = ['<g data-component="illustration" data-illustration="token-blocks">']
    cursor = x
    colors = ["#dbeafe", "#ede9fe", "#ffedd5", "#d1fae5"]
    for index, token in enumerate(tokens):
        width = max(42, min(82, 22 + len(token) * 10))
        token_box = Box(f"token_art_{index+1}_text", "text", cursor+4, y+10, width-8, 14, 0, "token_blocks_art", "token-label")
        parts.append(f'<rect x="{cursor}" y="{y}" width="{width}" height="36" rx="9" fill="{colors[index%4]}" stroke="#1A1A1A" stroke-width=".8"/>{render_text_block(token_box, token, 11, 14, 1, "middle", fill="#1A1A1A", weight=650)}')
        cursor += width + 7
    parts.append('</g>')
    return "".join(parts)


def draw_transformer_stack(x: float, y: float, layers: int = 4) -> str:
    parts = ['<g data-component="illustration" data-illustration="transformer-stack">']
    for index in range(layers - 1, -1, -1):
        ox, oy = index * 6, -index * 6
        layer_box = Box(f"transformer_layer_{index+1}_text", "text", x+ox+10, y+oy+14, 120, 15, 0, "transformer_stack_art", "layer-label")
        parts.append(f'<rect x="{x+ox}" y="{y+oy}" width="140" height="42" rx="10" fill="#{["dbeafe","ede9fe","cffafe","dcfce7"][index%4]}" stroke="#60a5fa"/>{render_text_block(layer_box, f"Transformer {index+1}", 11, 14, 1, "middle", fill="#1A1A1A", weight=700)}')
    parts.append('</g>')
    return "".join(parts)


def draw_probability_bars(x: float, y: float, items: Sequence[tuple[str, float]], width: float = 230) -> str:
    parts = ['<g data-component="illustration" data-illustration="probability-bars">']
    maximum = max((value for _, value in items), default=1) or 1
    for index, (label, value) in enumerate(items):
        yy = y + index * 38
        fill = "#f97316" if value == maximum else "#2563eb"
        label_box = Box(f"probability_{index+1}_label", "text", x, yy+3, 54, 15, 0, "probability_bars_art", "bar-label")
        value_box = Box(f"probability_{index+1}_value", "text", x+width+8, yy+3, 38, 15, 0, "probability_bars_art", "bar-value")
        parts.append(f'{render_text_block(label_box, label, 11, 14, 1, "start", fill="#5C5852")}'
                     f'<rect x="{x+65}" y="{yy}" width="{width-65}" height="20" rx="4" fill="#D6CFC2"/>'
                     f'<rect class="anim-bar-grow" x="{x+65}" y="{yy}" width="{(width-65)*value/maximum:.1f}" height="20" rx="4" fill="{fill}" opacity=".88"/>'
                     f'{render_text_block(value_box, f"{value:.0%}", 11, 14, 1, "start", fill=fill, weight=750)}')
    parts.append('</g>')
    return "".join(parts)


def draw_embedding_space(x: float, y: float, w: float, h: float, points: Sequence[tuple]) -> str:
    parts = [f'<g id="embedding_space_art" data-component="illustration" data-illustration="embedding-space"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="20" fill="#fff" stroke="#cbd5e1"/><path class="anim-line-grow" d="M{x+45},{y+h-40}H{x+w-30}" stroke="#94a3b8" stroke-width="1.3"/><path d="M{x+45},{y+h-40}V{y+30}" stroke="#94a3b8" stroke-width="1.3" marker-end="url(#arrow)"/><ellipse class="anim-path-draw" pathLength="1" cx="{x+w*.28}" cy="{y+h*.34}" rx="105" ry="82" fill="none" stroke="#5C5852" stroke-dasharray="7 6"/><ellipse class="anim-path-draw" pathLength="1" cx="{x+w*.69}" cy="{y+h*.67}" rx="115" ry="70" fill="none" stroke="#5C5852" stroke-dasharray="7 6"/>']
    colors = {"royal": "#7c3aed", "animal": "#059669", "drink": "#ea580c", "default": "#2563eb"}
    occupied: list[Box] = []
    offsets = {"top-right": (10, -18), "bottom-right": (10, 8), "top-left": (-74, -18), "bottom-left": (-74, 8)}
    for index, point in enumerate(points):
        label, px, py, group, *position = point
        cx, cy = x + 45 + px * (w - 85), y + 25 + py * (h - 75)
        color = colors.get(group, colors["default"])
        requested = position[0] if position else ("top-right" if index % 2 == 0 else "bottom-right")
        ox, oy = offsets.get(requested, offsets["top-right"])
        label_box = Box(f"semantic_{slugify(label)}_label", "text", cx+ox, cy+oy, 68, 16, 0, "embedding_space_art", "point-label")
        for prior in occupied:
            if boxes_overlap(label_box, prior, 3):
                label_box = Box(label_box.id, label_box.type, label_box.x, prior.bottom+5, label_box.w, label_box.h, 0, label_box.parent_id, label_box.role)
        occupied.append(label_box)
        parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="7" fill="{color}"/>{render_text_block(label_box, label, 11, 14, 1, "start", fill="#1A1A1A", weight=650)}')
    parts.append('</g>')
    return "".join(parts)


def draw_noise_grid(x: float, y: float, w: float, h: float, density: int = 8) -> str:
    dots = []
    for row in range(density):
        for col in range(density):
            opacity = .18 + ((row * 7 + col * 3) % 7) * .08
            dots.append(f'<circle cx="{x+(col+.5)*w/density:.1f}" cy="{y+(row+.5)*h/density:.1f}" r="2.2" fill="#64748b" opacity="{opacity:.2f}"/>')
    return f'<g data-component="illustration" data-illustration="noise-grid"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="#f8fafc" stroke="#e2e8f0"/>{"".join(dots)}</g>'


def draw_denoise_sequence(x: float, y: float, steps: int = 4) -> str:
    parts = ['<g data-component="illustration" data-illustration="denoise-sequence">']
    for index in range(steps):
        xx = x + index * 92
        parts.append(f'<rect x="{xx}" y="{y}" width="72" height="72" rx="13" fill="#{["e2e8f0","dbeafe","bfdbfe","93c5fd"][min(index,3)]}" stroke="#cbd5e1"/><circle cx="{xx+36}" cy="{y+36}" r="{8+index*5}" fill="#2563eb" opacity="{.22+index*.14}"/>')
        if index < steps - 1:
            parts.append(draw_arrow(xx + 74, y + 36, xx + 88, y + 36))
    parts.append('</g>')
    return "".join(parts)


def draw_coffee_stage_icon(x: float, y: float, kind: str, scale: float = 1.0) -> str:
    s = scale
    if kind == "plant":
        art = f'<path d="M{x},{y+58*s}V{y+18*s}" stroke="#15803d" stroke-width="{4*s}"/><ellipse cx="{x-15*s}" cy="{y+30*s}" rx="{17*s}" ry="{8*s}" fill="#4ade80" transform="rotate(28 {x-15*s} {y+30*s})"/><ellipse cx="{x+15*s}" cy="{y+18*s}" rx="{17*s}" ry="{8*s}" fill="#22c55e" transform="rotate(-28 {x+15*s} {y+18*s})"/><circle cx="{x+10*s}" cy="{y+39*s}" r="{6*s}" fill="#dc2626"/>'
    elif kind == "cherry":
        art = f'<path d="M{x},{y+12*s}Q{x+5*s},{y-2*s} {x+18*s},{y-8*s}" fill="none" stroke="#15803d" stroke-width="{3*s}"/><circle cx="{x-8*s}" cy="{y+28*s}" r="{17*s}" fill="#dc2626"/><circle cx="{x+18*s}" cy="{y+25*s}" r="{17*s}" fill="#ef4444"/>'
    elif kind == "roast":
        art = f'<path d="M{x},{y+52*s}C{x-25*s},{y+25*s} {x-5*s},{y+14*s} {x},{y}C{x+7*s},{y+19*s} {x+28*s},{y+24*s} {x},{y+52*s}Z" fill="#f97316"/><path d="M{x},{y+46*s}C{x-10*s},{y+32*s} {x},{y+25*s} {x+2*s},{y+17*s}C{x+15*s},{y+34*s} {x+10*s},{y+40*s} {x},{y+46*s}Z" fill="#fde68a"/>'
    elif kind == "grind":
        art = f'<rect x="{x-24*s}" y="{y+12*s}" width="{48*s}" height="{45*s}" rx="{8*s}" fill="#64748b"/><path d="M{x-17*s},{y+12*s}L{x-10*s},{y-6*s}H{x+10*s}L{x+17*s},{y+12*s}" fill="#94a3b8"/><circle cx="{x}" cy="{y+35*s}" r="{11*s}" fill="#e2e8f0"/><path d="M{x+8*s},{y-5*s}H{x+30*s}V{y+4*s}" fill="none" stroke="#475569" stroke-width="{4*s}"/>'
    else:
        art = f'<path d="M{x-27*s},{y+10*s}H{x+22*s}L{x+17*s},{y+53*s}Q{x},{y+65*s} {x-22*s},{y+53*s}Z" fill="#fff" stroke="#2563eb" stroke-width="{3*s}"/><path d="M{x+22*s},{y+20*s}Q{x+42*s},{y+20*s} {x+31*s},{y+39*s}Q{x+24*s},{y+45*s} {x+18*s},{y+40*s}" fill="none" stroke="#2563eb" stroke-width="{3*s}"/><ellipse cx="{x-2*s}" cy="{y+13*s}" rx="{20*s}" ry="{7*s}" fill="#713f12"/><path d="M{x-12*s},{y+3*s}Q{x-18*s},{y-10*s} {x-8*s},{y-18*s} M{x+3*s},{y+2*s}Q{x-3*s},{y-12*s} {x+7*s},{y-20*s}" fill="none" stroke="#cbd5e1" stroke-width="{2*s}"/>'
    return f'<g data-component="illustration" data-illustration="coffee-{escape(kind)}">{art}</g>'


def draw_campus_icon(x: float, y: float, scale: float = 1.0) -> str:
    s = scale
    return f'''<g data-component="illustration" data-illustration="campus">
      <polygon points="{x},{y} {x+70*s},{y-38*s} {x+140*s},{y}" fill="#dbeafe" stroke="#2563eb" stroke-width="{2*s}"/>
      <rect x="{x+12*s}" y="{y}" width="{116*s}" height="{64*s}" rx="{4*s}" fill="#eff6ff" stroke="#2563eb" stroke-width="{2*s}"/>
      {''.join(f'<rect x="{x+(25+i*28)*s}" y="{y+17*s}" width="{14*s}" height="{47*s}" fill="#fff" stroke="#93c5fd"/>' for i in range(4))}
      <rect x="{x+60*s}" y="{y+30*s}" width="{20*s}" height="{34*s}" rx="{10*s}" fill="#bfdbfe"/>
      <path d="M{x-16*s},{y+64*s}H{x+156*s}" stroke="#2563eb" stroke-width="{4*s}"/>
    </g>'''


def draw_video_platform_card(x: float, y: float, label: str, value: float, scale: float, color: str = "#2563eb") -> str:
    bar_width = max(18, 170 * scale)
    return f'''<g data-component="illustration" data-illustration="video-platform">
      <rect x="{x}" y="{y}" width="230" height="120" rx="20" fill="#fff" stroke="#dbeafe" filter="url(#soft-shadow)"/>
      <circle cx="{x+35}" cy="{y+35}" r="19" fill="{color}" opacity=".14"/><polygon points="{x+30},{y+26} {x+30},{y+44} {x+45},{y+35}" fill="{color}"/>
      <text x="{x+66}" y="{y+32}" fill="#334155" font-size="15" font-weight="750">{escape(label)}</text><text x="{x+66}" y="{y+58}" fill="{color}" font-size="26" font-weight="850">{value:g}×</text>
      <rect x="{x+22}" y="{y+83}" width="186" height="16" rx="8" fill="#e2e8f0"/><rect x="{x+22}" y="{y+83}" width="{bar_width}" height="16" rx="8" fill="{color}"/>
    </g>'''


def draw_feedback_loop(x: float, y: float, w: float, h: float, labels: Sequence[str]) -> str:
    labels = list(labels) or ["上下文", "预测", "追加"]
    parts = [f'<g data-component="illustration" data-illustration="feedback-loop" data-feedback="true"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="20" fill="#fff" stroke="#fecdd3" stroke-dasharray="7 6"/>']
    step_w = (w - 50) / len(labels)
    for index, label in enumerate(labels):
        xx = x + 18 + index * step_w
        parts.append(f'<rect x="{xx}" y="{y+30}" width="{step_w-14}" height="48" rx="13" fill="#fff1f2"/><text x="{xx+(step_w-14)/2}" y="{y+59}" text-anchor="middle" fill="#be123c" font-size="12" font-weight="700">{escape(label)}</text>')
        if index < len(labels)-1:
            parts.append(draw_arrow(xx+step_w-14, y+54, xx+step_w+1, y+54, "straight"))
    parts.append(draw_curved_arrow(f'M{x+w-24},{y+h-20} C{x+w-15},{y+h+30} {x+20},{y+h+30} {x+22},{y+h-20}', "", "feedback"))
    parts.append('</g>')
    return "".join(parts)


def draw_tooltip_data(description: str) -> str:
    return f'data-tooltip="{escape(description, quote=True)}"'


# ---------------------------------------------------------------------------
# Box-aware component API
# ---------------------------------------------------------------------------

def _box_attrs(box: Box) -> str:
    return (
        f'data-layout-box="true" data-box-type="{box.type}" '
        f'data-bbox="{box.x:.1f},{box.y:.1f},{box.w:.1f},{box.h:.1f}" '
        f'data-parent="{escape(box.parent_id, quote=True)}" data-role="{escape(box.role, quote=True)}"'
    )


def draw_panel_box(box: Box, title: str, theme: str = "blue", subtitle: str = "",
                   *, title_height: float = 48) -> ComponentResult:
    """Draw a panel whose title strip and content area can never overlap."""
    bg, color, border = PALETTES.get(theme, PALETTES["blue"])
    title_lines = wrap_text(title, max(8, int((box.w - 72) / 16)), 1)
    title_box = Box(f"{box.id}_title", "text", box.x + 42, box.y + 16,
                    box.w - 62, 24, 0, box.id, "panel-title")
    subtitle_box = Box(f"{box.id}_subtitle", "text", box.x + 22, box.y + title_height,
                       box.w - 44, 18, 0, box.id, "panel-subtitle")
    subtitle_svg = ""
    children = [title_box]
    if subtitle:
        subtitle_svg = render_multiline_text(
            subtitle_box.x, subtitle_box.y, wrap_text(subtitle, max(8, int(subtitle_box.w / 12)), 1),
            11, 15, "start", fill="#64748b",
        )
        children.append(subtitle_box)
    svg = f'''<g id="{escape(box.id)}" data-component="panel" {_box_attrs(box)}>
      <rect x="{box.x}" y="{box.y}" width="{box.w}" height="{box.h}" rx="14" fill="{bg}" stroke="{border}" stroke-width="1.5"/>
      <rect x="{box.x}" y="{box.y}" width="{box.w}" height="{title_height}" rx="14" fill="{color}" opacity=".07"/>
      <path d="M{box.x},{box.y+title_height} H{box.right}" stroke="{border}" stroke-width="1"/>
      <circle cx="{box.x+24}" cy="{box.y+27}" r="6" fill="{color}" opacity=".22"/>
      <circle cx="{box.x+24}" cy="{box.y+27}" r="3" fill="{color}"/>
      <g id="{title_box.id}" {_box_attrs(title_box)}>{render_multiline_text(title_box.x, title_box.y, title_lines, 16, 20, "start", fill=color, weight=800)}</g>
      {f'<g id="{subtitle_box.id}" {_box_attrs(subtitle_box)}>{subtitle_svg}</g>' if subtitle else ''}
    </g>'''
    return ComponentResult(svg, box, children)


def draw_mini_icon(kind: str, box: Box, color: str = "#2563eb",
                   css_class: str = "") -> ComponentResult:
    """Small geometric icons constrained to the supplied square bbox."""
    size = min(box.w, box.h)
    cx, cy = box.x + box.w / 2, box.y + box.h / 2
    r = size * .34
    klass = f' class="{escape(css_class, quote=True)}"' if css_class else ""
    if kind in {"token", "input"}:
        art = f'<rect x="{cx-r}" y="{cy-r*.72}" width="{2*r}" height="{1.44*r}" rx="{r*.22}" fill="{color}" opacity=".16" stroke="{color}"/><path d="M{cx-r*.58},{cy}H{cx+r*.58}" stroke="{color}" stroke-width="2"/>'
    elif kind in {"transformer", "layers"}:
        art = "".join(f'<rect x="{cx-r+i*3}" y="{cy-r+i*5}" width="{1.65*r}" height="{.55*r}" rx="4" fill="{color}" opacity="{.22+i*.14}"/>' for i in range(4))
    elif kind in {"vector", "embedding"}:
        art = "".join(f'<circle cx="{cx-r*.65+i*r*.45}" cy="{cy+(i%2-.5)*r*.55}" r="{r*.15}" fill="{color}" opacity="{.45+i*.12}"/>' for i in range(4))
    elif kind in {"probability", "bars"}:
        art = "".join(f'<rect x="{cx-r}" y="{cy-r+i*r*.48}" width="{r*(.55+i*.34)}" height="{r*.20}" rx="3" fill="{color}" opacity="{.35+i*.17}"/>' for i in range(4))
    elif kind == "campus":
        art = f'<path d="M{cx-r},{cy-r*.18} L{cx},{cy-r*.82} L{cx+r},{cy-r*.18}Z" fill="{color}" opacity=".18" stroke="{color}"/><rect x="{cx-r*.82}" y="{cy-r*.16}" width="{1.64*r}" height="{1.0*r}" rx="3" fill="none" stroke="{color}"/><path d="M{cx-r*.48},{cy-r*.12}V{cy+r*.7}M{cx},{cy-r*.12}V{cy+r*.7}M{cx+r*.48},{cy-r*.12}V{cy+r*.7}" stroke="{color}"/>'
    elif kind == "video":
        art = f'<rect x="{cx-r}" y="{cy-r*.65}" width="{2*r}" height="{1.3*r}" rx="{r*.25}" fill="{color}" opacity=".16" stroke="{color}"/><path d="M{cx-r*.22},{cy-r*.34} L{cx+r*.42},{cy} L{cx-r*.22},{cy+r*.34}Z" fill="{color}"/>'
    else:
        art = f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{color}" opacity=".15"/><circle cx="{cx}" cy="{cy}" r="{r*.34}" fill="{color}"/>'
    svg = f'<g id="{escape(box.id)}" data-component="illustration" data-illustration="mini-{escape(kind)}" {_box_attrs(box)}{klass}>{art}</g>'
    return ComponentResult(svg, box)


def draw_card_box(box: Box, label: str, description: str = "", style: str = "blue",
                  *, badge: str = "", icon_kind: str | None = None, tooltip: str = "",
                  css_class: str = "hover-lift transition-smooth",
                  reserve_icon_space: bool = False) -> ComponentResult:
    """Card with fixed icon, label and two-line description zones."""
    _, color, border = PALETTES.get(style, PALETTES["blue"])
    zones = place_icon_and_text(box, min(42, max(36, box.h * .25)), 10)
    icon_box = zones["icon"]
    label_box = zones["label"]
    body_box = zones["description"]
    # Compact cards without icons give their label/body the full vertical area.
    if not icon_kind and not reserve_icon_space:
        compact = box.h < 100
        label_top = box.y + (14 if compact else (46 if badge else 22))
        label_height = 24 if compact else 34
        label_box = Box(label_box.id, "text", box.x + box.padding, label_top,
                        box.w - 2*box.padding, label_height, 0, box.id, "label")
        body_box = Box(body_box.id, "text", box.x + box.padding, label_box.bottom + 8,
                       box.w - 2*box.padding, max(0, box.bottom-14-label_box.bottom-8),
                       0, box.id, "description")
    max_label_chars = max(4, int(label_box.w / 15))
    label_lines = wrap_text(safe_label(label, max_label_chars), max_label_chars, 2)
    body_lines = wrap_text(description, max(6, int(body_box.w / 12)), 2)
    tooltip_text = tooltip or description or label
    icon_svg = ""
    child_boxes = [label_box, body_box]
    if icon_kind:
        icon_result = draw_mini_icon(icon_kind, icon_box, color)
        icon_svg = icon_result.svg
        child_boxes.insert(0, icon_box)
    badge_svg = ""
    if badge:
        badge_box = Box(f"{box.id}_badge", "icon", box.right-46, box.y+12, 30, 24,
                        0, box.id, "badge")
        badge_svg = f'<g id="{badge_box.id}" {_box_attrs(badge_box)}>{draw_badge(badge_box.x, badge_box.y, badge, color)}</g>'
        child_boxes.append(badge_box)
    svg = f'''<g id="{escape(box.id)}" data-component="card" {_box_attrs(box)}
      data-tooltip="{escape(tooltip_text, quote=True)}" class="{escape(css_class, quote=True)}">
      <title>{escape(tooltip_text)}</title>
      <rect x="{box.x}" y="{box.y}" width="{box.w}" height="{box.h}" rx="13" fill="#EFEAE0" stroke="{border}" stroke-width="1.2"/>
      <rect x="{box.x}" y="{box.y}" width="{box.w}" height="4" rx="2" fill="{color}" opacity=".82"/>
      {icon_svg}
      {render_text_block(label_box, safe_label(label, max_label_chars), 17 if box.h >= 100 else 15, 20, 2, 'middle', fill='#1A1A1A', weight=780)}
      {render_text_block(body_box, description, 12.5 if box.h >= 100 else 11.5, 16, 2, 'middle', fill='#5C5852') if description and body_box.h >= 14 else ''}
      {badge_svg}
    </g>'''
    return ComponentResult(svg, box, child_boxes)


def draw_arrow_between(source_box: Box, target_box: Box, side_from: str = "auto",
                       side_to: str = "auto", style: str = "straight", *,
                       arrow_id: str = "", label: str = "",
                       css_class: str = "anim-path-draw") -> ComponentResult:
    mode = "dashed_feedback" if style == "dashed_feedback" else style
    path = route_arrow(source_box, target_box, mode, side_from, side_to, 6)
    color = "#CD6F47" if style == "dashed_feedback" else "#1A1A1A"
    marker = "arrow-feedback" if style == "dashed_feedback" else "arrow"
    dash = ' stroke-dasharray="9 7"' if style == "dashed_feedback" else ""
    arrow_id = arrow_id or f"arrow_{source_box.id}_{target_box.id}"
    xs = [source_box.center.x, target_box.center.x]
    ys = [source_box.center.y, target_box.center.y]
    bbox = Box(arrow_id, "arrow", min(xs), min(ys), max(1, abs(xs[1]-xs[0])),
               max(1, abs(ys[1]-ys[0])), 0, "", "connector")
    label_svg = ""
    if label:
        lx, ly = (source_box.center.x+target_box.center.x)/2, (source_box.center.y+target_box.center.y)/2-10
        label_svg = f'<text x="{lx:.1f}" y="{ly:.1f}" text-anchor="middle" fill="#64748b" font-size="11">{escape(label)}</text>'
    flow_class = "anim-dash-flow" if style == "dashed_feedback" else css_class
    svg = f'<g id="{escape(arrow_id)}" data-component="connector" data-curved="{str(style in {"curved", "dashed_feedback"}).lower()}" data-arrow-source="{source_box.id}" data-arrow-target="{target_box.id}"><path class="edge-line {escape(flow_class)}" pathLength="1" d="{path}" fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round" marker-end="url(#{marker})"{dash}/>{label_svg}</g>'
    return ComponentResult(svg, bbox)


def draw_callout_box(box: Box, title: str, body: str, style: str = "orange") -> ComponentResult:
    return draw_card_box(box, title, body, style, icon_kind=None, css_class="hover-highlight transition-smooth")


def draw_timeline_event_card(box: Box, year: str, title: str, description: str,
                             *, badge: str = "", tooltip: str = "",
                             css_class: str = "anim-fade-soft") -> ComponentResult:
    """Three-zone timeline card: year, event title and two-line description."""
    year_box = Box(f"{box.id}_year", "text", box.x+16, box.y+20, box.w-80, 25, 0, box.id, "event-year")
    title_box = Box(f"{box.id}_event_title", "text", box.x+16, box.y+53, box.w-32, 22, 0, box.id, "event-title")
    body_box = Box(f"{box.id}_description", "text", box.x+16, box.y+84, box.w-32, 38, 0, box.id, "description")
    badge_box = Box(f"{box.id}_badge", "icon", box.right-46, box.y+12, 30, 24, 0, box.id, "badge")
    tooltip_text = tooltip or description or title
    badge_svg = f'<g id="{badge_box.id}" {_box_attrs(badge_box)}>{draw_badge(badge_box.x, badge_box.y, badge, "#1A1A1A")}</g>' if badge else ""
    svg = f'''<g id="{escape(box.id)}" data-component="card" {_box_attrs(box)} data-tooltip="{escape(tooltip_text, quote=True)}" class="{escape(css_class, quote=True)}">
      <title>{escape(tooltip_text)}</title>
      <rect x="{box.x}" y="{box.y}" width="{box.w}" height="{box.h}" rx="13" fill="#EFEAE0" stroke="#1A1A1A" stroke-width="1.2"/>
      <rect x="{box.x}" y="{box.y}" width="{box.w}" height="4" rx="2" fill="#1A1A1A" opacity=".82"/>
      {render_text_block(year_box, year, 20, 24, 1, 'start', fill='#1A1A1A', weight=800, css_class='editorial-title')}
      {render_text_block(title_box, title, 15, 19, 1, 'start', fill='#1A1A1A', weight=780)}
      {render_text_block(body_box, description, 11.5, 15, 2, 'start', fill='#5C5852')}
      {badge_svg}
    </g>'''
    children = [year_box, title_box, body_box] + ([badge_box] if badge else [])
    return ComponentResult(svg, box, children)


def draw_annotation_band(x: float, y: float, w: float, text: str, *, keyword: str = "") -> str:
    """One restrained editorial explanation strip, limited to two lines."""
    band_id = f"annotation_{int(x)}_{int(y)}"
    label_box = Box(f"{band_id}_label", "text", x+24, y+20, 104, 18, 0, band_id, "annotation-label")
    label = render_text_block(label_box, "ANNOTATION", 12, 15, 1, "start", fill="#CD6F47", weight=800)
    body_width = w - 176 - (220 if keyword else 0)
    body_box = Box(f"{band_id}_body", "text", x+150, y+18, body_width, 34, 0, band_id, "annotation-body")
    body = render_text_block(body_box, text, 15, 19, 2, "start", fill="#1A1A1A", weight=600)
    key_box = Box(f"{band_id}_keyword", "text", x+w-214, y+18, 190, 24, 0, band_id, "annotation-keyword")
    key = render_text_block(key_box, keyword, 18, 22, 1, "end", fill="#CD6F47", weight=800, css_class="editorial-title") if keyword else ""
    return f'<g id="{band_id}" data-component="annotation" class="anim-fade-soft"><rect x="{x}" y="{y}" width="{w}" height="58" rx="10" fill="#E5DFD2" stroke="#1A1A1A" stroke-width="1.2"/>{label}{body}{key}</g>'


def draw_micro_callout(x: float, y: float, text: str, *, width: float = 170) -> str:
    callout_id = f"callout_{int(x)}_{int(y)}"
    text_box = Box(f"{callout_id}_text", "text", x+32, y-7, max(40, width-32), 18, 0, callout_id, "callout-text")
    return f'<g id="{callout_id}" data-component="callout" class="anim-fade-soft"><path class="anim-line-grow" d="M{x},{y}h24" stroke="#CD6F47" stroke-width="2"/>{render_text_block(text_box, text, 12, 15, 1, "start", fill="#5C5852", weight=650)}</g>'


def draw_formula_chain(boxes: Sequence[Box], items: Sequence[tuple[str, str]],
                       *, vertical: bool = False) -> ComponentResult:
    parts: list[str] = []
    children: list[Box] = []
    for index, (box, (title, body)) in enumerate(zip(boxes, items)):
        card = draw_card_box(box, title, body, ["green", "purple", "orange"][index % 3],
                             css_class="anim-fade-soft hover-highlight transition-smooth")
        parts.append(card.svg)
        children.extend(card.boxes)
        if index < min(len(boxes), len(items))-1:
            arrow = draw_arrow_between(box, boxes[index+1], "bottom" if vertical else "right",
                                       "top" if vertical else "left", "straight",
                                       arrow_id=f"formula_arrow_{index+1}", label="×",
                                       css_class="anim-line-grow")
            parts.append(arrow.svg)
    if boxes:
        x, y = min(b.x for b in boxes), min(b.y for b in boxes)
        right, bottom = max(b.right for b in boxes), max(b.bottom for b in boxes)
        parent = Box("formula_chain", "illustration", x, y, right-x, bottom-y, 0, "", "formula-chain")
    else:
        parent = Box("formula_chain", "illustration", 0, 0, 0, 0)
    return ComponentResult("".join(parts), parent, children)
