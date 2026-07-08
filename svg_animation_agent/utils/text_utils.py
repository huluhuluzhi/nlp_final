"""Stable mixed Chinese/English text wrapping and SVG text rendering."""

from __future__ import annotations

import math
import re
from html import escape
from typing import NamedTuple, Sequence, TYPE_CHECKING

if TYPE_CHECKING:
    from renderers.layout_types import Box


class TextBox(NamedTuple):
    width: float
    height: float
    lines: list[str]


def slugify(text: str, prefix: str = "item") -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")
    return slug or prefix


def is_chinese_char(ch: str) -> bool:
    return bool(ch) and "\u4e00" <= ch <= "\u9fff"


def detect_language(text: str) -> str:
    return "zh" if any(is_chinese_char(ch) for ch in text) else "en"


def truncate(text: str, length: int = 80) -> str:
    clean = " ".join(str(text).strip().split())
    return clean if len(clean) <= length else clean[: max(1, length - 3)].rstrip() + "..."


def safe_label(text: str, max_chars: int = 8) -> str:
    clean = " ".join(str(text).strip().split())
    if detect_language(clean) == "en":
        words = clean.split()
        return clean if len(words) <= max_chars else " ".join(words[:max_chars]) + "…"
    return clean if len(clean) <= max_chars else clean[:max_chars].rstrip() + "…"


def truncate_label(text: str, max_len: int = 16) -> str:
    return safe_label(text, max_len if detect_language(text) == "zh" else max(1, max_len // 2))


def _display_units(token: str) -> float:
    return sum(1.0 if is_chinese_char(ch) else 0.58 if ch.isascii() else 0.9 for ch in token)


def _mixed_tokens(text: str) -> list[str]:
    # Chinese characters are independent wrap opportunities; contiguous Latin
    # words stay intact. Spaces are not emitted as standalone tokens.
    return re.findall(r"[\u4e00-\u9fff]|[A-Za-z0-9_+×≈.:/-]+|[^\s]", text)


def wrap_text(text: str, max_chars_per_line: int, max_lines: int | None = None) -> list[str]:
    clean = " ".join(str(text).strip().split())
    if not clean:
        return [""]
    limit = max(1.0, float(max_chars_per_line))
    lines: list[str] = []
    current = ""
    width = 0.0
    for token in _mixed_tokens(clean):
        token_width = _display_units(token)
        latin_join = bool(current and current[-1].isascii() and token[0].isascii() and
                          current[-1].isalnum() and token[0].isalnum())
        joiner = " " if latin_join else ""
        join_width = .58 if joiner else 0
        if current and width + join_width + token_width > limit:
            lines.append(current)
            current, width = token, token_width
        else:
            current += joiner + token
            width += join_width + token_width
    if current:
        lines.append(current)
    if max_lines and len(lines) > max_lines:
        lines = lines[:max_lines]
        last = lines[-1].rstrip(".。…")
        while last and _display_units(last + "...") > limit:
            last = last[:-1]
        lines[-1] = last + "..."
    return lines or [clean]


def estimate_text_size(lines: Sequence[str], font_size: float, line_height: float | None = None) -> tuple[float, float]:
    line_height = line_height or font_size * 1.35
    width = max((_display_units(line) * font_size for line in lines), default=0)
    return math.ceil(width), math.ceil(max(1, len(lines)) * line_height)


def estimate_text_box(text: str, font_size: int = 14, max_width: int = 180) -> TextBox:
    chars = max(2, int(max_width / max(1, font_size)))
    lines = wrap_text(text, chars)
    width, height = estimate_text_size(lines, font_size, font_size * 1.35)
    return TextBox(min(max_width, width), height, lines)


def render_multiline_text(x: float, y: float, lines: Sequence[str], font_size: float,
                          line_height: float | None = None, anchor: str = "middle",
                          *, fill: str = "#475569", weight: int = 400,
                          css_class: str = "", dominant_baseline: str = "hanging") -> str:
    line_height = line_height or font_size * 1.35
    klass = f' class="{escape(css_class, quote=True)}"' if css_class else ""
    tspans = "".join(
        f'<tspan x="{x:.1f}" dy="{0 if index == 0 else line_height:.1f}">{escape(line)}</tspan>'
        for index, line in enumerate(lines)
    )
    return (f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" '
            f'dominant-baseline="{dominant_baseline}" fill="{fill}" font-size="{font_size}" '
            f'font-weight="{weight}"{klass}>{tspans}</text>')


def render_text_block(box: "Box", text: str, font_size: float = 16,
                      line_height: float | None = None, max_lines: int = 2,
                      anchor: str = "middle", *, fill: str = "#1A1A1A",
                      weight: int = 600, css_class: str = "") -> str:
    """Render text inside an auditable bbox using explicit SVG tspans."""
    line_height = line_height or font_size * 1.25
    glyph_factor = .98 if any(is_chinese_char(ch) for ch in str(text)) else .60
    chars = max(2, int(box.w / max(1, font_size * glyph_factor)))
    lines = wrap_text(text, chars, max_lines)
    estimated_w, estimated_h = estimate_text_size(lines, font_size, line_height)
    overflow = estimated_h > box.h + 1 or estimated_w > box.w + 1
    x = box.x + box.w / 2 if anchor == "middle" else box.right if anchor == "end" else box.x
    attrs = (
        f'data-layout-box="true" data-box-type="text" '
        f'data-bbox="{box.x:.1f},{box.y:.1f},{box.w:.1f},{box.h:.1f}" '
        f'data-parent="{escape(box.parent_id, quote=True)}" data-role="{escape(box.role, quote=True)}" '
        f'data-font-size="{font_size}" data-line-height="{line_height:.1f}" '
        f'data-max-lines="{max_lines}" data-anchor="{anchor}" '
        f'data-text-overflow="{str(overflow).lower()}"'
    )
    return (
        f'<g id="{escape(box.id, quote=True)}" {attrs}>'
        f'{render_multiline_text(x, box.y, lines, font_size, line_height, anchor, fill=fill, weight=weight, css_class=css_class)}'
        '</g>'
    )


def split_title_and_body(text: str) -> tuple[str, str]:
    clean = " ".join(str(text).strip().split())
    if not clean:
        return "", ""
    pieces = re.split(r"[：:。.!！?？]", clean, maxsplit=1)
    title = safe_label(pieces[0], 8 if detect_language(clean) == "zh" else 4)
    body = pieces[1].strip() if len(pieces) > 1 else clean
    return title, body


def auto_node_size(label: str, description: str = "", min_width: int = 180,
                   max_width: int = 260) -> tuple[int, int, list[str], list[str]]:
    label_text = safe_label(label, 12 if detect_language(label) == "zh" else 5)
    label_lines = wrap_text(label_text, max(6, int((max_width - 40) / 16)), 2)
    desc_lines = wrap_text(description, max(8, int((max_width - 40) / 12)), 2)
    label_width, label_height = estimate_text_size(label_lines, 16, 21)
    desc_width, desc_height = estimate_text_size(desc_lines, 12, 17)
    width = max(min_width, min(max_width, int(max(label_width, desc_width) + 40)))
    height = max(132, int(38 + label_height + 8 + desc_height + 20))
    return width, height, label_lines, desc_lines
