# Task-002 (done) — local job lifecycle: references, outputs, resume, cancel

**Created:** 2026-12-01. WP1 step 2.

## Trigger

Fired 2026-12-01: task-001 is done (the `local` adapter + registry landed; gates green).

## goal

Make the byok job engine treat a `local` job correctly at the edges the
cloud providers never hit: references that stay on disk, outputs that are
already files, a restart that loses in-flight work, and a cancel that cannot
stop a synchronous door call (D-BF4). No new user-facing surface.

## acceptance criteria

1. **References stay local.** In `backend/byok/media.py`
   `prepare_reference`/`prepare_references`: when `provider == "local"` a
   non-http reference resolves to its local path (the existing
   `resolve_local`) and passes through **unchanged** — no `uploader`, no
   `fallback_uploader`/tmpfiles, no local-only refusal. `asset://`/`http(s)`
   references keep their current behaviour (a local door cannot fetch
   `asset://` — decide in-task: reject non-file references for local with a
   readable validation issue, or let the door's 4xx surface it; lean
   reject). Tests in `tests/test_byok_media.py` (or the media test file):
   local passthrough with a real temp file; `asset://` rejected for local;
   tmpfiles never called (fake fallback asserts zero calls).
2. **Outputs are copied, not downloaded.** In `backend/byok/service.py`
   `_download(url, kind, stem)` (or a sibling): if `out.url` is not
   http(s), treat it as a local path — validate it is an existing file (and
   inside the allowed temp/output roots — no path traversal), stream-copy
   with the existing part-file + `_reserve` pattern, honour the existing
   size cap, and let `_complete` record the `local_url` exactly as it does
   for downloads. A local file that vanished before copy → the existing
   "could not save output" failure path (keep the entry, count the failure).
   Tests: b64-decoded temp file lands in the output folder with a stable
   name; missing temp file → job completes with the failure message (or
   fails, per the existing semantics — match the download-failure branch).
3. **Restart semantics.** `resume_pending`/`_run_resumed` already
   re-attach to the stored `remote_job_id`. For a local job whose in-process
   registry is empty (fresh process), `adapter.poll` raises the
   lost-generation `ProviderError` from task-001 → `_run_resumed` fails the
   job with the readable message. Add a test that simulates a restart
   (fresh adapter instance, stored job with a local remote id) and asserts
   the job ends FAILED with that message — and that no resubmit happens
   (the existing never-resubmit invariant).
4. **Cancel semantics (D-BF4, image version).** While a local `submit` is
   blocked in the door call, a cancel is only seen when the call returns
   (or the process ends). Assert the existing behaviour is the right one:
   job ends CANCELLED, the finished result is discarded (`_complete`'s
   cancel checks already do this — confirm with a test where the cancel
   lands between submit-return and the COMPLETED update), and the
   annotation message fits local reality — the current
   `_cancel_after_submit`/`_cancel_after_finish` texts say "may bill /
   check your dashboard" which is wrong for local; make those two
   messages provider-aware (local: "Local inference had already finished;
   BlockFlow did not keep the result." / "…was not sent to the local
   stack, so nothing ran."). Tests for both wordings.
5. **Gates:** ruff, full pytest, `test_public_tree`, the status-contract
   fixture untouched (no status string changed — verify).

## blockers

- If the probe (task-001/D-BF7) shows a door returning a URL that is only
  reachable on the door's ephemeral port (the daemon-assigned 91xx),
  `_download` must be able to reach it before the door unloads — it is
  loopback, so it works while the door is up; the TTL (600 s) covers a
  1–2 min image. Record any observed edge in `## decisions`.

## plan (2026-12-01, picked up)

1. Media: local branch in `prepare_reference` (reject non-file refs;
   pass local files through as resolved paths; no uploader/fallback).
2. Service: `_download` gains a local branch (validate + stream-copy from
   an allowed root); `_complete` tracks local sources (drop temp-owned
   files after copy and on discard); the `_run_new` post-submit discard
   drops them too.
3. Restart: test that `resume_pending` + a fresh real `LocalAdapter`
   (empty registry) fails the stored local job with the lost message, no
   resubmit — the existing `_run_resumed` → `_follow` → `_fail` path is
   expected to need no change.
4. Cancel: make the three cancel annotations provider-aware for local
   (wordings below); tests for both wordings plus file discard.
5. Gates: ruff, full pytest, public tree, status-contract fixture
   byte-identical (no status string changes).

Note: the ledger still has no local models (task-003), so `submit_generation`
rejects `provider: "local"` as `model_not_offered`. The lifecycle tests
therefore drive the worker directly (`service._run_new` with a hand-built
`_Plan`, `resume_pending` on a stored row) — exactly the surface this task
owns.

## decisions

- D-002-a: the lost-generation raise is `ErrorKind.UNSUPPORTED`,
  non-retryable (settled in task-001: `unavailable` is not an ErrorKind;
  `LocalAdapter.poll` raises "The local generation was lost when BlockFlow
  restarted; run it again."). `_run_resumed` → `_follow` fails the job on
  the first poll with that message; nothing to change in the service.
- D-002-b (non-file reference policy for local, the task's "lean reject"): a
  non-file reference for `provider == "local"` is rejected in
  `media.prepare_reference` with a `validation` ProviderError — an
  `http(s)` one as "a remote URL", an `asset://` one as "a provider asset"
  (the door inlines files from this machine; it has no fetch route and no
  asset library). Cloud providers keep the pass-through. The adapter's own
  i2i check stays as defence in depth.
- D-002-c (temp cleanup owner, per D-001-a): the service owns it. After a
  successful copy, and whenever a result's outputs are discarded (cancel
  between submit-return and the completed update; cancel inside `_complete`),
  the service removes the local source files that live in the system temp
  folder (the adapter's job-scoped dirs). Files inside an output folder are
  never removed (user files). The now-empty job-scoped *directory* is left
  to OS temp cleanup (the service cannot know which dirs are whole).
  A source that vanished before copy leaves nothing to remove; a copy that
  fails for another reason orphans its temp file to OS cleanup (the entry
  and the failure count follow the existing download-failure semantics).
- D-002-d (cancel wordings, resolving the task's positional ambiguity in
  favour of factual accuracy): both `_cancel_after_submit` and
  `_cancel_after_finish` say "Cancelled. Local inference had already
  finished; BlockFlow did not keep the result." (for a synchronous door,
  submit-returning is the finishing — the task's second wording would be
  false there), and `_cancel_before_submit` says "Cancelled. The request
  was not sent to the local stack, so nothing ran." (the only path where
  nothing ran). Cloud wordings are untouched. The `remote_job_id` is still
  recorded on the job via `annotate` in all three.
- Blocker (door-served loopback URL, 91xx): not observed — the D-BF7 probe
  returned b64 only, no URL on this build. The existing http path of
  `_download` (1800 s submit timeout ≫ 600 s TTL) covers it if a later
  build serves URLs; nothing extra needed now.
- D-002-e: `Output.url` for a local result is the (temp) path itself; the
  job record stores it as-is (a local path on the user's own machine, no
  secret). The frontend prefers `local_url` for display/download, so the
  transient path is only visible if the copy failed, which matches the
  existing download-failure surface.

## close (2026-12-01)

All five criteria done, TDD throughout (failing tests first at each step).

- **Criterion 1** — `media.prepare_reference` gained the local branch:
  non-file references (http/asset) are a `validation` refusal (D-002-b),
  local files pass through as their resolved path with zero uploader/fallback
  calls. 6 new tests in `tests/test_byok_media.py` (passthrough, `/outputs/`
  resolution, both non-file rejections, missing file, `prepare_references`
  order/no-mutation).
- **Criterion 2** — `service._download` now fetches (http) or copies (local)
  using the same part-file + `_reserve` + size-cap path (`_copy_into`).
  `_local_output_source` validates the source: `/outputs/` values through the
  sandboxed `output_folder.locate`, absolute paths resolved and confined to
  the system temp folder or an output folder (relative paths and everything
  else refused — no traversal). `_complete` drops the door's temp files: the
  copy consumes a temp-owned source once it is safely in place, and a
  discard removes every output's temp file (`_poll_result_sources`/
  `_discarded_sources`, D-002-c); output-folder files are never removed
  (including when that folder sits under the temp folder — `_temp_owned`).
  Tests: a real `LocalAdapter` b64 submit (fake transport) lands in the
  byok folder with the stable name and the temp file is consumed; copy from
  an output folder / `/outputs/` URL keeps the source; relative, outside,
  missing and traversing paths are refused and write nothing; the size cap
  holds for copies; a vanished temp file completes with the existing
  failure message (entry kept, failure counted).
- **Criterion 3** — no service change was needed: `resume_pending` →
  `_run_resumed` → `_follow` already fails on the non-retryable lost-generation
  `ProviderError`. Pinned by a test that stores a local job, resumes it with
  a fresh real `LocalAdapter` (empty registry, fresh-process stand-in) and
  asserts FAILED with the lost message and zero transport calls (no
  resubmit, no network).
- **Criterion 4** — the three cancel annotations are provider-aware for local
  (D-002-d): "…was not sent to the local stack, so nothing ran." (before the
  door call) and "Local inference had already finished; BlockFlow did not
  keep the result." (after submit returned / after finish). Tests cover both
  wordings, including the task's scenario (cancel between submit-return and
  the COMPLETED update: CANCELLED, result discarded, temp file cleaned, cost
  (0, "local") recorded) and the no-ran case (zero door calls). Cloud
  wordings are byte-identical to before.
- **Criterion 5** — ruff clean; full pytest 3396 passed / 28 skipped; the
  fastmcp-gated MCP suite 544 passed (separate run); `test_public_tree` green;
  the status-contract fixture regenerated byte-identical (no status string
  changed) and the catalog fixture regenerated unchanged (no ledger change).
  One test-hygiene fix along the way: a direct `_complete` call (not through
  `_dispatch`) must clear its own phase (`_clear_phase`), or it leaks into
  `service._phases` and trips a later test's exact-set assertion.

Note for task-003: the lifecycle tests drive `service._run_new` with a
hand-built `_Plan` because the ledger still has no local models (submit
validation rejects them as `unknown_model`); the one test-side stub is
`ledger.get_model` for the alias (it only reads the expected output kind).
Once the local models land, `submit_generation` becomes the natural driver.

