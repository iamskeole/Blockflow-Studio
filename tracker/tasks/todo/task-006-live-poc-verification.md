# Task-006 (current — its trigger fired: task-005 closed) — live PoC verification on the box

**Created:** 2026-12-01. WP1 step 6 — the end-to-end proof, in vivo.

## Trigger

task-005 done (all of WP1's code landed and gates are green).

## goal

Prove the image PoC on the real stack: real doors, real gateway, real
app — and hand the owner a verdict-ready picture. This task changes no
production code except defect fixes found here (each fixed with its own
failing test first, per AGENTS.md, and noted in `## decisions`).

## acceptance criteria

1. **Preconditions** — met. `doctor.py` clean; the app runs from this
   checkout (started `uv run app.py`, v0.1.0-beta.2 @ c57b794); the owner
   pre-authorized a one-time script injection of the box's gateway key into
   the settings store (dev box; the key is never printed or committed — the
   store reports `configured: true, last4 635f`). `POST /api/providers/local/
   validate-key` through the app: **valid** ("Gateway key is valid; 30 doors
   configured"), latency **<1 s** (sub-second; a single `GET /v1/models` to
   the gateway). Also this turn: a git-ignored repo `.env` with
   `BLOCKFLOW_ALLOWED_ORIGINS=http://192.168.0.202:47300` puts both servers
   on 0.0.0.0 so the owner's phone (WireGuard → LAN `192.168.0.202`) can open
   the app at `http://192.168.0.202:47300` (frontend 307→generate, backend
   200 via the LAN IP; origin guard accepts that origin for changes).
2. **The battery** — run as window jobs (D-006-b); three windows, all with
   the session model revived to a verified 200 before DONE:
   - **Window 1 (15:11–15:28)** proved qwen-turbo end-to-end, then its script
     timed out on a polling bug (read the job status at the wrong JSON level);
     the job itself had completed. Job `bd6ad90d…f94a`: COMPLETED in **26 s**.
   - **Window 2 (15:35–15:39)** — full battery, fixed script. All generations
     through the real app + real gateway, prompt "a red apple on a wooden
     table, soft studio light", 1024x1024:
     - t2i qwen-turbo: job `c20eccb1…2d3`, **29 s** (4 s cold boot), 1.96 MB
     - t2i klein: job `762dea0b…c9`, **26 s** (1 s cold boot), 2.0 MB
     - t2i h3: job `ec434a8e…045c`, **19 s** (0–3 s boot — warm page cache), 2.0 MB
     - i2i h3 (edit "add a clear glass of water to the right of the apple",
       reference = its own t2i output, a separate multipart field): job
       `f4e6f28e…fcd0`, **65 s** (door warm)
     - Cancel/restart attempts at 10 s / 5 s grace: **the doors are faster
       than the grace windows** at 1024x1024 (both jobs COMPLETED untouched;
       the script correctly refused to interrupt a healthy app) — see window 3.
     - Output files land in `<user data>/output/byok/<job_id>_1.png`, each job
       `cost {"amount": 0.0, "unit": "local", "usd_equivalent": null}`.
   - **Window 3 (15:52–15:54)** — interrupt tests retimed to 7 s after submit
     (mid-generation on every door):
     - **Cancel mid-generation** (h3, job `b3669477…64f`): cancel fired while
       the door was ~4 s into its ~20 s sampling. Job ends **CANCELLED in 8 s**,
       no output file. **D-BF4 proven in the gateway journal**: after the
       client's disconnect the door kept sampling to completion (15:53:08→
       15:53:16 + VAE decode) — only an explicit model **unload** stopped the
       in-flight generation. (Caveat: the restart test's kill landed inside
       this job's in-flight call — see D-006-f — so its D-002-d annotation was
       never written; the status and file behaviour are correct.)
     - **Restart mid-generation** (h3, job `8c89f177…5e9`, owner-approved): the
       door had just taken the request (499 at 15:53:14 when the app died) and
       the journal shows it **started sampling anyway at 15:53:17** — D-BF4
       again, unambiguously. The app was Ctrl+C'd, down 1 s, back in **4 s**;
       `doctor.py --expect-running` all green (providers "Key saved for:
       Local", balances ok). The job ends **FAILED** — but with the
       cloud-flavored message, not a local one → **defect W2** (D-006-d).
3. **Measurements** —
   - validate-key: <1 s (30 doors enumerated).
   - Cold boot from a drained card (gateway journal): qwen-turbo 4 s (1 s when
     the files are in page cache), klein 1 s, h3 3 s warm-cache / ~10 s fully
     cold (12.2 GB DiT + 4.9 GB encoder + 1.1 GB VAE load).
   - Seconds per 1024x1024 image, warm door: qwen-turbo ~22–25 s, klein ~25 s,
     h3 ~18–20 s; h3 i2i ~58–65 s (edit reference).
   - nvidia-smi peaks (2 s sampler): vLLM 23.7 GB (the card, alone); qwen-
     turbo 14.7 GB; klein 13.7 GB; h3 18.5 GB t2i / 19.0 GB i2i. Every door
     fits the 24 GB card with headroom; no door can coexist with vLLM — the
     router's eviction is the whole game (it evicted the session model for
     every window's first request and it came back each time).
   - Cancel: fired 7 s in, CANCELLED 1 s after the door call was interrupted
     (the worker saw the flag when the call returned); restart: app down 1 s,
     back 4 s, job FAILED on startup recovery.
   - FORECAST.md's image table below carries the same numbers vs the forecast.
4. **Owner visual validation** — **pending** (D-006-a). Images for the pass:
   `~/.local/share/blockflow-studio/output/byok/{c20eccb1,762dea0b,ec434a8e,
   f4e6f28e}_1.png` (three apples + the water-glass edit), viewable on the
   Artifacts page (label "WP1 battery") or at `http://192.168.0.202:47300`.
5. **Close** — on the owner's verdict.

## blockers

- ~~The restart-window test (2e) needs the owner's OK…~~ — granted in chat
  ("2. yes pls include"); the RESTART_OK marker was set and window 3 ran it.
- No live blockers remain. The only open item is the owner's visual verdict
  (criterion 4); until then this task stays current in `todo/`.

## decisions

- D-006-a: owner verdict on the PoC (ADOPT / adjust — and what).
- (record as made) any defect found + its fix location.
- D-006-b: the live battery runs as window job
  `/home/p/ml/backends/_jobs/bf006-battery/job.sh` (window protocol): the
  real app (this checkout, :47301) drives the real gateway — validate-key
  (measured), t2i on each door (1024x1024, fixed prompt "a red apple on a
  wooden table, soft studio light"), h3 i2i editing the h3 t2i output, cancel
  mid-generation on h3, and — only if the owner approves a RESTART_OK marker
  — an app bounce mid-generation. The session's vLLM is evicted for the
  duration and revived (verified 200) before the DONE marker.
- D-006-c: **Character Swap cannot run on a local image door — contract
  mismatch, recorded, not hacked.** The block (generation-blocks.ts) is
  `mode: omni_reference_to_video` with `exactReferences: {video: 1, image: 1}`
  on the videoLoader/uploadImageToTmpfiles loaders and a whitelist of five
  cloud video models. The local doors offer only t2i + i2i (image output),
  take image references only (the edit image is a separate field, D-003-f),
  and the qwen-turbo i2i door — the task's first candidate — is an image
  editor, not an omni video model. A local character swap would need a local
  video door with swap semantics (WP2: the H3 video door) plus a new block
  config or mode — owner scope, not a WP1 defect.
- D-006-d: **Defect W2 — restart-recovery messages were cloud-flavored for
  local jobs.** Live: job `8c89f177…` (killed mid-submit, no task id yet)
  recovered with `"…check your provider dashboard…not billed twice"` — false
  for a free local stack with no dashboard. Fix in `backend/job_store.py`:
  `recover_after_restart` now picks local-aware wordings for
  `provider == "local"` — `INTERRUPTED_LOCAL_MESSAGE` ("restarted before this
  job reached the local stack, so nothing ran. Run it again.") and
  `INTERRUPTED_LOCAL_DURING_SUBMIT_MESSAGE` ("restarted while this job was
  running on the local stack… The local stack is free, so nothing was
  charged; run it again."); the cloud messages are untouched. Failing test
  first: `tests/test_job_store.py::test_restart_recovery_for_local_says_
nothing_was_charged`.
- D-006-e: **Defect W3 — a legitimate repo `.env` broke a session-isolation
  test.** `backend/config.py::_load_env_file` injects `.env` values for names
  absent from the environment, at import; `tests/test_session_env.py` asserts
  the session carries no `BLOCKFLOW_ALLOWED_ORIGINS` (it assumed no `.env`).
  The `.env` LAN-origin setup (criterion 1) tripped it. Fix in `tests/
conftest.py`: the five session vars are set to the empty string instead of
  popped — present-but-empty blocks the `.env` injection and every reader
  treats `""` as unset (`frontend_host`'s `value.strip()`, `_port()`'s
  ValueError→default, the data-dir truthy checks, `BLOCKFLOW_ADVANCED`'s
  membership test). No production code changed.
- D-006-f: **Edge recorded, not fixed — a CANCELLED job whose worker died
  (process kill) mid-door-call keeps the store's bare `"Cancelled"`**
  message (job `b3669477…` in window 3: the restart test's kill landed in
  its in-flight call, 4 s before the door finished). The D-002-d annotation
  can only be written by the surviving worker; status, no-output and D-BF4
  behaviour are all correct, and the annotation path itself is proven by a
  faithful repro test
  (`tests/test_byok_service.py::test_local_cancel_mid_transport_call_keeps_
the_d002d_wording_and_remote_id` — passes; window-3's shape was test-design
  interference, not an app defect). A process-kill mid-call is rare (app
  crash while generating); the bare wording stays an acceptable fallback.
