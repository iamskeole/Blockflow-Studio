# FORECAST — a-priori estimates vs measured reality

Durable reference. Every row was written **2026-12-01, before anything was
built or measured here** (source: `audits/h3-video-feasibility.md` and the
box's known state). Tasks **006 / 007 / 010** fill the *Reality* columns as
they run; a row that misses its band by more than 2× gets a cause note
(steps? resolution? build? door?) — this file is the calibration record.
"Rough" rows are honest guesses (no per-door measurement existed); "from
literature" rows are the community anchors the forecasts were built on.

## 1. H3 video — the door (task-007)

### Weights & footprint (D-BF8 starting point)

| Item | Source file | Forecast | Reality |
|---|---|---|---|
| DiT, pruned FL2VA, Q3_K | `unsloth/MiniMax-H3-GGUF` family | ~8.8 GB | — (task-007) |
| DiT alt, pruned FL2VA, Q4_K | same | ~11.4 GB (A/B later, not now) | — |
| Text encoder (P-H3-Image, INT8 ConvRot, **reused**) | on-box `p-h3-te/` | 5.1 GB | — |
| Video VAE, fp16 | unsloth / Comfy-Org | ~5.2 GB (community INT8 ~2.6 GB as headroom variant) | — |
| Audio VAE, fp32 | same | ~0.6 GB | — |
| **Total resident (Q3_K set)** | | **~19.7 GB** of the 24 GB card, no CPU offload (15 GB RAM) | — |
| **Total download** | | **~15–16 GB** (Q3_K set; 55 GB disk headroom at start) | — |

### Inference time (RTX 3090; our rule of thumb before measuring)

| Workload | Forecast | Reality |
|---|---|---|
| 5 s @ 1344×768, full ~50 steps | **~10–25 min** (≈2–4 min per s of video) | — (task-007) |
| 10 s @ 1344×768, full ~50 steps | **~25–50 min** (≈2.5–5 min/s) | — (task-010) |
| 5 s @ 0.8–1 MP, 4–8-step turbo | ~2–4 min (≈30–50 s/s) | — (task-015) |
| 10 s @ 0.8–1 MP, 4–8-step turbo | ~5–15 min (≈30–90 s/s) | — (task-015) |
| 5 s @ 0.4–0.6 MP, turbo (draft quality) | ~1–3 min | — |
| Door cold boot (evicted → ready) | ~1–3 min (h3-image precedent on this box: ~8.5 min worst case on an old fork build, 2026-11-03; stock build + page cache expected faster — first honest measurement is task-007's) | — (task-007) |
| VRAM peak, running | < 24 GB; expect 20–23 GB with the Q3_K set | — (task-007) |

Rule of thumb carried into the UI copy (replaced by measured numbers after
task-010): **~10× real-time** (turbo, 0.8–1 MP), **~15–25× real-time**
(full 50-step, 1 MP).

### Literature anchors (community measurements, not ours — sources in the audit)

- 5 s @ 1344×768, 50 steps ≈ **12 min** — median of 25 RTX 3090 machines
  (SimpliGen 109-box / 42k-generation fleet).
- 5.17 s @ 720p, 50 steps ≈ **14 m 16 s** — RTX 4090, community INT8 build
  (Civitai); ~65 % runtime cut with community INT8/RES + kernel opts.
- 6-step turbo, 5 s @ 1216×672 ≈ **2 m 29 s**; 10 s ≈ **6 m 18 s** (3090,
  same fleet).
- 12 GB card, 4-step + EasyCache, 1280×736, 5 s ≈ **7 min** (vs 16.7 min at
  20 steps).
- 15 s, 5090, no turbo ≈ **134 s** (~9 s/s — the fast-card scale anchor).
- Official 4×H200 reference: 5 s / 768×1152 / 30 fps / 41 steps ≈ **319 s**;
  10 s / 1280×720 / 50 steps ≈ **623 s** (four big GPUs; scale anchor only).

## 2. Image doors (task-006 battery) — **rough** (first measurements)

| Door | Weights (known from the box) | Forecast per image | Reality |
|---|---|---|---|
| `kokon-h3-image` | ~18.9 GB (Q4_K_M DiT 12.7 + 2D VAE 1.1 + P-H3 TE 5.1) | ~1–2 min (the makers' 6-step model) | **~18–20 s** t2i @ 1024x1024 (measured 19 s, warm door; VRAM 18.5 GB) — the 6-step FLOW model runs well under the 1–2 min band: 12B Q4_K_M on the 3090 does the whole 1024x1024 in ~18 s of sampling + 1.5 s conditioning/VAE (gateway journal, window 3) |
| `kokon-qwen-image-2.1-turbo` | (box yaml; not measured here) | ~20–60 s (turbo class) | **~22–25 s** generation (29 s incl. 4 s cold boot; VRAM 14.7 GB) — in band |
| `kokon-qwen-image-2.1-full` | (box yaml) | ~1–2 min (full class) | not in the battery (not a ledger door) |
| `kokon-flux-image-3-klein` | (box yaml) | ~20–40 s (small engine) | **~25 s** (26 s incl. 1 s cold boot; VRAM 13.7 GB) — in band |
| Any door, cold boot | | ~30–90 s (h3's 8.5-min figure above is the upper-bound precedent) | **1–4 s warm page cache, ~10 s fully cold (h3)** — far faster than the band: the daemon boots the sd-server directly from NVMe (no docker layer); h3's tensor loads took 3.9 s + 1.6 s + 0.4 s in the 2026-12-01 journal |
| i2i edit (h3 door) vs its t2i | | same order of magnitude (same DiT) | **~3.4× the t2i** (65 s vs 19 s, warm door; VRAM 19.0 GB): the edit reference costs an extra encoder pass + conditioning before the same 6-step sampling |

## 3. Cost / budget (by design, not measured)

| Item | Forecast |
|---|---|
| Any local job, `job.cost` | $0 (D-BF3) |
| MCP budget behaviour | never blocks local (estimate 0.0 is known, D-BF3) |
| Cloud providers (Kie/PiAPI) | unchanged; the owner's choice per run |

## How this file is used

- **task-006 closes** → section 2 filled.
- **task-007 closes** → section 1 weights + cold boot + VRAM + the 5-s
  full-steps row filled.
- **task-010 closes** → the 10-s row and the boot-inclusive end-to-end
  times filled; the block's "expect N minutes" UI copy is set from the
  *measured* numbers (this file is the record, the UI is the summary).
- **task-015 (if it happens)** → the turbo rows, with an A/B against the
  same-prompt full-steps clip.
- Re-read before quoting any expectation to anyone: this file, not memory.
