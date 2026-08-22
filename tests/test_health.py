from fastapi import FastAPI
from fastapi.testclient import TestClient

from caia_health import make_router


def _app(**kw):
    app = FastAPI()
    app.include_router(make_router("svc", version="1.2.3", **kw))
    return TestClient(app)


def test_healthz_ok():
    c = _app()
    r = c.get("/healthz")
    assert r.status_code == 200
    assert r.json() == {"ok": True, "service": "svc", "version": "1.2.3"}


def test_readyz_all_passing():
    c = _app(checks={"db": lambda: True, "cache": lambda: True})
    r = c.get("/readyz")
    assert r.status_code == 200


def test_readyz_failing_returns_503():
    c = _app(checks={"db": lambda: True, "cache": lambda: False})
    r = c.get("/readyz")
    assert r.status_code == 503
    assert "cache" in r.json()["failing"]


def test_readyz_exception_captured():
    def bad():
        raise RuntimeError("oops")
    c = _app(checks={"kafka": bad})
    r = c.get("/readyz")
    assert r.status_code == 503
    assert any(x.startswith("kafka:") for x in r.json()["failing"])


def test_readyz_no_checks_ok():
    c = _app()
    r = c.get("/readyz")
    assert r.status_code == 200


def test_metrics_endpoint_exposed():
    c = _app()
    r = c.get("/metrics")
    assert r.status_code == 200
    assert "text/plain" in r.headers["content-type"]
