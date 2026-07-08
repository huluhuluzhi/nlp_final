import json

from agents.content_agent import ContentAgent
from agents.storyboard_agent import StoryboardAgent
from schemas import DiagramSpec


class FakeDeepSeekClient:
    available = True

    def generate_json(self, system_prompt: str, user_prompt: str) -> str:
        return json.dumps(
            {
                "diagram_type": "flowchart",
                "title": "Coffee production chain",
                "subtitle": "From farm to cup",
                "language": "en",
                "theme": "coffee",
                "nodes": [
                    {"id": "farm", "label": "Farm", "description": "Grow coffee"},
                    {"id": "harvest", "label": "Harvest", "description": "Pick cherries"},
                    {"id": "roasting", "label": "Roasting", "description": "Roast beans"},
                    {"id": "brewing", "label": "Brewing", "description": "Brew coffee"},
                ],
                "edges": [
                    {"source": "farm", "target": "harvest"},
                    {"source": "harvest", "target": "roasting"},
                    {"source": "roasting", "target": "brewing"},
                ],
                "timeline_events": [],
                "ratio_items": [],
                "concept_blocks": [],
                "animation_plan": [
                    {"target_id": "farm", "action": "fadeIn", "delay": 0},
                    {"target_id": "farm_harvest", "action": "drawLine", "delay": 0.2},
                ],
                "interaction": {"mode": "step_click"},
                "summary": "Coffee moves from farm to cup.",
            }
        )


def test_llm_shape_drift_is_normalized_then_storyboard_builds_plan() -> None:
    agent = ContentAgent()
    agent.client = FakeDeepSeekClient()

    spec = agent.generate("Show the coffee production flow", "flowchart")

    assert agent.last_mode == "api"
    assert spec.theme.style == "editorial_warm_beige"
    assert spec.animation_plan == []
    assert "normalized theme" in agent.last_normalizations
    assert "replaced incomplete animation_plan with StoryboardAgent plan" in agent.last_normalizations

    planned = StoryboardAgent().build(spec)
    assert len(planned.animation_plan) == 7
    assert planned.animation_plan[1].target_id == "edge_farm_harvest"
    assert all(step.stage >= 1 for step in planned.animation_plan)


def test_prompt_contains_schema_and_delegates_animation() -> None:
    prompt = ContentAgent()._build_user_prompt("解释词向量", "concept")
    assert '"$defs"' in prompt
    assert '"layout"' in prompt
    assert '"visual"' in prompt
    assert "semantic_space" in prompt


def test_normalization_moves_concept_nodes_to_canonical_blocks() -> None:
    agent = ContentAgent()
    payload = {
        "diagram_type": "concept",
        "title": "训练与推理",
        "nodes": [
            {"id": "train", "label": "训练", "description": "迭代更新参数"},
            {"id": "infer", "label": "推理", "description": "固定参数计算"},
        ],
        "edges": [{"source": "train", "target": "infer", "label": "模型参数"}],
        "animation_plan": [
            {"stage": 1, "target_id": "train", "effect": "fade_in", "explanation": "训练"},
        ],
    }
    normalized, actions = agent._normalize_llm_payload(payload, "展示训练和推理的区别", "concept")
    spec = DiagramSpec.model_validate(normalized)
    assert not spec.nodes
    assert [block.id for block in spec.concept_blocks] == ["train", "infer"]
    assert "moved concept nodes to concept_blocks" in actions
