from pathlib import Path

from renderers import RENDERERS
from schemas import DiagramSpec
from utils.json_utils import load_json
from utils.svg_exporter import export_standalone_svg
from validators import StandaloneSVGValidator


ROOT = Path(__file__).resolve().parents[1]


def test_standalone_svg_is_self_contained_and_editorial(tmp_path: Path) -> None:
    spec = DiagramSpec.model_validate(load_json(ROOT / "examples" / "coffee_chain.json"))
    spec.theme.style = "editorial_warm_beige"
    spec.theme.primary_color = "#1A1A1A"
    spec.theme.accent_color = "#CD6F47"
    spec.theme.background = "#EFEAE0"
    html = RENDERERS[spec.diagram_type]().render(spec, "fallback", "none")
    path = tmp_path / "coffee.svg"
    svg = export_standalone_svg(html, path, spec.title, spec.summary)
    result = StandaloneSVGValidator().validate(path, svg)
    assert result["svg_standalone_valid"], result
    assert "<style" in svg and "pathLength=\"1\"" in svg
    assert "<script" not in svg and "<image" not in svg
    assert result["steam_animation_count"] == 2
    assert result["path_draw_count"] > 0
    assert result["dash_flow_count"] > 0
    assert result["forbidden_animation_found"] == []
    assert result["standalone_animation_ok"] is True
