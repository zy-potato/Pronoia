# 给本地 Ubuntu 上 Claude Code 的提示词

在本地电脑的 `SimAI-Pronoia` 文件夹里启动 Claude Code（`claude` 或 `claude remote-control`），把下面整段粘贴进去。命令与云端在全新目录里走通的相同。

````text
你在我的 Ubuntu 电脑上跑 Pronoia 闭环拥塞控制的正式实验。全程用中文回复，先给结论。

【背景】
Pronoia 是 RoCEv2 发送端的拥塞控制算法，这一版只有闭环，没有先验，面向 AI 训练。算法已经在云端验证过，你负责：在本机编译，确认仿真结果与云端相同，按清单跑实验，出表，按规则试几个参数。对比的基线只有 DCQCN、HPCC、OSCAR。

【代码】都在 GitHub 的 zy-potato 名下，提交号写在 Pronoia/local/versions.env，脚本会自动检出：
- Pronoia（文档、脚本、结果）：分支 pronoia-closed-loop
- simai-sender：分支 pronoia-closed-loop，提交 e6e8353
- ns-3-alibabacloud-e2e：分支 pronoia-closed-loop，提交 878938c
- OSCAR 基线：simai-sender 和 ns-3 的分支 pronoia-oscar-swift，提交 77115e9 和 26e6cbe，只读。这两个提交是更正前的旧版，setup.sh 会在编译目录里打上 Pronoia/local/patches/oscar-shared-target.patch，不要跳过，也不要改那条分支
- 平台 simai-e2e：提交 bf94a61，只读

【目录和机器】
- 你是在我的 SimAI-Pronoia 文件夹里启动的。所有东西放在它下面新建的子目录 closed-loop 里，下文的命令都在这个子目录里运行。文件夹里原有的东西只看，不改、不删、不移动。绝对不要读写 ~/SimAI，那是我毕业论文专用的。
- 这台电脑 8 核，能用的内存大约 7–8 GB。先用 nproc、free -g、df -h ~ 看实际情况，再定并行数。脚本默认按空闲内存和核数算并行数；要自己定，用 --jobs N。每个小场景约 0.15 GB、2 到 18 秒，每个训练约 0.2 GB、45 到 90 分钟，另占 0.3 GB 磁盘。内存不够时先减并行数，不要关我的程序。

【步骤】每一步通过了才做下一步。
1. 取代码：
   pwd    # 应该以 SimAI-Pronoia 结尾；不是就停下问我
   mkdir -p closed-loop && cd closed-loop
   git clone -b pronoia-closed-loop https://github.com/zy-potato/Pronoia.git
   如果 closed-loop 已经存在，先看里面是什么，不要覆盖，问我。
2. 读 Pronoia/docs/local-experiments.md（实验清单、命令、调参规则）和 Pronoia/docs/design-overview.md（算法）。
3. 编译：
   Pronoia/local/setup.sh
   它会先检查依赖。缺什么就把它列出的安装命令告诉我，等我同意或我自己装，不要自行安装。
   通过标准：最后一行以“== done.”开头，bin/pronoia 和 bin/oscar 都存在。编译要很久，放后台跑，看 build-oscar.log 和 build-pronoia.log。
4. 自检：
   python3 Pronoia/local/bench.py selftest
   通过标准：12 项全部是 same，最后一行说可以开始。只要有一项 DIFF 或 FAIL，就停下，把完整输出和 g++ --version 发给我，不要开始后面的实验。
5. 小场景：
   python3 Pronoia/local/bench.py run incast convergence robust
6. 训练（推荐版），先跑一个种子看时间和内存，再跑全部：
   python3 Pronoia/local/bench.py run train --seeds 1
   python3 Pronoia/local/bench.py run train
7. 调参，见下面的规则：
   python3 Pronoia/local/bench.py run train-tune
8. 消融和敏感性：
   python3 Pronoia/local/bench.py run ablation train-ablation sweep
9. 基线训练：先问我要不要跑。这 25 次只为补“全部集合通信的完成时间”，别的指标已有；如果我从别处拿到了，就跳过。
   python3 Pronoia/local/bench.py run train-base train-oscar-llama
随时可以用 python3 Pronoia/local/bench.py status 看进度，用 python3 Pronoia/local/bench.py table 出表。长的命令用 setsid nohup … > 日志 2>&1 & 放后台。中断后把同一条命令再运行一次就会接着跑，已完成的不重跑。
步骤 5 到 9 的通过标准：status 里每组的完成数等于计划数；没有完成的列出来，看该次运行目录里 raw/stdout.log 的最后几行，把原因告诉我。

【调参规则】
- 可以改的只有 simai/configs/pronoia.conf 里的键，而且只试这几个值：PRONOIA_W 0.125；PRONOIA_D_FRAC 0.1；PRONOIA_N_MIN 6。一次只改一个。脚本的 train-tune 组已经写好，不用改配置文件。
- 用 SEED 1–5 选，用 SEED 6–10 确认，两次方向相同才算数。
- 采用的条件：对同一种子逐个相减，峰值队列降低且 95% 区间不含 0；迭代时间增加不超过 1% 或区间含 0；PFC 是 0。都不满足就保留默认值，不再扩大范围。
- 不改公式、代码结构和基线参数。你认为必须改时，先说明理由，等我决定。
- 最终用哪组参数由我拍板。拍板前不要改 pronoia.conf 里的默认值。

【规矩】
- 不编造数据。没跑的写“没跑”，推测的写“推测”，失败的照实记录。
- 数字写实测值（毫秒、MB、Gb/s），不写成理想值的倍数。每个数字能对应到表文件和运行目录。
- 不为了赶时间减少种子数或截断运行。
- 结果和文档只提交到 Pronoia 仓库的 pronoia-closed-loop 分支：results/local/ 下的表和出图数据，和需要更新的文档。runs/ 不提交。提交前看 git status，推送前先告诉我。
- 不改、不推 pronoia、pronoia-oscar-swift、main、e2-e3-specs 分支，不合并，不开 PR；simai-sender 和 ns-3 仓库不提交任何东西。
- 装系统软件、删除任何数据、改系统设置之前先问我。
- 仓库里的 CLAUDE.md 和 HANDOFF.md 有些内容是写给旧任务的，与这里冲突时以这里为准。

【交回给我】
1. 自检结果，和云端是否完全相同。
2. 每组的结果表，先说结论：Pronoia 比 DCQCN、HPCC、OSCAR 好在哪、差在哪，差多少毫秒或 MB。
3. 调参的结论：选了哪个，或为什么保留默认值，附逐种子的配对差。
4. 没完成或失败的运行，日志在哪里。
5. 你提交的提交号，以及和云端结果不一样的地方。

现在从步骤 1 开始。做完步骤 4 向我汇报一次，再继续。
````
