# Task-003 (parked — trigger: task-002 done) — the ledger: three local image models

**Created:** 2026-12-01. WP1 step 3.

## goal

Three `ModelEntry` rows (D-BF5: id = gateway alias) with a `local`
offering each — `kokon-h3-image`, `kokon-qwen-image-2.1-turbo`,
`kokon-flux-image-3-klein` — each offering `text_to_image` and
`image_to_image` with honest limits, so the generation blocks, model
picker and MCP can see them. Kie/PiAPI offerings stay as-is.

## acceptance criteria

1. **Fact-gathering before writing (record in `## decisions`):** for each
   door, the exact contract of its `/v1/images/generations` and
   `/v1/images/edits` — size/width/height support (fixed size list?
   arbitrary? the edit-follows-reference rule), max prompt length, max
   reference images per edit (the makers' cards: H3-Image up to 10, Qwen
   PE-I2I 1–10, FLUX.3 Klein 10 — confirm against the doors' own
   error behaviour with one over-cap probe each), accepted formats
   (png/jpeg/webp…), n>1 support (lean: cap at 1 — the doors are 1-image
   calls).
2. **Ledger edits (`backend/byok/catalog.py`):**
   - `ModelEntry("kokon-h3-image", "MiniMax H3 Image (local)", "image",
     True, (_absent("kie"), _absent("piapi"), _local_image("kokon-h3-image", …)))`
     — the nsfw flag: the H3 card is nsfw-capable; match what the door
     actually accepts (record the probe result).
   - A `_local_image(alias, *, sizes, max_refs, max_prompt, …)` builder
     (the file's `_kie_*`/`_piapi_*` helper pattern): `ProviderOffering(
     "local", offered=True, modes=(t2i ModeSpec, i2i ModeSpec))`:
     - t2i: `PromptSpec("required", max_length=…)`, a `resolutions`
       `ChoiceSpec` from the door's size list (values as the door names
       them, e.g. "1024x1024"; default = the door's fallback size), no
       media limits.
     - i2i: `PromptSpec("required", …)` (the edit takes a prompt),
       `MediaLimit(kind="image", min_count=1, max_count=<door cap>,
       formats=…)` with roles: h3/klein/qwen edits are reference-style —
       use `FrameSpec`? No: `reference` role (these are not
       first/last-frame models); `mentions` per the probe (these doors
       take the image(s) as a separate field, not prompt-embedded — so
       `MentionSpec(documented=False)` fallback or none; record the
       finding).
   - `MENTIONS` entries only where the probe shows a prompt-mention
     syntax (lean: none — `documented=False`); gaps go to `UNVERIFIED`
     with the exact question.
   - Keep the existing upstream `minimax-h3-image` (Kie) entry untouched —
     different provider, different model family even though the name
     rhymes (note the distinction in the new entries' `description`).
3. **Frontend fixture:** `uv run python tests/test_byok_catalog_fixture.py`
   — the new provider/model rows appear; verify the fixture diff is only
   additive for `local`.
4. **Tests:** `tests/test_byok_ledger.py` (expected model list + the three
   local rows), `tests/test_byok_validation.py` (the new limits: over-cap
   references rejected, bad size rejected, prompt length),
   `tests/test_byok_requests.py` (exact request bodies per mode via
   `LocalAdapter.build_request` — the b64/multipart encoding of refs, the
   alias in the URL and body).
5. **Gates:** ruff, full pytest, tsc, frontend Vitest (model-select reads
   the fixture), lint, `test_public_tree`.

## blockers

- Doors must be bootable for the contract probes (gateway on-demand boots
  them; one at a time — BARE sets). If a door's boot is broken at that
  point, that door's entry waits on the box fix (blocker to surface).

## decisions

- D-003-a: n per request (lean 1 — the app is 1-image-per-job).
- D-003-b: `nsfw` flags per door (from the probe/makers' cards).
- (record as made) the size list, prompt caps, reference caps per door.
