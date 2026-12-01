# Task-010 (parked — trigger: task-009 done) — video in the app + MCP: live close

**Created:** 2026-12-01. WP2 step 4 — the end-to-end proof of the full
unbundle (images from WP1 + video), in vivo.

## goal

Text-to-video and image-to-video blocks generate real H3 video on the box
through the app and the MCP, with the user told the truth about what a
local generation costs: time, not credits.

## acceptance criteria

1. **App (UI, owner-driven):**
   - **Text to Video** on `kokon-h3-video`: a 5 s clip at the door's
     default resolution from a fixed prompt; the block's progress reflects
     the child's real state (phase + last door-log line, throttled); the
     Video Viewer shows the mp4 (and audio, if the door muxes it) in the
     app; the artifacts page shows the run with cost $0 and the measured
     duration.
   - **Image to Video**: an image from a WP1 t2i job as the first frame
     (via the loader chain the block requires — `starterPrereqs`), 5 s.
   - **Cancel mid-video** (owner-approved 10+ min window is NOT required —
     start a 10 s job and cancel after ~1 min): the child is killed
     (process gone), partial outputs removed, job CANCELLED with the
     right message; the GPU is free for the next job (nvidia-smi).
   - The block's info/warning surface tells the user the box is occupied
     for the job's life (the BARE-eviction fact, per task-008's blocker
     note) — as a non-blocking header warning, per the block-rules.
2. **MCP:** `list_models(mode="text_to_video")` shows the local model;
   `generate(provider=local, model=..., mode=..., wait=true)` completes a
   5 s clip (the MCP client's own patience: the tool waits on
   `wait_for_job` — verify the 1 h-ish default tolerates a 5-min job; if
   the MCP layer has a shorter cap, surface it — do not silently shorten
   jobs). `estimate_cost` → 0.0; budget never blocks.
3. **Measurements → the standing expectation:** seconds per second of
   video (5 s and 10 s runs, full-steps default), cold-boot-inclusive
   first-job time, VRAM peak, and the disk delta of the outputs. These
   numbers go into STATUS, into the block's `info` notes (the honest
   "expect N minutes on this box" line), and into the video table of
   `tracker/FORECAST.md` (reality vs the 2026-12-01 forecast).
4. **Owner visual validation** of the clips (motion, audio, first-frame
   fidelity for i2v). Verdict recorded verbatim in `## decisions`.
5. **Close:** task → `done/`; STATUS declares **WP2 complete — the unbundle
   is closed** (images + video local; Kie/PiAPI still available as opt-in).
   WP3 remains parked on owner triggers.

## blockers

- Video jobs hold the card for 5–50 min: schedule the battery when the
  owner's chat runtime (vLLM) can be offline (their call — the gateway
  evicts it; it revives on the next chat message, ~30–60 s).
- If a 10 s full-steps clip OOMs the card at 1344×768, the measured
  working range shrinks (record it in task-009's ledger on the fly if
  discovered here — ledger changes in this task are allowed only as
  corrections of already-measured facts).

## decisions

- D-010-a: owner verdict on the video close.
- (record as made) the standing time expectations (for the UI copy and
  the fresh-box doc, task-016).
