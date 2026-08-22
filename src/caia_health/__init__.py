"""caia-health: FastAPI /healthz + /readyz + /metrics mounting.

Extracted from 7 CAIA services (dod-gate, matrix-jira-syncer, jira-bridge,
orchestrator, scheduler, self-healer, hourly-reporter). Uniform contract:

  GET /healthz -> {"ok": true, "service": "<name>", "version": "<v>"}
  GET /readyz  -> 200 if all `checks` pass, else 503 with failing check names
  GET /metrics -> Prometheus text (if metrics arg is True)
"""
from typing import Awaitable, Callable

try:
    from fastapi import APIRouter, Response
    from fastapi.responses import JSONResponse
except ImportError as _ie:
    raise ImportError("caia-health requires 'fastapi'. `pip install fastapi`") from _ie

Check = Callable[[], Awaitable[bool] | bool]


def make_router(
    service: str,
    version: str = "0.1.0",
    checks: dict[str, Check] | None = None,
    metrics: bool = True,
) -> APIRouter:
    r = APIRouter()

    @r.get("/healthz")
    async def _healthz() -> dict:
        return {"ok": True, "service": service, "version": version}

    @r.get("/readyz")
    async def _readyz() -> Response:
        failing: list[str] = []
        for name, ck in (checks or {}).items():
            try:
                res = ck()
                if hasattr(res, "__await__"):
                    res = await res  # type: ignore[assignment]
                if not res:
                    failing.append(name)
            except Exception as exc:
                failing.append(f"{name}:{type(exc).__name__}")
        if failing:
            return JSONResponse({"ok": False, "failing": failing}, status_code=503)
        return JSONResponse({"ok": True, "service": service})

    if metrics:
        try:
            from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

            @r.get("/metrics")
            async def _metrics() -> Response:
                return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
        except ImportError:
            pass

    return r


__all__ = ["make_router"]
__version__ = "0.1.0"
