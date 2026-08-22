# caia-health

> **Alpha — API stability not yet guaranteed.** External contributions welcome after v1.0.0. Until then this repo is developed in the open by the CAIA team only. See [CONTRIBUTING.md](CONTRIBUTING.md).

[![CI](https://github.com/prakashgbid/caia-health/actions/workflows/ci.yml/badge.svg)](https://github.com/prakashgbid/caia-health/actions/workflows/ci.yml)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](pyproject.toml)

**Install** (PyPI publish pending; install from tag):

```bash
pip install "caia-health @ git+https://github.com/prakashgbid/caia-health@v0.1.0"
```

A tiny, dependency-light FastAPI router that supplies uniform health-check
endpoints (`/healthz`, `/readyz`, `/metrics`) for CAIA microservices.
Extracted from 7 CAIA services (dod-gate, matrix-jira-syncer, jira-bridge,
orchestrator, scheduler, self-healer, hourly-reporter) that had each grown
their own slightly-different health endpoint — this package makes the
contract uniform and testable in one place.

## Usage

```python
from fastapi import FastAPI
from caia_health import make_router

def db_check() -> bool:
    ...  # return True if DB is reachable

def cache_check() -> bool:
    ...  # return True if cache is reachable

app = FastAPI()
app.include_router(
    make_router(
        service="dod-gate",
        version="2.3.0",
        checks={"db": db_check, "cache": cache_check},
        metrics=True,  # expose /metrics in Prometheus format
    )
)
```

### Endpoint contract

| Endpoint | Success | Failure |
|---|---|---|
| `GET /healthz` | `{"ok": true, "service": "<name>", "version": "<v>"}` | — |
| `GET /readyz` | `200` when all `checks` pass | `503` with JSON `{"ok": false, "failing": [...]}` |
| `GET /metrics` | Prometheus text (if `metrics=True`) | — |

Checks may be sync or async callables. Exceptions raised inside a check are
caught, recorded as `"<name>:<ExceptionType>"` in `failing`, and treated as a
failing check rather than crashing `/readyz`.

## Configuration

None. All behavior is controlled via the arguments to `make_router` — no
environment variables required.

## Tests

```bash
pip install -e ".[dev]"
pytest -v
```

6 cases in `tests/test_health.py`: healthz payload shape, readyz all-passing,
readyz failing returns 503, readyz exception captured, readyz no-checks-ok,
metrics endpoint exposed.
