# 《Research acceleration: The jagged frontier》精读

> 来源：OpenAI 官方研究博客（2026-11-18，Research 栏），是 2026-09 报告《A view inside OpenAI》的更新
> 链接：https://openai.com/index/research-acceleration-jagged-frontier/ ｜ 前作：https://openai.com/index/research-acceleration-view-inside-openai/
> 精读日期：2026-11-19（原文经 r.jina.ai 渲染实读，全文 22,582 字符）
> 梯队：第一梯队（首次公开「agent 花费 / 并发 / 产出」的量化面板，直接改变 agent 团队的成本规划与评测做法）

**一句话结论**：OpenAI 用自家研究员当样本，给出 agent 时代的三个硬数字——agentic 支出中位数 **$2,400/天**（p90 **$23,000/天**，两月涨 62%/105%）、agent workdays 从 0.5 涨到 **5.7（11 倍）**、agent API 等值支出 ≈ 人类研究员非股权薪酬的 **2 倍**；但「jagged frontier」的核心警告是：**能力是参差的**，Build 类任务成功率仅 43%，写 inference/serving 栈代码 25%、建 eval/RL/agent 环境 29%——这些低分项才是 agent 化真正的瓶颈。

---

## 一句话背景
2026-09 那篇《A view inside OpenAI》讲的是「研究员怎么用 agent」的定性观察；11-18 这篇把同一批内部数据升级成 Inputs/Process/Outputs 三段框架，并首次给出可复算的时间序列（OECI 前沿年增 16.4 点、实验数/人 1.68 倍）。原文明确写「reporting should not be read as an intention to pursue full RSI」，但同时主张 AI labs 应被要求跟踪并公开 RSI 指标——即「不承诺做，但主张该被监管着看」。

## 关键证据与数字
> 来源：https://openai.com/index/research-acceleration-jagged-frontier/（2026-11-18）。以下均为官方自报数字，逐字可 Ctrl+F。

- **agentic AI 支出（API list price 折算）**：研究员中位数约 **$2,400/day**、p90 约 **$23,000/day**；较 9 月的 $1,500 / $11,000 分别涨 **62% / 105%**。
- **agent workdays**（每 8 小时 agent 使用 = 1 workday）/研究员：**0.5 → 5.7，11 倍**；pretraining/posttraining 团队约 **8 workdays/研究员/日历日**，scaling/infra 约 **4**。该指标一般只含交互式使用，**可能低估 automation**。
- **并发**：截至 10 月中，**超过 2/3** 研究员日均峰值 ≥**4** 个并发 agent，**超过 10%** 日均峰值 ≥**16** 个。
- **成本对比**：agentic AI 的 API 等值支出 ≈ 人类研究员非股权薪酬的 **2 倍**（股权占目标薪酬 70–80%，未计入）；内部部署（Codex + ChatGPT + API）仅占研究总算力 **2%**。
- **时间分配**：2026 年各研究领域投入时间都增长，**Safety & Alignment 绝对增量最大、近乎翻倍**，拐点与 7 月 Hugging Face 事件后一致。
- **任务成功率**（O\*NET AI R&D taxonomy，2026-08-01~10-18，无人干预估计成功率）：Communicate **69%**、Analyze **58%**、Build **43%**；任务级：监控 run 问题 **79%**、回答技术问题 **72%**、写 inference/serving 栈代码 **25%**、建 eval/RL/agent 环境 **29%**（低表现类别可能成瓶颈）。
- **调查（101 名研究员工，2026 晚夏~初秋）**：若停用优于 GPT-5.2 的 coding agent 3 个月，中位愿用 **40% 团队 headcount** / **30% 当前团队算力** 换回；若 2027 年 1 月问则愿用 **50% 算力**；无 coding agent（仅 Copilot+ChatGPT）需中位 **3 个月** 才能完成上月等量工作。10 月另一调查 28 人中 **27** 选/倾向最新内部模型而非「中期人类研究工程师 + 2024 模型(o1-preview)」辅助。
- **大想法来源**：GPT-6.2 Astra 的 pretraining 研究者称在与 Codex 对话中形成想法；一人称 Codex 识别出关键洞见，另一人称自己的想法在 Codex 建议改动后才跑通；posttraining/safety 称想法都来自人、模型帮实现。
- **10 人访谈五主题**：实现/调试/监督实验（eval 移植从 **1.5–2 周**降到 **1 天~几天**）；agent 在研究品味/代码/数据质量/写作上品味差（「让模型生成 100 次数据点每次都类似」）；需人紧密参与否则低质产出与浪费循环（「先做一个我审完再批量」）；预期瓶颈领域显著改进；大规模扫描/生成内容提升大。
- **输出**：代码行数/活跃贡献者 2026 年相对 2025 前平均继续陡升（28 天滑窗、排除测试）；实验数/活跃实验者截至 10-18 四周均值 = 2025 基线 **1.68 倍**；**OECI**（OpenAI 版 Epoch Capabilities Index，20 个 OpenAI 公开模型 + 28 个其他模型）前沿自 2025-08 起 **16.4 点/年**（Epoch 观察 2024 末以来 14 点/年），90% bootstrap 区间，趋势线拟合 9 个创纪录 OpenAI release；OECI 上 OpenAI 模型相对竞品分数高于 Epoch ECI（benchmark 混合不同）。

## 可抄要点（工程实践）
1. **把「agent 成本」当一级预算项而不是工具费**：$2,400/day 中位、$23,000/day p90，对等于「一个人工研究员薪酬的 2 倍量级」。团队做 agent 规模化前，先按「每并发 agent 的日成本 × 目标并发数」估算，再决定是加人还是加 agent。
2. **并发是新的容量指标**：2/3 人日常 ≥4 并发、10% ≥16——harness 的调度器、沙箱实例池、permission profile 管理要按「几十个并发 session」设计，不是按「一个人一次一个」。
3. **按任务类型分层做能力预期**：Build 43%、写 serving 代码 25%、建 eval/RL 环境 29%——这三类正是 agent 化收益最低的地方。工程上要么给人留出 review 带宽（「先做一个我审完再批量」），要么把这类任务切到更小、可自动验证的粒度。
4. **评测要做「无人干预成功率」**：这篇的口径是 O\*NET 分类下「不干预也能完成」的概率，而不是「有人盯着时的完成率」——后者会系统性高估。做自己的 agent 评测时，先声明是否允许人工介入。
5. **产出度量用「实验数/活跃实验者」和「代码行/贡献者」**：1.68 倍与陡升曲线是相对基线的滑窗比值，比绝对数更稳；抄这个口径时要固定 28 天窗、排除测试代码。

## 局限
- 官方自述：self-report 准确性、抽样 ad-hoc；历史趋势（大量人机协作）未必预测未来 AI 驱动进展；研究领域分类（尤其 posttraining vs safety）边界非平凡且会迭代。
- 样本是 OpenAI 自家研究员（101 人调查 + 10 人访谈），**外部效度有限**：一家公司的内部工具链、模型可得性、算力政策都会抬高 agent 使用率。
- 「$2,400/day」是 API list price 折算，不是真实现金支出（内部部署有折扣/配额）；「2 倍薪酬」的对比把股权排除在外，实际人力成本口径会更高。
- 任务成功率是「估计值」（taxonomy 映射 + 无人干预假设），原文未给逐任务的样本量与置信区间。
