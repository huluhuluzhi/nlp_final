"""Small monochrome geometric symbols for the editorial SVG system."""

from __future__ import annotations

from html import escape


def draw_symbol_text(x: float, y: float, symbol: str, size: float = 28, color: str = "#1A1A1A") -> str:
    return f'<text x="{x}" y="{y}" text-anchor="middle" dominant-baseline="middle" fill="{color}" font-family="Georgia,serif" font-size="{size}" font-weight="700">{escape(symbol)}</text>'


def draw_icon_tile(x: float, y: float, symbol: str) -> str:
    return f'<g data-component="editorial-icon" data-icon-type="tile"><rect x="{x}" y="{y}" width="96" height="96" rx="16" fill="#CD6F47"/>{draw_symbol_text(x+48, y+50, symbol, 34, "#EFEAE0")}</g>'


def draw_card_mini_icon(x: float, y: float, symbol: str) -> str:
    return f'<g data-component="editorial-icon" data-icon-type="mini">{draw_symbol_text(x+21, y+21, symbol, 30, "#1A1A1A")}</g>'
