# Task-012 (parked — owner trigger) — TTS: the Higgs door

**Created:** 2026-12-01. WP3.

## Trigger

The owner wants speech synthesis in the app (e.g. narrating generated
video) and the `higgs-tts-3` door (Boson 4B talker, OpenAI
`/v1/audio/speech`, 24 kHz WAV out, streaming SSE supported) is the
box's candidate.

## goal

An audio-output capability: a new byok mode or block that sends text to
the gateway's `/v1/audio/speech` (door `higgs-tts-3`) and lands the WAV
in the output folder as a job artifact.

## acceptance criteria

1. Scope decision first (record in `## decisions`): (a) a new byok
   `ModelEntry` with a new mode (the ledger's `output` field currently
   says `"video" | "image"` — audio output is a new value: that touches
   the status/contract surface → **ask first**, per the boundaries), or
   (b) a standalone block (video_fx-style, no byok job) that calls the
   door directly with `cancellable.download_to`-style streaming. Lean
   (b) until (a) is explicitly wanted.
2. Whichever path: key = the gateway key; voice/SFX parameters only as
   the door documents them (its yaml entry is the contract); output
   validated (ffprobe: 24 kHz mono/stereo WAV); cancel supported.
3. Tests at the transport boundary; gates green.

## blockers

- The door's license is research/non-commercial ("home box use only") —
  same posture as the H3 family; no hosted use.
