"""Build a self-contained SVG document from the renderer's inline SVG.

The HTML preview and standalone SVG share exactly the same scene geometry.  This
module only adds document-level accessibility, editorial styling and safe CSS
animations; it never moves nodes or recalculates layout.
"""

from __future__ import annotations

import re
from html import escape

from .svg_animation_styles import SVG_ANIMATION_CSS


EDITORIAL_SVG_CSS = r"""
:root {
  --paper: #EFEAE0; --paper-deep: #E5DFD2; --ink: #1A1A1A;
  --muted: #5C5852; --accent: #CD6F47;
}
text { font-family: Inter, "Noto Sans SC", "Microsoft YaHei", Arial, sans-serif; }
.editorial-title, #scene_title text[data-title="true"] {
  font-family: "Noto Serif SC", "Source Han Serif SC", "Songti SC", SimSun, Georgia, serif;
}
.edge-line, .connector { fill: none; stroke-linecap: round; stroke-linejoin: round; }
"""


# Old colors are normalized at the document boundary so both legacy open-domain
# renderers and the five fixed scenes inherit one restrained visual system.
EDITORIAL_COLOR_MAP = {
    "#ffffff": "#EFEAE0", "#fff": "#EFEAE0", "#f8fafc": "#E5DFD2",
    "#eff6ff": "#EFEAE0", "#f5f3ff": "#EFEAE0", "#fff7ed": "#EFEAE0",
    "#ecfdf5": "#EFEAE0", "#fdf2f8": "#EFEAE0", "#f3f0ff": "#E5DFD2",
    "#dbeafe": "#E5DFD2", "#ede9fe": "#E5DFD2", "#ffedd5": "#E5DFD2",
    "#d1fae5": "#E5DFD2", "#fce7f3": "#E5DFD2", "#e2e8f0": "#D6CFC2",
    "#cbd5e1": "#B9B1A5", "#94a3b8": "#8A837A", "#64748b": "#5C5852",
    "#475569": "#5C5852", "#334155": "#1A1A1A", "#172033": "#1A1A1A",
    "#0f172a": "#1A1A1A", "#1e3a8a": "#1A1A1A", "#1d4ed8": "#1A1A1A",
    "#2563eb": "#1A1A1A", "#60a5fa": "#5C5852", "#93c5fd": "#8A837A",
    "#bfdbfe": "#D6CFC2", "#7c3aed": "#1A1A1A", "#059669": "#1A1A1A",
    "#15803d": "#1A1A1A", "#166534": "#1A1A1A", "#34d399": "#5C5852",
    "#22c55e": "#5C5852", "#4ade80": "#D6CFC2", "#dc2626": "#CD6F47",
    "#ef4444": "#CD6F47", "#db2777": "#1A1A1A", "#e11d48": "#CD6F47",
    "#be123c": "#CD6F47", "#fecdd3": "#B9B1A5", "#fff1f2": "#E5DFD2",
    "#ea580c": "#CD6F47", "#f97316": "#CD6F47", "#fb923c": "#CD6F47",
    "#fed7aa": "#D6CFC2", "#fde68a": "#E5DFD2", "#713f12": "#5C5852",
    "#9a3412": "#1A1A1A", "#78716c": "#5C5852", "#475569": "#5C5852",
    "#cffafe": "#E5DFD2", "#dcfce7": "#E5DFD2", "#93c5fd": "#D6CFC2",
    "#eef2f7": "#E5DFD2", "#dfe7f1": "#B9B1A5", "#d6cfc2": "#D6CFC2",
}


def apply_editorial_palette(markup: str) -> str:
    """Normalize legacy literal colors without touching geometry or IDs."""
    result = markup
    # Longest strings first prevents #fff from partially replacing #ffffff.
    for old in sorted(EDITORIAL_COLOR_MAP, key=len, reverse=True):
        result = re.sub(re.escape(old), EDITORIAL_COLOR_MAP[old], result, flags=re.IGNORECASE)
    safe_animation_names = {
        "anim-stroke-draw": "anim-path-draw", "anim-line-flow": "anim-dash-flow",
        "anim-path-emphasis": "anim-stroke-focus", "anim-fade-in-up": "anim-fade-soft",
        "anim-fade-in-scale": "anim-fade-soft", "anim-fade-in": "anim-fade-soft",
        "anim-scale-in": "anim-fade-soft", "anim-pop": "anim-fade-soft",
        "anim-float": "anim-fade-soft", "anim-breathe": "anim-stroke-focus",
        "anim-pulse": "anim-stroke-focus", "anim-rotate-slow": "anim-stroke-focus", "hover-lift": "hover-highlight",
        "anim-tilt-hover": "hover-highlight", "ease-elastic": "ease-out",
    }
    for old, new in safe_animation_names.items():
        result = result.replace(old, new)
    return result


class SVGDocument:
    """Convert one inline SVG fragment into a browser-openable SVG file."""

    SVG_PATTERN = re.compile(r"<svg\b[^>]*>.*?</svg>", re.IGNORECASE | re.DOTALL)

    def build(self, html: str, title: str, description: str = "") -> str:
        match = self.SVG_PATTERN.search(html)
        if not match:
            raise ValueError("rendered HTML does not contain an inline SVG")
        svg = apply_editorial_palette(match.group(0))
        svg = self._normalize_root(svg)
        svg = self._remove_external_images(svg)
        svg = self._normalize_path_animations(svg)
        svg = self._inject_accessibility(svg, title, description)
        svg = svg.replace(">", f"><style><![CDATA[{EDITORIAL_SVG_CSS}{SVG_ANIMATION_CSS}]]></style>", 1)
        return '<?xml version="1.0" encoding="UTF-8"?>\n' + svg + "\n"

    @staticmethod
    def _normalize_root(svg: str) -> str:
        root = re.match(r"<svg\b[^>]*>", svg, re.IGNORECASE)
        if not root:
            return svg
        tag = root.group(0)
        viewbox = re.search(r'viewBox=["\']\s*0\s+0\s+([\d.]+)\s+([\d.]+)["\']', tag, re.I)
        width, height = (viewbox.group(1), viewbox.group(2)) if viewbox else ("1500", "950")
        attrs = tag[:-1]
        if "xmlns=" not in attrs:
            attrs += ' xmlns="http://www.w3.org/2000/svg"'
        if not re.search(r'\bwidth=', attrs, re.I):
            attrs += f' width="{width}"'
        if not re.search(r'\bheight=', attrs, re.I):
            attrs += f' height="{height}"'
        attrs = re.sub(r'\s(?:class|role|aria-labelledby|data-state)=["\'][^"\']*["\']', '', attrs)
        attrs += ' class="standalone-svg" data-state="animated" role="img" aria-labelledby="title desc"'
        return attrs + ">" + svg[root.end():]

    @staticmethod
    def _remove_external_images(svg: str) -> str:
        # Standalone SVG must not depend on generated PNG backgrounds.  The
        # editorial paper rectangle remains deterministic and fully vector.
        return re.sub(
            r'<image\b[^>]*(?:/>|>\s*</image>)',
            '<rect id="diagram-background" data-background-mode="none" x="0" y="0" width="100%" height="100%" fill="#EFEAE0"/>',
            svg, flags=re.IGNORECASE | re.DOTALL,
        )

    @staticmethod
    def _normalize_path_animations(svg: str) -> str:
        def update(match: re.Match[str]) -> str:
            tag = match.group(0)
            if not any(name in tag for name in ("anim-path-draw", "anim-dash-flow")):
                return tag
            if "pathLength=" in tag:
                return tag
            return (tag[:-2] + ' pathLength="1"/>' if tag.endswith("/>")
                    else tag[:-1] + ' pathLength="1">')
        return re.sub(r'<path\b[^>]*>', update, svg, flags=re.IGNORECASE)

    @staticmethod
    def _inject_accessibility(svg: str, title: str, description: str) -> str:
        svg = re.sub(r'<title\b[^>]*>.*?</title>', '', svg, flags=re.I | re.S)
        svg = re.sub(r'<desc\b[^>]*>.*?</desc>', '', svg, flags=re.I | re.S)
        accessible = f'<title id="title">{escape(title)}</title><desc id="desc">{escape(description or title)}</desc>'
        return svg.replace(">", ">" + accessible, 1)
