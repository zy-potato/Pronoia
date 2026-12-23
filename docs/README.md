# docs/：每份文档的用途与读者

| 文档 | 回答什么 | 谁读、什么时候读 | 何时更新 |
|---|---|---|---|
| [../HANDOFF.md](../HANDOFF.md) | 现在做到哪、下一步、等用户决定什么（一页） | 每个会话开头 | 会话结束前覆盖写 |
| [plan.md](plan.md) | 任务 T1–T10 与状态（唯一的任务编号） | 开工、汇报时 | 任务状态变化时 |
| [decisions.md](decisions.md) | 用户决定 U1–U8 | 改方向、定默认值之前 | 用户做决定时 |
| [platform.md](platform.md) | 平台、参数、拓扑、负载、指标、Pronoia 在哪里（一页） | 新读者；写论文实验设置 | 平台或指标变化时 |
| [topo.md](topo.md) | T-ToR_128g、T-RO51_128g 的结构、路径数、基础 RTT、ECN、用途（附 draw.io 图） | 设计实验、写论文拓扑一节 | 拓扑变化时 |
| [small-scenarios.md](small-scenarios.md) | 多打一、收敛、突发、小场景消融：拓扑、流、流程、为什么拥塞（对照实测曲线） | 写论文图 6、7 和消融表 | 小场景重跑时 |
| [workload.md](workload.md) | TR-M、TR-D、TR-μ、IN-128、长流的生成方式、通信结构、对应 4.4 节与 p0-s5 批次；流量矩阵、消息大小、每步 $B$ 的图 | 设计实验、解释结果 | 负载或先验定义变化时 |
| [experiments.md](experiments.md) | 设计实验前读哪些主环境文档；RC1 场景与对照批次；实验清单格式与规则 | 每次设计实验之前（CLAUDE.md 规则 9） | 规则变化时 |
| [naming.md](naming.md) | 实验、批次、用例怎么命名；旧缩写的含义与新旧对照 | 新建实验时；读旧批次时 | 加新缩写时 |
| [code-map.md](code-map.md) | `pronoia` 分支改了哪个文件、哪个函数、做什么；全部配置键；参考实现与 C++ 的对应 | 改代码、审阅代码之前 | 分支代码改动时（规则 8） |
| [design-overview.md](design-overview.md) | 算法：问题、两个模块、控制律、为什么成立、常数出处、与相关工作的区别 | 审阅者；改控制律之前 | 控制律变化时（规则 8） |
| [deploy.md](deploy.md) | 部署、检查、实验、撤销、并入主线的步骤 | 新机器、检查失败时 | 部署脚本变化时 |
| `figures/` | 架构图、拓扑图（`.drawio` 源 + PDF/PNG）、负载图（`simai/analysis/workload_figs.py` 生成） | — | 随对应文档 |

其他位置：报告 `../reports/`（索引 `../reports/README.md`）；结果表 `../results/simai/`；实验规格 `../simai/experiments/<id>/README.md`；参考实现 `../src/reference/pronoia.py`。

2026-12-18 审计删除的文档（需要时从 git 历史取回，删除前最后的提交 `df6409c7`）：`architecture.md`（架构图并入 design-overview 第 3 节，代码落点表由 code-map 取代）、`workflow.md`（画的是最初的控制律；验证流程由 deploy.md 与 CLAUDE.md 最小验证集取代）、`history.md`（2026-12-18 之前的交接记录，内容已在各报告与 plan.md 中）、`src/simai/make_core.py` 与 `pronoia_core.cc`（由 code-map 取代）。
