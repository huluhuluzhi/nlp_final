from pathlib import Path

import pytest
from pydantic import ValidationError

from schemas import DiagramSpec
from utils.json_utils import load_json


ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize(
    "name",
    ["llm_principle", "word_embedding", "sysu_history", "coffee_chain", "video_ratio"],
)
def test_builtin_examples_match_schema(name: str) -> None:
    spec = DiagramSpec.model_validate(load_json(ROOT / "examples" / f"{name}.json"))
    assert spec.title
    assert spec.content_count() >= 3
    assert spec.animation_plan


def test_theme_rejects_invalid_hex_color() -> None:
    data = load_json(ROOT / "examples" / "coffee_chain.json")
    data["theme"]["primary_color"] = "blue"
    with pytest.raises(ValidationError):
        DiagramSpec.model_validate(data)
