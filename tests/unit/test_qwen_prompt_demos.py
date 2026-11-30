"""Keep the DSPy-selected prompt examples pinned in the running parser."""

import json

import pytest

from src.api.preview_schemas import ChatState
from src.common.io import sha256_file
from src.llm import local_qwen


def test_selected_examples_are_present_and_match_the_pinned_hash():
    assert sha256_file(local_qwen.PROMPT_DEMOS) == local_qwen.PROMPT_DEMOS_SHA256
    demos = json.loads(local_qwen.PROMPT_DEMOS.read_text(encoding="utf-8"))
    assert len(demos) == 2
    assert all(set(demo) == {"context_json", "patch_json"} for demo in demos)
    assert all(isinstance(json.loads(demo["patch_json"]), dict) for demo in demos)


def test_parser_rejects_changed_prompt_examples_before_inference(tmp_path, monkeypatch):
    path = tmp_path / "changed_demos.json"
    path.write_text("[]", encoding="utf-8")
    monkeypatch.setattr(local_qwen, "PROMPT_DEMOS", path)
    monkeypatch.setattr(local_qwen.LocalQwen, "load", lambda self: None)
    with pytest.raises(RuntimeError, match="failed verification"):
        local_qwen.LocalQwen().parse("Five films in 2024", ChatState(), [])
