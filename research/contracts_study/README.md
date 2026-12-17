# Contracts study

The experiments for
[paper_scaffold_contracts.md](../../docs/research/paper_scaffold_contracts.md),
following [contracts_study_plan.md](../../docs/research/contracts_study_plan.md).
Nothing here ships to PyPI, and nothing here imports from the
repository's working copy of `dissyslab`: the study runs on DisSysLab
2.0.0 as released.

## Setup, from a clean machine

Python 3.10 or later. From this folder:

```
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/pytest
```

The tests need no key and cost nothing: they run on a scripted model.

For real runs, put the OpenRouter key in the environment, never in a
file in the repository, and set a spending limit on the OpenRouter
account:

```
export OPENROUTER_API_KEY=...
```

## What is here so far

| File | What it is |
|---|---|
| `requirements.txt` | `dissyslab==2.0.0`, pinned, and pytest |
| `backends.py` | the four model sizes (`ai="small"`, `"mid"`, `"large"`, `"frontier"`), a log of every call, a call cap, and a scripted model for tests |
| `models.json` | the OpenRouter model id for each size; null until the pilot pins them (plan, step 2.1) |
| `tests/test_backends.py` | the backend's tests, including a whole office run on the scripted model in which a relation contract refuses and the retry succeeds |
| `tests/offices/retry_relation/` | that office: a labeller, a relation checker role, and the retry role `Once` |

Still to come, in the plan's order: the datasets (step 0.4), then
`tasks/`, `offices/`, `make_configs.py`, `run.py` and `analyse.py`.

## How a run uses the backends

`run.py` (not yet written) will set, for each `dsl run`:

| Variable | Meaning |
|---|---|
| `DSL_BACKEND_MODULE=backends` | with this folder on `PYTHONPATH`: `dsl run` imports `backends.py`, which registers the four sizes |
| `STUDY_CONFIG` | the configuration's name, written on every line of the call log |
| `STUDY_CALL_LOG` | the file each call is appended to: tokens, cost, provider, latency |
| `STUDY_CALL_CAP` | the most model calls one run may make |
| `STUDY_BACKEND_MARKER` | a file `backends.py` writes when it loads |
| `STUDY_FAKE` | a script of replies: use the scripted model, no network |

**Check the marker after every run.** If `backends.py` fails to import,
`dsl run` prints a warning and carries on with its *default* backend,
so a run could silently use a model the study did not choose. A missing
marker means the run is void. `test_a_backend_module_that_fails_to_import_leaves_no_marker`
shows this happening.

## What the backends fix for every call

Temperature 0.2 and at most 1,024 output tokens, whatever the office
asks for. No JSON schema is sent: the backends have no
`supports_schema`, so contracts are checked after the model replies and
never constrain what it can generate (scaffold, section 2.2).

## Data and traces

Not committed. `data/`, `traces/` and `calls/` are ignored by git; the
traces are released at the end of the study.
