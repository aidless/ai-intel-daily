# 精读 · Gemini 4 Neon（官方发布文 + 「同一模型两个 harness」的直接量化）

- **来源**：https://blog.google/innovation-and-ai/models-and-research/gemini-models/introducing-gemini-4-neon/ — *Introducing Gemini 4 Neon*（Google 官方，2026-11-18T21:00Z；正文经 `r.jina.ai` 全文取回，16,360 字符）
- **一句话结论**：Neon 的定位是「前沿智能 + 端到端快」，但本文对工程实践最值钱的一条不是任何模型分数，而是它顺手公开的一个对照：**同一个模型跑 SWE-sweep，在 mini-SWE harness 上 12.8%，在 Google Antigravity harness 上 39.0%——3.05 倍**。这比 CompAct-Bench 里 12 个模型的整体跨度（46.0–68.5，1.49 倍）还大，是「**harness 方差 > 模型方差**」目前最干净的一手证据。

## 关键证据与数字

**定价与规格**

| 项 | 值 |
|---|---|
| 输入 | **$3 / M tokens** |
| 缓存输入 | **$0.15 / M tokens（95% 折扣）** |
| 输出 | **$15 / M tokens** |
| 上下文 | **1M tokens** |
| thinking | 四档（默认 **high**）；xhigh 用于最难的工程/分析/科学负载 |

**模型分数（第三方为主）**
- **Artificial Analysis Intelligence Index：61（xhigh），#3 overall**，官方措辞「just behind larger, slower models」——即用更小更快的体量换到第三。
- **Vals Index：#2（70.9%）**，且在 **Pareto 前沿**；**Legal Research Bench #1、Tax Agent Bench #1**。
- **Agent Arena Index（新）：steerability #2**（对任务中途修正的适配），全球 **#2，1336 分**，基于 **4,200+ 真实 agent 会话**。
- Surge AI：finance / accounting / spreadsheet modeling / 复杂约束遵循**多项 #1**；**Chartography 73.5%**；**Agents' Last Exam v1.1 75.8%**（与领先模型持平）；**AutomationBench（Zapier）56.3% #1**；**Vending-Bench 2（Andon Labs）$16,843 #1**（长程经营模拟的累计金额，不是准确率）。
- 科学/数学：**Terminal-Bench Science 70.5%**、**RiemannBench 84.0%**、**HLE-Diamond 71.3%**，官方称均 best-in-class。
- 编造率：内部 Antigravity 测试中**史上最低**（无具体数字）。

**编码（本笔记的重点）**
- **Artificial Analysis Coding Agent Index：#1，58.6**
- **Terminal-Bench 4.1：65.2%**
- **FrontierCode 2.0：46.2%**（默认 high 档）
- **SWE-sweep：mini-SWE harness 12.8% → Google Antigravity harness 39.0%**，原文「more than triples to a state-of-the-art 39.0%」并明说这是在展示「what the Antigravity harness unlocks」。

**成本（原文口径：per task）**
- 默认 high：比 **Carbon**（自家前代）**低 32%**。
- high / xhigh：在 Vals 与 Agent Arena 上处于 Pareto 前沿，比「顶级竞品」**低 50–80%**。
- xhigh：智能分最高，仍比竞品**最高档低 36%+**。

**工程声明（没有数字，但方向明确）**：为长时 agent 工作流设计——**减少冗余文件读、边做边播报进度、长会话里可靠地做 context compaction**；可单独跑，也可作为 orchestrator **指挥并行的 Hydrogen 子 agent**。

**安全（防守向）**：AutoBaxBench easy/medium/hard 全面优于 Carbon，**hard tier SOTA 76%**；**WebExploitBench v1.2 SOTA 51.26%**（成本约为竞品一半）；**SEC-bench Pro 90.5% SOTA**（每挑战约半价）；**ExploitGym** 达前沿且 token 为 Carbon 一半；**CWE-bench v2 70.7%**（较 Carbon **+3.4%**）。

**上线面**：Gemini API、Google AI Studio、Gemini for business（API + 模型下拉）、Antigravity（AI Pro/Ultra）、Gemini app（Pro/Ultra）。

## 专项：把「harness 效应」量出来

| 证据 | 数字 | 倍数/差值 | 可控性 |
|---|---|---|---|
| Neon 同一模型，SWE-sweep：mini-SWE → Antigravity | 12.8% → **39.0%** | **3.05×**（+26.2pt） | **弱**：厂商自选的一对 harness，换的不只是 harness 还有工具、重试、提示；无第三方复现 |
| CompAct-Bench 12 个模型，压缩后 Overall | 46.0 → 68.5 | 1.49× | 强：同协议、同 executor、pass-3 筛选、bootstrap CI |
| AHE-Beta 对 Base Harness（同模型） | 21.9% → 33.3% | 1.52×（+11.4pt） | 中：自家 seed harness 与自家进化版，作者自评 |
| 22299 modular vs full rewrite（token） | 46.7k → 451.6k / 任务 | **9.7× 成本差** | 中：同一测试集、无误差棒 |
| DeltaHarness 工具图规划 vs 参考策略（时延） | 几何均值 0.700 | **−30.0%** | 中：单任务单机，两个 seed 不对称 |

**读法**：模型层的差距（1.49×）已经被压到「换个 harness 就能跨过去」的量级。Neon 自己给的这个 3.05× 虽然不可控，但方向和 AHE-Beta（1.52×）、22299（9.7× 成本）、DeltaHarness（−30% 时延）**全部同向**：**在换模型之前，先把 harness 的方差量出来**。反过来说，任何「某模型在 X benchmark 上更强」的结论，只要没固定 harness，就不可比——这正是 Neon 自己那句「12.8% on mini-SWE, 39.0% in Antigravity」在做的事。

## 可抄要点
1. **先量 harness 方差，再谈换模型**：拿一个 benchmark、固定模型、换两个 harness 各跑一遍；差距若超过你想买的模型代差，就别买模型。
2. **缓存定价决定了上下文设计**：缓存输入 95% 折扣（$0.15 vs $3）意味着「稳定前缀」比「压短总长」更省钱——prefix cache 的命中率应当作一等指标。
3. **thinking 档位是成本旋钮，不是质量旋钮**：默认 high 已拿 #1 Coding Agent Index；xhigh 只在最难的负载上开，否则纯烧钱。
4. **长会话 compaction 被列为模型能力**：官方把「reliably handles context compaction」写进模型卖点——说明压缩已从 harness 技巧变成模型供应商要负责的一层（与 CompAct-Bench 的结论互为印证）。
5. **orchestrator + 并行子 agent 是官方推荐拓扑**：主模型做高判断调度、子 agent 执行——对应 AHE-Beta 的「团队分工」与 Performance Factory 的「dispatch loop」，三家在拓扑上收敛。
6. **安全段的比法值得抄**：不比绝对分，比「同等成本下的分数」（WebExploitBench 半价、ExploitGym 半 token）——防守方买的是预算内的覆盖率。

## 局限
- **没有任何延迟/token 节省的实测数字**：通篇「fast」「fewer tokens」都是形容词；「减少冗余文件读」「compaction 可靠」无量化，无法验证。
- **benchmark 表是图片**，正文只给散点数字；无法确认是否同条件、是否 cherry-pick、是否跑了多次。
- **对比对象含糊**：「top competing frontier models」「Carbon」未给具体版本与档位；「cost per task」的分母（任务定义、是否含重试）未披露，50–80% 这类数字不可复算。
- **Vending-Bench 2 的 $16,843 是模拟经营结果**，与准确率不同量纲，不能放进任何分数表比较。
- **安全分数全部自报**，且这是发布文（marketing）而非 system card；未见模型卡链接、未见第三方审计。
- **SWE-sweep 的 3.05× 只能当信号不能当结论**：一对自选 harness、单 benchmark、无重复运行与置信区间，且「Antigravity harness」内部到底改了哪几层未公开。
- 定价与上线地区可能随 preview/GA 变化，本文数字仅代表 2026-11-18 的公告口径。
