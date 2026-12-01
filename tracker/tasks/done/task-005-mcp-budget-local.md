# Task-005 (done — closed 2026-12-01) — MCP and budget for the local provider

**Created:** 2026-12-01. WP1 step 5.

## goal

The MCP surface (`blockflow_mcp/`) works with `local`: `list_models` shows
the three local models when the key is configured, `estimate_cost` returns
$0 (D-BF3), `get_balances` carries the honest "no account" row, and
`generate` (image modes) completes a real job — with the budget machinery
neither blocking nor confusing.

## acceptance criteria

1. **Estimate = $0, not null.** In `backend/byok/service.py`
   `estimate_generation`/`_estimate_usd`: a `local` job's estimate is
   `0.0` (the price ledger is upstream-managed and will never carry local
   rows — this is a provider-level special case, recorded as D-BF3).
   `job.cost` for a finished local job is `Cost(0, "local")` from
   task-001's `PollResult` — stored as the provider's "charge" so the
   artifacts page shows $0. `learned_prices` must ignore local (it is
   already guarded to never fail the job — verify with a test that a $0
   local cost does not poison a ledger price row).
   Tests: `estimate_generation` for a local t2i → `{estimate: 0.0, ...}`
   (or the exact shape the route returns); the price-check guard.
2. **MCP routes/tools:**
   - `list_models(mode="text_to_image" | "image_to_image")`: local models
     present with `available` mirroring the key state (the catalog-driven
     path — verify, add coverage in `tests/test_mcp_*.py`).
   - `get_balances`: the local row reports unavailable-with-message (the
     existing balances route shape; no crash when no other provider is
     configured).
   - `generate` (t2i/i2i, `wait: true`): a mocked-transport end-to-end in
     the MCP test suite (job COMPLETED, `outputs[0].file_path` set,
     `job.cost` 0); and the budget gates: an MCP-sourced generate must NOT
     hit `budget_unknown_cost` (the estimate is known-0) — assert a 200
     path with the default budget config.
   - `estimate_cost` via MCP: `{ok: true, estimate: 0.0}`.
3. **`uv run --with fastmcp python -m pytest tests/test_mcp_*.py -q`**
   green (including the FastMCP registration test), plus ruff, full pytest,
   the status-contract fixture (unchanged).

## blockers

- If the budget code treats `estimate == 0.0` as "no estimate" (falsy
  bug), that is the point to fix in `backend/mcp_budget.py` — record it.

## decisions

- D-005-a: no falsy-0 bug — `mcp_budget.check` tests `cost is None` (not
  truthiness), `usd_value` returns `0.0` for a zero dict, and
  `learned_prices._actual` returns `None` for any unit that is not Kie
  credits / PiAPI dollars, so `learn()` short-circuits before the table. The
  machinery was already local-safe after tasks 001-004; this task pins that
  with tests instead of changing code.
- D-005-b: `Cost.unit` for a finished local job is `"local"` (the open item
  from the task file): the artifacts page shows `$0.00 (local)`, honest and
  distinct from any cloud unit.
- D-005-c: the MCP tool docstrings (the LLM-facing contract) now name the
  local provider: `list_models` (`kie, piapi, local`), `get_balances` ("no
  account"), `generate`/`generate_batch` ("the local provider runs on the
  user's own machine and is free").
- D-005-d: pinned documented behaviour — a zero limit still blocks a free
  local job with `budget_exceeded` (never `budget_unknown_cost`), matching
  the rule that a zero limit blocks even free generations.

## outcome (2026-12-01, committed)

- New tests: `tests/test_byok_pricing.py` (estimate route exact zero, incl.
  the MCP-source path), `tests/test_learned_prices.py` (local charges teach
  nothing and are never price-checked), `tests/test_byok_balances.py` (only
  local configured: all three rows, no crash, no calls),
  `tests/test_mcp_tools.py` (list_models key-state + provider filter, the
  balances no-account row, estimate_cost $0, generate wait with `file_path`
  and zero cost), `tests/test_mcp_budget_local.py` (new: real backend, only
  the gateway key saved — default budget 200 + completed job + written file;
  under a limit counts $0; zero limit → 402 `budget_exceeded` with no job
  row; i2i reference stays local).
- Docstring updates in `blockflow_mcp/` only. No production code path changed.
- Gates: ruff clean; pytest 3444 passed; MCP (fastmcp) 553 passed; tsc clean;
  ESLint 0 errors (19 pre-existing warnings); Vitest 2480 passed; build green.
