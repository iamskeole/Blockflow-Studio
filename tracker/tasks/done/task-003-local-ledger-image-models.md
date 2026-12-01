# Task-003 (done) — the ledger: three local image models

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

- D-003-a: n per request = 1 (the app is 1-image-per-job). The doors accept
  n>1 (t2i n=2 returned two images) — recorded in UNSUPPORTED_FEATURES as
  `local_n_gt_1`, not a door gap.
- D-003-b: `nsfw` = True on all three. Probes: no content filter observed
  (a mild suggestive prompt returned 200 on every door) and the H3 maker
  card says nsfw-capable; explicit content was not probed (UNVERIFIED).
- D-003-c: sizes are the door's own `"WxH"` names. Verified lists: h3
  1024x1024 / 768x1024 / 1024x768 (default 1024x1024); qwen-turbo and klein
  512x512 / 1024x1024 / 768x1024 / 1024x768 (default 512x512 — the boot
  fallback). The doors accept any WxH and round to their bucket (h3/
  qwen-turbo → multiple of 32, klein → 16: 1234x1234 became 1248x1248 and
  1232x1232; 320x240 became 320x256) — UNVERIFIED; the picker lists only
  verified sizes. An edit without a size does not follow the reference's
  dimensions (320x240 ref came back at the boot fallback) — contradicts
  the H3 yaml / klein/qwen boot comments; UNVERIFIED, and the ledger always
  sends an explicit size for edits.
- D-003-d: prompt caps sit below the observed acceptance floor: h3 4096
  (8B→32B-class text encoder is heavy: 16,384 chars ≈ 163 s for a 256²
  image), qwen-turbo 8192 (16k in 4.3 s), klein 8192 (16k in 22.1 s). No
  rejection was seen at 16,384 on any door; the encoder context cap above
  that floor is unobservable — UNVERIFIED.
- D-003-e: max reference images per edit = 10 on all three (makers' cards).
  Probe: h3 and qwen-turbo accepted 11 (h3 took ~166 s — VRAM-bound, not a
  contract); klein crashed the engine with a 500 `diffusion compute failed`
  at 11 and succeeded at 10 (~78 s). Caps recorded per door in UNVERIFIED.
  min 1 (a prompt-only "edit" is just t2i). Formats png/jpeg/jpg/webp:
  all decoded; the doors do not sniff content (a text file wearing a .png
  name was accepted) — format validation stays the app's (UNVERIFIED).
- D-003-f: the edit's images are a separate multipart field (`image[]`),
  not prompt-embedded: no MENTIONS entry; the modes keep the PLAIN
  Image{n} fallback mention (as every undocumented model does) and a
  `prompt mention syntax` UNVERIFIED records that the doors have no such
  syntax.
- D-003-g: the request's `size` field is the ledger's `resolution` choice:
  `LocalAdapter._size` now reads `params["resolution"]` (the param name the
  service/validation layer uses), so one param serves both the cloud
  providers' resolutions and the local doors' sizes; the body field stays
  the door's `size`.
- D-003-h: every valid local request estimates at exactly zero
  (`pricing._local_estimate`, `"Free — the model runs on this machine, so
  there is no provider charge."`): the doors are the user's own hardware,
  so "no estimate" was a lie. The MCP budget therefore never blocks local
  work; the coverage docs are unaffected (all local rows priced).
- Probes ran as GPU windows (2026-12-01, 13:22 / 13:40 / 13:53) from
  `/home/p/ml/backends/_jobs/bf003-ledger-probe/` (`probe.py`, `job.sh`,
  `job3.sh`, `echo-door.py`); raw facts in `facts-t2i.jsonl`,
  `facts-edit-window2.jsonl`, `facts.jsonl`, bodies/PNGs in `r/`. The
  multipart fix (a `Content-Type` with the boundary) was verified against
  a local echo server before spending the second window.

## closed

2026-12-01. All criteria met: fact-gathering (three windows, all doors
restored to qwen3.8-27b after each); three ModelEntry rows with t2i+i2i
local offerings (Kie/PiAPI offerings byte-identical, verified in the
fixture diff — the only pre-existing-model change is the empty
`minimax-h3-image` description, now disambiguating it from the local
door); `LocalAdapter._size` on the ledger's `resolution` param; zero-cost
local estimates. Gates: ruff clean; pytest 3431 passed / 28 skipped;
fastmcp MCP 544 passed; tsc clean; lint 0 errors (19 warnings, pre-
existing); Vitest 2470 passed (the modelsForMode pin gained the three
ids); production build green; status-contract fixture regenerated
byte-identical; catalog fixtures additive; public tree clean.
