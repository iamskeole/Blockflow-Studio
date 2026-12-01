# Task-004 (done) — frontend: the local key and the picker

**Created:** 2026-12-01. WP1 step 4.

## goal

The owner can paste the box's llama-swap gateway key into Settings → API
keys ("Local") and the three local models appear, available, in every
image-capable block's picker — with the standard three states (loading /
empty / error) and no new UI machinery of the block's own making.

## acceptance criteria

1. `frontend/src/lib/settings/client.ts`: `CREDENTIAL_NAMES +=
   'local_gateway_key'`; `KeyProvider = 'kie' | 'piapi' | 'local'`.
2. `frontend/src/components/settings/provider-keys.tsx`:
   `PROVIDER_KEY_SPECS += { provider: 'local', credential:
   'local_gateway_key', label: 'Local' }`. The sign-up link renders
   nothing (`lib/provider-referrals.ts` has no `local` entry — verify the
   row still lays out correctly without it). Help text for the local row:
   the box's llama-swap gateway key (one key for every local door) —
   phrased so a stranger can find it (it is the `gateway.key` in
   `/home/p/ml/backends/_configs/llama-swap.yaml` — **do not print the
   value**). The `validate-key` flow (`POST /api/providers/local/
   validate-key`, task-001's KeyStatus) drives the same
   valid/invalid/unreachable states as the other providers.
3. **Picker availability:** `components/byok/model-select.tsx` and the
   provider availability logic are catalog-driven — verify (Vitest) that a
   local model shows `available` when the key is configured and
   `unavailable`-with-reason when not, in `text_to_image`, `image_to_image`
   and Character Swap (the i2i block), and that the cost chip shows $0
   (task-005 wires the estimate; here the catalog row just must not break
   the chip with a missing price).
4. **Onboarding decision (record in `## decisions`):** the Welcome dialog
   collects Kie/PiAPI keys. Lean: leave it untouched (cloud onboarding
   stays the stock flow); local is a Settings-only concern on this box.
   Flip only if the owner says the Welcome should offer it.
5. **Tests (Vitest):** settings key row (save → status, validate flow with
   a mocked fetch: ok / rejected / gateway down), model-select with the
   regenerated fixture (three local models, availability both ways),
   existing kie/piapi suites stay green.
6. **Gates:** tsc, `npm --prefix frontend run lint` (0 errors), full Vitest,
   the production build **in a stopped-app window** (`npm --prefix frontend
   run build` deletes the running app's build — PLAN foot-gun 4).

## blockers

- None expected. If the Welcome-dialog change is chosen, it is a small
  addition, not a rework.

## decisions

- D-004-a: **Welcome dialog stays untouched** (the lean). It now maps over
  the new `CLOUD_KEY_SPECS` (kie, piapi — the same two rows, same order,
  same wording); the local key is a Settings-only concern on the box.
  Pinned by an onboarding test asserting no Local field and no "gateway
  key" wording in the dialog. The dialog's value/type records were
  narrowed to `CloudProvider` ('kie' | 'piapi') so the 3-member
  `KeyProvider` doesn't leak into it.
- D-004-b: help-text wording (the exact string in
  `PROVIDER_KEY_SPECS`): "The llama-swap gateway key — one key for every
  local door on the box. Copy it from the gateway.key file in the box's
  backends/_configs folder. The key stays on the computer running
  BlockFlow and isn't shown again after you save it." — it points a
  stranger at the file (the real location: /home/p/ml/backends/_configs/
  gateway.key, 0600; never printed here or in the UI), keeps the
  existing privacy sentence, and avoids "this machine/this computer"
  (a pre-existing test pins the settings page against that wording for
  the cloud section).
- The local row reuses the stock `ProviderKeyRow` machinery with one
  addition: an optional `description` that replaces the "you pay the
  provider directly" default (that sentence is wrong for a box key).
  Check button = the same `POST /api/providers/local/validate-key`
  (task-001) through the same `validateProviderKey` client function;
  sign-up link renders nothing (no referral entry) and the row layout
  is unchanged (pinned in the sign-up-link and row tests).
- The picker needed no code: `modelAvailability` / `ModelSelect` are
  fully catalog-driven and the regenerated fixtures already carried the
  local rows (task-003). Verified both ways: unconfigured fixture →
  local options greyed with "Requires a Local API key"; a
  with-local-configured clone of the fixture → the three local models
  selectable in text_to_image and image_to_image, cloud models still
  greyed. The zero-cost estimate (task-003's `pricing._local_estimate`)
  flows through `useCostEstimate` unchanged — pinned with a $0 case.

## closed

2026-12-01. All criteria met. 10 new Vitest tests (6 on the local row —
add-form wording, save/mask/revalidate/never-rendered, check
valid/rejected/gateway-down; 2 picker-availability tests t2i+i2i in both
directions; the Welcome-dialog cloud-only pin; the $0 cost-estimate
case). Gates: tsc clean; ESLint 0 errors (19 pre-existing warnings,
unchanged); Vitest 2480/2480; production build in a stopped-app window;
no backend change this task (task-003's backend gates stand).
