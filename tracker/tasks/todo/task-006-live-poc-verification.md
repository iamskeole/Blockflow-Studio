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

1. **Preconditions:** `python3 scripts/doctor.py` clean; the H3/Qwen/klein
   doors bootable (gateway journal shows boots; one tiny probe each through
   the gateway if cold). The app runs from this checkout
   (`uv run app.py`); the owner pastes the gateway key in Settings → API
   keys → Local (owner action — never via chat); validate-key shows
   valid.
2. **The battery (all from the app UI, logged with job ids):**
   - t2i on each of the three doors (one image each; a fixed prompt, e.g.
     "a red apple on a wooden table, soft studio light"; record
     prompt→image for the owner's visual pass).
   - i2i on `kokon-h3-image`: edit one of the t2i outputs (add an object /
     change the background) with the output as reference.
   - Character Swap on a local door (the qwen i2i door first; the swap
     block's reference flow against a local edit door) — if the swap block
    's ledger reference contract (exact counts/loader kinds) does not fit a
     local edit door, record the mismatch as a blocker-level finding, not
     a hack.
   - **Cancel mid-generation** on the longest door (h3): verify the job
     ends CANCELLED, the door keeps running to completion (D-BF4), the
     result is discarded (no file in output), and the job's message reads
     the local wording (task-002).
   - **Restart mid-generation** (owner-approved window): start a job,
     Ctrl+C the app within seconds, restart; verify the job ends FAILED
     with the lost-generation message (task-002) and the app is otherwise
     healthy (`doctor.py --expect-running`).
3. **Measurements (record in the task file, STATUS, and the image table of
   `tracker/FORECAST.md` — reality vs the 2026-12-01 forecast):** door cold-boot
   times (gateway journal timestamps), seconds per image per door,
   nvidia-smi peak per door, the validate-key latency, the cancel/
   restart timings.
4. **Owner visual validation:** the owner looks at the battery images and
   says the PoC is good (or names what is not). Their verdict is recorded
   verbatim in `## decisions`.
5. **Close:** move this task to `done/`; STATUS entry declares **WP1
   complete** and states the queue is now WP2 (parked on the owner's GO).

## blockers

- The restart-window test (2e) needs the owner's OK to bounce the app
  mid-job (their machine, their call — ask first, per the boundaries).
- A broken door boot at battery time is a box problem: surface it (the
  ml-repo side may need a window), do not paper over it in the app.

## decisions

- D-006-a: owner verdict on the PoC (ADOPT / adjust — and what).
- (record as made) any defect found + its fix location.
