# HANDOFF（Pronoia 仓库）

## 当前状态（2026-12-17，云端会话）

- 算法：D1–D6 已定，最终控制律见 `docs/design-overview.md`；4 个文献常数。
- SimAI 初步验证（云端，每配置 1 个 SEED）：见 `reports/2026-12-17-final-validation.md` 与 `results/simai/2026-12-17-simai.txt`。
- 部署流程已在云端全新检出上测通（`results/simai/deploy-test-2026-12-17.txt`）：check 全部通过，undeploy 后三个仓库干净。
- 尚未在用户的 Ubuntu 机器上部署过。

## 未提交的改动

无（本仓库第一批提交由用户推送）。

## 目录布局（用户 2026-12-17 确定）

- `~/SimAI/network-sim`：课题主环境，Pronoia 推敲期只读。
- `~/SimAI-Pronoia/Pronoia`：本仓库；`~/SimAI-Pronoia/network-sim`：SimAI-E2E 独立克隆（提交对齐、push 禁用），只给 Pronoia 用。
- 启动：`cd ~/SimAI-Pronoia && claude --add-dir ~/SimAI/network-sim`；`~/SimAI-Pronoia/CLAUDE.md` 引用本仓库的 CLAUDE.md。

## 下一步（现场 Claude 从这里开始）

按 `docs/onsite-claude-prompt.md` 的阶段 0–3 做：建立并清点推敲环境 → 独立审阅设计 → 审阅补丁 → 部署与 `check.sh --infer`。阶段 5 之前停下等用户定 `docs/open-questions.md` 的 Q1–Q4。

## 待用户决定

- `docs/open-questions.md` Q1–Q4（ECN 配置、开题表述、SimCCL 先验通道、combine 差距）。
- 推敲结束后的并入方式（`docs/deploy.md` 第 7 节的划分）待用户确认；定型前不往主环境或 SimAI 仓库写东西。

## 会话日志

| 日期 | 地点 | 内容 |
|---|---|---|
| 2026-12-16 | 云端 | v11 复核：v8 审计、稳定性/公平性推导、参数精简、微模型加 PFC |
| 2026-12-17 | 云端 | D1–D6 取舍；最终控制律；SimAI 初步验证；起步先验由 C/N 改为 C·S/B；整理为本仓库；部署流程测试 |
