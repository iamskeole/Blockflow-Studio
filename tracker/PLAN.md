# PLAN — BlockFlow local: unbundle inference onto the box

Status: **ACTIVE** — created 2026-12-01. This file lives in `tracker/`, which
is fork-owned working state: **committed to the fork** (the recovery path on
box failure; D-BF6), excluded from any upstream PR, and never read from or
linked to by tracked files except the AGENTS.md fork preamble. If upstream and this plan disagree, the fork mission
wins; the upstream engineering rules in AGENTS.md (TDD, the capability ledger,
the gates, the boundaries) stay in force for all work here.

## 0. Running rules (agreed)

1. **Local-first.** The only outbound network for generation is loopback to the
   box's gateway. No new external service, host or key type.
2. **The ledger stays the single source of truth.** Every model fact (limits,
   modes, formats, identifiers) lives in `backend/byok/catalog.py` + `spec.py`;
   adapters carry transport mechanics only. Fixture regeneration
   (`tests/test_byok_catalog_fixture.py`) after every ledger change.
3. **The gateway is the only model door.** BlockFlow points at
   `http://127.0.0.1:8081` (llama-swap v269, keyed; per-model paths at
   `/upstream/<alias>/...`), never at an engine port. Load/unload/co-residency
   is the gateway's matrix job — the app never touches the GPU.
4. **Stock engines.** No forks of stable-diffusion.cpp / llama.cpp / llama-swap.
   If an engine genuinely needs a change: upstream PR.
5. **Keys are user-entered only.** The gateway key is an allow-listed credential
   (`local_gateway_key`) the owner pastes into Settings; 0600 at rest, redacted
   in errors, never written into tracker, docs, commits or chat.
6. **Phased.** Phase 1 = image PoC (WP1) over the three image doors that already
   run; Phase 2 = close with MiniMax H3 video (WP2). WP3 items stay parked on
   their own triggers.

## 1. Target architecture

```
[BlockFlow app (this repo)]
  frontend  ──▶  /api/generation/*, /api/jobs*  (Next.js → FastAPI, all loopback)
  blockflow_mcp (stdio) ──▶ same local backend
        │
        ▼
  backend/byok service (job store + worker pool, unchanged architecture)
        │  LocalAdapter (backend/byok/providers/local.py)
        │    images: OpenAI /v1/images/generations | /v1/images/edits
        │    video : sd-cli child process (WP2; the cancellable.py pattern)
        ▼
  llama-swap gateway  127.0.0.1:8081  (Bearer = local_gateway_key)
    /upstream/kokon-h3-image/…          (BARE set h3, sd-cpp 0915ceba)
    /upstream/kokon-qwen-image-2.1-*/…  (turbo + full)
    /upstream/kokon-flux-image-3-klein/…
    /upstream/kokon-h3-video/…          (WP2, new BARE set)
        ▼
  stock stable-diffusion.cpp / llama.cpp / vllm engines (the box's /home/p/ml)
```

The app keeps Kie and PiAPI as first-class providers; `local` is a third one.
Nothing upstream is removed.

## 2. State: what already exists, what this plan closes

**Already live on the box (apollo, 2026-12-01) — used as-is, never rebuilt:**
- llama-swap v269 gateway on `127.0.0.1:8081` (keyed; `/health` open keyless;
  matrix router with per-set eviction; config in
  `/home/p/ml/backends/_configs/llama-swap.yaml`).
- Image doors: `kokon-h3-image` (H3-Image 6-step, t2i + reference editing;
  DiT Q4_K_M 12.7 GB + 2D VAE fp16 + P-H3-Image TE INT8 5.1 GB ≈ 18–21 GB,
  BARE set `h3`), `kokon-qwen-image-2.1-turbo` / `-full`,
  `kokon-flux-image-3-klein`. All OpenAI-shaped (`/sdcpp/v1/images/generations`,
  `/sdcpp/v1/images/edits`; edit follows the reference image's dimensions).
- PUP doors (prompt enhancement, chat/VLM) and the vLLM chat runtime —
  untouched by this plan except as eviction neighbours.
- The H3-Image PUP (`kokon-pup-h3-image`) and the P-H3-Image text encoder
  (Qwen3-VL-4B + connector, INT8, 5.1 GB, at
  `/home/p/ml/models/sd-cpp/MiniMax/p-h3-te/` / `minimax-h3-image/`).

**The gap this plan closes:**
1. `backend/byok` knows only `kie` and `piapi`. No local provider: every
   generation (blocks, characters, MCP, artifacts) spends cloud credits.
2. No video generation on the box: the stable-diffusion.cpp tree
   (`/home/p/ml/backends/...`, commit `0915ceba`, 2026-12-01) already contains
   the full H3 video pipeline (DiT `minimax_h3.hpp`, video VAE, audio VAE,
   `minimax-h3-fl2va` / `-ref2va` server recipes) but no door, weights or
   BlockFlow entry exist.
3. Fork hygiene: update checks still point at upstream; the local-first
   posture is undocumented (task-016).

**Security:** full recon in `audits/security-recon.md`. Verdict: no hidden
telemetry; every egress path is opt-in (update check, tmpfiles storage mode,
OpenRouter prompt writer, user-chosen cloud providers). Nothing to fix for the
PoC; task-016 records the local-only posture.

**Box constraints the tasks must respect** (one GPU, one big model at a time;
the gateway's matrix is the eviction authority):
- RTX 3090 24 GB; **~15 GB system RAM — no CPU-offload headroom**: a model set
  that does not fit on the card does not run here.
- **55 GB free on /home (94 % used)**: one more ~16–20 GB weight set fits; do
  not accumulate quant variants.
- This sd-cpp build has **no SageAttention and the H3 family hard-fails with
  it** (the h3-image boot script's comment) — FA-on is the working regime.

## 3. Host facts the tasks depend on

```
/home/p/ml/
  backends/
    llama-swap/                  gateway (pinned, code clean)
    _configs/llama-swap.yaml     matrix config (tracked in the ml repo)
    _scripts/serve-<alias>.sh    one boot script per door: preflight, VRAM-drain
                                 gate, exec of the engine on ${PORT}
    stable-diffusion.cpp/        named slot, commit 0915ceba (2026-12-01)
  models/
    sd-cpp/MiniMax/minimax-h3-image/   DiT Q4_K_M/Q4_K_S, 2D VAE fp16
    sd-cpp/MiniMax/p-h3-te/            P-H3-Image TE INT8 ConvRot (5.1 GB)
    gguf/MiniMax/…                     H3 image PE GGUFs
  frontends/kokon-ee/            (the other box service; shares the gateway,
                                 never shares this repo's code)
```

- Gateway addressing proven by kokon-ee: `http://127.0.0.1:8081/upstream/<alias>/v1/...`
  (and the bare `/v1/...` + `model` field, which the gateway "swaps" — the
  local adapter uses the `/upstream/` form; D-BF7 records the probe).
- Door readiness: `checkEndpoint /sdcpp/v1/capabilities`; the daemon assigns
  ports from 9100; TTL/unloadTimeout per door (h3-image: 600 s / 120 s).
- Every model dir carries `provenance.md` (source, quant, license, date,
  sha256) per the ml-repo convention — new H3 video weights follow it.

## 4. Work packages (execution order = task numbers in tracker/tasks/)

**WP1 — image PoC (task-001…006).** The `local` provider, image modes only,
over the three live image doors. Zero new box work.
- task-001: `LocalAdapter` part 1 — OpenAI image client through the gateway
  (`build_request`, `submit` (synchronous call → `initial` result), `poll`
  (cached), `validate_key`, `get_balance`, `upload_file` = refused); registry
  (ADAPTERS / PROVIDERS / PROVIDER_NAMES / CREDENTIALS / ALLOWED_CREDENTIALS);
  live probe of the exact route + response shape first (D-BF7).
- task-002: job-lifecycle integration — references stay local (no upload, no
  tmpfiles); outputs land as local files in the output folder (no http
  download); restart/resume semantics for a synthetic remote id; cancel
  semantics per D-BF4.
- task-003: ledger — three `ModelEntry` (ids = the gateway aliases) with
  local offerings (t2i + i2i mode specs); fixtures + the ledger test trio.
- task-004: frontend — `local` key spec (Settings → API keys), picker
  availability, onboarding decision; Vitest + tsc + lint.
- task-005: MCP + budget — estimate $0 (D-BF3), balances row, list_models,
  generate through MCP; the fastmcp test suite.
- task-006: live PoC verification on the box — real jobs on all three doors,
  cancel + restart edge cases, timings, owner visual validation.

**WP2 — video close (task-007…010).** MiniMax H3 video on the box, then in the app.
- task-007: the box's H3 video door — weights (unsloth pruned FL2VA GGUF,
  D-BF8), boot script (h3-image pattern), matrix set (BARE), boot window,
  sd-cli 5-s smoke + timing table.
- task-008: `local` video execution — `sd-cli -M vid_gen …` as a cancellable
  child (`cancellable.run_child`), real kill on cancel, timeout decision,
  mp4 → job outputs.
- task-009: ledger — H3 video model entry (t2v + i2v mode specs; duration /
  resolution / frame-count constraints as ledger rules); fixtures + tests.
- task-010: frontend + MCP for video + live close (5-s t2v + 5-s i2v through
  the app; per-second-of-video timing recorded; owner visual validation).

**WP3 — later, parked on triggers (task-011…016):** prompt writer via the
gateway (011), TTS door (012), STT door (013), Ref2VA / omni-reference video
(014), few-step turbo video (015), fork hardening + local-only posture doc
(016).

## 5. Foot-guns

1. One GPU, one big model at a time; a BARE door booting evicts the resident
   set (the gateway defers while busy; vLLM self-heals on the next request).
   Long jobs: follow the box's autonomy protocol (OPS notes) if they need a
   guaranteed window — a gateway request normally just works.
2. Kill by PID, never `pkill -f` (self-matches); `setsid` for host processes
   that must outlive the shell; dash parses host scripts incrementally (no
   bash arrays).
3. The gateway key is read at runtime, never written down (tracker, docs,
   commits, chat).
4. `npm --prefix frontend run build` deletes the build a running app serves —
   not while the app runs from this checkout; iterate with `uv run app.py
   --dev`, build in stopped windows.
5. Upstream test suite runs in every gate: `tests/test_public_tree.py` (no
   docs/ folders, no tracker vocabulary in tracked files, the private-notes
   folder name allowed only in AGENTS.md and `.gitignore`), the status-
   contract fixture, the catalog fixture. Now that `tracker/` is tracked
   (D-BF6), its files are scanned too — keep them free of that vocabulary
   and of paths into the private-notes folder.
6. A ledger change that adds a provider to `spec.PROVIDERS` makes every
   `ModelEntry` owe an offering for it (`_absent(...)` for the ones it does
   not have) — do that in the same change, or the catalog tests fail.
7. `JOB_TIMEOUT_S = 3600 s` in `service.py` is the poll deadline for every
   provider; video jobs near that limit need a provider-specific override
   (decided in task-008).
8. The H3 family does not take SageAttention in this build (see §2); the boot
   script must keep the FA regime the h3-image script settled.

## 6. Decisions

- **D-BF1** (owner, 2026-12-01) — **image PoC first, video close second.**
  Phase 1 proves the whole unbundle plumbing over the already-running image
  doors; Phase 2 adds the H3 video door + modes. Video long-jobs (real
  cancel, 15 GB RAM pressure) stay out of the PoC.
- **D-BF2** — the local provider talks **only to the gateway**
  (`127.0.0.1:8081`), never at an engine port. (Kokon-ee separation rule:
  the service only ever points at entrypoints, keys and prompts.)
- **D-BF3** — local models cost **$0** (self-hosted; the only real cost is
  electricity). `estimate` = 0.0, `job.cost` = 0.0 (unit "local"): the MCP
  budget never blocks local generation, the cost chip shows $0. (Rejected
  alternative: estimate null → `budget_unknown_cost` would force a user
  opt-in for every local job.)
- **D-BF4** — images run as one **synchronous** call inside `submit` (door
  answers `b64_json` or a URL; `submit` returns the `initial` result; `poll`
  serves the cached result). A cancel during a synchronous image call cannot
  stop the door — the door finishes and BlockFlow discards the result (≤ ~2
  min wasted at most). Real kill-on-cancel arrives with video (WP2, child
  process), where the waste would be 10–30 min.
- **D-BF5** — a local model's ledger **id = the gateway alias**
  (`kokon-h3-image`, `kokon-qwen-image-2.1-turbo`,
  `kokon-flux-image-3-klein`, later `kokon-h3-video`): one identity per door,
  the alias routes the gateway, the id drives the ledger.
- **D-BF6** — `tracker/` is fork-owned working state and is **committed to
  the fork** (owner, 2026-12-01: this is our fork, our rules — the tracker is
  the recovery path on box failure and the plan must outlive the machine).
  It stays out of any future upstream PR (a PR branch would be built from
  upstream + contributed files only, the kokon-ee pattern). The upstream test
  suite stays green with it tracked: no `docs/` folder, none of the tracker-
  ID vocabulary in its files, no pointer into the private-notes folder
  (foot-gun 5) — `tests/test_public_tree.py` scans every tracked file.
  **Forecasts** live in `FORECAST.md` (the a-priori numbers from 2026-12-01
  vs measured reality; tasks 006/007/010 fill it).
- **D-BF7** (pending, task-001) — exact gateway route form and OpenAI
  response shape for sd-cpp doors (`/upstream/<alias>/v1/...` vs `/v1/...` +
  model field; `b64_json` vs `url` output). Settled by the task-001 live
  probe before the client is written.
- **D-BF8** (pending, task-007) — H3 video quant start: **unsloth pruned
  FL2VA Q3_K (~8.8 GB)** + the on-box P-H3 INT8 TE (5.1 GB) + video VAE
  (~5.2 GB) + audio VAE (~0.6 GB) ≈ **19.7 GB** — fits the 24 GB card with
  no CPU offload (Q4_K 11.4 GB DiT ≈ 22.3 GB total is the later A/B
  candidate, tight next to activations). Ref2VA weights: not downloaded for
  the close (task-014 trigger).

## 7. How this plan is used (the tracker convention)

- `tracker/STATUS.md` = dated log, newest first, one entry per task close
  (headline + what changed + box state + queue), plus the decision checklist
  and the current queue. Updated **at the end of every task**.
- A task's life: `tasks/parked/` (waiting on its trigger — never a current
  candidate) → `tasks/todo/` when the trigger fires → `tasks/doing/` when
  picked up → `tasks/done/` when complete. Task shape: `# goal` /
  `## acceptance criteria` / `## blockers` / `## decisions`. **The oldest
  file in todo/ is always the current task** — that is how fresh sessions
  stay focused.
- A fresh session: pi auto-injects `AGENTS.md` (its fork preamble points
  here) → read `STATUS.md` → the oldest todo task → move it to `doing/` →
  work it → move it to `done/` → update `STATUS.md`.
- Blockers are surfaced to the owner before guessing; new decisions are
  recorded in the task file's `## decisions` (and promoted to §6 when they
  bind the whole plan).
- `tracker/` is committed to the fork (D-BF6) and updated with the work it
describes; its contents are fork working state and are never read from or
linked to by other tracked files (the AGENTS.md preamble excepted).
