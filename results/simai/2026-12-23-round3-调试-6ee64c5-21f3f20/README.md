# 第三轮候选版的调试数据

**调试数据，不进论文。** 仿真器 `pronoia-6ee64c5-21f3f20`（SimAI-Sender `6ee64c5`、ns-3 `21f3f20`，都在本地分支 `tune-local`），2026-12-23，用户还没有定稿。

- `tune*.csv`、`robust*.csv` 里的变体：`n4` 到 `n16` 是 `PRONOIA_N`，`d010`、`d025` 是 `PRONOIA_D_FRAC`。
- `train*.csv`：两种模型的 128 卡训练；基线行是云端已有数据。
- `scale*.csv`：256 卡，SEED 1–3。SEED 1 的基线在云端，不在表里。
- `trm-10seeds.txt`：DeepSeek-V3 SEED 1–10，新写法、固定两个回路、第二轮三者配对。

结论见 `simai/experiments/rc1-loop-steps/README.md` 第三轮。
