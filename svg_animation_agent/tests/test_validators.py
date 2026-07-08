from pathlib import Path

from renderers import FlowchartRenderer
from schemas import DiagramSpec
from utils.json_utils import load_json
from validators import AnimationValidator, SVGValidator


ROOT = Path(__file__).resolve().parents[1]


def test_validators_accept_valid_flowchart() -> None:
    spec = DiagramSpec.model_validate(load_json(ROOT / "examples" / "coffee_chain.json"))
    html = FlowchartRenderer().render(spec, "fallback", "disabled")
    assert SVGValidator().validate(html, spec)["valid"]
    assert AnimationValidator().validate(html, spec)["valid"]


def test_animation_validator_finds_missing_target() -> None:
    spec = DiagramSpec.model_validate(load_json(ROOT / "examples" / "coffee_chain.json"))
    spec.animation_plan[0].target_id = "not_in_dom"
    html = FlowchartRenderer().render(spec, "fallback", "disabled")
    result = AnimationValidator().validate(html, spec)
    assert not result["targets_valid"]
    assert "not_in_dom" in result["missing_targets"]
