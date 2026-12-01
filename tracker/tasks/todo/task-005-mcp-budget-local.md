# Task-005 (parked — trigger: task-004 done) — MCP and budget for the local provider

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

- (record as made) whether `Cost.unit` for local is `"local"` or `"credits"`
  — the unit string is user-visible in artifacts; lean `"local"`.
