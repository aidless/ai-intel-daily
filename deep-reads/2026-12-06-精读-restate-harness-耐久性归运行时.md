---
title: 精读卡 · Restate Harness：耐久性交给运行时后，harness 只剩 516 行
source_arxiv: 无（工程博客 + 开源库）
source_url: https://restate.dev/blog/restate-harness
published: 2026-12-03
read_date: 2026-12-06
verification: blog 正文与 GitHub 仓库元数据已直读；成本/延迟/通过率数字取自博文（作者自跑 + 榜单单列），未复跑
---

# 精读卡 · Restate Harness：耐久性交给运行时后，harness 只剩 516 行

## 来源
- 博文：*Restate Harness*（restate.dev，2026-12-03）
- 代码：`@restatedev/harness`（TypeScript），仓库 `restatedev/harness` v0.4.0 @ 2026-12-02，15★
- 主题：把 agent loop 的**耐久性（durable execution）**交给运行时，看 harness 本体能瘦到多少

## 链接
- 博文：https://restate.dev/blog/restate-harness
- 仓库：https://github.com/restatedev/harness

## 一句话结论
把"每步都 journal"下沉到 durable execution 运行时后，**耐久性相关代码只剩 516 行**（对照两个自实现耐久性的开源 TS harness：**13,659 / 6,770 行**），代价是每个 durable step **2.5 ms**（>10,000 steps/sec，三 AZ 同步复制）——这个毫秒级开销正是"每步 journal"能成立的前提（Temporal Cloud 每个 activity 约 **50 ms**，差 20 倍）；在 Terminal-Bench 2.1 上它比 Pi 贵约 **15%**（token 多 **48%**，但 **98.8%** 输入命中 prompt cache）。

## 关键证据与数字

### 1. 形态
- TypeScript 库 `@restatedev/harness`：模型调用、工具调用、guardrail 都变 durable step，落在 journal 里；对标 `pi-durable` 的细粒度耐久性。
- 对比口径（作者给的"哪些文件算数"是近似分类）：

| harness | 耐久性相关代码行数 |
|---|---|
| **Restate harness** | **516** |
| 库总行数 | 4,846（core loop **93** + conversation storage **143** + tools/integrations **280** + 其余） |
| 自实现耐久性的 TS harness A | **13,659** |
| 自实现耐久性的 TS harness B | **6,770** |

### 2. 开销（可行性判据）
| 指标 | 数字 |
|---|---|
| 每 durable step | 平均 **2.5 ms** |
| 吞吐 | **>10,000 steps/sec**（三 AZ 同步复制） |
| 对照 Temporal Cloud | 约 **50 ms/activity** |

- 作者的推理链：在这个量级差上，把**每一次**小步（一次模型调用、一次工具读、一次写）都 journal 才划算；如果每步 50 ms，"细粒度耐久"就贵到无法接受，只能退成群组 checkpoint —— 那正是现有 harness 的形态。

### 3. 评测（Terminal-Bench 2.1，87 任务 × 3 次尝试）
- 统一 setup：DeepSeek-V4.1-Flash high effort，作者同一环境自跑 Restate 与 Pi。

| harness | 通过率 | 成本/run | 墙钟 |
|---|---|---|---|
| Restate | **75.5%** | **$0.030** | 4.3 min |
| Pi（作者自跑） | 75.1% | $0.026 | 4.4 min |
| Claude Code（榜单） | 76.2% | $0.031 | 7.4 min |
| Codex（榜单） | 75.9% | $0.025 | 3.7 min |
| Grok Build / Kimi Code（榜单） | 78.2% | — | — |
| DeepSeek Harness（榜单） | 74.0% | $0.031 | 5.7 min |

- Restate 比 Pi 贵 **约 15%**；token 多 **48%**，但输入里 **98.8%** 命中 prompt cache，所以实际加价被压在 15%。
- 作者明确的两条免责：**「不要把这些当排行」**——87 个任务下每个通过率的 95% 区间约 **±18 个百分点**，Restate 的区间包含榜上全部结果；**「榜单是不同 setup」**，不可横比。

### 4. Restate 换来的能力（这才是工程上要抄的部分）
- mid-turn steering（模型跑到一半插话/改指令）
- background tools（工具在后台跑，step 完成后继续）
- background compaction（压缩在后台做，不阻塞 loop）
- 作者的判据：**这几项只有在"每步 journal 很便宜"时才有意义**；否则必须在 loop 里做批量 checkpoint，于是 steering 只能等到 checkpoint 边界。

## 反证与反面证据
- 516 行的对比是**作者自己的分类**，两个对照 harness 的"耐久性代码"边界由作者划定 → 行数差不能当严格测量。
- 15% 的加价、48% 的 token 增量说明这层不做白不做：**耐久性不是免费的**，在短任务上它是净成本。
- 单 benchmark（TB2.1）+ 单模型（DeepSeek-V4.1-Flash）+ 3 次重复，样本量小，±18pp 区间意味着"Restate ≈ Pi"是统计上唯一可说的结论。
- 与 HarnessTax（2612.05657）的关系：HarnessTax 说"provider harness 从无统计可检出的领先、贵 17/21"，Restate 这份恰好给出**除成本外另一种可比较的维度**（能力面：steering/background），而这类能力在成功率指标上不可见。

## 可抄要点
1. **先量你的运行时每步延迟**：<10 ms 级才值得做"每步 journal"；几十 ms 级就该用 checkpoint 而非 per-step。
2. 把 harness 的职责清单写死成四件事——模型调用、工具、guardrail、（**可选**）context 管理；其余下沉给运行时。
3. 评估耐久性方案时，别只看"能否恢复"：要同时测 **steps/sec、每步 ms、以及 mid-turn steering 的可行性**。
4. 对比 harness 时把「不同 setup 的榜单数字」与「同 setup 自跑数字」**分开列**，否则 ±18pp 的噪声会被读成产品差异。

## 局限
- 单一 benchmark/模型/供应商；成本依赖 Restate 与模型两边的价目表。
- 没有给出与"自己在 loop 里 checkpoint"的对照成本数字（只有行数对照）。
- 博客性质，无独立复现；`516 行` 的统计口径需读仓库自行复核。
