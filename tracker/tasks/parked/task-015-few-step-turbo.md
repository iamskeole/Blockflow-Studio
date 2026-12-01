# Task-015 (parked — owner trigger) — few-step turbo video

**Created:** 2026-12-01. WP3.

## Trigger

The owner wants faster video (the full-steps 10 s clip is ~25–50 min;
the turbo class is ~6–12 min) after the base video (WP2) is proven.

## goal

The 4-step-class path for H3 on this box: the **pi-H3 4-step adapter**
(Lakonik/pi-H3 — a full-weight replacement + LoRA at 1.0, euler, video
shift 12 / audio shift 3) documented in the sd-cpp docs for the pruned
FL2VA, as a second door (or a flag on the existing one).

## acceptance criteria

1. Weight/adapter download + provenance (the pi-H3 artifacts; disk check
   first — this is the most download-heavy option on the box; if disk
   won't take it, A/B the community Turbo LoRAs only if one is
   sd-cpp-native, else report the wall).
2. Boot-script/door variant (separate door id `kokon-h3-video-turbo`
   is the clean form — one identity per door; the matrix set stays
   BARE).
3. Ledger: a turbo model entry (or a setting/variant on the H3 video
   entry — decide from what the door actually is; the variant_key/
   variants mechanism exists for exactly this kind of tier) with the
   shorter duration/step reality; fixtures + tests.
4. **A/B measurement** (the deciding evidence): same prompt/seed,
   5 s full vs 4-step turbo — time, and the owner's quality verdict.
   Record in STATUS; the turbo appears in the picker only if the owner
   keeps it.
