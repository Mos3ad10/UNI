"""Optimize local Qwen few-shot prompts with DSPy and log every trial.

Only synthetic labeled requests are sent to the local model. No network model
or cloud judge is used. The deployed prompt is never changed by this script.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")

import dspy  # noqa: E402
import torch  # noqa: E402
from dspy.adapters import Prompt  # noqa: E402
from dspy.lm15 import Message, Response, Usage  # noqa: E402

from src.api.chat_service import (  # noqa: E402
    apply_patch,
    ground_hard_limits,
    ground_title_mentions,
)
from src.api.preview_schemas import ChatState  # noqa: E402
from src.common.config import ROOT  # noqa: E402
from src.llm.local_qwen import REVISION, SYSTEM, LocalQwen  # noqa: E402

DATA = ROOT / "data/processed/dspy_request_analysis/v1"
HISTORY = ROOT / "reports/dspy_prompt_trials.txt"
RESULT = ROOT / "reports/evidence/dspy_prompt_result.json"


def digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:16]


def demo_payload(demos) -> list[dict[str, str]]:
    return [
        {"context_json": demo["context_json"], "patch_json": demo["patch_json"]} for demo in demos
    ]


class TextHistory:
    def __init__(self, path: Path):
        self.path = path
        self.seen = set()
        self.current_prompt = ""
        path.parent.mkdir(parents=True, exist_ok=True)

    def add(self, line: str) -> None:
        with self.path.open("a", encoding="utf-8") as stream:
            stream.write(line.rstrip() + "\n")

    def prompt(self, instruction: str, demos: list[dict] | None = None) -> None:
        rendered_demos = json.dumps(demo_payload(demos or []), ensure_ascii=False, sort_keys=True)
        key = digest(instruction + rendered_demos)
        self.current_prompt = key
        if key not in self.seen:
            self.seen.add(key)
            self.add(
                f"\nPROMPT {key} ({len(instruction)} characters, {len(demos or [])} demos)"
                f"\n{instruction}\nDEMOS {rendered_demos}\nEND PROMPT {key}"
            )


class LocalQwenEngine:
    """DSPy 3.5 custom engine backed by this project's verified local Qwen."""

    def __init__(self, model: LocalQwen):
        self.model = model

    def complete(self, request):
        messages = []
        if request.system:
            messages.append({"role": "system", "content": str(request.system)})
        for message in request.messages:
            if any(part.type != "text" for part in message.parts):
                raise ValueError("The local Qwen DSPy engine accepts text only")
            messages.append({"role": message.role, "content": message.text})
        prompt = self.model.tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True, enable_thinking=False
        )
        tokens = self.model.tokenizer(prompt, return_tensors="pt").to(self.model.model.device)
        temperature = request.config.temperature or 0
        generation = {
            "max_new_tokens": min(request.config.max_tokens or 192, 384),
            "do_sample": temperature > 0,
            "pad_token_id": self.model.tokenizer.eos_token_id,
        }
        if temperature > 0:
            generation["temperature"] = temperature
        with torch.inference_mode():
            output = self.model.model.generate(**tokens, **generation)
        answer = self.model.tokenizer.decode(
            output[0, tokens.input_ids.shape[1] :], skip_special_tokens=True
        )
        return Response(
            id=None,
            model=request.model,
            message=Message.assistant(answer),
            finish_reason="stop",
            usage=Usage(),
        )


class RequestPatchAdapter(dspy.XMLAdapter):
    """Keep DSPy's task prompt byte-compatible with the app's prompt style."""

    def __init__(self, history: TextHistory):
        super().__init__()
        self.history = history

    @staticmethod
    def is_task(signature) -> bool:
        return set(signature.input_fields) == {"context_json"} and set(signature.output_fields) == {
            "patch_json"
        }

    def format(self, signature, demos, inputs):
        if not self.is_task(signature):
            return super().format(signature, demos, inputs)
        instruction = signature.instructions
        self.history.prompt(instruction, demos)
        messages = []
        for demo in demos:
            messages.extend(
                [Message.user(demo["context_json"]), Message.assistant(demo["patch_json"])]
            )
        messages.append(Message.user(inputs["context_json"]))
        return Prompt(system=instruction, messages=tuple(messages))

    def parse(self, signature, completion):
        if self.is_task(signature):
            return {"patch_json": completion}
        return super().parse(signature, completion)


class RequestProgram(dspy.Module):
    def __init__(self):
        super().__init__()
        signature = dspy.Signature("context_json -> patch_json").with_instructions(SYSTEM)
        self.predictor = dspy.Predict(signature, max_tokens=192)

    def forward(self, context_json):
        return self.predictor(context_json=context_json)


def load_examples(split: str) -> list[dspy.Example]:
    path = DATA / f"{split}.jsonl"
    records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    return [
        dspy.Example(
            context_json=json.dumps(
                {
                    "current_preferences": record["state"],
                    "previous_movies": [
                        f"{i}. {title}" for i, title in enumerate(record["previous_movies"], 1)
                    ],
                    "new_message": record["message"],
                },
                ensure_ascii=False,
            ),
            message=record["message"],
            state=record["state"],
            expected_state=record["expected_state"],
            gold_patch=record["gold_patch"],
            patch_json=json.dumps(record["gold_patch"], ensure_ascii=False),
        ).with_inputs("context_json")
        for record in records
    ]


def score(example, prediction) -> tuple[bool, str]:
    try:
        raw = prediction.patch_json
        start = raw.find("{")
        if start < 0:
            return False, "no JSON object"
        patch, _ = json.JSONDecoder().raw_decode(raw[start:])
        if not isinstance(patch, dict):
            return False, "JSON is not an object"
        if patch.get("intent", "recommend") != example.gold_patch.get("intent", "recommend"):
            return False, "wrong intent"
        if patch.get("movie_number") != example.gold_patch.get("movie_number"):
            return False, "wrong numbered film"
        prior = ChatState.model_validate(example.state)
        patch = ground_hard_limits(example.message, patch)
        patch = ground_title_mentions(example.message, patch, prior)
        actual = apply_patch(prior, patch).model_dump(mode="json")
        if actual != example.expected_state:
            fields = [key for key in actual if actual[key] != example.expected_state[key]]
            return False, "state mismatch: " + ", ".join(fields)
        return True, "exact"
    except (AttributeError, KeyError, TypeError, ValueError) as error:
        return False, str(error).replace("\n", " ")[:200]


def evaluate(program, examples, history: TextHistory, label: str) -> dict:
    rows = []
    for index, example in enumerate(examples, 1):
        started = time.perf_counter()
        try:
            correct, reason = score(example, program(context_json=example.context_json))
        except Exception as error:
            correct, reason = False, f"model error: {type(error).__name__}: {error}"
        row = {"message": example.message, "exact": correct, "reason": reason}
        rows.append(row)
        history.add(
            f"{label} {index}/{len(examples)} prompt={history.current_prompt} "
            f"exact={correct} seconds={time.perf_counter() - started:.2f} "
            f"message={example.message!r} reason={reason}"
        )
    return {"exact": sum(row["exact"] for row in rows), "total": len(rows), "rows": rows}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--smoke", action="store_true", help="Run two validation examples only")
    parser.add_argument("--demos", type=int, default=2, help="Number of labeled examples")
    args = parser.parse_args()
    if args.demos < 1:
        raise ValueError("Demo count must be positive")
    history = TextHistory(HISTORY)
    history.add(
        f"\nRUN {datetime.now(timezone.utc).isoformat()} dspy={dspy.__version__} "
        f"qwen_revision={REVISION} current_prompt={digest(SYSTEM)} "
        f"dataset_receipt={ROOT / 'reports/evidence/dspy_request_dataset.json'}"
    )
    model = LocalQwen()
    model.load()
    engine = LocalQwenEngine(model)
    task_lm = dspy.LM(
        "custom/qwen3-8b",
        model_type="chat",
        engine=engine,
        max_tokens=192,
        temperature=0,
        cache=False,
        num_retries=0,
    )
    adapter = RequestPatchAdapter(history)
    dspy.configure(lm=task_lm, adapter=adapter)
    validation = load_examples("validation")
    baseline = RequestProgram()
    if args.smoke:
        print(evaluate(baseline, validation[:2], history, "SMOKE"))
        return
    training = load_examples("train")
    priorities = (
        "I liked Ratatouille and Coco but not Turning Red",
        "Nothing with an IMDb rating above 8",
    )
    training.sort(
        key=lambda example: priorities.index(example.message)
        if example.message in priorities
        else len(priorities)
    )
    history.add(f"SPLITS train={len(training)} validation={len(validation)} test=16")

    def metric(example, prediction, trace=None):
        correct, reason = score(example, prediction)
        history.add(
            f"OPTIMIZE prompt={history.current_prompt} exact={correct} "
            f"message={example.message!r} reason={reason}"
        )
        return float(correct)

    optimizer = dspy.BootstrapFewShotWithRandomSearch(
        metric=metric,
        max_bootstrapped_demos=1,
        max_labeled_demos=args.demos,
        num_candidate_programs=0,
        num_threads=1,
        max_errors=2,
    )
    try:
        optimized = optimizer.compile(
            baseline,
            trainset=training,
            valset=validation,
            restrict=[-3, -2],
            labeled_sample=False,
        )
    except Exception as error:
        history.add(f"OPTIMIZER FAILED {type(error).__name__}: {error}")
        raise
    for trial in optimized.candidate_programs:
        candidate = trial["program"]
        instruction = candidate.predictor.signature.instructions
        demos = demo_payload(candidate.predictor.demos)
        prompt_key = digest(instruction + json.dumps(demos, sort_keys=True))
        history.add(
            f"TRIAL seed={trial['seed']} prompt={prompt_key} "
            f"demos={len(demos)} validation_score={trial['score']}"
        )
    selected = optimized.predictor.signature.instructions
    selected_demos = demo_payload(optimized.predictor.demos)

    def validation_summary(trial):
        rows = [
            {"message": example.message, "exact": bool(value)}
            for example, value in zip(validation, trial["subscores"], strict=True)
        ]
        return {"exact": sum(row["exact"] for row in rows), "total": len(rows), "rows": rows}

    baseline_trial = next(trial for trial in optimized.candidate_programs if trial["seed"] == -3)
    baseline_val = validation_summary(baseline_trial)
    candidate_val = validation_summary(optimized.candidate_programs[0])
    improved = candidate_val["exact"] > baseline_val["exact"]
    baseline_test = candidate_test = None
    passes_holdout = False
    if improved:
        test = load_examples("test")
        baseline_test = evaluate(baseline, test, history, "BASE_TEST")
        candidate_test = evaluate(optimized, test, history, "CANDIDATE_TEST")
        passes_holdout = candidate_test["exact"] >= baseline_test["exact"]
    result = {
        "dspy_version": dspy.__version__,
        "qwen_revision": REVISION,
        "baseline_prompt_sha256": hashlib.sha256(SYSTEM.encode()).hexdigest(),
        "candidate_prompt_sha256": hashlib.sha256(
            (selected + json.dumps(selected_demos, sort_keys=True)).encode()
        ).hexdigest(),
        "selected_demos": selected_demos,
        "baseline_validation": baseline_val,
        "candidate_validation": candidate_val,
        "baseline_test": baseline_test,
        "candidate_test": candidate_test,
        "promotion_eligible": improved and passes_holdout,
    }
    RESULT.parent.mkdir(parents=True, exist_ok=True)
    RESULT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    history.add(
        f"RESULT baseline_val={baseline_val['exact']}/{baseline_val['total']} "
        f"candidate_val={candidate_val['exact']}/{candidate_val['total']} "
        f"baseline_test={baseline_test['exact'] if baseline_test else 'not run'} "
        f"candidate_test={candidate_test['exact'] if candidate_test else 'not run'} "
        f"promotion_eligible={result['promotion_eligible']}"
    )
    print(
        json.dumps(
            {
                key: value
                for key, value in result.items()
                if not key.endswith("_test") and not key.endswith("_validation")
            },
            indent=2,
        )
    )
    print(RESULT)


if __name__ == "__main__":
    main()
