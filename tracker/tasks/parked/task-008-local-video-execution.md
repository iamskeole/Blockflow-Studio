# Task-008 (parked — trigger: task-007 done) — local video execution: cancellable sd-cli child

**Created:** 2026-12-01. WP2 step 2.

## goal

The `local` provider generates video by running `sd-cli -M vid_gen …` as a
**cancellable child process** (`backend/cancellable.run_child`, the pattern
`custom_blocks/video_fx` already uses for ffmpeg/RIFE) instead of an HTTP
call — because video jobs run 5–50 min and need a real kill on cancel,
whereas D-BF4's "let the door finish" is only acceptable at image scale.

## acceptance criteria

1. **Execution path:** a video-mode `local` job (t2v/i2v) bypasses the
   OpenAI route: the adapter (or a small execution helper it calls) runs
   `sd-cli` with the door's model set (`--diffusion-model <fl2va gguf>
   --llm <p-h3 te> --vae <video vae> --audio-vae <audio vae>`, the fl2va
   recipe sampler flags, `-W/-H/--fps/--video-frames`, the first-frame
   input for i2v, `--seed`), writing to a job-scoped work dir; `run_child`
   with `cancel=threading.Event` wired to the job's cancel request
   (the service polls `store.is_cancel_requested` — bridge the two: a
   watcher thread or the existing cancel-check granularity) and a
   **provider-specific timeout** (decision D-008-a: lean 3 h — the global
   `JOB_TIMEOUT_S` is 1 h and a 50-min full-steps 10 s clip plus boot
   leaves little margin; `JOB_TIMEOUT_S` itself stays untouched for
   other providers).
   On success: move the produced mp4 (+ wav if separate) into the job's
   outputs via task-002's local-file path (one video `Output`; the audio
   rides with the video file the way the door muxes it — record the
   door's actual output layout). On cancel/timeout: `run_child` terminates
   (kills after 2 s) the child; **partial outputs removed** (the module
   contract: "Callers remove their own partial outputs"); the job ends
   CANCELLED/TIMED_OUT with a message that names what was killed.
2. **Job phase:** while the child runs, the job reports phase
   `submitting` (the child IS the submit; there is no separate poll
   phase) or a richer mapping — decide in-task from
   `backend/statuses.py` `JobPhase` (no new public status string; a
   `preparing → submitting` mapping with the door's log tail as the
   message is the lean option). The door's log (per-step lines) is
   tee'd to a file (`log_path`) and its last line can feed the job
   `message` (throttled — do not rewrite the job every line).
3. **Where the sd-cli path comes from:** the sd-cpp binary + the model
   files are box facts. The adapter must not hard-code absolute paths in
   the repo (fresh clones run elsewhere): an env/config surface
   (`BLOCKFLOW_LOCAL_SDCPP` for the binary dir; model paths either env
   vars or read from a small config the owner sets once — decide in-task;
   lean env vars mirroring the video_fx RIFE pattern). When absent, the
   job fails with a readable "local video engine not configured on this
   box" message (kind `unsupported`).
4. **Tests:** the child-run logic against a fake `sd-cli` (a shell script
   writing a stub mp4, or the test's own subprocess) — success path
   (files land, job COMPLETED, cost 0), cancel path (child killed,
   partial removed, job CANCELLED), timeout path, missing-binary path;
   `run_child` itself stays as-is (its own tests exist via video_fx).
5. **Gates:** ruff, full pytest, `test_public_tree` (no new status
   strings — the status-contract fixture must be byte-identical), tsc
   (no frontend change yet — that is task-010).

## blockers

- The sd-cpp tree's `sd-cli` binary must be built in the named slot
   (task-007's door uses sd-server; verify `sd-cli` exists in the same
   build — if the build only produced sd-server, that is a box rebuild
   decision: surface it, do not rebuild silently).
- The fl2va door is BARE: a video job holds the whole card for its life;
   any other big boot during that window is deferred by the gateway
   (fine) — but the vLLM chat runtime is dead for that time (the owner's
   tooling depends on it; the job's message should say so).

## decisions

- D-008-a: local video timeout (lean 3 h) and how it is expressed
   (adapter-level deadline vs service override).
- D-008-b: config surface for the sd-cli binary + model paths (env vars
   vs a config file; lean env vars).
- D-008-c: audio on/off for the default (lean: on, per the door; an
   off-switch only if task-007's VRAM fit required it).
- (record as made) phase mapping; message throttling policy.
