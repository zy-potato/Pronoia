# 部署、检查、验证与正式实验

在你的 Ubuntu 机器（或任何装好 SimAI-E2E 的机器）上，从零开始到跑完正式实验的全部步骤。流程图见 [workflow.md](workflow.md) 图 4。

**原则**：Pronoia 的代码、配置、实验规格、结果、文档全部在本仓库。SimAI-E2E 及其子模块只在工作区打补丁、**不提交**，用完由 `deploy/undeploy.sh` 还原。

## 0. 前提

| 项目 | 要求 |
|---|---|
| SimAI-E2E 检出 | **建议为 Pronoia 单独克隆一份**：`git clone --recursive https://github.com/zy-potato/SimAI-E2E.git ~/network-sim-pronoia`。部署期间该检出带有未提交的补丁，二进制也含 Pronoia，不宜再跑 SimAI-E2E 自己的实验 |
| 已验证的提交 | SimAI-E2E `ce98963`，SimAI-Sender `d855c03`，ns-3-alibabacloud-e2e `2d84199`。其他提交上补丁能干净打上也可以用，但要看 `check.sh` 的结果再决定 |
| 工具 | git、python3 + pyyaml（运行器本来就需要）、SimAI 的编译环境（`SimAI/scripts/build.sh -c ns3` 能跑通） |
| 内存限制 | 脚本自动加 `systemd-run --user --scope -p MemoryMax=… -p MemorySwapMax=0`：运行器 6G、编译 7G（SimAI-E2E CLAUDE.md 规则 4）；没有 systemd 时会提示并照常运行（不用 `ulimit -v`） |
| 推理负载 | S5 推理流（`flow.txt`、`flows.csv`、`coflows.txt`）不入库，需先生成：`cd ~/network-sim && bash SimAI-exp/workloads/generated/s5/make.sh`（只生成缺的，并用 `SHA256SUMS` 校验） |
| 本仓库 | `git clone https://github.com/zy-potato/Pronoia.git ~/Pronoia` |

下文以 `~/network-sim`（换成你的 SimAI-E2E 检出，建议 `~/network-sim-pronoia`）和 `~/Pronoia` 为例；也可以 `export SIMAI_E2E=~/network-sim`，之后各脚本省略第一个参数。

## 1. 部署

```bash
cd ~/Pronoia
deploy/deploy.sh ~/network-sim          # 打补丁（工作区）+ 完整编译；--no-build 只打补丁
```

它会：

1. 打印三个仓库当前的提交，与已验证的提交对照；
2. 先用 `git apply --check` 检查两个补丁，**任一失败就什么都不改**并退出；
3. 打上补丁，列出被改的 5 个文件（ns-3 3 个，SimAI 2 个），全部未提交；
4. 运行 `SimAI/scripts/build.sh -c ns3`，确认 `SimAI/bin/SimAI_simulator` 比被改的源文件新。

已部署时再运行只会跳过打补丁、重新编译。完整编译在你的机器上约 6 分钟（云端 2 核约 23 分钟）。整个流程在云端全新检出上的测试记录见 [`results/simai/deploy-test-2026-12-17.txt`](../results/simai/deploy-test-2026-12-17.txt)。

## 2. 检查（使用任何结果之前必须通过）

```bash
deploy/check.sh ~/network-sim --infer   # 不加 --infer 则跳过推理那一项（省约 3 分钟）
```

| 项 | 内容 | 失败说明什么 |
|---|---|---|
| 1 部署 | 两个补丁都在、模拟器是新编译的 | 先运行 `deploy.sh` |
| 2 确定性 | SimAI-E2E 自带的 `determinism.py --compare determinism-ref.txt`（DCQCN/TIMELY/HPCC，1/8 线程） | 平台本身与你保存的参考不一致，与 Pronoia 无关；先按 SimAI-E2E 的流程处理 |
| 3 基线 | 三个 Incast 基线重跑，与 `SimAI-runs/*/…-p0-s5-incast` 的 summary 逐项比较（end_ns、PFC、CNP、峰值队列） | 补丁影响了其他 CC，或平台已变化 |
| 4 Pronoia | `tor-n64-4m-pronoia`、`ro51-n8-16m-pronoia-e05`（加 `--infer` 时还有 `mb2-rr-pronoia-e05`）与云端已验证的运行逐流比较（排序后 `fct.txt` 的 sha256，见 `deploy/expected.txt`） | 见第 5 节 |

检查的输出放在本仓库 `runs/<年月>/<月日>-rc1-pronoia-incast-check-<时分秒>/`。

## 3. 复现初步验证（每配置 1 个 SEED）

```bash
deploy/run.sh ~/network-sim rc1-pronoia-incast                 # 12 组 × 2 种 ECN + 3 个基线，每组 2 个 SEED，几分钟
deploy/run.sh ~/network-sim rc1-pronoia-infer --repeats 1      # 2 个 Pronoia + 3 个基线重跑，各约 3 分钟
deploy/run.sh ~/network-sim rc1-pronoia-train --repeats 1      # 5 个 Pronoia 用例，各 15–20 分钟（云端 2 线程）
```

- 运行器参数原样传下去：`--only a,b`、`--repeats 5`、`--tag 名字`、`--jobs 2`、`--dry-run` 等。
- 每批结束后自动打印指标（Incast：makespan/理想；训练：窗口与未掩盖通信；推理：TPOT 与 KV 减速比），并在批目录写 `pronoia-deploy.json`（本仓库提交、补丁 sha256、三个 SimAI 仓库的提交）。运行器自己的 `manifest.json` 会记录 `allow_dirty` 和被改的文件。
- 推理的逐 coflow 指标：

```bash
python3 simai/analysis/rc1_pronoia.py --e2e ~/network-sim \
    --coflows ~/network-sim/SimAI-exp/workloads/generated/s5/in-mb2 runs/<批目录>/mb2-rr-pronoia/s1 …
```

对照 [`results/simai/2026-12-17-simai.txt`](../results/simai/2026-12-17-simai.txt)。确定性的 SimAI 上，同一提交应得到相同的数字。

## 4. 正式实验

先在 [open-questions.md](open-questions.md) 中定下 Q1–Q4，再：

```bash
deploy/run.sh ~/network-sim rc1-pronoia-incast --repeats 5 --tag formal
deploy/run.sh ~/network-sim rc1-pronoia-train  --repeats 5 --tag formal --jobs 2
deploy/run.sh ~/network-sim rc1-pronoia-infer  --repeats 5 --tag formal
```

- 基线对照用 SimAI-E2E 已有的 p0-s5 批次（5 个 SEED，HPCC 论文参数，未调）。若 Q1 选择让基线也在 0.5 BDP 配置下跑，再在 `simai/experiments/` 中加对应用例（配置文件放 `simai/configs/`）。
- 新实验：在 `simai/experiments/<id>/spec.yaml` 新建（`id` 须为 `rc1-…`，路径写法与 SimAI-E2E 的规格相同；Pronoia 的配置文件只写文件名即可，`run.sh` 会换成本仓库的绝对路径）。
- 结果归档：`runs/` 中的 manifest/summary 会随本仓库提交（raw 不入库，见 `.gitignore`）；汇总表放 `results/`，结论写进 `reports/`。

## 5. 检查失败时

| 现象 | 可能原因 | 怎么查 |
|---|---|---|
| `deploy.sh`：补丁打不上 | SimAI 或 ns-3 不在已验证的提交，或同一文件有未提交改动 | `git -C ~/network-sim/SimAI status`；`git -C … diff`；必要时在 `2d84199`/`d855c03` 上另建工作树 |
| 第 2 项失败 | 平台层（编译器、依赖、SimAI-E2E 本身）变化 | 与 Pronoia 无关；在未部署的检出上先跑一次 `determinism.py` 确认 |
| 第 3 项 DIFFERENT | 补丁影响了其他 CC（不应发生），或平台已变 | 看是哪个字段；在撤销部署（`undeploy.sh --build`）后重跑同一基线对比 |
| 第 4 项 DIFFERENT，第 2、3 项通过 | 编译器或数学库不同，导致 Pronoia 的浮点计算有细微差异；或补丁版本不同 | 对比 `pronoia-deploy.json` 中的补丁 sha256；比较两边 summary 的数值，若只是细微差异，记录编译器版本后可继续，但正式结果要在同一台机器上全部重跑 |

## 6. 撤销

```bash
deploy/undeploy.sh ~/network-sim --build   # 反向打补丁；--build 重新编译出不含 Pronoia 的模拟器
```

之后 `git -C ~/network-sim/SimAI status` 与 `git -C ~/network-sim/SimAI/ns-3-alibabacloud status` 应恢复到部署前的样子（编译产物本来就被 `.gitignore` 忽略）。

## 7. 若以后决定把算法并入 SimAI 仓库

不在本次范围内。需要时：在 SimAI-Sender 与 ns-3 上按 SimAI-E2E 中 `docs/git-guide.md` 的顺序提交补丁，并把 [`src/simai/FIX-032-draft.md`](../src/simai/FIX-032-draft.md) 登记到 SimAI-E2E 的 `docs/simai-fixes.md`。实验规格、结果、文档仍留在本仓库。
