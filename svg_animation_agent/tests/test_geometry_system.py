from renderers.layout_types import Box
from utils.geometry import (
    align_boxes, detect_overlap, fit_canvas, make_grid, place_cards_in_panel,
    place_icon_and_text, place_panel, route_arrow,
)
from utils.text_utils import estimate_text_size, render_multiline_text, render_text_block, safe_label, wrap_text


def test_grid_produces_aligned_non_overlapping_cells() -> None:
    grid = make_grid(1500, 950, 2, 3, margin=60, gap=30)
    first_row = [grid.cell(0, col) for col in range(3)]
    assert len(detect_overlap(first_row)) == 0
    assert len({cell.y for cell in first_row}) == 1
    assert len({cell.h for cell in first_row}) == 1


def test_cards_respect_panel_title_and_padding() -> None:
    panel = place_panel(Box("cell", "panel", 60, 130, 400, 300), "panel_input", 20)
    cards = place_cards_in_panel(panel, 2, "horizontal", title_height=52)
    assert all(card.y >= panel.y + 52 + panel.padding for card in cards)
    assert all(card.right <= panel.right - panel.padding for card in cards)
    assert detect_overlap(cards) == []


def test_arrow_routes_between_boundary_anchors() -> None:
    source = Box("a", "card", 100, 100, 200, 120)
    target = Box("b", "card", 420, 130, 200, 120)
    path = route_arrow(source, target, "straight", "right", "left", gap=6)
    assert path.startswith("M306.0,160.0")
    assert path.endswith("L414.0,190.0")


def test_text_helpers_emit_tspans_and_fit_canvas_expands() -> None:
    lines = wrap_text("语义相近的词语应该自动换行", 6, 2)
    assert len(lines) == 2
    assert "<tspan" in render_multiline_text(20, 20, lines, 14)
    assert safe_label("这是一个非常长的标签", 8).endswith("…")
    assert estimate_text_size(lines, 14)[1] > 0
    assert fit_canvas([Box("x", "card", 900, 700, 300, 200)], 1000, 800) == (1248, 948)


def test_alignment_normalizes_peer_dimensions() -> None:
    boxes = [Box("a", "card", 0, 10, 100, 50), Box("b", "card", 120, 20, 100, 70)]
    aligned = align_boxes(boxes, "y")
    assert {box.y for box in aligned} == {10}
    assert {box.h for box in aligned} == {70}


def test_card_zones_keep_required_vertical_gaps() -> None:
    card = Box("card", "card", 100, 100, 240, 180, 16)
    zones = place_icon_and_text(card, 42, 10)
    assert zones["label"].y - zones["icon"].bottom >= 10
    assert zones["description"].y - zones["label"].bottom >= 8
    assert card.bottom - zones["description"].bottom >= 14


def test_text_block_emits_bbox_and_explicit_tspan_dy() -> None:
    box = Box("label", "text", 20, 30, 120, 44, 0, "card", "label")
    svg = render_text_block(box, "这是两行安全文字", 14, 18, 2)
    assert 'data-bbox="20.0,30.0,120.0,44.0"' in svg
    assert 'data-parent="card"' in svg
    assert 'dy="0.0"' in svg
