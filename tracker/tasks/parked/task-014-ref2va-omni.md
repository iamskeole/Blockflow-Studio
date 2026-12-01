# Task-014 (parked — owner trigger) — Ref2VA / omni-reference video

**Created:** 2026-12-01. WP3.

## Trigger

The owner wants reference-driven video (several character/scene
references in, one clip out) — the `omni_reference_to_video` mode — on
the box.

## goal

A second H3 video door (Ref2VA) or a mode extension of the existing
door, wired into the `omni_reference_to_video` ledger mode.

## acceptance criteria

1. Facts first: the `minimax-h3-ref2va` recipe (already in the sd-cpp
   tree), the Ref2VA pruned GGUF quant (separate download from the FL2VA
   one — disk check: 55 GB free minus the FL2VA set; if < 20 GB free,
   this task waits), reference-count and resolution limits from the
   makers' card, the box's measured VRAM fit (ref2va may be a bigger
   DiT — the audit's Q2_K→Q8_0 range covers both families).
2. Ledger: the `omni_reference_to_video` ModeSpec on the local offering
   (reference media limits, roles, mentions per the probe); fixtures +
   tests.
3. Execution: the same cancellable-child path as task-008 (the door's
   fl2va/ref2va recipe selection is the difference) — verify one live
   reference clip (owner visual validation).
4. Gates green; STATUS updated.
