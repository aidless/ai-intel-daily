# arXiv 精读 · Multi-Agent Memory Inconsistency（2611.22245）

- **来源**：https://arxiv.org/abs/2611.22245 — *Multi-Agent Memory Inconsistency: Where Factual Conflicts Disappear in LLM Agents*（2026-11-16；HTML 全文已读）
- **一句话结论**：强制多 agent 分片委派**扩大证据覆盖却降低冲突检测率**——Source Reads Pair Recall 50.2%→68.7%，Judge Pass 反而 16.2%→13.2%；锅在 **worker→lead 交接**：worker 看孤立分片、缺跨文档上下文，摘要时把关键一端丢掉；「允许 lead 看源 + 允许重叠审查」的 Optional 策略在三模型上都最好。

## 关键证据与数字
**方法**：11 个 Harvey LAB 尽调文档审查任务中注入 73 个数值冲突（每任务 5–7 个），规格与 rubric 对 agent 隐藏；三策略 None（单 agent）/ Optional（lead 自选、可重叠）/ Required（强制分片、lead 不读源只综合，最多 10 并发 worker）；本地代理抓请求/响应与 SDK 事件按 ID 对齐，沿 Source Reads→Worker Reports→Lead Evidence→Final Report 四阶段算 **Pair Recall**（冲突两端同时出现），并区分 Same（同一人给全）/ Split（并集才全）。

**实验设置**：GPT-5.6 Luna、GPT-6 Luna（Codex SDK）、Claude Haiku 5.5（Claude Code SDK）；每模型每策略 11 任务×2 次 = 198 任务执行、1,314 冲突观测；每模型/策略 n=146、池化每策略 n=438；每轮统一 $59.60 额度，实际花费 0.95–1.02×。

| 数字 | 含义 | 出处 |
|---|---|---|
| **50.2%→68.7% / 16.2%→13.2%** | 池化 None→Required：Pair Recall 升、Judge Pass 降；Optional 62.8%/24.2% 最高 | 摘要、§4.3 表 1 |
| 43.8%→**24.4%**（107/438） | Source 有全对的 Required 观测，到 Worker Reports/Lead Evidence 只剩 24.4%；301 对里仅 106 对被 worker 同时写出（**35.2%**） | §4.3 |
| 逐模型 Source 增益 +8.9/+2.1/+44.5pp，检测 −5.5/−5.5/+2.1pp | GPT-5.6 / GPT-6 / Haiku；Optional 三模型检测均最高 | §4.3 表 1 |
| 委派倾向 | Optional 下 Haiku 22/22 建 worker、GPT-5.6 9/22、GPT-6 10/22；Optional 时两个 GPT 的 worker 证据贡献仅 0.7%(1/146)、Haiku 37.0%；Required 下 24.0%/18.5%/30.8% | §4.2 图 3a |
| matched 队列 | Source Same：Required 34.2%(38/111) vs None 22.5%(25/111)；Source Split：Required 10.0%(19/190) vs None 18.9%(36/190)；按 Lead Evidence 分组 Same 72.2% vs 33.3%、Split 17.1% vs 28.6% | §4.4 图 4 |
| 73.2% vs 50.5% | worker 在分片场景下漏掉一端或两端 vs 同一 worker 读到两端时 | §5 |

## 可抄要点
1. **Pair Recall（证据覆盖）与 Judge Pass（语义检测）双指标分开报**，别混成一个 accuracy。
2. profiler 按四阶段逐段落差定位丢失点——本文据此把锅定位到 worker 摘要，而非检索或最终综合。
3. Same/Split matched 设计：用 Required 的观测证据分布定义队列，在同一实例上对照 None，避免用不同难度题做比较。
4. 系统设计：跨文档核验**别用非重叠硬分片**；保留重叠源访问与 lead 源访问。

## 局限
- 作者自述：11 任务、每模型 2 次；只有数值冲突；profiler 只测累计存在、不测「两端何时同时可得」；人工检查发现 3 个误判为 Pass；Required 混合了强制委派/分片/lead 受限三件事且模型族用不同 SDK；matched 队列基于 agent 自身选择而非受控分配；预算由观测反推、GPT-5.6 Required 检查点回溯挑选。
- 我看到的：表中无置信区间，n=146 下若干百分点差异不足以判定稳健。
