from pathlib import Path

from diffusion.fallback_background import FallbackBackground
from renderers import RENDERERS
from schemas import DiagramSpec
from utils.json_utils import load_json
from utils.text_utils import auto_node_size, estimate_text_box, truncate_label, wrap_text
from validators import LayoutValidator, ScreenshotValidator, SVGValidator
from validators import AnimationValidator


ROOT = Path(__file__).resolve().parents[1]


def test_chinese_and_english_text_wrapping() -> None:
    assert len(wrap_text("语义相近的词语在向量空间中更加接近", 6)) >= 2
    assert wrap_text("next token probability prediction", 12) == ["next token", "probability", "prediction"]
    assert truncate_label("这是一个非常长的教学节点名称", 8).endswith("…")
    width, height, label_lines, _ = auto_node_size("很长的节点名称需要自动换行", "用于测试描述文字")
    assert width >= 180 and height >= 132 and len(label_lines) >= 1
    assert estimate_text_box("词向量空间", 14, 80).height > 0


def test_fallback_background_is_real_png(tmp_path: Path) -> None:
    spec = DiagramSpec.model_validate(load_json(ROOT / "examples" / "coffee_chain.json"))
    output = tmp_path / "background.png"
    FallbackBackground().generate(spec, output, 600, 350)
    assert output.exists() and output.stat().st_size > 1500


def test_all_example_layouts_have_no_overlap_or_bounds_errors() -> None:
    for name in ("llm_principle", "word_embedding", "sysu_history", "coffee_chain", "video_ratio"):
        spec = DiagramSpec.model_validate(load_json(ROOT / "examples" / f"{name}.json"))
        # Exercise automatic selection, as the CLI does by default.
        spec.layout.strategy = "auto"
        html = RENDERERS[spec.diagram_type]().render(spec, "fallback", "fallback", "../backgrounds/test.png")
        layout = LayoutValidator().validate(html, spec)
        assert layout["overlap_count"] == 0, name
        assert layout["text_icon_overlap_count"] == 0, name
        assert layout["text_card_overflow_count"] == 0, name
        assert layout["card_panel_overflow_count"] == 0, name
        assert layout["layout_quality_pass"] is True, name
        assert layout["out_of_bounds_count"] == 0, name
        assert SVGValidator().validate(html, spec)["background_present"]


def test_screenshot_validator_accepts_png(tmp_path: Path) -> None:
    spec = DiagramSpec.model_validate(load_json(ROOT / "examples" / "coffee_chain.json"))
    path = tmp_path / "shot.png"
    FallbackBackground().generate(spec, path, 600, 350)
    result = ScreenshotValidator().validate(path)
    assert result["success"]


def test_concept_swimlane_renders_llm_edges_with_animation_ids() -> None:
    """Regression: concept + explicit swimlane used to downgrade to grid and lose edges."""
    data = load_json(ROOT / "examples" / "llm_principle.json")
    data["layout"]["strategy"] = "swimlane"
    data["edges"] = [
        {"source": "text_input", "target": "tokenization", "label": "切分"},
    ]
    data["animation_plan"] = [
        {
            "stage": 1,
            "target_id": "edge_text_input_tokenization",
            "effect": "path_draw",
            "duration": 0.6,
            "explanation": "输入文本进入分词阶段",
        }
    ]
    spec = DiagramSpec.model_validate(data)
    html = RENDERERS["concept"]().render(spec, "api", "fallback", "../backgrounds/test.png")
    assert spec.layout.strategy == "swimlane"
    assert 'id="edge_text_input_tokenization"' in html
    assert AnimationValidator().validate(html, spec)["valid"]
