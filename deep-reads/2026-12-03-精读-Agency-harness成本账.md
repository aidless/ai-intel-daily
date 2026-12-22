---
title: 精读卡 · Agency：把 agent harness 的成本拆成可优化项
source_arxiv: 2611.12122v1 [cs.AI]
source_url: https://arxiv.org/abs/2611.12122
published: 2026-11-09
read_date: 2026-12-03
verification: 摘要页与 HTML 正文已读；关键数字逐条取自正文，未复跑实验
---

# 精读卡 · Agency：harness 不改模型，改的是成本

## 来源
- 论文：*System Optimizations for Cost-Efficient Agent Harnesses*
- 作者：Jongseok Park, Jiaxiang Yu, Eric Zhou, Tony Hong, Sunga Kim, Yusuf Afifi, Ian Wong, Ion Stoica, Alvin Cheung
- 单位：UC Berkeley / Northwestern / UIUC（正文脚注）
- 提交：2026-11-09（arXiv v1，cs.AI，ICML 风格 preprint）

## 链接
- abs：https://arxiv.org/abs/2611.12122
- 全文：https://arxiv.org/html/2611.12122v1

## 一句话结论
同一模型、同一任务，仅 harness 侧的差异就能把 agent 执行成本拉开 **2.6×**；论文把成本拆成四类账，用 5 个系统级优化在 Claude Code / Codex 这类现成 harness 上做出 **最高 35% 端到端降本**，准确率只有边际损失。它给的不是"更聪明的 agent"，而是"同一 agent 更便宜的记账与压缩方法"。

## 关键证据与数字

### 1. 成本结构：cache read 才是大头
- 每次 LLM 调用按四部分计价：**cache read、cache write、uncached input、output**（§2.2）。
- cache read 单价只有 new input 的 **5–10%**、output 的 **约 1%**，但它按**完整上下文**在每一轮重复计费，所以长会话里迅速压过其余三项（§3.2）。
- 例子：100K 上下文里跑一次 `grep`，成本约等于 **10K new input + 1K output** 的量级，哪怕这次调用本身输入/输出都很少。
- 会话越长越贵：长会话可达短会话的 **10–100 倍**成本。

### 2. 五个可优化点（都来自真实 trace）
| 观察 | 数字 | 对应优化 |
|---|---|---|
| 工具调用次数比上下文更隐蔽地推高成本 | 同样 token 数下，tool call 多的执行贵 **1.6–26×** | tool call batching |
| 工具输出大部分没被用 | 平均只用到 **27%** 的工具输出 | tool output compaction |
| 文件系统搜索吃掉大量轮次 | 平均 **43% 轮次 / 28% 成本**；OfficeQA 换目录布局后 **57–89% 轮次**是搜索 | metadata-assisted search |
| 独立子任务把彼此历史互相拖进上下文 | 短任务 **1.3** 个/层 → 长任务 **2.7** 个/层；依赖图深度 **7 → 23** | subtask stack machine |
| 上下文里大量过期条目 | — | context garbage collection |

- 子任务上下文分离的收益随任务变长：最短任务省 **8%** 输入 token / **2%** 成本；最长任务省 **33%** 输入 token / **30%** 成本（§3.6）。

### 3. 五个优化的机制与量级
1. **Tool output compaction**：空白/头尾/格式压缩 + 去重 + **跨输出行指针**（把新输出里与旧输出完全相同的行替换为指向旧行的指针）。平均压缩率 **14%**，但**零 LLM 成本**（纯机械），因此在全程都稳定小幅收益。
2. **Context garbage collection**：用 **GBDT** 分类器判断条目是否还相关（不用 LLM，避免"压缩成本 > 节省"），平均每次压缩减 **47%** token；代价是通常要攒 **6–8 轮**才触发一次（τ_gc = 0.3）。
3. **Subtask stack machine**：把 agent 上下文当栈，子任务结束时"弹出"其冗长执行历史，只保留输出。
4. **Metadata-assisted search**：先读文件/目录元数据再决定搜什么，减少 `ls/find/grep` 轮次。
5. **Tool call batching**：把可并行的工具调用合批，直接砍掉"每轮一次全量 cache read"的固定开销。

### 4. 端到端结果
- 测试集：**100 个任务**——20 Terminal-Bench 2 + 40 SWE-bench + 40 SWE-bench Pro。
- 端到端成本 **最高 −35%**，准确率"marginal loss"（正文没有给逐基准的 pp 表，这是本卡的一个缺口）。
- Agency 的"透明性"对照：Claude Code + Haiku 5.5，5 个 SWE-bench 任务各跑 **100 次**，平均单次成本 \$0.0746（挂 Agency）vs \$0.0766（不挂），均值变化 **−1.50%**，95% CI **[−4.69%, +2.04%]**——即插桩本身基本不改成本。
- 复算用价目（§2.2 Table 1，USD / 1M tokens）：
  - GPT-6-Luna：input 0.11 / cache write 0.1375 / cache read 0.011 / output 0.55
  - GPT-6.1-Sol：2.20 / 2.75 / 0.11 / 11.00
  - Sonnet 5.5：2.20 / 2.75 / 0.11 / 11.00
  - Opus 5.5：4.40 / 5.50 / 0.22 / 22.00
  - GPT 系超过 **272K** 输入后：output **1.5×**、其余 **2×**。

## 可抄要点
1. **先记账再优化**：把每次调用拆成 cache read / cache write / uncached / output 四栏。只盯"总 token"会漏掉真正的成本主项。
2. **压缩的判据是现金流，不是压缩率**：只有"未来轮数 × 每轮省下的 cache read"大于"压缩本身要付的 cache write + 输出成本"时才压；否则压缩越多越贵。
3. **在写入 cache 之前压**：harness 层先压新工具输出，再交给模型，能避免"改已有上下文 → 使其后所有 cache 失效"的连锁重算。
4. **GC 用便宜分类器**：GBDT/规则判"这条还相关吗"，比让 LLM 判断便宜一个数量级；攒够一批再 GC。
5. **子任务用栈，不用共享历史**：子任务结束就弹出其执行历史、只留输出；长会话收益最大（≈30% 成本）。
6. **搜索先读 metadata**：目录结构、文件名、mtime 往往是免费信号，能显著减少 `grep` 往返。
7. **能并行的 tool call 合批**：每少一轮就少一次全量 cache read。

## 局限
- 是 **proof-of-concept**：5 个优化各自实现，未做成通用产品；35% 是"最高值"，不是所有任务的平均值。
- 评测只有 **100 个任务**，且 benchmark trace 明显短于真实 trace（19K–62K vs 公开真实 trace 99K/140K token），长会话收益可能被低估。
- 准确率只给"marginal loss"与一个透明性 CI，**没有逐基准准确率 delta 表**；引用时不能写成"准确率不变"。
- 价目表是特定厂商在 2026-11 的牌价，cache 计价与折扣随 provider/合约变化；换价目后绝对节省会变。
- 只覆盖固定 prompt 的 coding harness（Claude Code / Codex），不含会自我改写 prompt 的 test-time learning 系统。
- 正文未见开源仓库链接；能否直接复用其 Agency 插桩层 = **未验证**。
