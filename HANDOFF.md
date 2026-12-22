# HANDOFF（Pronoia 仓库）

> **2026-12-22：最新的交接页在分支 `e2-e3-specs` 的 HANDOFF.md。** 本分支（`pronoia-oscar-swift`，审核分支）在其上多了 OSCAR、Swift 的移植与实验：`simai/experiments/{oscar-swift-repro,rc1-oscar-swift,rc1-conv,rc1-mjob}/`、`results/simai/2026-12-21-{oscar-swift-repro,conv,mjob}/`。

> 先读 [CLAUDE.md](CLAUDE.md)（规则、最小验证集、实验清单、命名），再读本页；文档用途见 [docs/README.md](docs/README.md)。会话在 `~/research/projects/SimAI-Pronoia` 启动（主环境 `~/research/projects/network-sim` 只读，`--add-dir` 加入）。

## 当前状态（2026-12-19 晚）

- **代码已收敛**：`pronoia` 分支 SimAI-Sender `8687415`、ns-3 `668fb9a`（已推送）只剩最终控制律 = win1_f30（m29 + 单向时延下无 ECN 上界 + OSCAR 在途窗口），已是默认；配置键只剩 `PRONOIA_TRACE`、`PRONOIA_COLL_PRIOR`、`PRONOIA_PRIOR`。`check.sh --infer` 通过（三个 Pronoia 用例与收敛前 `FAIR 30 WIN 1` 逐流相同；mb2-rr 指纹 6d2675953956f776），`ref_vs_trace.py` 3300/3300。收敛前的候选与键由 SimAI-Sender `f5ffb54` / ns-3 `bb9481f` 复现。
- **本会话完成**（`reports/2026-12-19-t5-kv.md`、`reports/2026-12-19-t5-prune.md`）：
  - K1/K2：KV 变慢 = 窗口与控制律对同一次拥塞重复减速（窗口把实际发送压到约 30%，控制律再按压低的 $r$ 降速）；
  - K3：窗口只管第一回路（WIN 4）修好 KV（2.320 / 7.237 ms）但 TR-M PFC 回来（3 / 23 次）；K3-b 无效。剪枝基准 win1_f30；
  - P0：M1 与 `PRONOIA_ABL`，M1+768 与 f30 逐流相同；P1：11 项逐项消融**全部保留**（逐项的变差见报告第 2 节，判定在 `results/simai/2026-12-19-t5-prune/`）；
  - 代码收敛（ns-3 相对 e2e-main +567 → +283 行，SimAI-Sender +274 → +152 行）；docs（code-map、design-overview、expected.txt、参考实现、ref_vs_trace）已同步。
- **最终控制律仍不好于三种基线的项**：KV（HPCC ECN 2.983 / 9.618 ms，DCQCN 2.681 / 7.824）；TR-D 峰值（1.16 MB，HPCC 0.83）；`join4-tor` 速率 CoV（机制指标）。

## 下一步

**【停】等用户**：KV 修正候选（报告第 4 节）——KV-1（$r$ 只按能发送的时间算，推荐）/ KV-2（窗口下限 $C(T_0+D)$）；清单 V + F1 约 1.5 h。之后 E2（最终控制律 5 SEED，约 9.4 h；需按收敛后的键重写 E2 规格：不再有 `PRONOIA_FAIR`/`WIN`）与 E3′（`PRONOIA_PRIOR 0` 5 SEED），然后 T6。

## 待用户决定

1. KV 修正用 KV-1、KV-2 还是两个都跑；E2 是否等 KV 修好。
2. `t5_prune.py` 补的两条门限（收敛次数少 2 次及以上算变差；mb2rr 峰值只列不判）是否认可（没有改变任何结论）。

## 注意

- 旧实验规格（`rc1-t5-screen`、`rc1-t5-kv`、`rc1-t5-prune` 等用 `PRONOIA_FAIR`/`WIN`/`ABL` 的）只能在收敛前的提交上重跑（各 README 已写明）。
- S1 型批次不提交 `manifest.json`（`.gitignore`）；训练运行 `--jobs 1`。
- 长批次用 `setsid nohup` 脱离会话运行（后台命令 2 小时上限会杀掉进程）；P1 的编排脚本思路见报告，`/tmp` 中的脚本不入库。
