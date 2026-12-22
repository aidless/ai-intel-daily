# 《You don't need long context》精读

> 来源：arXiv:2611.05306v1 [cs.AI]，2026-11-03，NVIDIA（"Project Moonshot: Local Frontier Intelligence"），正文 6 节 + 附录 A–G，17 张表 8 张图
> 作者：Peter Belcak, Saurav Muralidharan, Jindong Jiang, Yonggan Fu, Wonmin Byeon, Hanrong Ye, Ryan Angilly, Ali Taghibakhshi, Shih-Yang Liu, Siru Ouyang, Greg Heinrich, Pavlo Molchanov（HTML 计 12 人）
> 链接：https://arxiv.org/abs/2611.05306 · https://arxiv.org/html/2611.05306v1
> 精读日期：2026-11-16
> 梯队：第一梯队（必读 + 动手验证）

**一句话结论**：论文要否定的是"长上下文是长程 agent 的必要条件"这一标准论据，并没有主张"上下文永远短就好"——在 2 个前沿闭源模型上，把上下文压到 16K–50K 量级几乎不掉精度（§2.1、§3、§4），但压缩本身会破坏 prompt-cache 复用，"省 context"与"省 nominal 账单"是两笔账（Table 3–6、附录 B）。

---

## a. 论点-证据链：短上下文≈无损，靠什么撑起来

**口径先行**（§2.1）：短上下文定义为约 **16K–50K tokens**，长上下文为约 **256K 以上**。所有实验都以"总上下文上限 / compaction 阈值"这对数字来标识配置，例如 16K/12K 表示会话总长封顶 16K、到 12K 就触发 compaction；基线为 FHA（全历史累积），另设 SAC（每 action 一个会话，§2.4.1、Figure 3）。

**任务集**（§2.2）：长程 6 个——SWE-bench Verified（500 任务）、SWE-bench Multilingual（300 任务/9 语言）、Terminal-Bench 2.1（89 任务）、FRAMES（824 多跳问题）、τ²-bench（184 golden）、BFCLv3（200 长上下文多轮 episode）；长输入 7 个——LongBench v2（503 题）、LOONG（1600 题）、AA-LCR（100 题，平均输入约 100K token）、NIAH（125 实例，16K–约 500K）、RULER（13 任务）、Counting-Stars（192 题）、BABILong（550 题）。

**模型**（§2.3）：闭源 Claude Opus 4.5 与 GPT 5.6 Sol；本地开源/可下载 5 个——Qwen 3.6 27B、Qwen 3 Coder Next（80B 总/3B 激活）、Gemma 4 31B、Step 3.7 Flash（198B A11B）、MiniMax M2.7（230B 总/10B 激活）。

**统计口径**：报 accuracy 的绝对值与相对基线的 ppt 差；上下文报 total length（各子会话最终长度之和）与 peak length（单会话最大）的 mean/median/max（§2.4.1）；重复测量差异 ≤2%（§2.5）。

**主结果**（§3、Figure 5）：Opus 4.5 在 22 个阈值配置上相对变化 **−3.7 ~ +5.6 ppt**，GPT 5.6 Sol **−3.3 ~ +4.4 ppt**，任一模型不超过 5 个配置掉 >2 ppt。成本节省（estimated optimized retail cost）Opus **2.2×–8.8×**、GPT **2.4×–5.0×**。§3 并明确检查了"重做旧工作导致总 token 暴涨、抹掉节省"这一病理，未出现。

**长输入反而更好**（§4、Table 11–17）：Opus 变化 **−0.4 ~ +40.0 ppt**，GPT **+1.0 ~ +30.9 ppt**；成本节省 Opus **6.5×–54.6×**、GPT **4.4×–233.3×**。极端例子：AA-LCR 16K/12K 下 Opus 65.0→**84.0**（+19 ppt，Table 13）；BABILong 67.1→**92.0**（+24.9 ppt，Table 17）；NIAH 在 48K/36K 双双到 **100.0**（Table 14）。

**论点最锋利处**（§3.1，Table 2）：SWE-bench Verified 上 Opus 用 SAC（每 action 一个 context）得 **70.2**，基线 FHA 70.0，最优 EoCC 74.8；Terminal-Bench 2.1 上 SAC **51.8** vs 基线 47.2——`"LLM performance does not collapse ... even when taking at most one action per context"`（摘要）。SAC 的中位 peak 只有 **7–9K**，最大从 130–200K 压到 **15–37K**（Table 2）。

---

## b. compaction 的失效边界：Qwen 3 Coder Next 53.0%→3.6%

**完整数字**（Table 9，SWE-bench Verified，500 实例，四列=baseline / 48K-40K / 32K-24K / 16K-12K）：

- Qwen 3 Coder Next：**53.0 / 49.2 / 40.4 / 3.6** —— 最紧一档直接崩到 3.6%（相对基线 −49.4 ppt）。
- 同表其余四个：Qwen 3.6 27B **68.6/69.4/68.2/65.0**；MiniMax M2.7 **72.6/73.0/73.2/67.8**；Gemma 4 31B **65.2/65.0/65.8/58.0**；Step 3.7 Flash **70.0/66.8/64.6/56.6**。

**所以"其他模型是否同样崩"的答案是：崩，但没崩到底。** §D 明确写"**每个模型在最紧设置下都掉分**"，只是量级分三档：Qwen 3.6 27B 与 MiniMax M2.7 稳健（−3.6 / −4.8 ppt），Gemma 4 31B 与 Step 3.7 Flash 次之（−7.2 / −13.4 ppt），Qwen 3 Coder Next 是异常值。

**作者的解释**（§D）原文：`"mostly because its verbose trajectories leave too little room for useful progress between compactions"` —— 即它单步输出特别啰嗦，固定预算下每轮 compaction 之间几乎没有留给"有效进展"的空间，工作被反复挤掉。这是**轨迹冗长 × 压缩预算固定**的交互效应，不是该模型不理解任务。

**关键反证**（Table 10，Terminal-Bench 2.1，89 任务）：同一个 Qwen 3 Coder Next 在 16K/12K 下是 **29.2 → 30.3**，不掉反升。说明崩塌不是模型固有缺陷，而是**任务形状 × 阈值**的联合条件——SWE-bench 的长轨迹 + 16K 上限才触发。

**补救**：§D **没有给出任何补救**，只留一句"即便未做显式 compaction post-training 的中小型模型在短窗口下仍有实用价值"。论文的隐含补救在 §3.1 与附录 E：把"查历史"降级成"读文件"——harness 保留每条消息并提供选择性读取工具（`grep`/`sed`/`awk`、doc-read 默认 6000 字符、硬上限 8000），从而使 §4 那类长输入任务几乎稳赚。

**安全组合（从表里读出来的）**：
- 最安全：**24K/18K** 附近的 Opus（SWE-V 74.8、Terminal-Bench 52.8 均为全网格最高点，Table 2/3/5）；GPT 在 **48K/36K**（88.8、88.8）。
- 中等安全：Qwen 3.6 27B 与 MiniMax M2.7 在 16K/12K；Gemma 4 31B 在 32K/24K（65.8）。
- 危险：Qwen 3 Coder Next + SWE-bench 型长轨迹 + ≤16K；Step 3.7 Flash + ≤24K（Terminal-Bench 41.6→28.1，Table 10）。

---

## c. prompt-cache 经济学：省 context ≠ 省钱

论文没有单独测 cache 命中率，只用 token 三元组 + 两套价格暴露账本（Table 3–6、附录 B 式 1–4）：

- 式(3)：`C_input = C_out/5`、`C_cached = C_input/10`；式(4)：`EORC = I·C_input + H·C_cached + O·C_output`。
- 式(1)：`r_M = C_out(16K)/C_out(256K) = T(256K)/T(16K)` = GLM 5.2 **0.2772**、Kimi K2.6 **0.1777**、Qwen 3 Coder Next **0.1439**，取整均值 **r = 0.20**；式(2) 在标准价与 16K 处 0.20 倍之间线性插值。零售价：Opus **$5/$0.50/$25** 每百万（new/cached/output），GPT **$4/$0.40/$20**（2026-09-29 官方价，附录 B）。

**机制**：compaction 每次触发都改写会话前缀，历史 cache 条目作废，下一次请求几乎全量重算 input。表现就是 Table 3 里 cached token 单调下降、new input token 单调上升——Opus 在 SWE-bench Verified 上 cached **420.0 → 127.3 M**（−70%），new input **20.0 → 28.3 M**（+42%），compactions 从 0 升到 mean **2.1** / max **32**。

**量化账**：

| 基准 | 模型 | nominal 基线→最紧 | est. optimized |
|---|---|---|---|
| SWE-bench Verified（Table 3） | GPT 5.6 Sol | $167.68 → **$203.12（+21%）** | $167.68 → $40.62 |
| SWE-bench Multilingual（Table 4） | GPT 5.6 Sol | $88.08 → **$124.20（+41%）** | → $24.84 |
| FRAMES（Table 6、§C） | GPT 5.6 Sol | $206.64 → **$248.84–$271.68（+20%–31%）** | 降 3.8× |
| LOONG（Table 12） | Opus 4.5 | $1367.50 → $534.05 | → $181.11 |

**只有把"后置 token 更贵"这个非线性计价（Figure 1：GLM 5.2 3.6×、Kimi K2.6 5.6×、Qwen 3 Coder Next 7×，256K vs 16K 每生成 token 成本比）折进成本模型，节省才成立**；按厂商 nominal 牌价结算，GPT 在三个基准上是**亏的**。附录 B 的 r=0.20 是从 3 个开源模型的吞吐实测外推到闭源零售价，不是账单实测——这是全文最脆的一环。

---

## d. 每 action 一个 context：设置细节与 handoff 要素

**SAC 定义**（§2.4.1）：`"at most one action per context"` —— 每次推理会话只做一个 action，会话只携带语义状态（system prompt + task + 上一轮的 handoff 记录），不含历史消息。实测：Opus SWE-V 70.2 / peak 8K（median）/16K（max）；GPT SWE-V 82.4 / 7/15；GPT Terminal-Bench 84.3（75/89 题）。GPT 相对 FHA 掉 **2.0 / 3.3 ppt**，Opus 基本持平（Table 2）。

**handoff 记录要素的原文出处**是**附录 G.1**（mini-swe-agent v2.4 的 compaction prompt，阈值触发后作为 user message 注入）。原文：`"Stop work. Write only a concise handoff recap; do not run commands or call tools. The conversation will reset to the system prompt, task, and this recap."` 然后六项：

1. **Objective** —— `"one line describing the required result"`（对应"原始需求"）。
2. **Established facts** —— `"exact paths, relevant symbols or commands, observed values, and important errors/output. Separate observations from unverified ideas."`（对应"已确认发现"，且强制分离观测与猜测）。
3. **Applied changes** —— `"each changed/created file, what changed, and whether verified"`（对应"当前改动"）。
4. **Verification** —— `"exact checks run, outcomes, failures, obstacles, and workarounds"`。
5. **Dead ends** —— `"failed approaches that should not be repeated"`（对应"失败方法及原因"）。
6. **Remaining plan** —— `"outstanding subgoals, in execution order; the immediate next command or edit; and the condition for completion"`（对应"待测项"）。

附加句：`"If needed output was truncated, give a narrow command to retrieve it."`

**附录 G.2** 的 mini-agent 版本另有四条，并加一句硬约束：`"Do not invent observations or repeat the full task or document manifest."` 模板变量表在 **Table 6**。

**附录 A**：否定"把 compaction 当 summarization 的特例"——摘要给所有事实等权、易过度强调重复片段；最保精度的是 `"carefully cherry-picked briefs for further execution"`，必须含 (1) 输入任务的逐字或近逐字副本；(2) 当前 occupation / intentions / planned next steps；(3) 与未来执行相关的全部工件，其中 (3a) 由输入任务拆出的 plan、(3b) 完成判定 requirements 清单 + 指向信息/工件的指针。

---

## e. SSSM：定义、动机、缺什么

**定义**（§5.1，五步循环）：(1) 用自然语言描述对话状态；(2) 就下一步动作或任务本身推理；(3) 执行动作；(4) 记录结果；(5) 用"推理结论 + 动作决策 + 动作结果"更新这段语言状态，使**另一个 SSSM 推理实例**能接手把任务推进到完成。

**与 SSM 的区别**：SSM 在 token 生成之间维护黑箱神经状态；SSSM 维护的是**可解释的自然语言**状态，故称 *semantic*。

**动机**：token 效率——Figure 1 的 3.6×/5.6×/7× 成本差；作者还 `"surmise"` 训练更省数据；并断言 `"we see no reason why SSSMs could not match the performance of full-history-accumulating models"`。

**距实用缺什么**：**没有训练方法、没有数据配比、没有一次 SSSM 专属评测**。全文的 SAC 实验是"用现有模型 + harness 模拟 SSSM 的外壳"，不是训练出来的 SSSM。§5.1 只把它列为 concept / outline。

---

## f. 局限与未答问题

**作者自认**（§6）：`"Our evidence does not rule out the existence of tasks for which long context is beneficial, nor does it prove that every possible task can be solved with short context."`

**读出来的**：
1. **闭源结论只有 2 个模型**，且都是当期最强档；开源 5 个里 3 个在最紧设置掉 5–14 ppt——标题的普适性被高估。
2. **成本结论依赖外推模型**（附录 B 的 r=0.20），nominal 牌价下 GPT 三个基准反而涨 20%–41%。
3. **NIAH 100%、Counting-Stars 99.7% 被词面重叠解释**（§4 自认），合成基准证据强度被削弱。
4. **统计薄弱**：单次运行，未报 pass@k、方差、温度/seed。
5. **场景覆盖窄**：全是 autonomous SWE / 单 agent 工具调用，未测多 agent、并行工具调用、人在回路。
6. **prompt-cache 只间接观测**：没有"命中率 vs compaction 频率"的直接测量。
7. **BFCLv3 上 GPT 只有 39.5% 基线**（Table 7），低绝对值基准上的 ±0.5 ppt 变化几乎不可解读。

---

## g. 关键数字表

| 维度 | 模型 / 配置 | 数字 | 出处 |
|---|---|---|---|
| 后置 token 成本差 | GLM 5.2 / Kimi K2.6 / Qwen 3 Coder Next（256K vs 16K） | **3.6× / 5.6× / 7×** | Figure 1、Figure 4、§1 |
| 本地延迟 | DGX Spark 128GB（≈109GB 可服务） | inter-token latency **≈2×** | Figure 2、§1 |
| 长程总体 | Opus 4.5 / GPT 5.6 Sol | **−3.7~+5.6** / **−3.3~+4.4** ppt | §3、Figure 5 |
| 长程成本节省 | Opus / GPT | **2.2×–8.8×** / **2.4×–5.0×** | §3 |
| 长输入总体 | Opus / GPT | **−0.4~+40.0** / **+1.0~+30.9** ppt | §4 |
| 长输入成本节省 | Opus / GPT | **6.5×–54.6×** / **4.4×–233.3×** | §4 |
| SAC | Opus SWE-V / GPT SWE-V | **70.2**（peak 8/16K）/ **82.4**（7/15K） | Table 2、§5 |
| SAC | Opus TB2.1 / GPT TB2.1 | **51.8**（9/19K）/ **84.3**（75/89 题） | Table 2 |
| 最优 EoCC | Opus SWE-V 24K/18K | **74.8**，peak 19/22K | Table 2 |
| 崩塌 | Qwen 3 Coder Next SWE-V | **53.0→3.6** | Table 9、§D |
| 崩塌反例 | Qwen 3 Coder Next TB2.1 | **29.2→30.3** | Table 10 |
| 稳健开源 | Qwen 3.6 27B / MiniMax M2.7（SWE-V） | **68.6→65.0** / **72.6→67.8** | Table 9 |
| cache 破坏 | Opus SWE-V cached / new input | **420.0→127.3 M** / **20.0→28.3 M** | Table 3 |
| nominal 反涨 | GPT SWE-V / Multilingual / FRAMES | **$167.68→$203.12** / **$88.08→$124.20** / **$206.64→$271.68** | Table 3/4/6 |
| 长输入增益 | Opus AA-LCR / BABILong / NIAH | **65.0→84.0** / **67.1→92.0** / **60.0→100.0** | Table 13/17/14 |
| 外推参数 | r = C_out(16K)/C_out(256K) | **0.2772 / 0.1777 / 0.1439**，均值 **0.20** | 附录 B 式(1) |
| 牌价 | Opus / GPT（new·cached·output 每 M） | **$5/$0.50/$25** / **$4/$0.40/$20** | 附录 B |

---

## h. 移植到自己 harness 的最小步骤

1. **先把账算对，再谈省钱**：实现式(1)–(4)——按窗口长度给 output 单价非线性加权（默认 r=0.20 插值），input=cached 的 10×。用 EORC 而不是 token 数做决策变量；同时保留 nominal 牌价列作为告警。
2. **两种 regime 都要有，默认别用 FHA**：保留 FHA 作对照，主路径用 EoCC，起手 32K/24K 或 24K/18K；弱模型或长轨迹模型抬到 48K/36K。
3. **加一档 SAC 作为上限探针**：每 action 一个 context，只带 task + 上一轮 handoff。若 SAC 掉 ≤3 ppt，说明任务对历史不敏感，可直接省到 7–9K peak。
4. **handoff 提示词直接抄附录 G.1 的六项**（Objective / Established facts / Applied changes / Verification / Dead ends / Remaining plan），并保留两条硬约束：分离观测与猜测；截断输出给窄查询命令而非重述。
5. **compaction 不做摘要，做"精选简报"**（附录 A）：必含原任务的近逐字副本、当前意图与下一步、由任务拆出的 plan、完成判定 requirements 清单、指向文件的指针。
6. **给"查历史"开二等通道**：全程保留每条消息，提供 grep/sed/awk 与受限 doc-read（默认 6000 字符、硬上限 8000）。
7. **必须挂的哨兵**：per-task compactions（mean/median/max）、cached token 占比、new input 增长、accuracy 相对基线 ppt。Qwen 3 Coder Next 型的崩塌特征是"compaction 次数上升 + accuracy 骤然归零"，max compactions 异常时直接熔断回 FALLBACK（抬阈值）。
8. **别在弱模型上照搬结论**：若目标是 ≤32B 或激进量化本地模型，先把 16K/12K 当假设而非默认——Table 9/10 显示它们掉 7–14 ppt。

**边界**：`"there is a difference between information that needs to be a part of model context and information that could, in principle, be retrieved selectively on a 'need-to-know basis'"`（§3.1）——短上下文的可行性建立在"可选择性检索"这个前提上，前提不存在时，短上下文就是纯损失。
