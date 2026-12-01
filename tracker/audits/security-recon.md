# Audit — security recon of the Blockflow-Studio fork (2026-12-01)

Question: telemetry? phoning home? leakage of local project data or
machine data once the app runs?

**Verdict: clean.** No telemetry SDKs anywhere (Python is ~26 well-known
packages; the frontend is stock Next/React/shadcn). Next.js build telemetry is
explicitly disabled (`NEXT_TELEMETRY_DISABLED=1` in `app.py` and
`backend/app_update/frontend_build.py`) and enforced by test. Every `fetch()`
in `frontend/src` targets the app's own backend (relative `/api`, `/outputs`,
local version/health endpoints; `next.config.ts` rewrites `/api/*` and
`/outputs/*` to `127.0.0.1:<backend port>`). No browser-side third-party
calls.

## Complete egress inventory

| # | What | When | Data sent | Risk / control |
|---|---|---|---|---|
| 1 | `api.kie.ai`, `api.piapi.ai` (+ provider upload hosts) | only when the user enters those keys and generates | the user's prompts + reference media | by design (the product); keys entered in-app only, 0600, API returns at most "configured" + last 4 chars |
| 2 | `api.github.com/repos/<repo>/releases` (`backend/app_update/releases.py`) | auto, max 1/6 h, ETag-cached, unauthenticated, UA `BlockFlow-update-check` | nothing identifiable | trivial; off-able via `update_checks=false` pref or `BLOCKFLOW_UPDATE_REPO=` (empty) |
| 3 | Self-update (`backend/app_update/engine.py`) | only on explicit click | none (git fetch/merge) | `--ff-only` merge of a tag verified against `ls-remote`; never `reset --hard`/`clean`; untracked files (`private_blocks/`, `.env`) untouched |
| 4 | OpenRouter (`backend/prompt_writer/`) | only if the user saves an OpenRouter key in Settings → Prompt Writer and runs that block | that block's prompt text | opt-in, disclosed in-app; Ollama (`localhost:11434`) and LM Studio (`localhost:12345`) prompt writers are local-only |
| 5 | `tmpfiles.org` (`backend/asset_uploads.py`, `backend/tmpfiles.py`, the `upload_image_to_tmpfiles` block) | **only** if the user explicitly sets Settings → Files & history to tmpfiles **and** routes media through that block | the files the user sends it | the one real exfil path; storage mode defaults to `local_only` and **fails closed** (unreadable pref → local-only); the block is optional and never required by other blocks |
| 6 | `scripts/sync_price_ledger.py` | manual script (release-time maintenance), never at startup | none (downloads `prices.json`, `model-map.json` from the upstream prices repo) | trivial |
| 7 | `scripts/install_rife.sh` | manual (macOS), pinned GitHub release of rife-ncnn-vulkan | none | trivial; Video FX then runs ffmpeg/RIFE as local child processes |
| 8 | npm/uv registries, Google Fonts | first-run install; production web-interface build (fonts) | none | standard OSS supply chain; everything lockfile-pinned in the repo |
| 9 | Discord invite in the nav bar | user click | a browser visit | not automatic |

Local-data handling: settings DB (keys) is file mode 0600; job records strip
secret-named fields; errors redact keys; the MCP server (`mcp_server.py`,
stdio) is a thin client of the local backend (no extra egress). `OriginGuard`
ASGI middleware + strict CORS (no `*`) stop cross-site pages driving the
local API.

## Operational caveats (not exfil, but known)

- Default bind is `127.0.0.1` for both servers. `BLOCKFLOW_ALLOWED_ORIGINS`
  (or the `allowed_origins` pref) makes both listen on every IPv4 address —
  then anyone on the LAN can open the app and see generated files (state
  changes are origin-gated). Keep loopback unless LAN access is wanted.
- **Fork-specific:** `DEFAULT_REPO` in `backend/app_update/settings.py` is
  `Hearmeman24/Blockflow-Studio` (upstream). In this fork, update checks and
  the merge target point at **upstream**, not the fork → set
  `BLOCKFLOW_UPDATE_REPO` to the fork or disable checks (task-016).
- `private_blocks/` blocks are user TSX/Python compiled and mounted at
  `/api/blocks/<slug>/` — by design; adding a block = running code.
- The PiAPI adapter sends a spoofed Chrome User-Agent (Cloudflare); harmless.
- `checkout_id` (sha256 of the checkout path) is exposed on `/api/app/version`
  to distinguish two running copies; not tied to any user identity.

## Local-only posture (what the plan keeps)

`asset_storage_mode` left at the `local_only` default (never set to
tmpfiles); OpenRouter key never configured; Kie/PiAPI keys absent; update
checks pointed at the fork (task-016). With that posture, generation traffic
goes only to loopback — the unbundle's goal.
