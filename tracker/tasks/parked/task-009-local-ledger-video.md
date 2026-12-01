# Task-009 (parked — trigger: task-008 done) — the ledger: H3 video model

**Created:** 2026-12-01. WP2 step 3.

## goal

One `ModelEntry` — `kokon-h3-video`, `output="video"` — with a `local`
offering for `text_to_video` and `image_to_video` (FL2VA), carrying the
honest duration/resolution/frame constraints task-007 measured, so the
video blocks and MCP see it.

## acceptance criteria

1. **Facts from the task-007 record (not guesses):** the frame-count rule
   (D-007-a; the door's actual constraint, expected `17k+5` at 24 fps →
   5 s ≈ 124 frames, 10 s ≈ 243 frames), the supported resolutions
   (768p class: 1344×768 landscape and portrait, 960×960 or whatever the
   recipe/door accepts — probe with a size the door rejects to find the
   edge), the duration range (4–15 s per the model card, clipped to what
   the door accepts on this box), fps fixed at 24 (not a user setting),
   audio: on (task-008 D-008-c).
2. **Ledger (`backend/byok/catalog.py`):**
   `ModelEntry("kokon-h3-video", "MiniMax H3 Video (local)", "video",
   True, (_absent("kie"), _absent("piapi"), _local_video()))`:
   - t2v `ModeSpec`: prompt required (max length from the door's limit),
     `DurationSpec(min_s=4, max_s=15, default=5)` **plus** a validation
     rule mapping requested seconds → the door's frame count (the rule
     lives in `backend/byok/validation.py` with a test: 5 → 124, 10 → 243,
     7 → 124? — use the measured mapping, not a formula the door
     disagrees with; reject durations the door cannot express),
     `resolutions` ChoiceSpec (the door's size names), no media.
   - i2v `ModeSpec`: prompt required, `MediaLimit(kind="image",
     min_count=1, max_count=1)` (first-frame only on this door),
     `FrameSpec(first_frame_required=True, last_frame_allowed=False)`,
     same duration/resolutions; the reference is the first frame —
     `mentions` per the probe (the door takes the frame as a separate
     input; `documented=False`).
   - `UNVERIFIED` entries for anything the door's docs/behaviour left
     open (per the AGENTS.md model-add rule).
3. **Frontend fixture** regenerated; the video blocks' model pickers show
   the local model (availability follows the key, as with images).
4. **Tests:** `test_byok_ledger.py` (the new row), `test_byok_validation.py`
   (the duration→frames rule incl. a rejected value),
   `test_byok_requests.py` (the t2v/i2v argv or request for local video —
   whatever shape task-008 settled; assert the first-frame wiring for i2v).
5. **Gates:** ruff, full pytest, tsc, Vitest, `test_public_tree`, the
   status-contract fixture byte-identical.

## blockers

- If task-007 measured a duration the model card claims but the door
  rejects on this box (e.g. > 10 s OOMing at 1344×768), the ledger
  documents the **box's** working range and the gap goes to UNVERIFIED —
  the ledger is where model facts live, and this is a box fact.

## decisions

- D-009-a: duration→frame mapping table (measured).
- D-009-b: resolutions offered (name list as the door accepts them).
- (record as made) any UNVERIFIED gaps and their exact questions.
