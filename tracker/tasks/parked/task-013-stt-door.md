# Task-013 (parked — owner trigger) — STT: the audio-chat doors

**Created:** 2026-12-01. WP3.

## Trigger

The owner wants speech-to-text (e.g. transcribing a generated video's
audio or dictating prompts) and the box's 12B unified doors (g4-12b
family, audio input) or llama.cpp transcription doors are the
candidates.

## goal

Speech in → text, served from the box, reachable from a block (or the
video viewer, if the owner wants "transcribe this clip").

## acceptance criteria

1. Scope decision first (record in `## decisions`): the box has **no
   `/v1/audio/transcriptions` in the current vLLM build** (measured:
   404) — the options are (a) chat with `input_audio` parts (what the
   12B doors do; free-form, not a transcript API), (b) a llama.cpp door
   that serves transcriptions (check the box's doors), (c) whisper.cpp
   as a new in-box CPU/Vulkan engine (stock-first rule; a real addition).
   The owner picks; this task is scoped to the pick.
2. Whichever path: loopback only, gateway key, cancel/timeout per the
   app's patterns, output as a text artifact.
3. Tests at the transport boundary; gates green.
