"""Tests for backends.py. No network, no key, no cost.

Run from research/contracts_study with its own environment:
    .venv/bin/pytest
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY))

import backends  # noqa: E402  (registers the four sizes)
from dissyslab.backends import get_backend  # noqa: E402

OFFICE = Path(__file__).parent / "offices" / "retry_relation"
DSL = Path(sys.executable).with_name("dsl")


class FakeResponse:
    def __init__(self, status: int, body: dict) -> None:
        self.status_code = status
        self._body = body
        self.text = json.dumps(body)

    def json(self) -> dict:
        return self._body


OK_BODY = {
    "model": "vendor/model-7b", "provider": "SomeProvider",
    "usage": {"prompt_tokens": 120, "completion_tokens": 9, "cost": 0.00002},
    "choices": [{"message": {"content": '{"label": "card_arrival"}'}}],
}


@pytest.fixture
def env(tmp_path, monkeypatch):
    log = tmp_path / "calls.jsonl"
    monkeypatch.setenv("STUDY_CALL_LOG", str(log))
    monkeypatch.setenv("STUDY_CONFIG", "banking77/one_call/C1")
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key-not-real")
    monkeypatch.delenv("STUDY_CALL_CAP", raising=False)
    monkeypatch.delenv("STUDY_FAKE", raising=False)
    monkeypatch.setattr(backends, "_calls", 0)
    return log


def lines(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text().splitlines()]


def test_a_call_is_logged_with_tokens_cost_provider_and_config(env):
    sent = {}

    def post(url, timeout, data, headers):
        sent.update(json.loads(data))
        return FakeResponse(200, OK_BODY)

    model = backends.StudyModel("small", "vendor/model-7b", post=post)
    reply = model.complete(system="You label.", user='{"text": "x"}',
                           max_tokens=4096, temperature=1.0)
    assert reply == '{"label": "card_arrival"}'
    (entry,) = lines(env)
    assert entry["config"] == "banking77/one_call/C1"
    assert (entry["input_tokens"], entry["output_tokens"], entry["cost"]) == (120, 9, 0.00002)
    assert entry["provider"] == "SomeProvider" and entry["served_by"] == "vendor/model-7b"
    # The study's settings, not the office's, and no schema of any kind.
    assert sent["temperature"] == backends.TEMPERATURE
    assert sent["max_tokens"] == backends.MAX_TOKENS
    assert "response_format" not in sent and "tools" not in sent


def test_no_backend_offers_a_schema():
    # english_call sends the out: line as a JSON schema only to a backend
    # with supports_schema; the study checks after generation only.
    assert not hasattr(backends.StudyModel, "supports_schema")
    assert not hasattr(backends.FakeModel, "supports_schema")


def test_an_http_error_is_logged_and_raised(env):
    model = backends.StudyModel("small", "vendor/model-7b",
                                post=lambda *a, **k: FakeResponse(429, {"error": "rate"}))
    with pytest.raises(RuntimeError, match="HTTP 429"):
        model.complete(system="s", user="{}")
    assert "HTTP 429" in lines(env)[0]["error"]


def test_the_call_past_the_cap_raises_and_is_logged(env, monkeypatch):
    monkeypatch.setenv("STUDY_CALL_CAP", "2")
    model = backends.StudyModel("small", "m", post=lambda *a, **k: FakeResponse(200, OK_BODY))
    model.complete(system="s", user="{}")
    model.complete(system="s", user="{}")
    with pytest.raises(backends.CallCapReached):
        model.complete(system="s", user="{}")
    assert lines(env)[-1] == {**lines(env)[-1], "cap_reached": 2}


def test_a_size_with_no_pinned_model_says_so(monkeypatch):
    monkeypatch.delenv("STUDY_FAKE", raising=False)
    with pytest.raises(RuntimeError, match="no model is pinned for 'small'"):
        backends._factory("small", None)()


def test_models_json_names_exactly_the_four_sizes():
    assert set(backends.pinned_models()) == set(backends.SIZES)


def test_the_four_sizes_are_registered():
    for size in backends.SIZES:
        assert size in __import__("dissyslab.backends", fromlist=["x"]).backend_names()


# ── Through dsl run: the offices see these backends ────────────────────────


def run_office(tmp_path: Path, module: str) -> tuple[subprocess.CompletedProcess, Path]:
    office = tmp_path / "office"
    shutil.copytree(OFFICE, office)
    script = tmp_path / "script.json"
    script.write_text(json.dumps([
        {"when": "You label banking", "user_contains": "refusal",
         "reply": '{"label": "transfer_fee"}'},
        {"when": "You label banking", "reply": '{"label": "card_arrival"}'},
    ]))
    env = {**os.environ, "PYTHONPATH": str(STUDY), "DSL_BACKEND_MODULE": module,
           "STUDY_FAKE": str(script), "STUDY_CALL_LOG": str(tmp_path / "calls.jsonl"),
           "STUDY_CONFIG": "test/retry_relation", "STUDY_BACKEND_MARKER":
           str(tmp_path / "marker"), "STUDY_CALL_CAP": "10"}
    env.pop("ANTHROPIC_API_KEY", None)
    done = subprocess.run([str(DSL), "run", str(office)], env=env, cwd=tmp_path,
                          capture_output=True, text=True, timeout=120)
    return done, office


def test_an_office_runs_on_the_fake_model_with_a_relation_retried(tmp_path):
    done, office = run_office(tmp_path, "backends")
    assert (tmp_path / "marker").exists(), done.stderr
    answers = {a["id"]: a for a in lines(office / "answers.jsonl")}
    # Item 2 was right first time; item 1 broke the relation, was sent
    # back once without its label, and the second answer held.
    assert answers[2]["label"] == "card_arrival" and "refusal" not in answers[2]
    assert answers[1]["label"] == "transfer_fee"
    assert "not a label of group transfer" in answers[1]["refusal"]
    calls = lines(tmp_path / "calls.jsonl")
    assert len(calls) == 3
    assert {c["config"] for c in calls} == {"test/retry_relation"}
    assert {c["size"] for c in calls} == {"small"}


def test_a_backend_module_that_fails_to_import_leaves_no_marker(tmp_path):
    # dsl run warns and falls back to its default backend; the missing
    # marker is how run.py will tell.
    done, _ = run_office(tmp_path, "no_such_module")
    assert "failed to import" in done.stderr
    assert not (tmp_path / "marker").exists()
