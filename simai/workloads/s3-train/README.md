# Strong-scaling DeepSeek-V3 (TR-M) workloads

Total training work fixed (user decision 2026-12-23) at the 512-GPU load, 2,097,152 tokens per window:

| GPUs | sequences per GPU (`--mbs`) | tokens per GPU | All-to-All per GPU | gradient sync per GPU | compute per window | workload |
|---|---|---|---|---|---|---|
| 128 | 4 | 16,384 | 5.715 GB | 1.401 GB | 340.8 ms | `tr-m-strong_128g/` (new) |
| 256 | 2 | 8,192 | 2.857 GB | 1.931 GB | 170.4 ms | `tr-m-strong_256g/` (new) |
| 512 | 1 | 4,096 | 1.429 GB | 2.196 GB | 85.2 ms | `tr-m_512g` in SimAI-E2E (unchanged) |

Same model, 2 layers, EP 64, sequence length 4096, routing seed 1 and window as the existing `tr-m_*g` loads. Checks: every
All-to-All op scales exactly with the tokens per GPU (4x and 2x), every gradient op (AllGather, ReduceScatter, expert DP) is
byte-for-byte the op of `tr-m_128g` / `tr-m_256g`, compute scales exactly (the generator charges compute per token, and
attention cost per token depends only on the sequence length, which is unchanged).

Made with SimAI-E2E's generator (`SimAI-exp/workloads/generators/train_workload.py`, last changed in SimAI-E2E commit bf94a61,
sha256 43d026bcca6cd733db584d4d1bd16082bd533bfbe7c8b1e47143eccc426c4a55), run from SimAI-E2E's root:

```
python3 SimAI-exp/workloads/generators/train_workload.py tr-m --gpus 128 --layers 2 --mbs 4 --seed 1 --out SimAI-exp/workloads/generated/s3-train/tr-m-strong_128g
python3 SimAI-exp/workloads/generators/train_workload.py tr-m --gpus 256 --layers 2 --mbs 2 --seed 1 --out SimAI-exp/workloads/generated/s3-train/tr-m-strong_256g
```

To use them from this repo instead, copy the two directories to `SimAI-exp/workloads/generated/s3-train/` of SimAI-E2E (the
specs name them by that path). sha256 of `workload.txt`:

```
f1df3ba6c547e58a767c83fe382676d43b4794f31b310fea52d2407af0144a33  tr-m-strong_128g/workload.txt
7fb230a5eb092db11299d80d1ebcb51d80a7ca70efa80ee76130a79fb5936ca3  tr-m-strong_256g/workload.txt
```

Specs: `simai/experiments/rc1-scale` cases `trm-strong{128,256}-{dcqcn,hpcc}`; OSCAR in `rc1-oscar-swift` (`trm-strong{128,256}-oscar`,
review branch). Monitor window 3 s for these cases.
