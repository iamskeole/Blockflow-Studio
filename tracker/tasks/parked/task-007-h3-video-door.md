# Task-007 (parked — trigger: WP1 closed + owner's GO for the video phase) — the box: H3 video door

**Created:** 2026-12-01. WP2 step 1. All box-side work (ml repo, not this
repo); nothing in BlockFlow changes here.

## goal

A fourth BARE door on the gateway: `kokon-h3-video` — stock stable-
diffusion.cpp (`0915ceba`, already carrying the H3 video pipeline) serving
MiniMax H3 FL2VA (text/image → video+audio) on the 24 GB card, following
the box's conventions (one boot script per door, provenance, matrix entry),
and proven with a real 5-second generation whose timings are recorded for
task-010's expectations.

## acceptance criteria

1. **Weights (settles D-BF8; download with provenance in the ml repo):**
   into `/home/p/ml/models/sd-cpp/MiniMax/minimax-h3-video/`:
   - DiT: unsloth pruned **FL2VA** GGUF — start **Q3_K** (~8.8 GB); the
     Q4_K (~11.4 GB) copy only if VRAM proves it fits (A/B later, not now).
     (Repo/file confirmed at download: `unsloth/MiniMax-H3-GGUF` family;
     alternates `leejet/MiniMax-H3-GGUF`, `Abiray/MiniMax-H3-Pruned-GGUF`,
     `liewge/MinimaxH3-GGUF-Quant` — one source, pinned.)
   - **No new text encoder:** reuse the on-box P-H3-Image INT8 ConvRot TE
     (5.1 GB, `models/sd-cpp/MiniMax/p-h3-te/` — the sd-cpp docs allow it
     for H3 video; it carries connector + vision tower, so i2v conditioning
     works).
   - Video VAE fp16 (~5.2 GB; community INT8 ~2.6 GB as the headroom
     variant); audio VAE fp32 (~0.6 GB).
   - `provenance.md` per the ml-repo convention (source repo + file shas,
     quant, **the MiniMax H3 community-license summary incl. the
     US/UK/EU/KR exclusion**, download date, converter notes).
   - Total ≈ 19.7 GB — check `df` (≥ 25 GB free) before downloading;
     record the final sizes.
2. **Boot script** `backends/_scripts/serve-kokon-h3-video.sh` — clone of
   `serve-kokon-h3-image.sh` with: preflight of all four files; the VRAM-
   drain gate; explicit `--backend …=cuda0` assignments; **FA regime**
   (this build has no SageAttention and the H3 family hard-fails with it —
   keep the h3-image script's settled flags, do not "improve" them);
   `--vae-tiling` + `--max-vram 24`; `--offload-to-cpu` **only if the
   h3-image script carries it and the fit needs it** (15 GB RAM — verify
   before trusting it); `exec sd-server … ${PORT}` with the
   `minimax-h3-fl2va` recipe defaults (euler, cfg 1.0, 24 fps; frame
   count from the request, `17k+5`).
3. **Matrix entry** in `_configs/llama-swap.yaml` (staged → validate →
   atomic swap → reload window, per the ml-repo's w-procedure): id
   `kokon-h3-video`, `cmd` the script + `${PORT}`, `proxy
   http://127.0.0.1:${PORT}`, `checkEndpoint /sdcpp/v1/capabilities`,
   `unloadTimeout 120`, `ttl 600`, **bare set** (co-resides with nothing;
   evicts like `h3`), `capabilities: in: [text, image, video, audio],
   out: [video, audio]`. Description text per the file's house style
   (sizes, regime, BARE note, no secrets).
4. **Boot window + smoke:** daemon boots the door on demand (a capabilities
   probe); `sd-cli -M vid_gen` with the fl2va model set, 5 s (124 frames),
   1344×768, the door's defaults, a fixed seed; the mp4 + wav land,
   ffprobe confirms 124 frames @ 24 fps + 40 Hz audio; **record: cold boot
   time, seconds per second of video, nvidia-smi peak** (record into
   `tracker/FORECAST.md` with the weights table — this is the number
   task-010 tells the user to expect). A second ~10 s run (243
   frames = 17×14+5, i.e. ~10.1 s) only if the owner wants the
   extrapolation measured.
5. **Restoration:** the window ends with the matrix as found (vLLM/chat
   runtime revived per the box protocol) and the `DONE` marker.

## blockers

- Disk < 25 GB free at download time → wait (surface to owner).
- Q3_K + VAEs + activations OOM the 24 GB card on first boot → fall back
  within the task: INT8 video VAE, then audio VAE off (silent video),
  then Q2_K — record which combination is the standing one. Do **not**
  fall back to CPU offload (15 GB RAM) — if nothing fits, that door does
  not run on this box and the task reports the measured wall.
- The fl2va recipe's frame-count handling differs from the probe's
  expectation (17k+5 constraint) → the sd-cli flags are the source of
  truth; record the actual constraint in `## decisions` (task-009's
  ledger rule depends on it).

## decisions

- D-BF8 (settled here): the standing weight set (quant + VAEs + audio on/
  off) and its measured VRAM peak.
- D-007-a: the exact frame-count constraint the door enforces (for
  task-009's DurationSpec/validation rule).
- (record as made) the measured per-second-of-video numbers (full steps
  default).
