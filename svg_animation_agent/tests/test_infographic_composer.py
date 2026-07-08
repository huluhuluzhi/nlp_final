from pathlib import Path

import pytest

from agents.content_agent import ContentAgent
from diffusion.background_generator import BackgroundGenerator
from renderers import RENDERERS
from utils.json_utils import load_json
from validators import LayoutValidator, VisualRichnessValidator


ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ("llm_principle", "word_embedding", "sysu_history", "coffee_chain", "video_ratio")


@pytest.mark.parametrize("name", EXAMPLES)
def test_core_examples_are_rich_static_infographics(name: str) -> None:
    spec = ContentAgent().from_example(name)
    html = RENDERERS[spec.diagram_type]().render(spec, "fallback", "none")
    layout = LayoutValidator().validate(html, spec)
    richness = VisualRichnessValidator().validate(html, layout)

    assert richness["num_panels"] >= 3
    assert richness["num_illustrations"] >= 1
    assert richness["has_curved_path"] is True
    assert layout["overlap_count"] == 0
    assert spec.infographic_plan.composition_type != "auto"


def test_disabled_background_creates_no_bitmap(tmp_path: Path) -> None:
    spec = ContentAgent().from_example("coffee_chain")
    result = BackgroundGenerator(tmp_path, enabled=False).generate(spec, "coffee")
    assert result.mode == "none"
    assert result.path is None
    assert not list(tmp_path.glob("*.png"))


def test_failed_capture_cannot_reuse_stale_png(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import utils.screenshot_utils as screenshot_utils

    html = tmp_path / "sample.html"
    html.write_text("<html></html>", encoding="utf-8")
    output = tmp_path / "sample.png"
    output.write_bytes(b"stale screenshot")

    def fail(*args, **kwargs):
        raise RuntimeError("capture unavailable")

    monkeypatch.setattr(screenshot_utils, "_capture_with_playwright", fail)
    monkeypatch.setattr(screenshot_utils, "_capture_with_cairosvg", fail)
    monkeypatch.setattr(screenshot_utils, "_capture_with_system_chromium", fail)
    result = screenshot_utils.capture_html_screenshot(html, output, enabled=True)

    assert result.success is False
    assert not output.exists()

