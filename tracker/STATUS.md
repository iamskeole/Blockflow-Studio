# STATUS — BlockFlow local

Dated log, newest first. One entry per task close (or owner interaction that
moves the plan). Ends with the decision checklist and the queue.

---

Updated 2026-12-01, later still (**task-001 closed: the LocalAdapter ships; D-BF7 settled by live probe; task-002 is now current**):

- **D-BF7 settled** by the live probe (first GPU window run under the window
  protocol now documented in the AGENTS.md preamble; answers and timings in
  the task file's decisions). The adapter uses the explicit upstream form
  `POST /upstream/<alias>/v1/...`; t2i is JSON, edit is multipart-only
  (`image[]` files); responses are `data[].b64_json` (no `url` on this
  build; a real one would be passed through); `size` is a `"WxH"` string
  sent only when present (the door defaults to 512²; this build's edit does
  not follow reference dimensions); 401/404/400 shapes recorded.
- **Shipped** (`backend/byok/providers/local.py` + registry, TDD — 30 new
  tests in `tests/test_byok_local_provider.py`, all mocked transport):
  `build_request` (t2i JSON / i2i multipart with inlined local references —
  the request record stays JSON-safe, D-001-b), `submit` (one synchronous
  call, never retried inside the call, 1800 s timeout, b64 → job-scoped
  temp file, `SubmitResult(initial=PollResult(COMPLETED, "done", cost
  (0, "local")))`, D-001-a), `poll` (module-level registry, D-001-c; an
  unknown id after a restart says so and is not retried), `validate_key`
  (keyed `GET /v1/models`; a down gateway is neutral, a bad key is not),
  `get_balance` (static `unavailable` — a local door has no account),
  `upload_file` (refused — local references are inlined). Registry in one
  change: `PROVIDERS`/`PROVIDER_NAMES`, `ADAPTERS`, `CREDENTIALS`,
  `ALLOWED_CREDENTIALS` (`local_gateway_key`), `_absent("local")` on all
  15 ledger models, catalog fixture regenerated.
- **Ripples (all exact-set pins updated, none weakened):** settings
  store/routes + the no-browser-storage guard now include
  `local_gateway_key`; the balances suite gained the local row (unconfigured
  = not_configured, configured = one static unavailable row, zero network
  calls); MCP `list_models` reports the third provider (full MCP support is
  task-005); the frontend catalog test and the AGENTS.md quick-facts row
  name `local`. The local key's Settings UI stays task-004, per PLAN §4.
- **Gates:** ruff; pytest 3380 passed / 28 skipped (fastmcp suite 544
  passed, run with `--with fastmcp`); tsc; ESLint 0 errors; Vitest
  2470/2470; production build; public-tree check. The probe's window left
  the box as found (vLLM `qwen3.8-27b` revived, card drained after unload).

**Queue:** `todo/` now holds **task-002** (local job lifecycle — current
task; its trigger fired with this close). Parked on their triggers:
003–006 (WP1), 007–010 (WP2), 011–016 (owner triggers).

---

Updated 2026-12-01, later (**owner's follow-ups: the tracker is committed, the forecast is durable**):
the owner ruled on the tracker's status — **this is our fork, so we set our
own rules: `tracker/` is committed** (not git-ignored) so the plan, queue
and audits survive a box failure; it stays out of any future upstream PR
(the kokon-ee pattern), and the upstream test suite stays green with it
tracked (one forbidden-vocabulary hit in PLAN.md found and reworded during
this pass). **D-BF6 updated accordingly** (PLAN §6, the AGENTS.md preamble,
the `.gitignore` entry removed). Second follow-up: **`FORECAST.md` added** —
the a-priori estimates from the 2026-12-01 recon (video weights/footprint,
per-second-of-video time bands, door boots, image-door guesses, $0 cost)
with empty Reality columns; tasks 006/007/010 fill them as they run, and
the file is the calibration record (any >2× miss gets a cause note).
Committed and pushed to the fork (branch `main`, origin
`iamskeole/Blockflow-Studio`) as a clean base state before work starts.

---

Updated 2026-12-01 (**tracker created — the unbundle plan is scoped; task-001 is the current task**):
recon done on this fresh fork (upstream `Hearmeman24/Blockflow-Studio`):

- **Security (audits/security-recon.md):** no telemetry, no hidden phone-home.
  Complete egress inventory: Kie/PiAPI (user keys, by design), the GitHub
  release check (unauthenticated, ≤1/6 h, off-able), self-update (git
  ff-only on explicit click), OpenRouter (opt-in prompt writer), tmpfiles.org
  (opt-in storage mode, fails closed to local-only), manual price-ledger sync,
  first-run npm/uv installs. Frontend fetches only its own backend. Two
  posture items for task-016: point `BLOCKFLOW_UPDATE_REPO` at the fork (or
  disable checks), and keep `asset_storage_mode` at the local-only default.
- **Box (apollo):** gateway `127.0.0.1:8081` (llama-swap v269, keyed) with the
  three image doors live (`kokon-h3-image`, `kokon-qwen-image-2.1-turbo/full`,
  `kokon-flux-image-3-klein`) + PUP + vLLM chat; sd-cpp named slot at
  `0915ceba` (2026-12-01) **already contains the full H3 video pipeline**
  (DiT, video VAE, audio VAE, fl2va/ref2va recipes) — no rebuild needed for
  video, only a door. Constraints: 24 GB card, ~15 GB RAM (no offload
  headroom), 55 GB disk free.
- **H3 video feasibility (audits/h3-video-feasibility.md):** 33B omni model
  (13B AdaLN cacheable ≈ 20B active); official deployment 4×H200 → quantized
  single-GPU is the only path. Unsloth pruned FL2VA GGUFs (Q2_K 6.7 GB …
  Q8_0 21.4 GB) + the on-box P-H3 INT8 TE + video VAE + audio VAE fit the
  card at Q3_K/Q4_K. Real-world 3090-class timings: 5 s @ 1344×768 full 50
  steps ≈ 12 min; 10 s ≈ 25–50 min; 4–8-step turbo 10 s ≈ 6–12 min. License:
  MiniMax H3 community license (US/UK/EU/KR excluded from free tier; hosted/
  commercial use needs their license + attribution; private local use in
  covered territories fine — the box already runs H3-Image under the same).
- **Architecture fit:** the byok layer is ledger-driven with one adapter file
  per provider (`ProviderAdapter`: build_request / submit / poll /
  upload_file / validate_key / get_balance) — a `local` provider = adapter +
  registry entries + ledger entries + fixture regen; blocks, MCP, characters
  and artifacts light up without further plumbing. The one structural gap:
  Kie/PiAPI are submit→poll, local inference is one long synchronous call —
  bridged per D-BF4 (images) and by a cancellable `sd-cli` child (video).

Plan written (`PLAN.md`, WP1 image PoC / WP2 video close / WP3 parked).

**Repo wiring + verification (same session):** the tracker is git-ignored
(`.gitignore` entry); the fork preamble is at the top of `AGENTS.md`
(mission + working-state/queue discipline — modeled on kokon-ee's, kept
outside the upstream text). Verified against the upstream suite: full
`uv run python -m pytest tests/ -q` → **3349 passed, 28 skipped**
(the 2 fastmcp-gated MCP tests skip by design; run them with
`uv run --with fastmcp python -m pytest tests/test_mcp_*.py -q` when a
task touches MCP).

**Box env fact (for future sessions):** this clone's `.venv` was empty and
bare `uv run` picked the box's default Python **3.15**, where the locked
pillow has no wheel and its source build fails (no libjpeg headers) — so
`uv run` died before running anything. Fixed by syncing on the box's
linuxbrew 3.12: `uv sync --frozen --python 3.12 --extra dev` (app deps +
pytest/ruff; the dev extra is opt-in, matching AGENTS' "app.py installs
only what the app needs"). `uv run` now works; if a future session sees
the pillow build error again, that is the fix (and `scripts/doctor.py`
reports the interpreter).

**Queue:** `todo/` holds **task-001** (the LocalAdapter image client — current
task). Parked on their triggers: 002–006 (each = previous task done),
007–010 (WP1 closed + owner's GO for video), 011–016 (owner triggers).

---

## Decisions

- [x] D-BF1 — image PoC first, video close second (owner, 2026-12-01)
- [x] D-BF2 — local provider talks only to the gateway, never engine ports
- [x] D-BF3 — local models cost $0 (estimate and job.cost), budget never blocks
- [x] D-BF4 — images: synchronous call in `submit`; cancel discards, door finishes
- [x] D-BF5 — local model ledger id = the gateway alias
- [x] D-BF6 — tracker/ is **committed to the fork** (owner, 2026-12-01: fork rules; box-failure recovery; excluded from any upstream PR; kept clean of the upstream test's vocabulary)
- [x] D-BF7 — gateway route form + response shape (settled by the task-001 live probe, 2026-12-01: upstream form, JSON t2i / multipart edit, b64_json out)
- [ ] D-BF8 — H3 video quant start (pending in task-007; lean: pruned Q3_K FL2VA)

## Queue

- **todo/** (oldest = current): task-002 local job lifecycle
- **parked/**: task-002 job lifecycle → task-003 ledger image models →
  task-004 frontend key + picker → task-005 MCP/budget → task-006 live PoC
  verification (WP1); task-007 H3 video door → task-008 local video execution
  → task-009 ledger video → task-010 video live close (WP2); task-011 prompt
  writer, task-012 TTS, task-013 STT, task-014 Ref2VA/omni, task-015 few-step
  turbo, task-016 fork hardening (WP3, owner triggers).
