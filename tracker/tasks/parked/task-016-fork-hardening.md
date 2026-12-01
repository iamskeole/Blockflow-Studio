# Task-016 (parked — owner trigger) — fork hardening: update target, posture, fresh-box doc

**Created:** 2026-12-01. WP3.

## Trigger

When the owner says the fork should be settled as a product of its own
(analogous to kokon-ee's independence phase): the update machinery and
the local-only posture get documented and pointed at the fork.

## goal

Three pieces, all small, all owner-visible:

1. **Update target:** `DEFAULT_REPO` in `backend/app_update/settings.py`
   is upstream (`Hearmeman24/Blockflow-Studio`). In the fork: point the
   default (or the documented env `BLOCKFLOW_UPDATE_REPO`) at the fork's
   `owner/name`, or disable checks by default with an explicit
   re-enable. Decide with the owner: **track upstream** (pull upstream
   improvements; the fork's local-provider diff must survive rebases —
   audit that first) vs **self-released** (fork-only tags, the
   `uv run app.py` update flow against the fork) vs **checks off**
   (purely manual updates). The choice is recorded in `## decisions`;
   the code change is one constant/env + the doctor's wording if it
   names the repo.
2. **The local-only posture doc** (a section in the fork's AGENTS.md
   preamble or a tracked doc if the owner later decides the fork ships
   docs — default: keep it in the tracker + AGENTS preamble per the
   upstream no-extra-docs rule): the settings that make the app fully
   local (`asset_storage_mode` = local-only default, no Kie/PiAPI/
   OpenRouter keys, update checks per 1, `BLOCKFLOW_ALLOWED_ORIGINS`
   unset) and what each of them prevents (the security-recon audit as
   the source).
3. **Fresh-box story for the local stack** (owner's call on form; the
   kokon-ee `docs/fresh-box.md` is the model): gateway + doors + this
   app, from a clone, on a machine like this one. Written last — it
   describes the final state.

## acceptance criteria

- The chosen update behaviour is the default on a fresh clone of the
  fork (or documented as one env line); doctor reports it.
- The posture + fresh-box text exist in the chosen location and are
  correct against the as-built box (verified, not from memory).
- Gates green; the tracked diff stays within the fork's allowed surface
  (AGENTS.md preamble + the constant in `settings.py` + `.gitignore`).

## decisions

- D-016-a: update target (upstream / fork / off).
- D-016-b: doc location (tracker-only vs AGENTS preamble vs a tracked
  doc — the last one changes the upstream test surface, so it needs the
  owner's explicit call).
