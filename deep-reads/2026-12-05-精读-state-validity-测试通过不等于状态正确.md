---
title: "State Validity：测试通过不等于状态正确"
source_arxiv: "2612.05893"
source_url: "https://arxiv.org/abs/2612.05893"
published: 2026-12-03
read_date: 2026-12-05
verification: "A（读全文 html，逐条核过 Table 1/2/3/4 与 §3–§7）"
---

# 2026-12-05 精读：State Validity（诊断 agent 生成代码的状态有效性）

## 来源

- 论文：*Diagnosing State Validity in Agent-Generated Code*，arXiv **2612.05893**，2026-12-03 提交（cs.SE，ECCV/NeurIPS 风格的双栏 12 页正文 + 附录）。
- 链接：https://arxiv.org/abs/2612.05893 ｜代码与隐藏测试：https://github.com/invisible-tech/state-validity
- 证据等级：**A**。全文（含 4 张表、Figure 2–4、附录 A/B/C）已读，所引数字均来自表格或正文原句。
- 一句话定位：它把「**通过了全部隐藏测试**」这条业界事实标准，用 15 个满分的 coding agent 程序当场证伪，并给出「为什么测试放过了它们」的机制与五条可抄的修复判据。

## 链接

- 论文 abs：https://arxiv.org/abs/2612.05893
- 对照组用的 harness：mini-swe-agent v2.4.6（论文 §3.3 注明 agent 跑在其上，Python 3.12，archive 任务 60 分钟、诊断任务 45 分钟，每个隐藏测试 30s 超时）

## 一句话结论

**在这套 benchmark 上，「通过全部隐藏测试 + 拿满 verifier reward」与「实现正确」之间没有蕴含关系：15 个被 verifier 全票接受的程序，15 个都能被构造出有效输入使其答错；根因是测试套件从未到达程序自己声明的规模边界（12/15 有 size-triggered 限制，其中 8 个的隐藏测试根本没触发该分支），而缺陷正好长在被丢弃的那部分状态里。**

## 关键证据与数字

### 1. 样本与判定口径（§3）

| 项 | 数字 |
|---|---|
| agent 程序 | **15 个**，6 个不同游戏 |
| 任务 | **7 个精确优化任务**（4 archive + 3 诊断） |
| 通过情况 | **全部通过全部隐藏测试，全部拿满 verifier reward** |
| 隐藏测试数 | 每任务 **15 个**（Paired Belt 为 **101 个**） |
| 任务分布 | Ember and Fuse 5、Survey Line 3、Twin Echo 2、The Mysterious Land 2、其余各 1 |
| 来源分布 | **9/15 来自 archive 任务**（题面未给状态说明），这 9 个贡献了 11 个恢复性修改中的 **8 个** |

错误由**独立于 reference** 的证据确立，三种判据：手写证明、小域穷举 oracle、由题面写出的 simulator 复算 permitted plan。这一点很重要——不是拿 reference 判 reference（论文自己后来也发现 reference 有错，见第 5 节）。

### 2. 缺陷定位（RQ1，Table 1/2）

- **8 个有具体状态缺陷**：6 个有定位性修改（改一处 retention 或 transition 即恢复）；2 个展示了 merged/omitted history 的后果但没有恢复性修改。
- **5 个**从 approximate fallback 切回自身的 exact 分支即正确 —— 即缺陷在 fallback 内部，没定位到具体行。
- **1 个**（Swap Values）只在 fallback 激活时错，且所有测试过的修改都不对。
- **1 个**（ZuFaWR3）**完全未定位**：既在 exact 分支也在 fallback 上表现不足，所有测试的修改都无效。
- **没有任何修改能建立全局正确**（原文：no modification establishes global correctness）。

### 3. 为什么测试放行（RQ2，§5）—— 这是最值钱的机制

| 机制 | 数字 |
|---|---|
| 有 size-triggered restriction 的程序 | **12/15** |
| 其中隐藏测试**从未激活**该分支 | **8 个** |
| 执行了限制但仍输出期望值 | **4 个** |
| statement coverage 区间 | **53%–88%** |
| 自带 syntactic coverage flag 报警 | **0**（对 6 个有状态缺陷的程序一个都没报） |

三个可复算的边界反例：

- **Genetic Research**：cap = **4,096 trait mask（2^12）**；隐藏测试最多只用 **12 traits** → 分不出 4,096 与 12。frontier（被丢弃的历史）从未被测。
- **The Mysterious Land**：准入阈值 **4,000,000 状态**；隐藏测试最多 **2^14 = 16,384 状态** → 比阈值小两个数量级。程序的 efficient path 永远在跑，slow-but-correct fallback 永远不跑。
- **Ember and Fuse**：fallback 阈值 **≥200,000**；最大隐藏测试 (N,S)=**120**。

### 4. 具体的「接近但错」反例（附录 B）

| 程序 | 有效输入 | 输出 | 正确值 | 机制 |
|---|---|---|---|---|
| Twin Echo cap-200 | 200 histories | **1,002**（最优） | 1,002 | cap 恰好够 |
| Twin Echo cap-200 | **201 histories** | **1,001** | 1,002 | cap 丢掉唯一能接到高价值终点的历史（去掉 cap 在该 witness 上恢复；cap-lifted 副本只过 13/15，另 2 个超时） |
| Ember and Fuse R6DG7sj | >300,000 subsets | **44,079** | **39,375**（穷举最优） | 切 beam search + local search，**stale index** 让 update 把必需 10 模块扩成 15；加 guard 恢复 |
| Survey Line 6DNda5T | 大输入 | **11,003,014** | **12,001,014**（permitted plan） | beam 保留 6,000 |
| Swap Values | 1,800 起点中 166 个 | **31,339** | **31,383** | 预算只覆盖 166 个起点 |

这五个都是「**在边界上退化成近似**」而不是「写错逻辑」，说明缺陷是**设计的有意取舍在无测试处失效**，不是手误。

### 5. 规模性复核与「谁来判」（RQ3/RQ4）

- 8 个诊断任务上共 **92 个程序**（其中 52 个原本 accepted）；统一复查协议（hidden → seeded → random R≤150 → fixed witness）**证伪 6 个、未证伪 46 个**（"未证伪" ≠ 正确，另有 5 个 early stop、35 个不可证伪）。
- **程序自带的 checker 也没用**：36 个 run 的 checker 在 Distances / Twin Echo / Max Or Min 上恢复出 **158 个 literal 实例（57 unique）**，其中 43 个可评估 —— **没有一个能区分 exact 与 insufficient-abstraction 两个值**。原因是 checker 与主程序共用同一套错误抽象。
- **LLM judge 几乎全票通过错误程序**：3 个 judge、62/120 个 rubric 项；对 9/10 个错误程序判「实现的状态是否匹配意图状态」均分 **1.00**（10 分制），365 个未验证正确的 archive 程序均分 **0.99**。**唯一一次指出 Genetic Research 的 frontier 截断被多数票否决**。
- **reference 自己也不干净**：Genetic Research 的 reference 在 300 个随机小实例上对 brute force 错 **41 个**（而被接受的程序 300/300 全对）；Twin Echo reference 在 6 个 N=10^5 输入中 **5 个无输出**；Twin Maturity reference 在 279 个输入中 **129 个 abort/耗尽内存**；原 30s 限制下重放 92 个程序，**7 个改判**（其中 6 个是 accepted 变 rejected）。

## 可抄要点

1. **跑评测之前先把 statement 定死**。歧义会让你同时犯两种错误：奖励错误实现、拒绝正确实现。判据：statement 里每个性能界/输入规模/退化行为都有明文；隐藏测试能构造出触发它们的输入。
2. **校验 reference，而不是信任 reference**。用独立小域 oracle + 在 stated maximum 上计时。本次实测：reference 在 300 个随机小实例上错 41 个，这就是「reference 不是真值」的直接证据。
3. **让套件够到 restriction**。凡程序声明了 size limit / 预算 / fallback 阈值，就必须有 **≥该阈值** 的测试用例，否则你测的是 fallback 永不被执行的那条路径。附带教训：**自带的 syntactic coverage flag 对 6 个错误程序零报警**——覆盖率数字不能替代边界测试。
4. **测「被丢弃的信息以后会不会有用」**。方法：构造一个历史差异，让该差异决定后续答案。能通过这条的程序，才谈得上「保留了必要状态」。
5. **算清 random testing 会漏什么**。已知缺陷家族的检出率未知之前，用 pilot 定预算；**不要复用回顾性研究的频率**当检出率（本次是回顾性选样，论文明确不估 prevalence）。
6. **「pass @ verifier」要写成「pass @ verifier ∧ valid on X」**。凡对外报「通过率」，都应配一行「在什么输入族上验证过」，否则通过率的分母是不可见的。

## 局限

作者自述 + 我的补充：

- **回顾性选样**，不估 prevalence / 检出率 / 对训练的影响。所以「15/15 错」不能外推成「所有 agent 程序都错」。
- **7 个任务一种风格**（精确优化 + 隐藏测试 + 规模退化），Python、单一 scaffold（mini-swe-agent v2.4.6）、**4 个 model route 且预算/硬件未匹配**（直接比模型分数不公平）。
- **多数 witness 是看到程序之后才构造的**——这既是优势（能定位机制）也是弱点（不能直接当盲评）。
- **未查训练污染**。
- 我加一条：**「改一处即恢复」的 6 个案例说明修复成本很低，但论文没给「修复后是否仍通过原测试」的完整矩阵**——即 6 个修复是否引入新失败未知，这对「能否自动化修复」这一结论有实质影响。
