# Task-011 (parked — owner trigger) — Prompt Writer via the gateway

**Created:** 2026-12-01. WP3.

## Trigger

The owner wants local prompt enhancement in the app (or asks what the
Prompt Writer would need to run on the box).

## goal

The Prompt Writer block (`custom_blocks/prompt_writer/`, adapters in
`backend/prompt_writer/`) runs against the gateway's OpenAI chat endpoint
instead of Ollama/LM Studio/OpenRouter — the box's chat models
(vLLM doors, the PUP doors) as the LLM, zero cloud.

## acceptance criteria

1. `backend/prompt_writer/`: the existing adapters are OpenAI-shaped; the
   smallest honest path is a fourth provider entry (or an env-level
   base-URL override on the LM Studio/OpenAI-compatible one) pointing at
   `http://127.0.0.1:8081/v1/chat/completions` with the gateway key.
   **First step: probe which door the owner wants as the default**
   (the qwen PE t2i door is text-in-only — a good fit; the 12B chat doors
   are the generalists). Record the choice in `## decisions`.
2. The key: the gateway key is already the `local_gateway_key` credential
   (D-BF1 phase 1) — the prompt writer reads it from the settings store
   (never a second copy); the base URL + model name get the same
   config surface the other providers have (`prompt_writer_settings.json`).
3. Prompt text + reference images (if the chosen door is a VLM) go to
   loopback only; the block's existing success/error states work
   unchanged. Tests: the adapter call against a mocked transport; the
   settings round-trip.
4. Gates: ruff, pytest, tsc, Vitest, lint.

## decisions

- D-011-a: default door + model name for prompt enhancement.
