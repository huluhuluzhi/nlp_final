from pathlib import Path

import pytest

from renderers import RENDERERS
from schemas import DiagramSpec
from utils.json_utils import load_json


ROOT = Path(__file__).resolve().parents[1]
CASES = {
    "coffee_chain": "flowchart",
    "sysu_history": "timeline",
    "llm_principle": "concept",
    "video_ratio": "ratio_chart",
}


@pytest.mark.parametrize("name,diagram_type", CASES.items())
def test_renderer_produces_interactive_inline_svg(name: str, diagram_type: str) -> None:
    spec = DiagramSpec.model_validate(load_json(ROOT / "examples" / f"{name}.json"))
    html = RENDERERS[diagram_type]().render(spec, "fallback", "disabled")
    assert "<svg" in html
    assert "animationConfig" in html
    assert 'id="nextBtn"' in html
    assert spec.animation_plan[0].target_id in html
