# STATUS — BlockFlow local

Dated log, newest first. One entry per task close (or owner interaction that
moves the plan). Ends with the decision checklist and the queue.

---
Updated 2026-12-01, latest still (**task-006 in progress: the live PoC battery is done — every acceptance criterion except the owner's visual verdict; the task stays current until D-006-a**):

- **The battery (three window jobs, `_jobs/bf006-battery/`; every window
  restored the session model to a verified 200 before its DONE marker):**
  validate-key valid in <1 s ("30 doors configured"); t2i on all three
  doors at 1024x1024 (fixed prompt, label "WP1 battery") — qwen-turbo
  **29 s** (4 s cold boot), klein **26 s** (1 s), h3 **19 s** (0–3 s, warm
  page cache); i2i on h3 editing its own t2i output in **65 s** (door warm).
  Every job COMPLETED with `cost {0, local}`; files in `output/byok/`.
  Door VRAM peaks (2 s sampler): qwen-turbo 14.7 GB, klein 13.7 GB, h3
  18.5/19.0 GB (i2i) — all fit the 24 GB card; vLLM alone holds 23.7 GB,
  which is why the router evicts it for every door request.
- **Interrupt semantics, proven in the gateway journal (window 3, 7 s
  grace — window 2's 10 s/5 s attempts found the doors simply too fast at
  1024x1024):** cancel mid-generation → job **CANCELLED in 8 s**, no output
  file, and the door kept sampling to completion *after* the client
  disconnect (only an explicit model unload stopped it — D-BF4, unambiguous
  for the restart job, which the journal shows **starting sampling after**
  its 499). Restart mid-generation (owner-approved) → app down 1 s, back in
  4 s, `doctor --expect-running` green, job **FAILED** on startup recovery,
  orphaned result never stored.
- **Two defects found and fixed (TDD, in-task scope):** **W2 (D-006-d)** —
  startup recovery said of a lost *local* job "check your provider
  dashboard… not billed twice"; `job_store.recover_after_restart` now picks
  local-aware wordings (`INTERRUPTED_LOCAL_*` — "the local stack is free, so
  nothing was charged; run it again"). **W3 (D-006-e)** — a legitimate repo
  `.env` (the LAN origin, below) leaked into the test session through
  `config._load_env_file` and broke `test_session_env`; `tests/conftest.py`
  now pins the five session vars to the empty string (present-but-empty
  blocks the injection; every reader treats "" as unset). Recorded, not
  fixed, **D-006-f**: a job cancelled by a *process kill* mid-door-call keeps
  the bare "Cancelled" (the D-002-d annotation needs the surviving worker;
  status/file/D-BF4 all correct — a faithful repro test of the annotation
  path passes, so this was window-3 test-design interference, not an app
  bug).
- **Owner access (this turn):** both servers now listen on **0.0.0.0** via
  the git-ignored repo `.env` (`BLOCKFLOW_ALLOWED_ORIGINS=
  http://192.168.0.202:47300` — the box's LAN IP), so the owner's phone
  (WireGuard → LAN) opens the app at `http://192.168.0.202:47300` and the
  origin guard accepts that origin for changes. The gateway key was injected
  into the settings store through the owner-authorized script (never
  printed, never committed; the store reports last4 `635f`), and the app was
  restarted to run the fixed code.
- **Gates:** ruff clean; pytest **3446 passed** / 28 skipped; fastmcp MCP
  553 passed; tsc clean; ESLint 0 errors (19 pre-existing warnings,
  unchanged); Vitest 2480/2480.
- **Pending:** the owner's visual verdict on the battery images (D-006-a):
  three apples + the water-glass edit under
  `~/.local/share/blockflow-studio/output/byok/{c20eccb1,762dea0b,ec434a8e,
  f4e6f28e}_1.png`, or the Artifacts page (filter Source: any, label "WP1
  battery"). On ADOPT: task-006 → done, **WP1 complete**, queue becomes WP2
  (parked on the owner's GO for the H3 video door).

**Queue:** `todo/` still holds **task-006** (live PoC — current; awaiting
the owner's visual verdict). Parked on their triggers: 007–010 (WP2),
011–016 (owner triggers).

---
---

Updated 2026-12-01, later still (**task-005 closed: the MCP and the budget speak the local provider — $0 is a known cost everywhere; task-006, the live PoC, is now current**):

- **No product fix was needed (D-005-a).** The audit the task asked for
  found no falsy-0 bug: `mcp_budget.check` tests `cost is None` (never
  truthiness), `usd_value` maps a zero dict to `0.0`, and
  `learned_prices._actual` returns `None` for any unit that is not Kie
  credits or PiAPI dollars, so `learn()` short-circuits before it touches
  the table. Tasks 001-004 had already made the machinery local-safe; this
  task pins that with tests rather than changing code.
- **Pinned tests (19 new):** the estimate route returns the exact zero dict
  for local (app and MCP-source paths); a $0 local charge teaches no
  learned price and raises no phantom price-change (even a hypothetical
  positive one); with only the gateway key saved, `GET /api/providers/
  balances` answers all three rows without a single call; the MCP tools —
  `list_models` (key state reflected, `provider=local` filter),
  `get_balances` (the honest "no account" row), `estimate_cost` (usd 0.0,
  never a refusal), `generate` wait (`file_path` + zero cost); and a new
  `tests/test_mcp_budget_local.py` on the real backend with only the
  gateway key: default budget → 200, completed t2i and i2i jobs, file on
  disk, `job.cost` {0, local}; under a limit → counts $0; zero limit →
  402 `budget_exceeded` with no job row (D-005-d: never
  `budget_unknown_cost`); the i2i reference stays local (never uploaded).
- **The LLM-facing contract (D-005-c):** the four MCP tool docstrings that
  said "Kie or PiAPI" now name the local provider and that it is free.
  No code path changed; the catalog, routes and budget behave as before.
- **Gates:** ruff clean; pytest 3444 passed; MCP (fastmcp) 553 passed; tsc
  clean; ESLint 0 errors (19 pre-existing warnings, unchanged); Vitest
  2480/2480 (one first-run flake, two clean runs since — no frontend files
  touched); production build green.

**Queue:** `todo/` now holds **task-006** (live PoC verification on the box
— current task; its trigger fired with this close: the end-to-end proof,
in vivo, the WP1 demo the owner can see). Parked on their triggers: 007–010
(WP2), 011–016 (owner triggers).

---
---

Updated 2026-12-01, even later (**task-004 closed: the owner can now paste the box's gateway key in Settings and the local models light up; task-005 is now current**):

- **Settings → API keys** gains the third row (D-004-a: the Welcome
  dialog is untouched — it now maps over `CLOUD_KEY_SPECS`, the same two
  cloud rows; a new onboarding test pins that no Local field appears).
  The local row reuses the stock `ProviderKeyRow` with an added
  optional `description`: it points at the box's gateway.key file in the
  backends/_configs folder (value never printed, in the UI or in the
  tracker), keeps the "key stays on the computer" privacy sentence, and
  renders no sign-up link (no referral for a box key). The Check button
  is the task-001 `POST /api/providers/local/validate-key` through the
  existing client function: valid (doors counted), rejected, and
  gateway-down ("Not checked", not "Invalid") are pinned.
- **Wiring:** `CREDENTIAL_NAMES` + the `useCredentials` record gain
  `local_gateway_key`; `KeyProvider` gains 'local' (a new
  `CloudProvider` type narrows the dialog and the specs list);
  `PROVIDER_KEY_SPECS` = cloud specs + the local spec.
- **Picker (no code needed):** `modelAvailability`/`ModelSelect` are
  catalog-driven, so the task-003 fixture rows already behave — pinned
  both ways (unconfigured: greyed with "Requires a Local API key";
  configured clone: the three local models selectable in t2i and i2i,
  cloud models still greyed). The zero-cost estimate (task-003) flows
  through `useCostEstimate` — pinned with a $0 case, so the chip shows
  $0 for local generations.
- **Gates:** tsc clean; ESLint 0 errors (19 pre-existing warnings,
  unchanged); Vitest 2480/2480 (10 new); production build in a stopped-
  app window; backend untouched (task-003's gates stand).

**Queue:** `todo/` now holds **task-005** (MCP and the budget for local —
current task; its trigger fired with this close). Parked on their
triggers: 006 (WP1 close), 007–010 (WP2), 011–016 (owner triggers).

---
Updated 2026-12-01, even later (**task-003 closed: the three local image models are in the ledger, probed not guessed; task-004 is now current**):

- **Fact-gathering first** (criterion 1): three GPU windows (13:22 / 13:40 /
  13:53, window protocol) ran a contract battery per door (`probe.py` in
  `bf003-ledger-probe/`): every listed size returned exactly; off-grid sizes
  rounded to the door's bucket (h3/qwen-turbo → ×32, klein → ×16); prompt
  length probed to 16,384 chars with no rejection (encoder times recorded
  per door: 163 s / 4.3 s / 22.1 s); 11-reference edits: h3 and qwen-turbo
  accepted, klein 500-crashed the engine, 10 refs verified on all; png/jpeg/
  webp refs decoded, no content sniffing; n=2 works (the app stays 1-image-
  per-job); no content filter observed (nsfw True). The edit multipart fix
  (boundary in `Content-Type`) was proven on a local echo server before the
  second window spent the card. Raw facts kept in the job dir.
- **Ledger** (`backend/byok/catalog.py`, criterion 2): `_local_image(alias,
  *, sizes, default_size, max_prompt, max_refs)` builder + three ModelEntry
  rows (D-BF5 ids) with t2i + i2i each — sizes: h3 1024²/768×1024/1024×768
  (default 1024²), qwen-turbo and klein 512²/1024²/768×1024/1024×768 (default
  512², the boot fallback); prompt caps 4096 (h3) / 8192 (the other two),
  below the observed floor; 1–10 image refs, png/jpeg/jpg/webp; the edit's
  images are a separate multipart field, so no MENTIONS entry (PLAIN
  fallback + UNVERIFIED). Eight new UNVERIFIED entries record every gap
  with the probe evidence; `local_n_gt_1` goes to UNSUPPORTED_FEATURES. The
  Kie `minimax-h3-image` entry is untouched — its (previously empty)
  description now disambiguates it from the local door, the only change to
  any pre-existing model.
- **Adapter param alignment**: `LocalAdapter._size` reads the ledger's
  `resolution` param (the service's key) and writes the door's `size` field;
  request tests updated to match.
- **Pricing (D-BF3 made concrete)**: `pricing._local_estimate` — every valid
  local request estimates at exactly 0 ("Free — the model runs on this
  machine, so there is no provider charge."); `explain_cost`/the estimate
  route return it, so the cost chip reads $0 and the MCP budget can never
  block local work.
- **Tests:** new ledger rows + offering/prompt/size/refs pins (test_byok_
  ledger), local resolution/prompt/reference-limit validation pins (test_
  byok_validation), the provider-domain pins extended to `local` (KIE/
  PIAPI_OFFERED exclude the local ids; the UNVERIFIED provider domain gains
  local), the request-coverage test builds every supported local mode from
  the ledger (test_byok_requests), zero-cost estimate pins (test_byok_
  pricing), the adapter's t2i/i2i size tests moved to the `resolution`
  param. Frontend: the `modelsForMode` pin gained the three ids; all 2470
  Vitest pass against the regenerated fixtures.
- **Gates:** ruff clean; pytest 3431 passed / 28 skipped; fastmcp-gated MCP
  544 passed; tsc clean; lint 0 errors (19 pre-existing warnings); Vitest
  2470 passed; production build (in a stopped-app window); status-contract
  fixture regenerated byte-identical; catalog fixture diff additive (three
  model rows per file + the one description); public tree clean.

**Queue:** `todo/` now holds **task-004** (the frontend: the local key in
Settings + picker availability — current task; its trigger fired with this
close). Parked on their triggers: 005–006 (WP1), 007–010 (WP2), 011–016
(owner triggers).

---
Updated 2026-12-01, later still (**task-002 closed: the local job lifecycle — references stay on disk, outputs copied not downloaded, restart and cancel semantics pinned; task-003 is now current**):

- **References stay local** (criterion 1, D-002-b): `media.prepare_reference` —
  for `provider == "local"` a non-file reference (http(s) or asset) is a
  `validation` refusal ("Local references are files on this machine; this one
  is a remote URL / a provider asset") and a local file passes through as its
  resolved path — no uploader, no tmpfiles fallback. The adapter's own
  inlining check stays as defence in depth.
- **Outputs are copied, not downloaded** (criterion 2): `service._download`
  now fetches (http) or copies (local); a non-http output URL is validated by
  `_local_output_source` (`/outputs/` values through the sandboxed
  `output_folder.locate`; absolute paths resolved and confined to the system
  temp folder or an output folder — relative paths and anything else refused,
  no traversal) and then copied through the same part-file + `_reserve` +
  size-cap path as http downloads. A door's b64-decoded temp file lands in
  `byok/` with the stable name and the copy consumes the temp source
  (D-001-a cleanup now owned by the service, D-002-c); a vanished temp file
  takes the existing "could not save output" failure path. Files in an output
  folder are never removed (true even when that folder sits under the temp
  folder).
- **Restart** (criterion 3): no service change was needed —
  `resume_pending` → `_run_resumed` → `_follow` already fails on the
  non-retryable lost-generation raise. Pinned by a test with a fresh real
  `LocalAdapter` (empty registry = fresh process): the stored job is FAILED
  with "The local generation was lost when BlockFlow restarted; run it
  again.", zero transport calls (no resubmit, no network).
- **Cancel (D-BF4, the image version)** (criterion 4, D-002-d): the three
  cancel annotations are provider-aware for local — "…was not sent to the
  local stack, so nothing ran" before the door call; "Local inference had
  already finished; BlockFlow did not keep the result." after submit returned
  and after finish (for a synchronous door the same truth). A discarded
  result now also discards the door's temp file (`_run_new`'s post-submit
  discard and `_complete`'s, via `_discarded_sources`/
  `_poll_result_sources`). Cloud wordings are byte-identical to before.
- **Gates:** ruff clean; pytest 3396 passed / 28 skipped (one test-hygiene fix
  along the way: a direct `_complete` call clears its own phase); the
  fastmcp-gated MCP suite 544 passed; public-tree green; the status-contract
  fixture regenerated byte-identical (no status string changed, criterion 5)
  and the catalog fixture regenerated unchanged (no ledger change — that is
  task-003); no frontend impact (no fixture change). The loopback-URL edge
  was not observed (the D-BF7 probe returned b64 only) and is recorded in the
  task file — an `http` url would flow through the existing download path.

**Queue:** `todo/` now holds **task-003** (the ledger: three local image
models — current task; its trigger fired with this close: the job lifecycle
that consumes them is in place). Parked on their triggers: 004–006 (WP1),
007–010 (WP2), 011–016 (owner triggers).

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

- **todo/** (oldest = current): task-006 live PoC verification (awaiting the
  owner's visual verdict; the battery is done and its findings recorded)
- **parked/**: task-007 H3 video door → task-008 local video execution →
  task-009 ledger video → task-010 video live close (WP2); task-011 prompt
  writer, task-012 TTS, task-013 STT, task-014 Ref2VA/omni, task-015 few-step
  turbo, task-016 fork hardening (WP3, owner triggers).
