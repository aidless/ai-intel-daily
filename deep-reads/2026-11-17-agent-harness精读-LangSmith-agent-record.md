# 《We rebuilt LangSmith around the agent》精读

> 来源：LangChain 官方博客，2026-11-16
> 作者：Sam Crowder（LangChain）
> 链接：https://www.langchain.com/blog/we-rebuilt-langsmith-around-the-agent
> 精读日期：2026-11-17
> 梯队：第一梯队（改变 agent 观测/治理做法的一手产品文）

**一句话结论**：LangSmith 把数据模型从「扁平 trace project」重建为「agent record（Owner/ID/Type）」为中心——这让 agent 第一次成为可注册、可追责、可跨环境对比的一等公民；对自建 agent 平台的人，这个三元组结构值得直接抄。

---

## 一句话背景
- 上周官宣 $300M Series C @ $3B valuation（2026-11-03），同时发布 LangSmith Agent Platform。本文是重建逻辑的说明文，不是 API 文档。

## 关键证据与数字
- **旧模型的缺陷（原文自述）**：traces 用扁平 project 层级，同一 agent 在不同环境的 trace 互不关联；工程侧 tracing/monitoring/deployment 分离，导致团队「跳过建 evals」这类难但重要的事。
- **agent record 三属性**：Owner（具名责任人）/ ID（全局唯一、不可变）/ Type（agent 种类，决定 dashboard、数据连接、评测标准）。
- **Type 驱动的评测**：coding agent 连 GitHub，看 merged PR、token cost、工作类型；customer support agent 看 latency。同类 agent 统一口径——「三个人跑 coding agent，指标跨人可比」。
- **治理面**：任何支持 OTLP 的平台都能注册进 registry（含 ServiceNow/Glean 这类厂商 agent）→ 成本尖峰时有 named owner + trace 可查。截图显示 Robin（coding agent）有 cost-per-PR 指标。
- **可组合**：不迁移也行——已有 agent 接进来做 improve/govern，build/run 留在原平台。
- **Roadmap**：agent types 扩到 voice；org 级 dashboard；把 agent 注册进企业 IdP（当 identity 管理、可审计）。

## 可抄要点（工程实践）
1. **自建观测/eval 体系先定「agent record」三元组**：owner/id/type 进 schema，trace/eval/deployment 全外键到它。别再用 flat project。
2. **评测口径由 type 决定而不是由人决定**：先枚举你司 agent 类型，每类定死 3-5 个默认指标（coding: merged PR 率、cost/PR；support: latency、resolution）。
3. **治理只认 OTLP**：不管 agent 跑在哪，只要吐 OTLP trace 就能进 registry——自建平台照此设计接口，别锁框架。
4. **环境收敛在同一 agent ID 下**：local/dev/staging/prod 同 ID，改完对比 A/B 才可能。

## 局限
- 全文无 benchmark 数字、无定价；是产品叙事而非评测。
- 「Engine 自动找 failure → 提 fix → Agent Server preview 验证 → merge」闭环只有链接级描述，本文未给机制细节。
- 本文立场是 LangChain 自己的评价体系，「agent record 是否成为事实标准」未经验证。
