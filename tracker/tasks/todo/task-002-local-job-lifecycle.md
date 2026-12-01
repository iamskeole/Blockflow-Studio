# Task-002 (todo — current) — local job lifecycle: references, outputs, resume, cancel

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

## decisions

- D-002-a: which `ErrorKind` the lost-generation raise uses (settled in
  task-001 if not yet).
- (record as made) non-file reference policy for local; temp dir cleanup
  owner (task-001 D-001-a).
