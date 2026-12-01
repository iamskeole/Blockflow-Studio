# Audit — MiniMax H3 video on this box (2026-12-01)

Research for task-007 (the door) and task-008/009 (BlockFlow integration).
**The a-priori numbers distilled from this audit live in
`../FORECAST.md`** — the durable forecast-vs-reality sheet that tasks
006/007/010 fill in; keep that file current, this audit is the source
research. SearXNG (atlas:9090) was consulted for community reports; primary
facts come from the model's Hugging Face repo, the MiniMax blog, and the
box's own stable-diffusion.cpp tree.

## What the model is

- `MiniMaxAI/MiniMax-H3`: a **33,122,992,896-parameter dense omni
  transformer** (`pipeline_tag: image-text-to-video`) — one model does t2v,
  i2v (FL2VA: first-frame + text → video+audio) and reference/omni video
  (Ref2VA), with joint 40 Hz stereo audio output.
- 13B of the 33B is the AdaLN branch, cacheable at inference → **~20B active
  compute**. Text encoder: Qwen3-VL-32B (reference) or the much smaller
  P-H3-Image 4B encoder (the makers document it as the small option; the box
  already runs its INT8 ConvRot build, 5.1 GB, with the connector + vision
  tower bundled, so reference conditioning works from it).
- Output: 4–15 s, fixed 24 fps, 768p-native (up to 1344×768); 2K and
  Context-IR are API-only, not in the open weights. Frame counts must be
  `17k + 5` (5 s = 124 frames is valid; 118 is not).
- Official deployment: **4× H200 (BF16)** — full precision is far beyond one
  24 GB card; quantization is mandatory.

## The box's runtime is ready

The sd-cpp named slot (`/home/p/ml/backends/...`, commit `0915ceba`,
2026-12-01) contains the whole pipeline (verified in-tree):
`src/model/diffusion/minimax_h3.hpp`, `src/model/vae/minimax_h3_vae.hpp`,
`src/model/vae/minimax_h3_audio_vae.hpp`, `src/model/integrations/minimax_h3.cpp`,
docs `models/minimax_h3.md` + `minimax_h3_image.md`, and the built-in server
recipes `minimax-h3-fl2va` (56 frames @ 24 fps, 1344×768, euler, cfg 1.0,
frame_step 17 / offset 5) and `minimax-h3-ref2va`. **No rebuild is needed.**
The OpenAI-style routes in this build expose images only (`/v1/images/...`) —
**there is no `/v1/videos` route**, so BlockFlow drives video with `sd-cli`
as a cancellable child process (the `backend/cancellable.py` pattern video_fx
already uses), not a new HTTP contract.

## Weights and the 24 GB fit (D-BF8)

Quantized candidates found: `unsloth/MiniMax-H3-GGUF` (pruned FL2VA + Ref2VA
GGUFs, Q2_K 6.7 GB → Q8_0 21.4 GB, plus Qwen3-VL-32B TE GGUFs ~13 GB Q2_K_M),
`leejet/MiniMax-H3-GGUF` (day-1 sd-cpp support; its README is the
reference for this engine), `Abiray/MiniMax-H3-GGUF` / `-Pruned-GGUF`,
`liewge/MinimaxH3-GGUF-Quant`.

Lean (task-007 decides): **unsloth pruned FL2VA Q3_K ≈ 8.8 GB** (the pruned
model is the 20B-active one; the 13B AdaLN branch is cached, not resident)
+ **P-H3-Image INT8 TE 5.1 GB (already on the box)** + **video VAE fp16
≈ 5.2 GB** (community INT8 ≈ 2.6 GB or TAE as headroom options) + **audio
VAE fp32 ≈ 0.6 GB** → **≈ 19.7 GB** — the same class as the proven H3-Image
door (18–21 GB, BARE set). Q4_K DiT (11.4 GB, total ≈ 22.3 GB) is the later
A/B candidate — tight next to activations, and with **no CPU-offload
headroom (15 GB RAM)** the weights must all live on the card.

Disk: 55 GB free on /home — one ~16–20 GB set fits; do not accumulate quants.

## Expectations: seconds per second of output (3090 class)

Real measurements gathered (community fleet reports, dev.to, Civitai,
SimpliGen's 109-box fleet, Reddit 3090 threads):

| Setup | Output | Time | ≈ per 1 s of video |
|---|---|---|---|
| H3 full 50 steps, 1344×768 (1 MP) | 5 s | **12 min** (median, 25× RTX 3090 fleet) | ~2.4 min |
| H3 50 steps, 720p, 5.17 s (INT8 community build, 4090) | 5.17 s | 14 m 16 s | ~2.8 min |
| 6-step turbo, 1216×672 (0.8 MP) | 5 s | 2 m 29 s (3090) | ~30 s |
| same turbo | 10 s | 6 m 18 s | ~38 s |
| 12 GB card, 4-step + EasyCache, 1280×736 | 5 s | 7 min (vs 16.7 at 20) | ~84 s at 1 MP |
| 5090 reference, no turbo | 15 s | 134 s | ~9 s |

Drivers: **steps × megapixels** (the 3090 is ≈2–3× slower than a 5090 here;
this build has no SageAttention, so FA is the regime). Rule of thumb for the
app's UI copy: **~10× real-time with 4–8-step turbo at 0.8–1 MP; ~15–25×
real-time for full 50-step 1 MP.** Few-step native path for this engine: the
pi-H3 4-step adapter (Lakonik/pi-H3) documented in the sd-cpp docs (task-015).
The official 4×H200 reference (5 s/768×1152/30 fps/41 steps ≈ 319 s;
10 s/1280×720/50 steps ≈ 623 s) is the scale anchor.

## License (MiniMax H3 Community License)

Non-OSI. **US/UK/EU/Korea are excluded from the free tier** (commercial
deployment there requires a paid license from MiniMax); any hosted or
commercial offering needs their abuse-prevention safeguards + a
"Powered by MiniMax H3" notice; revenue > $20M/yr needs prior written
authorization. Outputs are not claimed by MiniMax. **Private,
non-commercial local use in covered territories is fine** — the box already
runs H3-Image under the same terms, so the image PoC adds nothing new and the
video door adds the same condition in one more model dir's provenance.

## Risks noted

- Long boot + long jobs on one shared GPU: the door is BARE (evicts whatever
  is resident; vLLM revives on the next chat request). A 30-min video job
  holds the card; the gateway defers new big boots while it is in flight.
- 15 GB system RAM: no offload escape valve — if a chosen quant + VAE combo
  does not fit, it simply does not run (the boot script's preflight must
  fail loud, per the h3-image script's pattern).
- Audio: the audio VAE adds 0.6 GB; omitting it (silent video) is the
  headroom lever if Q4_K proves too tight.
