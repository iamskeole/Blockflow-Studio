"""The local provider adapter: the box gateway's OpenAI image routes (task-001).

The third byok provider talks only to the llama-swap gateway (D-BF2): t2i is a
synchronous JSON call, i2i a synchronous multipart edit, and the result is the
terminal poll (D-BF4). Every test runs against a fake transport — no network,
no gateway, no GPU. The request/response shapes are the D-BF7 probe recorded
in the task file (2026-12-01 window).
"""

from __future__ import annotations

import base64
import json
import sys
import tempfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend import output_folder, settings_store  # noqa: E402
from backend.byok.errors import ProviderError  # noqa: E402
from backend.byok.http import HttpResponse, RetryPolicy  # noqa: E402
from backend.byok.providers import ADAPTERS, get_adapter  # noqa: E402
from backend.byok.providers.base import Cost, Output  # noqa: E402
from backend.byok.providers.local import LocalAdapter  # noqa: E402
from backend.byok.spec import PROVIDER_NAMES, PROVIDERS  # noqa: E402
from backend.statuses import ProviderTaskStatus  # noqa: E402

FAST = RetryPolicy(max_attempts=1, base_delay_s=0, sleep=lambda s: None)

ALIAS = "kokon-flux-image-3-klein"
DEFAULT_BASE = "http://127.0.0.1:8081"
KEY = "gw-LOCAL-SECRET-1234567890"
PROMPT = "a small red circle on a white tile"

PNG_BYTES = (b"\x89PNG\r\n\x1a\n" + b"\x00\x01fake-png-payload" * 64)


class FakeTransport:
    """One or more queued responses; each item is an HttpResponse, a JSON
    mapping, or an exception. Records every call."""

    def __init__(self, *responses):
        self.responses = list(responses)
        self.calls = []

    def __call__(self, method, url, headers, body, timeout):
        self.calls.append({"method": method, "url": url, "headers": dict(headers),
                           "body": bytes(body) if body is not None else None,
                           "timeout": timeout})
        item = self.responses.pop(0) if self.responses else HttpResponse(500, b"no more responses")
        if isinstance(item, BaseException):
            raise item
        if isinstance(item, HttpResponse):
            return item
        return HttpResponse(200, json.dumps(item).encode())


def adapter(transport, **kw):
    return LocalAdapter(transport=transport, retry=kw.pop("retry", FAST))


def ok_response(data: list) -> HttpResponse:
    return HttpResponse(200, json.dumps({"created": 1, "data": data, "output_format": "png"}).encode())


# ------------------------------------------------------------------ registry


def test_registry_lists_local():
    assert "local" in ADAPTERS
    assert ADAPTERS["local"] is LocalAdapter
    assert ("kie", "piapi", "local") == PROVIDERS
    assert PROVIDER_NAMES["local"] == "Local"
    a = get_adapter("local")
    assert a.name == "local" and a.display_name == "Local"


def test_credential_wiring():
    from backend.byok import service

    assert service.CREDENTIALS["local"] == "local_gateway_key"
    assert "local_gateway_key" in settings_store.ALLOWED_CREDENTIALS


def test_submit_timeout_covers_a_full_local_image():
    assert LocalAdapter().submit_timeout_s == 1800


# ------------------------------------------------------------------ t2i build


@pytest.fixture
def no_gateway_env(monkeypatch):
    monkeypatch.delenv("BLOCKFLOW_LOCAL_GATEWAY", raising=False)


def test_t2i_build_is_the_upstream_json_form(no_gateway_env):
    req = adapter(FakeTransport()).build_request(ALIAS, "text_to_image", {"prompt": PROMPT, "resolution": "256x256"}, [])
    assert (req.provider, req.model_id, req.mode) == ("local", ALIAS, "text_to_image")
    assert req.method == "POST"
    assert req.url == f"{DEFAULT_BASE}/upstream/{ALIAS}/v1/images/generations"
    assert dict(req.headers)["Content-Type"] == "application/json"
    # The ledger's resolution choice (a "WxH" string) becomes the door's size.
    assert req.body == {"model": ALIAS, "prompt": PROMPT, "n": 1, "size": "256x256"}
    assert req.output_kind == "image"
    # The build is pure: no Authorization header, no secret anywhere.
    assert "Authorization" not in dict(req.headers)
    assert KEY not in json.dumps(req.body) and KEY not in str(req.headers)


def test_t2i_build_omits_size_when_no_resolution(no_gateway_env):
    req = adapter(FakeTransport()).build_request(ALIAS, "text_to_image", {"prompt": PROMPT}, [])
    assert "size" not in req.body
    assert req.body == {"model": ALIAS, "prompt": PROMPT, "n": 1}


def test_t2i_build_honours_the_gateway_env_override(monkeypatch):
    monkeypatch.setenv("BLOCKFLOW_LOCAL_GATEWAY", "http://10.0.0.9:9999/")
    req = adapter(FakeTransport()).build_request("kokon-h3-image", "text_to_image", {"prompt": PROMPT}, [])
    assert req.url == "http://10.0.0.9:9999/upstream/kokon-h3-image/v1/images/generations"
    assert req.body["model"] == "kokon-h3-image"


def test_t2i_build_rejects_a_missing_prompt(no_gateway_env):
    with pytest.raises(ProviderError) as exc:
        adapter(FakeTransport()).build_request(ALIAS, "text_to_image", {"prompt": "  "}, [])
    assert exc.value.kind == "validation"


def test_non_image_modes_are_unsupported(no_gateway_env):
    with pytest.raises(ProviderError) as exc:
        adapter(FakeTransport()).build_request(ALIAS, "text_to_video", {"prompt": PROMPT}, [])
    assert exc.value.kind == "unsupported"


# ------------------------------------------------------------------ i2i build


@pytest.fixture
def out(tmp_path, monkeypatch):
    root = tmp_path / "output"
    (root / "byok").mkdir(parents=True)
    monkeypatch.setattr(output_folder, "_state", output_folder.pinned_state(root))
    return root


def _ref_file(out: Path, name: str, data: bytes) -> Path:
    path = out / "byok" / name
    path.write_bytes(data)
    return path


def test_i2i_build_inlines_local_references_as_multipart(no_gateway_env, out):
    ref = _ref_file(out, "ref.png", b"ref-bytes")
    req = adapter(FakeTransport()).build_request(
        ALIAS, "image_to_image", {"prompt": PROMPT},
        [{"kind": "image", "url": str(ref)}])
    assert req.url == f"{DEFAULT_BASE}/upstream/{ALIAS}/v1/images/edits"
    assert dict(req.headers)["Content-Type"] == "multipart/form-data"
    assert req.body["model"] == ALIAS and req.body["prompt"] == PROMPT
    assert req.body["image"] == [str(ref)]
    assert "Authorization" not in dict(req.headers)


def test_i2i_build_sends_the_resolution_as_the_size_field(no_gateway_env, out):
    ref = _ref_file(out, "ref.png", b"ref-bytes")
    req = adapter(FakeTransport()).build_request(
        ALIAS, "image_to_image", {"prompt": PROMPT, "resolution": "768x1024"},
        [{"kind": "image", "url": str(ref)}])
    assert req.body["size"] == "768x1024"  # explicit size wins (an unsize edit ignores the reference)


def test_i2i_build_accepts_app_output_urls(no_gateway_env, out):
    ref = _ref_file(out, "ref.png", b"ref-bytes")
    resolved = ref.resolve()
    req = adapter(FakeTransport()).build_request(
        ALIAS, "image_to_image", {"prompt": PROMPT},
        [{"kind": "image", "url": "/outputs/byok/ref.png"}])
    assert req.body["image"] == [str(resolved)]


def test_i2i_build_rejects_a_missing_reference_file(no_gateway_env, out):
    with pytest.raises(ProviderError) as exc:
        adapter(FakeTransport()).build_request(
            ALIAS, "image_to_image", {"prompt": PROMPT},
            [{"kind": "image", "url": "/outputs/byok/nope.png"}])
    assert exc.value.kind == "validation"


def test_i2i_build_rejects_a_remote_reference(no_gateway_env, out):
    with pytest.raises(ProviderError) as exc:
        adapter(FakeTransport()).build_request(
            ALIAS, "image_to_image", {"prompt": PROMPT},
            [{"kind": "image", "url": "https://cdn.example/one.png"}])
    assert exc.value.kind == "validation"


# ------------------------------------------------------------------ submit


def _submit(transport, mode="text_to_image", params=None, refs=None, api_key=KEY):
    a = adapter(transport)
    req = a.build_request(ALIAS, mode, params or {"prompt": PROMPT}, refs or [])
    return a, a.submit(req, api_key)


def test_submit_decodes_b64_to_a_job_scoped_file(no_gateway_env):
    transport = FakeTransport(ok_response([{"b64_json": base64.b64encode(PNG_BYTES).decode()}]))
    a, result = _submit(transport)
    # One synchronous call; the key rides only in the Authorization header.
    assert len(transport.calls) == 1
    call = transport.calls[0]
    assert call["method"] == "POST"
    assert call["url"] == f"{DEFAULT_BASE}/upstream/{ALIAS}/v1/images/generations"
    assert call["headers"]["Authorization"] == f"Bearer {KEY}"
    sent = json.loads(call["body"])
    assert sent == {"model": ALIAS, "prompt": PROMPT, "n": 1}
    assert KEY not in call["body"].decode()
    # The call used the raised submit timeout.
    assert call["timeout"] == 1800
    # Synchronous success: the id is ours, the initial result is terminal.
    assert result.remote_job_id and len(result.remote_job_id) == 32
    initial = result.initial
    assert initial is not None and result.initial_error is None
    assert initial.status == ProviderTaskStatus.COMPLETED
    assert initial.remote_status == "done"
    assert initial.cost == Cost(0, "local")
    (out,) = initial.outputs
    assert out.kind == "image"
    path = Path(out.url)
    assert path.is_file() and path.is_absolute()
    assert path.read_bytes() == PNG_BYTES
    # The file lives in a job-scoped temp dir, not the output folder.
    assert str(path.parent).startswith(tempfile.gettempdir())


def test_submit_passes_through_a_real_url(no_gateway_env):
    transport = FakeTransport(ok_response([{"url": "http://cdn.example/x.png"}]))
    _, result = _submit(transport)
    (out,) = result.initial.outputs
    assert out == Output("image", "http://cdn.example/x.png")


def test_submit_401_is_auth_without_echoing_the_key(no_gateway_env):
    transport = FakeTransport(HttpResponse(401, json.dumps({
        "src": "llama-swap",
        "error": {"message": f"unauthorized: invalid or missing API key {KEY}",
                  "type": "authentication_error"}}).encode()))
    with pytest.raises(ProviderError) as exc:
        _submit(transport)
    assert exc.value.kind == "auth"
    assert KEY not in exc.value.message
    assert exc.value.http_status == 401


def test_submit_404_is_unsupported_and_names_the_door(no_gateway_env):
    transport = FakeTransport(HttpResponse(404, json.dumps({
        "src": "llama-swap",
        "error": {"message": "no router for requested model", "type": "invalid_request_error",
                  "code": "not_found"}}).encode()))
    with pytest.raises(ProviderError) as exc:
        _submit(transport)
    assert exc.value.kind == "unsupported"
    assert ALIAS in exc.value.message
    assert exc.value.retryable is False


def test_submit_door_400_is_validation_with_the_doors_words(no_gateway_env):
    transport = FakeTransport(HttpResponse(400, json.dumps({"error": "prompt required"}).encode()))
    with pytest.raises(ProviderError) as exc:
        _submit(transport, params={})
    assert exc.value.kind == "validation"
    assert "prompt required" in exc.value.message


def test_submit_429_is_rate_limited(no_gateway_env):
    transport = FakeTransport(HttpResponse(429, b""))
    with pytest.raises(ProviderError) as exc:
        _submit(transport)
    assert exc.value.kind == "rate_limited" and exc.value.retryable


def test_submit_5xx_is_retryable_provider_failure(no_gateway_env):
    from backend.byok.http import RetryPolicy

    transport = FakeTransport(HttpResponse(500, b"boom"))
    a = LocalAdapter(transport=transport, retry=RetryPolicy(max_attempts=3, base_delay_s=0,
                                                            sleep=lambda s: None))
    req = a.build_request(ALIAS, "text_to_image", {"prompt": PROMPT}, [])
    with pytest.raises(ProviderError) as exc:
        a.submit(req, KEY)
    assert exc.value.kind == "provider_failure" and exc.value.retryable
    # A submit is never retried inside the call: exactly one attempt.
    assert len(transport.calls) == 1


def test_submit_timeout_and_network_map_to_their_kinds(no_gateway_env):
    with pytest.raises(ProviderError) as exc:
        _submit(FakeTransport(TimeoutError()))
    assert exc.value.kind == "timeout" and exc.value.retryable
    with pytest.raises(ProviderError) as exc:
        _submit(FakeTransport(OSError("connection refused")))
    assert exc.value.kind == "network" and exc.value.retryable


def test_submit_non_json_success_is_malformed(no_gateway_env):
    transport = FakeTransport(HttpResponse(200, b"<html>gateways error page</html>"))
    with pytest.raises(ProviderError) as exc:
        _submit(transport)
    assert exc.value.kind == "malformed_response"


def test_submit_without_data_is_malformed(no_gateway_env):
    transport = FakeTransport({"created": 1})
    with pytest.raises(ProviderError) as exc:
        _submit(transport)
    assert exc.value.kind == "malformed_response"


def test_submit_requires_a_key():
    with pytest.raises(ProviderError) as exc:
        _submit(FakeTransport(ok_response([{"b64_json": ""}])), api_key="")
    assert exc.value.kind == "auth"


# ------------------------------------------------------------------ poll


def test_poll_serves_the_cached_result_twice(no_gateway_env):
    transport = FakeTransport(ok_response([{"b64_json": base64.b64encode(PNG_BYTES).decode()}]))
    a, result = _submit(transport)
    first = a.poll(result.remote_job_id, KEY, "image")
    second = a.poll(result.remote_job_id, KEY, "image")
    assert first == second == result.initial
    # A cached poll makes no network call.
    assert len(transport.calls) == 1


def test_poll_unknown_id_is_the_lost_generation_message():
    # A fresh adapter instance models a process restart: the registry is empty.
    a = adapter(FakeTransport())
    with pytest.raises(ProviderError) as exc:
        a.poll("0" * 32, KEY, "image")
    assert exc.value.kind == "unsupported"
    assert exc.value.retryable is False
    assert exc.value.message == "The local generation was lost when BlockFlow restarted; run it again."


# ------------------------------------------------------------------ upload / key / balance


def test_upload_file_is_unsupported():
    with pytest.raises(ProviderError) as exc:
        adapter(FakeTransport()).upload_file(Path("/tmp/x.png"), KEY)
    assert exc.value.kind == "unsupported"


def test_validate_key_200_counts_the_doors(no_gateway_env):
    doors = [{"id": "a"}, {"id": "b"}, {"id": "c"}]
    transport = FakeTransport({"data": doors})
    status = adapter(transport).validate_key(KEY)
    assert status.valid is True
    assert "3" in status.message and "doors" in status.message
    assert KEY not in status.message
    assert transport.calls[0]["headers"]["Authorization"] == f"Bearer {KEY}"
    assert transport.calls[0]["url"] == f"{DEFAULT_BASE}/v1/models"
    assert transport.calls[0]["method"] == "GET"


def test_validate_key_401_is_invalid():
    transport = FakeTransport(HttpResponse(401, b"{}"))
    status = adapter(transport).validate_key(KEY)
    assert status.valid is False
    assert "gateway key was rejected" in status.message
    assert KEY not in status.message


def test_validate_key_unreachable_is_neutral():
    transport = FakeTransport(OSError("connection refused"))
    status = adapter(transport).validate_key(KEY)
    assert status.valid is None
    assert "not reachable" in status.message
    assert KEY not in status.message


def test_get_balance_is_a_static_unavailable_row():
    transport = FakeTransport()
    bal = adapter(transport).get_balance("")  # never raises for a missing key
    assert (bal.provider, bal.status, bal.amount) == ("local", "unavailable", None)
    assert bal.message == "Local inference has no account balance."
    assert transport.calls == []
