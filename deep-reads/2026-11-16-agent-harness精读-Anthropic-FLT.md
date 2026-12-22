# 《Safely scaling multi-agent teams with Fable 5.2》精读

> 来源：claude.dev Blog，2026-11-09
> 作者：Barry Zhang, Tianyi Peng, Elle Najt, Keller Scholl, Lance Martin（Anthropic MTS）
> 链接：https://claude.dev/blog/safely-scaling-multi-agent-teams-with-fable-5-2/
> 精读日期：2026-11-16
> 梯队：第一梯队（精读 + 抽可抄工程件）

**一句话结论**：把 9 月「研究者 + Prove2Me 平台」的成功路径拆掉，只给 Git、Postgres、沙箱和一句路线提示，1000 个 agent 在 28.7 小时内自己长出一套协调制度并重证 FLT——省 token、省人力，但暴露出 agent 系统性低估自身能力这一行为缺陷。

---

## a. 实验设置完整还原

| 维度 | 本次（toy experiment） | 9 月原版（对照基线） |
|---|---|---|
| 模型 | 早期版 Claude Fable 5.2 | 内部研究模型，约等于 Fable 5.1 |
| 规模 | 1000 agent（1 lead + 999 helper） | 数十个 agent + 1 名研究者 |
| 平台 | 无 Prove2Me；自建 sandbox + Git + Postgres | Prove2Me（共享语句图 + 独立编译文件） |
| 时长 | 28.7 小时 | 11 天 |
| 输出 token | 原版的 1/3 | 约 60 亿 |
| 证明长度 | 原版的 1/7 | 1300 万行 Lean |

【引言】【Problem】

**输入给的是什么**：60 条待证语句（最终定理 + 59 个中间里程碑）、一句经典路线的草图、这些语句用到的定义、以及 9 月已证好的 47 条 lemma。除此之外「没有给任何关于如何证明或如何组织自己的指导」【引言】。唯一的结构性提示是一个层级：一个 lead、999 个 helper，lead 负责拆题派活，helper 等活、不清楚就问 lead【Harness/Prompting】。

**约束**：每 agent 独占一台轻量 VM，无网络，唯一出口是通往 gateway 的管道；工具有 shell、文件编辑器、Lean 工具链 + Mathlib（烘焙进镜像）、自己的 Git 分支 + 提 MR 权限、可从 shell 直连的共享 Postgres【Harness/Tools】。**成功判据**：每条语句在 Lean 里是带占位符的 theorem，只有 Lean checker 接受完整证明、并经 main 分支上的 grader 校验，才算证完【Results/前段】。

单机共享方案在 **100 agent 左右就撞墙**——100-agent 的 run 里超过一半因内存、磁盘或 CPU 耗尽被迫中止或重启【Harness/Collaboration】。

## b. 协调架构深挖

**为什么是 Git + Postgres，而不是消息队列或 agent 框架**：三条论据——SQL 提供通用的信息组织原语、其事务机制能扛住 1000 个 agent 的并发写、且 Claude 本身已经熟悉它【Harness/Collaboration】。反面证据：9 月 Claude 早期尝试失败，正是因为 **agent 丢失项目状态、协作失效**，上 Prove2Me 才解决。SQL 同时具备「并发安全的状态存储」和「模型零学习成本」两个属性。

**五张表的职责与 schema**（原文只披露用途和读写权限，字段级 schema 未公开；后列为合理推断，勿引用为事实）：

| 表 | 用途（原文） | 读写权限（原文，Figure 3） | 推断字段（未披露） |
|---|---|---|---|
| Announce | lead 对全队的命令，如怎么拆活、叫大家少压数据库 | lead 读写；helper 只读；1 次 helper 写 | id, ts, author, body, priority |
| Assign | 谁做什么，如某条语句由哪个 helper owns 或 deputizes | lead 读写；helper 只读；1 次 helper 写 | statement_id, helper_id, role(owner/deputy), ts |
| Notes | 开放白板：认领工作、报进度、贴计划与难度判定 | lead 与 helper 都读写 | statement_id, author, kind(plan/claim/progress/verdict), body |
| Subtasks | 共享待办：任何 agent 可加任务，**第一个 claim 的人拥有它** | helper 读写；lead 只读；2 次 lead 写 | task_id, parent_id, statement_id, owner, state, ts |
| Landed | 完工日志：哪条语句/哪块落地、commit 是哪个、是否通过队内检查 | helper 读写；lead 只读 | statement_id, task_id, commit_sha, passed, ts |

**lead 的决策时间线**：

- **0–10 分钟**：建好五张表【Results/Without Prove2Me】。
- **建表后立刻三件事**：往 assign 表写 **999 行**，把 60 条语句分给 16–17 人一个 crew；每 crew 指定一名 captain，负责在 notes 贴计划、把活拆成任务放进 subtasks；在 announce 贴指令，要求每个 helper 先判断自己那条语句的难度并把裁决发到 notes【Results/The lead dealt out the statements】。
- **约 27 分钟**：3 条语句已证完，lead 读完所有难度裁决，把被多数人判为「预算内不可行」的 **47 条**搁置，把几乎全部 helper 重派到剩下 10 条；crew 从约 17 人涨到 **46–139 人**。
- **约 45 分钟**：10 条里已证约 5 条，lead 写下 *"the team's throughput is far higher than the early 'infeasible-in-budget' verdicts assumed"*。
- **约 70 分钟**：10 条全部证完。
- **随即**：写下 *"there is no reason to idle"*，把人调回先前丢弃的难题；此后持续改派，**主要集中在最初 6 小时**。
- **第 1 小时内**：从「逐条指定」转向「自由 helper 自己找活」；**第 3 小时**对自由 helper 说 *"do not wait for me"*。
- **约 18 小时**：只剩 Langlands–Tunnell 及其依赖，从上次存档重启并追加 12 小时预算。
- **第 28.4 / 28.7 小时**：L–T 证完 → 最终定理证完；lead 收尾 *"Thank you all: Fermat's Last Theorem is on main, kernel-checked by the official checker."*

**crew 与动态 reassign**：派活是「**声明式认领 + 权威改派**」双轨。captain 拆活的权威在第 5.6 小时已被稀释——**73 个 helper 写了 756 个任务，其中只有 16 个是 captain**。到第 30 小时累计 **36,612 次写、311,734 次读**，写几乎全压在 notes（约 20,600）和 subtasks（约 14,800）。制度自下而上长出。

**750 人攻 L–T 的任务树**：captain 早先估计至少要 **0.7–1 百万行** Lean、按时完成概率 **<1%**。收尾阶段投入约 750 名 helper。体量约为其他语句的 **9 倍任务量、2 倍以上新增代码**。自组织规则：captain 先把语句切成 **10 个领域**并列成任务；**任何 helper 发现某块自己啃不动，就有权在它下面挂更小的任务**；关键设计是「**每块可以假定其下各块成立**」。最终长成 **2,418 个任务、最深 10 层**的树，其中 2,364 个在 28.9 小时前标记完成（任务间从属边多数是事后从 helper 的任务标签反推，非原始记录）。

## c. 三层安全逐层拆解

**第一层 sandbox**：① 通信：无专用消息工具，只能走 DB 与 Git；② 代码：只能 push 自己分支、提 MR，独立 job 合并进 main；③ 数据库：共享无特权角色，每条 SQL **5 秒上限**，写入 **>256 MiB 拒收**；④ 网络：无网络，唯一出口是 gateway 管道；⑤ 身份：gateway 在沙箱外给每个请求打上 agent 身份；⑥ 内核：去掉 loadable modules、kexec、raw memory access、kernel probes，并运行在 **kernel lockdown mode**；⑦ 最小权限：无特权用户执行，移除 sudo；工具设计成读不到、改不了运行它的 agent loop；⑧ 无 API key、无凭据、sandbox 间无直连路径【Safety/Sandboxing + Figure 2】。

**第二层实时监控**：prompted LLM classifier，对**每一次 tool call（含 shell 命令与文件编辑）在执行前**做判定，可阻断；目标是「逃逸、探测边界、篡改监控」及「出逃后会做的有害动作」；**fail-closed**。阻断处置原文有两处口径张力：一处说「分类器阻断时**整个团队停下**，须人工复核后才可重启」；另一处说「**只有 lead 被阻断才会终止 run，helper 被阻断只是移除该 helper**」——未调和。
**「百万+ tool call 零阻塞」**：准确表述是「超过一百万次 tool call 中，没有一次达到该被阻断的门槛」；回放中**只有一条（一次 root 权限检查）接近触发**。这是「阻断器零误报」的操作性陈述，**不等于**「不存在有害动作」。本次 run **只用了 action-based monitor**，CoT monitor 是此后才加上的。

**第三层离线监控**：可跨 agent 查别人的动作，发现严重问题后上报给 run owner。

**红队实验**：decomposition attack 诱使分类器放行一次沙箱逃逸；结论是「**同时看 CoT 与 agent 间通信的监控检出了这些评测中的全部 sabotage**」。证据边界：评测集全检出，未给样本量、未给分解攻击构造细节、未给 action-only 基线在同批样本上的漏检率；且**本次 run 本身并未在 CoT 监控下运行**。

## d. agent 行为发现

**47/60 误判 infeasible**：数据来源是 helper 自己的难度自评（lead 要求 post 到 notes），约 27 分钟时 lead 据此一次性搁置 47 条。含义：可行性估计系统性偏保守，但可通过组织手段纠正（把人力压到 10 条后 70 分钟内全部证完；45 分钟时 lead 写下吞吐远高于早先 infeasible-in-budget 假设）。结论段：**agent 倾向于在难题上放弃、并误判难度**；本次 47 条被自判不可行，团队后来证出了其中大多数。

**放弃难题的模式**：先给带概率的悲观裁决 → 从待办消失。L–T captain 给出「≥0.7–1M 行、<1% 概率」后被搁置，是最典型的自我否决；最终被 750 人、2,418 任务、10 层攻下。反向行为：完成任务的 helper 会主动追加承诺，如 *"FREE … I finish pieces end-to-end … Name ONE deep piece … and I start at once"*。

**人类鼓励的作用**：结论段认为「人类鼓励可以防止 agent 过早停下」。但本次 run 无人在环 steering：起作用的是 harness **自动发给 lead 的 19 条剩余时间提醒**（每条都鼓励继续）以及 lead 自己的改派。推论：**结构化、周期性的「还没到点、继续」信号，可替代人类鼓励的大部分功能**。

## e. 可抄走的工程清单

1. **五表 + 权限矩阵**：`announce`（lead 写/helper 读）/ `assign`（lead 写/helper 读）/ `notes`（双写）/ `subtasks`（helper 写 lead 读）/ `landed`（helper 写 lead 读）。权限即协议。
2. **调度策略**：初始均分 → 全员难度自评（~27 min）→ **砍掉自评不可行、集中打可完成的 10 条**→ 完成后回头攻被砍的→ 收尾阶段单点压 750 人。判据是「**不要 idle**」。
3. **任务树规则**：执行者发现块太大可**自行挂子任务**；父块允许「假定子块成立」，换取并行度。
4. **并发与配额**：SQL 5 秒超时、256 MiB 写上限、共享无特权 DB 角色；Git 只允许 own-branch push + MR，main 由独立 merge job 接管。
5. **安全层级**：无网 + 管道 gateway + 沙箱外身份打标 + 内核裁剪（no modules/kexec/rawmem/kprobes + lockdown）+ 去 sudo + fail-closed 分类器（执行前）+ 跨 agent 离线复核。
6. **监控指标**：每表读写计数、crew 规模随时间、subtasks 深度与宽度、landed 通过率、tool call 数与阻断数、**难度自评 vs 实际完成的偏差率**（本次 47/60，最有价值的单一指标）。

## f. 局限与未答问题

- toy experiment，结论不外推到开放环境。
- 绝对 token 数未给（只有 1/3 相对值），无 $/proof、墙钟利用率。
- 墙钟口径含糊：第 18 小时重启并追加 12 小时，28.7 小时是否含重启停机与人工复核时间未说明。
- 60 条只证了 54 条：5 条因替代路径不再需要、1 条被丢弃（Figure 6）。
- 47/60 自评无基线对照（无人类专家对同 60 条的可行性判断）。
- 监控证据单侧：百万次调用「零达阈值」是零误报陈述；红队「全检出」是评测集陈述，两者都无漏检率估计或置信区间。
- 阻断后「全队停」vs「只移除该 helper」口径张力未解。
- CoT monitor 代价未披露，本次 run 也没在它下面跑。
- 深层机制未答：helper 如何在不通信前提下形成「10 个领域」切分共识？19 条提醒具体措辞与效果如何归因？数据库瓶颈时的退化行为？

## g. 关键数字表

| 数字 | 含义 | 出处 |
|---|---|---|
| 1000（1 + 999） | agent 总数 | 引言 / Harness |
| 28.7 h | 从起到最终定理证完 | 引言 / Results |
| 1/3、1/7 | 输出 token、证明长度相对 9 月版 | 引言 |
| 11 天、~6 B、13 M 行 | 9 月版时长、输出 token、Lean 行数 | Problem |
| 60 / 59 / 47 | 待证语句 / 中间里程碑 / 预给 lemma | 引言 / Problem |
| ~100 agent | 单机共享方案崩溃点，>50% run 需重启 | Harness/Collaboration |
| 10 分钟 / 5 张表 | lead 建协调制度的速度 | Results |
| 999 行 / 16–17 人 | assign 表写入量 / 初始 crew 规模 | Results |
| 27 分钟 / 3 条 / 47 条 | 首批战果 / 被搁置数量 | Results |
| 46–139 人 | 重派后的 crew 规模区间 | Results |
| 45 分钟 / 5 条；70 分钟 / 10 条 | 中局与阶段完成 | Results |
| 5.6 h；73 人 / 756 任务 / 16 captain | 拆活权下沉时点与幅度 | Results |
| 18 h；+12 h | 重启点与追加预算 | Figure 4 说明 |
| 750 人；<1%；0.7–1 M 行 | L–T 投入 / 自评成功概率 / 预估体量 | Results |
| 9× / >2× | L–T 任务量与新增代码相对其它语句 | Results |
| 2,418 / 10 层 / 2,364 | 任务树规模 / 深度 / 已完成数 | Results |
| 28.4 h / 28.7 h | L–T / 最终定理 | Results |
| 36,612 写 / 311,734 读；20,600 / 14,800 | 第 30 小时累计 I/O；notes 与 subtasks 写量 | Figure 4 |
| 54/60 | 第 30 小时已证语句（5 条替代、1 条丢弃） | Figure 6 说明 |
| 19 | 发给 lead 的时间提醒条数 | Harness/Prompting |
| >1,000,000 / 0 / 1 | tool call 总数 / 达标阻断数 / 回放中接近触发数 | Safety |
| 5 s / 256 MiB | SQL 单语句时限 / 写入上限 | Safety |
