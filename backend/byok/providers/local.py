"""The local provider adapter: the box gateway's OpenAI image routes.

The third byok provider unbundles generation from the closed cloud providers:
it talks only to the box's llama-swap gateway (D-BF2), which fronts the
box's stable-diffusion.cpp image doors. Both routes are synchronous (D-BF4):
``submit`` is the whole generation, and ``poll`` serves the terminal result
from a process-local registry (D-001-c — a restart loses it, and says so).

The request/response shapes are the D-BF7 live probe (2026-12-01 window):

- t2i  ``POST /upstream/<alias>/v1/images/generations``
       JSON ``{"model", "prompt", "n", "size"?}`` →
       ``{"created", "data": [{"b64_json", "generation_info"}], "output_format"}``
- i2i  ``POST /upstream/<alias>/v1/images/edits``
       multipart: files ``image[]`` (repeatable) plus fields
       ``model``/``prompt``/``n``/``size?`` → same response shape
       (a JSON body is rejected by the door: multipart only)
- errors: ``401`` bad gateway key; ``404`` unknown door; ``400`` a door-level
  rejection (``{"error": "<message>"}``).

``size`` is the ledger's ``resolution`` choice for the local provider: a
``"WxH"`` string as the door names it (task-003 probes).

The gateway key is the stored ``local_gateway_key`` credential: it rides only
in the ``Authorization`` header, never in a body. The model id is the gateway
alias (D-BF5). ``base`` comes from ``BLOCKFLOW_LOCAL_GATEWAY`` (default
``http://127.0.0.1:8081``).
"""

from __future__ import annotations

import base64
import json
import mimetypes
import os
import tempfile
import uuid
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from backend.byok import references
from backend.byok.errors import ProviderError, classify
from backend.byok.http import HttpResponse, json_body, lenient_json, send, with_retry
from backend.byok.providers.base import (
    Balance,
    Cost,
    KeyStatus,
    Output,
    PollResult,
    ProviderAdapter,
    ProviderRequest,
    SubmitResult,
)
from backend.byok.spec import Reference
from backend.statuses import ProviderTaskStatus

DEFAULT_BASE = "http://127.0.0.1:8081"
IMAGE_MODES: tuple[str, ...] = ("text_to_image", "image_to_image")

# The one terminal result per submitted job. Process-local on purpose: it is
# not stored state, so a restart loses it by construction (D-001-c).
_RESULTS: dict[str, PollResult] = {}

_LOSSY_OUTPUT_EXTS: Mapping[str, str] = {"png": ".png", "jpeg": ".jpg", "jpg": ".jpg",
                                         "webp": ".webp", "gif": ".gif"}


def _output_ext(output_format: Any) -> str:
    return _LOSSY_OUTPUT_EXTS.get(str(output_format or "png").strip().lower(), ".png")


def _error_detail(body: bytes) -> str:
    """The provider's words out of a gateway error body (redaction and
    trimming happen in ``classify``/``provider_message``)."""
    if not body:
        return ""
    try:
        data = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return body[:300].decode("utf-8", errors="replace")
    if isinstance(data, Mapping):
        err = data.get("error")
        if isinstance(err, str):
            return err
        if isinstance(err, Mapping):
            msg = err.get("message")
            if isinstance(msg, str):
                return msg
        for key in ("msg", "message", "detail"):
            value = data.get(key)
            if isinstance(value, str):
                return value
        return json.dumps(data)[:300]
    if isinstance(data, str):
        return data
    return json.dumps(data)[:300]


class LocalAdapter(ProviderAdapter):
    name = "local"

    # A synchronous generation: a klein image takes ~20 s, an H3 image a
    # couple of minutes; 1800 s also covers the gateway booting a cold door.
    submit_timeout_s: float = 1800.0

    def __init__(self, transport=None, retry=None) -> None:
        super().__init__(transport, retry)
        self.base = (os.environ.get("BLOCKFLOW_LOCAL_GATEWAY") or DEFAULT_BASE).rstrip("/")

    # -- request construction (pure: no key, no file bytes) -------------------

    def _route(self, alias: str, mode: str) -> str:
        path = "v1/images/generations" if mode == "text_to_image" else "v1/images/edits"
        return f"{self.base}/upstream/{alias}/{path}"

    @staticmethod
    def _prompt(params: Mapping[str, Any] | None) -> str:
        prompt = (params or {}).get("prompt")
        if not isinstance(prompt, str) or not prompt.strip():
            raise ProviderError("validation", "A prompt is required for a local image.",
                                provider="local", retryable=False)
        return prompt.strip()

    @staticmethod
    def _size(params: Mapping[str, Any] | None) -> str | None:
        # The ledger's resolution choice (a "WxH" string, task-003) is the door's size.
        size = (params or {}).get("resolution")
        if isinstance(size, str) and size.strip():
            return size.strip()
        return None  # let the door use its own default

    def build_request(self, model_id: str, mode: str, params: Mapping[str, Any] | None,
                      reference_list: Sequence[Reference | Mapping[str, Any]] | None) -> ProviderRequest:
        if mode not in IMAGE_MODES:
            raise ProviderError("unsupported",
                                "Local generation supports images only; video is a later phase.",
                                provider=self.name, retryable=False)
        alias = model_id  # the model id is the gateway alias (D-BF5)
        body: dict[str, Any] = {"model": alias, "prompt": self._prompt(params), "n": 1}
        size = self._size(params)
        if size:
            body["size"] = size
        if mode == "text_to_image":
            return ProviderRequest(
                provider=self.name, model_id=alias, mode=mode, method="POST",
                url=self._route(alias, mode),
                headers=(("Content-Type", "application/json"),),
                body=body, output_kind="image")
        # i2i: the door takes multipart only; the file bytes are read in
        # submit, so the request record stays JSON-safe (D-001-b).
        images = [self._reference_path(ref) for ref in (reference_list or [])]
        if not images:
            raise ProviderError("validation",
                                "Connect at least one image reference for local image editing.",
                                provider=self.name, retryable=False)
        body["image"] = images
        return ProviderRequest(
            provider=self.name, model_id=alias, mode=mode, method="POST",
            url=self._route(alias, mode),
            headers=(("Content-Type", "multipart/form-data"),),
            body=body, output_kind="image")

    def _reference_path(self, ref: Reference | Mapping[str, Any]) -> str:
        url = ref.url if isinstance(ref, Reference) else (ref or {}).get("url")
        url = str(url or "").strip()
        if not url:
            raise ProviderError("validation", "A reference has no file or URL.",
                                provider=self.name, retryable=False)
        if references.is_http_url(url):
            raise ProviderError("validation",
                                "Local references are inlined from this machine; this one is a remote URL.",
                                provider=self.name, retryable=False)
        try:
            path = references.resolve_local(url)
        except references.UnsafePathError as exc:
            raise ProviderError("validation", str(exc), provider=self.name, retryable=False) from None
        if not path.is_file():
            raise ProviderError("validation", f"Reference file not found: {path.name}",
                                provider=self.name, retryable=False)
        return str(path)

    # -- network ---------------------------------------------------------------

    def _multipart_body(self, body: Mapping[str, Any]) -> tuple[bytes, str]:
        boundary = f"----byoklocal{uuid.uuid4().hex}"
        fields = {"model": str(body.get("model", "")), "prompt": str(body.get("prompt", ""))}
        if body.get("size"):
            fields["size"] = str(body["size"])
        fields["n"] = str(body.get("n", 1))
        lines: list[bytes] = []
        for name, value in fields.items():
            lines += [f"--{boundary}".encode(),
                      f'Content-Disposition: form-data; name="{name}"'.encode(),
                      b"", value.encode("utf-8")]
        for path in body.get("image", ()):
            p = Path(path)
            ctype = mimetypes.guess_type(p.name)[0] or "application/octet-stream"
            lines += [f"--{boundary}".encode(),
                      f'Content-Disposition: form-data; name="image[]"; filename="{p.name}"'.encode(),
                      f"Content-Type: {ctype}".encode(),
                      b"", p.read_bytes()]
        lines.append(f"--{boundary}--".encode())
        return b"\r\n".join(lines), f"multipart/form-data; boundary={boundary}"

    def _fail(self, resp: HttpResponse, key: str, alias: str) -> None:
        if resp.status == 401:
            raise ProviderError("auth", "The gateway key was rejected.", provider=self.name,
                                retryable=False, http_status=401, provider_code="unauthorized")
        if resp.status == 404:
            raise ProviderError("unsupported",
                                f"Local door '{alias}' was not found by the gateway — it is missing from "
                                "the gateway config.",
                                provider=self.name, retryable=False, http_status=404, provider_code="not_found")
        raise classify(self.name, self.display_name, resp.status, _error_detail(resp.body), api_key=key,
                       http_status=resp.status)

    def submit(self, request: ProviderRequest, api_key: str) -> SubmitResult:
        key = self._require_key(api_key)
        headers: dict[str, str] = {"Authorization": f"Bearer {key}"}
        content_type = dict(request.headers).get("Content-Type", "application/json")
        if content_type.startswith("multipart"):
            body, content_type = self._multipart_body(request.body)
        else:
            body = json_body(request.body)
        headers["Content-Type"] = content_type
        # Never retried inside the call: a retry would be a second generation.
        resp = send(self.transport, request.method, request.url, headers, body,
                    timeout=self.submit_timeout_s, provider=self.name, api_key=key)
        if resp.status >= 400:
            self._fail(resp, key, request.model_id)
        return self._success(resp, request.model_id)

    def _success(self, resp: HttpResponse, alias: str) -> SubmitResult:
        data = lenient_json(resp)
        if not isinstance(data, Mapping):
            raise ProviderError("malformed_response",
                                "The gateway returned a response that is not valid JSON.",
                                provider=self.name, retryable=resp.status >= 500, http_status=resp.status)
        items = data.get("data")
        if not isinstance(items, Sequence) or not items:
            raise ProviderError("malformed_response", "The gateway answered without a 'data' list.",
                                provider=self.name, retryable=resp.status >= 500, http_status=resp.status)
        # D-001-a: decoded b64 lands in a job-scoped temp dir; the service's
        # output path moves/removes it (task-002).
        out_dir = tempfile.mkdtemp(prefix="blockflow-local-")
        outputs: list[Output] = []
        for index, item in enumerate(items):
            if isinstance(item, Mapping) and item.get("b64_json"):
                path = Path(out_dir) / f"{uuid.uuid4().hex[:12]}-{index}{_output_ext(data.get('output_format'))}"
                path.write_bytes(base64.b64decode(str(item["b64_json"])))
                outputs.append(Output("image", str(path)))
            elif isinstance(item, Mapping) and item.get("url"):
                outputs.append(Output("image", str(item["url"])))
            else:
                raise ProviderError("malformed_response",
                                    f"The gateway's result {index} carried no b64_json or url.",
                                    provider=self.name, retryable=False, http_status=resp.status)
        remote_job_id = uuid.uuid4().hex
        result = PollResult(ProviderTaskStatus.COMPLETED, "done", outputs=tuple(outputs), cost=Cost(0, "local"))
        _RESULTS[remote_job_id] = result
        return SubmitResult(remote_job_id, initial=result)

    def poll(self, remote_job_id: str, api_key: str, expected_kind: str | None = None) -> PollResult:
        result = _RESULTS.get(remote_job_id)
        if result is None:
            raise ProviderError("unsupported",
                                "The local generation was lost when BlockFlow restarted; run it again.",
                                provider=self.name, retryable=False)
        return result

    def upload_file(self, path: Path, api_key: str) -> str:
        # Defence in depth: local references are inlined, never uploaded.
        # No provider_code, so the media layer does not offer the public
        # temp-file fallback for a local reference.
        raise ProviderError("unsupported",
                            "Local references are inlined into the request; the gateway has no upload route.",
                            provider=self.name, retryable=False)

    def validate_key(self, api_key: str) -> KeyStatus:
        key = self._require_key(api_key)
        try:
            resp = with_retry(lambda: send(self.transport, "GET", f"{self.base}/v1/models",
                                           {"Authorization": f"Bearer {key}"}, None,
                                           timeout=self.poll_timeout_s, provider=self.name, api_key=key),
                              self.retry)
        except ProviderError as err:
            if err.kind == "auth":
                return KeyStatus(self.name, False, "The gateway key was rejected.")
            # A down gateway is not a bad key: report it neutrally.
            return KeyStatus(self.name, None, f"The gateway at {self.base} is not reachable.")
        if resp.status == 401:
            return KeyStatus(self.name, False, "The gateway key was rejected.")
        if resp.status != 200:
            return KeyStatus(self.name, False, f"The gateway answered {resp.status}.")
        data = lenient_json(resp)
        doors = data.get("data") if isinstance(data, Mapping) else None
        count = len(doors) if isinstance(doors, Sequence) else 0
        return KeyStatus(self.name, True, f"Gateway key is valid; {count} doors configured.")

    def get_balance(self, api_key: str) -> Balance:
        # No network: a local door has no account to read.
        return Balance(self.name, "unavailable", message="Local inference has no account balance.")
