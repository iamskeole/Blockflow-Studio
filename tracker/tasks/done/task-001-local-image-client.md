# Task-001 (done) — the LocalAdapter: OpenAI image client through the gateway

**Created:** 2026-12-01 (tracker scoping session). WP1 step 1 of the image PoC
(D-BF1).

## goal

A third byok provider, `local`, whose adapter speaks the box's gateway
(`http://127.0.0.1:8081`, Bearer = the saved `local_gateway_key`) over the
OpenAI image routes of the stable-diffusion.cpp doors. This task ships the
adapter and its registry — **no ledger models yet** (that is task-003) — so
`get_adapter("local")` works end-to-end and the provider is known to the
settings store, with every gate green.

## acceptance criteria

1. **Live probe first (settles D-BF7; read-only + one tiny generation, ~1 min
   GPU; do it in one sitting and record the answers in `## decisions` below):**
   - `curl -s -H "Authorization: Bearer <key>" http://127.0.0.1:8081/v1/models`
     → 200 with the door alias list (proves the key; note which aliases the
     gateway reports).
   - one tiny t2i through **both** addressings:
     `POST http://127.0.0.1:8081/upstream/kokon-flux-image-3-klein/v1/images/generations`
     and `POST http://127.0.0.1:8081/v1/images/generations` with
     `{"model": "kokon-flux-image-3-klein", ...}` (smallest door; keep the
     request minimal, e.g. 256×256 or the door's minimum size) — record which
     form the doors accept and the **exact response shape**
     (`data[].b64_json` vs `data[].url`; content-type; any size/param the
     door rejects).
   - one tiny edit: `POST .../v1/images/edits` with a small PNG — record
     whether it is multipart (`image`/`images[]`) or b64, and whether the
     output follows the reference dimensions (the door's yaml says yes).
2. `backend/byok/providers/local.py` — `LocalAdapter(ProviderAdapter)`:
   - `name = "local"`.
   - `build_request(model_id, mode, params, refs) -> ProviderRequest`:
     t2i → `POST {base}/upstream/{alias}/v1/images/generations` with
     `{"model": alias, "prompt": ..., "size": ..., "n": 1}` (per D-BF7);
     i2i → the edit route with the reference file(s) inlined (b64 or
     multipart per the probe). `base` from env `BLOCKFLOW_LOCAL_GATEWAY`
     (default `http://127.0.0.1:8081`); the alias is the model id (D-BF5).
     References arrive as local paths (task-002 makes that so); read the
     file bytes here. No secret ever in the body; the key only in the
     `Authorization` header (the `ProviderRequest` contract).
   - `submit(request, api_key) -> SubmitResult`: the **synchronous** call
     (D-BF4) via the transport, `submit_timeout_s` raised (≈1800 s — a klein
     image takes ~20 s, an H3 image ~1–2 min). On success return
     `SubmitResult(remote_job_id=<uuid4 hex>, initial=PollResult(COMPLETED,
     remote_status="done", outputs=..., cost=Cost(0, "local")))`. Output
     resolution: `b64_json` → decode to a file in a job-scoped temp dir,
     `Output("image", <absolute path>)`; a real http URL → pass through
     (the service downloads it like any provider). Map failures to
     `ProviderError` kinds: 401 → `auth` (bad gateway key), 404/unknown
     model → `unsupported` with a readable message naming the alias (door
     missing from the gateway config), 4xx with a door error message →
     `validation` (include the door's message, redacted), 5xx/timeout/
     connection → the retryable kinds per `backend/byok/errors.py`
     `RETRY_POLICY`.
   - `poll(remote_job_id, api_key, expected_kind) -> PollResult`: serve the
     cached terminal result from a process-local registry keyed by
     `remote_job_id` (idempotent; `_follow` may call it more than once).
     Unknown id (a restart happened) → raise `ProviderError` with a
     non-retryable kind and the message "The local generation was lost when
     BlockFlow restarted; run it again." (kind: decide from the
     `errors.py` vocabulary — `unavailable` if it exists, else
     `unsupported`; test whichever is chosen.)
   - `upload_file(path, api_key)` → raise `ProviderError("unsupported", …)`
     — local references are inlined, never uploaded (task-002's media branch
     means this is never called for local anyway; defence in depth).
   - `validate_key(api_key) -> KeyStatus`: keyed `GET {base}/v1/models` —
     200 → valid (message: count of local doors seen); 401 → invalid
     ("gateway key was rejected"); unreachable → valid=None with the
     gateway-down message. Never echoes the key.
   - `get_balance(api_key) -> Balance`: `Balance("local", status="unavailable",
     message="Local inference has no account balance.")` — never raises for
     a missing key nuance beyond the gateway being unreachable.
3. **Registry (all in one change so the gates stay green):**
   - `backend/byok/spec.py`: `PROVIDERS += ("local",)`,
     `PROVIDER_NAMES["local"] = "Local"`.
   - `backend/byok/providers/__init__.py`: `ADAPTERS["local"] = LocalAdapter`.
   - `backend/byok/service.py`: `CREDENTIALS["local"] = "local_gateway_key"`.
   - `backend/settings_store.py`: `ALLOWED_CREDENTIALS += ("local_gateway_key",)`.
   - Every existing `ModelEntry` in `catalog.py` gains an
     `_absent("local")` offering (foot-gun 6 in PLAN.md) — mechanical,
     same commit.
   - Regenerate the frontend catalog fixture:
     `uv run python tests/test_byok_catalog_fixture.py`.
4. **Tests (TDD: write the failing tests first, per AGENTS.md):**
   `tests/test_byok_local_provider.py` (+ additions to the existing trio):
   - exact request bodies/URLs/headers for t2i and i2i against a **mocked
     transport** (the `test_byok_requests.py` pattern; assert the Bearer
     header carries the key value passed in, the `/upstream/<alias>/` path,
     and the b64/multipart encoding of a reference);
   - submit: b64_json response decodes to a real temp file (bytes round-trip
     test); http URL response passes through; 401/404/5xx/timeout map to the
     right `ProviderError` kinds; `initial` is set and `poll` returns the
     same result twice;
   - unknown-id poll after a "restart" (fresh registry) → the lost message;
   - `validate_key` (200/401/unreachable), `get_balance` (unavailable row);
   - registry: `get_adapter("local")` constructs; a fake door 404 names the
     alias in the message;
   - update `tests/test_byok_ledger.py` expected lists for the new provider
     (the catalog now has three providers per model).
5. **Gates:** `uv run ruff check .`, `uv run pytest tests/ -q`,
   `npm --prefix frontend exec -- tsc --noEmit -p frontend` (the fixture
   type), frontend Vitest if the fixture shape touched a test, and
   `uv run python tests/test_public_tree.py -q` (the tracked-file diff stays
   inside the allowed surface).

## blockers

- The live probe (1) needs the gateway key — it is read at runtime
  (gateway config / the owner pastes it in-app later; never written here).
  If the gateway is down or a door is busy, the probe waits — not a
  blocker to writing the failing tests first.
- If the probe shows the doors reject the bare `/v1/...` swap form or
  require a non-OpenAI parameter, the client follows what the doors accept —
  record it under D-BF7; do not fork or patch the engines (rule 4).

## decisions

- **D-BF7 (settled by the live probe, 2026-12-01, window at
  `/tmp/bf-task001-probe/` — the first GPU window run under the protocol now
  documented in the AGENTS.md preamble):**
  - **Route form:** both addressings work — `POST /upstream/<alias>/v1/...`
    (explicit) and bare `POST /v1/...` with a `model` field the gateway
    routes on. The adapter uses the **upstream form** (explicit; no reliance
    on the gateway parsing the body for routing).
  - **Response shape:** `200` JSON `{"created": <unix-ts>, "data": [{
    "b64_json": <base64 PNG>, "generation_info": <str>}], "output_format":
    "png"}`. **No `url` on this build** (the shim only emits b64); the
    adapter still passes a real http(s) `data[].url` through, defensively.
  - **Edit input form:** **multipart only** — JSON body is rejected with
    `400 {"error": "Content-Type must be multipart/form-data"}`. Fields:
    files `image[]` (repeatable; legacy `image` fallback) and `prompt`
    (required), optional `n`, `size`, `mask`, `output_format`. Both the
    upstream and the bare form accept it.
  - **Door size constraints (klein, sd-cpp build 52491bd):** `size` is a
    `"WxH"` string; `256x256` accepted (no floor rejected it); omitted
    `size` falls back to the door's default, **512x512** on this door
    (owner's fast-iteration default, 11-27) — and an **edit with no `size`
    keeps that default, it does not follow the reference dimensions** on
    this build (the H3 door's yaml claims follow-reference; the klein edit
    output measured 512x512 from a 320x240 reference). An explicit `size`
    always wins. The adapter therefore sends `size` whenever the request
    has one, and otherwise lets the door choose.
  - **Error shapes:** `401 {"src":"llama-swap","error":{"message":
    "unauthorized: invalid or missing API key","type":
    "authentication_error"}}`; unknown model on the bare form `404 {"error":
    {"message": "no router for requested model",…}}`; unknown door on the
    upstream form `404 {"error":{"message": "model not found",…}}` — both
    map to `unsupported` naming the alias. Door-level parameter rejections
    come back as `400` with `{"error": "<message>"}` (e.g. `prompt required`,
    `invalid params`).
  - **Timings (klein, this box):** cold boot ~5 s (files in page cache),
    256² t2i 10.5 s cold / **1.5 s warm**, 512² edit **~5.3 s** warm. The
    vLLM revival after the window took ~64 s (boot + 1 token) from a drained
    card.
- **D-001-a:** temp-file home for decoded b64 outputs before the service
  moves them to the output folder (task-002): `tempfile.mkdtemp` per job,
  cleaned by the service's existing output-removal path.
- **D-001-b:** the `ProviderRequest` for an i2i edit carries only JSON-safe
  data — `body = {"model", "prompt", "image": [<local path>…]}` with
  `Content-Type: multipart/form-data` (no boundary yet); `submit` reads the
  file bytes and encodes the `image[]` parts (single boundary), so the job
  request record stays serialisable and the key never appears in the body
  (Authorization header only).
- **D-001-c:** `poll` keeps its registry in a module-level dict keyed by
  `remote_job_id` (process-local, per the task spec); it is not part of any
  stored state, so a restart loses it by construction.

## close (2026-12-01)

Gates green: ruff; `uv run pytest tests/ -q` → 3380 passed / 28 skipped
(fastmcp-gated MCP suite run separately with `--with fastmcp` → 544 passed);
tsc; ESLint (0 errors, pre-existing warnings only); Vitest 2470/2470;
production build; `uv run python tests/test_public_tree.py -q`;
catalog fixture regenerated (`uv run python tests/test_byok_catalog_fixture.py`,
status-contract fixture byte-identical).

Ripples absorbed in the same commit (all exact-set pins updated, none
weakened): settings store + routes and the no-browser-storage guard gained
`local_gateway_key`; the balances suite gained the static-unavailable local
row and the three-provider result set; the MCP `list_models` fixture view
gained the local provider; the frontend catalog test lists the third
provider; the AGENTS.md quick-facts provider row now names `local`. The
local key's Settings UI (paste + validate) and the picker are task-004, per
PLAN §4 — deliberately not part of this task.
