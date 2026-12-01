# Task-004 (parked — trigger: task-003 done) — frontend: the local key and the picker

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

- D-004-a: Welcome dialog — include local or Settings-only (lean:
  Settings-only).
- (record as made) the exact help-text wording for the gateway key.
