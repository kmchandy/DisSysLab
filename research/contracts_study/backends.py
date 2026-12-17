"""The study's model backends: pinned models, a log of every call, a cap.

``dsl run`` imports the module named by ``DSL_BACKEND_MODULE`` before it
runs an office. Importing this one registers four backends, one per
model size, under the names the offices use: ``ai="small"``, ``"mid"``,
``"large"`` and ``"frontier"``. The model id behind each name is in
``models.json``, pinned once at the pilot (plan, step 2.1).

Every call appends one line to the file named by ``STUDY_CALL_LOG``:
the size name, the model asked for and the one that answered, the
provider OpenRouter used, input and output tokens, cost if OpenRouter
reports it, latency, and ``STUDY_CONFIG`` (the configuration being
run). The OpenRouter backend in DisSysLab discards all of this, which
is why the study has its own (plan, "What was checked").

Two guards:

- **A cap.** ``STUDY_CALL_CAP`` calls per process (one ``dsl run``).
  The call past the cap raises, so a loop in an office cannot run up a
  bill; the log records that the cap was hit.
- **No silent fallback.** If this module fails to import, ``dsl run``
  warns and carries on with its default backend. To make that visible,
  the module writes ``STUDY_BACKEND_MARKER`` (if set) when it loads;
  ``run.py`` refuses a run whose marker is missing.

With ``STUDY_FAKE`` set to a script file, the same four names answer
from that script and make no network call (see ``FakeModel``). The
offices do not change between fake and real runs.

These backends send no JSON schema: they have no ``supports_schema``
attribute, so every contract is checked after generation and none
constrains decoding (scaffold, section 2.2).
"""

from __future__ import annotations

import json
import os
import string
import threading
import time
from pathlib import Path
from typing import Any, Callable, Optional

from dissyslab.backends import register_backend

HERE = Path(__file__).resolve().parent
SIZES = ("small", "mid", "large", "frontier")
ENDPOINT = "https://openrouter.ai/api/v1/chat/completions"

#: Fixed for the whole study (scaffold, section 4.3).
TEMPERATURE = 0.2
#: Replies are short JSON objects; a reasoning model would need more.
MAX_TOKENS = 1024
TIMEOUT = 120.0

_LOCK = threading.Lock()
_calls = 0


class CallCapReached(RuntimeError):
    """More calls in one run than ``STUDY_CALL_CAP`` allows."""


def pinned_models(path: Path = HERE / "models.json") -> dict[str, Optional[str]]:
    """Size name -> OpenRouter model id, or None while it is not pinned."""
    with open(path, encoding="utf-8") as f:
        models = json.load(f)["models"]
    unknown = set(models) - set(SIZES)
    if unknown:
        raise ValueError(f"models.json names sizes the study does not use: {sorted(unknown)}")
    return {size: models.get(size) for size in SIZES}


def _log(entry: dict[str, Any]) -> None:
    path = os.environ.get("STUDY_CALL_LOG")
    if not path:
        return
    entry = {"config": os.environ.get("STUDY_CONFIG"), "time": time.time(), **entry}
    line = json.dumps(entry, ensure_ascii=False) + "\n"
    with _LOCK, open(path, "a", encoding="utf-8") as f:
        f.write(line)


def _count_call(size: str) -> None:
    """Count one call against the cap; raise, and log it, past the cap."""
    global _calls
    cap = int(os.environ.get("STUDY_CALL_CAP", "0") or 0)
    with _LOCK:
        _calls += 1
        n = _calls
    if cap and n > cap:
        _log({"size": size, "cap_reached": cap})
        raise CallCapReached(f"more than STUDY_CALL_CAP={cap} model calls in this run")


class StudyModel:
    """One pinned model on OpenRouter, logging every call."""

    def __init__(self, size: str, model_id: str,
                 post: Optional[Callable[..., Any]] = None) -> None:
        self.size = size
        self.model_id = model_id
        self._post = post  # tests pass a stand-in for requests.post

    def complete(self, *, system: str, user: str, max_tokens: int = MAX_TOKENS,
                 temperature: float = TEMPERATURE, model: Optional[str] = None) -> str:
        # The office's max_tokens and temperature are ignored on purpose:
        # the study fixes both for every role, every model.
        _count_call(self.size)
        key = os.environ.get("OPENROUTER_API_KEY")
        if not key:
            raise RuntimeError("OPENROUTER_API_KEY is not set.")
        post = self._post
        if post is None:
            import requests
            post = requests.post
        payload = {
            "model": self.model_id,
            "messages": [{"role": "system", "content": system},
                         {"role": "user", "content": user}],
            "max_tokens": MAX_TOKENS,
            "temperature": TEMPERATURE,
            # Ask OpenRouter to report the cost of the call in `usage`.
            "usage": {"include": True},
        }
        started = time.monotonic()
        response = post(ENDPOINT, timeout=TIMEOUT, data=json.dumps(payload), headers={
            "Authorization": f"Bearer {key}", "Content-Type": "application/json"})
        latency = time.monotonic() - started
        if response.status_code != 200:
            _log({"size": self.size, "model": self.model_id, "latency": latency,
                  "error": f"HTTP {response.status_code}: {response.text[:300]}"})
            raise RuntimeError(f"OpenRouter HTTP {response.status_code}: {response.text[:300]}")
        body = response.json()
        usage = body.get("usage") or {}
        _log({"size": self.size, "model": self.model_id, "served_by": body.get("model"),
              "provider": body.get("provider"), "input_tokens": usage.get("prompt_tokens"),
              "output_tokens": usage.get("completion_tokens"), "cost": usage.get("cost"),
              "latency": latency})
        return body["choices"][0]["message"]["content"]


class FakeModel:
    """Scripted replies for tests: no network, no key, no cost.

    The script (``STUDY_FAKE``) is a JSON list of rules, tried in order.
    A rule applies when its ``"when"`` text occurs in the role's prompt
    and, if it gives ``"user_contains"`` (a string or a list), each of
    those occurs in the incoming message. A rule may also give
    ``"size"``: then it applies only to that model size. Its ``"reply"``
    is returned, with ``$field`` replaced by that field of the message.
    A call that matches no rule raises: an invented reply would let a
    test pass for the wrong reason.

    Each call is logged like a real one, with tokens estimated as
    characters / 4, so the analysis can be tested on fake runs.
    """

    def __init__(self, size: str) -> None:
        self.size = size
        with open(os.environ["STUDY_FAKE"], encoding="utf-8") as f:
            self.rules: list[dict[str, Any]] = json.load(f)

    def complete(self, *, system: str, user: str, max_tokens: int = MAX_TOKENS,
                 temperature: float = TEMPERATURE, model: Optional[str] = None) -> str:
        _count_call(self.size)
        for rule in self.rules:
            wanted = rule.get("user_contains", [])
            wanted = [wanted] if isinstance(wanted, str) else wanted
            if rule.get("size", self.size) != self.size:
                continue
            if rule["when"] in system and all(w in user for w in wanted):
                try:
                    fields = {k: v for k, v in json.loads(user).items() if isinstance(v, str)}
                except (ValueError, AttributeError):
                    fields = {}
                reply = string.Template(rule["reply"]).safe_substitute(fields)
                _log({"size": self.size, "model": f"fake-{self.size}", "served_by": None,
                      "provider": "fake", "input_tokens": (len(system) + len(user)) // 4,
                      "output_tokens": len(reply) // 4, "cost": 0.0, "latency": 0.0})
                return reply
        raise RuntimeError(f"no fake rule for size {self.size!r} and prompt "
                           f"{system[:60]!r}; add one to {os.environ['STUDY_FAKE']}")


def _factory(size: str, model_id: Optional[str]) -> Callable[[], Any]:
    def make() -> Any:
        if os.environ.get("STUDY_FAKE"):
            return FakeModel(size)
        if not model_id:
            raise RuntimeError(f"no model is pinned for {size!r}: set it in models.json "
                               f"(plan, step 2.1).")
        return StudyModel(size, model_id)
    return make


def register() -> None:
    for size, model_id in pinned_models().items():
        register_backend(size, _factory(size, model_id))
    marker = os.environ.get("STUDY_BACKEND_MARKER")
    if marker:
        Path(marker).write_text("loaded\n", encoding="utf-8")


register()
