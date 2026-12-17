# 微模型（已停用）

**用户 2026-12-17 决定停用**：现在是算法设计与验证（试验）阶段，结论一律来自 SimAI，不再用微模型做任何量化或决策。
本目录只作为历史记录保留（阶段 0–4 第一部分的取舍实验 D1–D6、审阅检查、参考实现对照），其中的数字不作为任何结论的依据。

- `pronoia_microsim.py`、`exp_d.py`：D1–D6 取舍实验（云端，2026-12-16/17）
- `review_checks.py`：阶段 1–4 的审阅检查（驱动 `src/reference/pronoia.py`）
- `check_reference.py`：参考实现与微模型自身控制器的对照

参考实现与 SimAI 的一致性改由"SimAI 插桩与参考实现逐批对照"的测试保证（见 HANDOFF）。

旧报告（`reports/2026-12-16*`、`2026-12-17-final-validation.md`、`-onsite-review.md`、`-fairness.md`、`-stage4.md`）中的 `microsim/…`、`results/microsim/…` 路径现为 `archive/microsim/…`、`archive/results/microsim/…`。
