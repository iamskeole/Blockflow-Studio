"""The MCP budget against the local provider.

A local job estimates at exactly zero — a known cost, so the budget check
passes under the default (unset) configuration and never reports
``budget_unknown_cost``; a zero limit still blocks it, by the documented
rule that a zero limit blocks even free generations. Only the local gateway
key is saved (a box user with no cloud accounts), so nothing here can spend
anything: the door is faked at its HTTP transport, in a temporary database.
"""

from __future__ import annotations

import base64
import json

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend import db, job_store, mcp_budget, output_folder, settings_store
from backend.byok import routes as byok_routes
from backend.byok import service
from backend.byok.http import HttpResponse, RetryPolicy
from backend.byok.providers import get_adapter
from backend.settings_routes import router as settings_router
from tests.budget_fakes import WAIT, set_limits

LOCAL_KEY = "gw-LOCAL-BUDGET-0123456789"
MODEL = "kokon-h3-image"
PNG = b"\x89PNG\r\n\x1a\n" + b"local-png"
ZERO_COST = {"amount": 0.0, "unit": "local", "usd_equivalent": None}


class LocalB64Transport:
    """The door, synchronously: every image request returns one b64 PNG."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, str]] = []

    def __call__(self, method: str, url: str, headers, body, timeout) -> HttpResponse:
        self.calls.append((method, url))
        payload = {"created": 1, "data": [{"b64_json": base64.b64encode(PNG).decode(),
                                           "generation_info": "ok"}], "output_format": "png"}
        return HttpResponse(200, json.dumps(payload).encode())


@pytest.fixture
def env(tmp_path, monkeypatch):
    path = tmp_path / "run_history.db"
    monkeypatch.setattr(db, "DB_PATH", path)
    monkeypatch.setattr(settings_store, "DB_PATH", path)
    settings_store.init_db()
    settings_store.set_credential("local_gateway_key", LOCAL_KEY)  # local only: no cloud key at all
    out = tmp_path / "output"
    out.mkdir()
    monkeypatch.setattr(output_folder, "_state", output_folder.pinned_state(out))
    for name in ("POLL_INITIAL_S", "POLL_MAX_S", "CANCEL_CHECK_S"):
        monkeypatch.setattr(service, name, 0)
    monkeypatch.setattr(service, "sleep", lambda s: None)
    transport = LocalB64Transport()
    retry = RetryPolicy(max_attempts=1, base_delay_s=0, sleep=lambda s: None)

    def factory(provider, **kw):
        if provider != "local":
            raise AssertionError(f"a non-local provider was reached: {provider}")
        return get_adapter("local", transport=transport, retry=retry)

    monkeypatch.setattr(service, "adapter_factory", factory)
    yield out, transport
    service.shutdown()


@pytest.fixture
def api(env):
    app = FastAPI()
    app.include_router(settings_router)
    app.include_router(byok_routes.router)
    return TestClient(app)


def submit(api, **overrides):
    payload = {"provider": "local", "model": MODEL, "mode": "text_to_image",
               "params": {"prompt": "a fox"}, "references": [], "source": "mcp", **overrides}
    return api.post("/api/generation/submit", json=payload)


def test_local_mcp_submit_with_default_budget_succeeds(env, api):
    out, _ = env
    reply = submit(api)
    assert reply.status_code == 200, reply.text
    job = reply.json()["job"]
    final = service.wait_for_job(job["job_id"], timeout=WAIT)
    assert final["status"] == "COMPLETED", final
    assert final["cost"] == ZERO_COST
    assert [o["kind"] for o in final["outputs"]] == ["image"]
    saved = out / "byok" / f"{job['job_id']}_1.png"
    assert saved.read_bytes() == PNG
    # The budget was never set: the job counted nothing, and nothing was reported.
    assert mcp_budget.status() == "not_set"


def test_local_mcp_submit_under_a_limit_counts_zero(env, api):
    set_limits(month=5.0)
    reply = submit(api)
    assert reply.status_code == 200, reply.text  # a known 0.0: not budget_unknown_cost
    final = service.wait_for_job(reply.json()["job"]["job_id"], timeout=WAIT)
    assert final["status"] == "COMPLETED", final
    usage = mcp_budget.status()["month"]
    assert usage["limit_usd"] == 5.0 and usage["spent_usd"] == 0.0


def test_local_mcp_submit_with_a_zero_limit_is_blocked_not_unknown(env, api):
    set_limits(month=0)
    reply = submit(api)
    assert reply.status_code == 402
    body = reply.json()
    assert body["kind"] == "budget_exceeded"  # the estimate is a known 0, not an unknown
    assert list(job_store.get_store().iter_jobs()) == []  # no job row was created


def test_local_mcp_i2i_reference_stays_local(env, api):
    out, transport = env
    ref = out / "in.png"
    ref.write_bytes(PNG)
    reply = submit(api, mode="image_to_image",
                   references=[{"kind": "image", "local": "/outputs/in.png"}])
    assert reply.status_code == 200, reply.text
    final = service.wait_for_job(reply.json()["job"]["job_id"], timeout=WAIT)
    assert final["status"] == "COMPLETED", final
    # The reference was inlined from the local file: no upload URL, no cloud call.
    assert final["request"]["references"] == [{"kind": "image", "local": "/outputs/in.png"}]  # never uploaded
    assert final["cost"] == ZERO_COST
